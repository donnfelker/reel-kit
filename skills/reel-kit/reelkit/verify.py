"""`reelkit verify <stage>`: deterministic checks that gate every stop. Writes review/checks-<stage>.json (a list of
{name, value, target, pass} rows; a row that can't run yet has "skipped" with the reason and pass null), prints the
table, and exits 1 when any row fails.

Levels (--checks, else reel.json "checks", else the style's, else the profile's, else full):
  full       every row
  essential  rows that need no extra decode (files, counts, transcripts, stream lengths) + the final-file rows
  off        only the final-file rows (loudness, true peak, length, resolution) on render, master and deliver
Each file is decoded once: one ffmpeg pass runs blackdetect, freezedetect, silencedetect and ebur128 together.
"""
import json, math, pathlib, re, sys, time
from .core import FPS, H, W, die, dump, load, paths, probe, profile
from . import qa

STAGES = ("ingest", "acut", "captions", "audio", "storyboard", "build", "master", "render", "thumbnail", "deliver")
LEVELS = ("full", "essential", "off")

# Loudness targets come from the audio settings (audio.DEFAULTS, profile "audio", reel.json "audio"): see targets().
MAX_LEN = 180.0                               # Reels and Shorts both cap at 3 min
NOISE_MAX = -55.0
BLACK = "blackdetect=d=0.1:pix_th=0.10"


class Skip(Exception):
    pass


class Run:
    def __init__(self, level):
        self.level, self.rows = level, []

    def want(self, tier):
        return tier == "final" or self.level == "full" or (tier == "essential" and self.level == "essential")

    def check(self, name, target, fn, tier="full"):
        """fn() returns (value, pass). It raises Skip("why") when the row can't run yet."""
        if not self.want(tier):
            return self.skip(name, target, f"checks: {self.level}")
        try:
            value, ok = fn()
        except Skip as e:
            return self.skip(name, target, str(e))
        self.rows.append({"name": name, "value": round(value, 2) if isinstance(value, float) else value, "target": target, "pass": bool(ok)})

    def skip(self, name, target, why):
        self.rows.append({"name": name, "value": None, "target": target, "pass": None, "skipped": why})


# ---------- one decode per file ----------

_SCANS = {}


def scan(path, freeze=None, silence=False, astats=False):
    """One ffmpeg pass: black and frozen spans (when freeze is a duration), pauses, loudness and true peak."""
    key = (str(path), freeze, silence, astats)
    if key in _SCANS:
        return _SCANS[key]
    from .core import ffmpeg_stderr
    af = ",".join((["silencedetect=n=-40dB:d=0.3"] if silence else []) + (["astats=metadata=0"] if astats else []) + ["ebur128=peak=true"])
    vargs = ["-vf", f"{BLACK},freezedetect=n=-60dB:d={freeze}"] if freeze else ["-vn"]
    err = ffmpeg_stderr("-i", path, *vargs, "-af", af, "-f", "null", "-")
    summ = err[err.rfind("Summary:"):]
    g = lambda k: float(re.search(rf"{k}:\s+(-?[\d.]+|-inf)", summ).group(1).replace("-inf", "-120"))

    def pairs(a, b):
        st, en = [float(x) for x in re.findall(a, err)], [float(x) for x in re.findall(b, err)]
        return [(x, en[i] if i < len(en) else None) for i, x in enumerate(st)]     # None: runs to the end
    out = {"I": g("I"), "TP": g("Peak"), "LRA": g("LRA"),
           "black": pairs(r"black_start:([\d.]+)", r"black_end:([\d.]+)"),
           "freeze": pairs(r"freeze_start: ([\d.]+)", r"freeze_end: ([\d.]+)"),
           "silence": pairs(r"silence_start: (-?[\d.]+)", r"silence_end: ([\d.]+)")}
    if astats:
        pk = re.findall(r"Peak level dB:\s+(-?[\d.]+|-inf)", err)
        out["peak"] = float(pk[-1].replace("-inf", "-120")) if pk else None
    _SCANS[key] = out
    return out


def audio_scan(path):
    """Loudness from any pass already run on this file, else an audio-only pass."""
    return next((v for k, v in _SCANS.items() if k[0] == str(path)), None) or scan(path)


def spans(xs):
    return "; ".join(f"{a:.2f} to {'end' if b is None else f'{b:.2f}'}" for a, b in xs[:5])


# ---------- shared rows ----------

def expected_len(p):
    bj = p.project / "build.json"
    if bj.exists():
        return load(bj).get("duration")
    return p.reel.get("duration")


def targets(p, platform="instagram"):
    """(integrated LUFS, tolerance, true-peak ceiling) for a platform's master."""
    from . import audio
    i, tp = audio.master_target(audio.settings(p.reel), platform)
    return i, audio.MASTER_TOL, tp


def platform_of(f):
    return "youtube" if "_yt-master_" in pathlib.Path(f).name else "instagram"


def final_rows(r, f, D, pre="", tgt=(-14.0, 0.5, -1.0)):
    """The rows a platform rejects or turns down on: loudness, true peak, length, resolution. Always run."""
    MASTER_I, MASTER_I_TOL, TP_MAX = tgt
    def res():
        v = probe(f).get("video") or {}
        val = f"{v.get('width')}x{v.get('height')} @ {v.get('fps')} fps"
        return val, (v.get("width"), v.get("height")) == (W, H) and abs((v.get("fps") or 0) - FPS) < 0.01
    def length():
        d = round(probe(f)["duration"], 2)
        return d, d <= MAX_LEN and (D is None or abs(d - D) <= 0.15)
    a = lambda k: audio_scan(f)[k]
    r.check(pre + "integrated loudness (LUFS)", f"{MASTER_I} ± {MASTER_I_TOL}", lambda: (a("I"), abs(a("I") - MASTER_I) <= MASTER_I_TOL), "final")
    r.check(pre + "true peak (dBTP)", f"<= {TP_MAX}", lambda: (a("TP"), a("TP") <= TP_MAX), "final")
    r.check(pre + "length (s)", f"{D} ± 0.15, <= {MAX_LEN:g}" if D else f"<= {MAX_LEN:g}", length, "final")
    r.check(pre + "resolution", f"{W}x{H} @ {FPS} fps", res, "final")


def picture_rows(r, f, freeze_s, silence=False):
    """Black and frozen spans from the one video pass; last frame and stream lengths from qa.streams."""
    sc = lambda: scan(f, freeze_s, silence)
    r.check("no black frames (blackdetect)", "0 spans >= 0.1 s", lambda: (spans(sc()["black"]) or 0, not sc()["black"]))
    r.check("no frozen frames (freezedetect)", f"0 spans >= {freeze_s} s", lambda: (spans(sc()["freeze"]) or 0, not sc()["freeze"]))
    q = {}
    st = lambda: q.setdefault("s", qa.streams(f))
    r.check("last frame not black", "luma >= 20", lambda: (st()["last_frame_luma"], not st()["last_frame_black"]), "essential")
    r.check("audio <= video length", "audio_s <= video_s",
            lambda: (f"{st()['audio_s']} / {st()['video_s']}", st()["audio_le_video"]), "essential")


def newest(d, pattern):
    fs = sorted(pathlib.Path(d).glob(pattern), key=lambda x: x.stat().st_mtime) if pathlib.Path(d).is_dir() else []
    return fs[-1] if fs else None


def need(f, what):
    if not f or not pathlib.Path(f).exists():
        raise Skip(f"no {what}")
    return pathlib.Path(f)


# ---------- stages ----------

def v_ingest(r, p, f=None):
    from .ingest import sha256
    rows = p.reel.get("ingest") or []
    if not rows:
        return r.skip("raw clips recorded", "reel.json ingest rows", "reel.json has no ingest rows (folder made before `reelkit new`)")
    for x in rows:
        fp = p.root / x["file"]
        r.check(f"{x['file']}: present, size", f"{x['size']} bytes",
                lambda: (fp.stat().st_size if fp.exists() else "missing", fp.exists() and fp.stat().st_size == x["size"]), "essential")
        if fp.exists():
            r.check(f"{x['file']}: SHA-256", x["sha256"][:12] + "...", lambda: ((h := sha256(fp))[:12] + "...", h == x["sha256"]))
            r.check(f"{x['file']}: video and audio streams", "both", lambda: (
                "+".join(k for k in ("video", "audio") if k in probe(fp)), {"video", "audio"} <= set(probe(fp))), "essential")


def v_acut(r, p, f=None):
    from . import acut, transcript as tx
    f = pathlib.Path(f) if f else p.acut
    r.check("A-cut file", str(f.relative_to(p.root)) if f.is_relative_to(p.root) else str(f), lambda: ("present" if f.exists() else "missing", f.exists()), "essential")
    if not f.exists():
        return
    name = f.stem[:-5] if f.stem.endswith("-norm") else f.stem
    wj = next((x for x in (p.transcripts / f"{name}.words.json", p.transcripts / "acut.words.json") if x.exists()), None)
    kj = p.work / f"{name}.keep.json"
    kc = load(p.keep_config) if p.keep_config.exists() else {}

    def diff():
        need(wj, f"work/transcripts/{name}.words.json (run `reelkit transcribe` on the A-cut)")
        need(kj, f"work/{name}.keep.json (built before keep lists were saved)")
        k = load(kj)
        d = acut.check(p.root, {"inputs": k["inputs"]}, [(x["in"], x["start"], x["end"], x.get("gain_db", 0)) for x in k["keep"]], wj, f)
        if isinstance(d["word_diff"], str):
            raise Skip(d["word_diff"])
        m = d["word_diff"]["missing"]
        return (len(m) if not m else f"{len(m)}: {', '.join(m[:4])}"), not m
    r.check("word diff: missing words", "0", diff, "essential")

    def tail():
        ws = tx.load_words(need(wj, "A-cut words.json"))
        t = round(probe(f)["duration"] - ws[-1]["end"], 2) if ws else None
        return t, t is not None and 0.05 <= t <= 0.5
    r.check("tail after last word (s)", "0.05 to 0.5", tail, "essential")

    keep = (kc.get("silence") or {}).get("keep", 0.6)
    def pause():
        if kc.get("mode") == "paragraph":
            raise Skip("paragraph mode keeps pauses as recorded")
        # measure before loudnorm: a quiet clip raised 15 dB or more lifts its pauses above the -40 dB silence line
        pre = f.with_name(f.name.replace("-norm", ""))
        g = pre if pre != f and pre.exists() else f
        D = probe(g)["duration"]
        inner = [b - a for a, b in scan(g, None, silence=True)["silence"] if b is not None and a > 0.05 and b < D - 0.05]
        longest = round(max(inner, default=0), 2)
        cut = kj.exists() and len(load(kj)["keep"]) > len(kc.get("segments") or [])   # a silence was shortened
        # silencedetect also counts the quiet tail and onset of the words either side (under -40 dB), so a kept
        # pause measures up to about 0.1 s longer than the range the cut kept
        return longest, (keep - 0.05 <= longest <= keep + 0.1) if cut else longest <= keep + 0.1
    r.check("longest kept pause (s)", f"{keep} -0.05 / +0.1", pause)
    picture_rows(r, f, 1.0, silence=True)      # same pass as the pause row


def caption_errors(p, c):
    """Word errors between captions.json and the A-cut words (word_fixes applied, fillers dropped when hidden)."""
    import difflib
    from . import captions as C, transcript as tx
    got = [tx.norm(w if isinstance(w, str) else w.get("w") or w.get("text", "")) for g in c.get("groups", [])
           for w in (g.get("words") or str(g.get("text", "")).split())]
    name = p.acut.stem[:-5] if p.acut.stem.endswith("-norm") else p.acut.stem
    wj = need(next((x for x in (p.transcripts / f"{name}.words.json", p.transcripts / "acut.words.json") if x.exists()), None), "A-cut words.json")
    hide = (c.get("style") or {}).get("fillers") == "hidden"
    exp = [tx.norm(w["w"]) for w in C.spoken(tx.load_words(wj), p.reel.get("word_fixes"), hide)]
    err = sum(max(a2 - a1, b2 - b1) for op, a1, a2, b1, b2 in difflib.SequenceMatcher(None, exp, [g for g in got if g], autojunk=False).get_opcodes() if op != "equal")
    return err, err == 0


def v_captions(r, p, f=None):
    cj = pathlib.Path(f) if f else p.captions / "captions.json"
    r.check("captions.json", "present", lambda: ("present" if cj.exists() else "missing", cj.exists()), "essential")
    if not cj.exists():
        return
    c = load(cj)
    s, gs = c.get("style") or {}, c.get("groups") or []
    n = int(s.get("max_words") or 3)
    def over():
        bad = [g.get("text", "") for g in gs if len(g.get("words") or []) > n]
        return (len(bad) if not bad else f"{len(bad)}: {bad[0][:40]}"), not bad
    r.check("groups over max_words", f"0 (max_words {n})", over, "essential")
    def order():
        bad, prev = [], 0.0
        for g in gs:
            ws = [(w["s"], w["e"]) for w in g.get("words") or []]
            ok = g["s"] < g["e"] and g["s"] >= prev - 0.001 and all(a <= b for a, b in ws) and all(x[0] <= y[0] for x, y in zip(ws, ws[1:]))
            if not ok:
                bad.append(f"{g['s']:.2f} s")
            prev = g["e"]
        return (len(bad) if not bad else f"{len(bad)}: {', '.join(bad[:4])}"), not bad
    r.check("timings monotonic (no overlap, words in order)", "0 out of order", order, "essential")
    def inside():
        D = round(probe(need(p.acut, "A-cut"))["duration"], 3)
        if not gs:
            return "no groups", False
        a, b = gs[0]["s"], gs[-1]["e"]
        return f"{a:.2f} to {b:.2f} of {D:.2f} s", a >= 0 and b <= D
    r.check("groups inside the A-cut", "0 to A-cut length", inside, "essential")
    r.check("captions match the transcript (word errors)", "0", lambda: caption_errors(p, c), "essential")
    if c.get("srt"):
        srt = next((x for x in (p.captions / f"{p.slug}.srt", p.final_file(".srt")) if x.exists()), None)
        def has():
            if not srt:
                return "missing", False
            old = srt.stat().st_mtime < cj.stat().st_mtime - 1
            cues = srt.read_text().count(" --> ")
            return f"{srt.relative_to(p.root)}, {cues} cues" + (", older than captions.json" if old else ""), cues == len(gs) and not old
        r.check(f"{p.slug}.srt (delivery {s.get('delivery')})", f"{len(gs)} cues", has, "essential")
    else:
        r.skip(f"{p.slug}.srt", "present", f"delivery {s.get('delivery')}: no SRT asked for")


def v_audio(r, p, f=None):
    from . import audio
    v = pathlib.Path(f) if f else p.audio / "voice.wav"
    VOICE_I, VOICE_TOL = audio.settings(p.reel)["voice_lufs"], audio.VOICE_TOL
    names = [("length change vs A-cut (s)", "<= 1 frame (0.033)"), (f"voice loudness (LUFS)", f"{VOICE_I} ± {VOICE_TOL}"),
             ("noise floor in pauses (dBFS)", f"<= {NOISE_MAX}"), ("sample peak (dBFS)", "< 0")]
    if not v.exists():
        for n, t in names:
            r.skip(n, t, "no work/audio/voice.wav yet (run `reelkit voice`)")
        return
    def dur():
        d = round(abs(probe(v)["duration"] - probe(p.acut)["audio"]["duration"]), 3)
        return d, d <= 1 / FPS + 0.001
    r.check(names[0][0], names[0][1], dur, "essential")

    def sync():   # a provider that adds or shifts audio (Auphonic's jingle) keeps the length but moves the voice
        from .audio import _envelope
        a, b = _envelope(p.acut, 20)[:1200], _envelope(v, 20)[:1200]     # 50 ms steps, first 60 s
        def corr(k):
            x, y = (a[k:], b) if k >= 0 else (a, b[-k:])
            n = min(len(x), len(y)) - 1
            mx, my = sum(x[:n]) / n, sum(y[:n]) / n
            num = sum((x[i] - mx) * (y[i] - my) for i in range(n))
            den = math.sqrt(sum((x[i] - mx) ** 2 for i in range(n)) * sum((y[i] - my) ** 2 for i in range(n))) or 1
            return num / den
        lag = max(range(-200, 201), key=corr) / 20        # up to 10 s either way
        return lag, abs(lag) <= 0.05
    r.check("voice in sync with the A-cut (s)", "0 ± 0.05", sync, "essential")
    sc = lambda: scan(v, silence=True, astats=True)
    r.check(names[1][0], names[1][1], lambda: (sc()["I"], abs(sc()["I"] - VOICE_I) <= VOICE_TOL))

    def noise():
        from .core import ffmpeg_stderr
        sil = [(a + 0.05, b - 0.05) for a, b in sc()["silence"] if b is not None and b - a > 0.2]
        if not sil:
            raise Skip("no pauses of 0.3 s or more")
        expr = "+".join(f"between(t,{a:.3f},{b:.3f})" for a, b in sil[:40])
        err = ffmpeg_stderr("-i", v, "-af", f"asetnsamples=n=480,aselect='{expr}',astats=metadata=0", "-f", "null", "-")
        rms = re.findall(r"RMS level dB:\s+(-?[\d.]+|-inf)", err)
        val = float(rms[-1].replace("-inf", "-120")) if rms else -120.0
        return val, val <= NOISE_MAX
    r.check(names[2][0], names[2][1], noise)
    r.check(names[3][0], names[3][1], lambda: (sc()["peak"], sc()["peak"] is not None and sc()["peak"] < 0))


def v_storyboard(r, p, f=None):
    from .scenes import Reel
    box = {}
    def reel():
        if "r" not in box:
            try:
                box["r"] = Reel(p.root)
            except SystemExit as e:
                box["r"] = str(e.code)
        if isinstance(box["r"], str):
            raise Skip(box["r"])
        return box["r"]

    def val():
        try:
            rl = reel()
        except Skip as e:
            return str(e), False
        errs, _ = rl.validate()
        return (len(errs) if not errs else f"{len(errs)}: {errs[0]}"), not errs
    r.check("validate errors", "0", val, "essential")

    def title():
        import subprocess
        from .core import THR
        from . import title as T
        rl = reel()
        if T.style(rl) == "none":
            raise Skip("no title")
        py = p.work / ".venv/bin/python"
        if not py.exists():
            py = p.work / ".venv/Scripts/python.exe"
        if not py.exists():
            raise Skip("no work/.venv with opencv (reel-storyboard step 2 makes it)")
        from . import layout as L
        if rl.r.get("title_y") is None and (L.resolve(rl)["title"].get("slot") or "auto") in ("auto", "chest") and L.resolve(rl)["title"].get("y") is None:
            return "no title_y in reel.json", False
        y = L.title_y(rl)
        h = T.height(rl)
        x0, y0, x1, y1 = L.inside(L.resolve(rl)["zones"])
        cb = L.caption_box(rl)
        # every 2 s: `reelkit titlecheck` already sampled every 0.5 s; this re-checks the slot in the budget
        args = [str(py), str(THR / "scripts/title_safe_check.py"), str(rl.acut), "--title-h", str(h), "--every", "2",
                "--safe-top", str(L.title_top(L.resolve(rl)["zones"])), "--safe-bottom", str(y1), "--captions-top", str(cb["y"]), "--captions-h", str(cb["h"])]
        if T.exits(rl):
            args += ["--until", f"{rl.title_end:.2f}"]
        if T.style(rl) == "intro":
            args += ["--intro"]
        out = subprocess.run(args, capture_output=True, text=True)
        try:
            d = json.loads(out.stdout)
        except ValueError:
            raise Skip(f"title check did not run: {out.stderr.strip()[-200:]}")
        if "error" in d:
            raise Skip(d["error"])
        limit = d["head_top_min"] - 16
        above = d["safe_top"] <= y and y + h <= limit
        below = any(k != "top" and not k.startswith("top_") and y >= s["top"] and y + h <= y1 for k, s in d["slots"].items())
        return f"y {y} to {y + h}, head top {d['head_top_min']}", above or below
    r.check("title clears the head (titlecheck)", "inside a passing slot", title)

    def fresh(f, what):
        def fn():
            if not f.exists():
                return "missing", False
            old = p.scenes.exists() and f.stat().st_mtime < p.scenes.stat().st_mtime
            return ("older than scenes.json" if old else "present"), not old
        r.check(what, "present, newer than scenes.json", fn, "essential")
    fresh(p.contact_sheet, "contact sheet")
    fresh(p.storyboard_md, "storyboard.md")
    def zone_rows():
        from . import layout as L
        rl = reel()
        if "v" not in box:
            box["v"] = [x for x in L.check(L.elements(rl), L.resolve(rl)) if x["level"] == "error"]
        return box["v"]
    def outside():
        v = [x for x in zone_rows() if "overlaps" not in x["msg"]]
        return (f"{len(v)}: {v[0]['msg']}" if v else 0), not v
    def overlap():
        v = [x for x in zone_rows() if "overlaps" in x["msg"]]
        return (f"{len(v)}: {v[0]['msg']}" if v else 0), not v
    r.check("elements inside the platforms' safe zones", "0 outside", outside, "essential")
    r.check("no zone overlap", "0 overlaps", overlap, "essential")

    # The opener: something on screen changes early. With the style's "opener" set it is a rule (a template name: the
    # first plate uses it; "any": any change); without it the row only reports, so a plain talking-head open never blocks.
    from .style import get
    want, within = get(p.reel, "opener"), float(get(p.reel, "opener_within", 3.0))
    def opener():
        from . import title as T
        rl = reel()
        if not rl.sc:
            raise Skip("no scenes.json (talking head only): nothing to open with")
        first = min(rl.plates, key=lambda x: x["s"], default=None)
        hits = [f"plate {x['id']} at {x['s']:.1f} s" for x in rl.plates if x["s"] <= within]
        hits += [f"{x['kind']}{' punch-in' if x['kind'] == 'aroll' else ''} at {x['s']:.1f} s" for x in rl.scenes
                 if x["s"] <= within and (x["kind"] != "aroll" or x.get("zoom", 1) != 1)]
        hits += ["intro title"] if T.style(rl) == "intro" else []
        if want and want != "any":
            ok = bool(first) and first.get("template") == want and first["s"] <= within
            return (f"first plate {first['id']}: template {first.get('template')}, at {first['s']:.1f} s" if first else "no plates"), ok
        if not hits and not want:
            raise Skip(f"advisory: nothing changes on screen before {within:g} s; open with a hook plate, a punch-in or B-roll, or set the style's opener")
        return (hits[0] if hits else f"nothing before {within:g} s"), bool(hits)
    r.check("opener: the picture changes early", f"template {want} by {within:g} s" if want and want != "any" else f"a plate, B-roll, punch-in or intro title by {within:g} s", opener, "essential")
    r.skip("every claim has a picture or a note", "all", "judged on the contact sheet at the stop (not a code check)")


def v_build(r, p, f=None):
    pr = pathlib.Path(f) if f else p.project
    bj = pr / "build.json"
    def built():
        if not bj.exists():
            return "missing", False
        old = p.scenes.exists() and bj.stat().st_mtime < p.scenes.stat().st_mtime
        return ("older than scenes.json" if old else "present"), not old
    r.check("build.json", "present, newer than scenes.json", built, "essential")
    if not bj.exists():
        return
    b = load(bj)
    def plates():
        want = len(load(p.scenes).get("plates", [])) if p.scenes.exists() else 0
        return f"{len(b.get('plates', []))} of {want}", len(b.get("plates", [])) == want
    r.check("plates built vs scenes.json", "all", plates, "essential")

    def assets():
        miss = []
        for h in [pr / "index.html", *sorted((pr / "compositions").glob("*.html"))]:
            if h.exists():
                for s in re.findall(r'src="((?:\.\./)?assets/[^"]+)"', h.read_text()):
                    if not (h.parent / s).exists():
                        miss.append(s)
        return (len(miss) if not miss else f"{len(miss)}: {', '.join(miss[:3])}"), not miss
    r.check("missing local assets", "0", assets, "essential")
    def sfx_budget():
        if "sfx_budget" not in b:
            raise Skip("build.json from before the SFX budget (`reelkit build` again)")
        from .sfx import peak_density
        most = peak_density(b.get("sfx", []))
        over = b.get("sfx_over_budget")
        val = f"{most} at most in 10 s, {len(b.get('sfx_dropped', []))} dropped" + (f"; over from {over[0]} s" if over else "")
        return val, most <= b["sfx_budget"]
    r.check("SFX count within budget", f"<= {b.get('sfx_budget', 3)} per 10 s", sfx_budget, "essential")

    def hfcheck():
        from .render import check
        try:
            _, errs = check(pr)
        except SystemExit as e:
            raise Skip(f"hyperframes check did not run: {e.code}")
        except FileNotFoundError:
            raise Skip("npx not found (`reelkit doctor`)")
        return (len(errs) if not errs else f"{len(errs)}: {errs[0].get('code') or errs[0].get('message')}"), not errs
    r.check("HyperFrames check errors", "0", hfcheck)


def _master(p, f):
    m = pathlib.Path(f) if f else newest(p.renders, "*_ig-master_*.mp4") or newest(p.renders, "*-master_*.mp4")
    if not m or not m.exists():
        die(f"no master in {p.renders}; run `reelkit render` first or pass --file")
    return m


def v_master(r, p, f=None):
    m = _master(p, f)
    print(f"master: {m.name}")
    final_rows(r, m, expected_len(p), tgt=targets(p, platform_of(m)))

    box = {}
    def rows():
        if "rows" not in box:
            from .audio import sfx_check
            ts = re.search(r"_(\d{4}-\d\d-\d\d_\d\d-\d\d-\d\d)$", m.stem)
            b = load(need(p.project / "build.json", "build.json"))
            if not b.get("sfx"):
                raise Skip("no SFX in this build")
            if b.get("voice"):       # stems: the summed mix against voice.wav and the SFX stem
                mix = need(ts and m.with_name(f"mix_{ts.group(1)}.wav"), "summed mix beside the master (mix_<timestamp>.wav)")
                box["rows"] = sfx_check(mix, p.root / b["voice"], b["sfx"], b.get("sfx_stem") and p.root / b["sfx_stem"], b.get("voice_lufs"))
            else:
                mix = need(ts and m.with_name(f"mix_{ts.group(1)}.mp4"), "raw mix beside the master (mix_<timestamp>.mp4)")
                box["rows"] = sfx_check(mix, p.project / b["video"], b["sfx"])
        return box["rows"]

    def audible():
        rs = rows()
        bad = [f"{x['sfx']} at {x['t']}" for x in rs if not x["audible"]]
        return (f"{len(rs) - len(bad)} of {len(rs)}" + (f"; quiet: {', '.join(bad[:4])}" if bad else "")), not bad
    r.check("every SFX audible (>= 10 dB over residue)", "all", audible)

    def margin():
        rs = [x for x in rows() if "margin_ok" in x]
        if not rs:
            raise Skip("build made before SFX levels (`reelkit build` again)")
        bad = [f"{x['sfx']} at {x['t']}: {x['under_db']} vs {x['target_under_db']}" for x in rs if not x["margin_ok"]]
        ov = sum(1 for x in rows() if "overlaps" in x)
        return (f"{len(rs) - len(bad)} of {len(rs)}" + (f", {ov} overlapping not judged" if ov else "")
                + (f"; off: {', '.join(bad[:3])}" if bad else "")), not bad
    r.check("every SFX under the voice by its margin (dB)", "placed margin ± 3", margin)


def v_render(r, p, f=None):
    m = _master(p, f)
    print(f"render: {m.name}")
    D = expected_len(p)
    if r.want("full"):
        scan(m, 2.0)            # one pass for the picture rows and the loudness rows
    final_rows(r, m, D, tgt=targets(p, platform_of(m)))
    def frames():
        n = probe(m)["video"]["frames"]
        if not D:
            raise Skip("no duration in build.json or reel.json")
        return n, abs(n - round(D * FPS)) <= 1
    r.check("frame count", f"{round(D * FPS) if D else '?'} ± 1", frames, "essential")
    picture_rows(r, m, 2.0)      # a held plate can sit still for a second; 2 s frozen is a fault

    def caps():
        c = load(need(p.captions / "captions.json", "work/captions/captions.json (run `reelkit captions`)"))
        if c.get("burned") is False:
            raise Skip("captions are not burned in (style none or delivery srt)")
        return caption_errors(p, c)
    r.check("captions match the transcript (word errors)", "0", caps, "essential")
    flag = p.reel.get("ai_review", profile().get("ai_review", False))
    if flag:
        print("ai_review on: read the frame grid and contact sheet against the rubric in talking-head (advisory, never blocks)")


def v_deliver(r, p, f=None):
    from .ingest import _key
    from .style import get
    plats = get(p.reel, "platforms") or ["instagram"]
    keys = list(dict.fromkeys(_key(x) for x in plats))
    D = expected_len(p)
    r.check("final/README.md", "present", lambda: (("present" if (p.final / "README.md").exists() else "missing"), (p.final / "README.md").exists()), "final")
    for k in keys:
        mp4, txt = p.final_file(f"-{k}.mp4"), p.final_file(f"-{k}.txt")
        r.check(f"{mp4.name}", "present", lambda mp4=mp4: (("present" if mp4.exists() else "missing"), mp4.exists()), "final")
        r.check(f"{txt.name}", "present", lambda txt=txt: (("present" if txt.exists() else "missing"), txt.exists()), "essential")
        if mp4.exists():
            final_rows(r, mp4, D, pre=f"{k}: ", tgt=targets(p, k))
    cj = p.captions / "captions.json"
    if cj.exists() and load(cj).get("srt"):
        srt = p.final_file(".srt")
        r.check(srt.name, "present", lambda: (("present" if srt.exists() else "missing"), srt.exists()), "essential")
    else:
        r.skip(f"{p.slug}.srt", "present", "no captions.json, or its delivery is burned only")
    from .thumbnail import option
    names = [f"{p.slug}-cover.jpg"] + ([f"{p.slug}-thumb.jpg"] if "youtube" in keys else [])
    for n in names:
        if option(p.reel) == "none":
            r.skip(n, "present", "thumbnail option is none: the user sets it on the platform")
        else:
            r.check(n, "present", lambda n=n: (("present" if (p.final / n).exists() else "missing"), (p.final / n).exists()), "essential")


def v_thumbnail(r, p, f=None):
    from . import thumbnail as TB
    if TB.option(p.reel) == "none":
        r.skip("cover", "made", "thumbnail option is none: nothing is made")
        return
    tf = pathlib.Path(f) if f else p.work / "thumbnail/thumbnail.json"
    r.check("work/thumbnail/thumbnail.json", "present", lambda: (("present" if tf.exists() else "missing: run `reelkit thumbnail make`"), tf.exists()), "final")
    if not tf.exists():
        return
    tj = load(tf)
    kinds = [k for k in ("cover", "thumb") if k in tj]
    if TB.youtube(p) and "thumb" not in kinds:
        r.check("YouTube thumbnail made", "made", lambda: ("missing: run make again", False), "essential")
    for k in kinds:
        t = tj[k]
        fin = p.root / t["final"]
        def size(fin=fin, t=t):
            v = probe(need(fin, t["final"])).get("video") or {}
            return f"{v.get('width')}x{v.get('height')}", [v.get("width"), v.get("height")] == t["size"]
        r.check(f"{k}: {fin.name} size", "x".join(map(str, t["size"])), size, "final")
        def h200(t=t):
            px = t["font_px"] * TB.CAP * 200 / t["size"][0]
            return round(px, 1), px >= TB.RULE_PX
        r.check(f"{k}: text height at 200 px wide (px)", f">= {TB.RULE_PX}", h200, "essential")
    def grid():
        x, y, w, h = tj["cover"]["box"]
        gx, gy, gw, gh = tj["grid"]
        return f"y {y} to {y + h}, x {x} to {x + w}", gx <= x and x + w <= gx + gw and gy <= y and y + h <= gy + gh
    gx, gy, gw, gh = tj["grid"]
    r.check("cover: text inside the grid crop", f"y {gy} to {gy + gh}", grid, "essential")
    for label, fg, bg in tj["pairs"]:
        r.check(f"contrast: {label}", ">= 4.5", lambda fg=fg, bg=bg: (round(TB.contrast(fg, bg), 2), TB.contrast(fg, bg) >= 4.5), "essential")


# ---------- entry ----------

def level_of(arg, reel):
    from .style import get
    lv = arg or get(reel, "checks") or "full"
    if lv not in LEVELS:
        die(f"checks level {lv!r}: use {', '.join(LEVELS)}")
    return lv


def table(stage, rows, secs):
    def s(x):
        if x is None:
            return ""
        return f"{x:g}" if isinstance(x, float) else str(x)
    w = max([len(x["name"]) for x in rows] + [5])
    vw = min(48, max([len(s(x["value"])) for x in rows] + [5]))
    print(f"\n{'check':<{w}}  {'value':<{vw}}  {'target':<28}  result")
    for x in rows:
        res = "skip: " + x["skipped"] if x.get("skipped") else ("ok" if x["pass"] else "FAIL")
        print(f"{x['name']:<{w}}  {s(x['value'])[:vw]:<{vw}}  {s(x['target'])[:28]:<28}  {res}")
    n = lambda k: sum(1 for x in rows if x["pass"] is k)
    print(f"\nverify {stage}: {n(True)} passed, {n(False)} failed, {n(None)} skipped ({secs:.1f} s)")


def verify(stage, level=None, root=None, file=None):
    p = paths(root)
    lv = level_of(level, p.reel)
    r = Run(lv)
    t0 = time.time()
    globals()[f"v_{stage}"](r, p, file)
    secs = time.time() - t0
    p.review.mkdir(parents=True, exist_ok=True)
    out = p.review / f"checks-{stage}.json"
    dump(out, r.rows)
    table(stage, r.rows, secs)
    print(f"wrote {out.relative_to(p.root)} (checks: {lv})")
    return 1 if any(x["pass"] is False for x in r.rows) else 0
