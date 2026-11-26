# Layout

**Standard zones, 1080x1920:**

| Zone | Position |
|---|---|
| Top safe line (iPhone cutout + Instagram header above it) | y 220; nothing above it |
| Top tags | y 220 to 310 |
| Face | y 350 to 1100 |
| Captions | y 1122 to 1234 |
| Bottom title slot (when the head blocks the top) | top y 1274, keep above y 1600 |
| Cards | y 1260 to 1600 |
| Keep clear (Instagram UI) | below about y 1600 for text that must be read; a plate edge running lower is fine |
| Width column, all graphics | x 80 to 940 (right-side buttons at x > 960; tall phones crop ~50 px per side) |

Applies to `.card`, `#modes-grid`, `#study-stage`, `.cap-g`, and in cutout also `.top-tag`, the video frame and its shadow.

**Cutout:**
- Canvas: theme `paper`.
- Footage: `left:27px; top:448px; width:1026px; height:1824px`, `clip-path: inset(512px 33px 412px 33px round 44px)`.
- Cutout layer: same box, stacked on top, `clip-path: inset(0 0 1312px 0)` so only head and hands above the frame edge show.
- Cards: top half (top 350).
- Captions: top 1450, `dark` pill (reads against a white shirt).
- Hook cold open: card in the top half; hook clip offset by the measured head-height difference.

These values were tuned for one camera setup. Re-check them on a new setup with the title placement check and a contact sheet.

