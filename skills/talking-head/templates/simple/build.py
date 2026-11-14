"""Simple preset: A-roll + pinned title card + caption pills. Run from <video>/project: python3 build.py

Reads ../reel.json:
  {"title": "Line one<br>line two", "title_slot": "top" | "bottom", "title_y": 220,
   "keys": ["ai"], "video": "assets/acut-norm.mp4", "duration": 28.35}
Needs ./theme.css (scripts/apply_theme.py <theme> .), ./src/captions_head.html (templates/captions_head.html),
and ../transcripts/acut.json (Whisper on the A-cut).
"""
import json, re, html, pathlib
HERE = pathlib.Path(__file__).parent
R = json.load(open(HERE.parent / "reel.json"))
DUR = R["duration"]; TITLE = R["title"]; VIDEO = R.get("video", "assets/acut-norm.mp4")
TOP = R.get("title_y", 220)   # from scripts/title_safe_check.py; never above the y 220 safe line
THEME = (HERE / "theme.css").read_text()
words = [w for s in json.load(open(HERE.parent / "transcripts/acut.json"))["segments"] for w in s["words"]]
norm = lambda s: re.sub(r"[^a-z0-9.'-]", "", s.lower()).rstrip(".")
KEYS = {k.lower() for k in R.get("keys", [])}

# captions: <=3 words, break on punctuation or a 0.35 s gap; active word turns accent
groups, cur = [], []
for i, w in enumerate(words):
    cur.append(w)
    nxt = words[i + 1] if i + 1 < len(words) else None
    if len(cur) == 3 or re.search(r"[.,?!]$", w["word"].strip()) or (nxt and nxt["start"] - w["end"] > 0.35):
        groups.append(cur); cur = []
if cur: groups.append(cur)
G, cap_html = [], []
for k, g in enumerate(groups):
    s0 = g[0]["start"]
    nx = groups[k + 1][0]["start"] if k + 1 < len(groups) else DUR - 0.05
    e0 = min(nx, g[-1]["end"] + 0.4, DUR - 0.05)
    ws = [[round(w["start"], 2), round(w["end"], 2), 1 if norm(w["word"]) in KEYS else 0] for w in g]
    G.append({"s": round(s0, 2), "e": round(e0, 2), "w": ws})
    spans = "".join(f'<span id="cap-w{k}-{j}" class="cap-w{" cap-key" if ws[j][2] else ""}">{html.escape(re.sub(r"[,?!.]$", "", w["word"].strip()))}</span>' for j, w in enumerate(g))
    cap_html.append(f'    <div id="cap-g{k}" class="cap-g clip" data-start="{s0:.2f}" data-duration="{e0 - s0:.2f}"><div id="cap-p{k}" class="cap-pill">{spans}</div></div>')
CAP = (HERE / "src/captions_head.html").read_text().replace("/*THEME*/", THEME)
(HERE / "compositions").mkdir(exist_ok=True)
(HERE / "compositions/captions.html").write_text(CAP.replace("<!--GROUPS-->", "\n".join(cap_html)).replace("/*G*/[]", json.dumps(G)))

# pinned title card: visible from frame 0, no entrance animation
(HERE / "compositions/title.html").write_text(f"""<template>
  <style>
    {THEME}
    #root {{ position: absolute; inset: 0; background: transparent; }}
    #root * {{ box-sizing: border-box; margin: 0; padding: 0; }}
    .tcard {{ position: absolute; top: {TOP}px; left: 0; right: 0; margin: 0 auto; width: fit-content; padding: 16px 40px; border-radius: 10px;
      background: var(--paper); border: 2px solid var(--line); box-shadow: 0 16px 36px var(--shadow);
      font-family: "Display"; font-weight: var(--display-weight); font-size: 54px; line-height: 1.08; color: var(--ink); text-align: center; }}
  </style>
  <div id="root" data-composition-id="title" data-width="1080" data-height="1920">
    <div id="tcard" class="tcard" data-var-text="title">{TITLE}</div>
  </div>
  <script>
    window.__timelines["title"] = gsap.timeline({{ paused: true }});
  </script>
</template>
""")

(HERE / "index.html").write_text(f"""<!doctype html>
<html lang="en" data-resolution="portrait">
  <head>
    <meta charset="UTF-8" />
    <meta name="viewport" content="width=1080, height=1920" />
    <script src="https://cdn.jsdelivr.net/npm/gsap@3.15.0/dist/gsap.min.js"></script>
    <style>
      * {{ margin: 0; padding: 0; box-sizing: border-box; }}
      html, body {{ margin: 0; width: 1080px; height: 1920px; overflow: hidden; background: #15181d; }}
    </style>
  </head>
  <body>
    <div id="root" data-composition-id="main" data-start="0" data-duration="{DUR}" data-width="1080" data-height="1920">
      <video id="a-roll" class="clip" src="{VIDEO}" playsinline data-has-audio="true" data-start="0" data-duration="{DUR}" data-track-index="0"
        style="position: absolute; left: 0; top: 0; width: 1080px; height: 1920px; object-fit: cover; z-index: 1"></video>
      <div id="title" data-composition-id="title" data-composition-src="compositions/title.html" data-start="0" data-duration="{DUR}" data-track-index="1" data-track-kind="graphics" data-width="1080" data-height="1920" style="z-index:3"></div>
      <div id="captions" data-composition-id="captions" data-composition-src="compositions/captions.html" data-start="0" data-duration="{DUR}" data-track-index="2" data-track-kind="captions" data-width="1080" data-height="1920" style="z-index:4"></div>
    </div>
    <script>
      window.__timelines["main"] = gsap.timeline({{ paused: true }});
    </script>
  </body>
</html>
""")
print(len(G), "caption groups; title top", TOP)
