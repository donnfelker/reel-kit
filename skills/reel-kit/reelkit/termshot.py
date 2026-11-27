"""termshot: a text file drawn as a terminal window PNG, for B-roll windows when there is no real screenshot.

Line marks (the mark and one space are removed):
  "$ cmd"   a prompt line: user@host in green, the command in white (--prompt sets user@host:dir)
  "! text"  red (errors, failed logins)
  "+ text"  green (ok, done)
  "~ text"  dim grey (timestamps, notes)
  "* text"  accent orange (the line to look at)
  anything else: light grey
Mock-ups are illustrations: never put a real secret, address or name in them.
"""
import html
import pathlib

from .core import THR, chrome_shot

COLORS = {"!": "#ff6b6b", "+": "#7ee787", "~": "#7d8590", "*": "#ff9e64"}


def render(src, out, title="ubuntu@vps: ~", prompt="ubuntu@vps:~", width=1200, size=30):
    lines = pathlib.Path(src).read_text().rstrip("\n").splitlines()
    rows = []
    for ln in lines:
        mark, rest = (ln[0], ln[2:]) if len(ln) > 1 and ln[0] in "$!+~*" and ln[1] == " " else ("", ln)
        if mark == "$":
            rows.append(f'<div><span style="color:#7ee787">{html.escape(prompt)}</span><span style="color:#79c0ff">$</span> '
                        f'<span style="color:#f0f6fc">{html.escape(rest)}</span></div>')
        else:
            rows.append(f'<div style="color:{COLORS.get(mark, "#c9d1d9")}">{html.escape(rest) or "&nbsp;"}</div>')
    font = (THR / "assets/fonts/RobotoMono.ttf").resolve().as_uri()
    lh = round(size * 1.45)
    h = 64 + 40 + len(lines) * lh + 40
    page = f"""<!doctype html><meta charset=utf-8><style>
@font-face {{ font-family: M; src: url({font}); }}
html, body {{ margin: 0; background: #0d1117; width: {width}px; height: {h}px; overflow: hidden; }}
.bar {{ height: 64px; background: #1f2428; display: flex; align-items: center; padding: 0 24px; gap: 14px; position: relative; }}
.d {{ width: 20px; height: 20px; border-radius: 50%; }}
.t {{ position: absolute; left: 0; right: 0; text-align: center; font: 500 24px -apple-system, Helvetica, sans-serif; color: #8b949e; }}
.b {{ padding: 40px 36px; font: 400 {size}px/{lh}px M, monospace; white-space: pre; }}
</style><div class="bar"><div class="d" style="background:#ff5f57"></div><div class="d" style="background:#febc2e"></div>
<div class="d" style="background:#28c840"></div><div class="t">{html.escape(title)}</div></div><div class="b">{"".join(rows)}</div>"""
    out = pathlib.Path(out)
    page_file = out.with_suffix(".html")
    page_file.write_text(page)
    chrome_shot(page_file, out, w=width, h=h)
    page_file.unlink()
    return {"png": str(out), "size": f"{width}x{h}", "lines": len(lines)}
