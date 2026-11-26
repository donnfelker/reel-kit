"""Transcripts: Whisper -> <stem>.words.json (word-level, for the agent) + <stem>.transcript.md (readable).
Also word lookup for time anchors like "@streak", "@never#2-0.15".
"""
import os, json, pathlib, re, shutil, subprocess, sys, tempfile
from .core import sh, die, dump, load

MODEL = "mlx-community/whisper-large-v3-turbo"
norm = lambda s: re.sub(r"[^a-z0-9'%$]", "", s.lower())


def _glue(prev, tok):
    """Whisper splits some tokens: "2" ",300", "agents" ".md", "end" "-to" "-end"."""
    return prev is not None and (
        (tok[:1] in ",." and tok[1:2].isalnum()) or tok.startswith("-") or prev["w"].endswith("-"))


def words_from_whisper(path, fixes=None):
    segs = load(path)["segments"]
    fixes = fixes or {}
    words = []
    for si, s in enumerate(segs):
        for w in s.get("words", []):
            t = w["word"].strip()
            if not t:
                continue
            if _glue(words[-1] if words else None, t):
                words[-1]["w"] += t
                words[-1]["end"] = round(w["end"], 3)
                continue
            words.append({"w": t, "start": round(w["start"], 3), "end": round(w["end"], 3), "seg": si,
                          "p": round(w.get("probability", 1.0), 3)})
    for w in words:   # misheard names: {"Cloud": "Claude"}; punctuation is kept
        core = re.sub(r"[^\w'-]", "", w["w"])
        if core in fixes:
            w["w"] = w["w"].replace(core, fixes[core])
    prev = None
    for i, w in enumerate(words):
        w["i"] = i
        w["gap"] = round(w["start"] - prev, 3) if prev is not None else round(w["start"], 3)
        prev = w["end"]
    return words


def write(src, pause=0.6, fixes=None):
    """Write <stem>.words.json and <stem>.transcript.md next to a Whisper JSON."""
    src = pathlib.Path(src)
    words = words_from_whisper(src, fixes)
    if not words:
        die(f"{src}: no word timestamps (run whisper with --word-timestamps True)")
    pauses = [{"after": i - 1, "before": i, "start": words[i - 1]["end"], "end": w["start"], "len": w["gap"]}
              for i, w in enumerate(words) if i and w["gap"] >= pause]
    wj = src.with_name(src.stem + ".words.json")
    dump(wj, {"source": src.name, "pause_threshold": pause, "first_word": words[0]["start"], "last_word": words[-1]["end"],
              "word_count": len(words), "pauses": pauses,
              "words": [{k: w[k] for k in ("i", "w", "start", "end", "gap", "seg", "p")} for w in words]})
    ts = lambda t: f"{int(t // 60)}:{t % 60:05.2f}"
    lines = [f"# Transcript: {src.stem}", "",
             f"{len(words)} words, {ts(words[0]['start'])} to {ts(words[-1]['end'])}. "
             f"Pauses of {pause} s or more are marked like `(1.2 s)`. Low-confidence words (p < 0.5) are marked `word?`.", ""]
    for si in sorted({w["seg"] for w in words}):
        ws = [w for w in words if w["seg"] == si]
        parts = []
        for w in ws:
            if w["i"] and w["gap"] >= pause:
                parts.append(f"`({w['gap']:.1f} s)`")
            parts.append(w["w"] + ("?" if w["p"] < 0.5 else ""))
        lines += [f"**[{ts(ws[0]['start'])}]** {' '.join(parts)}", ""]
    tm = src.with_name(src.stem + ".transcript.md")
    tm.write_text("\n".join(lines))
    print(f"{wj}\n{tm}\n{len(words)} words, {len(pauses)} pauses >= {pause} s")
    return wj


def backend():
    """Whisper backend, in order: mlx-whisper (Apple Silicon), faster-whisper (GPU when present), openai-whisper.
    $REELKIT_WHISPER picks one by name. None when nothing is installed."""
    import importlib.util, platform
    have = {"mlx-whisper": bool(shutil.which("mlx_whisper")) and sys.platform == "darwin" and platform.machine() == "arm64",
            "faster-whisper": importlib.util.find_spec("faster_whisper") is not None,
            "openai-whisper": bool(shutil.which("whisper"))}
    want = os.environ.get("REELKIT_WHISPER")
    if want:
        return want if have.get(want) else None
    return next((k for k, v in have.items() if v), None)


INSTALL = ("no Whisper found: `pip install mlx-whisper` (Apple Silicon), `pip install faster-whisper` (anything else), "
           "or `pip install openai-whisper`. A hosted transcription service is possible only if the user agrees to upload the audio.")


def _faster(media, out):
    """faster-whisper in-process, written as a Whisper JSON (segments with per-word timings)."""
    import numpy as np
    from faster_whisper import WhisperModel
    # decode with ffmpeg (16 kHz mono float) instead of faster-whisper's PyAV, which breaks across versions
    pcm = subprocess.run(["ffmpeg", "-nostdin", "-loglevel", "error", "-i", str(media), "-vn", "-ac", "1", "-ar", "16000",
                          "-f", "f32le", "-"], capture_output=True, check=True).stdout
    model = WhisperModel(os.environ.get("REELKIT_WHISPER_MODEL", "large-v3-turbo"), device="auto", compute_type="default")
    segs, _ = model.transcribe(np.frombuffer(pcm, np.float32), language="en", word_timestamps=True)
    data = {"segments": [{"start": s.start, "end": s.end, "text": s.text,
                          "words": [{"word": w.word, "start": w.start, "end": w.end, "probability": w.probability}
                                    for w in (s.words or [])]} for s in segs]}
    data["text"] = "".join(s["text"] for s in data["segments"])
    dump(out, data)


def transcribe(media, outdir="transcripts", name=None, pause=0.6, force=False):
    """Whisper with word timestamps, saved as <outdir>/<name>.json (+ .words.json, .transcript.md).
    Runs in a temp dir: mlx_whisper names its output after the text before the first dot (s_22.5.wav -> s_22.json)."""
    media = pathlib.Path(media)
    name = name or media.stem
    out = pathlib.Path(outdir) / f"{name}.json"
    if out.exists() and not force:
        print(f"{out} exists (use --force to redo)")
        return write(out, pause)
    out.parent.mkdir(parents=True, exist_ok=True)
    b = backend() or die(INSTALL)
    if b == "faster-whisper":
        _faster(media, out)
        return write(out, pause)
    with tempfile.TemporaryDirectory() as tmp:
        if b == "mlx-whisper":
            cmd = ["mlx_whisper", str(media), "--model", MODEL, "--word-timestamps", "True", "--output-dir", tmp,
                   "--output-format", "all", "--language", "en", "--verbose", "False"]
        else:                                  # openai-whisper: same JSON with per-word timings
            cmd = ["whisper", str(media), "--model", os.environ.get("REELKIT_WHISPER_MODEL", "turbo"), "--word_timestamps", "True",
                   "--output_dir", tmp, "--output_format", "all", "--language", "en", "--verbose", "False"]
        r = subprocess.run(cmd, capture_output=True, text=True)
        if r.returncode:
            die(f"{cmd[0]} failed on {media}:\n{r.stderr[-1500:]}")
        made = list(pathlib.Path(tmp).iterdir())
        for f in made:
            shutil.copy(f, out.parent / f"{name}{f.suffix}")
    return write(out, pause)


def load_words(path):
    """Words from a .words.json, or straight from a Whisper JSON."""
    d = load(path)
    if "words" in d:
        return d["words"]
    return words_from_whisper(path)


ANCHOR = re.compile(r"^@([^#+\-]+)(?:#(\d+))?([+\-]\d*\.?\d+)?$")


def at(words, spec):
    """A time: a number, or "@word[#n][+/-offset]" = start of the n-th occurrence of word (A-cut seconds)."""
    if isinstance(spec, (int, float)):
        return float(spec)
    m = ANCHOR.match(str(spec).strip())
    if not m:
        die(f"bad time {spec!r}; use seconds or @word#n+0.1")
    word, n, off = norm(m.group(1)), int(m.group(2) or 1), float(m.group(3) or 0)
    hits = [w["start"] for w in words if norm(w["w"]) == word]
    if len(hits) < n:
        die(f"time {spec!r}: '{word}' occurs {len(hits)} time(s) in the transcript")
    return round(hits[n - 1] + off, 3)
