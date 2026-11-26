"""Workspaces: any folder with a .reel-kit/ inside (one per client, say). It holds that workspace's profile, styles,
templates, learnings and .env, complete on its own. $REEL_KIT_HOME/workspaces.json lists them."""
import pathlib, shutil, time
from . import core
from .core import HOME, THR, die, dump, load, workspace_of

REG = HOME / "workspaces.json"
SKIP = {"workspaces.json", "projects.jsonl", "previews"}     # never copied into another workspace


def listing():
    return load(REG).get("workspaces", []) if REG.exists() else []


def register(folder):
    folder = pathlib.Path(folder).resolve()
    ws = [w for w in listing() if pathlib.Path(w["path"]) != folder]
    ws.append({"name": folder.name, "path": str(folder), "added": time.strftime("%Y-%m-%d")})
    HOME.mkdir(parents=True, exist_ok=True)
    dump(REG, {"workspaces": ws})


def find(name_or_path):
    """A workspace folder from its registered name or a path (the folder, its .reel-kit/, or any folder inside it)."""
    for w in listing():
        if w["name"] == name_or_path:
            return pathlib.Path(w["path"])
    p = pathlib.Path(name_or_path).expanduser()
    if p.name == ".reel-kit":
        p = p.parent
    ws = workspace_of(p) if p.exists() else None
    if not ws:
        names = ", ".join(w["name"] for w in listing()) or "none registered"
        die(f"no workspace {name_or_path!r} (workspaces: {names}; `reelkit workspace list`)")
    return ws


def _bare(dst):
    """Empty defaults: the example profile (video folders go inside the workspace) and the learnings template."""
    pr = load(THR / "templates/state/profile.example.json")
    pr["videos_root"] = "."
    dump(dst / "profile.json", pr)
    shutil.copy(THR / "templates/state/learnings.md", dst / "learnings.md")


def init(folder, src=None, src_state=None, keep_history=False):
    """Write <folder>/.reel-kit/: empty defaults, or a copy of the workspace `src` (or of the state folder `src_state`).
    Never writes into an existing .reel-kit/."""
    folder = pathlib.Path(folder).expanduser().resolve()
    dst = folder / ".reel-kit"
    if dst.exists():
        die(f"{dst} exists; it is already a workspace (nothing changed)")
    if src:
        src_state = find(src) / ".reel-kit"
    folder.mkdir(parents=True, exist_ok=True)
    if src_state:
        skip = SKIP - ({"projects.jsonl"} if keep_history else set())
        shutil.copytree(src_state, dst, ignore=lambda d, names: [n for n in names if n in skip and pathlib.Path(d) == pathlib.Path(src_state)])
        pf = dst / "profile.json"
        if pf.exists():
            pr = load(pf)
            pr["videos_root"] = "."      # this workspace's videos live in it, not in the source's folder
            dump(pf, pr)
        else:
            _bare(dst)
    else:
        dst.mkdir()
        _bare(dst)
    (dst / ".gitignore").write_text(".env\n")
    env = dst / ".env"
    if not env.exists():
        env.write_text("# API keys for this workspace, one NAME=value per line. Git-ignored.\n")
    register(folder)
    return {"workspace": str(folder), "state": str(dst), "from": str(src_state) if src_state else "bundled defaults",
            "files": sorted(p.name for p in dst.iterdir())}


def migrate_profile(folder=None):
    """Copy the legacy $REEL_KIT_HOME profile (and its styles, templates, learnings, SFX, history) into a first workspace.
    The default folder is the profile's videos_root, so existing video folders are inside it. Nothing is moved or deleted."""
    if not (HOME / "profile.json").exists():
        die(f"no profile in {HOME} to migrate; make a workspace with `reelkit workspace init <folder>`")
    if not folder:
        vr = load(HOME / "profile.json").get("videos_root")
        if not vr:
            die("the profile has no videos_root; pass the workspace folder: reelkit migrate --profile --to <folder>")
        folder = pathlib.Path(vr).expanduser()
    r = init(folder, src_state=HOME, keep_history=True)
    r["note"] = f"{HOME} is unchanged; runs inside {folder} now use {r['state']}"
    return r


def show():
    cur = core.WORKSPACE
    return {"current": str(cur) if cur else None, "state": str(core.STATE),
            "workspaces": [dict(w, exists=(pathlib.Path(w["path"]) / ".reel-kit").is_dir(),
                                current=bool(cur and pathlib.Path(w["path"]) == cur)) for w in listing()]}
