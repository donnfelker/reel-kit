"""Render a reelkit project: check -> render the picture -> mix the stems (voice, SFX, music) -> two-sided SFX check
-> one master per platform -> QA. Every file is timestamped; nothing is overwritten.
A project whose index.html changed after `reelkit build` (a hand-made variant) masters the HyperFrames mix instead."""
import hashlib, json, pathlib, subprocess
from .core import die, find_root, hf, load, profile, sh, stamp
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


def render(project, name, skip_check=False, renders=None, review=None, picture=None):
    """Mix and masters go to `renders` (work/renders), the frame grid to `review`; both default to project/renders.
    picture: an earlier render to reuse (skips HyperFrames; for a new SFX level, music or voice only)."""
    project = pathlib.Path(project).resolve()
    root = find_root(project) or project
    renders = pathlib.Path(renders or project / "renders")
    review = pathlib.Path(review or renders)
    renders.mkdir(parents=True, exist_ok=True)
    review.mkdir(parents=True, exist_ok=True)
    b = load(project / "build.json")
    stems = bool(b.get("voice")) and b.get("index_sha256") == hashlib.sha256((project / "index.html").read_bytes()).hexdigest()
    if picture and not stems:
        die("--picture needs a project built by this kit version and unchanged since (`reelkit build` again)")
    if not skip_check and not picture:
        d, errs = check(project)
        if errs:
            print(json.dumps(errs, indent=1)[:4000])
            die(f"hyperframes check: {len(errs)} error(s); fix them before rendering")
    ts = stamp()
    rep = {}
    if picture:
        vid = pathlib.Path(picture).resolve()
    else:
        vid = renders / (f"picture_{ts}.mp4" if stems else f"mix_{ts}.mp4")
        sh([*hf(), "render", "--format", "mp4", "-o", vid, "--quiet"], cwd=project)
    rep["picture"] = str(vid)
    if stems:
        voice = root / b["voice"]
        mix = audio.mix(voice, renders / f"mix_{ts}.wav", b.get("sfx_stem") and root / b["sfx_stem"], b.get("music_stem") and root / b["music_stem"])
        ev = b.get("sfx", [])
        rows = audio.sfx_check(mix, voice, ev, root / b["sfx_stem"], b.get("voice_lufs")) if ev else []
    else:
        print("index.html changed after the build: mastering the HyperFrames mix (its own SFX levels)")
        mix, voice, ev = vid, project / b["video"], b.get("sfx", [])
        rows = audio.sfx_check(mix, voice, ev) if ev else []
    rep["mix"] = str(mix)
    if rows:
        rep["sfx"] = {"count": len(rows), "not_audible": [r for r in rows if not r["audible"]],
                      "off_margin": [r for r in rows if r.get("margin_ok") is False]}
    rj = load(root / "reel.json") if (root / "reel.json").exists() else None
    s = audio.settings(rj)
    rep["masters"] = {}
    from .style import get
    for tag, plat in audio.master_tags(get(rj, "platforms")).items():
        lufs, tp = audio.master_target(s, plat)
        base = renders / f"{name}_{tag}-master_{ts}"
        m = audio.master(mix, base, lufs, tp, video=vid)
        m["file"] = str(base) + ".mp4"
        rep["masters"][tag] = m
    first = next(iter(rep["masters"].values()))
    rep["master"], rep["file"] = first, first["file"]
    rep["qa"] = qa.streams(rep["file"], b.get("duration"))
    rep["grid"] = str(qa.grid(rep["file"], review / f"{name}_grid_{ts}.png"))
    print(json.dumps(rep, indent=1))
    return rep
