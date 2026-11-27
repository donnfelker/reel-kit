"""Title card: centered, ink on paper, the user's line breaks and exact case, no accent.
Fully visible on frame 0 (the thumbnail), no entrance. title_style:
  pinned  Display 54 px (or title_size), 0 to title_end (null = the whole reel)
  intro   large Display text fitted to the column (about 96 to 120 px), 0 to title_end (default 4 s)
  none    no title
A title that ends before the reel does leaves with a short exit and a whoosh.
Placement: layout.title_y (style layout.title.slot; auto = title_y from talking-head/scripts/title_safe_check.py), never a fixed top."""
import html, re

SYMBOLS = "→←↑↓↔✓✗×•…★"   # set in the Body font: display fonts often lack them (many have no arrow)

CSS = """
.tcard { position: absolute; left: 0; right: 0; margin: 0 auto; width: fit-content; max-width: 800px; padding: 16px 40px; border-radius: 10px;
  background: var(--paper); border: 2px solid var(--line); box-shadow: 0 16px 36px var(--shadow);
  font-family: "Display"; font-weight: var(--display-weight); font-size: 54px; line-height: 1.08; color: var(--ink); text-align: center; }
.tband { position: absolute; left: 0; top: 0; width: 1080px; background: var(--paper); border-bottom: 2px solid var(--line); }
.tcard .sym, .tcard .arw { font-family: "Body"; font-weight: 800; }
.tcard.intro { padding: 22px 44px; line-height: 1.02; border-radius: 14px; box-shadow: 0 22px 50px var(--shadow); text-wrap: balance; }
"""

INTRO_DEFAULT_END = 4.0
INTRO_MAX, INTRO_MIN = 120, 72
CHAR_W = 0.62            # average glyph width of a heavy display face, in em
# centered on x 540, a title wider than 800 crosses x 940 (the right rail; the column is x 80 to 940)
TITLE_W = 800
PAD_X, PAD_Y = {"pinned": (40, 16), "intro": (44, 22)}, {"pinned": 16, "intro": 22}
LINE_H = {"pinned": 1.08, "intro": 1.02}


def style(reel):
    if not (reel.r.get("title") or reel.r.get("title_html")):
        return "none"
    return reel.r.get("title_style") or "pinned"


def _lines(reel):
    return [re.sub(r"<[^>]+>", "", l).strip() for l in re.split(r"<br\s*/?>|\n", reel.r.get("title", ""))]


def _wrap(lines, size, width):
    """Line count after greedy wrapping at this size (the user's breaks are kept)."""
    per = max(1, int(width / (size * CHAR_W)))
    n = 0
    for l in lines:
        cur = 0; k = 1
        for w in l.split():
            if cur and cur + 1 + len(w) > per:
                k += 1; cur = len(w)
            else:
                cur += (1 if cur else 0) + len(w)
        n += k
    return n


def size(reel):
    if reel.r.get("title_size"):
        return int(reel.r["title_size"])
    if style(reel) != "intro":
        return 54
    width = TITLE_W - 2 * PAD_X["intro"][0]
    for sz in range(INTRO_MAX, INTRO_MIN - 1, -4):
        if _wrap(_lines(reel), sz, width) <= 3:
            return sz
    return INTRO_MIN


def height(reel):
    """Card height in px at its size: what the title placement check needs (--title-h)."""
    st = style(reel)
    if st == "none":
        return 0
    k = "intro" if st == "intro" else "pinned"
    sz = size(reel)
    n = _wrap(_lines(reel), sz, TITLE_W - 2 * PAD_X[k][0])
    return int(round(n * sz * LINE_H[k] + 2 * PAD_Y[k] + 4))


def exits(reel):
    """True when the title leaves before the end of the reel (it then gets an exit and a whoosh)."""
    return style(reel) != "none" and reel.title_end < reel.duration - 0.1


def sfx_for(reel):
    if not exits(reel) or reel.r.get("title_sfx") is False:
        return []
    return [(max(0.0, reel.title_end - 0.34), "w1")]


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
    """top from layout.title_y (the style's title slot, or reel.json title_y); the size from size() (54 px pinned, fitted for intro, or title_size)."""
    from .layout import title_y
    st = f'top: {title_y(reel)}px'
    sz = size(reel)
    return st + (f"; font-size: {sz}px" if sz != 54 else "")


def _cls(reel):
    return "tcard intro" if style(reel) == "intro" else "tcard"


def composition(reel, theme_css):
    return f"""<template>
  <style>
    {theme_css}
    #root {{ position: absolute; inset: 0; background: transparent; }}
    #root * {{ box-sizing: border-box; margin: 0; padding: 0; }}
    {CSS}
  </style>
  <div id="root" data-composition-id="title" data-width="1080" data-height="1920">
    {band_html(reel)}<div id="tcard" class="{_cls(reel)}" style="{_style(reel)}">{title_html(reel)}</div>
  </div>
  <script>
    const tl = gsap.timeline({{ paused: true }});
    {f'tl.to("#tcard", {{ opacity: 0, y: -28, scale: 0.96, duration: 0.28, ease: "power2.in" }}, {max(0.0, reel.title_end - 0.3):.3f});' if exits(reel) else ""}
    window.__timelines["title"] = tl;
  </script>
</template>
"""


def static(reel, t):
    if style(reel) == "none" or t >= reel.title_end:
        return ""
    return band_html(reel) + f'<div class="{_cls(reel)}" style="{_style(reel)}">{title_html(reel)}</div>'


def glyph_check(reel, font_path):
    """Characters in the title the Display font can't draw (needs fontTools; skipped without it)."""
    try:
        from fontTools.ttLib import TTFont
    except ImportError:
        return None
    cmap = TTFont(font_path).getBestCmap()
    text = re.sub(r"<[^>]+>", "", reel.r.get("title", ""))
    return sorted({c for c in text if not c.isspace() and ord(c) not in cmap and c not in SYMBOLS})
