"""Shared helpers: paths, ffmpeg/ffprobe, headless Chrome, JSON, timestamps."""
import json, os, pathlib, shutil, subprocess, sys, time

KIT = pathlib.Path(__file__).resolve().parent.parent          # <plugin>/skills/reel-kit
THR = KIT.parent / "talking-head"                              # <plugin>/skills/talking-head


def _state():
    """The user's state folder: $REEL_KIT_HOME, else ~/.config/reel-kit (the old ~/.config/talking-head-reel still works)."""
    if os.environ.get("REEL_KIT_HOME"):
        return pathlib.Path(os.environ["REEL_KIT_HOME"]).expanduser()
    new, old = pathlib.Path("~/.config/reel-kit").expanduser(), pathlib.Path("~/.config/talking-head-reel").expanduser()
    return old if (old / "profile.json").exists() and not (new / "profile.json").exists() else new


STATE = _state()
SFX_DIR = THR / "assets/sfx"


def _chrome_candidates():
    win = [pathlib.Path(os.environ.get(v, "")) / "Google/Chrome/Application/chrome.exe"
           for v in ("PROGRAMFILES", "PROGRAMFILES(X86)", "LOCALAPPDATA") if os.environ.get(v)]
    return ["/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
            "/Applications/Chromium.app/Contents/MacOS/Chromium", *map(str, win),
            "google-chrome", "google-chrome-stable", "chromium", "chromium-browser", "chrome"]


def _chrome():
    """$CHROME wins, then the usual macOS, Windows and Linux installs. None when nothing is found."""
    if os.environ.get("CHROME"):
        return os.environ["CHROME"]
    for c in _chrome_candidates():
        if pathlib.Path(c).is_file():
            return c
        if shutil.which(c):
            return shutil.which(c)
    return None


CHROME = _chrome()
W, H, FPS = 1080, 1920, 30
SAFE_TOP = 220            # iPhone cutout + Instagram header
COL = (80, 940)           # x column every element stays inside


def die(msg):
    sys.exit(f"reelkit: {msg}")


def load(p):
    return json.loads(pathlib.Path(p).read_text())


def dump(p, obj):
    pathlib.Path(p).write_text(json.dumps(obj, indent=1, ensure_ascii=False) + "\n")


def stamp():
    return time.strftime("%Y-%m-%d_%H-%M-%S")


def fresh(path):
    """Never overwrite: refuse a path that exists."""
    p = pathlib.Path(path)
    if p.exists():
        die(f"{p} exists; pick a new name (renders are never overwritten)")
    return p


def sh(cmd, quiet=False, **kw):
    cmd = [str(c) for c in cmd]
    if not quiet:
        print("$", " ".join(cmd)[:400], flush=True)
    return subprocess.run(cmd, check=True, **kw)


def ffmpeg(*args, quiet=True):
    return sh(["ffmpeg", "-hide_banner", "-nostdin", "-loglevel", "error", "-y", *args], quiet=quiet)


def ffmpeg_stderr(*args):
    """Run ffmpeg for its analysis output (ebur128, silencedetect, astats)."""
    r = subprocess.run(["ffmpeg", "-hide_banner", "-nostdin", "-nostats", *map(str, args)], capture_output=True, text=True)
    return r.stderr


def probe(path):
    """Duration of the file and of each stream, plus video size and fps."""
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries",
                        "format=duration:stream=codec_type,duration,width,height,r_frame_rate,nb_frames",
                        "-of", "json", str(path)], capture_output=True, text=True, check=True)
    d = json.loads(r.stdout)
    out = {"duration": float(d["format"].get("duration", 0))}
    for s in d.get("streams", []):
        k = s["codec_type"]
        if k in out:
            continue
        e = {"duration": float(s.get("duration") or out["duration"])}
        if k == "video":
            n, m = s["r_frame_rate"].split("/")
            e.update(width=s["width"], height=s["height"], fps=round(int(n) / int(m), 3), frames=int(s.get("nb_frames") or 0))
        out[k] = e
    return out


def chrome_shot(html, png, w=W, h=H, budget=3000):
    """Screenshot a local HTML file with headless Chrome. Fonts need the budget to load."""
    if not CHROME:
        die("no Chrome or Chromium found; install one or set CHROME=/path/to/chrome (`reelkit doctor` checks)")
    html = pathlib.Path(html).resolve()
    png = pathlib.Path(png).resolve()
    sh([CHROME, "--headless=new", "--disable-gpu", "--hide-scrollbars", "--force-device-scale-factor=1",
        f"--virtual-time-budget={budget}", f"--window-size={w},{h}", f"--screenshot={png}", html.as_uri()],
       quiet=True, capture_output=True)
    return png


def profile():
    p = STATE / "profile.json"
    return load(p) if p.exists() else {}


def hf():
    """The pinned HyperFrames CLI."""
    return ["npx", "--yes", f"hyperframes@{profile().get('hyperframes_version', '0.9.13')}"]


def video_root(start=None):
    """The video folder: the nearest folder (cwd or a parent) that holds reel.json."""
    p = pathlib.Path(start or os.getcwd()).resolve()
    for d in [p, *p.parents]:
        if (d / "reel.json").exists():
            return d
    die("no reel.json in this folder or its parents; run from the video folder")


def theme(name, *dests):
    """Write theme.css + fonts into each folder (talking-head's apply_theme.py)."""
    sh([sys.executable, THR / "scripts/apply_theme.py", name, *dests], quiet=True)


def sfx_dirs():
    """Where SFX are looked up, first match wins: profile sfx_dir, $STATE/sfx (downloaded), then the bundled set."""
    d = profile().get("sfx_dir")
    return [p for p in [pathlib.Path(d).expanduser() if d else None, STATE / "sfx", SFX_DIR] if p]


def sfx_path(name):
    for d in sfx_dirs():
        if (d / f"{name}.wav").exists():
            return d / f"{name}.wav"
    die(f"no SFX named {name} in {', '.join(map(str, sfx_dirs()))}; add one with `reelkit sfxadd`")


def theme_name(reel_json=None):
    """reel.json theme, else the profile's design system theme, else the profile theme, else the bundled clean."""
    pr = profile()
    return ((reel_json or {}).get("theme") or (pr.get("design_system") or {}).get("theme") or pr.get("theme") or "clean")


def clipboard(text):
    """Copy text to the clipboard: pbcopy (macOS), clip.exe (Windows), wl-copy or xclip/xsel (Linux). False when none works."""
    for cmd in (["pbcopy"], ["clip.exe"], ["clip"], ["wl-copy"], ["xclip", "-selection", "clipboard"], ["xsel", "--clipboard", "--input"]):
        if shutil.which(cmd[0]):
            enc = "utf-16" if cmd[0].startswith("clip") else "utf-8"     # clip.exe reads UTF-16 with a BOM
            if subprocess.run(cmd, input=text.encode(enc)).returncode == 0:
                return True
    return False


def reveal(path):
    """Show a file in the file manager: open -R (macOS), explorer /select, (Windows), xdg-open on its folder (Linux)."""
    p = pathlib.Path(path).resolve()
    if sys.platform == "darwin":
        cmd = ["open", "-R", str(p)] if p.exists() else ["open", str(p.parent)]
    elif os.name == "nt":
        cmd = ["explorer", f"/select,{p}"]
    else:
        cmd = ["xdg-open", str(p if p.is_dir() else p.parent)]
    if not shutil.which(cmd[0]):
        return False
    subprocess.run(cmd)        # explorer returns 1 even when it works
    return True
