"""Theme preview: two 1080x1920 frames side by side, drawn with the build's own CSS (title card, caption pill,
text card, number card, code page), so a new or changed theme can be judged before any reel uses it."""
import pathlib, tempfile
from .core import STATE, chrome_shot, ffmpeg, theme
from . import captions, plates as P, title as T


def frame(bg, body):
    return f'<div class="f" style="background:{bg}">{body}</div>'


def preview(name, out=None, still=None, at=1.0):
    out = pathlib.Path(out or STATE / "previews" / f"{name}.png")
    out.parent.mkdir(parents=True, exist_ok=True)
    d = pathlib.Path(tempfile.mkdtemp(prefix="reelkit-preview-"))
    theme(name, d)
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
    css = (d / "theme.css").read_text() + P.CSS + T.CSS + captions.SHEET_CSS
    html = f"""<!doctype html><html><head><meta charset="utf-8"><style>{css}
html,body{{margin:0;width:2160px;height:1920px;overflow:hidden;font-family:Body}}
.f{{position:relative;float:left;width:1080px;height:1920px;overflow:hidden}}
.sw{{position:absolute;left:80px;bottom:120px;display:flex;gap:10px}}.sw i{{width:90px;height:90px;border-radius:12px;border:2px solid #fff;display:block}}
</style></head><body>{frame(bg, a)}{frame(bg, b + '<div class="sw">' + "".join(f'<i style="background:var(--{k})"></i>' for k in ("paper","ink","accent","line","muted","dark")) + "</div>")}</body></html>"""
    (d / "preview.html").write_text(html)
    chrome_shot(d / "preview.html", out, w=2160, h=1920)
    return {"theme": name, "png": str(out)}
