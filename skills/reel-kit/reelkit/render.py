"""Render a reelkit project: check -> render the picture -> mix the stems (voice, SFX, music) -> two-sided SFX check
-> one master per platform -> QA. Every file is timestamped; nothing is overwritten.
A project whose index.html changed after `reelkit build` (a hand-made variant) masters the HyperFrames mix instead.
Beside each picture_<ts>.mp4, picture_<ts>.json records what it was rendered from; --picture is refused without a match."""
import hashlib, json, pathlib, re, subprocess
from .core import die, dump, find_root, hf, load, profile, sh, stamp
from . import audio, qa
from .ingest import sha256

SETTINGS = ("video", "duration", "theme", "title_end")     # build.json keys that say in words what changed in the picture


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


def picture_files(project):
    """SHA-256 of every file the picture is drawn from. The SFX and music stems are left out, and so are their tags in
    index.html: adding music doesn't change a frame."""
    html = re.sub(r'<audio id="(?:sfx|music)-stem".*?</audio>', "", (project / "index.html").read_text())
    out = {"index.html": hashlib.sha256("\n".join(x for x in html.splitlines() if x.strip()).encode()).hexdigest()}
    for f in sorted([*project.glob("compositions/**/*"), *project.glob("assets/**/*")]):
        if f.is_file() and not f.name.endswith("-stem.wav"):
            out[f.relative_to(project).as_posix()] = sha256(f)
    return out


def check_picture(vid, project, b):
    """Stop unless vid is the untouched render of what the project draws now."""
    again = "run `reelkit render` without --picture to render it again"
    if not vid.is_file():
        die(f"--picture: no file at {vid}")
    rec = vid.with_suffix(".json")
    meta = load(rec) if rec.exists() else {}
    if "files" not in meta:
        die(f"--picture: {vid.name} has no render record ({rec.name}), so the kit can't tell if it matches this build "
            f"(renders made before 2.9.2 have none); {again}")
    if sha256(vid) != meta["sha256"]:
        die(f"--picture: {vid.name} is not the file {rec.name} describes (changed or replaced after the render); {again}")
    now = picture_files(project)
    diff = [f"{k} was {meta[k]}, now {b.get(k)}" for k in SETTINGS if meta[k] != b.get(k)]
    diff += [f"{f} {'changed' if f in now else 'is gone'}" for f, h in meta["files"].items() if now.get(f) != h]
    if diff:
        die(f"--picture: {vid.name} doesn't match the current build: {'; '.join(diff[:6])}"
            f"{f'; and {len(diff) - 6} more' if len(diff) > 6 else ''}; {again}")


def render(project, name, skip_check=False, renders=None, review=None, picture=None):
    """Mix and masters go to `renders` (work/renders), the frame grid to `review`; both default to project/renders.
    picture: an earlier render to reuse (skips HyperFrames; for a new SFX level, music or voice only). It has to match
    the current build (check_picture)."""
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
        check_picture(vid, project, b)
    else:
        vid = renders / (f"picture_{ts}.mp4" if stems else f"mix_{ts}.mp4")
        files = picture_files(project) if stems else None      # before the render: what it starts from
        sh([*hf(), "render", "--format", "mp4", "-o", vid, "--quiet"], cwd=project)
        if stems:
            dump(vid.with_suffix(".json"), {"version": 1, "sha256": sha256(vid), "hyperframes": hf()[-1],
                                            "index_sha256": b["index_sha256"], "picture_hash": b.get("picture_hash"),
                                            **{k: b.get(k) for k in SETTINGS}, "files": files})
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
