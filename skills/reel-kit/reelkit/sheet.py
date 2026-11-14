"""Storyboard + contact sheet from reel.json + scenes.json, mocked with the same plate, title and caption HTML as the build.
Writes storyboard/contact-sheet.png and storyboard/storyboard.md. Red dashed line = y 220, blue = the x 80 to 940 column."""
import html, pathlib, re
from .core import FPS, W, H, chrome_shot, ffmpeg, theme, theme_name, profile
from . import captions, plates as P, title as T
from .picture import COVER, _aroll_zoom, band_vf

GUIDES = '<div style="position:absolute;left:0;right:0;top:220px;border-top:3px dashed rgba(255,0,0,.6);z-index:20"></div>' \
         '<div style="position:absolute;top:0;bottom:0;left:80px;width:860px;border-left:2px dashed rgba(0,160,255,.5);border-right:2px dashed rgba(0,160,255,.5);z-index:20"></div>'


# shrink a caption that runs past 800 px, as fitTextFontSize does in the build
FIT = ('<script>for(const s of document.querySelectorAll(".cap > span")){'
       'let w=s.querySelectorAll(".cap-w"),f=parseFloat(getComputedStyle(w[0]).fontSize);'
       'while(s.offsetWidth>800&&f>40){f-=2;w.forEach(e=>e.style.fontSize=f+"px")}}</script>')


def _grab(reel, sc, t, out):
    """Still for time t: from the baked picture track if it's current, else rebuilt from the scene's source."""
    pic = reel.path("work/picture.mp4")
    scn = reel.path(reel.r.get("scenes", "storyboard/scenes.json"))
    if sc is None or (pic.exists() and scn.exists() and pic.stat().st_mtime > scn.stat().st_mtime):
        src, ss, vf = (pic if sc is not None else reel.acut), t, "null"
        if sc is not None and sc["kind"] == "photo":
            src = None
    else:
        k = sc["kind"]
        src, ss, vf = reel.acut, t, "null"
        if k in ("aroll", "blur"):
            vf = "null" + _aroll_zoom(sc.get("zoom", 1.0), sc.get("cy", 700)) + band_vf(reel)
            if k == "blur":
                vf += ",gblur=sigma=30,colorchannelmixer=rr=.45:gg=.45:bb=.45"
        elif k == "broll":
            s = reel.sources[sc["src"]]
            src, ss = reel.path(s["file"]), sc.get("in", 0) + (t - sc["s"])
            vf = s.get("vf") or COVER
            if "pan" in sc:
                x0, x1 = sc["pan"]
                vf = vf.replace("{x}", str(round(x0 + (x1 - x0) * min((t - sc["s"]) / (sc["e"] - sc["s"]), 1))))
        else:
            src = None
    if src is None:   # photo scene: the image, cover-cropped
        ffmpeg("-i", reel.path(sc["image"]), "-frames:v", "1", "-vf", COVER, "-q:v", "3", out)
    else:
        ffmpeg("-ss", f"{max(0, ss):.3f}", "-i", src, "-frames:v", "1", "-vf", vf, "-q:v", "3", out)


def _frame(reel, sc, t, still, plain=False):
    body = ""
    split = None if plain else next((p for p in reel.plates if p["type"] == "split" and p["s"] <= t < p["e"]), None)
    if split:
        S = P.SPLIT
        body += (f'<div style="position:absolute;inset:0;background:var(--paper)"></div><div id="fshadow" style="opacity:1"></div>'
                 f'<div style="position:absolute;left:0;top:0;width:{W}px;height:{H}px;background:url({still}) center/cover;transform-origin:0 0;'
                 f'transform:translate({S["sx"]}px,{S["sy"]}px) scale({S["s"]});clip-path:{S["clip"]};z-index:1"></div>')
    else:
        body += f'<div style="position:absolute;inset:0;background:url({still}) center/cover"></div>'
    def grab(rel, at):
        name = f"stills/v_{pathlib.Path(rel).stem}_{at:.2f}.jpg"
        ffmpeg("-ss", f"{max(0, at):.3f}", "-i", reel.path(rel), "-frames:v", "1", "-q:v", "3", reel.path("storyboard") / name)
        return name
    if not plain:
        for p in reel.plates:
            if p["s"] <= t < p["e"]:
                body += P.html_for(p, reel, static=True, t=t, grab=grab)
    body += T.static(reel, t) + captions.static(reel, t)
    return body


def build(reel, plain_frames=0):
    sb = reel.path("storyboard")
    (sb / "stills").mkdir(parents=True, exist_ok=True)
    theme(theme_name(reel.r), sb)
    css = (sb / "theme.css").read_text() + P.css(reel) + T.CSS + captions.SHEET_CSS
    page = lambda body: (f'<!doctype html><meta charset=utf-8><style>{css}html,body{{margin:0;width:{W}px;height:{H}px;overflow:hidden;background:var(--dark)}}'
                         f'.f{{position:relative;width:{W}px;height:{H}px;overflow:hidden}}</style><div class=f>{body}{GUIDES}</div>{FIT}')
    cells = []
    # sample times: one per scene at its fullest, one per plate and slide, topped up to 10 evenly spaced
    D = reel.duration
    scenes = reel.scenes or [{"s": 0, "e": D, "kind": "aroll"}]
    times = []
    for sc in scenes:
        t = sc["s"] + 0.7 * (sc["e"] - sc["s"])
        for p in reel.plates:   # show a plate at its fullest: after it lands, after a zoom
            if sc["s"] <= p["s"] < sc["e"]:
                t = min(sc["e"] - 1 / FPS, max(t, p["s"] + 0.5, p.get("zoom_at", 0) + 0.7, p.get("land", 0) + 0.2))
        times.append(t)
    for p in reel.plates:
        times += [sl["s"] + 0.6 * (sl["e"] - sl["s"]) for sl in p.get("slides", [])] or [min(p["e"] - 0.1, p["s"] + 0.6)]
        times += p.get("sheet_at", [])   # board: one frame per step of the motion
    k = 0
    while len(times) < 10 and k < 10:
        times.append(D * (k + 0.5) / 10); k += 1
    if reel.r.get("title"):   # frame 0 is the thumbnail: always show the title there
        times.append(0.0)
    picked = []
    for t in sorted(times):
        if not picked or t - picked[-1] >= 0.5:
            picked.append(round(t, 3))
    for k, t in enumerate(picked):
        sc = next((x for x in scenes if x["s"] <= t < x["e"]), scenes[-1])
        still = f"stills/s{k:02d}.jpg"
        _grab(reel, sc if reel.scenes else None, t, sb / still)
        (sb / f"_f{k:02d}.html").write_text(page(_frame(reel, sc, t, still)))
        png = chrome_shot(sb / f"_f{k:02d}.html", sb / f"stills/f{k:02d}.png")
        on = [p["id"] + ":" + p["type"] for p in reel.plates if p["s"] <= t < p["e"]]
        line = sc.get("line") if len(picked) == len(scenes) else None
        line = line or " ".join(w["w"] for w in reel.words if t - 1.5 <= w["start"] < t + 0.5)
        sc = {**sc, "line": line}
        label = (f'<b>{t:.1f} s</b> (scene {sc["s"]:.1f} to {sc["e"]:.1f}) · {sc["kind"]}{" " + sc.get("src", "") if sc["kind"] == "broll" else ""}'
                 f'{" zoom " + str(sc["zoom"]) if sc["kind"] == "aroll" and sc.get("zoom", 1) != 1 else ""}'
                 f'<br>{html.escape(line)}{"<br><i>" + ", ".join(on) + "</i>" if on else ""}')
        cells.append((png.name, label, sc, t, on))
    plain = []
    for j in range(plain_frames):
        t = reel.duration * (j + 0.3) / plain_frames
        still = f"stills/p{j}.jpg"
        ffmpeg("-ss", f"{t:.3f}", "-i", reel.acut, "-frames:v", "1", "-q:v", "3", sb / still)
        (sb / f"_p{j}.html").write_text(page(_frame(reel, None, t, still, plain=True)))
        plain.append((chrome_shot(sb / f"_p{j}.html", sb / f"stills/p{j}.png").name, f"<b>{t:.1f} s</b> · plain"))
    cols = 10 if len(cells) > 12 else 5
    fig = lambda src, lab: f'<figure><img src="stills/{src}"><figcaption>{lab}</figcaption></figure>'
    title = html.escape(re.sub(r"<[^>]+>", " ", reel.r.get("title", reel.root.name)))
    sec2 = f'<h2>Plain talking head</h2><div class=g>{"".join(fig(s, l) for s, l in plain)}</div>' if plain else ""
    (sb / "contact.html").write_text(f"""<!doctype html><meta charset=utf-8><style>{(sb / "theme.css").read_text()}
body{{margin:0;background:#f4f4f4;font-family:"Body";color:#111;padding:32px}} h1{{font:800 30px "Body";margin:0 0 4px}} h2{{font:800 24px "Body";margin:24px 0 8px}}
p{{margin:0 0 14px;font-size:16px}} .g{{display:grid;grid-template-columns:repeat({cols},1fr);gap:14px}} img{{width:100%;display:block;border-radius:6px}}
figure{{margin:0}} figcaption{{font:400 12.5px/1.3 "Body";margin-top:5px}}</style>
<h1>{title}: contact sheet</h1><p>{len(cells)} frames, {reel.duration:.1f} s. Red dashed = y 220 safe line. Blue dashed = x 80 to 940 column.</p>
<div class=g>{"".join(fig(s, l) for s, l, *_ in cells)}</div>{sec2}""")
    cw = (2200 - 64 - (cols - 1) * 14) / cols
    rows_n = -(-len(cells) // cols) + (-(-len(plain) // cols) if plain else 0)
    hgt = int(140 + rows_n * (cw * 16 / 9 + 110) + (60 if plain else 0))
    sheet = chrome_shot(sb / "contact.html", sb / "contact-sheet.png", w=2200, h=hgt)
    # storyboard.md: one row per scene, for the review
    md = [f"# Storyboard: {title}", "", f"A-cut `{reel.acut.relative_to(reel.root)}`, {reel.duration:.2f} s. Contact sheet: `storyboard/contact-sheet.png`.", "",
          "| # | Frame at (scene) | Picture | Plates | Line |", "|---|---|---|---|---|"]
    for k, (_, _, sc, t, on) in enumerate(cells):
        pic = sc["kind"] + (f" {sc.get('src')}" if sc["kind"] == "broll" else "") + (f" zoom {sc['zoom']}" if sc["kind"] == "aroll" and sc.get("zoom", 1) != 1 else "")
        md.append(f"| {k} | {t:.2f} ({sc['s']:.2f} to {sc['e']:.2f}) | {pic} | {', '.join(on)} | {sc.get('line', '').replace('|', '/')} |")
    if reel.r.get("questions"):
        md += ["", "## Open questions", ""] + [f"- {q}" for q in reel.r["questions"]]
    (sb / "storyboard.md").write_text("\n".join(md) + "\n")
    print(f"{sheet}\n{sb / 'storyboard.md'}")
    return sheet
