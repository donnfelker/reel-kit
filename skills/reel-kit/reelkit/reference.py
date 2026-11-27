"""`reelkit reference <url|file>`: measure a reel whose look the user wants to match, and sample its frames.

Writes, in a video folder, work/reference/<name>/ (source video, captions, transcript, frames/, reference.json) and
review/reference-<name>-<n>.png (the reference sheet: sampled frames with their measures). Outside a video folder,
everything goes in --out (default ./reference-<name>/).

Measured with ffmpeg: cut cadence (scene score), shot looks (a rough A-roll versus other split), motion, frame colors,
loudness, a rough music-bed guess; words per minute, pauses and the hook from the transcript. Not measured: punch-ins
apart from jump cuts (both are "same-look cuts"), SFX. Claude reads the sheet for the rest (captions, title, plates).

`reelkit reference --compare <name>` (in a video folder): review/reference-<name>-compare.png, reference frames above
the user's A-cut at the same points (hook, then every fifth).
"""
import html, json, pathlib, re, shutil, statistics, subprocess
from . import core
from .core import CHROME, chrome_shot, die, dump, load, probe

CUT = 0.3            # scene score that counts as a hard cut (at 10 fps, 180 px wide)
PER_SEC = 2          # sampled frames per second, on top of one frame after every cut
MAX_FRAMES = 120
SAME_LOOK = 14       # shot-to-shot YUV distance under this: same camera and light (a jump cut or punch-in)
PER_PAGE = 18        # frames per sheet page (6 x 3)
RULE = "take the style, never the footage, logos or fonts"
VIDEO_EXTS = {".mp4", ".mov", ".webm", ".mkv", ".m4v", ".avi"}

# ---------- fetch ----------

ERRORS = [
    (r"confirm you.re not a bot|Sign in to confirm", "the site asked for a sign-in to prove this is not a bot; retry with --cookies-from-browser chrome (or safari, firefox)"),
    (r"Private video|members-only|login required|requires authentication|only available|empty media response|use --cookies", "the video is private or needs a login; retry with --cookies-from-browser chrome while logged in"),
    (r"Video unavailable|has been removed|does not exist|HTTP Error 404", "the video is unavailable or was removed"),
    (r"not available in your country|geo.?restrict", "the video is blocked in this region"),
    (r"Unsupported URL", "yt-dlp does not support this URL"),
    (r"name resolution|nodename nor servname|Connection refused|Network is unreachable|timed out|getaddrinfo", "no network connection to the site"),
]
BY_HAND = "Or save the video yourself (the site's download or a screen recording) and run `reelkit reference <file> --name <name>`."


def _ytdlp(args, cookies=None, timeout=900):
    exe = shutil.which("yt-dlp") or die("yt-dlp is not installed (`reelkit doctor` shows the install command). " + BY_HAND)
    r = subprocess.run([exe, *(["--cookies-from-browser", cookies] if cookies else []), *args], capture_output=True, text=True, timeout=timeout)
    if r.returncode:
        why = next((m for pat, m in ERRORS if re.search(pat, r.stderr, re.I)), None)
        last = (r.stderr.strip().splitlines() or [""])[-1][:300]
        die(f"yt-dlp: {why or 'failed (an old yt-dlp is the usual cause: `yt-dlp -U` or your package manager)'}. {BY_HAND}\n{last}")
    return r.stdout


def _pick_track(info, lang):
    """Human captions before automatic ones, in the wanted language (or the video's own)."""
    want = (lang or info.get("language") or "en").lower()
    base = want.split("-")[0]
    for kind, key in (("human", "subtitles"), ("auto", "automatic_captions")):
        langs = [l for l in (info.get(key) or {}) if l != "live_chat"]
        order = [l for l in langs if l.lower() == base + "-orig"] if kind == "auto" else []
        order += [l for l in langs if l.lower() in (want, base)] + [l for l in langs if l.lower().startswith(base + "-")]
        if order:
            return order[0], kind
    return None, None


def fetch(src, d, cookies=None, lang=None):
    """The source file and a captions file when there is one. A local file is read in place, never copied."""
    local = pathlib.Path(src).expanduser()
    if local.exists():
        if local.is_dir():
            die(f"{local} is a folder; pass a video file")
        side = [f for f in sorted(local.parent.glob(local.stem + "*")) if f.suffix.lower() in (".vtt", ".srt")]
        return {"source": str(local.resolve()), "url": None, "title": local.stem, "captions": str(side[0]) if side else None,
                "captions_kind": "sidecar" if side else None}
    if not re.match(r"https?://", src):
        die(f"{src} is not a file here or a URL")
    have = sorted(f for f in d.glob("source.*") if f.suffix.lower() in VIDEO_EXTS)
    info_f = d / "info.json"
    if info_f.exists():
        info = load(info_f)
    else:
        info = json.loads(_ytdlp(["-J", "--no-playlist", "--no-warnings", src], cookies, timeout=300))
        if info.get("_type") == "playlist":
            die("that link is a playlist; pass the link of one video")
        keep = ("id", "title", "uploader", "duration", "language", "webpage_url", "subtitles", "automatic_captions")
        info = {k: info.get(k) for k in keep}
        for k in ("subtitles", "automatic_captions"):       # keep the language list, not every format URL
            info[k] = {l: [] for l in (info.get(k) or {})}
        dump(info_f, info)
    if not have:
        out = _ytdlp(["-f", "bv*[height<=1080]+ba/b[height<=1080]/b", "--merge-output-format", "mp4", "--no-playlist", "--no-warnings",
                      "--no-progress", "--print", "after_move:filepath", "-o", str(d / "source.%(ext)s"), src], cookies)
        have = [pathlib.Path(l) for l in out.strip().splitlines() if l.strip() and pathlib.Path(l.strip()).exists()] or \
            sorted(f for f in d.glob("source.*") if f.suffix.lower() in VIDEO_EXTS)
        if not have:
            die(f"yt-dlp finished but no video is in {d}. {BY_HAND}")
    caps = sorted(f for f in d.glob("captions.*") if f.suffix.lower() in (".vtt", ".srt"))
    kind = info.get("captions_kind")
    if not caps:
        track, kind = _pick_track(info, lang)
        if track:
            flag = "--write-subs" if kind == "human" else "--write-auto-subs"
            _ytdlp([flag, "--skip-download", "--no-playlist", "--no-warnings", "--sub-langs", track, "--sub-format", "vtt/srt/best",
                    "-o", str(d / "captions.%(ext)s"), src], cookies, timeout=300)
            caps = sorted(f for f in d.glob("captions.*") if f.suffix.lower() in (".vtt", ".srt"))
            info["captions_kind"] = kind
            dump(info_f, info)
    return {"source": str(have[0]), "url": info.get("webpage_url") or src, "title": info.get("title") or "reference",
            "uploader": info.get("uploader"), "captions": str(caps[0]) if caps else None, "captions_kind": kind if caps else None}


# ---------- transcript ----------

TS = re.compile(r"(?:(\d+):)?(\d{1,2}):(\d{2})(?:[.,](\d{1,3}))?")


def _secs(text):
    m = TS.match(text.strip())
    if not m:
        return None
    h, mn, s, frac = m.groups()
    return int(h or 0) * 3600 + int(mn) * 60 + int(s) + (int(frac.ljust(3, "0")) / 1000 if frac else 0)


def parse_captions(path):
    """VTT or SRT -> [{start, end, text}]. Automatic captions repeat the last line at the top of each cue; that repeat is dropped."""
    text = pathlib.Path(path).read_text(errors="ignore").replace("\r\n", "\n").lstrip("﻿")
    segs, prev = [], []
    for block in re.split(r"\n{2,}", text):
        rows = block.strip("\n").split("\n")
        i = next((k for k, r in enumerate(rows) if "-->" in r), None)
        if i is None:
            continue
        a, b = rows[i].split("-->", 1)
        start, end = _secs(a), _secs(b.strip().split(" ")[0])
        if start is None or end is None:
            continue
        lines = [re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", "", l))).strip() for l in rows[i + 1:]]
        lines = [l for l in lines if l]
        k = next((n for n in range(min(len(prev), len(lines)), 0, -1) if prev[-n:] == lines[:n]), 0)
        new, prev = lines[k:], lines
        if new:
            segs.append({"start": round(start, 3), "end": round(end, 3), "text": " ".join(new)})
    return segs


def transcript(info, src, d, has_audio):
    """Platform or sidecar captions first, then Whisper (the kit's backends). Returns words with times, or None."""
    if info.get("captions"):
        words = []
        for s in parse_captions(info["captions"]):
            toks = s["text"].split()
            step = (s["end"] - s["start"]) / max(len(toks), 1)
            words += [{"w": t, "start": round(s["start"] + i * step, 3), "end": round(s["start"] + (i + 1) * step, 3)} for i, t in enumerate(toks)]
        return words, f"captions ({info.get('captions_kind')}, cue-level timing)"
    if not has_audio:
        return None, "no audio and no captions"
    from . import transcript as T
    if not T.backend():
        return None, "no captions and no Whisper installed (`reelkit doctor`)"
    wj = T.transcribe(src, outdir=d, name="transcript", force=False)
    return load(wj)["words"], "whisper (word-level timing)"


def speech_stats(words, how):
    if not words:
        return {"source": how}
    span = max(words[-1]["end"] - words[0]["start"], 0.1)
    gaps = [round(b["start"] - a["end"], 3) for a, b in zip(words, words[1:])]
    pauses = [g for g in gaps if g >= 0.3]
    hook = " ".join(w["w"] for w in words if w["start"] < words[0]["start"] + 3.0)
    return {"source": how, "words": len(words), "first_word": words[0]["start"], "speech_seconds": round(span, 2),
            "wpm": round(len(words) / span * 60), "pauses_over_0.3s": len(pauses),
            "pause_median": round(statistics.median(pauses), 2) if pauses else 0, "pause_longest": round(max(pauses), 2) if pauses else 0,
            "pauses_per_min": round(len(pauses) / span * 60, 1), "hook_first_3s": hook}


# ---------- video and audio measures ----------

def _stats(src):
    """Per frame at 10 fps: scene score, YUV means, saturation and frame-to-frame change (YDIF)."""
    r = subprocess.run(["ffmpeg", "-hide_banner", "-nostdin", "-loglevel", "error", "-i", str(src), "-an", "-vf",
                        "fps=10,scale=180:-2,select='gte(scene\\,0)',signalstats,metadata=print:file=-", "-f", "null", "-"],
                       capture_output=True, text=True)
    rows, cur = [], None
    for line in r.stdout.splitlines():
        m = re.match(r"frame:\d+\s+pts:\d+\s+pts_time:([\d.]+)", line)
        if m:
            cur = {"t": float(m.group(1))}
            rows.append(cur)
        elif cur is not None and "=" in line:
            k, v = line.split("=", 1)
            k = k.rsplit(".", 1)[-1]
            if k in ("scene_score", "YAVG", "UAVG", "VAVG", "SATAVG", "YDIF"):
                cur[k] = float(v)
    if not rows:
        die(f"ffmpeg read no frames from {src}:\n{r.stderr[-600:]}")
    return rows


def _look(rows):
    return [round(statistics.fmean(r.get(k, 0) for r in rows), 1) for k in ("YAVG", "UAVG", "VAVG")]


def _dist(a, b):
    return round(sum((x - y) ** 2 for x, y in zip(a, b)) ** 0.5, 1)


def video_measures(rows, dur):
    cuts = []
    for r in rows:
        if r.get("scene_score", 0) >= CUT and r["t"] > 0.15 and (not cuts or r["t"] - cuts[-1] >= 0.2):
            cuts.append(round(r["t"], 2))
    edges = [0.0, *cuts, dur]
    shots = []
    for a, b in zip(edges, edges[1:]):
        rs = [r for r in rows if a <= r["t"] < b] or [min(rows, key=lambda r: abs(r["t"] - a))]
        inner = [r for r in rs if r["t"] > a + 0.15] or rs     # skip the cut frame itself for motion
        shots.append({"start": round(a, 2), "end": round(b, 2), "len": round(b - a, 2), "look": _look(rs),
                      "motion": round(statistics.fmean(r.get("YDIF", 0) for r in inner), 1),
                      "sat": round(statistics.fmean(r.get("SATAVG", 0) for r in rs), 1)})
    for s, nxt in zip(shots, shots[1:]):
        nxt["cut"] = "same-look" if _dist(s["look"], nxt["look"]) < SAME_LOOK else "new-look"
    groups = []                                   # shots grouped by look; the group with the most time is the main (A-roll) look
    for i, s in enumerate(shots):
        g = next((g for g in groups if _dist(g["look"], s["look"]) < SAME_LOOK), None)
        if g is None:
            g = {"look": s["look"], "time": 0.0, "shots": []}
            groups.append(g)
        g["time"] += s["len"]
        g["shots"].append(i)
    main = max(groups, key=lambda g: g["time"])
    for i, s in enumerate(shots):
        s["main_look"] = i in main["shots"]
    lens = [s["len"] for s in shots]
    motion = statistics.median(r.get("YDIF", 0) for r in rows)
    return shots, {
        "cuts": len(cuts), "cuts_per_min": round(len(cuts) / dur * 60, 1) if dur else 0,
        "shot_mean": round(statistics.fmean(lens), 2), "shot_median": round(statistics.median(lens), 2),
        "shot_shortest": round(min(lens), 2), "shot_longest": round(max(lens), 2),
        "same_look_cuts": sum(s.get("cut") == "same-look" for s in shots),
        "new_look_cuts": sum(s.get("cut") == "new-look" for s in shots),
        "main_look_share": round(main["time"] / dur, 2) if dur else 1,
        "other_look_share": round(1 - main["time"] / dur, 2) if dur else 0,
        "motion_median": round(motion, 1),
        "motion": "calm" if motion < 2 else "moderate" if motion < 6 else "busy",
        "luma_mean": round(statistics.fmean(r.get("YAVG", 0) for r in rows)), "saturation_mean": round(statistics.fmean(r.get("SATAVG", 0) for r in rows)),
        "cut_times": cuts,
    }


def _rms_track(src):
    """RMS in dBFS for every 0.1 s of audio."""
    r = subprocess.run(["ffmpeg", "-hide_banner", "-nostdin", "-loglevel", "error", "-i", str(src), "-vn", "-ac", "1", "-ar", "16000", "-af",
                        "asetnsamples=1600,astats=metadata=1:reset=1,ametadata=print:key=lavfi.astats.Overall.RMS_level:file=-",
                        "-f", "null", "-"], capture_output=True, text=True)
    out, t = [], None
    for line in r.stdout.splitlines():
        m = re.search(r"pts_time:([\d.]+)", line)
        if m:
            t = float(m.group(1))
        elif "RMS_level=" in line and t is not None:
            v = line.split("=", 1)[1]
            out.append((t, -120.0 if "inf" in v else float(v)))
    return out


def audio_measures(src, words):
    from .audio import loudness
    lo = loudness(str(src))
    rms = _rms_track(src)
    m = {"lufs": lo["I"], "lra": lo["LRA"], "true_peak": lo["TP"]}
    if not rms:
        return m
    if words:
        gaps = [(a["end"] + 0.05, b["start"] - 0.05) for a, b in zip(words, words[1:]) if b["start"] - a["end"] >= 0.4]
        quiet = [v for t, v in rms if any(a <= t < b for a, b in gaps)]
        speech = [v for t, v in rms if words[0]["start"] <= t <= words[-1]["end"]]
        if quiet:
            q = statistics.median(quiet)
            m.update(pause_rms=round(q, 1), speech_rms=round(statistics.median(speech), 1), music_bed="likely" if q > -45 else "unlikely")
            return m
    low = sum(v < -50 for _, v in rms) / len(rms)
    m.update(silent_share=round(low, 2), music_bed="likely (sound never drops out)" if low < 0.02 else "unknown")
    return m


# ---------- frames and sheet ----------

def plan_frames(cuts, dur):
    """One frame just after every cut plus PER_SEC a second, capped at MAX_FRAMES (cuts kept first)."""
    at_cut = [min(round(c + 0.12, 2), dur - 0.05) for c in cuts]
    grid = [round(i / PER_SEC + 0.25, 2) for i in range(int(dur * PER_SEC)) if i / PER_SEC + 0.25 < dur - 0.05]
    grid = [t for t in grid if all(abs(t - c) > 0.2 for c in at_cut)]
    if len(at_cut) >= MAX_FRAMES:
        step = len(at_cut) / MAX_FRAMES
        return [(at_cut[int(i * step)], True) for i in range(MAX_FRAMES)]
    room = MAX_FRAMES - len(at_cut)
    if len(grid) > room:
        step = len(grid) / room
        grid = [grid[int(i * step)] for i in range(room)]
    return sorted([(t, True) for t in at_cut] + [(t, False) for t in grid])


def grab(src, t, jpg, width=360):
    """A still at t, and the 5 colors palettegen finds in it (hex)."""
    r = subprocess.run(["ffmpeg", "-hide_banner", "-nostdin", "-loglevel", "error", "-y", "-ss", f"{t:.3f}", "-i", str(src), "-frames:v", "1",
                        "-filter_complex", f"[0:v]scale={width}:-2,split[a][b];[b]scale=96:-2,palettegen=max_colors=5:reserve_transparent=0:stats_mode=single[p]",
                        "-map", "[a]", "-q:v", "4", str(jpg), "-map", "[p]", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True)
    pal = []
    for i in range(0, min(len(r.stdout), 15), 3):
        h = "#%02x%02x%02x" % tuple(r.stdout[i:i + 3])
        if h not in pal:
            pal.append(h)
    return pal


def _cell(f, img_w, img_h):
    sw = "".join(f'<i style="background:{c}" title="{c}"></i>' for c in f["palette"])
    tag = '<em>CUT</em>' if f["cut"] else ""
    look = "main look" if f["main_look"] else "other look"
    said = html.escape(f.get("said") or "")
    return (f'<div class="c"><img src="{f["uri"]}" style="width:{img_w}px;height:{img_h}px">'
            f'<div class="l"><b>{f["t"]:.2f} s</b>{tag}<span>shot {f["shot"] + 1} · {f["shot_len"]:.1f} s · {look}</span></div>'
            f'<div class="m">motion {f["motion"]} · sat {f["sat"]} · {" ".join(f["palette"][:3])}</div><div class="p">{sw}</div>'
            f'<div class="s">{said}</div></div>')


def _summary(ref):
    v, s, a = ref["video"], ref["speech"], ref["audio"]
    rows = [("Duration", f'{ref["duration"]:.1f} s, {ref["size"]}'),
            ("Cuts", f'{v["cuts"]} ({v["cuts_per_min"]}/min), shots {v["shot_median"]} s median, {v["shot_shortest"]} to {v["shot_longest"]} s'),
            ("Cut kinds", f'{v["same_look_cuts"]} same-look (jump cut or punch-in), {v["new_look_cuts"]} new-look (B-roll, plate, other camera)'),
            ("Main look", f'{round(v["main_look_share"] * 100)}% of the time (rough A-roll share)'),
            ("Motion", f'{v["motion"]} (median frame change {v["motion_median"]})'),
            ("Speech", f'{s.get("wpm", "n/a")} wpm, {s.get("pauses_per_min", "n/a")} pauses/min over 0.3 s, median {s.get("pause_median", "n/a")} s'
             if s.get("words") else s["source"]),
            ("Hook", s.get("hook_first_3s") or "n/a"),
            ("Loudness", f'{a.get("lufs", "n/a")} LUFS, true peak {a.get("true_peak", "n/a")} dBTP; music bed {a.get("music_bed", "n/a")}' if a else "no audio")]
    return "".join(f"<tr><th>{k}</th><td>{html.escape(str(x))}</td></tr>" for k, x in rows)


def sheet(ref, frames, d, out_png, name):
    """HTML pages of PER_PAGE frames with their measures; PNG per page with Chrome. Returns the files written."""
    vw, vh = ref["width"], ref["height"]
    img_w = 280
    img_h = round(img_w * vh / vw)
    css = ("body{margin:0;background:#16181b;color:#eee;font:15px/1.3 -apple-system,Segoe UI,Helvetica,Arial,sans-serif;padding:20px;width:%dpx}"
           "h1{font-size:24px;margin:0 0 8px}table{border-collapse:collapse;margin:0 0 16px;font-size:16px}th{text-align:left;color:#9ab;padding:2px 14px 2px 0;vertical-align:top}"
           ".g{display:grid;grid-template-columns:repeat(6,%dpx);gap:14px}.c{background:#22252a;border-radius:6px;padding:6px}"
           "img{display:block;border-radius:4px;object-fit:cover}.l{margin-top:6px}.l b{font-size:17px}.l em{background:#e63b2e;color:#fff;font-style:normal;"
           "font-weight:700;font-size:12px;padding:1px 5px;border-radius:3px;margin-left:6px}.l span{display:block;color:#9ab;font-size:13px}"
           ".m{font-size:12px;color:#ccd}.p i{display:inline-block;width:30px;height:14px;margin-right:3px;border:1px solid #444}"
           ".s{font-size:13px;color:#fff;margin-top:4px;max-height:52px;overflow:hidden}") % (6 * (img_w + 26), img_w + 12)
    files, pages = [], [frames[i:i + PER_PAGE] for i in range(0, len(frames), PER_PAGE)]
    for n, page in enumerate(pages, 1):
        head = (f'<h1>Reference: {html.escape(ref["title"])} · page {n} of {len(pages)}</h1>'
                f'<table>{_summary(ref) if n == 1 else ""}<tr><th>Rule</th><td>{RULE}</td></tr></table>')
        doc = (f'<!doctype html><html><head><meta charset="utf-8"><style>{css}</style></head><body>{head}'
               f'<div class="g">{"".join(_cell(f, img_w, img_h) for f in page)}</div></body></html>')
        h = d / f"sheet-{n}.html"
        h.write_text(doc)
        if CHROME:
            rows = -(-len(page) // 6)
            hgt = (330 if n == 1 else 90) + rows * (img_h + 140)
            png = out_png.with_name(f"{out_png.stem}-{n}.png")
            png.parent.mkdir(parents=True, exist_ok=True)
            chrome_shot(h, png, w=6 * (img_w + 26) + 40, h=hgt)
            files.append(str(png))
        else:
            files.append(str(h))
    return files


# ---------- command ----------

def _slug(s):
    return re.sub(r"[^a-z0-9]+", "-", (s or "").lower()).strip("-")[:40] or "reference"


def run(src, name=None, out=None, cookies=None, lang=None):
    root = core.find_root()
    p = core.paths(root) if root else None
    local = pathlib.Path(src).expanduser()
    name = _slug(name or (local.stem if local.exists() else None) or re.sub(r"^https?://(www\.)?", "", src))
    base = pathlib.Path(out).expanduser() if out else (p.reference if p else pathlib.Path.cwd() / f"reference-{name}")
    d = base / name if p and not out else base
    d.mkdir(parents=True, exist_ok=True)
    key = str(local.resolve()) if local.exists() else src
    old = d / "reference.json"
    if old.exists() and load(old).get("input") != key:
        die(f"{d} holds another reference ({load(old).get('input')}); pick a new --name")
    info = fetch(src, d, cookies, lang)
    media = pathlib.Path(info["source"])
    pr = probe(media)
    v = pr.get("video") or die(f"{media} has no video stream")
    dur = pr["duration"]
    words, how = transcript(info, media, d, "audio" in pr)
    rows = _stats(media)
    shots, vm = video_measures(rows, dur)
    ref = {"name": name, "input": key, "source": str(media), "url": info["url"], "title": info["title"], "duration": round(dur, 2),
           "size": f'{v["width"]}x{v["height"]}', "width": v["width"], "height": v["height"], "fps": v["fps"],
           "video": vm, "speech": speech_stats(words, how), "audio": audio_measures(media, words) if "audio" in pr else {},
           "not_measured": ["punch-ins apart from jump cuts (both count as same-look cuts; read the sheet)",
                            "SFX density and roles (listen to the reference)",
                            "captions, title, plates, fonts, B-roll content (Claude reads the sheet)"],
           "rule": RULE}
    fdir = d / "frames"
    fdir.mkdir(exist_ok=True)
    frames = []
    for i, (t, is_cut) in enumerate(plan_frames(vm["cut_times"], dur)):
        jpg = fdir / f"f{i:03d}.jpg"
        pal = grab(media, t, jpg)
        si = next((k for k, s in enumerate(shots) if s["start"] <= t < s["end"]), len(shots) - 1)
        near = min(rows, key=lambda r: abs(r["t"] - t))
        said = " ".join(w["w"] for w in (words or []) if t - 1.0 <= w["start"] <= t + 1.0)
        frames.append({"t": t, "file": str(jpg.relative_to(d)), "uri": jpg.resolve().as_uri(), "cut": is_cut, "shot": si,
                       "shot_len": shots[si]["len"], "main_look": shots[si]["main_look"], "motion": round(near.get("YDIF", 0), 1),
                       "sat": round(near.get("SATAVG", 0)), "palette": pal, "said": said})
    ref["shots"] = shots
    ref["frames"] = [{k: f[k] for k in f if k != "uri"} for f in frames]
    out_png = (p.review if p and not out else d) / f"reference-{name}.png"
    ref["sheets"] = sheet(ref, frames, d, out_png, name)
    dump(old, ref)
    tl = d / "timeline.json"
    if not tl.exists():          # filled in by hand from the frames; never overwritten
        dump(tl, skeleton(ref, words))
    return {"reference": str(old), "sheets": ref["sheets"], "frames": len(frames), "transcript": how,
            "summary": {"cuts_per_min": vm["cuts_per_min"], "shot_median": vm["shot_median"], "same_look_cuts": vm["same_look_cuts"],
                        "new_look_cuts": vm["new_look_cuts"], "other_look_share": vm["other_look_share"], "motion": vm["motion"],
                        "wpm": ref["speech"].get("wpm"), "pause_median": ref["speech"].get("pause_median"),
                        "lufs": ref["audio"].get("lufs"), "music_bed": ref["audio"].get("music_bed")},
            "chrome": bool(CHROME) or "no Chrome: open the sheet-<n>.html files instead"}


# ---------- the visual timeline (what is on screen, shot by shot) ----------

BASES = ("aroll", "punch_in", "broll_full", "photo_kb", "split", "cutout", "plate_full", "title_full", "screen_full")
LAYERS = ("broll_window", "image_window", "screenshot_window", "meme_window", "motion_plate", "diagram", "title", "text",
          "sticker", "lower_third", "cta")
PLACES = ("full", "top", "top_left", "top_right", "center", "lower", "left", "right")
MOVES = ("cut", "pop", "slide", "whoosh", "fade", "zoom", "type", "draw", "none")


def skeleton(ref, words):
    """One row per shot, with the words and the sampled frames, for Claude to fill in from the frames."""
    rows = []
    for k, s in enumerate(ref["shots"]):
        rows.append({"s": s["start"], "e": s["end"], "said": " ".join(w["w"] for w in (words or []) if s["start"] <= w["start"] < s["end"]),
                     "frames": [f["t"] for f in ref["frames"] if f["shot"] == k],
                     "base": {"kind": None, "content": None},
                     "layers": [],      # {"kind", "placement", "s", "e", "content", "in", "out"}
                     "captions": None,  # position as seen: lower, middle, upper, over-face, none
                     "notes": ""})
    return {"vocabulary": {"base": BASES, "layers": LAYERS, "placement": PLACES, "in_out": MOVES},
            "how": "Fill every row from its frames. base: what fills the frame. layers: anything over it, with its own s/e "
                   "(a window can pop in mid-shot; split a row when the base changes without a cut).",
            "rows": rows}


def flow(ref_name, style_name, out=None):
    """Check a filled timeline.json and save it to the style: flow.json (rows + the mix) and the mix into style.json."""
    from . import style as S
    p = core.paths() if core.find_root() else None
    d = pathlib.Path(out).expanduser() if out else (p.reference / ref_name if p else pathlib.Path.cwd() / f"reference-{ref_name}")
    tl = load(d / "timeline.json") if (d / "timeline.json").exists() else die(f"no {d / 'timeline.json'}; run `reelkit reference` first")
    bad = []
    for i, r in enumerate(tl["rows"]):
        if r["base"].get("kind") not in BASES:
            bad.append(f"row {i} ({r['s']} s): base kind {r['base'].get('kind')!r}")
        for L in r["layers"]:
            if L.get("kind") not in LAYERS or L.get("placement") not in PLACES:
                bad.append(f"row {i} ({r['s']} s): layer {L.get('kind')!r} at {L.get('placement')!r}")
    if bad:
        die("timeline not filled in:\n  " + "\n  ".join(bad[:20]) + f"\nkinds: base {BASES}; layers {LAYERS}; placement {PLACES}")
    dur = tl["rows"][-1]["e"] or 1
    mix = {"base": {}, "layers": {}, "layer_count": {}}
    for r in tl["rows"]:
        k = r["base"]["kind"]; mix["base"][k] = mix["base"].get(k, 0) + r["e"] - r["s"]
        for L in r["layers"]:
            ln = (L.get("e") or r["e"]) - (L.get("s") or r["s"])
            key = f'{L["kind"]}@{L["placement"]}'
            mix["layers"][key] = mix["layers"].get(key, 0) + ln
            mix["layer_count"][key] = mix["layer_count"].get(key, 0) + 1
    mix["base"] = {k: round(v / dur, 2) for k, v in sorted(mix["base"].items(), key=lambda x: -x[1])}
    mix["layers"] = {k: round(v / dur, 2) for k, v in sorted(mix["layers"].items(), key=lambda x: -x[1])}
    mix["opening"] = [{"s": r["s"], "e": r["e"], "base": r["base"]["kind"], "layers": [L["kind"] for L in r["layers"]]} for r in tl["rows"][:4]]
    f = S._file(style_name)
    if not f.exists():
        die(f"no style {style_name!r}; `reelkit style new {style_name}` first")
    dump(f.parent / "flow.json", {"reference": ref_name, "duration": dur, "mix": mix, "rows": tl["rows"]})
    st = load(f); st["flow"] = {"file": "flow.json", "mix": mix}; dump(f, st)
    md = f.parent / "flow.md"
    return {"flow": str(f.parent / "flow.json"), "mix": mix,
            "next": f"write {md}: the flow in plain words (reel-reference step 3)" if not md.exists() else f"{md} present"}


def compare(name, points=6):
    """Reference frames above the user's A-cut (else the first raw clip) at the same points: the hook, then even steps."""
    p = core.paths()
    rj = p.reference / name / "reference.json"
    if not rj.exists():
        die(f"no {rj}; run `reelkit reference <url|file> --name {name}` first")
    ref = load(rj)
    mine = p.acut if p.acut.exists() else next(iter(sorted(f for f in p.raw.glob("*") if f.suffix.lower() in VIDEO_EXTS)), None)
    if not mine:
        die("no A-cut or raw clip in this video folder")
    md = probe(mine)["duration"]
    fr = [0.08] + [k / points for k in range(1, points)]
    d = p.reference / name / "compare"
    d.mkdir(parents=True, exist_ok=True)
    cols = []
    for i, f in enumerate(fr):
        a, b = d / f"ref-{i}.jpg", d / f"mine-{i}.jpg"
        grab(ref["source"], ref["duration"] * f, a, width=300)
        grab(mine, md * f, b, width=300)
        cols.append((f, a, b))
    lab = lambda f: "hook" if f < 0.1 else f"{round(f * 100)}%"
    cell = lambda img: f'<img src="{img.resolve().as_uri()}">'
    doc = ('<!doctype html><html><head><meta charset="utf-8"><style>body{margin:0;background:#16181b;color:#eee;font:16px -apple-system,Segoe UI,Arial,sans-serif;padding:20px}'
           'table{border-spacing:12px}th{text-align:left;color:#9ab}img{width:300px;border-radius:6px;display:block}</style></head><body>'
           f'<h2>{html.escape(ref["title"])} (top) beside your footage (bottom)</h2><table>'
           f'<tr><th></th>{"".join(f"<th>{lab(f)}</th>" for f, _, _ in cols)}</tr>'
           f'<tr><th>Reference</th>{"".join(f"<td>{cell(a)}</td>" for _, a, _ in cols)}</tr>'
           f'<tr><th>Yours</th>{"".join(f"<td>{cell(b)}</td>" for _, _, b in cols)}</tr></table></body></html>')
    h = d / "compare.html"
    h.write_text(doc)
    if not CHROME:
        return {"compare": str(h), "note": "no Chrome: open the HTML"}
    p.review.mkdir(parents=True, exist_ok=True)
    yours = probe(mine).get("video") or {}
    rh = round(300 * max(ref["height"] / ref["width"], yours.get("height", 1920) / yours.get("width", 1080)))
    png = chrome_shot(h, p.review / f"reference-{name}-compare.png", w=170 + points * 324, h=140 + 2 * (rh + 40))
    return {"compare": str(png), "reference": ref["source"], "yours": str(mine)}
