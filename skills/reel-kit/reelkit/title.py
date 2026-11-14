"""Title card: centered, ink on paper, Display 54 px, the user's line break and exact case, no accent.
Fully visible on frame 0 (the thumbnail), no entrance. Shown 0 to title_end (null = the whole reel).
Placement (title_y) comes from talking-head/scripts/title_safe_check.py, never a fixed top."""
import html, re

SYMBOLS = "→←↑↓↔✓✗×•…★"   # set in the Body font: display fonts often lack them (many have no arrow)

CSS = """
.tcard { position: absolute; left: 0; right: 0; margin: 0 auto; width: fit-content; max-width: 860px; padding: 16px 40px; border-radius: 10px;
  background: var(--paper); border: 2px solid var(--line); box-shadow: 0 16px 36px var(--shadow);
  font-family: "Display"; font-weight: var(--display-weight); font-size: 54px; line-height: 1.08; color: var(--ink); text-align: center; }
.tband { position: absolute; left: 0; top: 0; width: 1080px; background: var(--paper); border-bottom: 2px solid var(--line); }
.tcard .sym, .tcard .arw { font-family: "Body"; font-weight: 800; }
"""


def title_html(reel):
    r = reel.r
    if r.get("title_html"):
        return r["title_html"]
    t = r.get("title", "")
    parts = [html.escape(p) for p in re.split(r"<br\s*/?>|\n", t)]
    out = "<br>".join(parts)
    return "".join(f'<span class="sym">{c}</span>' if c in SYMBOLS else c for c in out)


def band_html(reel):
    b = reel.r.get("band")
    return f'<div class="tband" style="height: {b["h"]}px"></div>' if b and b.get("h") else ""


def _style(reel):
    """top from title_y; optional title_size (px) overrides the 54 px default."""
    st = f'top: {reel.r.get("title_y", 220)}px'
    return st + (f'; font-size: {reel.r["title_size"]}px' if reel.r.get("title_size") else "")


def composition(reel, theme_css):
    return f"""<template>
  <style>
    {theme_css}
    #root {{ position: absolute; inset: 0; background: transparent; }}
    #root * {{ box-sizing: border-box; margin: 0; padding: 0; }}
    {CSS}
  </style>
  <div id="root" data-composition-id="title" data-width="1080" data-height="1920">
    {band_html(reel)}<div id="tcard" class="tcard" style="{_style(reel)}">{title_html(reel)}</div>
  </div>
  <script>
    window.__timelines["title"] = gsap.timeline({{ paused: true }});
  </script>
</template>
"""


def static(reel, t):
    if not (reel.r.get("title") or reel.r.get("title_html")) or t >= reel.title_end:
        return ""
    return band_html(reel) + f'<div class="tcard" style="{_style(reel)}">{title_html(reel)}</div>'


def glyph_check(reel, font_path):
    """Characters in the title the Display font can't draw (needs fontTools; skipped without it)."""
    try:
        from fontTools.ttLib import TTFont
    except ImportError:
        return None
    cmap = TTFont(font_path).getBestCmap()
    text = re.sub(r"<[^>]+>", "", reel.r.get("title", ""))
    return sorted({c for c in text if not c.isspace() and ord(c) not in cmap and c not in SYMBOLS})
