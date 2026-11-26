"""Render a reelkit project: check -> render the raw mix -> SFX audibility -> [SM7B] Instagram master -> QA.
Every file is timestamped; nothing is overwritten."""
import json, pathlib, subprocess
from .core import die, hf, load, sh, stamp
from . import audio, qa


def check(project):
    r = subprocess.run([*hf(), "check", "--json"], cwd=project, capture_output=True, text=True)
    txt = r.stdout
    try:
        d = json.loads(txt[txt.find("{"):])
    except ValueError:
        print(txt[-2000:], r.stderr[-2000:])
        die("hyperframes check output was not JSON")
    # {"ok", "lint": {"findings": [...]}, "runtime": {...}, "layout": {...}}; each finding has a severity
    errs = [dict(f, section=k) for k, v in d.items() if isinstance(v, dict) for f in v.get("findings", [])
            if str(f.get("severity")).lower() == "error"]
    if not d.get("ok", True) and not errs:
        errs = [{"section": "check", "message": "ok is false"}]
    for k, v in d.items():
        if isinstance(v, dict):
            for f in v.get("findings", []):
                if f.get("severity") == "warning":
                    print(f"check warning ({k}): {f.get('code')}: {f.get('message')}")
    return d, errs


def render(project, name, eq=False, target=-14.5, skip_check=False, renders=None, review=None):
    """Mix and masters go to `renders` (work/renders), the frame grid to `review`; both default to project/renders."""
    project = pathlib.Path(project).resolve()
    renders = pathlib.Path(renders or project / "renders")
    review = pathlib.Path(review or renders)
    renders.mkdir(parents=True, exist_ok=True)
    review.mkdir(parents=True, exist_ok=True)
    b = load(project / "build.json")
    if not skip_check:
        d, errs = check(project)
        if errs:
            print(json.dumps(errs, indent=1)[:4000])
            die(f"hyperframes check: {len(errs)} error(s); fix them before rendering")
    ts = stamp()
    mix = renders / f"mix_{ts}.mp4"
    sh([*hf(), "render", "--format", "mp4", "-o", mix, "--quiet"], cwd=project)
    rep = {"mix": str(mix)}
    ev = [(e["t"], e["name"]) for e in b.get("sfx", [])]
    if ev:
        rows = audio.sfx_check(mix, project / b["video"], ev)
        quiet = [r for r in rows if not r["audible"]]
        rep["sfx"] = {"count": len(rows), "not_audible": quiet}
    base = renders / f"{name}{'_sm7b' if eq else ''}_ig-master_{ts}"
    rep["master"] = audio.master(mix, base, target, eq=eq)
    rep["file"] = str(base) + ".mp4"
    rep["qa"] = qa.streams(rep["file"], b.get("duration"))
    rep["grid"] = str(qa.grid(rep["file"], review / f"{name}_grid_{ts}.png"))
    print(json.dumps(rep, indent=1))
    return rep
