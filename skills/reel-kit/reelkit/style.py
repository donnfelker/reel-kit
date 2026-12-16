"""Named styles: $STATE/styles/<name>/style.json holds the brief answers, so a confirmed style runs with no questions.

The workspace profile names "default_style". A reel uses reel.json "style", else that default.
Resolution for any style-level key, later wins: bundled default < profile (older profiles kept keys there) < style < reel.json.
    get(reel, key, default)   one value (reel is reel.json as a dict, a scenes.Reel, or a core.Paths)
    value(reel, key)          the style's own value only (None when unset), for readers that merge dicts themselves

"stops" in the profile: which stops ask the user. A skipped stop still runs its verify; a failed check stops there.
"""
import copy, pathlib
from . import core
from .core import die, dump, load

KEYS = {     # every style key with its bundled default (None: the stage's own default applies)
    "confirmed": False,
    "theme": "clean",
    "platforms": ["instagram"],
    "safe_zone": "instagram",   # the one platform profile every frame is laid out in, whatever platforms the reel posts to
    "goal": None,               # what reels in this style are for (teach, sell, story)
    "audience": None,
    "cta": None,                # the same call to action every reel ("Comment GUIDE and I'll send it")
    "motion": "full",           # full (motion graphics) | talking-head (A-roll, title, captions only)
    "motion_library": None,     # the user's own motion graphics: a name in $STATE/motion/, or a folder; None: the ready-made set
    "broll": "offer",           # offer | none | always
    "hooks": "offer",           # offer | none; hooks come from a hooks recording, else cut from the body
    "title_style": "pinned",    # pinned | intro | none
    "captions": {"style": "word-pop"},       # same shape as reel.json "captions"
    "layout": {},               # same shape as the theme "layout" (captions.position, title.slot, cards.zone)
    "sfx_level": "standard",    # none | subtle | standard | punchy, or dB under the voice
    "sfx_roles": {},            # cue -> sound name
    "music": False,             # a music file path, or false
    "audio": {},                # provider, preset (natural | broadcast | $STATE/eq/<name>)
    "thumbnail": None,          # how the cover is made; reel-thumbnail reads it (reference style, frame + text, or none)
    "reference": None,          # an optional reference link the style was built from
    "pacing": None,             # from reel-reference: {"cut_every": s, "broll_share": 0..1, "wpm": n}; the storyboard aims for it
    "cut_cues": ["let me restart", "let me start over", "let me try that again", "let me redo that", "scratch that"],
                                # spoken phrases that mark a bad take; `reelkit paragraphs` drops the paragraph that ends with one
    "opener": None,             # a saved template name the first plate must use, or "any" (some picture change is required)
    "opener_within": 3.0,       # seconds: the opener must be on screen by this time
    "checks": None,             # full | essential | off
}
STOPS = ("acut", "storyboard", "render")
PRESETS = {"default": list(STOPS), "fast": ["storyboard", "render"], "unattended": []}


def _dir():
    return core.STATE / "styles"


def _file(name):
    return _dir() / name / "style.json"


def _reel_dict(reel):
    if reel is None:
        return {}
    if isinstance(reel, dict):
        return reel
    return getattr(reel, "r", None) or getattr(reel, "reel", None) or {}


def name_of(reel=None):
    """The style a reel uses: reel.json "style", else the profile's default_style. None when neither names one."""
    return _reel_dict(reel).get("style") or core.profile().get("default_style")


_CACHE = {}


def load_style(name):
    """A style's dict, {} when it has no file."""
    if not name:
        return {}
    f = _file(name)
    if f not in _CACHE:
        _CACHE[f] = load(f) if f.exists() else {}
    return _CACHE[f]


def current(reel=None):
    return load_style(name_of(reel))


def value(reel, key):
    """The style's value for key, or None."""
    return current(reel).get(key)


def get(reel, key, default=None):
    """reel.json, then the style, then the profile, then default (the first that is not None)."""
    for src in (_reel_dict(reel), current(reel), core.profile()):
        if src.get(key) is not None:
            return src[key]
    return default


# ---------- commands ----------

def listing():
    pr = core.profile()
    out = []
    for f in sorted(_dir().glob("*/style.json")):
        s = load(f)
        out.append({"name": f.parent.name, "confirmed": bool(s.get("confirmed")), "default": f.parent.name == pr.get("default_style")})
    return {"styles": out, "default_style": pr.get("default_style"), "folder": str(_dir())}


def show(name=None):
    name = name or core.profile().get("default_style")
    if not name or not _file(name).exists():
        die(f"no style {name!r}; `reelkit style list`, or `reelkit style new <name>`")
    return {"name": name, "file": str(_file(name)), **KEYS, **load(_file(name))}


def new(name, src=None):
    """A new style: a copy of `src` (unconfirmed) or the bundled defaults plus the profile's old keys. Never overwrites."""
    f = _file(name)
    if f.exists():
        die(f"{f} exists; pick a new name (styles are never overwritten)")
    if src:
        if not _file(src).exists():
            die(f"no style {src!r} to copy from")
        s = load(_file(src))
    else:
        pr = core.profile()
        s = copy.deepcopy({k: v for k, v in KEYS.items() if v is not None})
        old = {"theme": core.theme_name(), "platforms": pr.get("platforms"), "audio": pr.get("audio"), "captions": pr.get("captions"),
               "sfx_roles": pr.get("sfx_roles"), "checks": pr.get("checks")}
        ts = (pr.get("defaults") or {}).get("title_style")
        if ts in ("pinned", "intro", "none"):
            old["title_style"] = ts
        s.update(copy.deepcopy({k: v for k, v in old.items() if v}))
        a = s.get("audio") or {}
        for k in ("sfx_level", "music"):      # older profiles kept these inside "audio"
            if k in a:
                s[k] = a.pop(k)
    s["confirmed"] = False
    f.parent.mkdir(parents=True, exist_ok=True)
    dump(f, s)
    _CACHE.pop(f, None)
    return {"style": name, "file": str(f), "from": src, "confirmed": False}


def confirm(name):
    f = _file(name)
    if not f.exists():
        die(f"no style {name!r}")
    s = load(f)
    s["confirmed"] = True
    dump(f, s)
    _CACHE.pop(f, None)
    return {"style": name, "confirmed": True}


def _set_profile(key, val):
    pf = core.STATE / "profile.json"
    pr = load(pf) if pf.exists() else {}
    pr[key] = val
    core.STATE.mkdir(parents=True, exist_ok=True)
    dump(pf, pr)


def set_default(name):
    if not _file(name).exists():
        die(f"no style {name!r}; `reelkit style new {name}` first")
    _set_profile("default_style", name)
    return {"default_style": name, "profile": str(core.STATE / "profile.json")}


def stops():
    """The stops that ask the user (profile "stops", default all three)."""
    s = core.profile().get("stops")
    return list(STOPS) if s is None else list(s)


def set_stops(spec):
    if spec in PRESETS:
        val = PRESETS[spec]
    else:
        val = [x.strip() for x in spec.split(",") if x.strip()]
        bad = [x for x in val if x not in STOPS]
        if bad:
            die(f"stops {', '.join(bad)}: use {', '.join(STOPS)}, or a preset ({', '.join(PRESETS)})")
    _set_profile("stops", val)
    return stops_report(val)


def stops_report(val=None):
    val = stops() if val is None else val
    preset = next((k for k, v in PRESETS.items() if v == val), None)
    return {"stops": val, "preset": preset, "skipped": [s for s in STOPS if s not in val],
            "note": "a skipped stop still runs its `reelkit verify`; a failed check stops the run there and asks"}
