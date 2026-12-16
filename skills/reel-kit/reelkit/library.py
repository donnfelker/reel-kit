"""A user's own motion graphics library: made with the reel-motion-library skill, drawn by the `motion` plate (motion.py).

    $STATE/motion/<name>/
      library.json          name, status (draft | saved), theme, fonts (the pairing), background, reference, builtin
      base.js               the style's shared parts: panel, entrances, backgrounds
      graphics/<id>.js      RKMotion.add('<id>', p => ({ html, seek, exit }))
      graphics/<id>.json    when to use it, its fields, an example; "timing" for the preview, "source" for a copied graphic
      plan.json             the graphics to make (optional): `motion check` lists the missing ones
      review/               pages and sheets, rewritten on every run

  new <name>       an empty library
  frames <video>   one reference graphic, frame by frame
  compare <id>     the reference, the copy and their difference at the same times
  check            every graphic tested in Chrome: one JSON report and a sheet
  page             the moving review page: the graphics, or with --looks the font pairings, colors and backgrounds
  save <draft>     its final name, theme and background
  use <name>       new reels use it ("builtin" goes back to the ready-made set)"""
import html, json, pathlib, re, shutil, subprocess
from . import motion as M, templates as TP
from .core import CHROME, STATE, THR, chrome_shot, die, dump, ffmpeg, load, probe, theme, theme_name

NAME = re.compile(r"[a-z0-9][a-z0-9-]*")
NEED = ("name", "group", "category", "use_when", "listen_for", "not_when", "example")
VIDEO = (".mp4", ".mov", ".m4v", ".webm", ".mkv")
# A frame is drawn by seeking to a time, so anything with its own clock or a download renders differently, or not at all.
UNSAFE = {r"Math\.random": "Math.random (use fixed numbers)",
          r"Date\.now|new Date|performance\.now": "the clock (use t)",
          r"setTimeout|setInterval|requestAnimationFrame": "a timer (use t)",
          r"@keyframes|\banimation\s*:|\btransition\s*:": "a CSS animation (use seek(t))",
          r"\bfetch\(|XMLHttpRequest|https?://(?!www\.w3\.org)": "the network (keep everything in the file)"}
HARD_COLOR = re.compile(r"""(?:fill|stroke|color|background)\s*[:=]\s*["']?\s*#[0-9a-fA-F]{3,8}\b""")
HARD_FONT = re.compile(r"""font-family\s*[:=]\s*["']?\s*(?!["']?(?:var\(|Display|Body|Mono))""")


def current():
    return M.library() or die("no motion graphics library in use: pass --library <name>, or run `reelkit motion use <name>`")


def listing():
    out = []
    for f in sorted(M.LIBS.glob("*/library.json")):
        lib = load(f)
        out.append({"name": f.parent.name, **{k: lib.get(k) for k in ("status", "theme", "fonts", "background")},
                    "graphics": len(list((f.parent / "graphics").glob("*.json")))})
    return out


def _picked(only=None):
    current()
    gs = M.graphics()
    if only:
        ids = [k.strip() for k in only.split(",") if k.strip()]
        for k in ids:
            if k not in gs:
                die(f"no graphic {k!r} in this library")
        gs = {k: gs[k] for k in ids}
    return gs or die("this library has no graphics yet: write graphics/<id>.js and graphics/<id>.json")


def _has_theme(name):
    return any((d / f"{name}.json").exists() for d in (STATE / "themes", THR / "themes"))


# ---------- make, name, use ----------

def new(name, reference=None, theme_=None):
    if not NAME.fullmatch(name or ""):
        die("library names are lowercase letters, digits and -")
    d = M.LIBS / name
    if d.exists():
        die(f"{d} exists; pick a new name (libraries are never overwritten)")
    (d / "graphics").mkdir(parents=True)
    shutil.copy(M.DIR / "library-base.js", d / "base.js")
    dump(d / "library.json", {"name": name, "status": "draft", "theme": theme_, "fonts": None, "background": None, "reference": reference, "builtin": False})
    return {"library": name, "folder": str(d), "next": f"write graphics/<id>.js and <id>.json, then `reelkit motion check --library {name}`"}


def save(draft, name, theme_=None, fonts=None, background=None):
    """Give a draft its final name. The folder is renamed, so no half-made twin is left behind."""
    src, d = M.LIBS / draft, M.LIBS / name
    if not (src / "library.json").exists():
        die(f"no library {draft!r} in {M.LIBS}")
    if not NAME.fullmatch(name):
        die("--name: lowercase letters, digits and - (the style and the font pairing, like paper-cut-syne-inter)")
    if theme_ and not _has_theme(theme_):
        die(f"no theme {theme_!r}; write it first: reelkit themeexplore <options.json> --pick \"<the line>\" --name {theme_}")
    if d != src:
        if d.exists():
            die(f"{d} exists; pick a new name (libraries are never overwritten)")
        src.rename(d)
    lib = {**load(d / "library.json"), "name": name, "status": "saved"}
    if theme_:
        lib["theme"] = theme_
    if fonts:
        lib["fonts"] = fonts
    if background:
        lib["background"] = None if background == "none" else background
    dump(d / "library.json", lib)
    return {"library": name, "folder": str(d), "graphics": len(list((d / "graphics").glob("*.json"))),
            **{k: lib.get(k) for k in ("theme", "fonts", "background")}, "next": f"reelkit motion use {name}"}


def use(name, style=None):
    """New reels use this library and its theme: set on the style, or on the profile when there is no style yet."""
    from . import style as S
    from .core import profile
    th = None
    if name != "builtin":
        f = M.lib_path(name) / "library.json"
        if not f.exists():
            die(f"no library {name!r} ({f} is missing); `reelkit state` lists them")
        th = load(f).get("theme")
    val = {"motion_library": name, **({"theme": th} if th else {})}
    style = style or profile().get("default_style")
    if style:
        f = S._file(style)
        if not f.exists():
            die(f"no style {style!r}; `reelkit style list`")
        dump(f, {**load(f), **val})
        return {**val, "set_on": f"style {style}", "file": str(f)}
    for k, v in val.items():
        S._set_profile(k, v)
    return {**val, "set_on": "profile", "file": str(STATE / "profile.json")}


# ---------- the reference ----------

def _vf(crop):
    if crop and not re.fullmatch(r"\d+:\d+:\d+:\d+", crop):
        die("crop is w:h:x:y in the video's own pixels")
    return (f"crop={crop}," if crop else "") + "scale=1080:1920:force_original_aspect_ratio=decrease,pad=1080:1920:(ow-iw)/2:(oh-ih)/2:color=black"


def _grab(video, t, crop, out):
    ffmpeg("-ss", f"{max(0, t):.3f}", "-i", video, "-frames:v", "1", "-vf", _vf(crop), out)
    return out.name


def frames(video, start, end, n=12, crop=None, out=None):
    """n frames of one reference graphic, timed from its start. The 1080x1920 frames stay beside the sheet, to measure on."""
    v = pathlib.Path(video).expanduser().resolve()
    if not v.exists():
        die(f"no file {v}")
    if start is None or end is None or not 0 <= start < end <= probe(v)["duration"] + 0.05:
        die("frames needs --from and --to: the seconds where the graphic starts and ends in the video")
    n = max(2, n)
    d = pathlib.Path(out or f"reference-graphic-{start:g}-{end:g}").expanduser().resolve()
    d.mkdir(parents=True, exist_ok=True)
    figs = ""
    for k in range(n):
        t = (end - start - 0.04) * k / (n - 1)
        figs += f'<figure><img src="{_grab(v, start + t, crop, d / f"f{k:02d}.png")}"><figcaption>{t:.2f} s (f{k:02d}.png)</figcaption></figure>'
    doc = d / "frames.html"
    doc.write_text("<!doctype html><meta charset=utf-8><style>body{margin:0;background:#f4f4f4;color:#111;font:700 18px/1.3 -apple-system,Helvetica,Arial,sans-serif;padding:20px}"
                   "div{display:grid;grid-template-columns:repeat(6,1fr);gap:12px}figure{margin:0}img{width:100%;display:block}figcaption{margin-top:4px}</style><div>" + figs + "</div>")
    return {"sheet": str(chrome_shot(doc, d / "frames.png", w=1800, h=40 + -(-n // 6) * 560)), "folder": str(d), "frame_size": "1080x1920",
            "source": {"video": str(v), "from": start, "to": end, "crop": crop}}


def compare(name, n=6):
    """The reference, the copy and their difference at the same times. Black in the difference row is a match."""
    lib, g = current(), _picked(name)[name]
    src = g.get("source") or die(f'{name}.json has no "source" ("video", "from", "to", "crop"), so there is nothing to compare it with')
    d = lib["dir"] / "review/compare"
    d.mkdir(parents=True, exist_ok=True)
    theme(lib.get("theme") or theme_name(), d)
    p = demo(name, g)
    span = min(p["e"], src["to"] - src["from"])
    ts = [round(span * (k + 0.5) / n, 3) for k in range(n)]
    ref = [f'<img src="{_grab(src["video"], src["from"] + t, src.get("crop"), d / f"{name}-{k}.png")}">' for k, t in enumerate(ts)]
    ours = [f'<div class="stage" data-t="{t}"></div>' for t in ts]
    row = lambda title, cells: f"<h2>{title}</h2><div class=r>" + "".join(f"<div class=f>{c}</div>" for c in cells) + "</div>"
    doc = d / f"{name}.html"
    doc.write_text(f"""<!doctype html><meta charset=utf-8><style>{(d / "theme.css").read_text()}
body{{margin:0;background:#f4f4f4;color:#111;font:700 20px -apple-system,Helvetica,Arial,sans-serif;padding:20px}} h2{{font-size:22px;margin:14px 0 8px}} .r{{display:flex;gap:12px}}
.f{{position:relative;width:324px;height:576px;overflow:hidden;background:var(--dark);isolation:isolate}} .f img{{position:absolute;width:100%;height:100%}}
.stage{{position:absolute;left:0;top:0;width:1080px;height:1920px;transform:scale(.3);transform-origin:0 0}} .f img + .stage{{mix-blend-mode:difference}}</style>
{row("Reference at " + ", ".join(f"{t:.2f}" for t in ts) + " s", ref)}{row("Copy", ours)}
{row("Difference: black is a match (the video behind the graphic shows through)", [a + b for a, b in zip(ref, ours)])}
{M.scripts([name])}<script>document.querySelectorAll('.stage').forEach(e => RKMotion.mount(e, {M.spec(p)}).seek(+e.dataset.t));</script>""")
    return {"compare": str(chrome_shot(doc, d / f"{name}.png", w=2040, h=1960)), "times": ts, "page": str(doc)}


# ---------- check ----------

def demo(name, g):
    """A graphic with its example data, as a plate that starts at 0. "timing" ({"dur", "land", "at": []}) sets the beats."""
    tm, src = g.get("timing") or {}, g.get("source")
    ex = json.loads(json.dumps(g["example"]))
    items = ex.get("items") or []
    dur = float(tm.get("dur") or (src["to"] - src["from"] if src else max(4.0, 2.7 + 0.35 * len(items))))
    for it, t in zip(items, tm.get("at") or []):
        it["at"] = t
    if tm.get("land") is not None:
        ex["land"] = tm["land"]
    return M.resolve({"id": f"d-{name}", "type": "motion", "graphic": name, "category": g["category"], **ex, "s": 0.0, "e": dur})


def _file_checks(lib, k):
    """(errors, warnings) from the two files alone: the facts the storyboard needs, and code that can't be rendered."""
    e, w, raw = [], [], load(lib["dir"] / "graphics" / f"{k}.json")
    e += [f"{k}.json has no {f!r}" for f in NEED if raw.get(f) in (None, "", [])]
    if raw.get("category") and raw["category"] not in TP.CATEGORIES:
        e.append(f"category {raw['category']!r} is not one of {', '.join(TP.CATEGORIES)}")
    if len(raw.get("listen_for") or []) < 3:
        w.append("listen_for has fewer than 3 phrases; the storyboard matches what is said against them")
    if raw.get("like") and raw["like"] not in M.builtin():
        e.append(f"like {raw['like']!r} is not a ready-made graphic (`reelkit motion list --library builtin`)")
    f = lib["dir"] / "graphics" / f"{k}.js"
    if not f.exists():
        return e + [f"does not load: {f.name} is missing"], w
    code = re.sub(r"(?m)(^|\s)//[^\n]*", "", f.read_text())
    e += [f"uses {why}" for rx, why in UNSAFE.items() if re.search(rx, code)]
    if HARD_COLOR.search(code):
        w.append("has a fixed color; use the theme's variables, so a new palette recolors it")
    if HARD_FONT.search(code):
        w.append("names a font; use class fd, fb or fm, so a new pairing changes it")
    return e, w


def _run(doc):
    if not CHROME:
        die("no Chrome or Chromium found; install one or set CHROME=/path/to/chrome (`reelkit doctor` checks)")
    r = subprocess.run([CHROME, "--headless=new", "--disable-gpu", "--virtual-time-budget=30000", "--window-size=1080,1920", "--dump-dom", doc.resolve().as_uri()],
                       capture_output=True, text=True, timeout=300)
    m = re.search(r'<pre id="rk-result">(.*?)</pre>', r.stdout, re.S)
    return json.loads(html.unescape(m.group(1))) if m else die(f"the check page didn't finish; open {doc} in Chrome and read its console")


def check(only=None, theme_=None):
    """Is every graphic complete, valid, the same from any seek, inside its box, and drawn only in the theme's colors and fonts?"""
    lib, gs = current(), _picked(only)
    # a folder per set of graphics: parallel runs on different graphics don't write over each other
    ids = list(gs)
    d = lib["dir"] / "review" / ("check-all" if not only else "check-" + ids[0] + (f"-and-{len(ids) - 1}" if len(ids) > 1 else ""))
    d.mkdir(parents=True, exist_ok=True)
    rep, specs, code = {}, [], ""
    for k, g in gs.items():
        e, w = _file_checks(lib, k)
        rep[k] = {"errors": e, "warnings": w}
        if any("does not load" in x for x in e):
            continue
        try:
            p = demo(k, g)
            ve, vw = M.validate(p)
        except Exception as x:
            e.append(f"its example can't be read ({type(x).__name__}: {x})")
            continue
        e += [x.split(": ", 1)[1] for x in ve]
        w += [x.split(": ", 1)[1] for x in vw]
        specs.append(f'{{"spec": {M.spec(p)}, "box": {json.dumps(M.area(p))}}}')
        code += f'<script>CUR = {json.dumps(k)}</script><script>{M.js(lib["dir"] / "graphics" / f"{k}.js")}</script>'
    if specs:
        theme(theme_ or lib.get("theme") or theme_name(), d)
        base = lib["dir"] / "base.js"
        doc = d / "check.html"
        doc.write_text(f"""<!doctype html><meta charset=utf-8><style>{(d / "theme.css").read_text()}html,body{{margin:0}}.stage{{position:absolute;left:0;top:0;width:1080px;height:1920px}}</style>
<body><div id="rk-host"></div><script>const ERR = {{}}; let CUR = 'base.js'; window.onerror = m => {{ ERR[CUR] = m }};</script><script>{M.js(M.DIR / "motion.js")}</script>
{f"<script>{M.js(base)}</script>" if base.exists() else ""}{code}<script>const SPECS = [{",".join(specs)}];</script><script>{M.js(M.DIR / "check.js")}</script>""")
        for r in _run(doc):
            x = rep.setdefault(r["id"], {"errors": [], "warnings": []})
            x["errors"] += r["errors"]
            x["warnings"] += list(dict.fromkeys(r["warnings"]))
    bad = {k: r["errors"] for k, r in rep.items() if r["errors"]}
    out = {"library": lib["name"], "graphics": len(gs), "passed": len(gs) - sum(k in bad for k in gs), "failed": bad,
           "warnings": {k: r["warnings"] for k, r in rep.items() if r["warnings"]}}
    if not only and (lib["dir"] / "plan.json").exists():
        want = [x["id"] for x in load(lib["dir"] / "plan.json")]
        out["planned"], out["missing"] = len(want), [x for x in want if x not in gs]
    draws = [k for k in gs if not any(s in x for x in rep[k]["errors"] for s in ("does not load", "stops with", "can't be read"))]
    if draws:
        out["sheet"] = page(",".join(draws), theme_=theme_, sheet=d)["png"]
    return out


# ---------- the review page ----------

def _behind(still, at, d):
    """The frame behind the graphics: blurred and darkened like the reel's own blur scene."""
    if not still:
        return ""
    s = pathlib.Path(still).expanduser().resolve()
    if not s.exists():
        die(f"no file {s}")
    ffmpeg(*(["-ss", str(at)] if s.suffix.lower() in VIDEO else []), "-i", s, "-frames:v", "1", "-q:v", "3", "-vf",
           "scale=540:960:force_original_aspect_ratio=increase,crop=540:960,gblur=sigma=15,colorchannelmixer=rr=.45:gg=.45:bb=.45", d / "behind.jpg")
    return ".f{background-image:url(behind.jpg)}"


def _looks(file, d):
    """(LOOK for review.js, its @font-face rules) from an options file (explore.py), with the fonts copied beside the page."""
    from . import explore
    o = explore.options(file)
    (d / "fonts").mkdir(exist_ok=True)
    css, fonts = "", []
    for i, f in enumerate(o["fonts"]):
        for fam, key in (("D", "display"), ("B", "body"), ("M", "mono")):
            src = explore._expand(f[key])
            shutil.copy(src, d / "fonts" / f"{i}-{key}{src.suffix}")
            css += f'@font-face{{font-family:"{fam}{i}";src:url("fonts/{i}-{key}{src.suffix}");font-weight:{f.get("weight", "100 900")}}}\n'
        fonts.append({"name": f["name"], "note": f.get("about", ""),
                      "vars": {"--rk-display": f'"D{i}"', "--rk-body": f'"B{i}"', "--rk-mono": f'"M{i}"', "--display-weight": str(f.get("display_weight", 900))}})
    pals = [{"name": p["name"], "note": "; ".join(f'Hard to read: {c["pair"]} is {c["ratio"]}:1, needs {c["min"]}:1' for c in explore.checks(p["colors"]) if c["pass"] is False),
             "vars": {f"--{k}": v for k, v in p["colors"].items()}} for p in o["palettes"]]
    bgs = [b for b in dict.fromkeys(["none", *o["backgrounds"]])] if o["backgrounds"] else []
    return {"fonts": fonts, "palette": pals, "background": [{"name": b, "note": "your video, blurred" if b == "none" else "", "vars": {}} for b in bgs]}, css


def page(only=None, looks=None, still=None, at=1.0, theme_=None, title=None, reference=True, out=None, sheet=None):
    """A page where every graphic plays in a loop (page.png shows them settled), in a folder that opens from disk or publishes as it is: fonts and clips
    sit beside index.html. looks: a tile per font pairing, palette and background instead of one per graphic.
    sheet: the still PNG `check` makes, each graphic at four moments: entering, mid-motion, landing, settled."""
    lib, gs = current(), _picked(only)
    d = pathlib.Path(sheet or out or lib["dir"] / "review" / ("looks" if looks else "graphics")).expanduser().resolve()
    d.mkdir(parents=True, exist_ok=True)
    theme(theme_ or lib.get("theme") or theme_name(), d)
    css, esc = (d / "theme.css").read_text(), html.escape
    specs = {k: demo(k, g) for k, g in gs.items()}
    clips = {k: g["source"] for k, g in gs.items() if g.get("source") and reference and not looks and not sheet and pathlib.Path(g["source"]["video"]).exists()}
    tall = any(g.get("box") for g in gs.values()) or (not looks and not sheet and len(gs) <= 6)     # the whole frame, or just the part with the graphic
    top, h = (0, 1920) if tall else (130, 1350)
    look, name, n = None, title or (f"{lib['name']}: {len(gs)} motion graphics"), len(gs)
    if looks:
        look, faces = _looks(looks, d)
        css, n, name = css + faces, sum(map(len, look.values())), title or "Pick your fonts and colors"
        tabs = "".join(f'<button data-k="{k}">{esc(g["name"])}</button>' for k, g in gs.items())
        body = (f"<h1>{esc(name)}</h1><p class=lead>Every tile is your own graphic in a different look. Press <b>Use this</b> on the one you like best. "
                f"The fonts you pick show up in the colors and backgrounds below. When you're done, press <b>Copy my pick</b> and paste it in the chat.</p><h2>Show the looks on</h2><div class=row id=which>{tabs}</div>")
        body += "".join(f"<h2>{head} ({len(look[k])})</h2><div class=g id={k}></div>" for k, head in (("fonts", "Fonts"), ("palette", "Colors"), ("background", "Backgrounds")) if look[k])
    elif sheet:
        body = "<div class=g>"
        for k, p in specs.items():
            land = min(p["land"], p["e"] - 0.4)
            beats = [0.15, round(max(0.3, land * 0.6), 2), round(land + 0.12, 2), -1]
            body += (f'<figure class=t><div class=pair>' + "".join(f'<div class=f data-g="{k}" data-at="{a}"><div class=stage></div></div>' for a in beats) + f"</div><div class=n>{k}</div></figure>")
        body += "</div>"
    else:
        for k, s in clips.items():
            (d / "reference").mkdir(exist_ok=True)
            ffmpeg("-ss", f"{s['from']:.3f}", "-t", f"{s['to'] - s['from']:.3f}", "-i", s["video"], "-an", "-vf", _vf(s.get("crop")) + ",scale=540:960,setsar=1",
                   "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "22", "-movflags", "+faststart", d / f"reference/{k}.mp4")
        groups = {}
        for k, g in gs.items():
            groups.setdefault(g["group"], []).append(k)
        body = (f"<h1>{esc(name)}</h1><p class=lead>They play in a loop. Untick any you don't want, or write what to change under it. "
                "When you're done, press <b>Copy my answer</b> and paste it in the chat.</p>")
        for group, ks in groups.items():
            body += (f"<h2>{esc(group)} ({len(ks)})</h2>" if len(gs) > 6 else "") + ("<div class=g>" if len(gs) > 6 or group == next(iter(groups)) else "")
            for k in ks:
                g = gs[k]
                ref = f'<div class=f><video src="reference/{k}.mp4" muted playsinline preload=auto></video><span class=tag>Reference</span></div>' if k in clips else ""
                said = ", ".join(f"“{esc(x)}”" for x in g["listen_for"][:2])
                # the video and the stage share .pair, so one clock restarts both
                body += (f'<figure class=t><div class=pair>{ref}<div class=f data-g="{k}"><div class=stage></div>{"<span class=tag>Yours</span>" if ref else ""}</div></div>'
                         f'<div class=n>{esc(g["name"])}</div><div class=d>{esc(g["shows"] or g["use_when"])}{"<br>When you say: " + said if said else ""}</div>'
                         f'<label class=keep><input type=checkbox checked data-k="{k}"> Keep</label>'
                         f'<input class=note data-k="{k}" aria-label="What to change on {esc(g["name"])}" placeholder="What to change (optional)"></figure>')
            body += "</div>" if len(gs) > 6 else ""
        body += "" if len(gs) > 6 else "</div>"
    if not sheet:
        what = "pick" if looks else "answer"
        body += f'<div class=bar><button id=go>Copy my {what}</button><textarea id=out readonly aria-label="Your {what}" placeholder="Your {what} shows here. Paste it in the chat."></textarea></div>'
    width = 250 if looks or len(gs) > 6 else 560 if clips else 320
    data = "{" + ", ".join(f"{json.dumps(k)}: {M.spec(p)}" for k, p in specs.items()) + "}"
    doc = d / ("sheet.html" if sheet else "index.html")
    doc.write_text(f"""<!doctype html><html lang=en><head><meta charset=utf-8><meta name=viewport content="width=device-width, initial-scale=1"><title>{esc(name)}</title>
<style>{css}{(M.DIR / "review.css").read_text()}:root{{--h:{h};--w:{width}px}}{_behind(still, at, d)}</style></head><body{" class=sheet" if sheet else ""}>{body}
{M.scripts(list(gs))}<script>const TOP = {top}, SPECS = {data}, LOOK = {json.dumps(look)};</script><script>{M.js(M.DIR / "review.js")}</script></body></html>""")
    if sheet:
        rows = -(-n // 2)
        return {"png": str(chrome_shot(doc, d / "sheet.png", w=1640, h=round(40 + rows * (193 * h / 1080 + 50)), budget=6000))}
    return {"page": str(doc), "folder": str(d), "tiles": n, **({k: len(v) for k, v in look.items()} if looks else {"with_reference": list(clips)}),
            "png": str(chrome_shot(doc, d / "page.png", w=1600, h=3600 if n > 12 else 1500, budget=9000, flags=["--force-prefers-reduced-motion"]))}
