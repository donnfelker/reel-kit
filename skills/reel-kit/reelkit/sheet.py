"""Storyboard + contact sheet from reel.json + scenes.json, mocked with the same plate, title and caption HTML as the build.
Writes review/contact-sheet.png and review/storyboard.md. Each frame shows the safe zone (layout.py):
shaded red = past the hard line; blue dashed = the layout column.
`reelkit sheet --no-zones` leaves the zones off (the legend stays in storyboard.md)."""
import html, pathlib, re
from .core import FPS, W, H, chrome_shot, die, ffmpeg, theme, theme_name, profile
from . import captions, layout as L, plates as P, title as T
from .picture import COVER, _aroll_zoom, band_vf

def _guides(reel, zones=True):
    lay = L.resolve(reel)
    cl, cr = lay.get("column") or [60, 1020]
    col = (f'<div style="position:absolute;top:0;bottom:0;left:{cl}px;width:{cr - cl}px;border-left:2px dashed rgba(0,160,255,.5);'
           f'border-right:2px dashed rgba(0,160,255,.5);z-index:20"></div>')
    return col + (L.overlay_html(lay["zones"]) if zones else "")


# shrink a caption that runs past 800 px, as fitTextFontSize does in the build
FIT = ('<script>for(const s of document.querySelectorAll(".cap > span")){'
       'let w=s.querySelectorAll(".cap-w"),f=parseFloat(getComputedStyle(w[0]).fontSize);'
       'while(s.offsetWidth>800&&f>40){f-=2;w.forEach(e=>e.style.fontSize=f+"px")}}</script>')


def _grab(reel, sc, t, out):
    """Still for time t: from the baked picture track if it's current, else rebuilt from the scene's source."""
    pic = reel.p.picture
    scn = reel.p.scenes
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
        ffmpeg("-ss", f"{max(0, at):.3f}", "-i", reel.path(rel), "-frames:v", "1", "-q:v", "3", reel.p.storyboard / name)
        return name
    if not plain:
        for p in reel.plates:
            if p["s"] <= t < p["e"]:
                body += P.html_for(p, reel, static=True, t=t, grab=grab)
    body += T.static(reel, t) + captions.static(reel, t)
    return body


def build(reel, plain_frames=0, zones=True):
    sb = reel.p.storyboard
    reel.p.review.mkdir(parents=True, exist_ok=True)
    (sb / "stills").mkdir(parents=True, exist_ok=True)
    theme(theme_name(reel.r), sb)
    GUIDES = _guides(reel, zones)
    legend = L.legend(L.resolve(reel)["zones"])
    from . import sfx as S      # the automatic SFX go into scenes.json now, so they are approved with the storyboard
    S.write_auto(reel)
    sfx_strip = S.strip_html(reel)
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
.lg{{margin:0 0 16px;padding-left:20px;font-size:15px;line-height:1.45}} figure{{margin:0}} figcaption{{font:400 12.5px/1.3 "Body";margin-top:5px}}</style>
<h1>{title}: contact sheet</h1><p>{len(cells)} frames, {reel.duration:.1f} s. {"Shaded red: outside the safe zone (notch, username and caption, screen edges). " if zones else ""}Blue dashed: the layout column.</p>
<ul class=lg>{"".join(f"<li>{html.escape(x)}</li>" for x in legend)}</ul>
<div class=g>{"".join(fig(s, l) for s, l, *_ in cells)}</div>{sfx_strip}{sec2}""")
    cw = (2200 - 64 - (cols - 1) * 14) / cols
    rows_n = -(-len(cells) // cols) + (-(-len(plain) // cols) if plain else 0)
    hgt = int(140 + 22 * len(legend) + rows_n * (cw * 16 / 9 + 110) + (60 if plain else 0) + (130 if sfx_strip else 0))
    sheet = chrome_shot(sb / "contact.html", reel.p.contact_sheet, w=2200, h=hgt)
    # storyboard.md: one row per scene, for the review
    md = [f"# Storyboard: {title}", "", f"A-cut `{reel.acut.relative_to(reel.root)}`, {reel.duration:.2f} s. Contact sheet: `{reel.p.contact_sheet.relative_to(reel.root)}`.", "",
          "| # | Frame at (scene) | Picture | Plates | Line |", "|---|---|---|---|---|"]
    for k, (_, _, sc, t, on) in enumerate(cells):
        pic = sc["kind"] + (f" {sc.get('src')}" if sc["kind"] == "broll" else "") + (f" zoom {sc['zoom']}" if sc["kind"] == "aroll" and sc.get("zoom", 1) != 1 else "")
        md.append(f"| {k} | {t:.2f} ({sc['s']:.2f} to {sc['e']:.2f}) | {pic} | {', '.join(on)} | {sc.get('line', '').replace('|', '/')} |")
    md += ["", "## Safe zones", ""] + [f"- {x}" for x in legend]
    md += S.md_rows(reel)
    if reel.r.get("questions"):
        md += ["", "## Open questions", ""] + [f"- {q}" for q in reel.r["questions"]]
    reel.p.storyboard_md.write_text("\n".join(md) + "\n")
    print(f"{sheet}\n{reel.p.storyboard_md}")
    return sheet


def graphics(reel, only=None):
    """review/graphics.png: every plate on its own (no captions, title or other plates) over its own frame, as a strip
    from its entrance through each step to its exit, so the user sees each graphic before saving it as a template."""
    sb, out = reel.p.storyboard, reel.p.review / "graphics"
    out.mkdir(parents=True, exist_ok=True)
    (sb / "stills").mkdir(parents=True, exist_ok=True)
    theme(theme_name(reel.r), sb)
    css = (sb / "theme.css").read_text() + P.css(reel)
    page = lambda body: (f'<!doctype html><meta charset=utf-8><style>{css}html,body{{margin:0;width:{W}px;height:{H}px;overflow:hidden;background:var(--dark)}}'
                         f'.f{{position:relative;width:{W}px;height:{H}px;overflow:hidden}}</style><div class=f>{body}</div>{FIT}')
    scenes = reel.scenes or [{"s": 0, "e": reel.duration, "kind": "aroll"}]
    rows = []
    for p in reel.plates:
        if only and p["id"] not in only:
            continue
        s, e = p["s"], p["e"]
        ts = [s + 0.45, (s + e) / 2, e - 0.3]
        ts += [it["at"] + 0.4 for it in p.get("items", []) if isinstance(it.get("at"), (int, float))]
        ts += [p["land"] + 0.25] if "land" in p else []
        ts = sorted(min(e - 1 / FPS, max(s + 0.05, t)) for t in ts)
        picked = []
        for t in ts:
            if not picked or t - picked[-1] >= 0.3:
                picked.append(round(t, 3))
        picked = picked[:6]
        cells = []
        for k, t in enumerate(picked):
            sc = next((x for x in scenes if x["s"] <= t < x["e"]), scenes[-1])
            still = f"stills/g_{p['id']}_{k}.jpg"
            _grab(reel, sc if reel.scenes else None, t, sb / still)
            def grab(rel, at):
                name = f"stills/v_{pathlib.Path(rel).stem}_{at:.2f}.jpg"
                ffmpeg("-ss", f"{max(0, at):.3f}", "-i", reel.path(rel), "-frames:v", "1", "-q:v", "3", sb / name)
                return name
            body = f'<div style="position:absolute;inset:0;background:url({still}) center/cover"></div>' + P.html_for(p, reel, static=True, t=t, grab=grab)
            (sb / f"_g_{p['id']}_{k}.html").write_text(page(body))
            cells.append((chrome_shot(sb / f"_g_{p['id']}_{k}.html", sb / f"stills/g_{p['id']}_{k}.png").name, t))
        copy = " / ".join(str(x) for x in ([p.get(k) for k in ("big", "mid", "sub", "to")] + [p.get(k) for k in ("title", "value") if p["type"] == "motion"] + [it.get("text") or it.get("label") for it in p.get("items", [])]) if x)
        src = p.get("video") or p.get("image") or ""
        label = (f'<b>{html.escape(p["id"])}</b> · {p["type"]}{" " + p.get("graphic", "") if p["type"] == "motion" else ""}{" (" + p["category"] + ")" if p.get("category") else ""}'
                 f'{" · template " + p["template"] if p.get("template") else ""} · {s:.1f} to {e:.1f} s'
                 f'{"<br>" + html.escape(copy) if copy else ""}{"<br>" + html.escape(src) if src else ""}')
        strip = "".join(f'<figure><img src="../../work/storyboard/stills/{c}"><figcaption>{t:.1f} s</figcaption></figure>' for c, t in cells)
        pick = "" if p.get("template") else (
            f'<div class=pick><label><input type=checkbox data-id="{html.escape(p["id"])}"> Save as a template</label>'
            f' <input class=nm data-id="{html.escape(p["id"])}" placeholder="name (optional)"></div>')
        rows.append(f'<section><p>{label}</p>{pick}<div class=g>{strip}</div></section>')
    if not rows:
        die("no plates" + (f" named {', '.join(only)}" if only else ""))
    doc = reel.p.review / "graphics" / "graphics.html"
    doc.write_text(f"""<!doctype html><meta charset=utf-8><style>{(sb / "theme.css").read_text()}
body{{margin:0;background:#f4f4f4;font-family:-apple-system,Helvetica,Arial,sans-serif;color:#111;padding:28px}} h1{{font-size:28px;font-weight:800;margin:0 0 14px}}
section{{margin:0 0 22px}} p{{margin:0 0 8px;font-size:17px;line-height:1.35}} .g{{display:grid;grid-template-columns:repeat(6,1fr);gap:10px}}
figure{{margin:0}} img{{width:100%;display:block;border-radius:6px}} figcaption{{font-size:13px;margin-top:4px}}
.pick{{margin:0 0 10px;font-size:17px}} .pick input[type=checkbox]{{width:20px;height:20px;vertical-align:-4px}} .nm{{font-size:15px;padding:4px 8px;margin-left:10px}}
.bar{{position:sticky;top:0;z-index:5;background:#fff;border:1px solid #ddd;border-radius:10px;padding:12px 16px;margin:0 0 20px;display:flex;gap:12px;align-items:center;font-size:16px}}
.bar button{{font-size:16px;font-weight:700;padding:8px 16px;border-radius:8px;border:0;background:#111;color:#fff;cursor:pointer}}
.bar textarea{{flex:1;height:40px;font:14px Menlo,monospace}}</style>
<h1>Graphics, one at a time ({len(rows)})</h1>
<div class=bar><span>Tick the ones to save, then</span><button id=go>Copy my picks</button><textarea id=out readonly placeholder="paste this back in the chat"></textarea></div>
{"".join(rows)}
<script>
document.getElementById("go").onclick = () => {{
  const picks = [...document.querySelectorAll(".pick input[type=checkbox]:checked")].map(c => {{
    const n = document.querySelector('.nm[data-id="' + c.dataset.id + '"]').value.trim();
    return n ? c.dataset.id + " as " + n : c.dataset.id; }});
  const out = document.getElementById("out");
  out.value = picks.length ? "save templates: " + picks.join(", ") : "save templates: none";
  out.select();
  try {{ navigator.clipboard.writeText(out.value); }} catch (e) {{ document.execCommand("copy"); }}
}};
</script>""")
    cw = (1600 - 56 - 50) / 6
    png = chrome_shot(doc, reel.p.review / "graphics.png", w=1600, h=int(90 + len(rows) * (cw * 16 / 9 + 110)))
    return {"graphics": str(png), "plates": len(rows)}


def gallery(reel, drafts=None, category=None, bundled=False):
    """review/template-gallery.png + review/templates/gallery.html: every saved template (and every draft in the
    `drafts` folder) drawn once with its example copy over this reel's own frame, in the reel's theme. Drafts get a
    "Keep" box; "Copy my picks" gives a `keep templates: ...` line to paste back (then `reelkit template add`).
    bundled: the motion graphics that ship with the kit instead (review/motion-gallery.png, review/motion/gallery.html)."""
    from . import templates as TP
    sb, out = reel.p.storyboard, reel.p.review / ("motion" if bundled else "templates")
    out.mkdir(parents=True, exist_ok=True)
    (sb / "stills").mkdir(parents=True, exist_ok=True)
    theme(theme_name(reel.r), sb)
    css = (sb / "theme.css").read_text() + P.css(reel)
    page = lambda body: (f'<!doctype html><meta charset=utf-8><style>{css}html,body{{margin:0;width:{W}px;height:{H}px;overflow:hidden;background:var(--dark)}}'
                         f'.f{{position:relative;width:{W}px;height:{H}px;overflow:hidden}}</style><div class=f>{body}</div>{FIT}')
    t0 = min(1.0, reel.duration / 2)
    ffmpeg("-ss", f"{t0:.3f}", "-i", reel.acut, "-frames:v", "1", "-q:v", "3", sb / "stills/gal_plain.jpg")
    ffmpeg("-ss", f"{t0:.3f}", "-i", reel.acut, "-frames:v", "1", "-vf", "gblur=sigma=30,colorchannelmixer=rr=.45:gg=.45:bb=.45", "-q:v", "3", sb / "stills/gal_blur.jpg")
    recs = TP.bundled() if bundled else [dict(TP.get(t["name"]), _draft=False) for t in TP.listing()]
    saved = {r["name"] for r in recs}
    for d in (TP.drafts(drafts) if drafts else []):
        if d["name"] not in saved:          # a draft that was kept shows once, as saved
            recs.append(dict(d, _draft=True))
    if category:
        recs = [r for r in recs if r["category"] == category]
    if not recs:
        die("no templates to show" + (f" in category {category}" if category else "") + "; write drafts first (reel-templates) and pass --drafts <folder>")
    order = list(TP.CATEGORIES)
    recs.sort(key=lambda r: (order.index(r["category"]), r["name"]))
    s, e = 0.5, min(reel.duration, 4.0)
    figs, skipped, tag = [], [], "mot" if bundled else "gal"
    bar = "" if bundled else '<div class=bar><span>Tick the drafts to keep, then</span><button id=all>Tick all</button><button id=go>Copy my picks</button><textarea id=out readonly placeholder="paste this back in the chat"></textarea></div>'
    for k, rec in enumerate(recs):
        p = TP.preview_plate(rec, s, e)
        media = [p.get(f) for f in ("image", "file", "video", "cutout") if p.get(f)] + [sl.get(f) for sl in p.get("slides", []) for f in ("image", "video") if sl.get(f)]
        missing = [m for m in media if not reel.path(m).exists()]
        need = "image" if p["type"] == "phone" else "text" if p["type"] == "page" and not p.get("file") else None
        if missing or (need and not p.get(need)):
            skipped.append({"name": rec["name"], "why": f"needs {', '.join(missing) or 'a ' + need} to draw; it shows on a reel that uses it"})
            continue
        t = e - 0.3
        def grab(rel, at):
            name = f"stills/v_{pathlib.Path(rel).stem}_{at:.2f}.jpg"
            ffmpeg("-ss", f"{max(0, at):.3f}", "-i", reel.path(rel), "-frames:v", "1", "-q:v", "3", sb / name)
            return name
        still = "stills/gal_blur.jpg" if p["type"] in ("board", "motion") and p.get("canvas") != "top" else "stills/gal_plain.jpg"
        body = f'<div style="position:absolute;inset:0;background:url({still}) center/cover"></div>' + P.html_for(p, reel, static=True, t=t, grab=grab)
        (sb / f"_{tag}_{k}.html").write_text(page(body))
        png = chrome_shot(sb / f"_{tag}_{k}.html", sb / f"stills/{tag}_{k}.png").name
        nm = html.escape(rec["name"])
        pick = html.escape(rec["description"]) if bundled else f'<label class=pick><input type=checkbox data-id="{nm}"> Keep</label>' if rec["_draft"] else '<span class=sv>saved</span>'
        figs.append((rec["category"], f'<figure><img src="../../work/storyboard/stills/{png}"><figcaption><b>{nm}</b> · {rec["type"]}<br>{pick}</figcaption></figure>'))
    secs = "".join(f'<h2>{c} ({sum(1 for x, _ in figs if x == c)})</h2><div class=g>{"".join(f for x, f in figs if x == c)}</div>'
                   for c in order if any(x == c for x, _ in figs))
    doc = out / "gallery.html"
    doc.write_text(f"""<!doctype html><meta charset=utf-8><style>
body{{margin:0;background:#f4f4f4;font-family:-apple-system,Helvetica,Arial,sans-serif;color:#111;padding:28px}} h1{{font-size:28px;font-weight:800;margin:0 0 14px}}
h2{{font-size:20px;font-weight:800;margin:22px 0 8px;text-transform:capitalize}} .g{{display:grid;grid-template-columns:repeat(6,1fr);gap:12px}}
figure{{margin:0}} img{{width:100%;display:block;border-radius:6px}} figcaption{{font-size:14px;line-height:1.5;margin-top:4px}}
.pick input{{width:18px;height:18px;vertical-align:-3px}} .sv{{color:#777}}
.bar{{position:sticky;top:0;z-index:5;background:#fff;border:1px solid #ddd;border-radius:10px;padding:12px 16px;margin:0 0 20px;display:flex;gap:12px;align-items:center;font-size:16px}}
.bar button{{font-size:16px;font-weight:700;padding:8px 16px;border-radius:8px;border:0;background:#111;color:#fff;cursor:pointer}}
.bar textarea{{flex:1;height:40px;font:14px Menlo,monospace}}</style>
<h1>{"Motion graphics" if bundled else "Template gallery"} ({len(figs)})</h1>
{bar}
{secs}
<script>
if (document.getElementById("all")) document.getElementById("all").onclick = () => document.querySelectorAll(".pick input").forEach(c => c.checked = true);
if (document.getElementById("go")) document.getElementById("go").onclick = () => {{
  const picks = [...document.querySelectorAll(".pick input:checked")].map(c => c.dataset.id);
  const out = document.getElementById("out");
  out.value = "keep templates: " + (picks.length ? picks.join(", ") : "none");
  out.select();
  try {{ navigator.clipboard.writeText(out.value); }} catch (e) {{ document.execCommand("copy"); }}
}};
</script>""")
    cw = (1600 - 56 - 60) / 6
    rows_n = sum(-(-sum(1 for x, _ in figs if x == c) // 6) for c in order)
    cats = sum(1 for c in order if any(x == c for x, _ in figs))
    png = chrome_shot(doc, reel.p.review / ("motion-gallery.png" if bundled else "template-gallery.png"), w=1600, h=int(130 + cats * 60 + rows_n * (cw * 16 / 9 + (190 if bundled else 70))))
    return {"gallery": str(png), "page": str(doc), "shown": len(figs), "drafts": sum(1 for r in recs if r["_draft"]),
            "skipped": skipped, "coverage": TP.coverage()}
