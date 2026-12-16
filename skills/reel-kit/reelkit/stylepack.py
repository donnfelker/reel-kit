"""Style packs: one named style as a .reelstyle.zip another user (or workspace) can import.

    reelkit style export <name> [--out dir] [--author "..."] [--confirm-owned <file>]...
    reelkit style import <file.reelstyle.zip> [--as <name>]

A pack holds the style.json, its theme and fonts (with license files), DESIGN.md, the saved plate templates, the
user-added SFX with their sources (and the cue map folded into the style's sfx_roles), the thumbnail style, a custom
voice EQ preset, the music file, and manifest.json (name, author, schema, kit version, sha256 per file, the
themepreview hash). Never in a pack: learnings, the profile, publish settings, keys or .env, projects.jsonl.

Files the user added go in only with a shareable license (SFX and music: CC0, Pixabay or Mixkit named in the source;
fonts: an OFL or Apache license file next to the font), or after the user confirms they own the file or have the
right to share it (--confirm-owned, or y at the prompt on a terminal); that is recorded as license "owned" + date.
Anything else is left out and listed in the manifest's "left_out".
"""
import hashlib, io, json, pathlib, re, shutil, sys, tempfile, time, zipfile
from . import core
from .core import die, dump, load

SCHEMA = "1.0"
OPEN_SOUND = ("cc0", "pixabay", "mixkit")
SECRET_KEY = re.compile(r"key|token|secret|password", re.I)
SUFFIX = ".reelstyle.zip"


def _sha(b):
    return hashlib.sha256(b).hexdigest()


def _kit_version():
    try:
        return load(core.KIT.parent.parent / ".claude-plugin/plugin.json").get("version")
    except Exception:
        return None


def _expand(s):
    from os.path import expanduser
    return pathlib.Path(expanduser(str(s).replace("$SKILL", str(core.THR)).replace("$STATE", str(core.STATE))))


def _strip_secrets(x):
    if isinstance(x, dict):
        return {k: _strip_secrets(v) for k, v in x.items() if not SECRET_KEY.search(k)}
    if isinstance(x, list):
        return [_strip_secrets(v) for v in x]
    return x


def _theme_file(name):
    for d in (core.STATE / "themes", core.THR / "themes"):
        if (d / f"{name}.json").exists():
            return d / f"{name}.json"
    return None


def theme_digest(t, font_file=None):
    """sha256 of what a theme draws: colors, weights, case, layout and the bytes of each font (not names or paths).
    The fallback check when a themepreview PNG can't be compared (no Chrome, or another Chrome build)."""
    font_file = font_file or (lambda f: _expand(f["file"]))
    body = {k: t.get(k) for k in ("colors", "display_weight", "caption_case", "layout")}
    body["fonts"] = []
    for f in t.get("fonts", []):
        p = font_file(f)
        body["fonts"].append([f.get("family"), f.get("weight"), _sha(p.read_bytes()) if p and p.is_file() else None])
    return _sha(json.dumps(body, sort_keys=True).encode())


def _preview_hash(theme):
    """sha256 of `reelkit themepreview <theme>`, or None when it can't render (no Chrome)."""
    from .preview import preview
    out = pathlib.Path(tempfile.mkdtemp(prefix="reelkit-pack-")) / "p.png"
    try:
        preview(theme, out)
        return _sha(out.read_bytes())
    except BaseException:      # die() raises SystemExit
        return None


def _font_license(font):
    """("OFL" | "Apache" | None, the license file) from a license file next to the font."""
    fam = re.split(r"[-_ \[]", font.stem)[0].lower()     # Inter-Bold.ttf -> inter; its own OFL-Inter.txt first
    for f in sorted(font.parent.iterdir(), key=lambda f: (fam not in f.name.lower(), f.name)):
        if f.is_file() and re.match(r"(ofl|license|copying)", f.name, re.I):
            txt = f.read_text(errors="ignore")[:4000]
            if "Open Font License" in txt:
                return "OFL", f
            if "Apache License" in txt:
                return "Apache", f
    return None, None


# ---------- export ----------

class _Pack:
    def __init__(self, owned):
        self.files, self.data, self.left_out = {}, {}, []
        self.owned = {str(pathlib.Path(o).expanduser().resolve()) for o in owned} | {pathlib.Path(o).name for o in owned}

    def add(self, arc, data, **meta):
        if isinstance(data, (dict, list)):
            data = (json.dumps(data, indent=1, ensure_ascii=False) + "\n").encode()
        self.data[arc] = data
        self.files[arc] = {"sha256": _sha(data), **{k: v for k, v in meta.items() if v is not None}}

    def ask_owned(self, src, what):
        """True when the user confirms they own src or may share it (flag, or y/n on a terminal)."""
        if str(src.resolve()) in self.owned or src.name in self.owned:
            return True
        if sys.stdin.isatty():
            a = input(f"{what} {src} has no shareable license on record. Do you own it or have the right to share it? [y/N] ")
            return a.strip().lower() in ("y", "yes")
        return False

    def user_file(self, arc, src, license_text, what):
        """Add a user file when its license is open or the user confirms ownership; else list it as left out."""
        if license_text and any(w in license_text.lower() for w in OPEN_SOUND):
            self.add(arc, src.read_bytes(), license=license_text, source=license_text)
            return True
        if self.ask_owned(src, what):
            self.add(arc, src.read_bytes(), license="owned", confirmed=time.strftime("%Y-%m-%d"), source=license_text)
            return True
        self.left_out.append({"file": str(src), "what": what, "license": license_text or "unknown",
                              "fix": f"re-export with --confirm-owned {src.name} if you own it or may share it"})
        return False


def export(name, out=None, author=None, owned=()):
    from . import style as S, sfx as X
    sf = S._file(name)
    if not sf.exists():
        die(f"no style {name!r}; `reelkit style list`")
    pk = _Pack(owned)
    st = _strip_secrets(load(sf))

    # theme + fonts
    tname = st.get("theme") or "clean"
    tf = _theme_file(tname)
    if not tf:
        die(f"style {name} uses theme {tname!r}, which isn't in {core.STATE / 'themes'} or the bundled themes")
    theme_info = {"name": tname, "bundled": tf.parent == core.THR / "themes"}
    t = load(tf)
    srcs = {}                                             # packed font path -> the source file, for the check below
    if not theme_info["bundled"]:
        t2 = json.loads(json.dumps(t))
        for f in t2.get("fonts", []):
            if "$SKILL" in f["file"]:
                continue                                  # a bundled font ships with the plugin
            src = _expand(f["file"])
            if not src.is_file():
                die(f"theme {tname}: font {src} is missing")
            lic, lf = _font_license(src)
            if lic:
                pk.add(f"theme/fonts/{src.name}", src.read_bytes(), license=lic)
                pk.add(f"theme/fonts/{lf.name}", lf.read_bytes(), license=lic)
            elif pk.ask_owned(src, "font"):
                pk.add(f"theme/fonts/{src.name}", src.read_bytes(), license="owned", confirmed=time.strftime("%Y-%m-%d"))
            else:
                fb = {"Mono": "RobotoMono.ttf", "Body": "Inter.ttf"}.get(f.get("family"), "Montserrat.ttf")
                pk.left_out.append({"file": str(src), "what": "font", "license": "no OFL or Apache license file found",
                                    "fix": f"the pack uses the bundled {fb} instead; re-export with --confirm-owned {src.name} if the font license allows sharing"})
                f["file"] = f"$SKILL/assets/fonts/{fb}"
                f["weight"] = "100 900" if fb != "RobotoMono.ttf" else "100 700"
                continue
            f["file"] = f"$STATE/themes/{tname}-fonts/{src.name}"
            srcs[f["file"]] = src
        pk.add(f"theme/{tname}.json", t2)
        t = t2
    # the check values are taken from the theme as packed (a left-out font is already swapped for the bundled one)
    theme_info["digest"] = theme_digest(t, lambda f: srcs.get(f["file"]) or _expand(f["file"]))
    tmp = pathlib.Path(tempfile.mkdtemp(prefix="reelkit-pack-")) / f"{tname}.json"
    dump(tmp, {**t, "fonts": [{**f, "file": str(srcs.get(f["file"]) or _expand(f["file"]))} for f in t.get("fonts", [])]})
    theme_info["preview_sha256"] = _preview_hash(str(tmp))

    # DESIGN.md: the style's own, else the workspace design system's
    for d in (sf.parent / "DESIGN.md", core.STATE / "design-system/DESIGN.md"):
        if d.is_file():
            pk.add("DESIGN.md", d.read_bytes())
            break

    # plate templates (a style doesn't name the ones it uses, so every saved template goes in)
    for f in sorted((core.STATE / "templates").glob("*.json")):
        pk.add(f"templates/{f.name}", f.read_bytes())

    # SFX: every user-added sound, and the user library's cue map folded into the style's sfx_roles
    ulib_f = core.STATE / "sfx/library.json"
    ulib = load(ulib_f) if ulib_f.exists() else {"cues": {}, "sounds": {}}
    roles = dict(st.get("sfx_roles") or {})
    for cue, v in (ulib.get("cues") or {}).items():
        if v and cue not in roles:
            roles[cue] = v
    wanted = set(ulib.get("sounds") or {})
    for v in roles.values():
        wanted |= set(v if isinstance(v, list) else [v])
    bundled = set(load(core.SFX_DIR / "library.json")["sounds"])
    sounds = {}
    for n in sorted(wanted - bundled):
        src = next((d / f"{n}.wav" for d in core.sfx_dirs()[:-1] if (d / f"{n}.wav").exists()), None)
        if not src:
            pk.left_out.append({"file": f"{n}.wav", "what": "sfx", "license": "-", "fix": "not found in the SFX folders"})
            continue
        meta = (ulib.get("sounds") or {}).get(n) or {}
        if pk.user_file(f"sfx/{n}.wav", src, meta.get("license"), "sfx"):
            sounds[n] = meta
    if roles:
        st["sfx_roles"] = {c: v for c, v in roles.items()
                           if all(x in bundled or x in sounds for x in (v if isinstance(v, list) else [v]))}
    if sounds:
        pk.add("sfx/library.json", {"sounds": sounds})

    # thumbnail style
    th = st.get("thumbnail")
    if isinstance(th, str) and th.startswith("reference:"):
        f = core.STATE / "thumbnails" / f"{th.split(':', 1)[1]}.json"
        if f.is_file():
            pk.add(f"thumbnails/{f.name}", _strip_secrets(load(f)))

    # a motion graphics library is code, so it isn't packed: the pack falls back to the ready-made set and says so
    lib = st.pop("motion_library", None)
    if lib and lib != "builtin":
        from .motion import lib_path
        pk.left_out.append({"file": str(lib_path(lib)), "what": "motion graphics library", "license": "-",
                            "fix": f"send that folder too; they put it in motion/ in their state folder and run `reelkit motion use {pathlib.Path(lib).name}`"})

    # voice preset (a custom $STATE/eq/<name>.txt)
    pre = (st.get("audio") or {}).get("preset")
    if pre and (core.STATE / "eq" / f"{pre}.txt").is_file():
        pk.add(f"eq/{pre}.txt", (core.STATE / "eq" / f"{pre}.txt").read_bytes())

    # music
    if st.get("music"):
        m = pathlib.Path(str(st["music"])).expanduser()
        if m.is_file() and pk.user_file(f"music/{m.name}", m, st.get("music_source"), "music"):
            st["music"] = f"music/{m.name}"
        else:
            st["music"] = False

    st["confirmed"] = False
    pk.add("style.json", st)
    manifest = {"name": name, "author": author, "schema": SCHEMA, "kit_version": _kit_version(),
                "created": time.strftime("%Y-%m-%d"), "theme": theme_info, "files": pk.files, "left_out": pk.left_out}
    out = pathlib.Path(out or ".").expanduser()
    out.mkdir(parents=True, exist_ok=True)
    zf = out / f"{name}{SUFFIX}"
    with zipfile.ZipFile(zf, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("manifest.json", json.dumps(manifest, indent=1, ensure_ascii=False) + "\n")
        for arc, data in pk.data.items():
            z.writestr(arc, data)
    return {"pack": str(zf), "files": len(pk.files), "theme": tname, "preview_sha256": theme_info["preview_sha256"],
            "left_out": pk.left_out}


# ---------- import ----------

def _safe(n):
    """A zip member name that stays inside the folder: relative, no .., no drive letter, no backslash."""
    p = pathlib.PurePosixPath(n)
    return bool(n) and "\\" not in n and ":" not in n and not p.is_absolute() and ".." not in p.parts


def _free(d, stem, ext, data):
    """A file name in d for data: stem itself when free or already holding the same bytes, else stem-2, stem-3..."""
    n, i = stem, 1
    while (d / f"{n}{ext}").exists() and (d / f"{n}{ext}").read_bytes() != data:
        i += 1
        n = f"{stem}-{i}"
    return n


def _upgrade(manifest, files):
    """Bring an older-schema pack up to SCHEMA. Nothing has changed since 1.0, so nothing to do yet."""
    return files


def import_(file, as_name=None):
    from . import style as S
    zf = pathlib.Path(file).expanduser()
    if not zf.is_file():
        die(f"no file {zf}")
    with zipfile.ZipFile(zf) as z:
        for i in z.infolist():
            if not _safe(i.filename) or (i.external_attr >> 16) & 0o170000 == 0o120000:
                die(f"refused: {zf.name} has an unsafe path {i.filename!r} (absolute, .., drive or symlink); nothing was installed")
        if "manifest.json" not in z.namelist():
            die(f"{zf.name} has no manifest.json; not a style pack")
        m = json.loads(z.read("manifest.json"))
        have, mine = int(str(m.get("schema", "0")).split(".")[0]), int(SCHEMA.split(".")[0])
        if have > mine:
            die(f"{zf.name} is style pack schema {m['schema']} (kit {m.get('kit_version')}); this kit reads {SCHEMA}. "
                "Update the plugin (`claude plugin update reel-kit`) and import again")
        extra = set(z.namelist()) - set(m["files"]) - {"manifest.json"}
        if extra:
            die(f"refused: files not in the manifest: {', '.join(sorted(extra))}")
        files = {}
        for arc, meta in m["files"].items():
            data = z.read(arc)
            if _sha(data) != meta["sha256"]:
                die(f"refused: {arc} doesn't match its sha256 in the manifest (the pack was changed or damaged)")
            files[arc] = data
    if have < mine:
        files = _upgrade(m, files)

    st = json.loads(files["style.json"])
    name = as_name or m["name"]
    for n in (name, (m.get("theme") or {}).get("name") or "clean"):
        if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]*", str(n)) or ".." in str(n):
            die(f"refused: {n!r} isn't a plain name (letters, digits, - _ .)")
    if S._file(name).exists():
        if as_name:
            die(f"style {name!r} exists; pick another --as name (styles are never overwritten)")
        i = 2
        while S._file(f"{name}-{i}").exists():
            i += 1
        name = f"{name}-{i}"
    report = {"style": name, "installed": [], "reused": [], "renamed": {}}
    state = core.STATE

    def put(d, stem, ext, data, kind):
        d.mkdir(parents=True, exist_ok=True)
        n = _free(d, stem, ext, data)
        f = d / f"{n}{ext}"
        (report["reused"] if f.exists() else report["installed"]).append(str(f))
        if not f.exists():
            f.write_bytes(data)
        if n != stem:
            report["renamed"][f"{kind} {stem}"] = n
        return n

    # theme + fonts (a different theme of the same name gets a new name; fonts go in <theme>-fonts/)
    ti = m.get("theme") or {}
    tname = ti.get("name") or st.get("theme") or "clean"
    if f"theme/{tname}.json" in files:
        t = json.loads(files[f"theme/{tname}.json"])
        fonts_in = {pathlib.PurePosixPath(a).name: b for a, b in files.items() if a.startswith("theme/fonts/")}
        new, i = tname, 1        # the first of bold, bold-2, bold-3... that is free or already draws the same
        while (state / "themes" / f"{new}.json").exists() and theme_digest(load(state / "themes" / f"{new}.json")) != ti.get("digest"):
            i += 1
            new = f"{tname}-{i}"
        if (state / "themes" / f"{new}.json").exists():
            report["reused"].append(str(state / "themes" / f"{new}.json"))
            if new != tname:
                report["renamed"][f"theme {tname}"] = new
        else:
            fd = state / "themes" / f"{new}-fonts"
            fd.mkdir(parents=True, exist_ok=True)
            for fn, b in fonts_in.items():
                (fd / fn).write_bytes(b)
            for f in t.get("fonts", []):
                if f["file"].startswith("$STATE/themes/"):
                    f["file"] = f"$STATE/themes/{new}-fonts/{pathlib.PurePosixPath(f['file']).name}"
            t["name"] = new
            dump(state / "themes" / f"{new}.json", t)
            report["installed"].append(str(state / "themes" / f"{new}.json"))
            if new != tname:
                report["renamed"][f"theme {tname}"] = new
        st["theme"] = new
        tname = new

    for arc, data in files.items():
        p = pathlib.PurePosixPath(arc)
        if arc.startswith("templates/"):
            put(state / "templates", p.stem, ".json", data, "template")
        elif arc.startswith("thumbnails/"):
            n = put(state / "thumbnails", p.stem, ".json", data, "thumbnail")
            st["thumbnail"] = f"reference:{n}"
        elif arc.startswith("eq/"):
            n = put(state / "eq", p.stem, ".txt", data, "eq")
            st.setdefault("audio", {})["preset"] = n
        elif arc.startswith("music/"):
            n = put(state / "music", p.stem, p.suffix, data, "music")
            st["music"] = str(state / "music" / f"{n}{p.suffix}")

    # SFX: wavs into $STATE/sfx, their library entries merged, renamed sounds swapped in sfx_roles
    sounds = json.loads(files["sfx/library.json"])["sounds"] if "sfx/library.json" in files else {}
    rn = {}
    for arc, data in files.items():
        if arc.startswith("sfx/") and arc.endswith(".wav"):
            stem = pathlib.PurePosixPath(arc).stem
            rn[stem] = put(state / "sfx", stem, ".wav", data, "sfx")
    if sounds:
        lf = state / "sfx/library.json"
        lib = load(lf) if lf.exists() else {"cues": {}, "sounds": {}}
        for k, v in sounds.items():
            lib.setdefault("sounds", {}).setdefault(rn.get(k, k), {**v, "license": m["files"].get(f"sfx/{k}.wav", {}).get("license", v.get("license"))})
        dump(lf, lib)
    if st.get("sfx_roles"):
        st["sfx_roles"] = {c: ([rn.get(x, x) for x in v] if isinstance(v, list) else rn.get(v, v)) for c, v in st["sfx_roles"].items()}

    sd = S._file(name).parent
    sd.mkdir(parents=True, exist_ok=True)
    if "DESIGN.md" in files:
        (sd / "DESIGN.md").write_bytes(files["DESIGN.md"])
    st["confirmed"] = False
    st["imported"] = {"from": zf.name, "author": m.get("author"), "kit_version": m.get("kit_version"), "date": time.strftime("%Y-%m-%d")}
    dump(S._file(name), st)
    report["installed"].append(str(S._file(name)))

    # check: the theme draws the same as at export
    report["check"] = check(tname, ti)
    report["left_out_at_export"] = m.get("left_out") or []
    report["next"] = f"`reelkit themepreview {tname}` to look at it, then `reelkit style confirm {name}` and `reelkit style default {name}`"
    return report


def check(tname, ti):
    """themepreview PNG hash against the manifest; when it can't render or the PNG differs, the theme digest decides
    (PNG bytes can differ across Chrome builds and OSes even when the theme is the same)."""
    tf = _theme_file(tname)
    digest = theme_digest(load(tf)) if tf else None
    got = _preview_hash(tname)
    want = ti.get("preview_sha256")
    if got and want and got == want:
        return {"pass": True, "by": "themepreview sha256", "sha256": got}
    ok = digest == ti.get("digest")
    why = "no Chrome to render" if not got else ("no preview hash in the manifest" if not want else "the PNG differs (another Chrome build or OS)")
    return {"pass": ok, "by": "theme digest (colors, weights, layout, font bytes)", "note": why,
            "preview_sha256": got, "manifest_preview_sha256": want}
