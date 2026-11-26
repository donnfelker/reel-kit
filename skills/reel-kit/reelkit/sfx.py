"""Sound effects: the library by role, the automatic events, the budget, and adding sounds.

Every event is a dict: t (s), name (the file stem), cue, kind, why, plus group (sounds that count once against the
budget, such as the pops of one list), auto (placed by the kit) and gain_db (a manual nudge).
kind: plate-in, plate-out, plate (swaps, counters), item (pops, typing), broll (cut whooshes), montage, title, manual.
The storyboard writes the automatic events into scenes.json "sfx" (auto: true) so they are approved with the rest;
the build uses that list as written. Library and cues: skills/talking-head/assets/sfx/library.json.
"""
import json, re, time
from .core import SFX_DIR, STATE, die, dump, ffmpeg, ffmpeg_stderr, load, probe, profile, sfx_path

SFX_PEAK = -15.7   # every SFX is peak-normalized here
DROP_TIERS = (("plate-out", "title"), ("broll",))     # over budget: exits go first (plates, the title), then B-roll cut whooshes


def library():
    """Bundled library.json, with $STATE/sfx/library.json (sounds added with sfxadd) on top."""
    lib = load(SFX_DIR / "library.json")
    user = STATE / "sfx/library.json"
    if user.exists():
        u = load(user)
        lib["sounds"] = {**lib["sounds"], **u.get("sounds", {})}
        lib["cues"] = {**lib["cues"], **{k: v for k, v in u.get("cues", {}).items() if v}}
    return lib


def cues(reel_json=None):
    """cue -> sound name(s): bundled, then the profile's sfx_roles, then the style's, then reel.json sfx_roles."""
    c = dict(library()["cues"])
    from .style import value
    for src in (profile().get("sfx_roles"), value(reel_json, "sfx_roles"), (reel_json or {}).get("sfx_roles")):
        c.update({k: v for k, v in (src or {}).items() if v})
    return c


_BY_NAME = {}


def cue_of(name):
    """The cue a bundled default name stands for, and its index in a list cue (pop2 -> ("pop", 2))."""
    if not _BY_NAME:
        for k, v in library()["cues"].items():
            for i, n in enumerate(v if isinstance(v, list) else [v] if v else []):
                _BY_NAME[n] = (k, i)
    return _BY_NAME.get(name, (None, 0))


def resolve(name, cmap):
    """Swap a default sound for the style's choice of the same cue. A name the library doesn't map stays as is."""
    cue, i = cue_of(name)
    v = cmap.get(cue) if cue else None
    if not v:
        return name, cue
    return (v[min(i, len(v) - 1)] if isinstance(v, list) else v), cue


def trim_db(name):
    return float((library()["sounds"].get(name) or {}).get("trim_db", 0))


# ---------- automatic events ----------

def _plate_events(p):
    from . import plates as P
    ev = []
    raw = sorted(P.sfx_for(p))
    for k, (t, n) in enumerate(raw):
        cue, _ = cue_of(n)
        if cue == "transition_out" and t >= p["e"] - 0.6:
            kind, why = "plate-out", f"plate {p['id']} ({p['type']}) leaves"
        elif k == 0 and abs(t - p["s"]) <= 0.2 and cue in ("transition_in", "transition_out"):
            kind, why = "plate-in", f"plate {p['id']} ({p['type']}) enters"
        elif cue in ("pop", "typing") and p["type"] != "counter":
            kind, why = "item", f"plate {p['id']}: {'text types' if cue == 'typing' else 'item lands'}"
        elif p["type"] == "counter":
            kind, why = "plate", f"plate {p['id']}: counter lands"
        else:
            kind, why = "plate", f"plate {p['id']}: {'swap' if cue == 'transition_swap' else 'motion'}"
        ev.append({"t": t, "name": n, "kind": kind, "why": why, "group": f"{p['id']}-items" if kind == "item" else None})
    return ev


def _scene_events(reel, taken):
    """A whoosh on every cut into or out of B-roll, photo or blur that no plate sound covers; pops on montage scenes."""
    ev, alt = [], library()["cues"]["transition_cut"] or ["w2"]
    alt = alt if isinstance(alt, list) else [alt]
    for a, b in zip(reel.scenes, reel.scenes[1:]):
        if b.get("sfx") is False:
            continue
        if "montage" in b:
            ev.append({"t": b["s"], "name": f"pop{min(int(b['montage']), 4)}", "kind": "montage", "why": f"montage step at {b['s']:.2f} s"})
            continue
        if "aroll" == a["kind"] == b["kind"]:
            continue
        t = b["s"] - 0.05
        if any(abs(t - x["t"]) < 0.3 for x in taken + ev):
            continue
        ev.append({"t": t, "name": alt[len(ev) % len(alt)], "kind": "broll", "why": f"cut from {a['kind']} to {b['kind']}"})
    return ev


def auto_events(reel):
    """Every sound the kit places on its own: plate in and out, swaps, pops, typing, B-roll cuts, the title's exit."""
    from . import title as T
    ev = []
    for p in reel.plates:
        ev += _plate_events(p)
    if reel.sc and reel.sc.get("sfx_auto", True):
        ev += _scene_events(reel, ev)
    if T.style(reel) != "none":
        ev += [{"t": t, "name": n, "kind": "title", "why": "title leaves"} for t, n in T.sfx_for(reel)]
    for e in ev:
        e["t"] = max(0.0, round(e["t"], 3))
        e["auto"] = True
        if not e.get("group"):
            e.pop("group", None)
    return sorted(ev, key=lambda e: e["t"])


def events(reel):
    """The events to build, before the budget: the automatic ones as written in scenes.json (else computed now),
    plus manual ones ({"t": <time or word anchor>, "name": ..} or {"t": .., "cue": "ding"}), each resolved to a file."""
    written = [e for e in (reel.sc or {}).get("sfx", []) if e.get("auto")]
    ev = [dict(e) for e in written] if written else auto_events(reel)
    if written:
        fresh = [(e["t"], e["name"]) for e in auto_events(reel)]
        if sorted(fresh) != sorted((e["t"], e["name"]) for e in written):
            print("warn: scenes or plates changed since the automatic SFX were written: run `reelkit sheet` to refresh them")
    cmap = cues(reel.r)
    for e in (reel.sc or {}).get("sfx", []):
        if e.get("auto"):
            continue
        name = e.get("name") or cmap.get(e.get("cue") or e.get("role"))
        if isinstance(name, list):
            name = name[0]
        if not name:
            die(f"sfx at {e.get('t')}: no name, and cue {e.get('cue') or e.get('role')!r} has no sound (add one with `reelkit sfxadd --role`)")
        ev.append({"t": reel.t(e["t"]), "name": name, "kind": "manual", "why": e.get("why", "added in scenes.json"),
                   "gain_db": float(e.get("gain_db", 0))})
    out = []
    for e in ev:
        if e["kind"] != "manual":
            e["name"], e["cue"] = resolve(e["name"], cmap)
        sfx_path(e["name"])           # dies with the lookup folders when a sound is missing
        if e["t"] < reel.duration - 0.05:
            out.append(e)
    return sorted(out, key=lambda e: e["t"])


def write_auto(reel):
    """Write the automatic events into scenes.json "sfx" (auto: true), keeping every manual entry. Returns them."""
    if not reel.sc:
        return []
    ev = auto_events(reel)
    keep = [e for e in reel.sc.get("sfx", []) if not e.get("auto")]
    reel.sc["sfx"] = keep + [{k: e[k] for k in ("t", "name", "kind", "why", "group", "auto") if k in e} for e in ev]
    dump(reel.p.scenes, reel.sc)
    return ev


# ---------- budget ----------

def _crowded(ev, n, win):
    """The events of the first window of `win` seconds that holds more than n sounds (a group counts once)."""
    for a in ev:
        inside = [e for e in ev if a["t"] <= e["t"] < a["t"] + win]
        if len({e.get("group") or id(e) for e in inside}) > n:
            return inside
    return None


def budget(ev, n=3, win=10.0):
    """At most n sounds in any `win` seconds. Over budget, drop plate exits first, then B-roll cut whooshes (the
    latest one in the crowded window first). The title's exit counts as an exit. Returns (kept, dropped, still_over: the window left over, or None)."""
    kept, dropped = list(ev), []
    while True:
        over = _crowded(kept, n, win)
        if not over:
            return kept, sorted(dropped, key=lambda e: e["t"]), None
        tier = lambda e: next((i for i, t in enumerate(DROP_TIERS) if e["kind"] in t), None)
        cand = [e for e in over if tier(e) is not None]
        if not cand:
            return kept, sorted(dropped, key=lambda e: e["t"]), over
        x = min(cand, key=lambda e: (tier(e), -e["t"]))
        kept.remove(x)
        dropped.append(dict(x, dropped=f"over budget ({n} per {win:g} s from {over[0]['t']:.2f} s)"))


def peak_density(ev, win=10.0):
    """The most sounds in any window (a group counts once)."""
    return max((len({e.get("group") or id(e) for e in ev if a["t"] <= e["t"] < a["t"] + win}) for a in ev), default=0)


def md_rows(reel):
    """storyboard.md section: every sound, its time and why."""
    ev = events(reel)
    if not ev:
        return []
    from .audio import settings
    s = settings(reel.r)
    kept, dropped, over = budget(ev, s["sfx_budget"])
    gone = {(e["t"], e["name"]) for e in dropped}
    rows = ["", f"## Sound effects ({len(kept)} placed, sfx_level {s['sfx_level']}, budget {s['sfx_budget']} per 10 s)", "",
            "| Time (s) | Sound | Why | |", "|---|---|---|---|"]
    for e in ev:
        flag = "dropped: over budget" if (e["t"], e["name"]) in gone else ("auto" if e.get("auto") else "manual")
        rows.append(f"| {e['t']:.2f} | {e['name']} | {e['why']} | {flag} |")
    if over:
        rows += ["", f"Still over budget from {over[0]['t']:.2f} s: turn off a sound there (`\"sfx\": false` on the plate, item or scene)."]
    return rows


# ---------- adding sounds ----------

def add(src, name, ss=None, to=None, source=None, role=None, trim=0.0):
    """Trim, convert to 48 kHz mono 16-bit WAV, peak-normalize to -15.7 dBFS and save as $STATE/sfx/<name>.wav.
    Never overwrites: pick a new name. Logs the source and license in sfx/SOURCES.md and the role and trim in
    sfx/library.json (a role with no sound yet, such as ding, then uses this one)."""
    if not re.fullmatch(r"[a-z0-9][a-z0-9_-]*", name):
        die("SFX names are lowercase letters, digits, - and _ (they become the key in scenes.json)")
    d = STATE / "sfx"; d.mkdir(parents=True, exist_ok=True)
    dst = d / f"{name}.wav"
    if dst.exists():
        die(f"{dst} exists; pick a new name")
    cut = (["-ss", str(ss)] if ss else []) + (["-to", str(to)] if to else [])
    tmp = d / f".{name}.tmp.wav"
    ffmpeg(*cut, "-i", src, "-vn", "-ac", "1", "-ar", "48000", "-c:a", "pcm_s16le", tmp)
    err = ffmpeg_stderr("-i", tmp, "-af", "volumedetect", "-f", "null", "-")
    peak = float(re.search(r"max_volume:\s*(-?[\d.]+) dB", err).group(1))
    ffmpeg("-i", tmp, "-af", f"volume={SFX_PEAK - peak:.2f}dB", "-c:a", "pcm_s16le", dst)
    tmp.unlink()
    log = d / "SOURCES.md"
    if not log.exists():
        log.write_text("# SFX sources\n\n| name | source | added |\n|---|---|---|\n")
    with log.open("a") as f:
        f.write(f"| {name} | {source or 'unknown: add the URL and license'} | {time.strftime('%Y-%m-%d')} |\n")
    lj = d / "library.json"
    lib = load(lj) if lj.exists() else {"sounds": {}, "cues": {}}
    lib["sounds"][name] = {"role": role, "trim_db": trim, "license": source or "unknown"}
    if role and not library()["cues"].get(role) and role in library()["cues"]:
        lib["cues"][role] = name
    dump(lj, lib)
    return {"name": name, "file": str(dst), "gain_db": round(SFX_PEAK - peak, 2), "duration": probe(dst)["duration"], "role": role}


def strip_html(reel, width=2136):
    """The SFX track for the contact sheet: one tick per sound along the reel's length (grey: dropped by the budget)."""
    import html
    ev = events(reel)
    if not ev:
        return ""
    from .audio import settings
    kept, dropped, _ = budget(ev, settings(reel.r)["sfx_budget"])
    gone = {(e["t"], e["name"]) for e in dropped}
    D = reel.duration or 1
    ticks = "".join(
        f'<div title="{html.escape(e["why"])}" style="position:absolute;left:{e["t"] / D * width:.0f}px;top:{8 + 22 * (k % 2)}px;'
        f'font:600 12px Body;color:{"#999" if (e["t"], e["name"]) in gone else "#111"};border-left:2px solid currentColor;padding-left:3px;white-space:nowrap">'
        f'{e["name"]}</div>' for k, e in enumerate(ev))
    secs = "".join(f'<div style="position:absolute;left:{s / D * width:.0f}px;bottom:0;font:400 11px Body;color:#666">{s} s</div>'
                   for s in range(0, int(D) + 1, 5))
    return (f'<h2>Sound effects: {len(kept)} placed{f", {len(dropped)} dropped (grey)" if dropped else ""}</h2>'
            f'<div style="position:relative;height:64px;width:{width}px;background:#fff;border-radius:6px">{ticks}{secs}</div>')
