"""Write a HyperFrames project from reel.json + scenes.json:
  index.html            the video (baked picture track or the A-cut), plates on the main timeline, SFX
  compositions/title.html, compositions/captions.html
  assets/               every file the project uses, copied in (no missing_local_asset)
  build.json            what was built: video, voice, SFX events and stems (render mixes and checks from it)
  work/audio/sfx.wav    the SFX stem: every kept event at the voice level minus sfx_level, plus its trim
  work/audio/music.wav  the music stem, only when audio.music names a file
Simple preset = no scenes.json (A-roll + title + captions). Re-running rewrites the generated files only.
"""
import hashlib, json, pathlib, shutil
from .core import die, dump, ffmpeg, load, probe, profile, theme, theme_name
from . import audio as A, captions, motion as M, plates as P, sfx as S, title as T

def build(reel, project=None, video=None):
    out = reel.path(project) if project else reel.p.project
    if (out / "index.html").exists() and not (out / "build.json").exists():
        die(f"{out}/index.html was not written by reelkit; build into a new folder (--project project-kit)")
    for d in ("assets/media", "compositions", "renders"):
        (out / d).mkdir(parents=True, exist_ok=True)
    name = theme_name(reel.r)
    theme(name, out)
    css = (out / "theme.css").read_text()

    # video: the baked picture track when scenes need one, else the A-cut
    if video is None:
        video = reel.p.picture if reel.needs_bake() else reel.acut
        if reel.needs_bake() and not video.exists():
            die("scenes need a picture track: run `reelkit picture` first")
    video = pathlib.Path(video)
    vdst = out / "assets" / video.name
    if not vdst.exists() or vdst.stat().st_mtime < video.stat().st_mtime:
        shutil.copy(video, vdst)
    D = reel.duration

    assets = {}
    def copy(rel):
        src = reel.path(rel)
        dst = out / "assets/media" / f"{src.parent.name}_{src.name}"   # two folders can both hold gym.jpg
        if not dst.exists() or dst.stat().st_mtime < src.stat().st_mtime:
            shutil.copy(src, dst)
        assets[rel] = f"assets/media/{dst.name}"
    for p in reel.plates:
        for k in ("image", "cutout"):
            if k in p:
                copy(p[k])
        for sl in p.get("slides", []):
            for k in ("image", "video"):
                if k in sl:
                    copy(sl[k])
        if p["type"] == "window" and "video" in p:   # its own short clip: 30 fps, a keyframe every 30 frames, seeks cleanly
            dst = out / "assets/media" / f'{p["id"]}-win.mp4'
            src = reel.path(p["video"])
            if not dst.exists() or dst.stat().st_mtime < max(src.stat().st_mtime, reel.p.scenes.stat().st_mtime):
                ffmpeg("-ss", f'{p.get("in", 0):.3f}', "-i", src, "-t", f'{p["e"] - p["s"] + 0.2:.3f}', "-an",
                       "-vf", "scale=960:-2,fps=30", "-c:v", "libx264", "-crf", "20", "-g", "30", "-pix_fmt", "yuv420p", dst)
            assets[p["id"] + ":win"] = f"assets/media/{dst.name}"

    # plates on the main timeline
    layers, js = [], []
    split = [p for p in reel.plates if p["type"] == "split"]
    for p in reel.plates:
        if p["type"] == "split":
            cd = probe(reel.path(p["cutout"]))["duration"]
            dur = min(cd, p["e"] + P.SPLIT["d"] + 0.2 - p["cut_at"])
            layers.append(f'<video id="{p["id"]}-cut" class="clip roll" src="{assets[p["cutout"]]}" muted playsinline data-media-start="0" '
                          f'data-start="{p["cut_at"]}" data-duration="{dur:.3f}" style="z-index: 2; opacity: 0; clip-path: {P.SPLIT["head_clip"]}"></video>')
        layers.append(P.html_for(p, reel, assets=assets))
        js += P.js_for(p)
    # SFX: the approved events, the budget, then one stem placed against the voice
    st = A.settings(reel.r)
    under = A.sfx_under(st)
    voice = reel.p.audio / "voice.wav"
    if not voice.exists():
        print(f"warn: no {voice.relative_to(reel.root)} (run `reelkit voice`); placing SFX against the A-cut audio")
        voice = A.acut_audio(reel.p)
    voice_i = A.stereo_i(voice)
    ev = S.events(reel) if under is not None else []
    kept, dropped, over = S.budget(ev, int(st["sfx_budget"]))
    tag = "" if out.resolve() == reel.p.project.resolve() else f"-{out.name}"
    reel.p.audio.mkdir(parents=True, exist_ok=True)
    stem = A.sfx_stem(kept, D, voice_i, under, reel.p.audio / f"sfx{tag}.wav") if kept else None
    music = None
    if st.get("music"):
        music = A.music_stem(st["music"], voice, D, voice_i, st, reel.p.audio / f"music{tag}.wav")
    audio = []
    for k, (f, kind) in enumerate([(stem, "sfx"), (music and pathlib.Path(music["file"]), "music")]):
        if f:     # a 16-bit copy so the HyperFrames preview plays the same sounds; render mixes the stems itself
            ffmpeg("-i", f, "-c:a", "pcm_s16le", out / f"assets/{kind}-stem.wav")
            audio.append(f'      <audio id="{kind}-stem" class="clip" src="assets/{kind}-stem.wav" data-start="0" data-duration="{D:.3f}" data-track-index="{2 + k}" data-volume="1"></audio>')

    cap, ngroups = captions.composition(reel, css)
    (out / "compositions/captions.html").write_text(cap)
    has_title = T.style(reel) != "none"
    if has_title:
        (out / "compositions/title.html").write_text(T.composition(reel, css))
    title_host = (f'      <div id="title" data-composition-id="title" data-composition-src="compositions/title.html" data-start="0" '
                  f'data-duration="{reel.title_end:.3f}" data-track-index="4" data-track-kind="graphics" data-width="1080" data-height="1920" style="z-index: 3"></div>') if has_title else ""
    bg = "var(--paper)" if split else "var(--dark)"
    roll = "roll" if split else ""
    motion = M.scripts([p["graphic"] for p in reel.plates if p["type"] == "motion"]) if any(p["type"] == "motion" for p in reel.plates) else ""
    setup = f'tl.set("#a-roll", {{ x: 0, y: 0, scale: 1, clipPath: "{P.SPLIT["full"]}" }}, 0);' if split else ""
    (out / "index.html").write_text(f"""<!doctype html>
<html lang="en" data-resolution="portrait">
  <head>
    <meta charset="UTF-8" />
    <meta name="viewport" content="width=1080, height=1920" />
    <script src="https://cdn.jsdelivr.net/npm/gsap@3.15.0/dist/gsap.min.js"></script>
    <style>
      * {{ margin: 0; padding: 0; box-sizing: border-box; }}
      {css}
      html, body {{ margin: 0; width: 1080px; height: 1920px; overflow: hidden; background: {bg}; }}
      .roll {{ position: absolute; left: 0; top: 0; width: 1080px; height: 1920px; object-fit: cover; transform-origin: 0 0; }}
      {P.css(reel)}
    </style>
  </head>
  <body>
    <div id="root" data-composition-id="main" data-start="0" data-duration="{D}" data-width="1080" data-height="1920">
      {'<div id="fshadow"></div>' if split else ''}
      <video id="a-roll" class="clip {roll}" src="assets/{video.name}" playsinline data-has-audio="true" data-start="0" data-duration="{D}" data-track-index="0"
        style="position: absolute; left: 0; top: 0; width: 1080px; height: 1920px; object-fit: cover; z-index: 1"></video>
      {chr(10).join("      " + l for l in layers).strip()}
{title_host}
      <div id="captions" data-composition-id="captions" data-composition-src="compositions/captions.html" data-start="0" data-duration="{D}" data-track-index="5" data-track-kind="captions" data-width="1080" data-height="1920" style="z-index: 4"></div>
{chr(10).join(audio)}
    </div>
    {motion}
    <script>
      const tl = gsap.timeline({{ paused: true }});
      const IN = (sel, t) => tl.fromTo(sel, {{ opacity: 0, y: 60 }}, {{ opacity: 1, y: 0, duration: 0.4, ease: "power4.out" }}, t);
      const OUT = (sel, t) => tl.to(sel, {{ opacity: 0, y: 60, duration: 0.3, ease: "power2.in" }}, t);
      {setup}
      {chr(10).join("      " + l for l in js).strip()}
      window.__timelines["main"] = tl;
    </script>
  </body>
</html>
""")
    slug = reel.r.get("slug") or reel.root.name
    pkg = out / "package.json"
    if not pkg.exists():
        v = profile().get("hyperframes_version", "0.9.13")
        dump(pkg, {"name": f"{slug}-{out.name}".lower(), "private": True, "type": "module",
                   "scripts": {k: f"npx --yes hyperframes@{v} {k if k != 'dev' else 'preview'}" for k in ("dev", "check", "render")}})
    hj = out / "hyperframes.json"
    if not hj.exists():
        dump(hj, {"$schema": "https://hyperframes.heygen.com/schema/hyperframes.json",
                  "registry": "https://raw.githubusercontent.com/heygen-com/hyperframes/main/registry",
                  "paths": {"blocks": "compositions", "components": "compositions/components", "assets": "assets"},
                  "media": {"autoProxy": True}, "authoringSkill": "hyperframes"})
    pj = video.with_suffix(".json") if video.name == "picture.mp4" else None
    rel = lambda f: str(pathlib.Path(f).relative_to(reel.root)) if f else None
    idx_sha = hashlib.sha256((out / "index.html").read_bytes()).hexdigest()
    row = lambda e: {k: e[k] for k in ("t", "name", "kind", "why", "auto", "gain_db_applied", "under_db", "dropped") if k in e}
    dump(out / "build.json", {"video": f"assets/{video.name}", "duration": D, "theme": name,
                              "picture_hash": load(pj).get("hash") if pj and pj.exists() else None,
                              "voice": rel(voice), "voice_lufs": voice_i, "sfx_level": st["sfx_level"], "sfx_under_db": under,
                              "sfx_budget": int(st["sfx_budget"]), "sfx_stem": rel(stem), "music_stem": rel(music and music["file"]),
                              "sfx": [row(e) for e in kept], "sfx_dropped": [row(e) for e in dropped],
                              "sfx_over_budget": [round(e["t"], 2) for e in over] if over else None, "index_sha256": idx_sha,
                              "caption_groups": ngroups, "plates": [p["id"] for p in reel.plates], "title_end": reel.title_end if has_title else None})
    print(f"{out}: {ngroups} caption groups, {len(reel.plates)} plates, {len(kept)} sfx (sfx_level {st['sfx_level']}, "
          f"{S.peak_density(kept)} at most in any 10 s, budget {st['sfx_budget']}), video assets/{video.name}")
    for e in dropped:
        print(f"  dropped {e['name']} at {e['t']:.2f} s ({e['why']}): {e['dropped']}")
    if over:
        print(f"  still over budget from {over[0]['t']:.2f} s: turn off a sound there (\"sfx\": false on the plate, item or scene)")
    return out
