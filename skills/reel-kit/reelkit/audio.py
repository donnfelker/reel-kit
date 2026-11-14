"""Audio: dialogue loudness on the A-cut, measurement, SM7B voice EQ, the Instagram master, SFX audibility.
Targets and reasons: skills/talking-head/references/audio.md
"""
import array, math, pathlib, re, tempfile, wave
from .core import STATE, THR, die, ffmpeg, ffmpeg_stderr, probe

SM7B = (THR / "scripts/sm7b_eq.txt").read_text().strip()
LIMIT_48K = "alimiter=limit=0.841:attack=5:release=50:level=disabled"
TP_LIMIT = "aresample=192000,alimiter=limit=0.794:attack=5:release=60:level=disabled,aresample=48000"   # true-peak safe


def loudness(path, ss=None, to=None, pre=None):
    """Integrated loudness, loudness range and true peak (ebur128 on the decoded audio)."""
    args = (["-ss", ss] if ss is not None else []) + (["-to", to] if to is not None else []) + ["-i", path]
    af = (pre + "," if pre else "") + "ebur128=peak=true"
    err = ffmpeg_stderr(*args, "-vn", "-af", af, "-f", "null", "-")
    summary = err[err.rfind("Summary:"):]
    g = lambda k: float(re.search(rf"{k}:\s+(-?[\d.]+|-inf)", summary).group(1).replace("-inf", "-120"))
    return {"I": g("I"), "LRA": g("LRA"), "TP": g("Peak")}


def dialogue_norm(src, dst, fixed=False, target=-14.0):
    """Working level for the A-cut. fixed=True (retakes from other clips, per-segment gains): one gain + limiter,
    so matched segments keep their relative levels. Otherwise loudnorm. Always trims audio under the video length
    (audio longer than video leaves a black last frame)."""
    p = probe(src)
    vd, ad = p["video"]["duration"], p["audio"]["duration"]
    if fixed:
        af = f"volume={round(target - loudness(src)['I'], 2)}dB,{LIMIT_48K}"
    else:
        af = f"loudnorm=I={target}:TP=-1.5:LRA=11"
    if ad > vd - 0.005:
        af += f",atrim=end={vd - 0.01:.3f},afade=t=out:st={vd - 0.06:.3f}:d=0.05"
    ffmpeg("-i", src, "-c:v", "copy", "-af", af, "-ar", "48000", "-c:a", "aac", "-b:a", "192k", dst)
    q = probe(dst)
    if q["audio"]["duration"] > q["video"]["duration"] + 0.001:
        die(f"{dst}: audio still longer than video ({q['audio']['duration']} > {q['video']['duration']})")
    return pathlib.Path(dst)


def master(src, outbase, target=-14.5, eq=False):
    """Instagram master: [SM7B EQ] -> 35 Hz high-pass -> fixed gain to target -> 4x oversampled limiter.
    Writes <outbase>.wav (24-bit) and <outbase>.mp4 (video copied, 320k AAC). Feed it the raw HyperFrames mix."""
    outbase = str(outbase)
    for ext in (".wav", ".mp4"):
        if pathlib.Path(outbase + ext).exists():
            die(f"{outbase}{ext} exists")
    pre = (SM7B + "," if eq else "") + "highpass=f=35:poles=2"
    gain = round(target - loudness(src, pre=pre)["I"], 2)
    ffmpeg("-i", src, "-vn", "-af", f"{pre},volume={gain}dB,{TP_LIMIT}", "-c:a", "pcm_s24le", outbase + ".wav")
    ffmpeg("-i", src, "-i", outbase + ".wav", "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac", "-b:a", "320k",
           "-ar", "48000", "-movflags", "+faststart", outbase + ".mp4")
    rep = {"gain_db": gain, "wav": loudness(outbase + ".wav"), "mp4": loudness(outbase + ".mp4")}
    m = rep["mp4"]
    rep["ok"] = -15.05 <= m["I"] <= -13.95 and m["TP"] <= -1.4
    rep["targets"] = "I -14 to -15 LUFS, TP <= -1.5 dBTP, LRA 5 to 8 (spoken word near 4.5 to 5 is fine; don't expand it)"
    return rep


def bands(path, ss=None, to=None):
    """Band RMS for tone matching (lows, 400 Hz, 5 kHz, air)."""
    out = {}
    for k, f in {"low": "lowpass=f=120", "400": "bandpass=f=400:width_type=o:w=1",
                 "5k": "bandpass=f=5000:width_type=o:w=1", "air": "highpass=f=10000"}.items():
        args = (["-ss", ss] if ss is not None else []) + (["-to", to] if to is not None else [])
        err = ffmpeg_stderr(*args, "-i", path, "-vn", "-af", f"{f},astats=metadata=0", "-f", "null", "-")
        out[k] = float(re.findall(r"RMS level dB:\s+(-?[\d.]+|-inf)", err)[-1].replace("-inf", "-120"))
    return out


def sfx_check(mix, voice, events, win=0.25):
    """Subtract the voice from the raw mix and measure each effect against the residue just before it.
    events: [(time, name)]. Use the raw HyperFrames mix: a limited file doesn't cancel."""
    with tempfile.TemporaryDirectory() as tmp:
        res = pathlib.Path(tmp) / "sfx_only.wav"
        ffmpeg("-i", mix, "-i", voice, "-filter_complex",
               "[0:a]aformat=sample_rates=48000:channel_layouts=mono[a];[1:a]aformat=sample_rates=48000:channel_layouts=mono,volume=-1[b];"
               "[a][b]amix=inputs=2:normalize=0[d]", "-map", "[d]", "-c:a", "pcm_s16le", res)
        with wave.open(str(res)) as w:
            sr = w.getframerate()
            x = array.array("h", w.readframes(w.getnframes()))

    def rms(t0, t1):
        a, b = max(0, int(t0 * sr)), min(len(x), int(t1 * sr))
        if b <= a:
            return -120.0
        s = sum(v * v for v in x[a:b]) / (b - a)
        return round(10 * math.log10(s / 32768 ** 2) if s else -120.0, 1)

    rows = []
    for t, name in sorted(events):
        at = rms(t, t + win)
        before = min(rms(t - d, t - d + win) for d in (0.5, 1.0, 1.5))   # quietest nearby window: another effect may sit 0.5 s back
        rows.append({"t": round(t, 2), "sfx": name, "db": at, "before_db": before, "audible": at - before >= 10 and at > -45})
    return rows


SFX_PEAK = -15.7   # every SFX is peak-normalized here and plays at data-volume 1


def sfx_add(src, name, ss=None, to=None, source=None):
    """Trim, convert to 48 kHz mono 16-bit WAV, peak-normalize to -15.7 dBFS and save as $STATE/sfx/<name>.wav.
    Never overwrites: pick a new name. Logs the source and license in sfx/SOURCES.md."""
    import re as _re, time
    if not _re.fullmatch(r"[a-z0-9][a-z0-9_-]*", name):
        die("SFX names are lowercase letters, digits, - and _ (they become the key in scenes.json)")
    d = STATE / "sfx"; d.mkdir(parents=True, exist_ok=True)
    dst = d / f"{name}.wav"
    if dst.exists():
        die(f"{dst} exists; pick a new name")
    cut = (["-ss", str(ss)] if ss else []) + (["-to", str(to)] if to else [])
    tmp = d / f".{name}.tmp.wav"
    ffmpeg(*cut, "-i", src, "-vn", "-ac", "1", "-ar", "48000", "-c:a", "pcm_s16le", tmp)
    err = ffmpeg_stderr("-i", tmp, "-af", "volumedetect", "-f", "null", "-")
    peak = float(_re.search(r"max_volume:\s*(-?[\d.]+) dB", err).group(1))
    ffmpeg("-i", tmp, "-af", f"volume={SFX_PEAK - peak:.2f}dB", "-c:a", "pcm_s16le", dst)
    tmp.unlink()
    log = d / "SOURCES.md"
    if not log.exists():
        log.write_text("# SFX sources\n\n| name | source | added |\n|---|---|---|\n")
    with log.open("a") as f:
        f.write(f"| {name} | {source or 'unknown: add the URL and license'} | {time.strftime('%Y-%m-%d')} |\n")
    return {"name": name, "file": str(dst), "gain_db": round(SFX_PEAK - peak, 2), "duration": probe(dst)["duration"]}
