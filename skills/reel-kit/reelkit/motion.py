"""The `motion` plate: animated charts, lists, numbers, flows and comparisons, drawn from data.

  {"id": "wk", "type": "motion", "graphic": "bars-grow", "category": "chart", "s": "@week-0.2", "e": "@beats+1.5",
   "title": "Views by day", "suffix": "k", "items": [{"label": "Mon", "value": 34, "at": "@monday"}, ...], "land": "@friday"}

motion/catalog.json names every graphic with when to use it, its fields and an example; motion/motion.js draws them.
The contact sheet and the build run the same motion.js, so the approved frame is the rendered one.
Cues: each item's "at" is the word it lands on, "land" is the payoff. Both default to an even spread over the plate.

A user's own library ($STATE/motion/<name>/, library.py) replaces the ready-made set when the reel, its style or the
profile names one in "motion_library": `motion list` shows only the library's graphics. A plate can still name a
ready-made graphic, so reels and templates made before the library keep working."""
import functools, json, pathlib, re
from .core import KIT, STATE, H, die, find_root, load

DIR = KIT / "motion"
LIBS = STATE / "motion"
BOX = (60, 395, 960, 825)     # x, y, w, h every graphic is drawn inside, in frame px
ENTER, EXIT = 0.35, 0.3
CELLS = {"top-left", "top-right", "bottom-left", "bottom-right"}
NUMBERS = {"value", "from", "to", "of", "min", "max", "lead"}


@functools.lru_cache(None)
def builtin():
    return load(DIR / "catalog.json")


_PICKED = []          # --library on the command line


def lib_path(name):
    """A library by name in $STATE/motion/, or a folder anywhere when name is a path."""
    p = pathlib.Path(name).expanduser()
    return p.resolve() if len(p.parts) > 1 else LIBS / name


def pick(name):
    """Use this library for the rest of the command, whatever the reel says. "builtin" is the ready-made set."""
    _PICKED[:] = [name]
    for f in (library, catalog, graphics):
        f.cache_clear()


@functools.lru_cache(None)
def library():
    """library.json of the library in use plus its "dir", or None for the ready-made set."""
    from .style import get
    root = find_root()
    name = _PICKED[0] if _PICKED else get(load(root / "reel.json") if root else {}, "motion_library")
    if name in (None, "", "builtin"):
        return None
    d = lib_path(name)
    if not (d / "library.json").exists():
        die(f"no motion graphics library {name!r} ({d / 'library.json'} is missing); `reelkit state` lists them")
    return {**load(d / "library.json"), "dir": d}


DEFAULTS = {"group": "Library", "category": "other", "shows": "", "use_when": "", "listen_for": [], "not_when": "", "fields": {}, "example": {}}


def entry(file):
    """One library graphic's <id>.json with the keys every reader expects."""
    from .templates import CATEGORIES
    g = {"name": file.stem, **DEFAULTS, **load(file)}
    if g["category"] not in CATEGORIES:
        g["category"] = "other"
    if g.get("items"):
        g["items"] = {"min": 1, "max": 12, "requires": [], "label_max": 24, "fields": {}, **g["items"]}
    return g


@functools.lru_cache(None)
def graphics():
    """The library's own graphics, {} when the ready-made set is in use."""
    lib = library()
    return {f.stem: entry(f) for f in sorted((lib["dir"] / "graphics").glob("*.json"))} if lib else {}


@functools.lru_cache(None)
def catalog():
    """What the storyboard picks from: the library's graphics when one is in use (plus the ready-made ones when its
    library.json says "builtin": true), else the ready-made set."""
    lib = library()
    return {**(builtin() if not lib or lib.get("builtin") else {}), **graphics()}


def find(name):
    """A graphic by id: the library's, else the ready-made one. None when neither has it."""
    return graphics().get(name) or builtin().get(name)


def kind(name):
    """The ready-made graphic whose data rules and sounds apply: its own id, or a library graphic's "like"."""
    return graphics()[name].get("like") if name in graphics() else name


def js(file):
    return re.sub(r"</(?=script)", r"<\\/", pathlib.Path(file).read_text(), flags=re.I)


def scripts(names=()):
    """The <script> tags that draw these graphics: the engine, then the library's base.js and one file per graphic.
    Each file gets its own tag, so a mistake in one can't stop the rest."""
    lib, files = library(), [DIR / "motion.js"]
    mine = [n for n in dict.fromkeys(names) if n in graphics()]
    if mine:
        files += [f for f in [lib["dir"] / "base.js"] if f.exists()] + [lib["dir"] / "graphics" / f"{n}.js" for n in mine]
    for f in files:
        if not f.exists():
            die(f"motion graphics library: {f} is missing")
    return "".join(f"<script>{js(f)}</script>" for f in files)


def listing(group=None, category=None):
    """What an agent reads to choose: name, what it shows, when to use it, when not to."""
    return [{"graphic": k, "name": g["name"], "group": g["group"], "category": g["category"], "use_when": g["use_when"],
             "listen_for": g["listen_for"], "not_when": g["not_when"]}
            for k, g in catalog().items() if (not group or g["group"].lower().startswith(group.lower())) and (not category or g["category"] == category)]


def show(name):
    g = find(name)
    return {"graphic": name, **{k: v for k, v in g.items() if k not in ("source", "timing")}, "plate": {"id": "...", "type": "motion", "graphic": name, "category": g["category"], "s": "@word", "e": "@word+1", **g["example"]}}


# ---------- times ----------

def resolve(p, t=lambda x: x):
    """Fill in "land" and one "at" per item (seconds), from the plate's anchors or an even spread. t resolves an anchor."""
    s, e = p["s"], p["e"]
    last = max(s, e - EXIT - 0.1)
    items = [dict(it) if isinstance(it, dict) else it for it in p.get("items") or []]
    good = [it for it in items if isinstance(it, dict)]
    said = [t(it["at"]) for it in good if it.get("at") is not None]
    land = t(p["land"]) if p.get("land") is not None else None
    end = land if land is not None else min(last, max([s + min(3.4, (e - s) * 0.62)] + [x + 0.5 for x in said]))
    first = min(s + ENTER, end)
    n = len(good)
    step = min(1.3, max(0.0, end - 0.3 - first) / max(1, n - 1))
    prev = None
    for k, it in enumerate(good):
        if it.get("at") is not None:
            it["at"] = t(it["at"])
        else:
            it["at"] = first + k * step if not said else (first if prev is None else min(last, prev + 0.4))
        prev = it["at"] = round(it["at"], 3)
    p["items"], p["land"] = items, round(end, 3)
    p["_auto"] = not said
    if "sheet_at" in p:
        p["sheet_at"] = [t(x) for x in p["sheet_at"]]
    else:                       # the sheet always has the settled frame, and one mid-motion
        p["sheet_at"] = [round(min(last, (s + end) / 2), 3), round(min(last, max([end] + [it["at"] for it in good]) + 0.75), 3)]
    if not items:
        p.pop("items")
    return p


# ---------- checks ----------

def _num(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool)


def validate(p):
    """(errors, warnings) for one motion plate. Errors: it can't be drawn, or it would show something wrong."""
    errs, warns, me = [], [], f"plate {p['id']}"
    name = p.get("graphic")
    g = find(name)
    if not g:
        return [f"{me}: graphic {name!r} is not in the catalog (`reelkit motion list`)"], []
    me += f" ({name})"
    for f in g.get("requires", []):
        if p.get(f) in (None, "", []):
            errs.append(f"{me}: needs {f!r} ({g['fields'].get(f, '')})")
    if g.get("any_of") and not any(p.get(f) for f in g["any_of"]):
        errs.append(f"{me}: needs one of {', '.join(g['any_of'])}")
    for f in NUMBERS & set(p):
        if p[f] is not None and not _num(p[f]):
            errs.append(f"{me}: {f} must be a number, not {p[f]!r} (units go in prefix or suffix)")
    spec, items = g.get("items"), p.get("items") or []
    known = {"id", "type", "graphic", "template", "category", "s", "e", "land", "items", "slides", "sheet_at", "sfx", "y", "scale", "name", "description", "background", "_auto"}
    for f in sorted(set(p) - known - set(g.get("fields", {}))):
        warns.append(f"{me}: {f!r} is not a field of this graphic and is ignored (`reelkit motion show {name}`)")
    if spec:
        if not all(isinstance(it, dict) for it in items):
            return errs + [f"{me}: every item is an object like {json.dumps(g['example']['items'][0])}"], warns
        if not spec["min"] <= len(items) <= spec["max"]:
            want = spec["min"] if spec["min"] == spec["max"] else f"{spec['min']} to {spec['max']}"
            errs.append(f"{me}: has {len(items)} items, needs {want}")
        longest = spec["label_max"]
        if kind(name) in ("bars-grow", "line-climb") and len(items) > 1:      # one label per column: more columns, shorter labels
            longest = min(longest, int((832 / len(items) - 10) / 17))
        for k, it in enumerate(items):
            for f in spec["requires"]:
                if it.get(f) in (None, ""):
                    errs.append(f"{me}: item {k + 1} needs {f!r}")
            for f in NUMBERS & set(it):
                if not _num(it[f]):
                    errs.append(f"{me}: item {k + 1} {f} must be a number, not {it[f]!r}")
                elif f != "to" and it[f] < 0:
                    errs.append(f"{me}: item {k + 1} {f} is below 0, which this graphic can't draw")
            for f, cap in (("label", longest), ("out", 32), ("text", 12), ("sub", 28)):
                if len(str(it.get(f) or "")) > cap:
                    warns.append(f"{me}: item {k + 1} {f} is {len(str(it[f]))} characters; over {cap} it shrinks and gets hard to read on a phone")
            if not p["s"] - 0.01 <= it["at"] <= p["e"] - EXIT + 0.01:
                errs.append(f"{me}: item {k + 1} lands at {it['at']:.2f} s, outside the plate ({p['s']:.2f} to {p['e'] - EXIT:.2f} s)")
        if kind(name) == "bars-grow" and all(_num(it.get("value")) for it in items):
            wide = max(len(f"{p.get('prefix') or ''}{it['value']:,}{p.get('suffix') or ''}") for it in items)
            if items and wide > 832 / len(items) / 22:
                warns.append(f"{me}: the values are too wide for {len(items)} bars; use round numbers with a suffix (124 and k, not 123,456)")
        ats = [it["at"] for it in items]
        if ats != sorted(ats):
            errs.append(f"{me}: items land out of order; list them in the order they're said")
    elif items:
        warns.append(f"{me}: takes no items; they are ignored")
    if not p["s"] < p["land"] <= p["e"] - EXIT + 0.01:
        errs.append(f"{me}: lands at {p['land']:.2f} s, outside the plate ({p['s']:.2f} to {p['e'] - EXIT:.2f} s)")
    elif p["e"] - p["land"] < 0.8:
        warns.append(f"{me}: leaves {p['e'] - p['land']:.2f} s after it lands; hold it 0.8 s or more so it can be read")
    need = 1.5 + 0.35 * len(items)
    if p["e"] - p["s"] < need:
        warns.append(f"{me}: on screen {p['e'] - p['s']:.2f} s; {need:.1f} s or more reads better with {len(items) or 'this'} {'items' if items else 'value'}")
    if not errs:
        try:
            errs += [f"{me}: {m}" for m in _rules(kind(name), p, items)]
        except (KeyError, TypeError) as e:      # only a library graphic can get here
            errs.append(f"{me}: is marked like {kind(name)} but its data has no {e}; use that graphic's field names, or drop \"like\"")
    return errs, warns


def _rules(name, p, I):
    """What each graphic can't draw honestly."""
    v = p.get("value")
    out = []
    if name in ("bars-grow", "donut-split") and not any(x["value"] for x in I):
        out.append("every value is 0")
    if name in ("bars-race", "stack-shift") and not (any(x["value"] for x in I) and any(x["from"] for x in I)):
        out.append("needs values above 0 both before (from) and after (value)")
    if name == "line-climb" and p.get("min", 0) > min(x["value"] for x in I):
        out.append(f"min {p['min']} is above the lowest value")
    if name == "lines-cross" and any(x.get("values") for x in I):
        a, b = (x.get("values") or [] for x in I)
        if len(a) != len(b) or not 2 <= len(a) <= 12 or not all(_num(x) for x in a + b):
            out.append("both lines need the same count of values, 2 to 12 numbers")
        elif (a[0] - b[0]) * (a[-1] - b[-1]) >= 0:
            out.append("these lines don't cross; use bars-grow or line-climb")
    if name == "ring-progress" and not 0 <= v <= p.get("of", 100):
        out.append(f"value {v} is outside 0 to {p.get('of', 100)} (set of, or use count-up)")
    if name == "funnel-drop" and any(b["value"] > a["value"] for a, b in zip(I, I[1:])):
        out.append("a step is bigger than the one before it; a funnel only shrinks")
    if name == "dots-share" and not (isinstance(v, int) and isinstance(p["of"], int) and 1 <= v <= p["of"] and 2 <= p["of"] <= 20):
        out.append("value and of are whole numbers, value 1 to of, of 2 to 20")
    if name == "scatter-trend":
        pts = p.get("points")
        if pts and not (5 <= len(pts) <= 30 and all(isinstance(q, list) and len(q) == 2 and all(_num(x) for x in q) for q in pts)):
            out.append("points is 5 to 30 [x, y] pairs")
        if not pts and p.get("trend") not in ("up", "down"):
            out.append("trend is up or down")
    if name == "gauge-needle" and not p.get("min", 0) <= v <= p.get("max", 100):
        out.append(f"value {v} is outside {p.get('min', 0)} to {p.get('max', 100)}; set min and max")
    if name == "streak-grid" and not (isinstance(v, int) and 3 <= v <= 42 and v <= p.get("of", 42) <= 42):
        out.append("value is a whole number, 3 to 42, and of is value to 42 (use count-up for more)")
    if name == "odometer-roll" and (v < 0 or sum(c.isdigit() for c in str(v)) > 7):
        out.append("value is 0 or more with at most 7 digits")
    if name in ("do-dont", "scale-tip"):
        cap = 4 if name == "do-dont" else 3
        n = {s: sum(x["side"] == s for x in I) for s in ("left", "right")}
        if sum(n.values()) != len(I) or not all(1 <= k <= cap for k in n.values()):
            out.append(f"side is left or right, with 1 to {cap} items on each")
        if p.get("wins", "right") not in n:
            out.append("wins is left or right")
    if name == "gantt-plan" and (not 2 <= len(p["columns"]) <= 6 or any(not 0 <= x["from"] < x["to"] <= len(p["columns"]) for x in I)):
        out.append("columns is 2 to 6 names, and each item runs from a lower to a higher column number inside them")
    if name == "quote-marker":
        if len(p["text"]) > 110:
            out.append(f"text is {len(p['text'])} characters; 110 fits")
        if p.get("mark") and p["mark"].lower() not in " ".join(p["text"].split()).lower():
            out.append(f"mark {p['mark']!r} is not in text word for word")
    if name == "matrix-place":
        if any(x["cell"] not in CELLS for x in I) or p.get("corner", "top-left") not in CELLS:
            out.append(f"cell and corner are one of {', '.join(sorted(CELLS))}")
        elif max(sum(x["cell"] == c for x in I) for c in CELLS) > 3:
            out.append("at most 3 items in a corner")
    return out


# ---------- place ----------

def area(p):
    """The box a graphic is drawn in: BOX, or a library graphic's own "box"."""
    return tuple((find(p.get("graphic")) or {}).get("box") or BOX)


def place(reel, p):
    """(shift, scale) that puts the graphic's box clear of the title and the captions. "y" (top px) and "scale" on the plate win."""
    from . import layout as L, title as T
    x, y, w, h = area(p)
    lay = L.resolve(reel)
    z = lay["zones"]
    top, bot = z["top"]["hard"], H - z["bottom"]["hard"]
    if T.style(reel) != "none" and p["s"] < reel.title_end:
        ty = L.title_y(reel)
        if ty + T.height(reel) / 2 < H / 2:
            top = max(top, ty + T.height(reel) + L.GAP)
        else:
            bot = min(bot, ty - L.GAP)
    if (reel.r.get("captions") or "pills") != "none":
        c = L.caption_box(reel)
        if c["y"] + c["h"] / 2 > H / 2:
            bot = min(bot, c["y"] - L.GAP)
        else:
            top = max(top, c["y"] + c["h"] + L.GAP)
    k = float(p.get("scale") or max(0.5, min(1.0, (bot - top) / h)))
    ny = int(p["y"]) if p.get("y") is not None else round(min(max(y, top), bot - h * k))
    return ny, k


def box(reel, p):
    ny, k = place(reel, p)
    x, _, w, h = area(p)
    return {"x": round(x + w * (1 - k) / 2), "y": ny, "w": round(w * k), "h": round(h * k)}


# ---------- draw ----------

SKIP = {"type", "template", "category", "s", "e", "y", "scale", "sfx", "sheet_at", "slides", "name", "description"}


def spec(p):
    """The plate as motion.js reads it: times in seconds from the plate's start."""
    d = {k: v for k, v in p.items() if k not in SKIP and not k.startswith("_")}
    d["dur"], d["land"], d["auto"] = round(p["e"] - p["s"], 3), round(p["land"] - p["s"], 3), p.get("_auto", True)
    if p["graphic"] in graphics() and library().get("background"):      # the library's usual background, unless the plate names one
        d.setdefault("background", library()["background"])
    if "items" in d:
        d["items"] = [dict(it, at=round(it["at"] - p["s"], 3)) for it in d["items"]]
    return json.dumps(d, ensure_ascii=False).replace("</", "<\\/")


def html_for(p, reel, static=False, t=None):
    ny, k = place(reel, p)
    x, y, w, _ = area(p)
    tf = f"transform: translate({540 * (1 - k):.1f}px, {ny - y * k:.1f}px) scale({k:.4f}); transform-origin: 0 0"
    div = (f'<div id="{p["id"]}" class="motion" data-layout-allow-overflow data-layout-allow-overlap{"" if static else " style=" + chr(34) + "opacity: 0" + chr(34)}>'
           f'<div class="stage" style="{tf}"></div></div>')
    if not static:
        return div
    return div + scripts([p["graphic"]]) + f'<script>RKMotion.mount(document.querySelector("#{p["id"]} .stage"), {spec(p)}).seek({t - p["s"]:.3f});</script>'


def js_for(p):
    return [f'RKMotion.bind(tl, "#{p["id"]}", "#{p["id"]} .stage", {spec(p)}, {p["s"]}, {p["e"]});']


def sfx_for(p):
    """In, out, a pop per item that lands after the entrance, and one on the payoff."""
    ev = [(p["s"] - 0.08, "w8"), (p["e"] - 0.15, "w1")]
    g, n = find(p["graphic"]), 0
    if kind(p["graphic"]) not in ("bars-race", "stack-shift", "line-climb", "lines-cross"):     # their items move together
        for it in p.get("items", []):
            if it.get("sfx") is not False and it["at"] - p["s"] > 0.3:
                ev.append((it["at"], f"pop{min(n, 4)}")); n += 1
    if "land" in g.get("fields", {}) and not any(abs(p["land"] - t) < 0.25 for t, _ in ev):
        ev.append((p["land"], "pop3"))
    return ev
