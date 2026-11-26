"""Plate templates: a plate the user liked, saved once to $STATE/templates/<name>.json and reused by name.

In scenes.json, {"template": "<name>", "s": ..., "e": ..., <copy fields>} expands to the saved plate with the new
times and copy laid over it, so a liked listicle card, quote or progress board is never rebuilt from scratch.
Templates never store times: those always come from the reel that uses them."""
import pathlib, re, time
from .core import STATE, die, dump, load

DIR = STATE / "templates"
CATEGORIES = {
    "listicle": "numbered tips or habits, one card per item (Habit 1, Habit 2...)",
    "quote": "a line said on camera, set big as a pull quote",
    "stat": "a number that counts up or lands big (years, dollars, percent)",
    "progress": "steps, a checklist, bars or a before/after that fills in",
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
    "listicle": "card", "quote": "card", "stat": "counter", "progress": "board", "comparison": "board",
    "definition": "card", "process": "board", "screenshot": "phone", "code": "page", "cta": "card",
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


def save(root, plate_id, name, category=None, description=None):
    """Save one plate of the reel in `root` (reads scenes.json as written, so it works mid-storyboard).
    The category defaults to the plate's own "category" field (set at the storyboard)."""
    if not re.fullmatch(r"[a-z0-9][a-z0-9-]*", name):
        die("template names are lowercase letters, digits and -")
    r = load(pathlib.Path(root) / "reel.json")
    sp = pathlib.Path(root) / r.get("scenes", "storyboard/scenes.json")
    sc = load(sp) if sp.exists() else {}
    raw = next((p for p in sc.get("plates", []) if p.get("id") == plate_id), None)
    if not raw:
        die(f"no plate with id {plate_id!r} in scenes.json")
    category = category or raw.get("category")
    if category not in CATEGORIES:
        die(f"plate {plate_id}: category must be one of: {', '.join(CATEGORIES)} (pass --category or set it on the plate)")
    if raw.get("template"):
        raw = {**get(raw["template"])["plate"], **raw}
    plate = _strip_times({k: v for k, v in raw.items() if k not in ("id", "template", "category")})
    DIR.mkdir(parents=True, exist_ok=True)
    p = path(name)
    if p.exists():
        die(f"{p} exists; pick a new name (templates are never overwritten)")
    example = {k: plate.pop(k) for k in list(plate) if k in COPY_FIELDS}
    dump(p, {"name": name, "category": category, "description": description or CATEGORIES[category],
             "type": plate.get("type"), "copy_fields": sorted(example), "example": example,
             "plate": plate, "from": r.get("slug"), "theme": r.get("theme"),
             "created": time.strftime("%Y-%m-%d")})
    return {"saved": str(p), "category": category, "type": plate.get("type")}


# Per-reel copy and media: saved as "example", never laid under a new reel's plate. Board items and lines are
# structure (positions, kinds) as well as copy, so they stay in the plate; a reel replaces them whole.
COPY_FIELDS = {"big", "mid", "sub", "to", "suffix", "prefix", "image", "file", "label", "text", "origin"}


def listing(category=None):
    out = []
    for p in sorted(DIR.glob("*.json")) if DIR.exists() else []:
        t = load(p)
        if category and t.get("category") != category:
            continue
        out.append({"name": t["name"], "category": t.get("category"), "type": t.get("type"),
                    "copy_fields": t.get("copy_fields", []), "description": t.get("description"), "from": t.get("from")})
    return out
