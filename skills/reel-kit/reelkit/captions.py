"""Captions stage: the A-cut words -> work/captions/captions.json (groups, word timings, style) + <slug>.srt.
The build and the contact sheet only draw captions.json; when it's missing they make the same groups in memory.

Styles (settings and defaults: skills/reel-captions/SKILL.md):
  word-pop  groups of up to max_words (3), the spoken word pops in the highlight color (was "pills")
  one-word  one word at a time, white with an outline (was "oneword")
  line      a phrase per caption on 1 or 2 lines, no word animation
  karaoke   the phrase stays, each word takes the highlight color as it is spoken
  none      nothing burned in (the SRT is still written when delivery asks for it)
Groups break on max_words, on . , ? ! and on a 0.35 s gap. `keys` in reel.json stay in the highlight color.
At build time captions wait for an intro title to leave, and split windows move them to y 902 in ink."""
import html, json, re, time
from .core import KIT, STATE, THR, W, die, dump, load, profile, theme_name
from . import transcript as tx

STYLES = ("word-pop", "one-word", "line", "karaoke", "none")
ALIAS = {"pills": "word-pop", "pill": "word-pop", "wordpop": "word-pop", "oneword": "one-word", "one": "one-word", "lines": "line"}
CLS = {"word-pop": "cap-pills", "one-word": "cap-oneword", "line": "cap-line", "karaoke": "cap-karaoke"}
PER_STYLE = {   # case None = the theme's caption_case
    "word-pop": {"max_words": 3, "max_lines": 1, "frame": "box", "font": "display", "size": 62, "case": None},
    "one-word": {"max_words": 1, "max_lines": 1, "frame": "stroke", "font": "body", "size": 88, "case": "as-spoken"},
    "line": {"max_words": 8, "max_lines": 2, "frame": "box", "font": "body", "size": 54, "case": "as-spoken"},
    "karaoke": {"max_words": 6, "max_lines": 2, "frame": "stroke", "font": "display", "size": 60, "case": None},
}
PER_STYLE["none"] = PER_STYLE["word-pop"]
CASE = {"as-spoken": "none", "none": "none", "upper": "uppercase", "uppercase": "uppercase", "lower": "lowercase", "lowercase": "lowercase"}
DELIVERY = ("burned", "srt", "both")
FILLERS = {"um", "umm", "uh", "uhh", "uhm", "erm", "er", "ah", "hmm", "mm", "mhm"}
clean = lambda w: html.escape(re.sub(r"[,?!.:;]+$", "", w.strip()))


# ---------- settings ----------

def _theme_json(name):
    for d in (STATE / "themes", THR / "themes"):
        if (d / f"{name}.json").exists():
            return load(d / f"{name}.json")
    return {}


def settings(r=None, style=None):
    """Caption settings, later wins: per-style defaults < theme < profile < style.json < reel.json. A source sets them as
    "captions": "<style>" or {"style", "case", "max_words", ...}; "caption_words" is an alias of max_words.
    Position is not here: it comes from layout.captions (layout.caption_box). style= forces a style with its own
    defaults (the preview strip)."""
    r = r or {}
    pr = profile()
    th = _theme_json(theme_name(r))
    c = {}
    from .style import value
    for cap, words in ((th.get("captions"), None), (pr.get("captions"), (pr.get("defaults") or {}).get("caption_words")),
                       (value(r, "captions"), None), (r.get("captions"), r.get("caption_words"))):
        if words:
            c["max_words"] = words
        if isinstance(cap, str):
            c["style"] = cap
        elif isinstance(cap, dict):
            c.update({k: v for k, v in cap.items() if v is not None})
    st = str(style or c.get("style") or "word-pop").lower()
    st = ALIAS.get(st, st)
    if st not in STYLES:
        die(f"caption style {st!r}: use {', '.join(STYLES)}")
    if style:        # a forced style keeps only the settings that aren't per style
        c = {k: v for k, v in c.items() if k not in ("max_words", "max_lines", "frame", "size", "font")}
    s = {"highlight": None, "delivery": "both", "fillers": "shown", **PER_STYLE[st], **c, "style": st}
    s["max_words"], s["max_lines"] = max(1, int(s["max_words"])), max(1, min(2, int(s["max_lines"])))
    if st == "one-word":
        s["max_words"] = 1
    for k, ok in (("delivery", DELIVERY), ("fillers", ("shown", "hidden")), ("frame", ("box", "stroke"))):
        if s[k] not in ok:
            die(f"captions {k} {s[k]!r}: use {', '.join(ok)}")
    if s["case"] is not None and s["case"] not in CASE:
        die(f"captions case {s['case']!r}: use as-spoken, upper or lower")
    if s["highlight"] and not re.fullmatch(r"[#\w(),.% -]+", str(s["highlight"])):
        die(f"captions highlight {s['highlight']!r}: use a CSS color like #E63B2E")
    return s


def _height(s, nlines):
    """Box height of a group: 112 for one line (today's band), taller for two."""
    return max(112, round(nlines * s["size"] * 1.05 + 4 * (nlines - 1) + (32 if s["frame"] == "box" else 0)))


# ---------- groups ----------

def spoken(words, fixes=None, hide_fillers=False):
    """The words a caption shows: word_fixes applied ({"Cloud": "Claude"}, punctuation kept), fillers dropped when hidden."""
    # a key with a space joins words ({"tail scale": "Tailscale"}): one word, first start to last end
    phrases = sorted(((k.lower().split(), v) for k, v in (fixes or {}).items() if " " in k), key=lambda x: -len(x[0]))
    if phrases:
        merged, i = [], 0
        while i < len(words):
            for ks, v in phrases:
                seg = words[i:i + len(ks)]
                if [re.sub(r"[^\w'-]", "", w["w"]).lower() for w in seg] == ks:
                    tail = re.sub(r"^[\w'-]+", "", seg[-1]["w"])      # keep the last word's punctuation
                    merged.append({"w": v + tail, "start": seg[0]["start"], "end": seg[-1]["end"]}); i += len(ks)
                    break
            else:
                merged.append(words[i]); i += 1
        words = merged
    out = []
    for w in words:
        t = w["w"]
        core = re.sub(r"[^\w'-]", "", t)
        if fixes and core in fixes:
            t = t.replace(core, fixes[core])
        if hide_fillers and tx.norm(t) in FILLERS:
            continue
        out.append({"w": t, "start": w["start"], "end": w["end"]})
    return out


def groups(words, style="word-pop", n=3):
    out, cur = [], []
    for i, w in enumerate(words):
        cur.append(w)
        nxt = words[i + 1] if i + 1 < len(words) else None
        punct = re.search(r"[.?!]$", w["w"]) or (re.search(r",$", w["w"]) and (style != "line" or len(cur) >= 3))
        if style == "one-word" or len(cur) >= n or punct or (nxt and nxt["start"] - w["end"] > 0.35):
            out.append(cur); cur = []
    if cur:
        out.append(cur)
    return out


def _lines(ws, max_lines):
    """Word counts per line: one line, or two split near half the characters."""
    total = sum(len(w["w"]) + 1 for w in ws)
    if max_lines < 2 or len(ws) < 2 or total <= 24:
        return [len(ws)]
    acc, best = 0, (total, 1)
    for k, w in enumerate(ws[:-1], 1):
        acc += len(w["w"]) + 1
        best = min(best, (abs(acc - total / 2), k))
    return [best[1], len(ws) - best[1]]


def make(reel, s=None):
    """captions.json content for a Reel (not written)."""
    s = s or settings(reel.r)
    ws = spoken(reel.words, reel.r.get("word_fixes"), s["fillers"] == "hidden")
    gs = groups(ws, s["style"], s["max_words"])
    from .layout import caption_box
    D = reel.duration
    box = {n: caption_box(reel, _height(s, n)) for n in (1, 2)}     # lower captions keep their bottom edge
    s.update(position=box[1]["position"], y=box[1]["y"], x=box[1]["x"], width=box[1]["w"])
    out = []
    for k, g in enumerate(gs):
        s0 = g[0]["start"]
        nx = gs[k + 1][0]["start"] if k + 1 < len(gs) else D - 0.05
        e0 = min(nx, g[-1]["end"] + 0.4, D - 0.05)
        if e0 - s0 < 0.02 or s0 >= D:
            continue
        out.append({"s": round(s0, 3), "e": round(e0, 3), "text": " ".join(w["w"] for w in g),
                    "words": [{"w": w["w"], "s": round(w["start"], 3), "e": round(w["end"], 3)} for w in g],
                    "lines": _lines(g, s["max_lines"])})
        b = box[len(out[-1]["lines"])]
        out[-1].update(x=b["x"], y=b["y"], w=b["w"], h=b["h"])
    burned = s["style"] != "none" and s["delivery"] != "srt"
    return {"made": time.strftime("%Y-%m-%d %H:%M:%S"), "duration": D, "style": s, "burned": burned,
            "srt": s["delivery"] != "burned", "groups": out}


def _ts(t):
    ms = int(round(t * 1000))
    return f"{ms // 3600000:02d}:{ms // 60000 % 60:02d}:{ms // 1000 % 60:02d},{ms % 1000:03d}"


def srt(doc):
    cues = []
    for n, g in enumerate(doc["groups"], 1):
        ws, lines, j = [w["w"] for w in g["words"]], [], 0
        for c in g.get("lines") or [len(ws)]:
            lines.append(" ".join(ws[j:j + c])); j += c
        cues.append(f"{n}\n{_ts(g['s'])} --> {_ts(g['e'])}\n" + "\n".join(lines) + "\n")
    return "\n".join(cues)


def run(root=None, preview=False):
    """`reelkit captions`: write work/captions/captions.json, work/captions/<slug>.srt and (until the first delivery)
    final/<slug>.srt. --preview also writes review/captions-<style>.png for each style."""
    from .core import video_root
    from .scenes import Reel
    reel = Reel(root or video_root())
    p = reel.p
    doc = make(reel)
    p.captions.mkdir(parents=True, exist_ok=True)
    doc["source"] = str(reel._transcript().relative_to(p.root)) if reel._transcript().is_relative_to(p.root) else str(reel._transcript())
    dump(p.captions / "captions.json", doc)
    wrote = [p.captions / "captions.json"]
    if doc["srt"]:
        text = srt(doc)
        wrote.append(p.captions / f"{p.slug}.srt")
        wrote[-1].write_text(text)
        if not (p.final / "README.md").exists():    # after a delivery, final/ changes only through `reelkit deliver`
            p.final.mkdir(parents=True, exist_ok=True)
            p.final_file(".srt").write_text(text)
            wrote.append(p.final_file(".srt"))
    s = doc["style"]
    over = sum(1 for g in doc["groups"] if len(g["words"]) > s["max_words"])
    res = {"style": s["style"], "groups": len(doc["groups"]), "max_words": s["max_words"], "over_max": over,
           "burned": doc["burned"], "y": s["y"], "files": [str(f.relative_to(p.root)) for f in wrote]}
    if preview:
        res["previews"] = [str(f.relative_to(p.root)) for f in preview_strips(reel)]
    return res


# ---------- drawing (build, contact sheet, preview) ----------

CSS = """
.cap { position: absolute; left: var(--cap-left, 110px); width: var(--cap-width, 860px); top: var(--cap-top, 1122px); min-height: 112px;
  display: flex; align-items: center; justify-content: center; z-index: 6; overflow: visible; }
.cap > span { display: inline-flex; align-items: center; gap: calc(var(--cap-size, 62px) * 0.36); white-space: nowrap; }
.cap > span:has(> .cap-l) { flex-direction: column; gap: 4px; }
.cap-l { display: flex; justify-content: center; gap: calc(var(--cap-size, 62px) * 0.36); }
.cap-w { display: inline-block; font-family: var(--cap-font, "Display"); font-weight: var(--cap-weight, var(--display-weight)); font-size: var(--cap-size, 62px);
  line-height: 1.05; text-transform: var(--cap-case, var(--caption-case)); color: var(--ink); transform-origin: 50% 60%; }
.cap.f-box > span, .cap-pills:not(.f-stroke) > span { padding: 14px 28px; border-radius: 10px; background: var(--paper); border: 2px solid var(--line);
  box-shadow: 0 12px 30px var(--shadow); }
.cap-oneword:not(.f-box) .cap-w { font-family: var(--cap-font, "Body"); font-weight: var(--cap-weight, 700); font-size: var(--cap-size, 88px); line-height: 1; text-transform: var(--cap-case, none); }
.cap.f-stroke .cap-w, .cap-oneword:not(.f-box) .cap-w { color: var(--paper); -webkit-text-stroke: 7px rgba(0,0,0,.82); paint-order: stroke fill;
  text-shadow: 0 2px 6px rgba(0,0,0,.45), 0 0 18px rgba(0,0,0,.25); }
.cap .cap-w.cap-key, .cap .cap-w.cap-on { color: var(--cap-hl, var(--accent)); }
.cap-pills .cap-on { transform: scale(1.06); }
.cap.alt { top: 902px !important; }
.cap.alt.f-stroke .cap-w, .cap-oneword.alt:not(.f-box) .cap-w { color: var(--ink); -webkit-text-stroke: 0; text-shadow: none; }
"""
SHEET_CSS = CSS


def _vars(s):
    f = str(s["font"])
    fam = {"display": "Display", "body": "Body", "mono": "Mono"}.get(f.lower(), re.sub(r"[^\w -]", "", f))
    weight = "var(--display-weight)" if fam == "Display" else "700"
    case = CASE[s["case"]] if s["case"] else "var(--caption-case)"
    return (f"--cap-top: {s['y']}px; --cap-left: {s['x']}px; --cap-width: {s['width']}px; --cap-font: '{fam}'; --cap-weight: {weight}; "
            f"--cap-size: {s['size']}px; --cap-case: {case}; --cap-hl: {s['highlight'] or 'var(--accent)'}")


def _top(g, sep=None):
    if g.get("y") is None:
        return ""
    return f"; top: {int(g['y'])}px" if sep else f' style="top: {int(g["y"])}px"'


def _words_html(g, st, keys, n=None, t=None):
    words = g["words"]
    act = max([j for j, w in enumerate(words) if t is not None and w["s"] <= t] or [0])
    lines, j = [], 0
    for c in g.get("lines") or [len(words)]:
        row = []
        for _ in range(c):
            w = words[j]
            cls = "cap-w" + (" cap-key" if tx.norm(w["w"]) in keys else "")
            if t is not None and ((st == "word-pop" and j == act) or (st == "karaoke" and w["s"] <= t)):
                cls += " cap-on"
            row.append(f'<b{f" id=cap-w{n}-{j}" if n is not None else ""} class="{cls}">{clean(w["w"])}</b>')
            j += 1
        lines.append(f'<span class="cap-l">{"".join(row)}</span>')
    return "".join(lines)


def current(reel):
    """captions.json, else the same groups made in memory (today's behavior for folders without the captions stage)."""
    cj = reel.p.captions / "captions.json"
    return load(cj) if cj.exists() else make(reel)


def _rows(reel, doc):
    """Groups as the build shows them: after an intro title leaves, cut at the reel end and at a split window."""
    D = reel.duration
    alt = [(p["s"], p["e"]) for p in reel.plates if p["type"] == "split"]
    hold = 0.0
    if reel.r.get("title_style") == "intro" and not reel.r.get("captions_during_title"):
        hold = reel.title_end - 0.05
    rows = []
    for g in doc["groups"] if doc.get("burned", True) else []:
        s0 = g["s"]
        if s0 < hold or s0 >= D:
            continue
        e0 = min(g["e"], D - 0.05)
        win = [b for a, b in alt if a <= s0 < b]
        if win:
            e0 = min(e0, win[0])   # an ink word leaves with the card
        if e0 - s0 < 0.02:
            continue
        rows.append((g, round(s0, 2), round(e0, 2), bool(win)))
    return rows


def composition(reel, theme_css, style=None, y=None):
    doc = current(reel)
    s = doc["style"]
    if not (reel.p.captions / "captions.json").exists():
        print("captions: no work/captions/captions.json (run `reelkit captions`); using the same groups made now")
    G, rows = [], []
    for n, (g, s0, e0, alt) in enumerate(_rows(reel, doc)):
        G.append({"s": s0, "e": e0, "w": [[round(w["s"], 2), round(w["e"], 2), 1 if tx.norm(w["w"]) in reel.keys else 0] for w in g["words"]]})
        rows.append(f'    <div id="cap-g{n}" class="cap {CLS.get(s["style"], "cap-pills")} f-{s["frame"]} clip{" alt" if alt else ""}" '
                    f'data-start="{s0:.2f}" data-duration="{e0 - s0:.2f}"{_top(g)}><span id="cap-p{n}" class="cap-pill">{_words_html(g, s["style"], reel.keys, n)}</span></div>')
    fam = {"display": "Display", "body": "Body", "mono": "Mono"}.get(str(s["font"]).lower(), str(s["font"]))
    cfg = {"mode": s["style"], "family": fam, "size": s["size"], "width": s["width"], "box": s["frame"] == "box"}
    t = (KIT / "templates/captions.html").read_text()
    t = t.replace("/*THEME*/", theme_css).replace("/*CAPCSS*/", CSS).replace("/*VARS*/", _vars(s)).replace("/*CFG*/{}", json.dumps(cfg))
    return t.replace("<!--GROUPS-->", "\n".join(rows)).replace("/*G*/[]", json.dumps(G)), len(G)


def _static(doc, keys, t, rows):
    s = doc["style"]
    row = next((r for r in rows if r[1] <= t < r[2]), None)
    if not row:
        return ""
    g, _, _, alt = row
    return (f'<div class="cap {CLS.get(s["style"], "cap-pills")} f-{s["frame"]}{" alt" if alt else ""}" style="{_vars(s)}{_top(g, ";")}">'
            f'<span>{_words_html(g, s["style"], keys, t=t)}</span></div>')


def static(reel, t, style=None):
    """Caption HTML as it looks at time t (for the contact sheet)."""
    doc = current(reel)
    return _static(doc, reel.keys, t, _rows(reel, doc))


def preview_strips(reel, styles=("word-pop", "one-word", "line", "karaoke")):
    """review/captions-<style>.png: three frames of the A-cut with that style drawn as the build draws it."""
    from .core import chrome_shot, ffmpeg, theme
    d = reel.p.captions / "preview"
    (d / "stills").mkdir(parents=True, exist_ok=True)
    reel.p.review.mkdir(parents=True, exist_ok=True)
    theme(theme_name(reel.r), d)
    css = (d / "theme.css").read_text() + CSS
    outs, stills = [], {}
    mine = settings(reel.r)
    for st in styles:
        doc = make(reel, mine if st == mine["style"] else settings(reel.r, style=st))   # the chosen style as set, the rest at defaults
        gs = doc["groups"]
        if not gs:
            continue
        pick = [gs[min(len(gs) - 1, int(len(gs) * f))] for f in (0.2, 0.5, 0.8)]
        cells = []
        for g in pick:
            w = g["words"][min(1, len(g["words"]) - 1)]
            t = round((w["s"] + w["e"]) / 2, 2)
            if t not in stills:
                stills[t] = f"stills/{t:.2f}.jpg"
                ffmpeg("-ss", f"{t:.3f}", "-i", reel.acut, "-frames:v", "1", "-vf", "scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920", "-q:v", "3", d / stills[t])
            cells.append(f'<div class="c"><div class="f" style="background:url({stills[t]}) center/cover">{_static(doc, reel.keys, t, [(g, g["s"], g["e"], False)])}</div>'
                         f'<p>{st} at {t:.2f} s</p></div>')
        page = (f'<!doctype html><meta charset=utf-8><style>{css}html,body{{margin:0;width:1650px;height:1010px;overflow:hidden;background:#1b1d20;font:400 22px Body;color:#ddd}}'
                f'.c{{float:left;width:540px;margin:0 0 0 10px}}.c p{{margin:6px 0 0}}.f{{position:relative;width:1080px;height:1920px;overflow:hidden;transform:scale(.5);transform-origin:0 0;margin-bottom:-960px}}</style>'
                f'{"".join(cells)}')
        (d / f"{st}.html").write_text(page)
        outs.append(chrome_shot(d / f"{st}.html", reel.p.review / f"captions-{st}.png", w=1650, h=1010))
    return outs
