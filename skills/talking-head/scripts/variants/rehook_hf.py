import os
#!/usr/bin/env python3
"""Swap the cold-open hook in an existing HyperFrames variant without touching its styling.
Reads the hook from spec/reel-data.json (clip taken from hook['src']), resizes the cold open,
and shifts every body clip by the change in H. usage: rehook_hf.py <hook n> <variant dir>"""
import json, re, shutil, sys
ROOT = os.environ.get("REEL_ROOT", os.getcwd())  # the video folder: work/project/ (base HyperFrames build) + reel-variants/
PROJ = f"{ROOT}/work/project" if os.path.isdir(f"{ROOT}/work/project") else f"{ROOT}/project"   # project/ in folders made before 2.0
spec = json.load(open(f"{ROOT}/reel-variants/spec/reel-data.json"))
n = int(sys.argv[1]); dest = f"{ROOT}/reel-variants/{sys.argv[2]}"
hook = next(h for h in spec["hooks"] if h["n"] == n)
WIPE = 0.18; BODY = spec["bodyDuration"]
clip = round(hook["clipEnd"] - hook["clipStart"], 3)
shutil.copy(f"{PROJ}/{hook['src']}", f"{dest}/{hook['src']}")

idx = open(f"{dest}/index.html").read()
old = float(re.search(r'<video id="a-roll"[^>]*data-start="([\d.]+)"', idx).group(1))
dH = clip - old
start = idx.index('<video id="a-roll"')
head, rest = idx[:start], idx[start:]
rest = re.sub(r'(<(?:video|audio|div) id="[\w-]+"[^>]*?)data-start="([\d.]+)"',
              lambda m: f'{m.group(1)}data-start="{round(float(m.group(2)) + dH, 3)}"', rest)
head = re.sub(r'(<video id="cold-roll"[^>]*?)src="[^"]+"', rf'\1src="{hook["src"]}"', head)
head = re.sub(r'(<video id="cold-roll"[^>]*?)data-duration="[\d.]+" data-media-start="[\d.]+"',
              rf'\1data-duration="{clip}" data-media-start="{hook["clipStart"]}"', head)
head = re.sub(r'(<div id="coldopen"[^>]*?)data-duration="[\d.]+"', rf'\1data-duration="{clip}"', head)
head = re.sub(r'(<div id="wipe"[^>]*?)data-start="[\d.]+"', rf'\1data-start="{round(clip - WIPE, 3)}"', head)
head = re.sub(r'(<audio id="co-sfx-wipe"[^>]*?)data-start="[\d.]+"', rf'\1data-start="{round(clip - WIPE + 0.033 - 0.152 + 0.06, 3)}"', head)
head = re.sub(r'(<div id="root" data-composition-id="main" data-start="0" )data-duration="[\d.]+"', rf'\1data-duration="{round(BODY + clip, 3)}"', head)
open(f"{dest}/index.html", "w").write(head + rest)

co = open(f"{dest}/compositions/coldopen.html").read()
text = hook["card"]; em = hook["em"]
html = text.replace(em, f'<span class="co-em">{em}</span>')
co = re.sub(r'(<div id="co-card" class="card clip" data-start="0" )data-duration="[\d.]+"', rf'\1data-duration="{clip}"', co)
co = re.sub(r'<div id="co-text" data-var-text="hook">.*?</div>', f'<div id="co-text" data-var-text="hook">{html}</div>', co)
co = re.sub(r'// hook \d+ .*', f'// hook {n}: "{hook["spoken"]}" (hooks-norm.mp4 {hook["clipStart"]}s to {hook["clipEnd"]}s)', co)
open(f"{dest}/compositions/coldopen.html", "w").write(co)
print(f"{sys.argv[2]}: hook {n}, clip {clip}s (was {old}s), total {round(BODY + clip, 3)}s")
