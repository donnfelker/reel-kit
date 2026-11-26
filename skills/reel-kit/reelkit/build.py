"""Write a HyperFrames project from reel.json + scenes.json:
  index.html            the video (baked picture track or the A-cut), plates on the main timeline, SFX
  compositions/title.html, compositions/captions.html
  assets/               every file the project uses, copied in (no missing_local_asset)
  build.json            what was built: video, SFX events (render uses it for the audibility check)
Simple preset = no scenes.json (A-roll + title + captions). Re-running rewrites the generated files only.
"""
import json, pathlib, shutil
from .core import sfx_path, die, dump, load, probe, profile, theme, theme_name
from . import captions, plates as P, title as T

SFX_LEN = {}


def sfx_len(name):
    if name not in SFX_LEN:
        SFX_LEN[name] = round(probe(sfx_path(name))["duration"], 3)
    return SFX_LEN[name]


def scene_sfx(reel, taken):
    """A whoosh on every cut into or out of B-roll/photo/blur that no plate SFX covers; pops on montage scenes."""
    ev, alt = [], ["w5", "w2"]
    for a, b in zip(reel.scenes, reel.scenes[1:]):
        if b.get("sfx") is False:
            continue
        if "montage" in b:
            ev.append((b["s"], f"pop{min(int(b['montage']), 4)}"))
            continue
        if "aroll" == a["kind"] == b["kind"]:
            continue
        t = b["s"] - 0.05
        if any(abs(t - x) < 0.3 for x, _ in taken + ev):
            continue
        ev.append((t, alt[len(ev) % 2]))
    return ev


def build(reel, project=None, video=None):
    out = reel.path(project) if project else reel.p.project
    if (out / "index.html").exists() and not (out / "build.json").exists():
        die(f"{out}/index.html was not written by reelkit; build into a new folder (--project project-kit)")
    for d in ("assets/sfx", "assets/media", "compositions", "renders"):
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

    # plates on the main timeline
    layers, js, events = [], [], []
    split = [p for p in reel.plates if p["type"] == "split"]
    for p in reel.plates:
        if p["type"] == "split":
            cd = probe(reel.path(p["cutout"]))["duration"]
            dur = min(cd, p["e"] + P.SPLIT["d"] + 0.2 - p["cut_at"])
            layers.append(f'<video id="{p["id"]}-cut" class="clip roll" src="{assets[p["cutout"]]}" muted playsinline data-media-start="0" '
                          f'data-start="{p["cut_at"]}" data-duration="{dur:.3f}" style="z-index: 2; opacity: 0; clip-path: {P.SPLIT["head_clip"]}"></video>')
        layers.append(P.html_for(p, reel, assets=assets))
        js += P.js_for(p)
        events += P.sfx_for(p)
    if reel.sc and reel.sc.get("sfx_auto", True):
        events += scene_sfx(reel, events)
    if T.style(reel) != "none":
        events += T.sfx_for(reel)    # a whoosh on the title's exit, when it leaves before the end
    for e in (reel.sc or {}).get("sfx", []):
        events.append((reel.t(e["t"]), e["name"]))
    events = sorted((max(0.0, round(t, 3)), n) for t, n in events if t < D - 0.05)
    audio = []
    for k, (t, n) in enumerate(events):
        if not (out / f"assets/sfx/{n}.wav").exists():
            shutil.copy(sfx_path(n), out / f"assets/sfx/{n}.wav")
        d = min(sfx_len(n), D - t)
        audio.append(f'      <audio id="sfx-{k}" class="clip" src="assets/sfx/{n}.wav" data-start="{t:.3f}" data-duration="{d:.3f}" data-track-index="{2 + k % 2}" data-volume="1"></audio>')

    cap, ngroups = captions.composition(reel, css)
    (out / "compositions/captions.html").write_text(cap)
    has_title = T.style(reel) != "none"
    if has_title:
        (out / "compositions/title.html").write_text(T.composition(reel, css))
    title_host = (f'      <div id="title" data-composition-id="title" data-composition-src="compositions/title.html" data-start="0" '
                  f'data-duration="{reel.title_end:.3f}" data-track-index="4" data-track-kind="graphics" data-width="1080" data-height="1920" style="z-index: 3"></div>') if has_title else ""
    bg = "var(--paper)" if split else "var(--dark)"
    roll = "roll" if split else ""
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
    dump(out / "build.json", {"video": f"assets/{video.name}", "duration": D, "theme": name,
                              "picture_hash": load(pj).get("hash") if pj and pj.exists() else None,
                              "sfx": [{"t": t, "name": n} for t, n in events], "caption_groups": ngroups,
                              "plates": [p["id"] for p in reel.plates], "title_end": reel.title_end if has_title else None})
    density = len([n for _, n in events if n.startswith("w")]) / D * 4 if D else 0
    print(f"{out}: {ngroups} caption groups, {len(reel.plates)} plates, {len(events)} sfx "
          f"({density:.1f} whooshes per 4 s; aim for about 1), video assets/{video.name}")
    return out
