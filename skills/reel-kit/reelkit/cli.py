"""reelkit <command> ... Run from the video folder (the one with reel.json) unless a command takes paths."""
import argparse, json, pathlib, subprocess, sys
from .core import THR, die, dump, probe, sh, video_root


def _parse(argv=None):
    ap = argparse.ArgumentParser(prog="reelkit", description=__doc__)
    sub = ap.add_subparsers(dest="cmd", required=True)
    a = sub.add_parser("new", help="make the video folder (YYYYMMDD-slug) under videos_root, put the clip(s) in raw/, write reel.json")
    a.add_argument("clips", nargs="+"); a.add_argument("--slug"); a.add_argument("--workspace", help="workspace name or folder")
    a.add_argument("--into", help="parent folder for the video folder (default: the profile's videos_root)")
    a = sub.add_parser("deliver", help="final/<slug>-* from the latest masters, copy, SRT and thumbnails; an earlier delivery moves to final/versions/v<n>/")
    a.add_argument("--platforms", help="comma list (default: profile platforms)"); a.add_argument("--video", help="master to deliver (default: newest in work/renders)")
    a = sub.add_parser("workspace", help="init <folder> [--from <workspace>], or list")
    a.add_argument("action", choices=["init", "list"]); a.add_argument("folder", nargs="?"); a.add_argument("--from", dest="src")
    a = sub.add_parser("migrate", help="old video folder: record its paths in reel.json; --profile: copy the $REEL_KIT_HOME profile into a first workspace")
    a.add_argument("folder", nargs="?", help="video folder (default: this one)"); a.add_argument("--profile", action="store_true")
    a.add_argument("--to", help="with --profile: the workspace folder (default: the profile's videos_root)")
    a = sub.add_parser("transcribe", help="Whisper + <name>.words.json + <name>.transcript.md")
    a.add_argument("media"); a.add_argument("--name"); a.add_argument("--out", help="default: work/transcripts of the video folder")
    a.add_argument("--pause", type=float, default=0.6); a.add_argument("--force", action="store_true")
    a = sub.add_parser("words", help="words.json + transcript.md from an existing Whisper JSON")
    a.add_argument("json"); a.add_argument("--pause", type=float, default=0.6)
    a = sub.add_parser("paragraphs", help="list paragraphs and retakes; --draft writes a keep_config")
    a.add_argument("words"); a.add_argument("--gap", type=float, default=1.0)
    a.add_argument("--draft", help="write a keep_config.json draft here"); a.add_argument("--input", help="raw clip for the draft")
    a.add_argument("--mode", default="silence", choices=["silence", "paragraph"])
    a.add_argument("--retranscribe", action="store_true", help="whisper each region on its own (needs --input)")
    a.add_argument("--cues", help='spoken phrases that end a bad take, comma separated (default: the style\'s cut_cues; "" for none)')
    a = sub.add_parser("acut", help="build the A-cut from work/keep_config.json")
    a.add_argument("config", nargs="?", default="work/keep_config.json"); a.add_argument("--name"); a.add_argument("--no-transcribe", action="store_true")
    a = sub.add_parser("colormatch", help="match a clip's mean exposure/color to a reference clip; before/after PNG in review/")
    a.add_argument("ref"); a.add_argument("clip"); a.add_argument("--out"); a.add_argument("--at", type=float, default=1.0)
    a = sub.add_parser("loud", help="I / LRA / true peak"); a.add_argument("file"); a.add_argument("--ss"); a.add_argument("--to")
    a = sub.add_parser("bands", help="band RMS for tone matching"); a.add_argument("file"); a.add_argument("--ss"); a.add_argument("--to")
    a = sub.add_parser("probe", help="stream durations, size, fps"); a.add_argument("file")
    sub.add_parser("validate", help="check reel.json + scenes.json")
    a = sub.add_parser("verify", help="a stage's checks into review/checks-<stage>.json; exits 1 on a failed check")
    a.add_argument("stage", choices=["ingest", "acut", "captions", "audio", "storyboard", "build", "master", "render", "thumbnail", "deliver"])
    a.add_argument("--checks", choices=["full", "essential", "off"], help="default: reel.json checks, else the profile's, else full")
    a.add_argument("--file", help="the file (or project folder for build) to check instead of the default")
    a = sub.add_parser("picture", help="bake work/picture.mp4 from scenes.json"); a.add_argument("--out")
    a = sub.add_parser("thumbnail", help="candidates: 3 cover frames into review/thumbnail-candidates.png; make: final/<slug>-cover.jpg (+ -thumb.jpg for YouTube)")
    a.add_argument("action", choices=["candidates", "make"]); a.add_argument("--frame", type=float, help="make: the frame time in seconds")
    a.add_argument("--text", help="make: the cover text (default reel.json thumbnail_text, else title)")
    a.add_argument("--style", help="make: a saved $STATE/thumbnails/<name>.json (default: the thumbnail option)")
    a.add_argument("--source", help="video to take frames from (default: the A-cut, else the newest render)")
    a = sub.add_parser("captions", help="work/captions/captions.json + <slug>.srt from the A-cut words and the caption settings")
    a.add_argument("--preview", action="store_true", help="also review/captions-<style>.png: three frames per style on this footage")
    a = sub.add_parser("graphics", help="review/graphics.png: each plate alone, entrance to exit, to see before saving templates"); a.add_argument("--only", help="plate ids, comma separated")
    a = sub.add_parser("sheet", help="review/contact-sheet.png + review/storyboard.md"); a.add_argument("--plain", type=int, default=0)
    a.add_argument("--no-zones", action="store_true", help="leave the safe-zone overlay off the frames")
    a = sub.add_parser("build", help="write the HyperFrames project (default work/project)"); a.add_argument("--project"); a.add_argument("--video")
    a.add_argument("--simple", action="store_true", help="ignore scenes.json: A-roll + title + captions (the plain comparison cut)")
    a = sub.add_parser("render", help="check, render the picture, mix the stems, SFX check, a master per platform, QA into work/renders")
    a.add_argument("--project"); a.add_argument("--name", required=True, help="<slug>_<theme>[_variant]"); a.add_argument("--skip-check", action="store_true")
    a.add_argument("--picture", help="reuse an earlier work/renders/picture_<ts>.mp4: remix and remaster only (new SFX level, music or voice)")
    a.add_argument("--sm7b", action="store_true", help=argparse.SUPPRESS); a.add_argument("--target", type=float, help=argparse.SUPPRESS)
    a = sub.add_parser("master", help="master a mix: fixed gain to the target, true-peak limiter, 24-bit WAV + 320k AAC MP4")
    a.add_argument("mix"); a.add_argument("outbase"); a.add_argument("--video", help="video to put the audio on (default: the mix's own)")
    a.add_argument("--target", type=float, help="LUFS (default: audio.master_lufs, -14)"); a.add_argument("--tp", type=float, help="dBTP ceiling (default -1.0)")
    a.add_argument("--sm7b", action="store_true", help=argparse.SUPPRESS)
    a = sub.add_parser("voice", help="the voice chain on the A-cut audio: work/audio/voice.wav (provider and preset from the profile audio settings)")
    a.add_argument("--provider", choices=["local", "auphonic", "none"]); a.add_argument("--preset", help="natural, broadcast (sm7b works too), or $STATE/eq/<name>")
    a.add_argument("--preview", action="store_true", help="review/voice-preview.wav: 10 s as recorded, natural, broadcast (for Stop 1)")
    a = sub.add_parser("sfx", help="list the reel's SFX (time, sound, why, kept or dropped by the budget); --write puts the automatic ones in scenes.json")
    a.add_argument("--write", action="store_true")
    a = sub.add_parser("sfxcheck", help="SFX audible and under the voice by its margin, on the summed mix"); a.add_argument("mix"); a.add_argument("--project")
    a = sub.add_parser("grid", help="frame grid"); a.add_argument("video"); a.add_argument("--out"); a.add_argument("--n", type=int, default=10)
    a.add_argument("--no-zones", action="store_true", help="leave the safe-zone overlay off")
    a = sub.add_parser("qa", help="stream lengths + black last frame"); a.add_argument("video")
    a = sub.add_parser("mattecheck", help="cutout matte over magenta"); a.add_argument("webm"); a.add_argument("--out"); a.add_argument("--line", type=int)
    a = sub.add_parser("titlecheck", help="title placement check (talking-head)"); a.add_argument("args", nargs=argparse.REMAINDER)
    a = sub.add_parser("lint", help="writing rules + length on a copy file"); a.add_argument("file"); a.add_argument("--limit", type=int)
    a = sub.add_parser("sfxadd", help="trim + peak-normalize a downloaded SFX into $REEL_KIT_HOME/sfx/<name>.wav")
    a.add_argument("file"); a.add_argument("name"); a.add_argument("--ss"); a.add_argument("--to")
    a.add_argument("--source", help="where it came from (URL) and its license, logged in sfx/SOURCES.md")
    a.add_argument("--role", choices=["transition", "pop", "impact", "riser", "ding", "typing", "ambience"], help="its role in the SFX library")
    a.add_argument("--trim", type=float, default=0.0, help="dB on top of sfx_level (harsh sounds: -2 to -6)")
    sub.add_parser("sfxlist", help="every SFX name the build can use, and where it comes from")
    a = sub.add_parser("themepreview", help="PNG of a theme: title, captions, cards, swatches"); a.add_argument("theme")
    a.add_argument("--still", help="an image or video of the creator to draw on"); a.add_argument("--at", type=float, default=1.0); a.add_argument("--out")
    a = sub.add_parser("template", help="plate templates in the state folder: save <plate id>, add <draft.json>, list, show <name>, categories, coverage, gallery [--drafts <folder>]")
    a.add_argument("action", choices=["save", "add", "list", "show", "categories", "coverage", "gallery"])
    a.add_argument("target", nargs="?", help="plate id (save), draft file (add) or template name (show)")
    a.add_argument("--name"); a.add_argument("--category"); a.add_argument("--description")
    a.add_argument("--drafts", help="gallery: a folder of draft templates to show beside the saved ones")
    a = sub.add_parser("motion", help="the motion graphics in use (the user's library, else the ready-made set): list (when to use each), show <graphic> (fields and an example plate), gallery (all of them in this reel's look); "
                       "making a library (reel-motion-library): new <name>, frames <video>, compare <graphic>, check, page, save <draft> --name <name>, use <name>")
    a.add_argument("action", choices=["list", "show", "gallery", "new", "frames", "compare", "check", "page", "save", "use"])
    a.add_argument("target", nargs="?", help="a graphic (show, compare), a library (new, save, use) or a video (frames)")
    a.add_argument("--group", help="list: one group, like Charts or Numbers"); a.add_argument("--category")
    a.add_argument("--library", help="a library in the state folder's motion/, a folder, or builtin (default: the one the reel uses)")
    a.add_argument("--only", help="check, page: graphic names, comma separated"); a.add_argument("--theme", help="new, check, page, save: a theme name (default: the library's)")
    a.add_argument("--from", dest="start", type=float, help="frames: the second the graphic starts"); a.add_argument("--to", dest="end", type=float, help="frames: the second it ends")
    a.add_argument("--crop", help="frames: w:h:x:y, the part of the video to keep, in its own pixels"); a.add_argument("--n", type=int, help="how many frames (frames 12, compare 6)")
    a.add_argument("--looks", help="page: an options JSON (fonts, palettes, backgrounds): a tile per look instead of per graphic")
    a.add_argument("--still", help="page: a clip or image to blur behind the graphics"); a.add_argument("--at", type=float, default=1.0, help="page: the second of --still to use")
    a.add_argument("--title", help="page: its heading"); a.add_argument("--no-reference", action="store_true", help="page: leave the reference clips out (for a page that gets published)")
    a.add_argument("--out", help="frames, page: the folder to write to"); a.add_argument("--reference", help="new: the reference link or file, kept in library.json")
    a.add_argument("--name", help="save: the final name (the style and the font pairing)"); a.add_argument("--fonts", help='save: the font pairing, like "Syne + Inter"')
    a.add_argument("--background", help="save: the usual background, or none"); a.add_argument("--style", help="use: the style to set it on (default: the default style, else the profile)")
    a = sub.add_parser("themeexplore", help="a page to try palettes, font pairings and card styles on your own frame; --pick writes the chosen theme")
    a.add_argument("options", help="options JSON: palettes, fonts, cards, caption_case"); a.add_argument("--still"); a.add_argument("--at", type=float, default=1.0)
    a.add_argument("--out", help="folder for the page (default: the state folder's previews/explore)")
    a.add_argument("--pick", help='the line the page copies: "palette=<n> fonts=<n> card=<n> case=<n>"'); a.add_argument("--name", help="with --pick: the theme name"); a.add_argument("--about")
    sub.add_parser("timings", help="seconds per stage for this reel (work/timings.jsonl), the slowest stage, the total against the reel's length")
    sub.add_parser("state", help="print the state folder, profile, themes and SFX folders in use")
    a = sub.add_parser("style", help="named styles in $STATE/styles/<name>/style.json: list, show [name], new <name> [--from <name>], confirm <name>, default <name>, export <name> [--out dir], import <file> [--as name]")
    a.add_argument("action", choices=["list", "show", "new", "confirm", "default", "export", "import"]); a.add_argument("name", nargs="?", help="style name (import: the .reelstyle.zip)"); a.add_argument("--from", dest="src")
    a.add_argument("--out", help="export: folder for <name>.reelstyle.zip (default .)"); a.add_argument("--author", help="export: author in the manifest")
    a.add_argument("--confirm-owned", dest="owned", action="append", default=[], metavar="FILE", help="export: you own FILE or may share it (repeat per file)")
    a.add_argument("--as", dest="as_name", help="import: install under this name")
    a = sub.add_parser("stops", help="which stops ask the user (profile stops); --set fast, unattended, default or a comma list of acut,storyboard,render")
    a.add_argument("--set", dest="spec")
    a = sub.add_parser("reference", help="measure a reel to match (URL or file): work/reference/<name>/reference.json + review/reference-<name>-<n>.png; --compare <name>: beside your footage")
    a.add_argument("src", nargs="?"); a.add_argument("--name"); a.add_argument("--out", help="folder to write to (outside a video folder; default ./reference-<name>)")
    a.add_argument("--cookies-from-browser", dest="cookies"); a.add_argument("--lang"); a.add_argument("--compare", metavar="NAME")
    a.add_argument("--flow", metavar="REF", help="save a filled timeline.json to a style: --flow <ref> --style <name>"); a.add_argument("--style")
    a = sub.add_parser("termshot", help="a text file drawn as a terminal window PNG ($ prompt, ! red, + green, ~ dim, * accent lines)")
    a.add_argument("src"); a.add_argument("--out", required=True); a.add_argument("--title", default="ubuntu@vps: ~")
    a.add_argument("--prompt", default="ubuntu@vps:~"); a.add_argument("--width", type=int, default=1200)
    sub.add_parser("doctor", help="JSON report of tools the kit needs (ffmpeg, Node, Chrome, Whisper...) with install commands")
    a = sub.add_parser("clip", help="copy a text file to the clipboard (macOS, Windows, Linux)"); a.add_argument("file")
    a = sub.add_parser("reveal", help="show a file in the file manager"); a.add_argument("path")
    return ap.parse_args(argv)


def paths_reel(root):
    """reel.json of the video folder at root as a dict ({} outside one), for style lookups."""
    from .core import load
    return load(root / "reel.json") if root else {}


def main(argv=None):
    o = _parse(argv)
    from . import timings
    with timings.record(o.cmd, o.stage if o.cmd == "verify" else None):
        _dispatch(o)


def _dispatch(o):
    out = lambda d: print(json.dumps(d, indent=1, ensure_ascii=False))

    if o.cmd == "new":
        from .ingest import new
        out(new(o.clips, o.slug, o.workspace, o.into))
    elif o.cmd == "deliver":
        from .ingest import deliver
        out(deliver(platforms=o.platforms and [x.strip() for x in o.platforms.split(",")], video=o.video))
    elif o.cmd == "workspace":
        from . import workspace as ws
        if o.action == "list":
            out(ws.show())
        else:
            if not o.folder:
                die("workspace init <folder> [--from <workspace>]")
            out(ws.init(o.folder, o.src))
    elif o.cmd == "migrate":
        if o.profile:
            from .workspace import migrate_profile
            out(migrate_profile(o.to))
        else:
            from .ingest import migrate_video
            out(migrate_video(o.folder))
    elif o.cmd == "transcribe":
        from .transcript import transcribe
        from .core import find_root, paths
        r = find_root()
        transcribe(o.media, o.out or (paths(r).transcripts if r else "transcripts"), o.name, o.pause, o.force)
    elif o.cmd == "words":
        from .transcript import write
        write(o.json, o.pause)
    elif o.cmd == "paragraphs":
        from .acut import draft
        from .core import find_root
        from .style import KEYS, get
        root = find_root()
        cues = [x.strip() for x in o.cues.split(",") if x.strip()] if o.cues is not None else \
            get(paths_reel(root), "cut_cues", KEYS["cut_cues"])
        segs = draft(o.words, o.gap, media=o.input, retranscribe=o.retranscribe, cues=cues)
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
    elif o.cmd == "thumbnail":
        from . import thumbnail as TB
        out(TB.candidates(src=o.source) if o.action == "candidates" else TB.make(frame=o.frame, text=o.text, style=o.style, src=o.source))
    elif o.cmd == "captions":
        from .captions import run
        out(run(preview=o.preview))
    elif o.cmd == "verify":
        from .verify import verify
        sys.exit(verify(o.stage, o.checks, file=o.file))
    elif o.cmd == "probe":
        out(probe(o.file))
    elif o.cmd == "qa":
        from .qa import streams
        out(streams(o.video))
    elif o.cmd == "grid":
        from .qa import grid
        p = pathlib.Path(o.video)
        print(grid(p, o.out or p.with_name(p.stem + "_grid.png"), o.n, zones=not o.no_zones))
    elif o.cmd == "mattecheck":
        from .qa import matte_grid
        p = pathlib.Path(o.webm)
        print(matte_grid(p, o.out or p.with_name(p.stem + "_matte.png"), line=o.line))
    elif o.cmd == "master":
        from .audio import master
        if o.sm7b:
            die("--sm7b moved to the voice chain: `reelkit voice --preset broadcast`, then build and render")
        out(master(o.mix, o.outbase, o.target, o.tp, o.video))
    elif o.cmd == "voice":
        from . import audio
        out(audio.preview() if o.preview else audio.voice(provider=o.provider, preset=o.preset))
    elif o.cmd == "render":
        from .render import render
        if o.sm7b or o.target is not None:
            die("--sm7b and --target moved: the broadcast EQ is a voice preset (`reelkit voice --preset broadcast`); "
                "loudness targets are profile audio.master_lufs and audio.true_peak")
        from .core import paths
        vp = paths()
        render(vp.root / o.project if o.project else vp.project, o.name, o.skip_check,
               renders=vp.renders, review=vp.review, picture=o.picture)
    elif o.cmd == "sfxcheck":
        from .audio import sfx_check
        from .core import load, paths
        root = video_root()
        pr = root / o.project if o.project else paths().project
        b = load(pr / "build.json")
        if b.get("voice"):      # stems: the summed mix (work/renders/mix_<ts>.wav) against voice.wav and the SFX stem
            out(sfx_check(o.mix, root / b["voice"], b["sfx"], b.get("sfx_stem") and root / b["sfx_stem"], b.get("voice_lufs")))
        else:
            out(sfx_check(o.mix, pr / b["video"], b["sfx"]))
    elif o.cmd == "sfx":
        from .scenes import Reel
        from . import audio, sfx as S
        reel = Reel(video_root())
        if o.write:
            S.write_auto(reel)
            reel = Reel(video_root())
        ev = S.events(reel)
        kept, dropped, over = S.budget(ev, int(audio.settings(reel.r)["sfx_budget"]))
        out({"events": [{k: e[k] for k in ("t", "name", "kind", "why") if k in e} for e in kept],
             "dropped": [{"t": e["t"], "name": e["name"], "why": e["why"]} for e in dropped],
             "over_budget_from": over[0]["t"] if over else None, "written": bool(o.write)})
    elif o.cmd == "titlecheck":
        py = video_root() / "work/.venv/bin/python"
        if not py.exists():
            py = video_root() / "work/.venv/Scripts/python.exe"
        if not py.exists():
            die("no work/.venv with OpenCV: reel-storyboard step 2 makes it")
        args = list(o.args)
        if "--title-h" not in args:   # size the card from reel.json: the style, text and size the build will use
            from .scenes import Reel
            from . import title as T
            reel = Reel(video_root())
            args += ["--title-h", str(T.height(reel))]
            from . import layout as L
            x0, y0, x1, y1 = L.inside(L.resolve(reel)["zones"])
            cb = L.caption_box(reel)
            for k, v in (("--safe-top", L.title_top(L.resolve(reel)["zones"])), ("--safe-bottom", y1), ("--captions-top", cb["y"]), ("--captions-h", cb["h"])):
                if k not in args:
                    args += [k, str(v)]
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
        from .sfx import add
        out(add(o.file, o.name, o.ss, o.to, o.source, o.role, o.trim))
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
        elif o.action == "coverage":
            out(tp.coverage())
        elif o.action == "add":
            if not o.target:
                die("template add <draft.json> [--name <name>] [--category <category>]")
            out(tp.add(o.target, o.name, o.category, o.description))
        elif o.action == "gallery":
            from .scenes import Reel
            from .sheet import gallery
            out(gallery(Reel(video_root()), o.drafts, o.category))
        else:
            if not (o.target and o.name):
                die("template save <plate id> --name <name> [--category <category>]")
            out(tp.save(video_root(), o.target, o.name, o.category, o.description))
    elif o.cmd == "motion":
        from . import library as LB, motion
        if o.library:
            motion.pick(o.library)
        wants = {"show": "graphic", "compare": "graphic", "frames": "video"}.get(o.action, "library name" if o.action in ("new", "save", "use") else None)
        if wants and not o.target:
            die(f"motion {o.action} <{wants}>")
        if o.action == "list":
            out(motion.listing(o.group, o.category))
        elif o.action == "show":
            if not motion.find(o.target):
                die(f"no motion graphic {o.target!r}; `reelkit motion list` names them")
            out(motion.show(o.target))
        elif o.action == "new":
            out(LB.new(o.target, o.reference, o.theme))
        elif o.action == "frames":
            out(LB.frames(o.target, o.start, o.end, o.n or 12, o.crop, o.out))
        elif o.action == "compare":
            out(LB.compare(o.target, o.n or 6))
        elif o.action == "check":
            r = LB.check(o.only, o.theme)
            out(r)
            if r["failed"]:
                sys.exit(1)
        elif o.action == "page":
            out(LB.page(o.only, o.looks, o.still, o.at, o.theme, o.title, not o.no_reference, o.out))
        elif o.action == "save":
            out(LB.save(o.target, o.name or die("motion save <draft> --name <style and font pairing>"), o.theme, o.fonts, o.background))
        elif o.action == "use":
            out(LB.use(o.target, o.style))
        else:
            from .scenes import Reel
            from .sheet import gallery
            out(gallery(Reel(video_root()), category=o.category, bundled=True))
    elif o.cmd == "themeexplore":
        from . import explore
        if o.pick:
            out(explore.write(o.options, o.pick, o.name or die("--pick needs --name <theme>"), o.about))
        else:
            out(explore.page(o.options, o.still, o.at, o.out))
    elif o.cmd == "timings":
        from . import timings
        out(timings.report())
    elif o.cmd == "reference":
        from . import reference as RF
        if o.flow:
            out(RF.flow(o.flow, o.style or die("--flow <ref> needs --style <name>"), o.out))
        elif o.compare:
            out(RF.compare(o.compare))
        elif not o.src:
            die("reference <url|file> [--name n], or reference --compare <name>")
        else:
            out(RF.run(o.src, o.name, o.out, o.cookies, o.lang))
    elif o.cmd == "termshot":
        from . import termshot
        out(termshot.render(o.src, o.out, o.title, o.prompt, o.width))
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
    elif o.cmd == "style":
        from . import style as S
        if o.action == "list":
            out(S.listing())
        elif o.action == "show":
            out(S.show(o.name))
        elif not o.name:
            die(f"style {o.action} <name>")
        else:
            from . import stylepack as SP
            out({"new": lambda: S.new(o.name, o.src), "confirm": lambda: S.confirm(o.name), "default": lambda: S.set_default(o.name),
                 "export": lambda: SP.export(o.name, o.out, o.author, o.owned), "import": lambda: SP.import_(o.name, o.as_name)}[o.action]())
    elif o.cmd == "stops":
        from . import style as S
        out(S.set_stops(o.spec) if o.spec else S.stops_report())
    elif o.cmd == "state":
        from .core import HOME, STATE, WORKSPACE, profile, sfx_dirs
        from .library import listing as libraries
        out({"state": str(STATE), "workspace": str(WORKSPACE) if WORKSPACE else None, "home": str(HOME), "profile": profile() or None, "design_system": (profile() or {}).get("design_system"),
             "themes": sorted(p.stem for p in (STATE / "themes").glob("*.json")) + ["clean (bundled)"],
             "templates": sorted(p.stem for p in (STATE / "templates").glob("*.json")),
             "motion_libraries": libraries(),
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
            build(reel, o.plain, zones=not o.no_zones)
        elif o.cmd == "graphics":
            from .sheet import graphics
            out(graphics(reel, o.only.split(",") if o.only else None))
        elif o.cmd == "build":
            from .build import build
            if o.simple:
                reel.sc, reel.scenes, reel.plates = None, [], []
            build(reel, o.project, o.video and video_root() / o.video)
        else:
            print("ok")


if __name__ == "__main__":
    main()
