"""The video folder: `new` (ingest a clip), `migrate` (an old-layout folder), `deliver` (final/ with versions)."""
import hashlib, os, pathlib, re, shlex, shutil, time
from . import core, workspace as wsp
from .core import HOME, LAYOUT, OLD_LAYOUT, die, dump, find_root, load, paths, probe, workspace_of


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def slugify(s):
    return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-") or "reel"


def _now():
    return time.strftime("%Y-%m-%dT%H:%M:%S")


def _rm_cmd(p):
    return f'del "{p}"' if os.name == "nt" else f"rm -- {shlex.quote(str(p))}"


def _videos_root(clips, ws_arg, into):
    """Where the new folder goes: --into, else the workspace's videos_root (default: the workspace folder),
    else the legacy profile's videos_root. A clip from outside every workspace, with workspaces registered, asks which."""
    if into:
        return pathlib.Path(into).expanduser().resolve(), workspace_of(into)
    ws = wsp.find(ws_arg) if ws_arg else (core.WORKSPACE or workspace_of(clips[0].parent))
    if not ws and wsp.listing():
        names = ", ".join(w["name"] for w in wsp.listing())
        die(f"which workspace? {clips[0].name} is outside every workspace; pass --workspace <name> ({names})")
    state = ws / ".reel-kit" if ws else HOME
    pr = load(state / "profile.json") if (state / "profile.json").exists() else {}
    vr = pr.get("videos_root")
    if ws:
        return (ws / pathlib.Path(vr).expanduser() if vr else ws).resolve(), ws
    if not vr:
        die(f"no videos_root in {state / 'profile.json'}; set it (talking-head Stage 0), or pass --into <folder> or --workspace")
    return pathlib.Path(vr).expanduser().resolve(), None


def new(clips, slug=None, ws_arg=None, into=None):
    """Make <videos_root>/<YYYYMMDD-slug>/ with the layout, put the clip(s) in raw/ and write reel.json.
    Same volume: rename. Other volume: copy, check size and SHA-256, leave the original and print its delete command."""
    clips = [pathlib.Path(c).expanduser().resolve() for c in clips]
    for c in clips:
        if not c.is_file():
            die(f"no clip at {c}")
    root, ws = _videos_root(clips, ws_arg, into)
    slug = slugify(slug or clips[0].stem)
    folder = root / f"{time.strftime('%Y%m%d')}-{slug}"
    if folder.exists():
        die(f"{folder} exists; pick another --slug (or run the stage from inside that folder to resume)")
    raw = folder / LAYOUT["raw"]
    for k in ("raw", "transcripts", "audio", "cutout", "project", "renders", "review", "final"):
        (folder / LAYOUT[k]).mkdir(parents=True, exist_ok=True)
    rows, deletes = [], []
    for c in clips:
        dst = raw / c.name
        if dst.exists():
            die(f"two clips named {c.name}; rename one first")
        size = c.stat().st_size
        if os.stat(c).st_dev == os.stat(raw).st_dev:
            os.rename(c, dst)
            how, h = "moved", sha256(dst)
        else:
            h = sha256(c)
            shutil.copy2(c, dst)
            if dst.stat().st_size != size or sha256(dst) != h:
                die(f"copy of {c} into {dst} does not match the original (size or SHA-256); the original is untouched")
            how = "copied"
            deletes.append(_rm_cmd(c))
        rows.append({"file": f"{LAYOUT['raw']}/{c.name}", "from": str(c), "size": size, "sha256": h, "how": how})
    reel = {"slug": slug, "folder_layout": 2, "created": _now(), "raw": [r["file"] for r in rows], "ingest": rows,
            "workspace": str(ws) if ws else None, "status": {"stage": "acut", "updated": _now()}}
    pf = (ws / ".reel-kit" if ws else HOME) / "profile.json"
    reel["style"] = (load(pf) if pf.exists() else {}).get("default_style")     # the workspace default (None: the brief makes one)
    dump(folder / "reel.json", reel)
    out = {"folder": str(folder), "workspace": reel["workspace"], "clips": rows}
    if deletes:
        out["originals_kept"] = "copied across volumes and verified; delete the originals yourself when ready"
        out["delete_commands"] = deletes
    return out


def migrate_video(root=None):
    """Record where an old-layout folder keeps its files (storyboard/, project/, transcripts/ at the top) in reel.json
    "paths", so every command finds them. Moves nothing."""
    root = pathlib.Path(root).resolve() if root else find_root() or die("no reel.json here; pass the video folder")
    rj = root / "reel.json"
    if not rj.exists():
        die(f"no reel.json in {root}")
    r = load(rj)
    rec = dict(r.get("paths") or {})
    for k, old in OLD_LAYOUT.items():
        if k not in rec and (root / old).exists() and not (root / LAYOUT[k]).exists():
            rec[k] = old
    r["paths"] = rec
    r["folder_layout"] = 1 if rec else 2
    r.setdefault("slug", re.sub(r"^\d{8}-", "", root.name))
    dump(rj, r)
    return {"folder": str(root), "paths": rec, "note": "nothing moved; new files go to the 2.0 layout" if rec else "already the 2.0 layout"}


def _newest(d, pattern):
    fs = sorted(d.glob(pattern), key=lambda f: f.stat().st_mtime)
    return fs[-1] if fs else None


def _key(platform):
    """Facebook posts the Instagram files; every other platform gets its own name."""
    return "instagram" if platform in ("instagram", "facebook") else platform


def deliver(root=None, platforms=None, video=None):
    """Copy the masters, copy files, SRT and thumbnails into final/<slug>-*. A delivery already in final/ moves to
    final/versions/v<n>/ first (never overwritten); files still current there are copied back. Writes final/README.md."""
    p = paths(root)
    from .style import get
    platforms = platforms or get(p.reel, "platforms") or ["instagram"]
    keys = list(dict.fromkeys(_key(x) for x in platforms))
    p.final.mkdir(parents=True, exist_ok=True)
    prev, version = None, 1
    if (p.final / "README.md").exists():
        p.versions.mkdir(parents=True, exist_ok=True)
        while (p.versions / f"v{version}").exists():
            version += 1
        prev = p.versions / f"v{version}"
        prev.mkdir()
        for f in p.final.iterdir():
            if f != p.versions:
                os.rename(f, prev / f.name)
        version += 1

    def pick(name, *others):
        for c in [p.final / name, *([prev / name] if prev else []), *others]:
            if c and pathlib.Path(c).is_file():
                return pathlib.Path(c)
        return None

    legacy = {"instagram": p.root / "instagram-caption.txt", "youtube": p.root / "youtube.txt"}
    want = []      # (final name, source or None, what it is)
    for k in keys:
        tag = "yt" if k == "youtube" else "ig"
        src = pathlib.Path(video) if video else (_newest(p.renders, f"*_{tag}-master_*.mp4") or _newest(p.renders, "*_ig-master_*.mp4"))
        if not src or not src.is_file():
            die(f"no master in {p.renders} for {k}; run `reelkit render` first or pass --video")
        want.append((f"{p.slug}-{k}.mp4", src, f"{k} video"))
        want.append((f"{p.slug}-{k}.txt", pick(f"{p.slug}-{k}.txt", legacy.get(k)), f"{k} {'title and description' if k == 'youtube' else 'caption'}"))
    cs = p.captions / f"{p.slug}.srt"      # the captions stage's SRT wins: it's the newest
    want.append((f"{p.slug}.srt", cs if cs.is_file() else pick(f"{p.slug}.srt", _newest(p.captions, "*.srt") if p.captions.is_dir() else None), "captions (SRT)"))
    tb = p.work / "thumbnail"      # `reelkit thumbnail make` writes final/ too; its work/ copies are the fallback
    newest_tb = lambda k: _newest(tb, f"{k}_*.jpg") if tb.is_dir() else None
    want.append((f"{p.slug}-cover.jpg", pick(f"{p.slug}-cover.jpg", newest_tb("cover")), "Instagram cover, 1080x1920"))
    if "youtube" in keys:
        want.append((f"{p.slug}-thumb.jpg", pick(f"{p.slug}-thumb.jpg", newest_tb("thumb")), "YouTube thumbnail, 1280x720"))

    rows, missing = [], []
    for name, src, what in want:
        dst = p.final / name
        if not src:
            missing.append(name)
            continue
        if src.resolve() != dst.resolve():
            shutil.copy2(src, dst)
        row = {"file": name, "what": what, "from": os.path.relpath(src, p.root), "size_mb": round(dst.stat().st_size / 1e6, 2)}
        if dst.suffix == ".mp4":
            from .audio import loudness
            pr, lo = probe(dst), loudness(dst)
            row.update(length_s=round(pr["duration"], 2), I=lo["I"], TP=lo["TP"], LRA=lo["LRA"])
        rows.append(row)

    posted = p.reel.get("posted") or {}
    md = [f"# {p.reel.get('title') or p.slug}", "",
          f"Delivery v{version}, {time.strftime('%Y-%m-%d %H:%M')}. Earlier deliveries are in `versions/`." if prev else
          f"Delivery v{version}, {time.strftime('%Y-%m-%d %H:%M')}.", "",
          "| File | What | Length | Loudness | Size |", "|---|---|---|---|---|"]
    for r in rows:
        ln = f"{r['length_s']} s" if "length_s" in r else ""
        lu = f"{r['I']} LUFS, TP {r['TP']} dBTP" if "I" in r else ""
        md.append(f"| {r['file']} | {r['what']} | {ln} | {lu} | {r['size_mb']} MB |")
    md += ["", "## Posted", ""] + [f"- {x}: {posted.get(x) or 'not yet'}" for x in platforms]
    if missing:
        md += ["", "Not delivered (not made yet): " + ", ".join(missing)]
    (p.final / "README.md").write_text("\n".join(md) + "\n")
    return {"final": str(p.final), "version": version, "earlier": str(prev) if prev else None, "files": rows, "missing": missing}
