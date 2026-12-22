"""A-cut: paragraph finder + retake draft, then keep list -> concat filter -> acut.mp4 -> acut-norm.mp4 -> transcript,
with the word diff, tail and stream-length checks. Never overwrites: a second build becomes acut-v2.mp4.
Each MP4 has a WAV beside it (acut.wav, acut-norm.wav): the same audio before AAC, which the voice chain reads.

keep_config.json:
{
  "inputs": ["raw/clip-1.mov", "raw/clip-2.mov"],
  "mode": "silence",                 # "silence": shorten silences >= silence.min to silence.keep; "paragraph": keep segments whole
  "segments": [{"in": 0, "start": 6.55, "end": 19.45, "gain_db": 0, "note": "P1 take 3"}],
  "silence": {"min": 0.6, "db": -40, "keep": 0.6},   # a long pause is shortened to keep s, never removed
  "protect": [{"in": 0, "at": 51.2}],   # silence starts not to cut (they swallowed a quiet word)
  "fade_ms": 12
}
Old form {"duration", "takes", "protect": [s...], "head"} is still read (one input from "input" or the only raw clip).
"""
import difflib, json, pathlib, re
from .core import die, dump, load, ffmpeg, ffmpeg_stderr, paths, probe, sh
from . import transcript as tx, audio

norm = tx.norm


# ---------- paragraphs and retakes ----------

def speech_regions(media, gap=1.0, db=-40, min_len=0.3):
    """Speech between real silences of at least gap (silencedetect on the audio, not Whisper's drifting word times)."""
    dur = probe(media)["duration"]
    regs, t = [], 0.0
    for a, b in silences(media, db, gap):
        if a - t >= min_len:
            regs.append([t, a])
        t = b
    if dur - t >= min_len:
        regs.append([t, dur])
    return regs


def _grams(ws, n=5):
    return {tuple(ws[i:i + n]) for i in range(len(ws) - n + 1)}


def _retranscribe(media, regs):
    """Whisper each region on its own: no drift across long gaps, no words dropped or invented in them."""
    import tempfile
    out = []
    with tempfile.TemporaryDirectory() as tmp:
        for k, (a, b) in enumerate(regs):
            wav = pathlib.Path(tmp) / f"r{k}.wav"
            ffmpeg("-ss", f"{max(0, a - 0.1):.3f}", "-to", f"{b + 0.1:.3f}", "-i", media, "-vn", "-ac", "1", "-ar", "16000", wav)
            wj = tx.transcribe(wav, tmp, name=f"r{k}", force=True)
            ws = tx.load_words(wj)
            for w in ws:
                w["start"] = round(w["start"] + max(0, a - 0.1), 3); w["end"] = round(w["end"] + max(0, a - 0.1), 3)
            out.append(ws)
    return out


def _cue(ws, cues):
    """(phrase, index of its first word) for the last cue phrase in the normalized words ws, or None."""
    best = None
    for c in cues or []:
        cw = [norm(x) for x in c.split() if norm(x)]
        for i in range(len(ws) - len(cw) + 1):
            if cw and ws[i:i + len(cw)] == cw and (best is None or i >= best[1]):
                best = (c, i)
    return best


def paragraphs(words, gap=1.0, media=None, retranscribe=False, cues=None):
    """Paragraphs = speech regions between silences >= gap. With media, regions come from the audio and words are
    assigned by midpoint; without it, from Whisper word gaps. Flags retakes (a later paragraph repeats this one's
    opening), stalls (no closing punctuation), repeats inside one paragraph, regions Whisper left empty, and cue
    phrases ("scratch that"): a paragraph that ends with one (within its last 8 words, or 12 words or fewer in all)
    is a bad take; a cue earlier in a long paragraph is only flagged, because the words before it may be good."""
    if media:
        regs = speech_regions(media, gap)
        ps = _retranscribe(media, regs) if retranscribe else \
            [[w for w in words if a - 0.05 <= (w["start"] + w["end"]) / 2 <= b + 0.05] for a, b in regs]
    else:
        ps, cur = [], []
        for w in words:
            if cur and w["gap"] >= gap:
                ps.append(cur); cur = []
            cur.append(w)
        if cur:
            ps.append(cur)
        regs = [[p[0]["start"], p[-1]["end"]] for p in ps]
    out = []
    for k, (p, (a, b)) in enumerate(zip(ps, regs)):
        ws = [norm(w["w"]) for w in p]
        rep = []
        for n in range(len(ws) - 5):   # the same 5 words twice inside one paragraph = a restart within it
            g = ws[n:n + 5]
            for m in range(n + 5, len(ws) - 4):
                if ws[m:m + 5] == g:
                    rep.append(f"'{' '.join(w['w'] for w in p[n:n + 5])}' at {p[n]['start']:.2f} and {p[m]['start']:.2f}")
                    break
        out.append({"p": k, "start": round(a, 2), "end": round(b, 2), "text": " ".join(w["w"] for w in p) or "(no words)", "_words": p,
                    "words": ws, "complete": bool(p) and bool(re.search(r"[.?!]$", p[-1]["w"])) and not p[-1]["w"].endswith("..."), "repeats": rep[:1],
                    "empty": not p or (p[-1]["end"] - p[0]["start"]) < 0.4 * (b - a)})
    for x in out:
        head = tuple(x["words"][:5])
        later = [y for y in out if y["p"] > x["p"] and len(head) == 5 and
                 (head in _grams(y["words"]) or difflib.SequenceMatcher(None, x["words"][:6], y["words"][:6]).ratio() >= 0.6)]
        x["retaken_by"] = later[-1]["p"] if later else None
        # a short blip Whisper "hears" as a stock phrase is noise (reaching for the camera, a bump)
        x["noise"] = (x["end"] - x["start"]) < 1.2 and len(x["words"]) <= 3
        c = _cue(x["words"], cues)
        x["cue"] = c[0] if c else None
        x["cue_drop"] = bool(c) and (len(x["words"]) <= 12 or c[1] >= len(x["words"]) - 8)
    return out


def draft(words_path, gap=1.0, inp=0, media=None, retranscribe=False, cues=None):
    """Print paragraphs and return keep segments that keep the last take of each repeated paragraph."""
    ps = paragraphs(tx.load_words(words_path), gap, media, retranscribe, cues)
    if retranscribe:   # keep the accurate per-region words: the A-cut word diff compares against them
        wp = pathlib.Path(words_path)
        rw = [w for p in ps for w in p.pop("_words", [])]
        for i, w in enumerate(rw):
            w["i"] = i
        dump(wp.with_name(wp.name.replace(".words.json", ".regions.words.json")), {"source": wp.name, "words": rw})
    keep = []
    for p in ps:
        flags = []
        if p["retaken_by"] is not None:
            flags.append(f"DROP: retaken by P{p['retaken_by']}")
        elif p["noise"]:
            flags.append("DROP: short noise (Whisper often invents 'Thank you.' here)")
        elif p["cue_drop"]:
            flags.append(f"DROP: cue phrase '{p['cue']}' ends this take")
        if p["cue"] and not p["cue_drop"]:
            flags.append(f"cue phrase '{p['cue']}' mid-paragraph: split the segment by hand before it")
        if not p["complete"]:
            flags.append("ends mid-sentence: stall?")
        if p["repeats"]:
            flags.append("restarts inside: " + p["repeats"][0])
        if p["empty"]:
            flags.append("Whisper missed words here: re-transcribe this range")
        print(f"P{p['p']:<2} {p['start']:7.2f} to {p['end']:7.2f}  {p['text'][:80]}" + ("".join(f"\n      ! {f}" for f in flags)))
        if p["retaken_by"] is None and not p["noise"] and not p["cue_drop"]:
            keep.append(p)
    segs = []
    for k, p in enumerate(keep):
        pad_a, pad_b = (0.15, 0.25) if media else (0.2, 0.3)
        b = p["end"] + (0.2 if k == len(keep) - 1 else pad_b)
        segs.append({"in": inp, "start": round(max(0, p["start"] - pad_a), 2), "end": round(b, 2), "gain_db": 0,
                     "note": f"P{p['p']}: {p['text'][:40]}"})
    return segs


# ---------- build ----------

def _cfg(path):
    c = load(path)
    root = pathlib.Path(path).resolve().parent.parent
    if "segments" not in c:   # old single-clip form
        inp = c.get("input") or next(iter(sorted((root / "raw").glob("IMG_*.*"))), None)
        if not inp:
            die("old keep_config without 'input'; add \"inputs\": [\"raw/<clip>\"]")
        c = {"inputs": [str(inp)], "mode": "silence", "segments": [{"in": 0, "start": a, "end": b} for a, b in c["takes"]],
             "protect": [{"in": 0, "at": p} for p in c.get("protect", [])], "head": c.get("head")}
    c.setdefault("mode", "silence")
    c.setdefault("silence", {})
    c["silence"] = {"min": 0.6, "db": -40, **({} if "pad" in c["silence"] else {"keep": 0.6}), **c["silence"]}
    c.setdefault("fade_ms", 12)
    c["inputs"] = [str((root / i) if not pathlib.Path(i).is_absolute() else i) for i in c["inputs"]]
    return root, c


def silences(media, db=-40, mn=0.6, cache_dir=None):
    media = pathlib.Path(media)
    cache = pathlib.Path(cache_dir or media.parent) / f"silences_{media.stem}_{abs(db)}db_{mn}s.json"
    if cache.exists():
        return load(cache)
    err = ffmpeg_stderr("-i", media, "-af", f"silencedetect=n={db}dB:d={mn}", "-f", "null", "-")
    s = [float(x) for x in re.findall(r"silence_start: (-?[\d.]+)", err)]
    e = [float(x) for x in re.findall(r"silence_end: ([\d.]+)", err)]
    out = [[round(max(0, a), 3), round(b, 3)] for a, b in zip(s, e)]
    if len(s) > len(e):   # silent to the end
        out.append([round(s[-1], 3), round(probe(media)["duration"], 3)])
    dump(cache, out)
    return out


def keep_list(c, work):
    keep = []
    sc = c["silence"]
    for seg in c["segments"]:
        i, a, b, g = seg["in"], seg["start"], seg["end"], seg.get("gain_db", 0)
        if c["mode"] == "paragraph":
            keep.append([i, a, b, g]); continue
        prot = [p["at"] for p in c.get("protect", []) if p.get("in", 0) == i]
        sil = [x for x in silences(c["inputs"][i], sc["db"], sc["min"], work) if not any(abs(x[0] - p) < 0.02 for p in prot)]
        t = a
        for sa, sb in sil:
            if sb <= a or sa >= b:
                continue
            half = sc["keep"] / 2 if "keep" in sc else sc["pad"]   # old configs set pad (silence left each side)
            if sa <= a + 0.05:   # silence at the segment start: trim the front, no stub and jump
                t = max(t, sb - half)
                continue
            if sb >= b - 0.05:   # silence at the segment end: trim the tail
                b = min(b, sa + half)
                break
            cut_a, cut_b = sa + half, sb - half
            if cut_b - cut_a <= 0.1:   # not worth a join
                continue
            if cut_a > t:
                keep.append([i, round(t, 3), round(min(cut_a, b), 3), g])
            t = max(t, cut_b)
        if b - t > 0.05:
            keep.append([i, round(t, 3), round(b, 3), g])
    if c.get("head") is not None and keep:
        keep[0][1] = c["head"]
    return [k for k in keep if k[2] - k[1] > 0.05]


def _filter(keep, fade):
    v, a, cat = [], [], []
    f = fade / 1000
    for n, (i, s, e, g) in enumerate(keep):
        d = e - s
        v.append(f"[{i}:v]trim=start={s}:end={e},setpts=PTS-STARTPTS,fps=30,setsar=1,format=yuv420p[v{n}]")
        vol = f"volume={g}dB," if g else ""
        a.append(f"[{i}:a:0]atrim=start={s}:end={e},asetpts=PTS-STARTPTS,aresample=48000,{vol}"
                 f"afade=t=in:d={f},afade=t=out:st={max(0, d - f):.3f}:d={f}[a{n}]")
        cat.append(f"[v{n}][a{n}]")
    return ";".join(v + a) + ";" + "".join(cat) + f"concat=n={len(keep)}:v=1:a=1[v][c];[c]asplit[a][pcm]"


def _next_name(work, base="acut"):
    if not (work / f"{base}.mp4").exists():
        return base
    k = 2
    while (work / f"{base}-v{k}.mp4").exists():
        k += 1
    return f"{base}-v{k}"


def build(cfg_path, name=None, transcribe=True):
    root, c = _cfg(cfg_path)
    work = root / "work"
    keep = keep_list(c, work)
    name = name or _next_name(work)
    for f in (f"{name}.mp4", f"{name}.wav", f"{name}-norm.wav"):
        if (work / f).exists():
            die(f"work/{f} exists; pick another --name")
    dump(work / f"{name}.keep.json", {"inputs": c["inputs"], "mode": c["mode"],
                                      "keep": [{"in": i, "start": s, "end": e, "gain_db": g} for i, s, e, g in keep]})
    flt = work / f"{name}_filter.txt"
    flt.write_text(_filter(keep, c["fade_ms"]))
    ins = sum((["-i", p] for p in c["inputs"]), [])
    total = sum(e - s for _, s, e, _ in keep)
    print(f"{len(keep)} ranges, {total:.2f} s ({c['mode']} mode)")
    ffmpeg(*ins, "-/filter_complex", flt, "-map", "[v]", "-map", "[a]", "-c:v", "libx264", "-crf", "18", "-g", "30", "-r", "30",
           "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", work / f"{name}.mp4",
           "-map", "[pcm]", "-c:a", "pcm_f32le", work / f"{name}.wav")     # one graph: the concat pads audio at the joins
    gains = len(c["inputs"]) > 1 or any(g for *_, g in keep)
    out = audio.dialogue_norm(work / f"{name}.mp4", work / f"{name}-norm.mp4", fixed=gains)
    rep = {"acut": str(out.relative_to(root)), "ranges": len(keep), "length": probe(out)["duration"], "loudness": audio.loudness(out)}
    if transcribe:
        wj = tx.transcribe(out, paths(root).transcripts, name=name, force=True)
        rep.update(check(root, c, keep, wj, out))
    print(json.dumps(rep, indent=1))
    return rep


def check(root, c, keep, acut_words, media):
    """Word diff against the raw transcripts, tail length, longest kept pause."""
    got = tx.load_words(acut_words)
    exp = []
    for i, s, e, _ in keep:
        stem = pathlib.Path(c['inputs'][i]).stem
        raw = paths(root).transcripts / f"{stem}.regions.words.json"   # per-region Whisper (paragraphs --retranscribe) drifts less
        if not raw.exists():
            raw = paths(root).transcripts / f"{stem}.words.json"
        if not raw.exists():
            return {"word_diff": f"skipped: {raw.name} missing (reelkit transcribe the raw clip first)"}
        exp += [w for w in tx.load_words(raw) if w["start"] >= s - 0.05 and w["end"] <= e + 0.05]
    # dedupe words that sit in two adjacent ranges
    seen, ex = set(), []
    for w in exp:
        k = (w["start"], w["w"])
        if k not in seen:
            seen.add(k); ex.append(w)
    A, B = [norm(w["w"]) for w in ex], [norm(w["w"]) for w in got]
    # a word can only be swallowed at a join; a difference mid-phrase is Whisper hearing it twice differently
    joins = [(i, x) for i, s, e, _ in keep for x in (s, e)][1:-1]
    def at_join(w):
        return any(abs(w["start"] - x) <= 0.3 or abs(w["end"] - x) <= 0.3 for _, x in joins)
    missing, respelled, extra = [], [], []
    for op, a1, a2, b1, b2 in difflib.SequenceMatcher(None, A, B, autojunk=False).get_opcodes():
        if op in ("delete", "replace"):
            for k in range(a1, a2):
                (missing if at_join(ex[k]) else respelled).append(f"{ex[k]['w']} (raw {ex[k]['start']:.2f})")
        if op in ("insert", "replace"):
            extra += [f"{got[k]['w']} (acut {got[k]['start']:.2f})" for k in range(b1, b2)]
    dur = probe(media)["duration"]
    tail = round(dur - got[-1]["end"], 2) if got else None
    longest = max((w["gap"] for w in got[1:]), default=0)
    return {"word_diff": {"missing": missing, "respelled": respelled, "extra": extra,
                          "note": "missing: a word at a join the cut may have swallowed, add that silence to protect; "
                                  "respelled: heard differently mid-phrase, no cut there"},
            "tail_s": tail, "tail_ok": tail is not None and 0.05 <= tail <= 0.5,
            "longest_kept_pause_s": round(longest, 2)}


# ---------- color / exposure match between clips ----------

def _yuv_means(video):
    """Mean Y, U, V (8-bit) over the clip, sampled at 2 fps."""
    err = ffmpeg_stderr("-i", video, "-an", "-vf", "fps=2,format=yuv420p,signalstats,metadata=print", "-f", "null", "-")
    out = []
    for k in ("YAVG", "UAVG", "VAVG"):
        vals = [float(x) for x in re.findall(rf"lavfi\.signalstats\.{k}=([\d.]+)", err)]
        if not vals:
            die(f"no signalstats from {video}")
        out.append(sum(vals) / len(vals))
    return out


def colormatch(ref, clip, out=None, at=1.0, review="review"):
    """Shift clip's mean Y/U/V to ref's (a take from another clip that looks brighter or warmer).
    Writes the matched clip (never overwrites) and review/colormatch-<stem>.png: ref | before | after at `at` s."""
    clip = pathlib.Path(clip)
    out = pathlib.Path(out or clip.with_name(clip.stem + "-matched.mp4"))
    if out.exists():
        die(f"{out} exists; pick a new name with --out")
    r, c = _yuv_means(ref), _yuv_means(clip)
    d = [round(a - b) for a, b in zip(r, c)]   # whole steps: lutyuv truncates fractions
    vf = "format=yuv420p,lutyuv=" + ":".join(f"{ch}=clip(val+({x})\\,0\\,255)" for ch, x in zip("yuv", d))
    ffmpeg("-i", clip, "-vf", vf, "-c:v", "libx264", "-crf", "17", "-pix_fmt", "yuv420p", "-c:a", "copy", out)
    rv = pathlib.Path(review)
    rv.mkdir(parents=True, exist_ok=True)
    png = rv / f"colormatch-{clip.stem}.png"
    s = ",scale=360:-2,setsar=1"
    ffmpeg("-ss", f"{at}", "-i", ref, "-ss", f"{at}", "-i", clip, "-ss", f"{at}", "-i", out,
           "-filter_complex", f"[0:v]format=yuv420p{s}[a];[1:v]format=yuv420p{s}[b];[2:v]format=yuv420p{s}[c];[a][b][c]hstack=3",
           "-frames:v", "1", png)
    rep = {"ref_yuv": [round(x, 1) for x in r], "clip_yuv": [round(x, 1) for x in c], "shift_yuv": d,
           "after_yuv": [round(x, 1) for x in _yuv_means(out)], "out": str(out), "review": str(png)}
    print(json.dumps(rep, indent=1))
    return rep
