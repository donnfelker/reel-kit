# Layout

**Safe zones.** Each platform has a profile in `${CLAUDE_PLUGIN_ROOT}/skills/reel-kit/platforms/<name>.json`: px from each edge of 1080x1920 as `[soft, hard]`.

| Profile (alias) | Top | Bottom | Right rail |
|---|---|---|---|
| `instagram-reels` (`instagram`), `facebook-reels` (`facebook`) | 220 to 270 | 430 to 670 | 65 to 130 |
| `instagram-stories` (`stories`) | 250 | 250 | none |
| `tiktok` | 130 to 160 | 480 to 485 | 120 to 140 |
| `youtube-shorts` (`youtube`) | 110 | 420 | 140 |

Instagram also has the grid crop: the 1080x1350 middle (y 285 to 1635) is all the profile grid shows.

- The platforms come from `reel.json` `"platforms"`, else the profile's, else `instagram`. Several platforms use the union: the largest zone on each edge.
- Past a hard line (the larger number) `validate` fails. The soft line is drawn on the sheet only. A title outside the grid crop is a warning.
- `validate` also fails two elements on screen at the same time whose boxes overlap, and warns on anything outside the layout column. Every message names the element and the numbers.
- The contact sheet and frame grids shade the hard zones red, draw the soft line dashed white and the grid crop yellow, with a legend (also in `storyboard.md`). `$K sheet --no-zones` and `$K grid --no-zones` leave it off.

**Layout.** `"layout"` in the theme (the style), defaults in the bundled `clean` theme; `reel.json` `"layout"` overrides one reel:

```json
{"captions": {"position": "lower", "y": null, "max_width": 860},
 "title": {"slot": "auto", "y": null},
 "cards": {"zone": "lower"},
 "column": [80, 940]}
```

| Key | Values | Position (Instagram numbers) |
|---|---|---|
| `captions.position` | `lower` | 16 px above the bottom hard line: y 1122 to 1234 |
| | `middle`, `upper`, `over-face` | centered (y 904), y 480, y 760 (over the face, only when the user picks it) |
| | `custom` | `captions.y` (needed) |
| `title.slot` | `auto` | `title_y` from `$K titlecheck` (face-tracked), else `top` |
| | `top`, `bottom`, `chest` | the top hard line or grid crop top (y 285); just above the captions; `title_y`, else y 1000 |
| `cards.zone` | `lower`, `upper`, `center` | just above the captions; 24 px under the top hard line; centered |
| `column` | `[x0, x1]` | every element stays inside (x 80 to 940) |

`title.y` and `captions.y` set a position directly. `reel.json` `caption_y`, `title_y` and `card_y` still work and win over the slot. Element sizes come from `reelkit/layout.py`.

**Cutout:**
- Canvas: theme `paper`.
- Footage: `left:27px; top:448px; width:1026px; height:1824px`, `clip-path: inset(512px 33px 412px 33px round 44px)`.
- Cutout layer: same box, stacked on top, `clip-path: inset(0 0 1312px 0)` so only head and hands above the frame edge show.
- Cards: top half (top 350).
- Captions: top 1450, `dark` pill (reads against a white shirt).
- Hook cold open: card in the top half; hook clip offset by the measured head-height difference.

These values were tuned for one camera setup. Re-check them on a new setup with the title placement check and a contact sheet.

