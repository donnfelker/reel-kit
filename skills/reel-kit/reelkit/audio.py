"""Audio as a DSP stage, in this order:
  1. voice chain on the A-cut audio only (the lossless WAV beside it) -> work/audio/voice.wav (provider local, auphonic or none)
  2. SFX stem: each sound at the voice level minus sfx_level, plus its trim (never through the voice EQ)
  3. music stem (only when a music file is set): its level under the voice, ducked under speech
  4. mix: voice + SFX + music summed, nothing on the sum
  5. master per platform: fixed gain to the target, 4x-oversampled true-peak limiter, 24-bit WAV + 320k AAC MP4
Settings: DEFAULTS, then profile "audio", then the style's "audio", "sfx_level" and "music", then reel.json "audio". Targets and reasons: talking-head/references/audio.md
"""
import array, json, math, os, pathlib, re, shutil, subprocess, tempfile, time, urllib.error, urllib.request, uuid, wave
from .core import FPS, STATE, THR, die, env_file, ffmpeg, ffmpeg_stderr, paths, probe, profile, secret

DEFAULTS = {
    "provider": "local",        # local | auphonic | none
    "preset": "natural",        # voice EQ: natural, broadcast, or $STATE/eq/<name>.txt
    "voice_lufs": -14.0,
    "sfx_level": "standard",    # none | subtle | standard | punchy, or dB under the voice
    "sfx_budget": 3,            # sounds per 10 s
    "music": False,             # a music file (path) to lay under the voice; no music is bundled
    "music_level": 22,          # dB under the voice
    "music_duck": 6,            # dB more while speech is present
    "master_lufs": -14.0,
    "true_peak": -1.0,          # dBTP on the encoded file
    "platforms": {},            # per platform: {"youtube": {"master_lufs": -14}}
}
SFX_LEVELS = {"none": None, "subtle": 20, "standard": 15, "punchy": 10}
PRESET_ALIASES = {"sm7b": "broadcast", "none": "natural"}
SFX_MAX_PEAK = -8.0             # short crisp peaks may reach this, no higher
MASTER_TOL = 0.5                # LU either side of the master target
VOICE_TOL = 1.0

# high-pass, de-click, noise reduction; afftdn delays 25 ms at 48 kHz, so the trim puts the voice back on the picture
CLEAN = "highpass=f=80:poles=2,adeclick,afftdn=nr=12:nf=-50:tn=1,atrim=start_sample=1200,asetpts=PTS-STARTPTS"
DYN = "deesser=i=0.4:m=0.5:f=0.5,acompressor=threshold=-20dB:ratio=3:attack=8:release=120:makeup=2"
GATE = "agate=threshold=0.01:ratio=2:range=0.25:attack=5:release=250"     # after leveling: pauses down by up to 12 dB
HP = "highpass=f=35:poles=2"
LIMIT_48K = "alimiter=limit=0.841:attack=5:release=50:level=disabled:latency=1"


def tp_limit(ceiling):
    """4x-oversampled limiter 0.5 dB under the ceiling (AAC adds a little on encode)."""
    return f"aresample=192000,alimiter=limit={10 ** ((ceiling - 0.5) / 20):.4f}:attack=5:release=60:level=disabled:latency=1,aresample=48000"


def settings(reel_json=None):
    s = dict(DEFAULTS)
    pr = profile()
    legacy = (pr.get("defaults") or {}).get("voice_eq")      # profiles before 2.1
    if legacy:
        s["preset"] = legacy
    from .style import current
    st = current(reel_json)
    top = {k: st[k] for k in ("sfx_level", "music") if st.get(k) is not None}     # the style keeps these at the top level
    for src in (pr.get("audio"), st.get("audio"), top, (reel_json or {}).get("audio")):
        if isinstance(src, dict):
            s.update(src)
    s["preset"] = PRESET_ALIASES.get(str(s["preset"]).lower(), s["preset"])
    return s


def sfx_under(s):
    """dB the SFX sit under the voice; None means no SFX."""
    v = s["sfx_level"]
    if isinstance(v, (int, float)):
        return float(v)
    if v not in SFX_LEVELS:
        die(f"sfx_level {v!r}: use {', '.join(SFX_LEVELS)} or a number of dB")
    return SFX_LEVELS[v]


def master_target(s, platform):
    o = (s.get("platforms") or {}).get(platform) or {}
    return float(o.get("master_lufs", s["master_lufs"])), float(o.get("true_peak", s["true_peak"]))


PLATFORM_TAG = {"youtube": "yt"}     # deliver picks *_<tag>-master_*; everything else posts the ig master


def master_tags(platforms):
    tags = {}
    for p in platforms or ["instagram"]:
        tags.setdefault(PLATFORM_TAG.get(p, "ig"), "youtube" if p == "youtube" else "instagram")
    return tags      # tag -> the platform whose targets it uses


# ---------- measurement ----------

def loudness(path, ss=None, to=None, pre=None):
    """Integrated loudness, loudness range and true peak (ebur128 on the decoded audio)."""
    args = (["-ss", ss] if ss is not None else []) + (["-to", to] if to is not None else []) + ["-i", path]
    af = (pre + "," if pre else "") + "ebur128=peak=true"
    err = ffmpeg_stderr(*args, "-vn", "-af", af, "-f", "null", "-")
    summary = err[err.rfind("Summary:"):]
    g = lambda k: float(re.search(rf"{k}:\s+(-?[\d.]+|-inf)", summary).group(1).replace("-inf", "-120"))
    return {"I": g("I"), "LRA": g("LRA"), "TP": g("Peak")}


def stereo_i(path):
    """Integrated loudness as the file plays in the stereo mix (a mono file counts in both channels)."""
    return loudness(path, pre="aformat=channel_layouts=stereo")["I"]


def momentary(path, pre=None):
    """[(t, M)]: momentary loudness (400 ms window ending at t) every 100 ms, as a stereo file would measure."""
    af = (pre + "," if pre else "") + "aformat=channel_layouts=stereo,ebur128=peak=sample"
    err = ffmpeg_stderr("-i", path, "-vn", "-af", af, "-f", "null", "-")
    rows = re.findall(r"t:\s*([\d.]+)\s+TARGET:.*?M:\s*(-?[\d.]+|-inf|nan)", err)
    return [(float(t), -120.0 if m in ("-inf", "nan") else float(m)) for t, m in rows], err


_SOUND = {}


def sound_level(path):
    """(max momentary loudness, sample peak) of one sound, padded so every 400 ms window over it is measured."""
    k = str(path)
    if k not in _SOUND:
        m, err = momentary(path, pre="adelay=500:all=1,apad=pad_dur=0.6")
        pk = re.findall(r"Peak:\s+(-?[\d.]+|-inf)", err[err.rfind("Summary:"):])
        _SOUND[k] = (max(v for _, v in m), float(pk[-1].replace("-inf", "-120")) if pk else SFX_MAX_PEAK)
    return _SOUND[k]


def bands(path, ss=None, to=None):
    """Band RMS for tone matching (lows, 400 Hz, 5 kHz, air)."""
    out = {}
    for k, f in {"low": "lowpass=f=120", "400": "bandpass=f=400:width_type=o:w=1",
                 "5k": "bandpass=f=5000:width_type=o:w=1", "air": "highpass=f=10000"}.items():
        args = (["-ss", ss] if ss is not None else []) + (["-to", to] if to is not None else [])
        err = ffmpeg_stderr(*args, "-i", path, "-vn", "-af", f"{f},astats=metadata=0", "-f", "null", "-")
        out[k] = float(re.findall(r"RMS level dB:\s+(-?[\d.]+|-inf)", err)[-1].replace("-inf", "-120"))
    return out


# ---------- A-cut working level (reel-acut) ----------

def dialogue_norm(src, dst, fixed=False, target=-14.0):
    """Working level for the A-cut. fixed=True (retakes from other clips, per-segment gains): one gain + limiter,
    so matched segments keep their relative levels. Otherwise loudnorm. Always trims audio under the video length
    (audio longer than video leaves a black last frame). Reads the WAV beside src and writes one beside dst: the
    MP4's audio before AAC."""
    src, dst = pathlib.Path(src), pathlib.Path(dst)
    pcm = src.with_suffix(".wav")
    vd = probe(src)["video"]["duration"]
    if fixed:
        af = f"volume={round(target - loudness(pcm)['I'], 2)}dB,{LIMIT_48K}"
    else:
        # loudnorm stamps its last 3 s up to 0.1 s late: renumber, or the trim below cuts that much off the end
        af = f"loudnorm=I={target}:TP=-1.5:LRA=11,asetpts=N/SR/TB"
    # always trim: loudnorm can pad the audio past the video even when the source was shorter
    af += f",atrim=end={vd - 0.01:.3f},afade=t=out:st={vd - 0.06:.3f}:d=0.05"
    ffmpeg("-i", src, "-i", pcm, "-filter_complex", f"[1:a]{af},aresample=48000,asplit[a][pcm]",
           "-map", "0:v", "-map", "[a]", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", dst,
           "-map", "[pcm]", "-c:a", "pcm_f32le", dst.with_suffix(".wav"))
    q = probe(dst)
    if q["audio"]["duration"] > q["video"]["duration"] + 0.001:
        die(f"{dst}: audio still longer than video ({q['audio']['duration']} > {q['video']['duration']})")
    return dst


def acut_audio(p):
    """The A-cut's lossless audio: the WAV beside the video, or the video's own AAC when there is none."""
    wav = p.acut.with_suffix(".wav")
    if not wav.exists():
        print(f"no {wav.name} beside {p.acut.name} (an A-cut from before 2.9.2, or a video made from one): using its AAC audio")
        return p.acut
    a, v = probe(wav)["audio"], probe(p.acut)["audio"]
    if a["sample_rate"] != 48000 or abs(a["duration"] - v["duration"]) > 1 / FPS:
        die(f"{wav.name} ({a['sample_rate']} Hz, {a['duration']:.2f} s) is not the audio of {p.acut.name} "
            f"({v['duration']:.2f} s; the WAV has to be 48000 Hz): rename it to use the video's own audio, or run `reelkit acut` again")
    return wav


# ---------- 1. voice chain ----------

def eq_chain(preset):
    for d in (STATE / "eq", THR / "scripts/eq"):
        f = d / f"{preset}.txt"
        if f.is_file():
            return f.read_text().strip()
    die(f"no voice preset {preset!r}: bundled natural and broadcast, or add $STATE/eq/{preset}.txt (an ffmpeg filter chain)")


def auphonic_key():
    key, _ = secret("AUPHONIC_API_KEY")
    if not key:
        die(f"Auphonic needs an API key (the free plan works: Account settings, API key). Create {env_file()}\n"
            f"  (owner-only: chmod 600 on macOS and Linux; keep it out of git) with this line:\n"
            f"  AUPHONIC_API_KEY=<your key>\n"
            f"or set AUPHONIC_API_KEY in the environment. Meanwhile `reelkit voice --provider local` works without a key.")
    return key


AUPHONIC = "https://auphonic.com/api"
# Sent inline with every production, so no preset is needed in the account. Nothing that changes the length.
AUPHONIC_ALGORITHMS = {"leveler": True, "normloudness": True, "loudnesstarget": -14, "maxpeak": -1,
                       "filtering": True, "denoise": True, "denoiseamount": 0, "deverbamount": 0,
                       "silence_cutter": False, "filler_cutter": False, "cough_cutter": False}


def _auphonic(src, dst, target):
    """Upload src with the settings inline, start, poll, download the processed WAV. Never prints the key."""
    key = auphonic_key()
    hdr = {"Authorization": f"Bearer {key}"}

    class NoAuthRedirect(urllib.request.HTTPRedirectHandler):
        # downloads redirect to storage that rejects a forwarded Authorization header
        def redirect_request(self, req, fp, code, msg, headers, newurl):
            new = super().redirect_request(req, fp, code, msg, headers, newurl)
            if new is not None:
                new.remove_header("Authorization")
            return new

    opener = urllib.request.build_opener(NoAuthRedirect)

    def call(method, path, body=None, ctype=None):
        req = urllib.request.Request(path if path.startswith("http") else AUPHONIC + path, data=body, method=method,
                                     headers={**hdr, **({"Content-Type": ctype} if ctype else {})})
        try:
            with opener.open(req, timeout=600) as r:
                return r.read()
        except urllib.error.HTTPError as e:
            die(f"Auphonic {method} {path.split('?')[0]}: HTTP {e.code} {e.reason} ({e.read()[:300].decode(errors='ignore')})")
        except urllib.error.URLError as e:
            die(f"Auphonic unreachable: {e.reason}")

    # 1. create the production with every setting inline (no preset in the account), 2. upload, 3. start
    alg = dict(AUPHONIC_ALGORITHMS, loudnesstarget=round(target))
    spec = {"metadata": {"title": f"reelkit voice {time.strftime('%Y-%m-%d %H:%M')}"},
            "output_files": [{"format": "wav", "ending": "wav"}], "algorithms": alg}
    uid = json.loads(call("POST", "/productions.json", json.dumps(spec).encode(), "application/json"))["data"]["uuid"]
    b = uuid.uuid4().hex
    body = (f'--{b}\r\nContent-Disposition: form-data; name="input_file"; filename="{pathlib.Path(src).name}"\r\n'
            f'Content-Type: audio/wav\r\n\r\n').encode() + pathlib.Path(src).read_bytes() + f"\r\n--{b}--\r\n".encode()
    print("auphonic: uploading", flush=True)
    call("POST", f"/production/{uid}/upload.json", body, f"multipart/form-data; boundary={b}")
    call("POST", f"/production/{uid}/start.json")
    t0 = time.time()
    while True:
        d = json.loads(call("GET", f"/production/{uid}.json"))["data"]
        st = d.get("status_string") or str(d.get("status"))
        if d.get("status") == 3 or st.lower() == "done":
            break
        if d.get("status") in (2, 9, 11) or st.lower() in ("error", "incomplete"):
            die(f"Auphonic production {uid}: {st}: {d.get('error_message') or d.get('warning_message') or ''}")
        if time.time() - t0 > 1800:
            die(f"Auphonic production {uid} still {st} after 30 min; check it on the site")
        print(f"auphonic: {st}", flush=True)
        time.sleep(10)
    outs = [o for o in d.get("output_files", []) if o.get("download_url")]
    if not outs:
        die(f"Auphonic production {uid} finished with no output file")
    pathlib.Path(dst).write_bytes(call("GET", outs[0]["download_url"]))
    return uid


def _envelope(path, rate=100):
    """RMS per 1/rate s of a file, as a list (mono, 8 kHz decode)."""
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(path), "-ac", "1", "-ar", "8000", "-f", "s16le", "-"],
                         capture_output=True, check=True).stdout
    a = array.array("h"); a.frombytes(raw[: len(raw) // 2 * 2])
    n = 8000 // rate
    return [math.sqrt(sum(x * x for x in a[i:i + n]) / n) for i in range(0, len(a) - n + 1, n)]


def _find_offset(src, out):
    """Seconds into `out` where `src` starts: the best normalized match of the loudness envelopes."""
    a, b = _envelope(src), _envelope(out)
    ma = sum(a) / len(a); a = [x - ma for x in a]
    best, at = -2.0, 0
    for k in range(0, len(b) - len(a) + 1):
        w = b[k:k + len(a)]; mw = sum(w) / len(w)
        num = sum(x * (y - mw) for x, y in zip(a, w))
        den = math.sqrt(sum(x * x for x in a) * sum((y - mw) ** 2 for y in w)) or 1.0
        if num / den > best:
            best, at = num / den, k
    if best < 0.5:
        die(f"Auphonic output: couldn't find the voice in it (best match {best:.2f}); check the production on the site")
    return at / 100


def _process(src, dst, provider, preset, target, length):
    """src: a 48 kHz mono WAV. Writes dst: stereo 24-bit at the target loudness, exactly `length` seconds."""
    with tempfile.TemporaryDirectory() as tmp:
        proc = pathlib.Path(tmp) / "proc.wav"
        gate = ""
        if provider == "local":
            ffmpeg("-i", src, "-af", f"{CLEAN},{eq_chain(preset)},{DYN}", "-c:a", "pcm_f32le", proc)
            gate = GATE + ","
        elif provider == "auphonic":
            raw = pathlib.Path(tmp) / "auphonic.wav"
            _auphonic(src, raw, target)
            # the free plan adds a jingle (seen before the voice): find the voice in the output and keep only that
            n_in, n_out = probe(src)["duration"], probe(raw)["duration"]
            at = _find_offset(src, raw) if n_out > n_in + 0.05 else 0.0
            if n_out > n_in + 0.05:
                print(f"auphonic: dropped {n_out - n_in:.2f} s of jingle (voice found at {at:.2f} s)", flush=True)
            ffmpeg("-ss", f"{at:.3f}", "-i", raw, "-t", f"{n_in:.6f}", "-ac", "1", "-ar", "48000", "-c:a", "pcm_f32le", proc)
        elif provider == "none":
            proc = src
        else:
            die(f"audio provider {provider!r}: use local, auphonic or none")
        gain = round(target - loudness(proc)["I"], 2)
        ffmpeg("-i", proc, "-af", f"volume={gain}dB,{gate}{tp_limit(-1.0)},apad=whole_dur={length:.6f},atrim=end={length:.6f}",
               "-ac", "2", "-ar", "48000", "-c:a", "pcm_s24le", dst)
    return gain


def _extract(src, dst, ss=None, dur=None):
    cut = (["-ss", f"{ss:.3f}"] if ss is not None else []) + (["-t", f"{dur:.3f}"] if dur is not None else [])
    ffmpeg(*cut, "-i", src, "-vn", "-ac", "1", "-ar", "48000", "-c:a", "pcm_f32le", dst)


def voice(root=None, provider=None, preset=None):
    """work/audio/voice.wav from the A-cut audio. An earlier voice.wav moves to voice_<time>.wav first."""
    p = paths(root)
    s = settings(p.reel)
    provider, preset = provider or s["provider"], PRESET_ALIASES.get(str(preset).lower(), preset) if preset else s["preset"]
    if not p.acut.exists():
        die(f"no A-cut at {p.acut}; run the A-cut first")
    if provider == "auphonic":
        auphonic_key()
    elif provider == "local":
        eq_chain(preset)          # an unknown preset stops here, before anything is written
    p.audio.mkdir(parents=True, exist_ok=True)
    out = p.audio / "voice.wav"
    acut = acut_audio(p)
    length = probe(acut)["audio"]["duration"]
    t0 = time.time()
    with tempfile.TemporaryDirectory() as tmp:
        src, new = pathlib.Path(tmp) / "acut.wav", pathlib.Path(tmp) / "voice.wav"
        _extract(acut, src)
        gain = _process(src, new, provider, preset, s["voice_lufs"], length)
        if out.exists():
            old = p.audio / f"voice_{time.strftime('%Y-%m-%d_%H-%M-%S', time.localtime(out.stat().st_mtime))}.wav"
            os.rename(out, old)
            print(f"kept the previous voice as {old.name}")
        shutil.move(new, out)
    m = loudness(out)
    return {"voice": str(out), "source": str(acut), "provider": provider, "preset": preset if provider == "local" else None, "gain_db": gain,
            "I": m["I"], "TP": m["TP"], "length_change_s": round(probe(out)["duration"] - length, 4),
            "seconds": round(time.time() - t0, 1), "next": "reelkit verify audio"}


def preview(root=None, seconds=10.0):
    """review/voice-preview.wav: 10 s of the A-cut as it is, then the same 10 s through each bundled preset
    (natural, broadcast), 1 s of silence between, all at the voice target. For Stop 1, before the user picks."""
    p = paths(root)
    s = settings(p.reel)
    acut = acut_audio(p)
    D = probe(acut)["audio"]["duration"]
    ss = 0.0 if D <= seconds * 2 else round(D / 3, 2)
    dur = min(seconds, D - ss)
    order = [("as recorded", "none", None), ("natural", "local", "natural"), ("broadcast", "local", "broadcast")]
    p.review.mkdir(parents=True, exist_ok=True)
    out = p.review / "voice-preview.wav"
    with tempfile.TemporaryDirectory() as tmp:
        tmp = pathlib.Path(tmp)
        src = tmp / "src.wav"
        _extract(acut, src, ss, dur)
        parts = []
        for k, (label, prov, pre) in enumerate(order):
            f = tmp / f"{k}.wav"
            _process(src, f, prov, pre, s["voice_lufs"], dur)
            parts.append(f)
        ins = sum((["-i", str(f)] for f in parts), [])
        gap = "aevalsrc=0:c=stereo:s=48000:d=1"
        fc = ";".join(f"{gap}[g{k}]" for k in range(len(parts) - 1)) + ";" + \
             "".join(f"[{k}:a]" + (f"[g{k}]" if k < len(parts) - 1 else "") for k in range(len(parts))) + \
             f"concat=n={2 * len(parts) - 1}:v=0:a=1[a]"
        ffmpeg(*ins, "-filter_complex", fc, "-map", "[a]", "-c:a", "pcm_s24le", out)
    at, marks = 0.0, []
    for label, *_ in order:
        marks.append(f"{at:.1f} s: {label}")
        at += dur + 1
    return {"preview": str(out), "from_acut_s": ss, "order": marks,
            "ask": "play it, then pick the preset (profile or reel.json audio.preset); auphonic is not in the preview"}


# ---------- 2 and 3. stems ----------

def sfx_stem(events, length, voice_i, under_db, out):
    """One stereo track: each event (t, name, gain_db extra) at voice_i - under_db + the sound's trim, peaks capped
    at -8 dBFS. Sets e["gain_db_applied"] and e["under_db"] (the margin it was placed at) on each event."""
    from .core import sfx_path
    from .sfx import trim_db
    if not events:
        return None
    ins, parts = [], []
    for k, e in enumerate(events):
        f = sfx_path(e["name"])
        L, pk = sound_level(f)
        want = voice_i - under_db + trim_db(e["name"]) + e.get("gain_db", 0)
        g = min(want - L, SFX_MAX_PEAK - pk)
        e["gain_db_applied"], e["under_db"] = round(g, 2), round(voice_i - (L + g), 2)
        ins += ["-i", str(f)]
        parts.append(f"[{k}:a]aformat=sample_fmts=fltp:sample_rates=48000:channel_layouts=stereo,volume={g:.2f}dB,"
                     f"adelay={round(e['t'] * 1000)}:all=1[s{k}]")
    n = len(events)
    fc = ";".join(parts) + ";" + "".join(f"[s{k}]" for k in range(n)) + \
        (f"amix=inputs={n}:normalize=0:dropout_transition=0," if n > 1 else "anull,") + \
        f"apad=whole_dur={length:.6f},atrim=end={length:.6f}[o]"
    script = pathlib.Path(out).with_suffix(".filter.txt")      # long filter graphs go in a file (Windows command-line limit)
    script.write_text(fc)
    try:
        ffmpeg(*ins, "-/filter_complex", script, "-map", "[o]", "-c:a", "pcm_f32le", out)
    finally:
        script.unlink(missing_ok=True)
    return pathlib.Path(out)


def music_stem(music, voice_file, length, voice_i, s, out):
    """The music file looped to length, music_level under the voice, ducked music_duck dB under speech."""
    music = pathlib.Path(str(music)).expanduser()
    if not music.is_file():
        die(f"audio.music {music}: no such file")
    L = loudness(music)["I"]
    g = voice_i - float(s["music_level"]) - L
    ratio = 8
    thr = 10 ** ((voice_i - float(s["music_duck"]) * ratio / (ratio - 1)) / 20)     # about music_duck dB of reduction at voice level
    fade = max(0.0, length - 1.5)
    ffmpeg("-stream_loop", "-1", "-i", music, "-i", voice_file, "-filter_complex",
           f"[0:a]atrim=end={length:.6f},aformat=sample_fmts=fltp:sample_rates=48000:channel_layouts=stereo,volume={g:.2f}dB,"
           f"afade=t=in:d=0.5,afade=t=out:st={fade:.3f}:d=1.5[m];[1:a]aformat=sample_fmts=fltp:sample_rates=48000:channel_layouts=stereo[v];"
           f"[m][v]sidechaincompress=threshold={thr:.5f}:ratio={ratio}:attack=20:release=400:makeup=1,"
           f"apad=whole_dur={length:.6f},atrim=end={length:.6f}[o]", "-map", "[o]", "-c:a", "pcm_f32le", out)
    return {"file": str(out), "gain_db": round(g, 2), "source_lufs": L}


# ---------- 4. mix ----------

def mix(voice_file, out, sfx=None, music=None):
    """voice + SFX + music, summed with no processing (32-bit float, so nothing clips before the master)."""
    ins = [f for f in (voice_file, sfx, music) if f]
    fc = ";".join(f"[{k}:a]aformat=sample_fmts=fltp:sample_rates=48000:channel_layouts=stereo[a{k}]" for k in range(len(ins)))
    fc += ";" + "".join(f"[a{k}]" for k in range(len(ins))) + \
        (f"amix=inputs={len(ins)}:normalize=0:duration=first:dropout_transition=0[o]" if len(ins) > 1 else "anull[o]")
    ffmpeg(*sum((["-i", str(f)] for f in ins), []), "-filter_complex", fc, "-map", "[o]", "-c:a", "pcm_f32le", out)
    return pathlib.Path(out)


# ---------- 5. master ----------

def master(src, outbase, target=None, ceiling=None, video=None):
    """35 Hz high-pass -> fixed gain to target -> 4x-oversampled limiter at the true-peak ceiling.
    Writes <outbase>.wav (24-bit) and <outbase>.mp4 (video copied from `video`, else from src, + 320k AAC)."""
    s = settings()
    target = s["master_lufs"] if target is None else target
    ceiling = s["true_peak"] if ceiling is None else ceiling
    outbase = str(outbase)
    for ext in (".wav", ".mp4"):
        if pathlib.Path(outbase + ext).exists():
            die(f"{outbase}{ext} exists")
    gain = round(target - loudness(src, pre=HP)["I"], 2)
    for _ in range(3):     # the limiter takes a little loudness off a peaky mix: add it back, at most twice
        ffmpeg("-i", src, "-vn", "-af", f"{HP},volume={gain}dB,{tp_limit(ceiling)}", "-c:a", "pcm_s24le", outbase + ".wav")
        short = target - loudness(outbase + ".wav")["I"]
        if abs(short) <= 0.2:
            break
        gain = round(gain + short, 2)
    vsrc = video or (src if "video" in probe(src) else None)
    rep = {"gain_db": gain, "wav": loudness(outbase + ".wav")}
    if vsrc:
        # AAC pads its last packet, so -shortest alone can leave audio past the last frame (a black end on some players):
        # end the audio 60 ms before the video, with a short fade
        vd = (probe(vsrc).get("video") or {}).get("duration") or probe(vsrc)["duration"]
        end = max(0.1, vd - 0.06)          # one AAC packet (21 ms) plus its priming, with room
        ffmpeg("-i", vsrc, "-i", outbase + ".wav", "-map", "0:v", "-map", "1:a", "-c:v", "copy",
               "-af", f"atrim=end={end:.3f},afade=t=out:st={end - 0.03:.3f}:d=0.03", "-c:a", "aac", "-b:a", "320k",
               "-ar", "48000", "-movflags", "+faststart", outbase + ".mp4")   # no -shortest: it would cut the video to the trimmed audio
        rep["mp4"] = loudness(outbase + ".mp4")
    m = rep.get("mp4") or rep["wav"]
    rep["ok"] = abs(m["I"] - target) <= MASTER_TOL and m["TP"] <= ceiling
    rep["targets"] = f"I {target} ± {MASTER_TOL} LUFS, TP <= {ceiling} dBTP on the encoded file, LRA reported (spoken word near 4.5 to 5 is fine)"
    return rep


# ---------- the two-sided SFX check ----------

def _read_mono(path):
    with wave.open(str(path)) as w:
        sr = w.getframerate()
        return sr, array.array("h", w.readframes(w.getnframes()))


def sfx_check(mix_file, voice_file, events, sfx_file=None, voice_i=None, win=0.25):
    """Each event: audible (>= 10 dB over the residue just before it, and above -45 dB), from the mix minus the voice;
    and, with the SFX stem, how far under the voice it sits (max momentary loudness over the sound vs the voice's
    integrated loudness), to compare with the margin it was placed at (e["under_db"], target ± 3 dB).
    Use the summed mix (work/renders/mix_*.wav): a limited file doesn't cancel against the voice."""
    with tempfile.TemporaryDirectory() as tmp:
        res = pathlib.Path(tmp) / "sfx_only.wav"
        ffmpeg("-i", mix_file, "-i", voice_file, "-filter_complex",
               "[0:a]aformat=sample_rates=48000:channel_layouts=mono[a];[1:a]aformat=sample_rates=48000:channel_layouts=mono,volume=-1[b];"
               "[a][b]amix=inputs=2:normalize=0[d]", "-map", "[d]", "-c:a", "pcm_s16le", res)
        sr, x = _read_mono(res)

    def rms(t0, t1):
        a, b = max(0, int(t0 * sr)), min(len(x), int(t1 * sr))
        if b <= a:
            return -120.0
        s = sum(v * v for v in x[a:b]) / (b - a)
        return round(10 * math.log10(s / 32768 ** 2) if s else -120.0, 1)

    mom = momentary(sfx_file)[0] if sfx_file else None
    if mom is not None and voice_i is None:
        voice_i = stereo_i(voice_file)
    rows = []
    for e in sorted(events, key=lambda e: e["t"]):
        t = e["t"]
        at = rms(t, t + win)
        before = min(rms(t - d, t - d + win) for d in (0.5, 1.0, 1.5))   # quietest nearby window: another effect may sit 0.5 s back
        row = {"t": round(t, 2), "sfx": e["name"], "db": at, "before_db": before, "audible": at - before >= 10 and at > -45}
        if mom is not None:
            from .core import sfx_path
            ln = probe(sfx_path(e["name"]))["duration"]
            m = max((v for tt, v in mom if t + 0.1 <= tt <= t + min(ln, 0.4) + 0.4), default=-120.0)
            row["under_db"] = round(voice_i - m, 1)
            # another sound inside this one's window (a whoosh 0.3 s before a typing start) is measured with it:
            # the margin can't be told apart, so it is reported, not judged
            near = [o["name"] for o in events if o is not e and t - 1.0 < o["t"] < t + min(ln, 0.4) + 0.4]
            if near:
                row["overlaps"] = near
            elif e.get("under_db") is not None:
                row["target_under_db"] = e["under_db"]
                row["margin_ok"] = abs(row["under_db"] - e["under_db"]) <= 3
        rows.append(row)
    return rows
