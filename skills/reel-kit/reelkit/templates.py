"""Plate templates: a plate the user liked, saved once to $STATE/templates/<name>.json and reused by name.

In scenes.json, {"template": "<name>", "s": ..., "e": ..., <copy fields>} expands to the saved plate with the new
times and copy laid over it, so a liked listicle card, quote or progress board is never rebuilt from scratch.
Templates never store times: those always come from the reel that uses them."""
import pathlib, re, time
from .core import STATE, die, dump, load, paths

DIR = STATE / "templates"
CATEGORIES = {
    "listicle": "numbered tips or habits, one card per item (Habit 1, Habit 2...)",
    "quote": "a line said on camera, set big as a pull quote",
    "stat": "a number that counts up or lands big (years, dollars, percent)",
    "progress": "steps, a checklist, bars or a before/after that fills in",
    "chart": "amounts, shares or a trend drawn from real numbers (motion)",
    "comparison": "X vs Y, old way vs new way, do/don't",
    "definition": "a term and what it means",
    "process": "a flow of nodes and arrows, a pipeline, a loop",
    "screenshot": "an app, site or message in a phone frame",
    "code": "a prompt, command or code to copy (page)",
    "cta": "comment a keyword, follow, link in bio",
    "hook": "an opening card or tag that names the topic",
    "other": "anything that doesn't fit the above",
}
# The plate type each category is usually built with (reel-kit SKILL.md, "Plate categories").
TYPES = {
    "listicle": "card", "quote": "card", "stat": "counter", "progress": "motion", "chart": "motion", "comparison": "motion",
    "definition": "card", "process": "motion", "screenshot": "phone", "code": "page", "cta": "card",
    "hook": "card", "other": None,
}


def categories():
    """Each category with its usual plate type and what it's for."""
    return {c: {"type": TYPES[c], "for": d} for c, d in CATEGORIES.items()}


TIME_FIELDS = {"s", "e", "zoom_at", "land", "cut_at", "gather_at", "drift_at", "sheet_at", "at", "until"}


def _strip_times(x):
    """Drop every time or anchor so a template only carries look and structure."""
    if isinstance(x, dict):
        return {k: _strip_times(v) for k, v in x.items() if k not in TIME_FIELDS}
    if isinstance(x, list):
        return [_strip_times(v) for v in x]
    return x


def path(name):
    return DIR / f"{name}.json"


def get(name):
    p = path(name)
    if not p.exists():
        die(f"no template {name!r} in {DIR}; `reelkit template list` shows the saved ones")
    return load(p)


def expand(plate):
    """The saved plate with this plate's fields (times, copy, overrides) laid over it."""
    t = get(plate["template"])
    missing = [k for k in t.get("copy_fields", []) if k not in plate and k not in ("image", "file", "origin")]
    if missing and t.get("type") in ("card", "counter") and not any(k in plate for k in ("big", "mid", "to")):
        die(f"plate {plate.get('id')}: template {t['name']} needs its copy ({', '.join(t['copy_fields'])})")
    return {**t["plate"], **plate}


def _record(raw, name, category, description, src=None, theme=None):
    """The template file's content for one plate as written in scenes.json or a draft (no file is written)."""
    if not re.fullmatch(r"[a-z0-9][a-z0-9-]*", name or ""):
        die("template names are lowercase letters, digits and -")
    if category not in CATEGORIES:
        die(f"template {name}: category must be one of: {', '.join(CATEGORIES)} (pass --category or set it on the plate)")
    if raw.get("template"):
        raw = {**get(raw["template"])["plate"], **raw}
    from .scenes import PLATES
    if raw.get("type") not in PLATES:
        die(f"template {name}: type {raw.get('type')!r} is not one of {', '.join(sorted(PLATES))}")
    plate = _strip_times({k: v for k, v in raw.items() if k not in ("id", "template", "category", "name", "description")})
    # a motion graphic's words and numbers belong to the reel that said them: only which graphic, and how it sits, is kept
    copy = set(plate) - MOTION_LOOK if plate.get("type") == "motion" else COPY_FIELDS
    example = {k: plate.pop(k) for k in list(plate) if k in copy}
    return {"name": name, "category": category, "description": description or CATEGORIES[category],
            "type": plate.get("type"), "copy_fields": sorted(example), "example": example,
            "plate": plate, "from": src, "theme": theme, "created": time.strftime("%Y-%m-%d")}


def _write(rec):
    DIR.mkdir(parents=True, exist_ok=True)
    p = path(rec["name"])
    if p.exists():
        die(f"{p} exists; pick a new name (templates are never overwritten)")
    dump(p, rec)
    return {"saved": str(p), "category": rec["category"], "type": rec["type"]}


def save(root, plate_id, name, category=None, description=None):
    """Save one plate of the reel in `root` (reads scenes.json as written, so it works mid-storyboard).
    The category defaults to the plate's own "category" field (set at the storyboard)."""
    vp = paths(root)
    r, sp = vp.reel, vp.scenes
    sc = load(sp) if sp.exists() else {}
    raw = next((p for p in sc.get("plates", []) if p.get("id") == plate_id), None)
    if not raw:
        die(f"no plate with id {plate_id!r} in scenes.json")
    return _write(_record(raw, name, category or raw.get("category"), description, r.get("slug"), r.get("theme")))


def draft(file):
    """A draft template: one plate as in scenes.json (no times needed) plus "name", "category" and an optional
    "description", in its own JSON file. reel-templates writes these; `template gallery --drafts` shows them."""
    d = load(file)
    return _record(d, d.get("name") or pathlib.Path(file).stem, d.get("category"), d.get("description"), src="draft")


def drafts(folder):
    return [draft(f) for f in sorted(pathlib.Path(folder).glob("*.json"))]


def add(file, name=None, category=None, description=None):
    """Save a draft file as a template (the pick from the gallery)."""
    d = load(file)
    rec = _record(d, name or d.get("name") or pathlib.Path(file).stem, category or d.get("category"), description or d.get("description"), src="seed")
    return _write(rec)


def preview_plate(rec, s, e):
    """A template as a plate with its example copy and made-up times, for the gallery: everything is on screen by e."""
    p = {**rec["plate"], **rec.get("example", {}), "id": rec["name"], "category": rec["category"], "s": s, "e": e}
    if p.get("type") == "counter":
        p["land"] = s + (e - s) * 0.5
    if p.get("type") == "motion":
        from . import motion
        return motion.resolve(p)
    n = max(1, len(p.get("items", [])))
    step = min(0.3, (e - s) * 0.6 / n)
    p["items"] = [dict(it, at=round(s + k * step, 3)) for k, it in enumerate(p.get("items", []))] if "items" in p else p.get("items")
    if p["items"] is None:
        del p["items"]
    if "lines" in p:
        p["lines"] = [dict(ln, at=round(s + n * step, 3)) for ln in p["lines"]]
    p["slides"] = [dict(sl, s=s, e=e) for sl in p.get("slides", [])]
    return p


# Per-reel copy and media: saved as "example", never laid under a new reel's plate. Board items and lines are
# structure (positions, kinds) as well as copy, so they stay in the plate; a reel replaces them whole.
COPY_FIELDS = {"big", "mid", "sub", "to", "suffix", "prefix", "image", "file", "label", "text", "origin"}


MOTION_LOOK = {"type", "graphic", "y", "scale", "good", "lead", "burst", "background"}


def bundled():
    """The motion graphics in use (the kit's, or the user's library), shaped like templates so the gallery can draw them."""
    from . import motion
    return [{"name": k, "category": g["category"], "description": f'{g["name"]}. {g["use_when"]}', "type": "motion",
             "example": g["example"], "plate": {"type": "motion", "graphic": k}, "_draft": False} for k, g in motion.catalog().items()]


def coverage():
    """Saved templates per category, and the categories with none (what reel-templates seeds first)."""
    n = {c: 0 for c in CATEGORIES if c != "other"}
    for t in listing():
        if t.get("category") in n:
            n[t["category"]] += 1
    return {"saved": sum(n.values()), "per_category": n, "empty": [c for c, k in n.items() if not k]}


def listing(category=None):
    out = []
    for p in sorted(DIR.glob("*.json")) if DIR.exists() else []:
        t = load(p)
        if category and t.get("category") != category:
            continue
        out.append({"name": t["name"], "category": t.get("category"), "type": t.get("type"),
                    "copy_fields": t.get("copy_fields", []), "description": t.get("description"), "from": t.get("from")})
    return out
