"""reelkit <command> ... Run from the video folder (the one with reel.json) unless a command takes paths."""
import argparse, json, pathlib, subprocess, sys
from .core import THR, die, dump, probe, sh, video_root


def main(argv=None):
    ap = argparse.ArgumentParser(prog="reelkit", description=__doc__)
    sub = ap.add_subparsers(dest="cmd", required=True)
    a = sub.add_parser("transcribe", help="Whisper + <name>.words.json + <name>.transcript.md")
    a.add_argument("media"); a.add_argument("--name"); a.add_argument("--out", default="transcripts")
    a.add_argument("--pause", type=float, default=0.6); a.add_argument("--force", action="store_true")
    a = sub.add_parser("words", help="words.json + transcript.md from an existing Whisper JSON")
    a.add_argument("json"); a.add_argument("--pause", type=float, default=0.6)
    a = sub.add_parser("paragraphs", help="list paragraphs and retakes; --draft writes a keep_config")
    a.add_argument("words"); a.add_argument("--gap", type=float, default=1.0)
    a.add_argument("--draft", help="write a keep_config.json draft here"); a.add_argument("--input", help="raw clip for the draft")
    a.add_argument("--mode", default="silence", choices=["silence", "paragraph"])
    a.add_argument("--retranscribe", action="store_true", help="whisper each region on its own (needs --input)")
    a = sub.add_parser("acut", help="build the A-cut from work/keep_config.json")
    a.add_argument("config", nargs="?", default="work/keep_config.json"); a.add_argument("--name"); a.add_argument("--no-transcribe", action="store_true")
    a = sub.add_parser("colormatch", help="match a clip's mean exposure/color to a reference clip; before/after PNG in review/")
    a.add_argument("ref"); a.add_argument("clip"); a.add_argument("--out"); a.add_argument("--at", type=float, default=1.0)
    a = sub.add_parser("loud", help="I / LRA / true peak"); a.add_argument("file"); a.add_argument("--ss"); a.add_argument("--to")
    a = sub.add_parser("bands", help="band RMS for tone matching"); a.add_argument("file"); a.add_argument("--ss"); a.add_argument("--to")
    a = sub.add_parser("probe", help="stream durations, size, fps"); a.add_argument("file")
    sub.add_parser("validate", help="check reel.json + scenes.json")
    a = sub.add_parser("picture", help="bake work/picture.mp4 from scenes.json"); a.add_argument("--out")
    a = sub.add_parser("sheet", help="storyboard/contact-sheet.png + storyboard.md"); a.add_argument("--plain", type=int, default=0)
    a = sub.add_parser("build", help="write the HyperFrames project"); a.add_argument("--project", default="project"); a.add_argument("--video")
    a.add_argument("--simple", action="store_true", help="ignore scenes.json: A-roll + title + captions (the plain comparison cut)")
    a = sub.add_parser("render", help="check, render, SFX check, master, QA"); a.add_argument("--project", default="project")
    a.add_argument("--name", required=True, help="<slug>_<theme>[_variant]"); a.add_argument("--sm7b", action="store_true")
    a.add_argument("--target", type=float, default=-14.5); a.add_argument("--skip-check", action="store_true")
    a = sub.add_parser("master", help="Instagram master of a mix"); a.add_argument("mix"); a.add_argument("outbase")
    a.add_argument("--sm7b", action="store_true"); a.add_argument("--target", type=float, default=-14.5)
    a = sub.add_parser("sfxcheck", help="SFX audibility on a raw mix"); a.add_argument("mix"); a.add_argument("--project", default="project")
    a = sub.add_parser("grid", help="frame grid"); a.add_argument("video"); a.add_argument("--out"); a.add_argument("--n", type=int, default=10)
    a = sub.add_parser("qa", help="stream lengths + black last frame"); a.add_argument("video")
    a = sub.add_parser("mattecheck", help="cutout matte over magenta"); a.add_argument("webm"); a.add_argument("--out"); a.add_argument("--line", type=int)
    a = sub.add_parser("titlecheck", help="title placement check (talking-head)"); a.add_argument("args", nargs=argparse.REMAINDER)
    a = sub.add_parser("lint", help="writing rules + length on a copy file"); a.add_argument("file"); a.add_argument("--limit", type=int)
    a = sub.add_parser("sfxadd", help="trim + peak-normalize a downloaded SFX into $REEL_KIT_HOME/sfx/<name>.wav")
    a.add_argument("file"); a.add_argument("name"); a.add_argument("--ss"); a.add_argument("--to")
    a.add_argument("--source", help="where it came from (URL) and its license, logged in sfx/SOURCES.md")
    sub.add_parser("sfxlist", help="every SFX name the build can use, and where it comes from")
    a = sub.add_parser("themepreview", help="PNG of a theme: title, captions, cards, swatches"); a.add_argument("theme")
    a.add_argument("--still", help="an image or video of the creator to draw on"); a.add_argument("--at", type=float, default=1.0); a.add_argument("--out")
    a = sub.add_parser("template", help="save, list or show plate templates in $REEL_KIT_HOME/templates")
    a.add_argument("action", choices=["save", "list", "show", "categories"]); a.add_argument("target", nargs="?", help="plate id (save) or template name (show)")
    a.add_argument("--name"); a.add_argument("--category"); a.add_argument("--description")
    sub.add_parser("state", help="print the state folder, profile, themes and SFX folders in use")
    sub.add_parser("doctor", help="JSON report of tools the kit needs (ffmpeg, Node, Chrome, Whisper...) with install commands")
    a = sub.add_parser("clip", help="copy a text file to the clipboard (macOS, Windows, Linux)"); a.add_argument("file")
    a = sub.add_parser("reveal", help="show a file in the file manager"); a.add_argument("path")
    o = ap.parse_args(argv)
    out = lambda d: print(json.dumps(d, indent=1, ensure_ascii=False))

    if o.cmd == "transcribe":
        from .transcript import transcribe
        transcribe(o.media, o.out, o.name, o.pause, o.force)
    elif o.cmd == "words":
        from .transcript import write
        write(o.json, o.pause)
    elif o.cmd == "paragraphs":
        from .acut import draft
        segs = draft(o.words, o.gap, media=o.input, retranscribe=o.retranscribe)
        if o.draft:
            p = pathlib.Path(o.draft)
            if p.exists():
                die(f"{p} exists; write the draft somewhere new")
            dump(p, {"inputs": [o.input or "raw/<clip>"], "mode": o.mode, "segments": segs,
                     "silence": {"min": 0.6, "db": -40, "keep": 0.6}, "protect": [], "fade_ms": 12})
            print(f"wrote {p}: {len(segs)} segments; check every DROP before building")
    elif o.cmd == "acut":
        from .acut import build
        build(o.config, o.name, not o.no_transcribe)
    elif o.cmd == "colormatch":
        from .acut import colormatch
        colormatch(o.ref, o.clip, o.out, o.at)
    elif o.cmd in ("loud", "bands"):
        from . import audio
        out(getattr(audio, "loudness" if o.cmd == "loud" else "bands")(o.file, o.ss, o.to))
    elif o.cmd == "probe":
        out(probe(o.file))
    elif o.cmd == "qa":
        from .qa import streams
        out(streams(o.video))
    elif o.cmd == "grid":
        from .qa import grid
        p = pathlib.Path(o.video)
        print(grid(p, o.out or p.with_name(p.stem + "_grid.png"), o.n))
    elif o.cmd == "mattecheck":
        from .qa import matte_grid
        p = pathlib.Path(o.webm)
        print(matte_grid(p, o.out or p.with_name(p.stem + "_matte.png"), line=o.line))
    elif o.cmd == "master":
        from .audio import master
        out(master(o.mix, o.outbase, o.target, o.sm7b))
    elif o.cmd == "render":
        from .render import render
        render(pathlib.Path(o.project).resolve() if pathlib.Path(o.project).is_absolute() else video_root() / o.project,
               o.name, o.sm7b, o.target, o.skip_check)
    elif o.cmd == "sfxcheck":
        from .audio import sfx_check
        from .core import load
        pr = video_root() / o.project
        b = load(pr / "build.json")
        out(sfx_check(o.mix, pr / b["video"], [(e["t"], e["name"]) for e in b["sfx"]]))
    elif o.cmd == "titlecheck":
        py = video_root() / "work/.venv/bin/python"
        if not py.exists():
            die('no work/.venv: python3 -m venv work/.venv && work/.venv/bin/pip install "opencv-python-headless<5" numpy fonttools')
        args = list(o.args)
        if "--title-h" not in args:   # size the card from reel.json: the style, text and size the build will use
            from .scenes import Reel
            from . import title as T
            reel = Reel(video_root())
            args += ["--title-h", str(T.height(reel))]
            if T.exits(reel) and "--until" not in args:
                args += ["--until", f"{reel.title_end:.2f}"]
            if T.style(reel) == "intro":
                args += ["--intro"]
            print(f"title: {T.style(reel)}, {T.size(reel)} px, card {T.height(reel)} px tall, shown 0 to {reel.title_end:.2f} s")
            r = subprocess.run([str(py), str(THR / "scripts/title_safe_check.py"), *args], capture_output=True, text=True)
            print(r.stdout, end="")
            if r.returncode:
                die(r.stderr[-800:] or "title check failed")
            d = json.loads(r.stdout)
            if T.style(reel) == "intro" and not d["recommend"] in d["slots"] and not reel.r.get("title_size"):
                # shrink the intro title until it fits the roomier slot
                slot = max(d["slots"], key=lambda k: d["slots"][k]["room"])
                room = d["slots"][slot]["room"]
                for sz in range(T.size(reel) - 4, T.INTRO_MIN - 1, -4):
                    reel.r["title_size"] = sz
                    if T.height(reel) <= room:
                        print(f'fit: set "title_size": {sz}, "title_y": {d["slots"][slot]["top"]} ({slot} slot, card {T.height(reel)} px, room {room} px)')
                        break
                else:
                    print(f"no intro size from {T.INTRO_MIN} px fits ({slot} room {room} px): shorten the title, use pinned, or ask the user before moving the video")
            elif d["recommend"] in d["slots"]:
                print(f'set "title_y": {d["slots"][d["recommend"]]["top"]} ({d["recommend"]} slot)')
            return
        sh([py, THR / "scripts/title_safe_check.py", *args])
    elif o.cmd == "lint":
        from .publish import lint
        out(lint(o.file, o.limit))
    elif o.cmd == "sfxadd":
        from .audio import sfx_add
        out(sfx_add(o.file, o.name, o.ss, o.to, o.source))
    elif o.cmd == "sfxlist":
        from .core import sfx_dirs
        seen = {}
        for d in sfx_dirs():
            for f in sorted(d.glob("*.wav")):
                seen.setdefault(f.stem, str(d))
        out(seen)
    elif o.cmd == "themepreview":
        from .preview import preview
        out(preview(o.theme, o.out, o.still, o.at))
    elif o.cmd == "template":
        from . import templates as tp
        if o.action == "categories":
            out(tp.categories())
        elif o.action == "list":
            out(tp.listing(o.category))
        elif o.action == "show":
            out(tp.get(o.target))
        else:
            if not (o.target and o.name):
                die("template save <plate id> --name <name> [--category <category>]")
            out(tp.save(video_root(), o.target, o.name, o.category, o.description))
    elif o.cmd == "doctor":
        from .doctor import report
        r = report()
        out(r)
        print(r["status"])
    elif o.cmd == "clip":
        from .core import clipboard
        if not clipboard(pathlib.Path(o.file).read_text()):
            die("no clipboard tool found (`reelkit doctor` says what to install); copy the file by hand")
        print(f"copied {o.file}")
    elif o.cmd == "reveal":
        from .core import reveal
        if not reveal(o.path):
            print(pathlib.Path(o.path).resolve())
    elif o.cmd == "state":
        from .core import STATE, profile, sfx_dirs
        out({"state": str(STATE), "profile": profile() or None, "design_system": (profile() or {}).get("design_system"),
             "themes": sorted(p.stem for p in (STATE / "themes").glob("*.json")) + ["clean (bundled)"],
             "templates": sorted(p.stem for p in (STATE / "templates").glob("*.json")),
             "learnings": (STATE / "learnings.md").exists(), "projects": sum(1 for _ in open(STATE / "projects.jsonl")) if (STATE / "projects.jsonl").exists() else 0,
             "sfx_dirs": [str(d) for d in sfx_dirs()]})
    else:
        from .scenes import Reel
        reel = Reel(video_root())
        errs, warns = reel.validate()
        for w in warns:
            print("warn:", w)
        if errs:
            for e in errs:
                print("ERROR:", e)
            die(f"{len(errs)} error(s) in reel.json / scenes.json")
        if o.cmd == "picture":
            from .picture import bake
            bake(reel, o.out)
        elif o.cmd == "sheet":
            from .sheet import build
            build(reel, o.plain)
        elif o.cmd == "build":
            from .build import build
            if o.simple:
                reel.sc, reel.scenes, reel.plates = None, [], []
            build(reel, o.project, o.video and video_root() / o.video)
        else:
            print("ok")


if __name__ == "__main__":
    main()
