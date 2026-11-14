"""EXAMPLE (Full preset), from the 2026-11-07 vibe-coded-apps reel. Copy, then replace DUR, the word fixes and the scenes.
Builds the reel: src/*.html (with /*COMMON*/), compositions/, captions, index.html.

All times are A-cut seconds (assets/acut-norm.mp4). Word cues come from transcripts/acut.json.
Run: python3 build.py
"""
import json, re, html, pathlib

HERE = pathlib.Path(__file__).parent
ROOT = HERE.parent
DUR = 164.3

# ---------- words ----------
W = []
for w in (w for s in json.load(open(ROOT / "transcripts/acut.json"))["segments"] for w in s["words"]):
    w = dict(w, word=w["word"].strip())
    if W and w["word"].startswith(("-", ".md")):  # whisper splits "end-to-end" and "agents.md" into pieces
        W[-1] = dict(W[-1], word=W[-1]["word"] + w["word"], end=w["end"])
    else:
        W.append(w)
for w in W:
    if re.sub(r"\W", "", w["word"]).lower() == "cloud":
        w["word"] = w["word"].replace("Cloud", "Claude")

norm = lambda s: re.sub(r"[^a-z0-9.'-]", "", s.lower()).rstrip(".")

def T(word, after=0.0):
    """Start time of the first word matching `word` at or after `after`."""
    for w in W:
        if w["start"] >= after and norm(w["word"]) == word.lower():
            return round(w["start"], 2)
    raise KeyError(f"{word} after {after}")

# ---------- shared css ----------
(HERE / "compositions").mkdir(exist_ok=True)
COMMON = (HERE / "theme.css").read_text() + (HERE / "src/common.css").read_text()

def chars(text):
    # one nowrap span per word so typed text still wraps between words
    word = lambda w: '<span class="wd">' + "".join(f'<span class="ch">{html.escape(c)}</span>' for c in w) + '</span>'
    return " ".join(word(w) for w in text.split(" "))

CHECK = '<svg viewBox="0 0 24 24"><path d="M20 6 9 17l-5-5"/></svg>'

JS_HELPERS = """
    const tl = gsap.timeline({ paused: true });
    const L = (t) => Math.max(0, t - START);
    const IN = (sel, t) => tl.fromTo(sel, { opacity: 0, x: -90 }, { opacity: 1, x: 0, duration: 0.4, ease: "power4.out" }, L(t));
    const OUT = (sel, t) => tl.to(sel, { opacity: 0, x: 90, duration: 0.3, ease: "power2.in" }, L(t));
    const POP = (sel, t) => tl.fromTo(sel, { opacity: 0, scale: 0.4 }, { opacity: 1, scale: 1, duration: 0.3, ease: "back.out(2.4)" }, L(t));
    const TYPE = (sel, t, d) => { const n = document.querySelectorAll(sel + " .ch").length; tl.fromTo(sel + " .ch", { opacity: 0 }, { opacity: 1, duration: 0.01, stagger: d / n, ease: "none" }, L(t)); };
"""

# ---------- scenes ----------
# Each: id, start, end (clip end), body (inside #root; top-level elements get clip attrs), js, sfx [(t, file, label)]
S = []

def scene(id, start, end, body, js, sfx=(), z=2):
    S.append(dict(id=id, start=round(start, 3), end=round(end, 3), body=body, js=js, sfx=list(sfx), z=z))

def clipify(body, dur):
    # every top-level element in a scene is a clip for the whole scene
    return re.sub(r'^<div id="([\w-]+)" class="([^"]*)"', lambda m: f'<div id="{m.group(1)}" class="{m.group(2)} clip" data-start="0" data-duration="{dur:.3f}"', body, flags=re.M)

# S1 title: visible at frame 0 (Instagram thumbnail)
x = 8.25
scene("title", 0, x + 0.35,
 '<div id="title-card" class="card"><div class="eyebrow">Vibe coding</div><div class="display big">3 things your <span class="em">vibe-coded</span> app needs</div></div>',
 f'tl.fromTo("#title-card", {{ opacity: 1, x: -40 }}, {{ opacity: 1, x: 0, duration: 0.3, ease: "power4.out" }}, 0);\n    OUT("#title-card", {x});',
 [(x - 0.05, "w5", "out: title")])

# S2 three tips
t0 = 10.5; t3, tt = T("three"), T("tips"); x = 16.35
scene("tips", t0, x + 0.35,
 '<div id="tips-card" class="card"><div class="eyebrow">Future-proof it</div><div class="tiles"><div id="tips-1" class="tile"><b>01</b><span>AGENTS.md</span></div><div id="tips-2" class="tile"><b>02</b><span>Agent-ready</span></div><div id="tips-3" class="tile"><b>03</b><span>Self-testing</span></div></div></div>',
 f'IN("#tips-card", {t0});\n    POP("#tips-1", {t3});\n    POP("#tips-2", {tt});\n    POP("#tips-3", {tt + 0.28:.2f});\n    OUT("#tips-card", {x});',
 [(t0 - 0.1, "w8", "in: tips"), (t3, "pop0", "pop: tip 1"), (tt, "pop1", "pop: tip 2"), (tt + 0.28, "pop2", "pop: tip 3"), (x, "w1", "out: tips")])

def tag(id, num, label, start, x, whoosh):
    scene(id, start, x + 0.35,
     f'<div id="{id}-el" class="top-tag"><span class="dot"></span><span class="muted">{num}</span><span>{label}</span></div>',
     f'IN("#{id}-el", {start + 0.05:.2f});\n    OUT("#{id}-el", {x});',
     [(start - 0.05, whoosh, f"in: {id}")], z=3)

# Tip 1
tag("tag1", "01", "AGENTS.md", 17.0, 51.85, "w2")
t0 = 17.1; ta = T("agents.md", 18); tr = T("agents.md", 20); x = 24.3
scene("agentsfile", t0, x + 0.35,
 f'<div id="af-card" class="card"><div class="file"><span id="af-type" class="mono">{chars("AGENTS.md")}</span></div><div id="af-sub" class="sub">The first file your agent reads on startup.</div></div>',
 f'IN("#af-card", {t0 + 0.05:.2f});\n    TYPE("#af-type", {ta}, 0.7);\n    tl.fromTo("#af-sub", {{ opacity: 0, y: 14 }}, {{ opacity: 1, y: 0, duration: 0.35, ease: "power3.out" }}, L({tr}));\n    OUT("#af-card", {x});',
 [(ta, "typing", "typing: AGENTS.md"), (tr - 0.05, "w6", "swap: AGENTS.md subline"), (x, "w5", "out: agentsfile")])

t0 = 24.7; x = 51.85
rows = [("does", T("does", 27), "## What the app does"), ("stack", T("stack", 30), "## Tech stack"), ("commands", T("commands", 32), "## Commands"),
        ("never", T("don't", 38), "## Never do"), ("conv", T("conventions", 43), "## Conventions")]
js = [f'IN("#ct-card", {t0 + 0.05:.2f});']
for i, (k, t, _) in enumerate(rows):
    js.append(f'tl.fromTo("#ct-{k}", {{ opacity: 0, x: -30, color: "var(--accent)" }}, {{ opacity: 1, x: 0, duration: 0.3, ease: "back.out(2)" }}, L({t}));')
    if i:
        js.append(f'tl.to("#ct-{rows[i-1][0]}", {{ color: "var(--ink)", duration: 0.2 }}, L({t}));')
js.append(f'OUT("#ct-card", {x});')
scene("contents", t0, x + 0.35,
 '<div id="ct-card" class="card"><div class="filehead mono">AGENTS.md</div>' + "".join(f'<div id="ct-{k}" class="row mono">{html.escape(txt)}</div>' for k, _, txt in rows) + '</div>',
 "\n    ".join(js),
 [(t0 - 0.05, "w8", "in: contents")] + [(t, f"pop{i}", f"pop: row {i+1}") for i, (_, t, _) in enumerate(rows)] + [(x, "w6", "out: tip 1")])

t0 = T("comprehensive", 52) - 0.15; x = 59.65
scene("payoff", t0, x + 0.35,
 '<div id="po-card" class="card"><div class="display mid">Runs right. <span class="em">Every</span> start-up.</div></div>',
 f'IN("#po-card", {t0 + 0.05:.2f});\n    OUT("#po-card", {x});',
 [(t0 - 0.05, "w5", "in: payoff"), (x, "w1", "out: payoff")])

# Tip 2
tag("tag2", "02", "Agent-ready", 60.5, 110.65, "w2")
t0 = 60.6; x = 65.6
scene("ready", t0, x + 0.35,
 '<div id="rd-card" class="card"><div class="display mid">Is your app ready for <span class="em">agents?</span></div></div>',
 f'IN("#rd-card", {t0 + 0.05:.2f});\n    OUT("#rd-card", {x});',
 [(x, "w5", "out: ready")])

t0 = T("mcp", 69) - 0.25; x = 90.75
tc, tg, tm = T("claude", 76), T("chatgpt", 77), T("connector", 79)
ty, tn, tk = T("own", 81), T("models", 87), T("connect", 85)
scene("mcp", t0, x + 0.35,
 '<div id="mcp-card" class="card"><div class="eyebrow">Web app</div><div class="display small">Build in an <span class="em">MCP server</span></div>'
 '<div class="diag"><div class="col"><span id="mcp-claude" class="node">Claude</span><span id="mcp-gpt" class="node">ChatGPT</span><span id="mcp-any" class="node">Any model</span></div>'
 '<span id="mcp-a1" class="arrow">→</span><span id="mcp-node" class="node dark">MCP</span><span id="mcp-a2" class="arrow">→</span><span id="mcp-app" class="node">Your app</span></div>'
 '<div class="tiny">Model Context Protocol</div></div>',
 "\n    ".join([f'IN("#mcp-card", {t0 + 0.05:.2f});', f'POP("#mcp-claude", {tc});', f'POP("#mcp-gpt", {tg});',
                 f'POP(["#mcp-a1", "#mcp-node"], {tm});', f'POP(["#mcp-a2", "#mcp-app"], {ty});',
                 f'tl.to("#mcp-node", {{ scale: 1.15, duration: 0.15, ease: "power2.out", yoyo: true, repeat: 1 }}, L({tk}));',
                 f'POP("#mcp-any", {tn});', f'OUT("#mcp-card", {x});']),
 [(t0 - 0.05, "w8", "in: mcp"), (tc, "pop0", "pop: claude"), (tg, "pop1", "pop: chatgpt"), (tm, "pop2", "pop: mcp"), (tk - 0.05, "w6", "swap: connect pulse"), (ty, "pop3", "pop: your app"), (tn, "pop4", "pop: any model"), (x, "w6", "out: mcp")])

t0 = T("desktop", 94) - 0.2; x = 110.65
th, tt, tl1, tl2 = T("cli", 99), T("tool", 100), T("commands", 102), T("command", 105)
scene("cli", t0, x + 0.35,
 f'<div id="cli-card" class="card"><div class="eyebrow">Desktop or local app</div><div id="cli-head" class="display small">Ship a <span class="em">CLI</span></div>'
 f'<div class="term mono"><div id="cli-cmd">{chars("$ yourapp --help")}</div><div id="cli-l1" class="dim">commands: create  list  sync  export</div><div id="cli-l2" class="dim">run `yourapp &lt;cmd&gt; --help` for details</div></div></div>',
 "\n    ".join([f'IN("#cli-card", {t0 + 0.05:.2f});', f'POP("#cli-head", {th});', f'TYPE("#cli-cmd", {tt}, 0.8);',
                 f'tl.fromTo("#cli-l1", {{ opacity: 0, y: 10 }}, {{ opacity: 1, y: 0, duration: 0.25 }}, L({tl1}));',
                 f'tl.fromTo("#cli-l2", {{ opacity: 0, y: 10 }}, {{ opacity: 1, y: 0, duration: 0.25 }}, L({tl2}));', f'OUT("#cli-card", {x});']),
 [(t0 - 0.05, "w2", "in: cli"), (th - 0.05, "w6", "swap: CLI headline"), (tt, "typing", "typing: yourapp --help"), (tl1, "pop1", "pop: line 1"), (tl2, "pop2", "pop: line 2"), (x, "w1", "out: tip 2")])

# Tip 3
tag("tag3", "03", "Verify", 111.1, 154.45, "w8")
t0 = 111.2; x = 119.5
scene("verify", t0, x + 0.35,
 '<div id="vf-card" class="card"><div class="display mid">Your agent checks <span class="em">its own work</span></div></div>',
 f'IN("#vf-card", {t0 + 0.05:.2f});\n    OUT("#vf-card", {x});',
 [(x, "w5", "out: verify")])

t0 = T("comprehensive", 120) - 0.15; x = 144.05
checks = [("one", T("one", 126), "One command runs every test"), ("err", T("errors", 131), "Errors the agent can read"),
          ("heal", T("self-heal", 134), "Self-heals what it broke"), ("e2e", T("end-to-end", 138), "End-to-end, every feature")]
scene("suite", t0, x + 0.35,
 '<div id="su-card" class="card"><div class="eyebrow">Comprehensive test suite</div>' + "".join(f'<div id="su-{k}" class="chk"><i>{CHECK}</i>{txt}</div>' for k, _, txt in checks) + '</div>',
 "\n    ".join([f'IN("#su-card", {t0 + 0.05:.2f});'] + [f'tl.fromTo("#su-{k}", {{ opacity: 0, x: -30 }}, {{ opacity: 1, x: 0, duration: 0.3, ease: "back.out(2)" }}, L({t}));' for k, t, _ in checks] + [f'OUT("#su-card", {x});']),
 [(t0 - 0.05, "w2", "in: suite")] + [(t, f"pop{i}", f"pop: check {i+1}") for i, (_, t, _) in enumerate(checks)] + [(x, "w6", "out: suite")])

t0 = T("agents.md", 144) - 0.15; x = 154.45
tn, te = T("number", 146), T("every", 149)
rule = "Every time you make a change, run all of the tests before you're done."
scene("rule", t0, x + 0.35,
 f'<div id="ru-card" class="card"><div class="filehead mono">AGENTS.md <span id="ru-chip" class="chip">back to #1</span></div><div id="ru-quote" class="quote mono">{chars(rule)}</div></div>',
 "\n    ".join([f'IN("#ru-card", {t0 + 0.05:.2f});', f'POP("#ru-chip", {tn});', f'TYPE("#ru-quote", {te}, 1.9);', f'OUT("#ru-card", {x});']),
 [(t0 - 0.05, "w8", "in: rule"), (tn, "pop0", "pop: back to #1"), (te, "typing", "typing: rule 1"), (te + 0.95, "typing", "typing: rule 2"), (x, "w1", "out: tip 3")])

# S12 full-screen prompt
t0 = 157.0
lines = []
for ln in (HERE / "prompt.txt").read_text().rstrip("\n").split("\n"):
    cls = "pl"
    if not ln.strip(): cls += " gap"
    elif re.match(r"\d\. ", ln): cls += " h"
    elif ln.startswith("- "): cls += " li"
    elif ln.startswith("  "): cls += " cont"
    lines.append(f'<div class="{cls}">{html.escape(ln) or "&nbsp;"}</div>')
scene("prompt", t0, DUR,
 '<div id="pr-page" class="full"><div class="eyebrow">Screenshot this · send it to your agent</div><div class="display small">Copy this <span class="em">prompt</span></div>'
 f'<div id="pr-box" class="prompt mono">{"".join(lines)}</div></div>',
 'tl.fromTo("#pr-page", { y: 1920 }, { y: 0, duration: 0.5, ease: "power4.out" }, 0);\n    tl.fromTo("#pr-box", { opacity: 0 }, { opacity: 1, duration: 0.3 }, 0.35);',
 [(t0 - 0.1, "w8", "in: prompt"), (t0 + 0.3, "w2", "in: prompt box")], z=6)

# ---------- write scenes ----------
for s in S:
    dur = s["end"] - s["start"]
    src = f"""<template>
  <style>
/*COMMON*/
  </style>
  <div id="root" data-composition-id="{s['id']}" data-width="1080" data-height="1920">
    {clipify(s['body'], dur)}
  </div>
  <script>
    // A-cut times; L() converts to scene-local.
    const START = {s['start']};{JS_HELPERS}    {s['js']}
    window.__timelines["{s['id']}"] = tl;
  </script>
</template>
"""
    (HERE / f"src/{s['id']}.html").write_text(src)
    (HERE / f"compositions/{s['id']}.html").write_text(src.replace("/*COMMON*/", COMMON))

# ---------- captions ----------
KEYS = {"agents.md", "mcp", "cli"}
groups, cur = [], []
for i, w in enumerate(W):
    if w["start"] >= t0 - 0.05:
        break
    cur.append(w)
    nxt = W[i + 1] if i + 1 < len(W) else None
    if len(cur) == 3 or re.search(r"[.,?!]$", w["word"]) or (nxt and nxt["start"] - w["end"] > 0.35):
        groups.append(cur); cur = []
if cur: groups.append(cur)
G, cap_html = [], []
for k, g in enumerate(groups):
    s0 = g[0]["start"]
    nxt = groups[k + 1][0]["start"] if k + 1 < len(groups) else t0 - 0.05
    e0 = min(nxt, g[-1]["end"] + 0.4, t0 - 0.05)
    ws = [[round(w["start"], 2), round(w["end"], 2), 1 if norm(w["word"]) in KEYS else 0] for w in g]
    G.append({"s": round(s0, 2), "e": round(e0, 2), "w": ws})
    spans = "".join(f'<span id="cap-w{k}-{j}" class="cap-w{" cap-key" if ws[j][2] else ""}">{html.escape(re.sub(r"[,?!]$|(?<!md)[.]$", "", w["word"]))}</span>' for j, w in enumerate(g))
    cap_html.append(f'    <div id="cap-g{k}" class="cap-g clip" data-start="{s0:.2f}" data-duration="{e0 - s0:.2f}"><div id="cap-p{k}" class="cap-pill">{spans}</div></div>')

CAP = (HERE / "src/captions_head.html").read_text().replace("/*THEME*/", (HERE / "theme.css").read_text())
(HERE / "compositions/captions.html").write_text(CAP.replace("<!--GROUPS-->", "\n".join(cap_html)).replace("/*G*/[]", json.dumps(G)))

# ---------- index ----------
DURS = {"w1": 0.334, "w2": 0.417, "w5": 0.209, "w6": 0.25, "w8": 0.334, "typing": 0.95}
audio = []
for s in S:
    for n, (t, f, label) in enumerate(s["sfx"]):
        d = DURS.get(f, 0.048)
        audio.append((t, f'      <audio id="sfx-{s["id"]}-{n}" class="clip" src="assets/sfx/m15/{f}.wav" data-start="{max(0, t):.3f}" data-duration="{d}" data-track-index="{3 if f.startswith(("pop", "typing")) else 2}" data-volume="1"></audio><!-- {label} -->'))
audio.sort()
hosts = [f'      <div id="{s["id"]}" data-composition-id="{s["id"]}" data-composition-src="compositions/{s["id"]}.html" data-start="{s["start"]}" data-duration="{s["end"] - s["start"]:.3f}" data-track-index="1" data-track-kind="graphics" data-width="1080" data-height="1920" style="z-index:{s["z"]}"></div>' for s in S]
index = f"""<!doctype html>
<html lang="en" data-resolution="portrait" data-composition-variables='[{{"id":"arollOpacity","type":"number","label":"A-roll opacity (0 = plates only)","default":1,"min":0,"max":1,"step":1}}]'>
  <head>
    <meta charset="UTF-8" />
    <meta name="viewport" content="width=1080, height=1920" />
    <script src="https://cdn.jsdelivr.net/npm/gsap@3.15.0/dist/gsap.min.js"></script>
    <style>
      * {{ margin: 0; padding: 0; box-sizing: border-box; }}
      html, body {{ margin: 0; width: 1080px; height: 1920px; overflow: hidden; background: transparent; }}
    </style>
  </head>
  <body>
    <div id="root" data-composition-id="main" data-start="0" data-duration="{DUR}" data-width="1080" data-height="1920">
      <video id="a-roll" class="clip" src="assets/acut-norm.mp4" playsinline data-has-audio="true" data-start="0" data-duration="{DUR}" data-track-index="0"
        style="position: absolute; left: 0; top: 0; width: 1080px; height: 1920px; object-fit: cover; z-index: 1; opacity: var(--arollOpacity)"></video>
{chr(10).join(a for _, a in audio)}
{chr(10).join(hosts)}
      <div id="captions" data-composition-id="captions" data-composition-src="compositions/captions.html" data-start="0" data-duration="{t0:.3f}" data-track-index="4" data-track-kind="captions" data-width="1080" data-height="1920" style="z-index:5"></div>
    </div>
    <script>
      window.__timelines["main"] = gsap.timeline({{ paused: true }});
    </script>
  </body>
</html>
"""
(HERE / "index.html").write_text(index)
print(f"{len(S)} scenes, {len(G)} caption groups, {len(audio)} sfx")
for s in S:
    print(f"  {s['id']:10s} {s['start']:7.2f} to {s['end']:7.2f}")
