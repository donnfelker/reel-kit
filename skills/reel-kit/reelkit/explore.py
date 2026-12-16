"""Look explorer: one page where the user tries palettes, font pairings and card styles on their own frame, live,
and picks. Coming up with a look is slow; picking one from many is fast, so the agent writes many options and the
user chooses.

    reelkit themeexplore <options.json> [--still <clip or image>]             the page (+ a PNG of the first combination)
    reelkit themeexplore <options.json> --pick "palette=a fonts=b card=c" --name <theme>     write the theme

options.json:
{"palettes": [{"name": "warm", "colors": {"paper": "#FFF8F0", "ink": "#1A1A1A", "accent": "#E4572E", "line": "#E8DDD0",
                                           "muted": "#5F574F", "dark": "#161310", "shadow": "rgba(0,0,0,.35)"}}],
 "fonts": [{"name": "geometric", "display": "<file.ttf>", "body": "<file.ttf>", "mono": "<file.ttf>",
            "display_weight": 800, "weight": "100 900"}],
 "cards": ["lifted", "flat", "outline", "accent-line"], "caption_case": ["uppercase", "none"]}
Font paths may start with $SKILL (talking-head), $STATE or ~. "mono" defaults to the bundled Roboto Mono; with no
"fonts" at all the bundled pairing is the only one. Nothing is saved until --pick."""
import html, json, os, pathlib, re, shutil
from .core import CARD_STYLES, STATE, THR, chrome_shot, die, dump, ffmpeg, load
from . import captions, plates as P, title as T

ROLES = ("paper", "ink", "accent", "line", "muted", "dark", "shadow")
BUNDLED = {"name": "bundled", "display": "$SKILL/assets/fonts/Montserrat.ttf", "body": "$SKILL/assets/fonts/Inter.ttf",
           "mono": "$SKILL/assets/fonts/RobotoMono.ttf", "display_weight": 900, "weight": "100 900"}


def _expand(s):
    return pathlib.Path(os.path.expanduser(str(s).replace("$SKILL", str(THR)).replace("$STATE", str(STATE))))


def _lum(hx):
    m = re.fullmatch(r"#?([0-9a-fA-F]{6})", hx or "")
    if not m:
        return None
    c = [int(m.group(1)[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    c = [x / 12.92 if x <= 0.03928 else ((x + 0.055) / 1.055) ** 2.4 for x in c]
    return 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2]


def contrast(a, b):
    """WCAG contrast ratio of two #rrggbb colors, or None when either is not a plain hex."""
    la, lb = _lum(a), _lum(b)
    if la is None or lb is None:
        return None
    hi, lo = max(la, lb), min(la, lb)
    return round((hi + 0.05) / (lo + 0.05), 2)


RULES = (("ink", 7.0), ("accent", 3.0), ("muted", 4.5))      # each against paper (reel-design-system, the theme roles)


def checks(colors):
    out = []
    for role, need in RULES:
        c = contrast(colors.get(role), colors.get("paper"))
        out.append({"pair": f"{role} on paper", "ratio": c, "min": need, "pass": None if c is None else c >= need})
    return out


def options(file):
    o = load(file)
    pals = o.get("palettes") or die("options need at least one palette: {\"name\", \"colors\": {paper, ink, accent, line, muted, dark, shadow}}")
    for p in pals:
        miss = [r for r in ROLES if r not in p.get("colors", {})]
        if not p.get("name") or miss:
            die(f"palette {p.get('name')!r}: missing {', '.join(miss) or 'a name'}")
    fonts = o.get("fonts") or [BUNDLED]
    for f in fonts:
        f.setdefault("mono", BUNDLED["mono"])
        for k in ("display", "body", "mono"):
            if not f.get(k) or not _expand(f[k]).exists():
                die(f"fonts {f.get('name')!r}: {k} file {f.get(k)!r} not found")
        if not f.get("name"):
            die("every font pairing needs a name")
    cards = o.get("cards") or list(CARD_STYLES)
    bad = [c for c in cards if c not in CARD_STYLES]
    if bad:
        die(f"cards {', '.join(bad)}: use {', '.join(CARD_STYLES)}")
    for key, xs in (("palette", pals), ("fonts", fonts)):
        names = [x["name"] for x in xs]
        if len(set(names)) != len(names) or any(not re.fullmatch(r"[a-z0-9][a-z0-9-]*", n) for n in names):
            die(f"{key} names must be unique: lowercase letters, digits and -")
    return {"palettes": pals, "fonts": fonts, "cards": cards, "caption_case": o.get("caption_case") or ["uppercase", "none"],
            "backgrounds": o.get("backgrounds") or []}      # a motion graphics library's backgrounds (library.py)


def page(file, still=None, at=1.0, out=None):
    o = options(file)
    d = pathlib.Path(out or STATE / "previews" / "explore")
    d.mkdir(parents=True, exist_ok=True)
    bg = "linear-gradient(160deg,#6b7480,#2b3036 70%)"
    if still:
        s = pathlib.Path(still).resolve()
        if s.suffix.lower() in (".mp4", ".mov", ".m4v", ".webm"):
            ffmpeg("-ss", str(at), "-i", s, "-frames:v", "1", "-vf", "scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920", d / "still.png")
            s = d / "still.png"
        bg = f"center/cover url('{s.as_uri()}')"
    a = ('<div class="tcard" style="top:260px">Your Title Card<br>Goes Here</div>'
         '<div class="cap cap-pills" style="top:1122px"><span><b class="cap-w">THREE</b><b class="cap-w cap-on">WORD</b><b class="cap-w">PILL</b></span></div>'
         '<div class="card"><div class="mid">Never skip a day.</div><div class="sub">text card</div></div>')
    b = ('<div class="cap cap-oneword" style="top:1122px"><b class="cap-w">ONEWORD</b></div>'
         '<div class="card"><div class="big">2,300+</div><div class="sub">number card</div></div>'
         '<div class="tcard" style="top:260px;font-family:Mono;font-weight:400;font-size:34px">$ mono / code text</div>')
    data = {"palettes": [{"name": p["name"], "colors": p["colors"], "checks": checks(p["colors"])} for p in o["palettes"]],
            "fonts": [{"name": f["name"], "weight": f.get("weight", "100 900"), "dw": f.get("display_weight", 900),
                       **{k: _expand(f[k]).resolve().as_uri() for k in ("display", "body", "mono")}} for f in o["fonts"]],
            "cards": {c: CARD_STYLES[c] for c in o["cards"]}, "cases": o["caption_case"]}
    n = len(o["palettes"]) * len(o["fonts"]) * len(o["cards"]) * len(o["caption_case"])
    doc = d / "explore.html"
    doc.write_text(f"""<!doctype html><html><head><meta charset="utf-8"><style id="faces"></style><style>{P.CSS}{T.CSS}{captions.SHEET_CSS}
html,body{{margin:0;background:#f4f4f4;font-family:-apple-system,Helvetica,Arial,sans-serif;color:#111}}
#stage{{position:fixed;left:24px;top:24px;width:864px;height:768px;overflow:hidden}}
#frames{{width:2160px;height:1920px;transform:scale(.4);transform-origin:0 0;font-family:Body}}
.f{{position:relative;float:left;width:1080px;height:1920px;overflow:hidden;background:{bg}}}
#side{{margin-left:920px;padding:24px 28px 60px 0}} h1{{font-size:26px;font-weight:800;margin:0 0 6px}} h2{{font-size:17px;font-weight:800;margin:20px 0 8px}}
p{{margin:0 0 10px;font-size:15px;line-height:1.4}} .row{{display:flex;flex-wrap:wrap;gap:8px}}
.o{{font-size:15px;padding:8px 12px;border-radius:8px;border:2px solid #ccc;background:#fff;cursor:pointer;display:flex;align-items:center;gap:8px}}
.o.on{{border-color:#111;font-weight:700}} .o i{{width:16px;height:16px;border-radius:4px;display:inline-block;border:1px solid #0002}}
.warn{{color:#b3261e;font-size:13px}} #go{{font-size:16px;font-weight:700;padding:10px 18px;border-radius:8px;border:0;background:#111;color:#fff;cursor:pointer;margin-top:22px}}
#out{{display:block;width:100%;height:44px;margin-top:10px;font:14px Menlo,monospace}}</style></head><body>
<div id="stage"><div id="frames"><div class="f">{a}</div><div class="f">{b}</div></div></div>
<div id="side"><h1>Pick your look</h1><p>{n} combinations. Click through each row; the frames on the left change as you go. Nothing is saved until you copy your pick and paste it back in the chat.</p>
<h2>Colors</h2><div class="row" id="palette"></div><div class="warn" id="warn"></div>
<h2>Fonts</h2><div class="row" id="fonts"></div>
<h2>Cards</h2><div class="row" id="card"></div>
<h2>Caption case</h2><div class="row" id="case"></div>
<button id="go">Copy my pick</button><textarea id="out" readonly placeholder="paste this back in the chat"></textarea></div>
<script>
const D = {json.dumps(data)};
const pick = {{palette: D.palettes[0].name, fonts: D.fonts[0].name, card: Object.keys(D.cards)[0], case: D.cases[0]}};
const root = document.documentElement.style;
function apply() {{
  const p = D.palettes.find(x => x.name === pick.palette), f = D.fonts.find(x => x.name === pick.fonts);
  for (const k in p.colors) root.setProperty("--" + k, p.colors[k]);
  for (const k of ["--card-border", "--card-shadow"]) root.removeProperty(k);
  for (const k in D.cards[pick.card]) root.setProperty(k, D.cards[pick.card][k]);
  root.setProperty("--display-weight", f.dw); root.setProperty("--caption-case", pick.case);
  document.getElementById("faces").textContent = [["Display", f.display], ["Body", f.body], ["Mono", f.mono]]
    .map(([n, u]) => `@font-face {{ font-family: "${{n}}"; src: url("${{u}}"); font-weight: ${{f.weight}}; }}`).join("\\n");
  const bad = p.checks.filter(c => c.pass === false).map(c => `${{c.pair}} is ${{c.ratio}}:1, needs ${{c.min}}:1`);
  document.getElementById("warn").textContent = bad.length ? "Hard to read: " + bad.join("; ") : "";
  for (const key in pick) for (const b of document.querySelectorAll(`#${{key}} .o`)) b.classList.toggle("on", b.dataset.v === pick[key]);
}}
function row(key, names, sw) {{
  const el = document.getElementById(key);
  for (const n of names) {{
    const b = document.createElement("button"); b.className = "o"; b.dataset.v = n;
    b.innerHTML = (sw ? sw(n) : "") + n; b.onclick = () => {{ pick[key] = n; apply(); }}; el.appendChild(b);
  }}
}}
row("palette", D.palettes.map(p => p.name), n => ["paper", "ink", "accent"].map(k => `<i style="background:${{D.palettes.find(p => p.name === n).colors[k]}}"></i>`).join(""));
row("fonts", D.fonts.map(f => f.name)); row("card", Object.keys(D.cards)); row("case", D.cases);
document.getElementById("go").onclick = () => {{
  const out = document.getElementById("out");
  out.value = `look: palette=${{pick.palette}} fonts=${{pick.fonts}} card=${{pick.card}} case=${{pick.case}}`;
  out.select();
  try {{ navigator.clipboard.writeText(out.value); }} catch (e) {{ document.execCommand("copy"); }}
}};
apply();
</script></body></html>""")
    png = chrome_shot(doc, d / "explore.png", w=1500, h=820)
    return {"page": str(doc), "png": str(png), "combinations": n,
            "low_contrast": [{"palette": p["name"], **c} for p in data["palettes"] for c in p["checks"] if c["pass"] is False]}


def write(file, pick, name, about=None):
    """The picked combination as $STATE/themes/<name>.json with its fonts copied beside it. Never overwrites."""
    o = options(file)
    if not re.fullmatch(r"[a-z0-9][a-z0-9-]*", name or ""):
        die("--name: lowercase letters, digits and -")
    kv = dict(re.findall(r"(\w+)=([\w-]+)", pick.replace("look:", "")))
    pal = next((p for p in o["palettes"] if p["name"] == kv.get("palette")), None) or die(f"--pick: no palette {kv.get('palette')!r} in the options")
    f = next((x for x in o["fonts"] if x["name"] == kv.get("fonts", o["fonts"][0]["name"])), None) or die(f"--pick: no fonts {kv.get('fonts')!r} in the options")
    card = kv.get("card", "lifted")
    if card not in CARD_STYLES:
        die(f"--pick: card {card!r} is not one of {', '.join(CARD_STYLES)}")
    tf = STATE / "themes" / f"{name}.json"
    if tf.exists():
        die(f"{tf} exists; pick a new name (themes are never overwritten)")
    fd = STATE / "themes" / f"{name}-fonts"
    fd.mkdir(parents=True, exist_ok=True)
    faces = []
    for fam, k in (("Display", "display"), ("Body", "body"), ("Mono", "mono")):
        src = _expand(f[k])
        if not (fd / src.name).exists():
            shutil.copy(src, fd / src.name)
        for lic in [*src.parent.glob("OFL*.txt"), *src.parent.glob("LICENSE*.txt")]:          # keep the license next to the font
            if not (fd / lic.name).exists():
                shutil.copy(lic, fd / lic.name)
        faces.append({"family": fam, "file": f"$STATE/themes/{name}-fonts/{src.name}", "weight": "100 700" if fam == "Mono" else f.get("weight", "100 900")})
    base = load(THR / "themes/clean.json")
    t = {"name": name, "about": about or f"Picked in the look explorer: palette {pal['name']}, fonts {f['name']}, {card} cards.",
         "fonts": faces, "display_weight": f.get("display_weight", 900), "caption_case": kv.get("case", "uppercase"),
         "card": card, "layout": base["layout"], "colors": {**{r: pal["colors"][r] for r in ROLES}, **pal["colors"]}}      # extra colors (accent2) stay
    dump(tf, t)
    return {"theme": name, "file": str(tf), "fonts": str(fd), "contrast": checks(t["colors"]),
            "next": f"reelkit themepreview {name} --still <clip>"}
