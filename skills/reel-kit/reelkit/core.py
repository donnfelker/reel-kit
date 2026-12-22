"""Shared helpers: paths, ffmpeg/ffprobe, headless Chrome, JSON, timestamps."""
import json, os, pathlib, re, shutil, subprocess, sys, time

KIT = pathlib.Path(__file__).resolve().parent.parent          # <plugin>/skills/reel-kit
THR = KIT.parent / "talking-head"                              # <plugin>/skills/talking-head


def _home():
    """Machine-wide folder: $REEL_KIT_HOME, else ~/.config/reel-kit (the old ~/.config/talking-head-reel still works).
    It holds workspaces.json, and the profile of anyone not using workspaces yet."""
    if os.environ.get("REEL_KIT_HOME"):
        return pathlib.Path(os.environ["REEL_KIT_HOME"]).expanduser()
    new, old = pathlib.Path("~/.config/reel-kit").expanduser(), pathlib.Path("~/.config/talking-head-reel").expanduser()
    return old if (old / "profile.json").exists() and not (new / "profile.json").exists() else new


def workspace_of(path=None):
    """The workspace a path is in: the nearest folder (the path or a parent) with a .reel-kit/ inside. None outside all."""
    p = pathlib.Path(path or os.getcwd()).expanduser().resolve()
    for d in [p, *p.parents]:
        if (d / ".reel-kit").is_dir():
            return d
    return None


HOME = _home()
WORKSPACE = workspace_of()
STATE = WORKSPACE / ".reel-kit" if WORKSPACE else HOME      # the active state: the workspace's, else the legacy home
SFX_DIR = THR / "assets/sfx"

# The video folder layout, relative to the folder with reel.json. Every command reads paths from paths(root).
LAYOUT = {
    "raw": "raw",
    "work": "work",
    "transcripts": "work/transcripts",
    "audio": "work/audio",
    "cutout": "work/cutout",
    "captions": "work/captions",
    "project": "work/project",
    "renders": "work/renders",
    "storyboard": "work/storyboard",          # the sheet's working files: stills/, theme.css, contact.html
    "keep_config": "work/keep_config.json",
    "acut": "work/acut-norm.mp4",
    "picture": "work/picture.mp4",
    "scenes": "work/scenes.json",
    "review": "review",
    "contact_sheet": "review/contact-sheet.png",
    "storyboard_md": "review/storyboard.md",
    "timings": "work/timings.jsonl",         # one line per timed command (timings.py)
    "reference": "work/reference",           # reel-reference: one folder per reference reel
    "final": "final",
    "versions": "final/versions",
}
# Where folders made before 2.0 keep the same files. `reelkit migrate` records the ones that exist in reel.json "paths".
OLD_LAYOUT = {
    "transcripts": "transcripts",
    "project": "project",
    "renders": "project/renders",
    "storyboard": "storyboard",
    "scenes": "storyboard/scenes.json",
    "contact_sheet": "storyboard/contact-sheet.png",
    "storyboard_md": "storyboard/storyboard.md",
}


_WARNED = set()


class Paths:
    """Every path of one video folder. p = paths(root): p.root, p.slug, p.reel (reel.json as loaded), and one
    pathlib.Path per LAYOUT key (p.acut, p.scenes, p.transcripts, p.renders...). A key recorded in reel.json "paths"
    (an old folder after `reelkit migrate`) wins over LAYOUT; reel.json "acut" and "scenes" win over both.
    p.final_file("-instagram.mp4") is final/<slug>-instagram.mp4."""

    def __init__(self, root):
        self.root = pathlib.Path(root).resolve()
        rj = self.root / "reel.json"
        self.reel = load(rj) if rj.exists() else {}
        rec = self.reel.get("paths") or {}
        for k, rel in LAYOUT.items():
            setattr(self, k, self.root / (self.reel.get(k) if k in ("acut", "scenes") and self.reel.get(k) else rec.get(k, rel)))
        self.slug = self.reel.get("slug") or re.sub(r"^\d{8}-", "", self.root.name)
        if self.root not in _WARNED and not rec and not self.reel.get("folder_layout") and any((self.root / d).is_dir() for d in ("storyboard", "project", "transcripts")):
            print(f"reelkit: {self.root.name} uses the old layout (storyboard/, project/ or transcripts/ at the top); "
                  "run `reelkit migrate` in it so commands find those files", file=sys.stderr)
            _WARNED.add(self.root)

    def final_file(self, suffix):
        return self.final / f"{self.slug}{suffix}"


def paths(root=None):
    """Paths of the video folder at root (default: the one the cwd is in)."""
    return Paths(root or video_root())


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
# Theme "card": how text cards sit on the picture. Each is a set of CSS variables the .card rule reads (plates.CSS);
# "lifted" sets none, so a theme without the key looks as it always did.
CARD_STYLES = {
    "lifted": {},
    "flat": {"--card-border": "0 solid transparent", "--card-shadow": "none"},
    "outline": {"--card-border": "3px solid var(--ink)", "--card-shadow": "none"},
    "accent-line": {"--card-border": "0 solid transparent", "--card-shadow": "inset 0 -10px 0 var(--accent), 0 18px 40px var(--shadow)"},
}

SAFE_TOP = 150            # the phone's notch and status bar (platforms/instagram-reels.json top)
COL = (60, 1020)          # x column every element stays inside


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
    """Duration of the file and of each stream, plus video size and fps and the audio sample rate."""
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries",
                        "format=duration:stream=codec_type,duration,width,height,r_frame_rate,nb_frames,sample_rate",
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
        elif k == "audio":
            e["sample_rate"] = int(s["sample_rate"])
        out[k] = e
    return out


def chrome_shot(html, png, w=W, h=H, budget=3000, flags=()):
    """Screenshot a local HTML file with headless Chrome. Fonts need the budget to load."""
    if not CHROME:
        die("no Chrome or Chromium found; install one or set CHROME=/path/to/chrome (`reelkit doctor` checks)")
    html = pathlib.Path(html).resolve()
    png = pathlib.Path(png).resolve()
    sh([CHROME, "--headless=new", "--disable-gpu", "--hide-scrollbars", "--force-device-scale-factor=1",
        *flags, f"--virtual-time-budget={budget}", f"--window-size={w},{h}", f"--screenshot={png}", html.as_uri()],
       quiet=True, capture_output=True)
    return png


def profile():
    p = STATE / "profile.json"
    return load(p) if p.exists() else {}


def hf():
    """The pinned HyperFrames CLI."""
    return ["npx", "--yes", f"hyperframes@{profile().get('hyperframes_version', '0.9.13')}"]


def find_root(start=None):
    """The nearest folder (start or a parent) that holds reel.json, or None."""
    p = pathlib.Path(start or os.getcwd()).resolve()
    return next((d for d in [p, *p.parents] if (d / "reel.json").exists()), None)


def video_root(start=None):
    """The video folder: the nearest folder (cwd or a parent) that holds reel.json."""
    return find_root(start) or die("no reel.json in this folder or its parents; run from the video folder")


def theme(name, *dests):
    """Write theme.css + fonts into each folder (talking-head's apply_theme.py)."""
    sh([sys.executable, THR / "scripts/apply_theme.py", name, *dests], quiet=True)


def env_file(start=None):
    """The .env that holds this workspace's keys: <workspace>/.reel-kit/.env (else $REEL_KIT_HOME/.env outside workspaces)."""
    ws = workspace_of(start) if start else WORKSPACE
    return (ws / ".reel-kit" if ws else HOME) / ".env"


def secret(name, start=None):
    """An API key: the environment first, then the workspace .env (NAME=value lines). Returns (value, where it was found)
    or (None, None). Never print or log the value; report only the place."""
    if os.environ.get(name):
        return os.environ[name].strip(), "environment"
    # the workspace or home .env first, then ~/.config/reel-kit/.env (people put it there while on the old home)
    for f in dict.fromkeys([env_file(start), pathlib.Path("~/.config/reel-kit/.env").expanduser()]):
        if f.is_file():
            for line in f.read_text(errors="ignore").splitlines():
                k, sep, v = line.strip().removeprefix("export ").partition("=")
                if sep and k.strip() == name and v.strip().strip("'\""):
                    return v.strip().strip("'\""), str(f)
    return None, None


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
    """reel.json theme, else the style's, else the profile's design system theme, else the profile theme, else clean."""
    from .style import value
    pr = profile()
    return ((reel_json or {}).get("theme") or value(reel_json, "theme") or (pr.get("design_system") or {}).get("theme")
            or pr.get("theme") or "clean")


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
