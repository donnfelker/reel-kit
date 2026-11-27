# Layout

**Safe zone.** Every reel is laid out in one loose zone, whatever platforms it posts to: Instagram's, px from each edge of 1080x1920.

| Edge | px | Covers |
|---|---|---|
| Top | 150 (y 0 to 150) | the phone's notch and status bar |
| Bottom | 320 (y 1600 to 1920) | the username and the first line of the caption |
| Left, right | 60 each (x 0 to 60, 1020 to 1080) | the screen edges, so the video can scale |

The zone is kept loose on purpose: the full platform UI (Reels header, right rail of buttons, a caption opened to three lines) would leave almost no room, and viewers expect some overlap there.

- `"safe_zone"` in the style or `reel.json` picks another profile from `${CLAUDE_PLUGIN_ROOT}/skills/reel-kit/platforms/` (`tiktok`, `youtube`, `stories`). Default `instagram`. `"platforms"` sets only the masters and the copy, not the zone.
- Past the zone `validate` fails. Two elements on screen at the same time whose boxes overlap also fail; anything outside the layout column is a warning. Every message names the element and the numbers.
- The profile grid crop (the 4:5 middle, y 285 to 1635) applies to the cover only: `reel-thumbnail` checks it, the storyboard does not.
- The contact sheet and frame grids shade the zone red, with a legend (also in `storyboard.md`). `$K sheet --no-zones` and `$K grid --no-zones` leave it off.

**Layout.** `"layout"` in the theme (the style), defaults in the bundled `clean` theme; `reel.json` `"layout"` overrides one reel:

```json
{"captions": {"position": "lower", "y": null, "max_width": 860},
 "title": {"slot": "auto", "y": null},
 "cards": {"zone": "lower"},
 "column": [60, 1020]}
```

| Key | Values | Position (Instagram numbers) |
|---|---|---|
| `captions.position` | `lower` | 16 px above the bottom line: y 1472 to 1584 |
| | `middle`, `upper`, `over-face` | centered (y 904), y 480, y 760 (over the face, only when the user picks it) |
| | `custom` | `captions.y` (needed) |
| `title.slot` | `auto` | `title_y` from `$K titlecheck` (face-tracked), else `top` |
| | `top`, `bottom`, `chest` | the top line (y 150); just above the captions; `title_y`, else y 1000 |
| `cards.zone` | `lower`, `upper`, `center` | just above the captions; 24 px under the top line (y 174); centered |
| `column` | `[x0, x1]` | every element stays inside (x 60 to 1020) |

`title.y` and `captions.y` set a position directly. `reel.json` `caption_y`, `title_y` and `card_y` still work and win over the slot. Element sizes come from `reelkit/layout.py`.

**Cutout:**
- Canvas: theme `paper`.
- Footage: `left:27px; top:448px; width:1026px; height:1824px`, `clip-path: inset(512px 33px 412px 33px round 44px)`.
- Cutout layer: same box, stacked on top, `clip-path: inset(0 0 1312px 0)` so only head and hands above the frame edge show.
- Cards: top half (top 350).
- Captions: top 1450, `dark` pill (reads against a white shirt).
- Hook cold open: card in the top half; hook clip offset by the measured head-height difference.

These values were tuned for one camera setup. Re-check them on a new setup with the title placement check and a contact sheet.

