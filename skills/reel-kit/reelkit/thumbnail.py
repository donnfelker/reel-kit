"""Cover and thumbnail: `reelkit thumbnail candidates` and `reelkit thumbnail make`.

Option (style key "thumbnail" via style.get, default "frame"):
  "frame"             a frame of this video with the title text in the theme
  "reference:<name>"  the same, laid out by $STATE/thumbnails/<name>.json (written from a reference image)
  "none"              nothing is made; the user sets the cover on the platform
Writes work/thumbnail/ (candidates, frames, cover_<ts>.jpg, thumb_<ts>.jpg, thumbnail.json for verify),
final/<slug>-cover.jpg (1080x1920) and, when YouTube is a platform, final/<slug>-thumb.jpg (1280x720).
"""
import html, json, math, pathlib, re, shutil, subprocess, tempfile
from .core import CHROME, KIT, STATE, W, H, chrome_shot, die, dump, ffmpeg, load, paths, probe, stamp, theme, theme_name
from . import layout as L

CAP = 0.7            # cap height as a share of the font size (Montserrat 0.70, Inter 0.73)
RULE_PX = 12         # text at least this tall when the image is shown 200 px wide
SAMPLES = 24
TW, TH = 1280, 720
DEFAULT = {           # the "frame" option, and the base every reference style is laid over
    "text_size": 130, "max_words": 5, "placement": "bottom", "font": "display", "treatment": "outline",
    "accent": "last", "case": "upper",
    "colors": {"text": "paper", "outline": "ink", "card": "paper", "card_text": "ink", "accent": "accent"},
}
SCORER = KIT.parent / "reel-thumbnail/scripts/frame_scores.py"


def option(reel):
    """The thumbnail option from the style resolver (reel.json, style, profile), default "frame"."""
    from .style import get
    return get(reel, "thumbnail") or "frame"


def style_of(opt, name=None):
    """DEFAULT, laid over by $STATE/thumbnails/<name>.json for "reference:<name>" (or --style <name>)."""
    name = name or (opt.split(":", 1)[1] if opt.startswith("reference:") else None)
    s = json.loads(json.dumps(DEFAULT))
    if name:
        f = STATE / "thumbnails" / f"{name}.json"
        if not f.exists():
            have = sorted(x.stem for x in (STATE / "thumbnails").glob("*.json")) if (STATE / "thumbnails").is_dir() else []
            die(f"no thumbnail style {f}; have {', '.join(have) or 'none'} (SKILL.md says how to write one)")
        d = load(f)
        s.update({k: v for k, v in d.items() if k != "colors"})
        s["colors"].update(d.get("colors") or {})
        s["name"] = name
    return s


def _plats(p):
    from .style import get
    return get(p.reel, "platforms") or ["instagram"]


def youtube(p):
    return any(L.ALIAS.get(x, x) == "youtube-shorts" for x in _plats(p))


def source(p, given=None):
    """The file frames come from: --source, else the A-cut (no burned captions), else the picture track or newest render."""
    if given:
        f = pathlib.Path(given)
        return f if f.is_file() else die(f"no file {f}")
    renders = sorted(p.renders.glob("*.mp4"), key=lambda f: f.stat().st_mtime) if p.renders.is_dir() else []
    raw = sorted(p.raw.glob("*")) if p.raw.is_dir() else []
    for f in [p.acut, p.picture, *reversed(renders), *raw]:
        if f.is_file():
            return f
    die("no A-cut, picture or render to take frames from; run the A-cut first or pass --source")


def _sharp_ffmpeg(src, t):
    """Mean edge strength of a frame (fallback when there is no OpenCV venv)."""
    r = subprocess.run(["ffmpeg", "-hide_banner", "-nostdin", "-loglevel", "error", "-ss", f"{t:.3f}", "-i", str(src), "-frames:v", "1",
                        "-vf", "scale=270:-2,edgedetect,signalstats,metadata=print:key=lavfi.signalstats.YAVG:file=-", "-f", "null", "-"],
                       capture_output=True, text=True)
    m = re.search(r"YAVG=([\d.]+)", r.stdout)
    return float(m.group(1)) if m else 0.0


def scores(p, src, times):
    """[{t, face, eyes, sharp}] and how they were scored."""
    py = p.work / ".venv/bin/python"
    if not py.exists():
        py = p.work / ".venv/Scripts/python.exe"
    if py.exists():
        r = subprocess.run([str(py), str(SCORER), str(src), *[f"{t:.3f}" for t in times]], capture_output=True, text=True)
        if r.returncode == 0:
            return json.loads(r.stdout), "face, eyes and sharpness (OpenCV in work/.venv)"
        print(f"reelkit: face scoring failed, using sharpness only: {r.stderr.strip()[-300:]}")
    return ([{"t": t, "face": None, "eyes": 0, "sharp": _sharp_ffmpeg(src, t)} for t in times],
            "sharpness only (no work/.venv with OpenCV: no face check)")


def _still(src, t, out, w=W, h=H):
    ffmpeg("-ss", f"{t:.3f}", "-i", src, "-frames:v", "1", "-vf",
           f"scale={w}:{h}:force_original_aspect_ratio=increase,crop={w}:{h}", out)
    return out


def candidates(root=None, src=None, n=3):
    """n frames, one from each equal part of the reel: a face first, then open eyes, then the sharpest.
    Writes work/thumbnail/candidates.json, cand-<i>.jpg and review/thumbnail-candidates.png."""
    p = paths(root)
    if option(p.reel) == "none":
        return {"thumbnail": "none", "note": "thumbnail option is none: nothing made"}
    src = source(p, src)
    D = probe(src)["duration"]
    times = [round(D * (0.05 + 0.9 * i / (SAMPLES - 1)), 2) for i in range(SAMPLES)]
    rows, how = scores(p, src, times)
    vh = (probe(src).get("video") or {}).get("height") or H
    picks = []
    for k in range(n):
        part = [r for r in rows if D * k / n <= r["t"] < D * (k + 1) / n] or rows
        best = max(part, key=lambda r: (r["face"] is not None, r["eyes"], r["sharp"]))
        picks.append(best)
    out = p.work / "thumbnail"
    out.mkdir(parents=True, exist_ok=True)
    cands = []
    for i, r in enumerate(picks, 1):
        f = _still(src, r["t"], out / f"cand-{i}.jpg")
        face_y = round(100 * (r["face"][1] + r["face"][3] / 2) / vh) if r["face"] else None
        cands.append({"n": i, "t": r["t"], "file": str(f.relative_to(p.root)), "face": r["face"] is not None,
                      "eyes": r["eyes"], "sharp": r["sharp"], "face_y_pct": face_y})
    dump(out / "candidates.json", {"source": str(src.resolve()), "scored": how, "candidates": cands, "samples": rows})
    sheet = _sheet(p, out, cands)
    return {"source": str(src), "scored": how, "candidates": cands, "sheet": str(sheet.relative_to(p.root))}


def _sheet(p, out, cands):
    """The candidates side by side at 360x640 with the grid crop outlined, for Stop 3."""
    g = L.zones(_plats(p)).get("grid")
    d = pathlib.Path(tempfile.mkdtemp(prefix="reelkit-thumb-"))
    theme(theme_name(p.reel), d)
    k = 360 / W
    cells = ""
    for c in cands:
        gl = (f'<div style="position:absolute;left:0;right:0;top:{g["y"] * k:.0f}px;height:{g["h"] * k:.0f}px;border:2px dashed #ffd600"></div>' if g else "")
        what = ("face, " + ("eyes open" if c["eyes"] >= 2 else f"{c['eyes']} eye(s) found")) if c["face"] else "no face check"
        cells += (f'<div class="c"><div class="im" style="background-image:url({(p.root / c["file"]).as_uri()})">{gl}</div>'
                  f'<div class="l"><b>{c["n"]}</b> {c["t"]:.2f} s <span>{what}</span></div></div>')
    page = (f'<!doctype html><html><head><meta charset="utf-8"><style>{(d / "theme.css").read_text()}'
            'body{margin:0;background:#1b1d20;font-family:Body;color:#fff;display:flex;gap:24px;padding:24px}'
            '.c{width:360px}.im{position:relative;width:360px;height:640px;background:center/cover;border-radius:8px;overflow:hidden}'
            '.l{font-size:22px;margin-top:10px}.l b{font-family:Display;font-size:28px;margin-right:8px}.l span{color:#aab;font-size:18px;margin-left:8px}'
            f'</style></head><body>{cells}</body></html>')
    (d / "sheet.html").write_text(page)
    p.review.mkdir(parents=True, exist_ok=True)
    w = 24 + len(cands) * (360 + 24)
    return chrome_shot(d / "sheet.html", p.review / "thumbnail-candidates.png", w=w, h=730)


# ---------- make ----------

def _color(tok, colors):
    return colors.get(tok, tok) if isinstance(tok, str) else tok


def _text_html(text, accent):
    words = text.split()
    pick = {"last": len(words) - 1, "first": 0}.get(accent)
    if isinstance(accent, str) and accent not in ("last", "first", "none"):     # a word to highlight
        pick = next((i for i, w in enumerate(words) if w.strip(".,!?:;").lower() == accent.lower()), None)
    return " ".join(f'<span class="ac">{html.escape(w)}</span>' if i == pick else html.escape(w) for i, w in enumerate(words))


def _min_size(width):
    return math.ceil(RULE_PX / CAP * width / 200)


def _draw(d, cfg, text_html, png):
    page = (KIT / "templates/thumbnail.html").read_text()
    page = page.replace("/*THEME*/", (d / "theme.css").read_text()).replace("/*CFG*/{}", json.dumps(cfg)).replace("<!--TEXT-->", text_html)
    f = d / f"{cfg['kind']}.html"
    f.write_text(page)
    if not CHROME:
        die("no Chrome or Chromium found; install one or set CHROME=/path/to/chrome (`reelkit doctor` checks)")
    dom = subprocess.run([CHROME, "--headless=new", "--disable-gpu", "--hide-scrollbars", "--force-device-scale-factor=1",
                          "--virtual-time-budget=3000", f"--window-size={cfg['W']},{cfg['H']}", "--dump-dom", f.resolve().as_uri()],
                         capture_output=True, text=True).stdout
    m = re.search(r'data-box="([\d,.-]+)"', dom)
    if not m:
        die(f"could not measure the text in {f} (Chrome gave no data-box)")
    x, y, w, h, s = [int(float(v)) for v in m.group(1).split(",")]
    chrome_shot(f, png, w=cfg["W"], h=cfg["H"])
    return {"box": [x, y, w, h], "font_px": s}


def make(root=None, frame=None, text=None, style=None, src=None):
    p = paths(root)
    opt = option(p.reel)
    if opt == "none" and not style:
        return {"thumbnail": "none", "note": "thumbnail option is none: nothing made; the user sets the cover on the platform"}
    if frame is None:
        die("--frame <seconds>: pick one from `reelkit thumbnail candidates` (review/thumbnail-candidates.png)")
    st = style_of(opt, style)
    out = p.work / "thumbnail"
    out.mkdir(parents=True, exist_ok=True)
    cj = load(out / "candidates.json") if (out / "candidates.json").exists() else {}
    src = source(p, src or cj.get("source"))
    text = (text or p.reel.get("thumbnail_text") or p.reel.get("title") or "").strip()
    if not text:
        die('no text: pass --text "..." or set reel.json "thumbnail_text" (or "title")')
    words = len(text.split())
    warn = f"{words} words is over the style's max_words {st['max_words']}: shorten it" if words > int(st["max_words"]) else None

    tf = L._theme_file(theme_name(p.reel))
    colors = load(tf)["colors"] if tf else {}
    c = st["colors"]
    if st["treatment"] == "card":
        fg, bg, ac_fg, ac_bg = _color(c["card_text"], colors), _color(c["card"], colors), _color(c["card_text"], colors), _color(c["accent"], colors)
        pairs = [["text on card", fg, bg], ["accent word", ac_fg, ac_bg]]
    else:
        fg, bg, ac_fg, ac_bg = _color(c["text"], colors), _color(c["outline"], colors), _color(c["accent"], colors), _color(c["outline"], colors)
        pairs = [["text on outline", fg, bg], ["accent word on outline", ac_fg, bg]]
    if st.get("accent") == "none":
        pairs = pairs[:1]
    fam = {"display": "Display", "body": "Body", "mono": "Mono"}.get(st["font"], "Display")
    weight = "var(--display-weight)" if fam == "Display" else (700 if fam == "Mono" else 800)
    fid = next((x for x in cj.get("candidates", []) if abs(x["t"] - frame) < 0.05), {})
    face_y = fid.get("face_y_pct") or 30

    d = pathlib.Path(tempfile.mkdtemp(prefix="reelkit-thumb-"))
    theme(theme_name(p.reel), d)
    _still(src, frame, d / "frame.png")
    base = {"frame": "frame.png", "family": fam, "weight": weight, "treatment": st["treatment"], "placement": st["placement"],
            "upper": st.get("case", "upper") == "upper", "colors": {"fg": fg, "bg": bg, "ac_fg": ac_fg, "ac_bg": ac_bg}}
    z = L.zones(_plats(p))
    g = z.get("grid") or {"x": 0, "y": 0, "w": W, "h": H}
    th = _text_html(text, st.get("accent", "last"))
    ts = stamp()
    res = {"option": opt, "style": st.get("name", "frame"), "text": text, "frame_s": frame, "source": str(src), "pairs": pairs,
           "rule": {"cap": CAP, "px_at_200": RULE_PX}, "grid": [g["x"], g["y"], g["w"], g["h"]], "made": ts}

    kinds = [("cover", W, H, f"-cover.jpg")] + ([("thumb", TW, TH, "-thumb.jpg")] if youtube(p) else [])
    for kind, w, h, suf in kinds:
        cfg = dict(base, kind=kind, W=w, H=h, size=max(int(st["text_size"]), _min_size(w)), min=_min_size(w))   # never below the 200 px rule
        if kind == "cover":
            cfg.update(win={"x": 0, "y": 0, "w": w, "h": h}, faceY=50, align="center",
                       area={"x": g["x"] + 80, "y": g["y"] + 60, "w": g["w"] - 160, "h": min(560, g["h"] - 120)})
            if st["placement"] == "bottom":
                cfg["area"]["y"] = g["y"] + g["h"] - 60 - cfg["area"]["h"]
            elif st["placement"] == "middle":
                cfg["area"]["y"] = g["y"] + (g["h"] - cfg["area"]["h"]) // 2
        else:
            cfg.update(win={"x": 640, "y": 0, "w": 640, "h": 720}, faceY=face_y, align="left",
                       area={"x": 56, "y": 48, "w": 560, "h": 624})
        png = d / f"{kind}.png"
        m = _draw(d, cfg, th, png)
        jpg = out / f"{kind}_{ts}.jpg"
        ffmpeg("-i", png, "-q:v", "2", jpg)
        p.final.mkdir(parents=True, exist_ok=True)
        fin = p.final_file(suf)
        shutil.copy2(jpg, fin)
        res[kind] = {"file": str(jpg.relative_to(p.root)), "final": str(fin.relative_to(p.root)), "size": [w, h],
                     "box": m["box"], "font_px": m["font_px"], "min_px": cfg["min"]}
    dump(out / "thumbnail.json", res)
    res["warn"] = warn
    return res


# ---------- checks ----------

def _rgb(c):
    c = c.strip()
    m = re.match(r"rgba?\(([^)]+)\)", c)
    if m:
        return tuple(float(v) / 255 for v in m.group(1).split(",")[:3])
    c = c.lstrip("#")
    if len(c) == 3:
        c = "".join(ch * 2 for ch in c)
    return tuple(int(c[i:i + 2], 16) / 255 for i in (0, 2, 4))


def contrast(a, b):
    """WCAG contrast ratio of two CSS colors (hex or rgb/rgba)."""
    def lum(c):
        r, g, b = [x / 12.92 if x <= 0.03928 else ((x + 0.055) / 1.055) ** 2.4 for x in _rgb(c)]
        return 0.2126 * r + 0.7152 * g + 0.0722 * b
    la, lb = sorted((lum(a), lum(b)), reverse=True)
    return (la + 0.05) / (lb + 0.05)
