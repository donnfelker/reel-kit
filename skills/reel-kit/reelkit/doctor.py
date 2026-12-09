"""`reelkit doctor`: one JSON report of what the kit needs on this machine, with an install command per missing item."""
import importlib.util, os, pathlib, platform, re, shutil, subprocess, sys
from . import core
from .transcript import MODEL, backend

# Hugging Face repo and weights file each backend fetches on the first transcript (faster-whisper's "large-v3-turbo")
HF_WHISPER = {"mlx-whisper": (MODEL, "weights.safetensors"),
              "faster-whisper": ("mobiuslabsgmbh/faster-whisper-large-v3-turbo", "model.bin")}

# ffmpeg filters and encoders the kit's commands use (cuts, mixes, masters, checks, cutouts)
FILTERS = ["ebur128", "alimiter", "highpass", "lowpass", "equalizer", "deesser", "highshelf", "acompressor", "aresample",
           "afade", "amix", "astats", "silencedetect", "loudnorm", "overlay", "gblur", "colorchannelmixer", "zoompan", "tile"]
ENCODERS = ["libx264", "libvpx-vp9", "aac", "pcm_s24le"]


def _os():
    return "macos" if sys.platform == "darwin" else "windows" if os.name == "nt" else "linux"


def _install(item):
    o = _os()
    linux_pm = "apt" if shutil.which("apt-get") else "dnf" if shutil.which("dnf") else "pacman" if shutil.which("pacman") else "apt"
    lin = {"apt": "sudo apt install {}", "dnf": "sudo dnf install {}", "pacman": "sudo pacman -S {}"}[linux_pm]
    table = {
        "ffmpeg": {"macos": "brew install ffmpeg", "windows": "winget install Gyan.FFmpeg", "linux": lin.format("ffmpeg")},
        "node": {"macos": "brew install node", "windows": "winget install OpenJS.NodeJS.LTS", "linux": lin.format("nodejs npm")},
        "chrome": {"macos": "brew install --cask google-chrome", "windows": "winget install Google.Chrome",
                   "linux": lin.format("chromium") + "  (or set CHROME=/path/to/chrome)"},
        "whisper": {"macos": f"{sys.executable} -m pip install mlx-whisper" if platform.machine() == "arm64"
                    else f"{sys.executable} -m pip install faster-whisper",
                    "windows": f"{sys.executable} -m pip install faster-whisper", "linux": f"{sys.executable} -m pip install faster-whisper"},
        "python": {"macos": "brew install python", "windows": "winget install Python.Python.3.12", "linux": lin.format("python3")},
        "fonttools": {o: f"{sys.executable} -m pip install fonttools"},
        "yt-dlp": {"macos": "brew install yt-dlp", "windows": "winget install yt-dlp.yt-dlp", "linux": f"{sys.executable} -m pip install -U yt-dlp"},
        "clipboard": {"macos": "built in (pbcopy)", "windows": "built in (clip.exe)", "linux": lin.format("wl-clipboard") + "  (or xclip)"},
    }
    return table[item][o]


def _ver(cmd):
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=20)
        return (r.stdout or r.stderr).strip().splitlines()[0] if r.returncode == 0 else None
    except (OSError, subprocess.SubprocessError, IndexError):
        return None


def _ffmpeg():
    if not (shutil.which("ffmpeg") and shutil.which("ffprobe")):
        return {"ok": False, "found": None, "install": _install("ffmpeg")}
    filters = subprocess.run(["ffmpeg", "-hide_banner", "-filters"], capture_output=True, text=True).stdout
    encoders = subprocess.run(["ffmpeg", "-hide_banner", "-encoders"], capture_output=True, text=True).stdout
    have_f = set(re.findall(r"^\s*\S+\s+(\w+)\s", filters, re.M))
    have_e = set(re.findall(r"^\s*[VAS][\w.]+\s+(\S+)", encoders, re.M))
    missing = [f for f in FILTERS if f not in have_f] + [e for e in ENCODERS if e not in have_e]
    r = {"ok": not missing, "found": _ver(["ffmpeg", "-version"])}
    if missing:
        r.update(missing=missing, install=_install("ffmpeg") + "  (a full build: these filters or encoders are missing)")
    return r


def _node():
    v = _ver(["node", "--version"]) if shutil.which("node") else None
    major = int(re.match(r"v(\d+)", v).group(1)) if v and re.match(r"v(\d+)", v) else 0
    r = {"ok": major >= 18 and bool(shutil.which("npx")), "found": v, "needs": "Node 18+ with npx (HyperFrames)"}
    if not r["ok"]:
        r["install"] = _install("node")
    return r


def _whisper_model(wb):
    """Is the Whisper model already in the Hugging Face cache? Looks on disk only; never downloads."""
    key = wb or ("mlx-whisper" if sys.platform == "darwin" and platform.machine() == "arm64" else "faster-whisper")
    if key not in HF_WHISPER:
        return None                                  # openai-whisper fetches its own model, not from Hugging Face
    repo, weights = HF_WHISPER[key]
    hub = pathlib.Path(os.environ.get("HF_HUB_CACHE") or pathlib.Path(os.environ.get("HF_HOME", "~/.cache/huggingface")) / "hub").expanduser()
    return {"repo": repo, "downloaded": any((hub / f"models--{repo.replace('/', '--')}").glob(f"snapshots/*/{weights}")),
            "cache": str(hub), "note": "the first transcript downloads it from Hugging Face (about 1.6 GB, no token needed)"}


def _clip_tool():
    for c in ("pbcopy", "clip.exe", "clip", "wl-copy", "xclip", "xsel"):
        if shutil.which(c):
            return c
    return None


def report():
    py_ok = sys.version_info >= (3, 10)
    wb = backend()
    clip = _clip_tool()
    _, key = core.secret("AUPHONIC_API_KEY")
    items = {
        "python": {"ok": py_ok, "found": platform.python_version(), "needs": "3.10+"},
        "ffmpeg": _ffmpeg(),
        "node": _node(),
        "chrome": {"ok": bool(core.CHROME and (pathlib.Path(core.CHROME).is_file() or shutil.which(core.CHROME))),
                   "found": core.CHROME, "env": "CHROME wins when set"},
        "whisper": {"ok": bool(wb), "found": wb, "order": "mlx-whisper (Apple Silicon), faster-whisper, openai-whisper",
                    "note": "a hosted transcription service only with the user's consent", "model": _whisper_model(wb)},
        "clipboard": {"ok": bool(clip), "found": clip},
    }
    optional = {
        "fonttools": {"ok": importlib.util.find_spec("fontTools") is not None, "for": "title glyph check (skipped without it)"},
        "opencv_mediapipe": {"ok": None, "for": "cutouts and title placement; the skills make a per-video work/.venv when needed"},
        "uv": {"ok": bool(shutil.which("uv")), "found": _ver(["uv", "--version"]) if shutil.which("uv") else None,
               "for": "recommended: the skills make work/.venv with it on Python 3.12 (without it, python3 -m venv)"},
        "yt-dlp": {"ok": bool(shutil.which("yt-dlp")), "found": _ver(["yt-dlp", "--version"]) if shutil.which("yt-dlp") else None,
                   "for": "reel-reference: download a reference reel and its captions (without it, pass a file the user saved)"},
        "AUPHONIC_API_KEY": {"ok": bool(key), "found": f"found in {key}" if key else None,
                             "for": f"optional Auphonic voice processing; set it in the environment or {core.env_file()}"},
    }
    for k, v in items.items():
        if not v["ok"] and "install" not in v:
            v["install"] = _install(k)
    if not optional["fonttools"]["ok"]:
        optional["fonttools"]["install"] = _install("fonttools")
    if not optional["yt-dlp"]["ok"]:
        optional["yt-dlp"]["install"] = _install("yt-dlp")
    missing = [k for k, v in items.items() if not v["ok"]]
    return {"status": "ok" if not missing else "missing: " + ", ".join(missing),
            "os": {"name": _os(), "platform": platform.platform(), "machine": platform.machine()},
            "state": str(core.STATE), "required": items, "optional": optional}
