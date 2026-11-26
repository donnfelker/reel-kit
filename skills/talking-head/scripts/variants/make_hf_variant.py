#!/usr/bin/env python3
"""Make a HyperFrames reel variant: copy an existing reel project, add a cold open (A-cut clip + hook card),
a wipe into the body, and shift the body by H = clip length.
usage: make_hf_variant.py <hook number 1-3> <dest dir name>"""
import json, re, shutil, sys, os
ROOT = os.environ.get("REEL_ROOT", os.getcwd())  # the video folder: work/project/ (base HyperFrames build) + reel-variants/
PROJ = f"{ROOT}/work/project" if os.path.isdir(f"{ROOT}/work/project") else f"{ROOT}/project"   # project/ in folders made before 2.0
SRC = PROJ
spec = json.load(open(f"{ROOT}/reel-variants/spec/reel-data.json"))
n = int(sys.argv[1]); dest = f"{ROOT}/reel-variants/{sys.argv[2]}"
hook = next(h for h in spec["hooks"] if h["n"] == n)
WIPE = 0.18
clip = round(hook["clipEnd"] - hook["clipStart"], 3)
H = clip  # the wipe covers the last WIPE seconds of the clip; the body cuts in underneath
BODY = spec["bodyDuration"]

shutil.copytree(SRC, dest, dirs_exist_ok=True, ignore=shutil.ignore_patterns("renders", ".hyperframes", "node_modules", "IMG_*", "aroll.mp4", "acut.mp4", "typing-src.mp3"))

idx = open(f"{dest}/index.html").read()
# shift every timed root child (video, audio, scene hosts) by H
def shift(m):
    return f'{m.group(1)}data-start="{round(float(m.group(2)) + H, 3)}"'
body_start = idx.index('<video id="a-roll"')
head, rest = idx[:body_start], idx[body_start:]
rest = re.sub(r'(<(?:video|audio|div) id="[\w-]+"[^>]*?)data-start="([\d.]+)"', shift, rest)
idx = head + rest
# the wipe whoosh replaces the body's first whoosh (hook card at body 0)
idx = re.sub(r'      <audio id="sfx-01" .*\n', "", idx)
idx = idx.replace(f'data-duration="{BODY}" data-width="1080"', f'data-duration="{round(BODY + H, 3)}" data-width="1080"', 1)

text = hook.get("card") or hook["hook"]; em = hook.get("em", "")
hook_html = text.replace(em, f'<span class="co-em">{em}</span>') if em and em in text else text
cold = f'''      <video id="cold-roll" class="clip" src="assets/acut-norm.mp4" playsinline data-has-audio="true" data-start="0" data-duration="{clip}" data-media-start="{hook['clipStart']}" data-track-index="0"
        style="position: absolute; left: 0; top: 0; width: 1080px; height: 1920px; object-fit: cover; z-index: 1; opacity: var(--arollOpacity)"></video>
      <div id="coldopen" data-composition-id="coldopen" data-composition-src="compositions/coldopen.html" data-start="0" data-duration="{clip}" data-track-index="1" data-track-kind="graphics" data-width="1080" data-height="1920" style="z-index:3"></div>
      <div id="wipe" data-composition-id="wipe" data-composition-src="compositions/wipe.html" data-start="{round(clip - WIPE, 3)}" data-duration="{round(2 * WIPE + 0.02, 3)}" data-track-index="5" data-track-kind="graphics" data-width="1080" data-height="1920" style="z-index:9"></div>
      <audio id="co-sfx-in" class="clip" src="assets/sfx/m15/w8.wav" data-start="0.05" data-duration="0.334" data-track-index="2" data-volume="1"></audio><!-- in: hook card -->
      <audio id="co-sfx-wipe" class="clip" src="assets/sfx/m15/w1.wav" data-start="{round(clip - WIPE + 0.033 - 0.152 + 0.06, 3)}" data-duration="0.334" data-track-index="3" data-volume="1"></audio><!-- wipe into the reel -->
'''
idx = idx.replace('      <video id="a-roll"', cold + '      <video id="a-roll"', 1)
open(f"{dest}/index.html", "w").write(idx)

c = open(f"{dest}/src/common.css").read()
open(f"{dest}/compositions/coldopen.html", "w").write(f'''<template>
  <style>
{c}
    /* hook card: uses the same .card surface as the plates, so a restyle of common.css restyles it */
    #co-card {{ padding: 34px 44px 40px; }}
    #co-text {{ font-family: "Display"; font-weight: 900; font-size: 80px; line-height: 1.02; text-transform: uppercase; }}
    #co-text .co-em {{ color: var(--hl); }}
  </style>
  <div id="root" data-composition-id="coldopen" data-width="1080" data-height="1920">
    <div id="co-card" class="card clip" data-start="0" data-duration="{clip}">
      <div id="co-text" data-var-text="hook">{hook_html}</div>
    </div>
  </div>
  <script>
    // hook {n} ({hook['pattern']}); cold-open clip = A-cut {hook['clipStart']}s to {hook['clipEnd']}s
    const tl = gsap.timeline({{ paused: true }});
    tl.fromTo("#co-card", {{ opacity: 0, y: 60, scale: 0.94 }}, {{ opacity: 1, y: 0, scale: 1, duration: 0.3, ease: "back.out(1.6)" }}, 0.1);
    window.__timelines["coldopen"] = tl;
  </script>
</template>
''')
open(f"{dest}/compositions/wipe.html", "w").write(f'''<template>
  <style>
    #root {{ position: absolute; inset: 0; background: transparent; }}
    #wipe-panel {{ position: absolute; left: -40px; width: 1160px; top: 0; height: 1920px; background: #C94A08; }}
    #wipe-bar {{ position: absolute; left: -40px; width: 1160px; height: 70px; top: -70px; background: #15181d; }}
  </style>
  <div id="root" data-composition-id="wipe" data-width="1080" data-height="1920">
    <div id="wipe-panel" class="clip" data-start="0" data-duration="{round(2 * WIPE + 0.02, 3)}" data-layout-allow-overflow><div id="wipe-bar"></div></div>
  </div>
  <script>
    // covers the frame bottom-to-top over {WIPE}s, the body cuts in underneath, then it exits off the top
    const tl = gsap.timeline({{ paused: true }});
    tl.fromTo("#wipe-panel", {{ yPercent: 100 }}, {{ yPercent: 0, duration: {WIPE}, ease: "power3.in" }}, 0);
    tl.to("#wipe-panel", {{ yPercent: -100, duration: {WIPE}, ease: "power3.out" }}, {WIPE + 0.02});
    window.__timelines["wipe"] = tl;
  </script>
</template>
''')
meta = json.load(open(f"{dest}/meta.json")); meta["id"] = meta["name"] = sys.argv[2]
json.dump(meta, open(f"{dest}/meta.json", "w"), indent=2)
print(f"{dest}: hook {n}, clip {clip}s, H {H}s, total {round(BODY + H, 3)}s")
