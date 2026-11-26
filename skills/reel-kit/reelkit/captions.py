"""Captions from the A-cut words. Styles:
  pills    groups of up to caption_words words (default 3), break on punctuation or a 0.35 s gap, active word in accent at 1.06x (default)
  oneword  one white word at a time, no pill
`keys` in reel.json stay accent for the whole group. Split windows move captions to y 902 in ink (alt)."""
import html, json, re
from .core import KIT, profile
from . import transcript as tx

DEFAULT_Y = {"pills": 1122, "oneword": 1330}
DEFAULT_WORDS = 3
clean = lambda w: html.escape(re.sub(r"[,?!.:;]+$", "", w.strip()))


def groups(words, style="pills", n=DEFAULT_WORDS):
    out, cur = [], []
    for i, w in enumerate(words):
        cur.append(w)
        nxt = words[i + 1] if i + 1 < len(words) else None
        if style == "oneword" or len(cur) >= n or re.search(r"[.,?!]$", w["w"]) or (nxt and nxt["start"] - w["end"] > 0.35):
            out.append(cur); cur = []
    if cur:
        out.append(cur)
    return out


def _timed(reel, style):
    n = int(reel.r.get("caption_words") or (profile().get("defaults") or {}).get("caption_words") or DEFAULT_WORDS)
    gs = groups(reel.words, style, n)
    D = reel.duration
    alt = [(p["s"], p["e"]) for p in reel.plates if p["type"] == "split"]
    rows = []
    hold = 0.0
    if reel.r.get("title_style") == "intro" and not reel.r.get("captions_during_title"):
        hold = reel.title_end - 0.05   # captions wait for a large intro title to leave
    for k, g in enumerate(gs):
        s0 = g[0]["start"]
        if s0 < hold:
            continue
        nx = gs[k + 1][0]["start"] if k + 1 < len(gs) else D - 0.05
        e0 = min(nx, g[-1]["end"] + 0.4, D - 0.05)
        win = [b for a, b in alt if a <= s0 < b]
        if win:
            e0 = min(e0, win[0])   # an ink word leaves with the card
        if e0 - s0 < 0.02 or s0 >= D:
            continue
        rows.append((k, g, round(s0, 2), round(e0, 2), bool(win)))
    return rows


def composition(reel, theme_css, style=None, y=None):
    style = style or reel.r.get("captions", "pills")
    style = "oneword" if style.startswith("one") else "pills"
    y = y or reel.r.get("caption_y") or DEFAULT_Y[style]
    G, rows = [], []
    for n, (k, g, s0, e0, alt) in enumerate(_timed(reel, style)):
        ws = [[round(w["start"], 2), round(w["end"], 2), 1 if tx.norm(w["w"]) in reel.keys else 0] for w in g]
        G.append({"s": s0, "e": e0, "w": ws})
        spans = "".join(f'<span id="cap-w{n}-{j}" class="cap-w{" cap-key" if ws[j][2] else ""}">{clean(w["w"])}</span>' for j, w in enumerate(g))
        rows.append(f'    <div id="cap-g{n}" class="cap-g clip{" alt" if alt else ""}" data-start="{s0:.2f}" data-duration="{e0 - s0:.2f}">'
                    f'<div id="cap-p{n}" class="cap-pill">{spans}</div></div>')
    t = (KIT / f"templates/captions_{style}.html").read_text()
    t = t.replace("/*THEME*/", theme_css).replace(f"/*TOP*/{DEFAULT_Y[style]}px", f"{y}px")
    return t.replace("<!--GROUPS-->", "\n".join(rows)).replace("/*G*/[]", json.dumps(G)), len(G)


def static(reel, t, style=None):
    """Caption HTML as it looks at time t (for the contact sheet)."""
    style = style or reel.r.get("captions", "pills")
    style = "oneword" if style.startswith("one") else "pills"
    rows = _timed(reel, style)
    row = next((r for r in rows if r[2] <= t < r[3]), None)
    if not row:
        return ""
    _, g, _, _, alt = row
    act = max([j for j, w in enumerate(g) if w["start"] <= t] or [0])
    ws = []
    for j, w in enumerate(g):
        on = j == act or tx.norm(w["w"]) in reel.keys
        ws.append(f'<span class="cap-w{" cap-on" if on and style == "pills" else ""}">{clean(w["w"])}</span>')
    y = reel.r.get("caption_y") or DEFAULT_Y[style]
    return f'<div class="cap cap-{style}{" alt" if alt else ""}" style="top: {902 if alt else y}px"><span>{"".join(ws)}</span></div>'


SHEET_CSS = """
.cap { position: absolute; left: 80px; right: 140px; height: 112px; display: flex; align-items: center; justify-content: center; z-index: 6; }
.cap-pills > span { display: inline-flex; gap: 24px; padding: 14px 28px; border-radius: 10px; background: var(--paper); border: 2px solid var(--line);
  box-shadow: 0 12px 30px var(--shadow); white-space: nowrap; }
.cap-pills .cap-w { font-family: "Display"; font-weight: var(--display-weight); font-size: 62px; line-height: 1.05; text-transform: var(--caption-case); color: var(--ink); }
.cap-pills .cap-on { color: var(--accent); transform: scale(1.06); display: inline-block; }
.cap-oneword .cap-w { font-family: "Body"; font-weight: 700; font-size: 88px; line-height: 1; color: var(--paper); text-shadow: 0 2px 6px rgba(0,0,0,.45), 0 0 18px rgba(0,0,0,.25); }
.cap.alt .cap-w { color: var(--ink); text-shadow: none; }
"""
