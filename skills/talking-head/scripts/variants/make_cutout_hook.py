import os
#!/usr/bin/env python3
"""Make a cutout reel with a new hook: copy the cutout variant (default reel-variants/cutout), add a cold open (the hook clip in the
same framed + head-breakout layout, the hook card in the top half), a wipe, and shift the body.
Hooks recorded separately can sit lower (80 px in one test) in frame than the A-cut, so measure the difference and place the hook clip that much higher.
usage: make_cutout_hook.py <hook n> <dest dir name> [cutout variant dir name]"""
import json, re, shutil, sys
ROOT = os.environ.get("REEL_ROOT", os.getcwd())  # the video folder: work/project/ (base HyperFrames build) + reel-variants/
PROJ = f"{ROOT}/work/project" if os.path.isdir(f"{ROOT}/work/project") else f"{ROOT}/project"   # project/ in folders made before 2.0
SRC = f"{ROOT}/reel-variants/{sys.argv[3] if len(sys.argv) > 3 else 'cutout'}"
spec = json.load(open(f"{ROOT}/reel-variants/spec/reel-data.json"))
n = int(sys.argv[1]); name = sys.argv[2]; dest = f"{ROOT}/reel-variants/{name}"
hook = next(h for h in spec["hooks"] if h["n"] == n)
WIPE = 0.18; BODY = spec["bodyDuration"]; UP = 80
clip = round(hook["clipEnd"] - hook["clipStart"], 3); TOTAL = round(BODY + clip, 3)
shutil.copytree(SRC, dest, dirs_exist_ok=True, ignore=shutil.ignore_patterns("renders", ".hyperframes", "acut-cutout.webm", "hooks-cutout.webm"))
shutil.copy(f"{PROJ}/assets/hooks-norm.mp4", f"{dest}/assets/hooks-norm.mp4")

idx = open(f"{dest}/index.html").read()
cut = idx.index('<video id="body-cut"')
head, rest = idx[:cut], idx[cut:]
rest = re.sub(r'(<(?:video|audio|div) id="[\w-]+"[^>]*?)data-start="([\d.]+)"',
              lambda m: f'{m.group(1)}data-start="{round(float(m.group(2)) + clip, 3)}"', rest)
rest = re.sub(r'      <audio id="sfx-01" .*\n', "", rest)
head = re.sub(r'(<div id="(?:canvas|frame-shadow)" class="clip" data-start="0" )data-duration="[\d.]+"', rf'\1data-duration="{TOTAL}"', head)
head = head.replace(f'data-composition-id="main" data-start="0" data-duration="{BODY}"', f'data-composition-id="main" data-start="0" data-duration="{TOTAL}"', 1)
top = 448 - UP; inset_top = 960 - top
cold = f'''      <video id="co-cut" class="clip" src="assets/hooks-cutout-g30.webm" muted playsinline data-start="0" data-duration="{clip}" data-media-start="{hook['clipStart']}" data-track-index="6" data-layout-allow-occlusion
        style="position: absolute; left: 27px; top: {top}px; width: 1026px; height: 1824px; object-fit: cover; clip-path: inset(0 0 {1824 - inset_top}px 0); z-index: 2; opacity: var(--arollOpacity)"></video>
      <video id="cold-roll" class="clip" src="assets/hooks-norm.mp4" playsinline data-has-audio="true" data-start="0" data-duration="{clip}" data-media-start="{hook['clipStart']}" data-track-index="0"
        style="position: absolute; left: 27px; top: {top}px; width: 1026px; height: 1824px; object-fit: cover; clip-path: inset({inset_top}px 33px {412 - UP}px 33px round 44px); z-index: 1; opacity: var(--arollOpacity)"></video>
      <div id="coldopen" data-composition-id="coldopen" data-composition-src="compositions/coldopen.html" data-start="0" data-duration="{clip}" data-track-index="1" data-track-kind="graphics" data-width="1080" data-height="1920" style="z-index:3"></div>
      <div id="wipe" data-composition-id="wipe" data-composition-src="compositions/wipe.html" data-start="{round(clip - WIPE, 3)}" data-duration="{round(2 * WIPE + 0.02, 3)}" data-track-index="5" data-track-kind="graphics" data-width="1080" data-height="1920" style="z-index:9"></div>
      <audio id="co-sfx-in" class="clip" src="assets/sfx/m15/w8.wav" data-start="0.05" data-duration="0.334" data-track-index="2" data-volume="1"></audio><!-- in: hook card -->
      <audio id="co-sfx-wipe" class="clip" src="assets/sfx/m15/w1.wav" data-start="{round(clip - WIPE + 0.033 - 0.152 + 0.06, 3)}" data-duration="0.334" data-track-index="3" data-volume="1"></audio><!-- wipe into the reel -->
'''
open(f"{dest}/index.html", "w").write(head + cold + rest)

co = open(f"{dest}/compositions/coldopen.html").read()
html = hook["card"].replace(hook["em"], f'<span class="co-em">{hook["em"]}</span>')
co = re.sub(r'(<div id="co-card" class="card clip" data-start="0" )data-duration="[\d.]+"', rf'\1data-duration="{clip}"', co)
co = re.sub(r'<div id="co-text" data-var-text="hook">.*?</div>', f'<div id="co-text" data-var-text="hook">{html}</div>', co)
co = re.sub(r'// hook \d+ .*', f'// hook {n}: "{hook["spoken"]}" (hooks-norm.mp4 {hook["clipStart"]}s to {hook["clipEnd"]}s)', co)
open(f"{dest}/compositions/coldopen.html", "w").write(co)
w = open(f"{dest}/compositions/wipe.html").read()
w = re.sub(r'data-duration="[\d.]+" data-layout-allow-overflow', f'data-duration="{round(2 * WIPE + 0.02, 3)}" data-layout-allow-overflow', w)
open(f"{dest}/compositions/wipe.html", "w").write(w)
meta = json.load(open(f"{dest}/meta.json")); meta["id"] = meta["name"] = name
json.dump(meta, open(f"{dest}/meta.json", "w"), indent=2)
print(f"{name}: hook {n}, clip {clip}s, total {TOTAL}s")
