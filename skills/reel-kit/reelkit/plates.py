"""Plate library. Each plate type gives HTML (live for the build, static for the contact sheet), GSAP for the build,
and its SFX. Zones and the x 60 to 1020 column: talking-head/references/layout.md.

  card     {"mid": "Never skip a day."} or {"big": "2,300+", "sub": "days in a row"}       top from layout.card_top (cards.zone)
  counter  {"to": 2300, "suffix": "+", "sub": "days in a row", "land": 14.6}             counts up, pops on land
  phone    {"image": "raw/x.png", "zoom_at": "@streak-0.1", "zoom": 1.7, "origin": "28% 36%", "cut": false}
           zooms the screen content (scaling the phone pushes it above the top safe line). Put a "blur" scene under it.
  page     {"heading": "Copy this prompt", "file": "project/prompt.txt" | "text": "..."}  full-screen paper, mono text
  split    {"cutout": "work/cutout/seg-clean-g30.webm", "cut_at": 1.5, "slides": [...]}  A-roll shrinks into a frame at the
           bottom, the head breaks out (cutout layer), a card plays above. Slides: {"s","e", "image"|"video"|"text",
           "pos": "50% 50%", "label": "I was... at the beach", "kb": "in"|"out"|null, "type": true (typing text)}
  board    motion graphics built from items placed by their center (x, y) in frame px, each popping in at its own "at":
           {"items": [{"id": "em", "kind": "chip", "tag": "EMAIL", "text": "Re: kickoff", "x": 300, "y": 520, "r": -6, "at": "@emails",
                       "type": true, "drift": [-40, -30]}],
            "lines": [{"a": "hub", "b": "em", "at": "@wiki", "dash": true}],
            "gather_at": "@else", "gather_to": "box", "drift_at": "@place#2", "sheet_at": ["@slack", "@place#2+0.7"]}
           kinds: chip, accent, mono, row (tag + text + meta), search (typed query box), node, hub, box (target with sub),
           word (big white text, no box; "size" px, "color": accent|ink|paper|a CSS color), 
           me / ai (chat bubbles). Put a "blur" scene under a full-frame board; a chest board sits below the captions.
           sheet_at: extra contact-sheet frames, so each step of the motion is reviewed.
           "canvas": "top" lays a paper panel over the top (y 0 to "canvas_h", default 900) for the items: the split explainer look,
           speaker visible below.
  window   {"video": "raw/broll/x.mp4", "in": 2.0} or {"image": "raw/x.png"}, "x": 540, "y": 470, "w": 820, "h": 500,
           "r": -3, "enter": "pop"|"slide"|"cut", "pos": "50% 50%", "frame": "cutout" (a transparent PNG with no box: a soft
           shadow and a slow push; "fade": "bottom" softens an edge the source frame cut straight; make one with `npx hyperframes remove-background still.jpg -o still.png`)
           a clip or picture in a tilted card over the A-roll (which keeps playing). The build cuts the clip to
           assets/media/<plate>-win.mp4 (30 fps, -g 30). Place it over the top third or the center, on its word, for 1 to 2 s.
  motion   {"graphic": "bars-grow", "title": "Views by day", "items": [{"label": "Mon", "value": 34, "at": "@monday"}], "land": "@friday"}
           a ready-made animated chart, list, number, flow or comparison, drawn from its fields (motion.py, motion/catalog.json;
           `reelkit motion list` says when to use each). Put a "blur" scene under it.
"""
import html, json
from . import motion as M

CSS = """
.card { position: absolute; top: 1290px; left: 0; right: 0; margin: 0 auto; width: fit-content; max-width: 860px; padding: 22px 48px; border-radius: 14px;
  background: var(--paper); border: var(--card-border, 2px solid var(--line)); box-shadow: var(--card-shadow, 0 18px 40px var(--shadow)); text-align: center; color: var(--ink); z-index: 2; }
.card .big { font-family: "Display"; font-weight: var(--display-weight); font-size: 150px; line-height: 1; color: var(--accent); font-variant-numeric: tabular-nums; }
.card .mid { font-family: "Display"; font-weight: var(--display-weight); font-size: 76px; line-height: 1.05; }
.card .mid, .card .sub { text-wrap: balance; }
.card .sub { font-family: "Body"; font-weight: 700; font-size: 38px; line-height: 1.2; letter-spacing: .08em; text-transform: uppercase; color: var(--muted); margin-top: 8px; }
.phone { position: absolute; top: 250px; left: 240px; width: 600px; height: 1300px; border-radius: 64px; background: var(--ink); padding: 18px;
  box-shadow: 0 30px 70px rgba(0,0,0,.6); z-index: 2; }
.phone .scr { width: 100%; height: 100%; border-radius: 48px; overflow: hidden; background: var(--paper); }
.phone img { width: 100%; height: 100%; object-fit: cover; display: block; }
.page { position: absolute; inset: 0; background: var(--paper); z-index: 8; padding: 300px 90px 0; color: var(--ink); }
.page h2 { font-family: "Display"; font-weight: var(--display-weight); font-size: 64px; line-height: 1.05; margin-bottom: 36px; }
.page pre { font-family: "Mono"; font-size: 34px; line-height: 1.4; white-space: pre-wrap; background: #fff; border: 2px solid var(--line);
  border-radius: 14px; padding: 32px; }
.splitcard { position: absolute; left: 110px; top: 350px; width: 860px; height: 540px; border-radius: 36px; overflow: hidden; background: var(--dark);
  box-shadow: 0 18px 40px var(--shadow); z-index: 2; }
.bmed { position: absolute; inset: 0; width: 100%; height: 100%; object-fit: cover; }
.tslide { display: flex; align-items: center; justify-content: center; background: var(--dark); color: var(--paper);
  font-family: "Display"; font-weight: var(--display-weight); font-size: 120px; line-height: 1; }
.chip { position: absolute; left: 32px; bottom: 32px; padding: 12px 24px; border-radius: 10px; background: var(--paper); border: 2px solid var(--line);
  box-shadow: 0 10px 24px var(--shadow); font-family: "Body"; font-weight: 700; font-size: 42px; line-height: 1.1; color: var(--ink); white-space: nowrap; }
.board { position: absolute; inset: 0; z-index: 3; }
.board .canvas { position: absolute; left: 0; top: 0; width: 1080px; height: 900px; background: var(--paper); box-shadow: 0 10px 30px var(--shadow); }
.win { position: absolute; z-index: 3; border-radius: 18px; overflow: hidden; background: var(--dark);
  box-shadow: 0 24px 50px rgba(0,0,0,.45); }
.win > img, .win > video { position: absolute; inset: 0; width: 100%; height: 100%; object-fit: cover; }
.win.cut { background: none; border: 0; border-radius: 0; overflow: visible; box-shadow: none; }
.win.cut > img { object-fit: contain; filter: drop-shadow(0 22px 30px rgba(0,0,0,.45)); }
.bi { position: absolute; width: 0; height: 0; }
.bi > .in { position: absolute; box-sizing: border-box; transform: translate(-50%, -50%) rotate(var(--r, 0deg)); white-space: nowrap; color: var(--ink);
  background: var(--paper); border: 2px solid var(--line); border-radius: 16px; box-shadow: 0 16px 36px var(--shadow);
  font-family: "Body"; font-weight: 700; font-size: 44px; line-height: 1.1; padding: 18px 30px; }
.bi .tag { display: block; font-family: "Mono"; font-weight: 700; font-size: 24px; letter-spacing: .12em; color: var(--accent); margin-bottom: 6px; }
.bi .meta { display: block; font-family: "Body"; font-weight: 700; font-size: 26px; letter-spacing: .06em; text-transform: uppercase; color: var(--muted); margin-top: 6px; }
.bi.accent > .in { background: var(--accent); border-color: var(--accent); color: var(--paper); }
.bi.word { color: var(--paper); }
.bi.word > .in { background: none; border: 0; box-shadow: none; padding: 0; color: inherit; font-family: "Display";
  font-weight: var(--display-weight); font-size: var(--fs, 110px); line-height: .95; letter-spacing: -.01em;
  text-shadow: 0 0 2px rgba(0,0,0,.5), 0 6px 24px rgba(0,0,0,.55); }
.bi.mono > .in { font-family: "Mono"; font-size: 52px; }
.bi.row > .in { width: 780px; text-align: left; white-space: normal; }
.bi.search > .in { width: 780px; text-align: left; font-family: "Mono"; font-weight: 500; font-size: 42px; border-radius: 60px; padding: 26px 40px 26px 96px; }
.bi.search > .in::before { content: ""; position: absolute; left: 36px; top: 50%; width: 26px; height: 26px; margin-top: -19px; border: 5px solid var(--muted); border-radius: 50%; }
.bi.search > .in::after { content: ""; position: absolute; left: 62px; top: 50%; width: 5px; height: 16px; margin-top: 8px; background: var(--muted); transform: rotate(-45deg); }
.bi .caret { display: inline-block; width: 4px; height: 1em; margin-left: 4px; vertical-align: -0.12em; background: var(--accent); }
.bi.node > .in { font-family: "Display"; font-weight: var(--display-weight); font-size: 46px; border-radius: 60px; padding: 18px 34px; }
.bi.hub > .in { font-family: "Display"; font-weight: var(--display-weight); font-size: 72px; border-radius: 80px; padding: 26px 52px;
  background: var(--accent); border-color: var(--accent); color: var(--paper); }
.bi.box > .in { min-width: 520px; max-width: 860px; text-align: center; font-family: "Mono"; font-size: 54px; border-style: dashed; border-width: 4px; border-color: var(--accent); }
.bi.me > .in, .bi.ai > .in { width: max-content; max-width: 680px; white-space: normal; text-align: left; border-radius: 36px; font-size: 44px; line-height: 1.2; }
.bi.me > .in { background: var(--accent); border-color: var(--accent); color: var(--paper); border-bottom-right-radius: 8px; }
.bi.ai > .in { border-bottom-left-radius: 8px; }
.bi.art > .in { background: none; border: 0; box-shadow: none; padding: 0; text-align: center; }
.bi.art .lab { position: relative; z-index: 1; display: inline-block; margin-top: 18px; padding: 8px 26px; border-radius: 12px; background: var(--accent); color: var(--paper);
  font-family: "Body"; font-weight: 800; font-size: 40px; }
.art-pic { position: relative; width: 340px; height: 290px; margin: 0 auto; }
.sheet { position: absolute; box-sizing: border-box; background: var(--paper); border: 2px solid var(--line); border-radius: 10px; box-shadow: 0 14px 30px var(--shadow); overflow: hidden; }
.sheet .bar { height: 12px; border-radius: 6px; background: color-mix(in srgb, var(--muted) 35%, transparent); margin: 0 0 12px; }
.sheet .bar.h { height: 18px; background: var(--ink); width: 60%; margin-bottom: 18px; }
.sheet .bar.a { background: var(--accent); }
.sheet .fold { position: absolute; right: 0; top: 0; width: 44px; height: 44px; background: linear-gradient(225deg, var(--line) 50%, var(--paper) 50%); }
.sheet .mono { font-family: "Mono"; font-size: 22px; color: var(--ink); margin-bottom: 12px; letter-spacing: .04em; }
.sheet .chk { display: flex; align-items: center; gap: 10px; margin-bottom: 10px; }
.sheet .chk i { width: 20px; height: 20px; border: 3px solid var(--ink); border-radius: 4px; flex: none; }
.sheet .chk i.on { background: var(--accent); border-color: var(--accent); }
.sheet .chk .bar { margin: 0; flex: 1; }
.stamp { position: absolute; right: 18px; bottom: 26px; transform: rotate(-14deg); border: 4px solid var(--accent); border-radius: 8px; padding: 2px 12px;
  font-family: "Mono"; font-weight: 700; font-size: 26px; color: var(--accent); letter-spacing: .1em; }
.art-pic svg { position: static; width: 100%; height: 100%; }
.dg rect, .dg path, .dg line, .dg circle { fill: none; stroke: var(--ink); stroke-width: 4; stroke-linejoin: round; stroke-linecap: round; }
.dg .acc { stroke: var(--accent); }
.dg .fill { fill: var(--accent); stroke: var(--accent); }
.bp { background: var(--dark); border-color: var(--dark);
  background-image: linear-gradient(color-mix(in srgb, var(--paper) 10%, transparent) 2px, transparent 2px),
                    linear-gradient(90deg, color-mix(in srgb, var(--paper) 10%, transparent) 2px, transparent 2px);
  background-size: 28px 28px; }
.bp svg line, .bp svg path, .bp svg rect { fill: none; stroke: var(--paper); stroke-width: 5; stroke-linecap: square; }
.bp svg .thin { stroke-width: 2; }
.bp svg .acc { stroke: var(--accent); stroke-width: 3; }
.bp .tl { position: absolute; right: 14px; top: 4px; font-family: "Mono"; font-size: 20px; color: var(--paper); letter-spacing: .1em; }
.board > svg { position: absolute; left: 0; top: 0; width: 1080px; height: 1920px; overflow: visible; }
.board > svg line { stroke: var(--paper); stroke-width: 6; stroke-linecap: round; opacity: .9; filter: drop-shadow(0 2px 3px rgba(0,0,0,.55)); }
.board > svg line.dash { stroke-dasharray: .02 .03; }
.motion { position: absolute; inset: 0; z-index: 3; pointer-events: none; }
.motion .stage { position: absolute; left: 0; top: 0; width: 1080px; height: 1920px; }
#fshadow { position: absolute; left: 110px; top: 1220px; width: 860px; height: 640px; border-radius: 44px; box-shadow: 0 18px 40px var(--shadow); z-index: 0; opacity: 0; }
"""

# split layout: the A-roll scales to 0.8 at (108, 640) and is clipped to the frame x 110 to 970, y 1220 to 1860
SPLIT = {"sx": 108, "sy": 640, "s": 0.8, "d": 0.35, "full": "inset(0px 0px 0px 0px round 0px)",
         "clip": "inset(725px 2.5px 395px 2.5px round 55px)", "head_clip": "inset(0px 0px 1195px 0px)"}

esc = html.escape


def _card_inner(p, static):
    if p["type"] == "counter":
        num = f"{p['to']:,}{p.get('suffix', '')}" if static else "0"
        return f'<div id="{p["id"]}-num" class="big">{num}</div>' + (f'<div class="sub">{esc(p["sub"])}</div>' if p.get("sub") else "")
    out = ""
    if p.get("big"):
        out += f'<div class="big">{esc(p["big"])}</div>'
    if p.get("mid"):
        out += f'<div class="mid">{esc(p["mid"])}</div>'
    if p.get("sub"):
        out += f'<div class="sub">{esc(p["sub"])}</div>'
    return out


def _bars(n, w=(92, 80, 96, 70, 88, 60)):
    return "".join(f'<div class="bar" style="width: {w[k % len(w)]}%"></div>' for k in range(n))


ART = {
    # a fanned stack of documents
    "docs": ('<div class="sheet" style="left: 40px; top: 30px; width: 200px; height: 250px; padding: 28px 22px; transform: rotate(-10deg)">'
             f'<div class="bar h"></div>{_bars(6)}</div>'
             '<div class="sheet" style="left: 100px; top: 20px; width: 200px; height: 250px; padding: 28px 22px; transform: rotate(7deg)">'
             f'<div class="bar h"></div>{_bars(6)}</div>'
             '<div class="sheet" style="left: 70px; top: 30px; width: 200px; height: 250px; padding: 28px 22px">'
             f'<div class="fold"></div><div class="bar h"></div>{_bars(7)}</div>'),
    # one spec sheet: mono header, sections, checklist, approved stamp
    "spec": ('<div class="sheet" style="left: 60px; top: 0; width: 220px; height: 290px; padding: 22px 20px">'
             '<div class="fold"></div><div class="mono">SPEC v2</div><div class="bar a" style="width: 50%"></div>'
             f'{_bars(2)}<div class="chk"><i class="on"></i><div class="bar"></div></div>'
             '<div class="chk"><i class="on"></i><div class="bar" style="width: 70%"></div></div>'
             '<div class="chk"><i></i><div class="bar" style="width: 85%"></div></div>'
             '<div class="stamp">APPROVED</div></div>'),
    # a stack of diagram cards, the top one a flowchart
    "diagrams": ('<div class="sheet" style="left: 64px; top: 0; width: 250px; height: 240px"></div>'
                 '<div class="sheet" style="left: 44px; top: 22px; width: 250px; height: 240px"></div>'
                 '<div class="sheet" style="left: 24px; top: 44px; width: 250px; height: 240px">'
                 '<svg class="dg" viewBox="0 0 250 240"><rect x="85" y="20" width="80" height="44" rx="8"/>'
                 '<line x1="125" y1="64" x2="125" y2="96"/><path d="M125 96 L160 122 L125 148 L90 122 Z" class="acc"/>'
                 '<line x1="90" y1="122" x2="55" y2="122"/><line x1="55" y1="122" x2="55" y2="168"/>'
                 '<line x1="160" y1="122" x2="195" y2="122"/><line x1="195" y1="122" x2="195" y2="168"/>'
                 '<rect x="20" y="168" width="70" height="44" rx="8"/><rect x="160" y="168" width="70" height="44" rx="8" class="fill"/>'
                 '</svg></div>'),
    # a building floor plan, blueprint style: walls, door swing, a dimension line
    "plan": ('<div class="sheet bp" style="left: 10px; top: 10px; width: 320px; height: 270px">'
             '<svg viewBox="0 0 320 270"><rect x="30" y="30" width="260" height="190"/>'
             '<line x1="160" y1="30" x2="160" y2="120"/><line x1="30" y1="120" x2="110" y2="120"/>'
             '<line x1="200" y1="120" x2="290" y2="120"/><line x1="160" y1="160" x2="160" y2="220"/>'
             '<path class="thin" d="M110 120 A50 50 0 0 1 160 70"/>'
             '<line class="acc" x1="30" y1="244" x2="290" y2="244"/><line class="acc" x1="30" y1="236" x2="30" y2="252"/>'
             '<line class="acc" x1="290" y1="236" x2="290" y2="252"/>'
             '</svg><div class="tl">PLAN A-1</div></div>'),
}


TYPE_CPS = 0.045   # seconds per typed character


def _btext(it, t):
    """Item text, cut to what has been typed by t (static), or empty for the live build when typed."""
    txt = it.get("text", "")
    if not it.get("type"):
        return esc(txt), ""
    if t is None:
        return "", '<span class="caret"></span>'
    n = max(0, min(len(txt), int((t - it["at"] - 0.15) / TYPE_CPS)))
    return esc(txt[:n]), '<span class="caret"></span>' if n < len(txt) or it.get("kind") == "search" else ""


def _board_html(p, static, t):
    items, lines = p.get("items", []), p.get("lines", [])
    pos = {it["id"]: it for it in items if "id" in it}
    gathered = static and "gather_at" in p and t >= p["gather_at"] + 0.55
    drifted = static and "drift_at" in p and t >= p["drift_at"] + 0.6
    svg = ""
    for k, ln in enumerate(lines):
        a, b = pos[ln["a"]], pos[ln["b"]]
        off = 0 if not static else max(0.0, 1 - (t - ln["at"]) / 0.45)
        if static and t < ln["at"]:
            continue
        cls = ' class="dash"' if ln.get("dash") else ""
        da = "" if ln.get("dash") else f' stroke-dasharray="1" stroke-dashoffset="{1 if not static else off:.3f}"'
        op = ' style="opacity: 0"' if (not static and ln.get("dash")) else ""
        svg += f'<line id="{p["id"]}-l{k}"{cls} pathLength="1"{da}{op} x1="{a["x"]}" y1="{a["y"]}" x2="{b["x"]}" y2="{b["y"]}"/>'
    out = f'<svg viewBox="0 0 1080 1920">{svg}</svg>' if svg else ""
    for k, it in enumerate(items):
        if static and (t < it["at"] or ("until" in it and t >= it["until"] + 0.2)):
            continue
        if gathered and it.get("id") != p.get("gather_to") and not it.get("stay"):
            continue
        kind = it.get("kind", "chip")
        x, y = it["x"], it["y"]
        if drifted and it.get("drift"):
            x, y = x + it["drift"][0], y + it["drift"][1]
        txt, caret = _btext(it, t if static else None)
        tag = f'<span class="tag">{esc(it["tag"])}</span>' if it.get("tag") else ""
        meta = f'<span class="meta">{esc(it["meta"])}</span>' if it.get("meta") else ""
        op = "" if static else "opacity: 0; "
        col = {"accent": "var(--accent)", "ink": "var(--ink)", "paper": "var(--paper)"}.get(it.get("color"), it.get("color"))
        r = ";".join(x for x in (f'--r: {it["r"]}deg' if it.get("r") else "", f'--fs: {it["size"]}px' if it.get("size") else "",
                                 f'color: {col}' if col else "") if x)
        r = f' style="{r}"' if r else ""
        if kind == "art":   # a drawn picture (ART) with an accent label under it
            body = f'<div class="art-pic">{ART[it["art"]]}</div><span class="lab" id="{p["id"]}-i{k}-t">{txt}</span>'
        else:
            body = f'{tag}<span id="{p["id"]}-i{k}-t">{txt}</span>{caret}{meta}'
        out += f'<div id="{p["id"]}-i{k}" class="bi {kind}" style="{op}left: {x}px; top: {y}px"><div class="in" data-layout-allow-overlap{r}>{body}</div></div>'
    hide = "" if static else ' style="opacity: 0"'
    if p.get("canvas") == "top":
        out = f'<div class="canvas" style="height: {p.get("canvas_h", 900)}px"></div>' + out
    return f'<div id="{p["id"]}" class="board"{hide}>{out}</div>'


def _board_js(p):
    i, s, e = p["id"], p["s"], p["e"]
    items = p.get("items", [])
    idx = {it["id"]: k for k, it in enumerate(items) if "id" in it}
    out = [f'tl.set("#{i}", {{ opacity: 1 }}, {s});', f'tl.to("#{i}", {{ opacity: 0, duration: 0.3, ease: "power2.in" }}, {e - 0.3:.3f});']
    for k, it in enumerate(items):
        sel = f"#{i}-i{k}"
        if it.get("enter") == "none":   # on screen from its first frame (a title on frame 0 is the thumbnail)
            out.append(f'tl.set("{sel}", {{ opacity: 1 }}, {it["at"]:.3f});')
        else:
            out.append(f'tl.fromTo("{sel}", {{ opacity: 0, scale: 0.6, transformOrigin: "0 0" }}, {{ opacity: 1, scale: 1, duration: 0.32, ease: "back.out(2)" }}, {it["at"]:.3f});')
        if it.get("type"):
            T = it.get("text", "")
            out.append(f'(() => {{ const T = {json.dumps(T)}; for (let c = 0; c <= T.length; c++) '
                       f'tl.set("{sel}-t", {{ textContent: T.slice(0, c) }}, {it["at"] + 0.15:.3f} + c * {TYPE_CPS}); }})();')
        if "until" in it:
            out.append(f'tl.to("{sel}", {{ opacity: 0, y: -40, duration: 0.25, ease: "power2.in" }}, {it["until"]:.3f});')
        if it.get("drift") and "drift_at" in p:
            dx, dy = it["drift"]
            out.append(f'tl.to("{sel}", {{ x: {dx}, y: {dy}, duration: 0.6, ease: "power2.out" }}, {p["drift_at"]:.3f});')
    for k, ln in enumerate(p.get("lines", [])):
        if ln.get("dash"):
            out.append(f'tl.to("#{i}-l{k}", {{ opacity: 0.9, duration: 0.3 }}, {ln["at"]:.3f});')
        else:
            out.append(f'tl.to("#{i}-l{k}", {{ attr: {{ "stroke-dashoffset": 0 }}, duration: 0.45, ease: "power2.out" }}, {ln["at"]:.3f});')
    if "gather_at" in p:
        tgt = items[idx[p["gather_to"]]]
        for k, it in enumerate(items):
            if k == idx[p["gather_to"]] or it.get("stay"):
                continue
            dx, dy = tgt["x"] - it["x"], tgt["y"] - it["y"]
            out.append(f'tl.to("#{i}-i{k}", {{ x: {dx}, y: {dy}, scale: 0.25, opacity: 0, duration: 0.5, ease: "power2.in" }}, {p["gather_at"] + 0.04 * k:.3f});')
        out.append(f'tl.fromTo("#{i}-i{idx[p["gather_to"]]}", {{ scale: 1 }}, {{ scale: 1.08, duration: 0.12, yoyo: true, repeat: 1 }}, {p["gather_at"] + 0.5:.3f});')
    return out


def _board_sfx(p):
    ev = [(p["s"] - 0.08, "w8"), (p["e"] - 0.15, "w1")]
    n = 0
    for it in sorted(p.get("items", []), key=lambda x: x["at"]):
        if it.get("sfx") is False:
            pass
        elif it.get("sfx"):   # per-item override, e.g. "w6" for a hub that should land bigger than a pop
            ev.append((it["at"] - 0.02, it["sfx"]))
        elif it.get("enter") == "none":
            pass
        elif abs(it["at"] - p["s"]) > 0.15:   # the opening whoosh covers items that land with the board
            ev.append((it["at"], f"pop{min(n, 4)}")); n += 1
        if it.get("type"):
            ev.append((it["at"] + 0.13, "typing"))
    if "gather_at" in p:
        ev.append((p["gather_at"] - 0.02, "w6"))
    if "drift_at" in p:
        ev.append((p["drift_at"] - 0.02, "w6"))
    return ev


def css(reel):
    """Plate CSS; reel.json "card_y" moves the cards (e.g. under a title band)."""
    return CSS + (f"\n.card {{ top: {reel.r['card_y']}px; }}" if reel.r.get("card_y") else "")


def asset(p, key, assets, reel=None):
    """Map a source path to its project asset path (the build copies it there); on the sheet, the file itself."""
    if assets is not None:
        return assets.get(p[key], p[key])
    return reel.path(p[key]).resolve().as_uri() if reel is not None else "../" + p[key]


def html_for(p, reel, static=False, t=None, assets=None, grab=None):
    hide = "" if static else ' style="opacity: 0"'
    if p["type"] in ("card", "counter"):
        from .layout import card_top
        st = f'top: {card_top(reel, p)}px' + ("" if static else "; opacity: 0")
        return f'<div id="{p["id"]}" class="card" style="{st}">{_card_inner(p, static)}</div>'
    if p["type"] == "phone":
        z = ""
        if static and "zoom_at" in p and t is not None and t >= p["zoom_at"]:
            z = f' style="transform: scale({p.get("zoom", 1.7)}); transform-origin: {p.get("origin", "50% 50%")}"'
        elif not static:
            z = f' style="transform-origin: {p.get("origin", "50% 50%")}"'
        return f'<div id="{p["id"]}" class="phone"{hide}><div class="scr"><img id="{p["id"]}-img" src="{asset(p, "image", assets, reel)}"{z}></div></div>'
    if p["type"] == "page":
        text = p.get("text") or reel.path(p["file"]).read_text()
        return f'<div id="{p["id"]}" class="page"{hide}><h2>{esc(p.get("heading", ""))}</h2><pre>{esc(text)}</pre></div>'
    if p["type"] == "board":
        return _board_html(p, static, t)
    if p["type"] == "motion":
        return M.html_for(p, reel, static, t)
    if p["type"] == "split":
        slides = p["slides"]
        if static:
            sl = next((s for s in slides if s["s"] <= t < s["e"]), slides[0])
            slides = [sl]
        med = []
        for k, sl in enumerate(slides):
            sid = f'{p["id"]}-s{k}' if not static else f'{p["id"]}-st'
            timing = "" if static else f' data-start="{sl["s"]}" data-duration="{sl["e"] - sl["s"]:.3f}"'
            cls = lambda extra="": f' class="{"" if static else "clip "}bmed{extra}"{timing}'
            pos = f' style="object-position: {sl.get("pos", "50% 50%")}"'
            if "text" in sl:
                txt = "" if (sl.get("type") and not static) else esc(sl["text"])
                med.append(f'<div id="{sid}"{cls(" tslide")}><span id="{sid}-t">{txt}</span></div>')
            elif "video" in sl and static and grab:   # a screenshot can't decode video: use a grabbed frame
                med.append(f'<img id="{sid}"{cls()} src="{grab(sl["video"], sl.get("in", 0) + (t - sl["s"]))}"{pos}>')
            elif "video" in sl:
                med.append(f'<video id="{sid}"{cls()} src="{asset(sl, "video", assets, reel)}" muted playsinline data-media-start="{sl.get("in", 0)}"{pos}></video>')
            else:
                med.append(f'<img id="{sid}"{cls()} src="{asset(sl, "image", assets, reel)}"{pos}>')
            if sl.get("label"):
                side = ' style="left: auto; right: 32px"' if sl.get("label_side") == "right" else ""
                lc = f' class="clip chip" data-start="{sl["s"]}" data-duration="{sl["e"] - sl["s"]:.3f}"' if not static else ' class="chip"'
                med.append(f'<div id="{sid}-l"{lc}{side}>{esc(sl["label"])}</div>')
        return f'<div id="{p["id"]}" class="splitcard"{hide}>{"".join(med)}</div>'
    if p["type"] == "window":
        w, h = p.get("w", 820), p.get("h", 500)
        box = (f'left: {p.get("x", 540) - w // 2}px; top: {p.get("y", 470) - h // 2}px; width: {w}px; height: {h}px; '
               f'transform: rotate({p.get("r", 0)}deg)' + ("" if static else "; opacity: 0"))
        pos = f' style="object-position: {p.get("pos", "50% 50%")}"'
        if "video" in p and static and grab:
            med = f'<img src="{grab(p["video"], p.get("in", 0) + (t - p["s"]))}"{pos}>'
        elif "video" in p:
            med = (f'<video id="{p["id"]}-v" class="clip" src="{(assets or {}).get(p["id"] + ":win", "../" + p["video"])}" muted playsinline '
                   f'data-media-start="0" data-start="{p["s"]}" data-duration="{p["e"] - p["s"]:.3f}"{pos}></video>')
        else:
            med = f'<img id="{p["id"]}-img" src="{asset(p, "image", assets, reel)}"{pos}>'
        cls = "win cut" if p.get("frame") == "cutout" else "win"
        if p.get("fade") == "bottom":   # a cutout cut off by its source frame: fade the straight edge out
            med = med.replace("<img ", '<img style="-webkit-mask-image: linear-gradient(to bottom, #000 62%, transparent); mask-image: linear-gradient(to bottom, #000 62%, transparent)" ', 1)
        return f'<div id="{p["id"]}" class="{cls}" style="{box}">{med}</div>'
    raise ValueError(p["type"])


def js_for(p):
    """GSAP lines for the main timeline (helpers IN/OUT defined in the build)."""
    i, s, e = p["id"], p["s"], p["e"]
    out = []
    if p["type"] in ("card", "counter"):
        out += [f'IN("#{i}", {s});', f'OUT("#{i}", {e - 0.3:.3f});']
        if p["type"] == "counter":
            land = p.get("land", s + 1.8)
            out.append(f'(() => {{ const n = {{ v: 0 }}, el = document.getElementById("{i}-num"); '
                       f'tl.to(n, {{ v: {p["to"]}, duration: {max(0.3, land - s - 0.15):.2f}, ease: "power2.out", onUpdate: () => {{ '
                       f'el.textContent = Math.round(n.v).toLocaleString("en-US") + (n.v >= {p["to"]} - 0.5 ? {json.dumps(p.get("suffix", ""))} : ""); }} }}, {s + 0.15:.3f}); }})();')
            out.append(f'tl.fromTo("#{i}-num", {{ scale: 1 }}, {{ scale: 1.08, duration: 0.1, yoyo: true, repeat: 1, ease: "power2.out" }}, {land});')
    elif p["type"] == "phone":
        if p.get("cut"):
            out += [f'tl.set("#{i}", {{ opacity: 1 }}, {s});', f'tl.set("#{i}", {{ opacity: 0 }}, {e});']
        else:
            out += [f'tl.fromTo("#{i}", {{ opacity: 0, y: 320 }}, {{ opacity: 1, y: 0, duration: 0.45, ease: "power4.out" }}, {s});',
                    f'tl.to("#{i}", {{ opacity: 0, y: 320, duration: 0.3, ease: "power2.in" }}, {e - 0.3:.3f});']
        if "zoom_at" in p:
            out.append(f'tl.fromTo("#{i}-img", {{ scale: 1 }}, {{ scale: {p.get("zoom", 1.7)}, duration: 0.6, ease: "power3.inOut" }}, {p["zoom_at"]});')
    elif p["type"] == "page":
        out += [f'tl.fromTo("#{i}", {{ opacity: 1, y: 1920 }}, {{ opacity: 1, y: 0, duration: 0.5, ease: "power4.out" }}, {s});',
                f'tl.to("#{i}", {{ y: 1920, duration: 0.4, ease: "power2.in" }}, {e - 0.4:.3f});']
    elif p["type"] == "board":
        out += _board_js(p)
    elif p["type"] == "motion":
        out += M.js_for(p)
    elif p["type"] == "window":
        r, how = p.get("r", 0), p.get("enter", "pop")
        if how == "cut":
            out += [f'tl.set("#{i}", {{ opacity: 1 }}, {s});', f'tl.set("#{i}", {{ opacity: 0 }}, {e});']
        else:
            frm = (f'{{ opacity: 0, scale: 0.55, rotation: {r} }}' if how == "pop" else f'{{ opacity: 0, y: -260, rotation: {r} }}')
            to = (f'{{ opacity: 1, scale: 1, rotation: {r}, duration: 0.3, ease: "back.out(1.8)" }}' if how == "pop"
                  else f'{{ opacity: 1, y: 0, rotation: {r}, duration: 0.35, ease: "power3.out" }}')
            out += [f'tl.fromTo("#{i}", {frm}, {to}, {s});',
                    f'tl.to("#{i}", {{ opacity: 0, scale: 0.9, duration: 0.16, ease: "power2.in" }}, {e - 0.16:.3f});']
        if p.get("frame") == "cutout" and "image" in p:   # a still keeps moving: a slow push while it's up
            out.append(f'tl.fromTo("#{i}-img", {{ scale: 1 }}, {{ scale: 1.08, duration: {e - s:.3f}, ease: "none" }}, {s});')
    elif p["type"] == "split":
        S = SPLIT
        c = f"#{i}-cut"
        out.append(f'''tl.set("{c}", {{ opacity: 0 }}, 0);
      tl.set("{c}", {{ opacity: 1 }}, {s});
      tl.to(["#a-roll", "{c}"], {{ x: {S["sx"]}, y: {S["sy"]}, scale: {S["s"]}, duration: {S["d"]}, ease: "power2.inOut" }}, {s});
      tl.to("#a-roll", {{ clipPath: "{S["clip"]}", duration: {S["d"]}, ease: "power2.inOut" }}, {s});
      tl.to("#fshadow", {{ opacity: 1, duration: {S["d"]}, ease: "power2.inOut" }}, {s});
      tl.fromTo("#{i}", {{ opacity: 0, scale: 0.9, y: -30 }}, {{ opacity: 1, scale: 1, y: 0, duration: 0.3, ease: "back.out(1.6)" }}, {s + 0.15:.3f});
      tl.to("#{i}", {{ opacity: 0, scale: 0.92, y: -30, duration: 0.22, ease: "power2.in" }}, {e});
      tl.to(["#a-roll", "{c}"], {{ x: 0, y: 0, scale: 1, duration: {S["d"]}, ease: "power2.inOut" }}, {e});
      tl.to("#a-roll", {{ clipPath: "{S["full"]}", duration: {S["d"]}, ease: "power2.inOut" }}, {e});
      tl.to("#fshadow", {{ opacity: 0, duration: {S["d"]}, ease: "power2.inOut" }}, {e});
      tl.set("{c}", {{ opacity: 0 }}, {e + S["d"]:.3f});''')
        for k, sl in enumerate(p["slides"]):
            sid, du = f"{i}-s{k}", sl["e"] - sl["s"]
            if sl.get("kb") == "out":   # pull back to land on the framing
                out.append(f'tl.fromTo("#{sid}", {{ scale: 1.10, transformOrigin: "{sl.get("kb_origin", "30% 50%")}" }}, {{ scale: 1.0, duration: {du:.3f}, ease: "power1.out" }}, {sl["s"]});')
            elif sl.get("kb"):
                out.append(f'tl.fromTo("#{sid}", {{ scale: 1.0 }}, {{ scale: 1.12, duration: {du:.3f}, ease: "none" }}, {sl["s"]});')
            if sl.get("label"):
                out.append(f'tl.fromTo("#{sid}-l", {{ opacity: 0, y: 16, scale: 0.9 }}, {{ opacity: 1, y: 0, scale: 1, duration: 0.22, ease: "back.out(2)" }}, {sl["s"] + 0.12:.3f});')
            if sl.get("type") and "text" in sl:
                out.append(f'(() => {{ const T = {json.dumps(sl["text"])}; for (let c = 0; c <= T.length; c++) '
                           f'tl.set("#{sid}-t", {{ textContent: T.slice(0, c) }}, {sl["s"] + 0.3:.3f} + c * 0.13); }})();')
    return out


def sfx_for(p):
    """(time, sfx) for a plate: a whoosh on every enter and exit; w6 on a mid-plate change; pops and typing."""
    s, e, t = p["s"], p["e"], p["type"]
    if p.get("sfx") is False:
        return []
    if t == "phone" and p.get("cut"):
        return []
    if t == "board":
        return _board_sfx(p)
    if t == "motion":
        return M.sfx_for(p)
    if t == "window":
        how = p.get("enter", "pop")
        return [] if how == "cut" else [(s - 0.03, "pop2" if how == "pop" else "w8")]
    ev = [(s - 0.08, "w8" if t != "split" else "w1"), (e + (0.15 - 0.3 if t != "split" else -0.08), "w1")]
    if t == "counter":
        ev.append((p.get("land", s + 1.8), "pop3"))
    if t == "phone" and "zoom_at" in p:
        ev.append((p["zoom_at"] - 0.02, "w6"))
    if t == "page":
        ev = [(s - 0.1, "w8"), (e - 0.4, "w1")]
    if t == "split":
        n = 0
        for k, sl in enumerate(p["slides"]):
            if k:
                ev.append((sl["s"] - 0.06, "w6"))
            if sl.get("label"):
                ev.append((sl["s"] + 0.12, f"pop{min(n, 4)}")); n += 1
            if sl.get("type"):
                ev.append((sl["s"] + 0.28, "typing"))
    return ev
