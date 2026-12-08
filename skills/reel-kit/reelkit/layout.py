"""Layout and safe zones. Every position the build, the sheet and validate use comes from here.

Safe zone: one platform profile, skills/reel-kit/platforms/<name>.json, zones as [soft, hard] px from each edge of
1080x1920. It is "safe_zone" (reel.json, else the style), else instagram, whatever platforms the reel posts to: one loose
zone (notch, username and caption, screen edges) instead of the union of every platform's UI. An element past a hard
line fails validate.
Layout: "layout" in the theme (style), over the bundled clean theme's defaults, under reel.json "layout":
  {"captions": {"position": "lower|middle|upper|over-face|custom", "y": null, "max_width": 860},
   "title": {"slot": "auto|top|bottom|chest", "y": null}, "cards": {"zone": "lower|upper|center"}, "column": [60, 1020]}
"""
import json, re
from .core import KIT, STATE, THR, W, H, die, load, profile, theme_name

PLATFORMS = KIT / "platforms"
ALIAS = {"instagram": "instagram-reels", "reels": "instagram-reels", "facebook": "facebook-reels", "facebook_page": "facebook-reels",
         "stories": "instagram-stories", "youtube": "youtube-shorts", "shorts": "youtube-shorts"}
EDGES = ("top", "bottom", "left", "right")
CAP_H = 112            # caption box height (one line of pills)
GAP = 24               # px between stacked elements
CHEST_Y = 1000         # chest title slot when titlecheck has not set title_y


# ---------- platforms and zones ----------

def platform(name):
    n = ALIAS.get(name, name)
    f = PLATFORMS / f"{n}.json"
    if not f.exists():
        die(f"no platform profile {name!r}; have {', '.join(sorted(p.stem for p in PLATFORMS.glob('*.json')))}")
    return load(f)


def platform_names(reel=None):
    r = reel.r if reel is not None else {}
    from .style import get
    return get(r, "platforms") or ["instagram"]


def safe_zone_name(reel=None):
    """The one profile the reel is laid out in: "safe_zone" in reel.json or the style, else instagram."""
    r = reel.r if reel is not None else {}
    from .style import get
    return get(r, "safe_zone") or "instagram"


def zones(names=None):
    """Union of the platforms' zones: {"top": {"soft", "hard", "notes"}, ..., "grid": {x, y, w, h, note} or None, "platforms"}."""
    ps = [platform(n) for n in dict.fromkeys(ALIAS.get(n, n) for n in (names or ["instagram"]))]
    z = {"platforms": [p["label"] for p in ps], "grid": None}
    for e in EDGES:
        soft = max(p["zones"].get(e, [0, 0])[0] for p in ps)
        hard = max(p["zones"].get(e, [0, 0])[1] for p in ps)
        notes = [f'{p["label"]}: {p["notes"][e]}' for p in ps if p.get("notes", {}).get(e) and p["zones"].get(e, [0, 0])[1]]
        by = [p["label"] for p in ps if hard and p["zones"].get(e, [0, 0])[1] == hard]
        z[e] = {"soft": soft, "hard": hard, "notes": notes, "by": ", ".join(by)}
    g = next((p["grid"] for p in ps if p.get("grid")), None)
    if g:
        z["grid"] = {"x": (W - g["w"]) // 2, "y": (H - g["h"]) // 2, "w": g["w"], "h": g["h"], "note": g["note"]}
    return z


def inside(z):
    """The box every element must stay in: (x0, y0, x1, y1)."""
    return z["left"]["hard"], z["top"]["hard"], W - z["right"]["hard"], H - z["bottom"]["hard"]


def title_top(z):
    """The highest a title may start: the top hard line."""
    return z["top"]["hard"]


# ---------- layout from the style ----------

def _theme_file(name):
    for d in (STATE / "themes", THR / "themes"):
        if (d / f"{name}.json").exists():
            return d / f"{name}.json"
    return None


def _merge(a, b):
    out = dict(a)
    for k, v in (b or {}).items():
        out[k] = _merge(out[k], v) if isinstance(v, dict) and isinstance(out.get(k), dict) else v
    return out


def style_layout(theme=None):
    """clean's layout, then the theme's."""
    lay = load(THR / "themes/clean.json")["layout"]
    f = _theme_file(theme or theme_name())
    if f and f.name != "clean.json":
        lay = _merge(lay, load(f).get("layout"))
    return lay


def resolve(reel):
    """The reel's layout: style, then reel.json "layout", plus "zones" for its platforms. Cached on the reel."""
    if getattr(reel, "_layout", None) is None:
        from .style import value
        lay = _merge(_merge(style_layout(theme_name(reel.r)), value(reel.r, "layout")), reel.r.get("layout"))
        lay["zones"] = zones([safe_zone_name(reel)])
        lay["zones"]["grid"] = None        # the profile grid crop is for the cover (reel-thumbnail), not every frame
        reel._layout = lay
    return reel._layout


# ---------- positions ----------

def caption_box(reel, h=CAP_H):
    """Where captions go: {"x", "y", "w", "h", "position"} in frame px. y order: reel.json layout.captions.y,
    reel.json caption_y, the style's captions.y, then the position (lower sits 16 px above the bottom hard line)."""
    lay = resolve(reel)
    c, z = lay["captions"], lay["zones"]
    w = int(c.get("max_width") or 860)
    cl, cr = lay.get("column") or [60, 1020]
    pos = c.get("position") or "lower"
    y = ((reel.r.get("layout") or {}).get("captions") or {}).get("y") or reel.r.get("caption_y") or c.get("y")
    if y is None:
        if pos == "custom":
            die('layout.captions.position "custom" needs layout.captions.y')
        y = {"lower": H - z["bottom"]["hard"] - 16 - h, "middle": (H - h) // 2, "upper": H // 4,
             "over-face": 760}.get(pos)
        if y is None:
            die(f"layout.captions.position {pos!r}: use lower, middle, upper, over-face or custom")
    return {"x": cl + (cr - cl - w) // 2, "y": int(y), "w": w, "h": int(h), "position": pos}


def title_y(reel):
    """Title top: layout.title.y, else the slot. auto = reel.json title_y (from titlecheck), else title_top."""
    from . import title as T
    lay = resolve(reel)
    t, z = lay["title"], lay["zones"]
    if t.get("y") is not None:
        return int(t["y"])
    slot = t.get("slot") or "auto"
    top = title_top(z)
    if slot == "top":
        return top
    if slot == "bottom":
        return caption_box(reel)["y"] - GAP - T.height(reel)
    if slot == "chest":
        return int(reel.r.get("title_y") or CHEST_Y)
    return int(reel.r.get("title_y") or top)


def card_h(p):
    """Card height estimate from its text (padding 22, border 2; the font sizes in plates.CSS)."""
    if p["type"] == "counter":
        n = 150
    else:
        n = (150 if p.get("big") else 0) + (_lines(p.get("mid", ""), 76, 860 - 96) * 80 if p.get("mid") else 0)
    if p.get("sub"):
        n += 8 + _lines(p["sub"], 38, 860 - 96) * 46
    return int(n + 48)


def card_top(reel, p):
    """Card top: reel.json card_y, else the style's cards.zone. lower sits just above the captions."""
    if reel.r.get("card_y"):
        return int(reel.r["card_y"])
    lay = resolve(reel)
    zone, z, h = lay["cards"].get("zone") or "lower", lay["zones"], card_h(p)
    if zone == "upper":
        return z["top"]["hard"] + GAP
    if zone == "center":
        return (H - h) // 2
    return caption_box(reel)["y"] - GAP - h


def _lines(text, size, width, cw=0.62):
    per = max(1, int(width / (size * cw)))
    n = 0
    for l in re.split(r"<br\s*/?>|\n", text or ""):
        cur, k = 0, 1
        for w in re.sub(r"<[^>]+>", "", l).split():
            if cur and cur + 1 + len(w) > per:
                k += 1; cur = len(w)
            else:
                cur += (1 if cur else 0) + len(w)
        n += k
    return n


def _width(texts, size, pad, maxw=860, cw=0.62):
    longest = max((len(re.sub(r"<[^>]+>", "", l).strip()) for t in texts for l in re.split(r"<br\s*/?>|\n", t or "")), default=0)
    return int(min(maxw, longest * size * cw + 2 * pad + 4))


# ---------- elements and the check ----------

def elements(reel):
    """Every text element with its box and time: [{"name", "x", "y", "w", "h", "s", "e"}]."""
    from . import title as T
    out = []
    st = T.style(reel)
    if st != "none":
        k = "intro" if st == "intro" else "pinned"
        w = _width([reel.r.get("title", "")], T.size(reel), T.PAD_X[k][0], maxw=T.TITLE_W)
        out.append({"name": "title", "x": (W - w) // 2, "y": title_y(reel), "w": w, "h": T.height(reel), "s": 0.0, "e": reel.title_end})
    for p in reel.plates:
        if p["type"] in ("card", "counter"):
            txt = f"{p['to']:,}{p.get('suffix', '')}" if p["type"] == "counter" else (p.get("big") or p.get("mid") or "")
            size = 150 if p["type"] == "counter" or p.get("big") else 76
            w = max(_width([txt], size, 48), _width([p.get("sub", "")], 38, 48))
            out.append({"name": f"plate {p['id']} ({p['type']})", "x": (W - w) // 2, "y": card_top(reel, p), "w": w, "h": card_h(p), "s": p["s"], "e": p["e"]})
        elif p["type"] == "motion":
            from . import motion
            out.append({"name": f"plate {p['id']} (motion)", **motion.box(reel, p), "s": p["s"], "e": p["e"]})
    out += caption_elements(reel)
    return out


def caption_elements(reel):
    """Caption groups: from work/captions/captions.json when it exists (a group's own x/y/w/h wins), else the caption
    box for the whole time captions show (after an intro title, outside split windows, which move them)."""
    box = caption_box(reel)
    f = reel.p.captions / "captions.json"
    if f.exists():
        try:
            d = json.loads(f.read_text())
        except ValueError:
            d = {}
        gs = d.get("groups", []) if isinstance(d, dict) else d
        out = []
        for k, g in enumerate(gs):
            if not isinstance(g, dict) or g.get("s") is None:
                continue
            b = dict(box, **{a: g[a] for a in ("x", "y", "w", "h") if g.get(a) is not None})
            out.append({"name": f"caption group {k} ({g['s']:.2f} s)", **{a: b[a] for a in ("x", "y", "w", "h")}, "s": g["s"], "e": g.get("e", g["s"])})
        return out
    if (reel.r.get("captions") or "pills") == "none":
        return []
    s0 = reel.title_end if reel.r.get("title_style") == "intro" and not reel.r.get("captions_during_title") else 0.0
    spans, cur = [], s0
    for a, b in sorted((p["s"], p["e"]) for p in reel.plates if p["type"] == "split"):
        if a > cur:
            spans.append((cur, a))
        cur = max(cur, b)
    if cur < reel.duration:
        spans.append((cur, reel.duration))
    return [{"name": "captions", **{a: box[a] for a in ("x", "y", "w", "h")}, "s": s, "e": e} for s, e in spans if e - s > 0.05]


def check(els, lay):
    """Violations: [{"level": "error"|"warn", "element", "msg"}]. Errors: past a hard line, or two elements on screen
    together whose boxes overlap. Warning: outside the column."""
    z = lay["zones"]
    x0, y0, x1, y1 = inside(z)
    cl, cr = lay.get("column") or [60, 1020]
    out = []
    def add(level, el, msg):
        out.append({"level": level, "element": el["name"], "msg": f"{el['name']}: {msg}"})
    for el in els:
        top, bot, lft, rgt = el["y"], el["y"] + el["h"], el["x"], el["x"] + el["w"]
        span = f"y {top} to {bot}"
        if top < y0:
            add("error", el, f"{span} starts above the top hard line y {y0} ({z['top']['by']} UI)")
        if bot > y1:
            add("error", el, f"{span} runs below the bottom hard line y {y1} ({z['bottom']['by']} UI)")
        if rgt > x1:
            add("error", el, f"x {lft} to {rgt} runs past the right hard line x {x1}")
        if lft < x0:
            add("error", el, f"x {lft} to {rgt} runs past the left hard line x {x0}")
        if lft < cl or rgt > cr:
            add("warn", el, f"x {lft} to {rgt} is outside the column x {cl} to {cr}")
    for i, a in enumerate(els):
        for b in els[i + 1:]:
            if a["s"] < b["e"] - 0.05 and b["s"] < a["e"] - 0.05:     # a hand-off (one leaves as the other comes) is fine
                dx = min(a["x"] + a["w"], b["x"] + b["w"]) - max(a["x"], b["x"])
                dy = min(a["y"] + a["h"], b["y"] + b["h"]) - max(a["y"], b["y"])
                if dx > 0 and dy > 0:
                    t0, t1 = max(a["s"], b["s"]), min(a["e"], b["e"])
                    add("error", a, f"y {a['y']} to {a['y'] + a['h']} overlaps {b['name']} (y {b['y']} to {b['y'] + b['h']}) by {dy} px, {t0:.2f} to {t1:.2f} s")
    return out


def validate(reel):
    """(errors, warnings) as strings, for Reel.validate."""
    v = check(elements(reel), resolve(reel))
    return [x["msg"] for x in v if x["level"] == "error"], [x["msg"] for x in v if x["level"] == "warn"]


# ---------- overlay and legend ----------

def legend(z):
    """What covers each zone, one line each (for the contact sheet and storyboard.md)."""
    out = [f"Safe zone: {', '.join(z['platforms'])} (one loose zone for every platform; set safe_zone to change it)."]
    names = {"top": "Top", "bottom": "Bottom", "left": "Left", "right": "Right"}
    for e in EDGES:
        if z[e]["hard"]:
            pct = round(100 * z[e]["hard"] / (H if e in ("top", "bottom") else W))
            soft = f", soft line {z[e]['soft']} px" if z[e]["soft"] != z[e]["hard"] else ""
            out.append(f"{names[e]} {z[e]['hard']} px ({pct}%{soft}): {'; '.join(z[e]['notes'])}. Keep text out.")
    if z.get("grid"):
        g = z["grid"]
        out.append(f"Grid crop y {g['y']} to {g['y'] + g['h']} (4:5): {g['note']}.")
    return out


def overlay_html(z):
    """Shaded hard zones, dashed soft lines, the grid crop outline and labels, as absolutely placed divs on 1080x1920."""
    shade, line, lab = "rgba(255,40,40,.28)", "3px dashed rgba(255,255,255,.85)", "position:absolute;font:700 26px sans-serif;color:#fff;text-shadow:0 1px 3px #000;z-index:21"
    d = []
    t, b, l, r = (z[e]["hard"] for e in EDGES)
    box = lambda css: d.append(f'<div style="position:absolute;z-index:20;{css}"></div>')
    if t: box(f"left:0;top:0;width:{W}px;height:{t}px;background:{shade}")
    if b: box(f"left:0;top:{H - b}px;width:{W}px;height:{b}px;background:{shade}")
    if l: box(f"left:0;top:{t}px;width:{l}px;height:{H - t - b}px;background:{shade}")
    if r: box(f"left:{W - r}px;top:{t}px;width:{r}px;height:{H - t - b}px;background:{shade}")
    for e in EDGES:
        s = z[e]["soft"]
        if s and s != z[e]["hard"]:
            pos = {"top": f"left:0;right:0;top:{s}px;border-top:{line}", "bottom": f"left:0;right:0;top:{H - s}px;border-top:{line}",
                   "left": f"top:0;bottom:0;left:{s}px;border-left:{line}", "right": f"top:0;bottom:0;left:{W - s}px;border-left:{line}"}[e]
            box(pos)
    g = z.get("grid")
    if g:
        box(f"left:{g['x']}px;top:{g['y']}px;width:{g['w'] - 6}px;height:{g['h'] - 6}px;border:3px solid rgba(255,214,0,.9)")
        d.append(f'<div style="{lab};left:12px;top:{g["y"] + 8}px;color:#ffd600">grid crop 4:5</div>')
    if t: d.append(f'<div style="{lab};left:12px;top:{t - 34}px">top UI, y {t}</div>')
    if b: d.append(f'<div style="{lab};left:12px;top:{H - b + 8}px">bottom UI, from y {H - b}</div>')
    return "".join(d)


def grid_filters(z, grid=True):
    """The same overlay as ffmpeg drawbox filters, in fractions of the frame (works on any size). No labels."""
    t, b, l, r = (z[e]["hard"] for e in EDGES)
    f = []
    fx = lambda v: f"iw*{v / W:.5f}"
    fy = lambda v: f"ih*{v / H:.5f}"
    if t: f.append(f"drawbox=x=0:y=0:w=iw:h={fy(t)}:color=red@0.3:t=fill")
    if b: f.append(f"drawbox=x=0:y={fy(H - b)}:w=iw:h={fy(b)}:color=red@0.3:t=fill")
    if r: f.append(f"drawbox=x={fx(W - r)}:y={fy(t)}:w={fx(r)}:h={fy(H - t - b)}:color=red@0.3:t=fill")
    if l: f.append(f"drawbox=x=0:y={fy(t)}:w={fx(l)}:h={fy(H - t - b)}:color=red@0.3:t=fill")
    for e in ("top", "bottom"):
        s = z[e]["soft"]
        if s and s != z[e]["hard"]:
            f.append(f"drawbox=x=0:y={fy(s if e == 'top' else H - s)}:w=iw:h=3:color=white@0.8:t=fill")
    g = z.get("grid") if grid else None
    if g:
        f.append(f"drawbox=x=0:y={fy(g['y'])}:w=iw:h={fy(g['h'])}:color=yellow@0.9:t=4")
    return f
