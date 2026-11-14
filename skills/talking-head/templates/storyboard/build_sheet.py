"""Contact sheet for the Simple preset (and a quick look-check for Full). Run from <video>/storyboard: python3 build_sheet.py

Reads ../reel.json (title, title_y, video) and ./theme.css (scripts/apply_theme.py <theme> .).
Mocks 10 frames spread over the A-cut: still + pinned title card + the caption pill for that moment,
then screenshots contact.html to contact-sheet.png with headless Chrome. Also draws the y 220 safe line.
"""
import json, re, subprocess, os, html, pathlib
HERE = pathlib.Path(__file__).parent
R = json.load(open(HERE.parent / "reel.json"))
VIDEO = HERE.parent / R.get("acut", "work/acut-norm.mp4")
TOP = R.get("title_y", 220); TITLE = R["title"]; N = R.get("frames", 10)
CH = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
THEME = (HERE / "theme.css").read_text()
words = [w for s in json.load(open(HERE.parent / "transcripts/acut.json"))["segments"] for w in s["words"]]
groups, cur = [], []
for i, w in enumerate(words):
    cur.append(w); nxt = words[i + 1] if i + 1 < len(words) else None
    if len(cur) == 3 or re.search(r"[.,?!]$", w["word"].strip()) or (nxt and nxt["start"] - w["end"] > 0.35):
        groups.append(cur); cur = []
if cur: groups.append(cur)
picks = [groups[round(i * (len(groups) - 1) / (N - 1))] for i in range(N)]
CSS = THEME + f"""
html,body{{margin:0;width:1080px;height:1920px;overflow:hidden}}
.f{{position:relative;width:1080px;height:1920px;background-size:cover}}
.safe{{position:absolute;left:0;right:0;top:220px;border-top:3px dashed rgba(255,0,0,.6)}}
.title{{position:absolute;top:{TOP}px;left:0;right:0;margin:0 auto;width:fit-content;padding:16px 40px;border-radius:10px;background:var(--paper);
  border:2px solid var(--line);box-shadow:0 16px 36px var(--shadow);font:var(--display-weight) 54px/1.08 "Display";color:var(--ink);text-align:center}}
.cap{{position:absolute;left:80px;right:140px;top:1122px;height:112px;display:flex;align-items:center;justify-content:center}}
.cap span{{display:inline-flex;gap:24px;padding:14px 28px;border-radius:10px;background:var(--paper);border:2px solid var(--line);
  box-shadow:0 12px 30px var(--shadow);font:var(--display-weight) 62px/1.05 "Display";text-transform:var(--caption-case);color:var(--ink);white-space:nowrap}}
.cap b{{color:var(--accent);font-weight:inherit}}
"""
(HERE / "stills").mkdir(exist_ok=True); cells = []
for k, g in enumerate(picks):
    t = g[0]["start"] + 0.12
    still = f"stills/f{k:02d}.jpg"
    subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-ss", f"{t:.2f}", "-i", str(VIDEO), "-frames:v", "1", "-q:v", "3", str(HERE / still)], check=True)
    ws = [html.escape(re.sub(r"[,?!.]$", "", w["word"].strip())) for w in g]
    cap = " ".join(f"<b>{w}</b>" if j == 0 else w for j, w in enumerate(ws))
    (HERE / f"f{k:02d}.html").write_text(f'<!doctype html><meta charset=utf-8><style>{CSS}</style><div class=f style="background-image:url({still})"><div class=safe></div><div class=title>{TITLE}</div><div class=cap><span>{cap}</span></div></div>')
    subprocess.run([CH, "--headless=new", "--disable-gpu", "--hide-scrollbars", "--force-device-scale-factor=1", "--window-size=1080,1920", f"--screenshot={HERE}/stills/r{k:02d}.png", f"file://{HERE.resolve()}/f{k:02d}.html"], check=True, capture_output=True)
    cells.append((f"stills/r{k:02d}.png", t, " ".join(ws)))
grid = "".join(f'<figure><img src="{p}"><figcaption>{t:5.2f}s · {c}</figcaption></figure>' for p, t, c in cells)
(HERE / "contact.html").write_text(f"""<!doctype html><meta charset=utf-8><style>{THEME}
body{{margin:0;background:#f4f4f4;font-family:"Body";color:#111;padding:40px}} h1{{font:800 34px "Body";margin:0 0 6px}} p{{margin:0 0 24px;font-size:18px}}
.g{{display:grid;grid-template-columns:repeat(5,1fr);gap:20px}} img{{width:100%;display:block;border-radius:6px}} figure{{margin:0}} figcaption{{font:500 16px "Body";margin-top:6px}}</style>
<h1>{re.sub('<br>', ' ', TITLE)}: contact sheet</h1><p>red dashed line = y 220 safe line (nothing above it)</p><div class=g>{grid}</div>""")
subprocess.run([CH, "--headless=new", "--disable-gpu", "--hide-scrollbars", "--force-device-scale-factor=1", "--window-size=2000,1560", f"--screenshot={HERE}/contact-sheet.png", f"file://{HERE.resolve()}/contact.html"], check=True, capture_output=True)
print("contact-sheet.png")
