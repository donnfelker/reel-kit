---
name: reel-thumbnail
description: Make the cover and thumbnail of a reel. Picks 3 candidate frames (face on camera, eyes open, sharp), draws the title text in the theme or in a saved reference style, and writes final/<slug>-cover.jpg (1080x1920) and final/<slug>-thumb.jpg (1280x720) when YouTube is a platform. Also saves a thumbnail style from a reference image the user shares. Use at Stop 3 after the render, or when the user wants a new cover, a different frame or cover text, or to match a thumbnail style. Not for a new reel: /reel-kit:talking-head runs this stage as part of the whole flow.
---

# Reel thumbnail

> Part of the `/reel-kit:talking-head` flow, which runs this skill at the right stage. For a new reel, start with `/reel-kit:talking-head`; use this skill directly only to redo this one part. When you start this stage and when you stop for the user, write `reel.json` → `status` (`stage`, `waiting_on`, `updated`).

`K=${CLAUDE_PLUGIN_ROOT}/skills/reel-kit/bin/reelkit`, run from the video folder.

| Reads | Writes |
|---|---|
| the A-cut (else the picture track or newest render), the `thumbnail` option, `$STATE/thumbnails/<name>.json`, the theme | `work/thumbnail/` (candidates, `cover_<ts>.jpg`, `thumb_<ts>.jpg`, `thumbnail.json`), `review/thumbnail-candidates.png`, `final/<slug>-cover.jpg`, `final/<slug>-thumb.jpg` |

## The option

The style key `thumbnail` (reel.json, then the style, then the profile) says how the cover is made. The brief asks it once per style.

| Value | What happens |
|---|---|
| `frame` (default) | a frame of this video with the title text in the theme |
| `reference:<name>` | the same, laid out by `$STATE/thumbnails/<name>.json` |
| `none` | nothing is made; the user sets the cover on the platform. Skip this stage and say so in one line |

## Steps

1. Run `$K thumbnail candidates`. It samples 24 frames, keeps the best one from each third of the reel and writes `review/thumbnail-candidates.png`. With `work/.venv` (OpenCV, the same venv as `titlecheck`) it prefers a face, then two open eyes, then the sharpest frame. Without it, it ranks by sharpness only and says so in `scored`. The dashed box on each frame is the profile grid crop.
2. Show the sheet at Stop 3 and ask which frame to use (AskUserQuestion, one option per candidate with its time). The user can also name another time.
3. Cover text: `reel.json` → `thumbnail_text`, else the title. Keep it to the style's `max_words` (5 by default); `make` prints a `warn` when it is over. Propose a shorter line when the title is long.
4. Run `$K thumbnail make --frame <seconds> [--text "..."]`. It writes the cover, and the YouTube thumbnail when YouTube is a platform, into `work/thumbnail/` and `final/`. Text shrinks in 4 px steps until it fits its area, never below the readable size.
5. Open `final/<slug>-cover.jpg` (and `-thumb.jpg`) and check by eye that the text covers no part of the face.
6. Run `$K verify thumbnail`. Passing looks like `0 failed`: text inside the grid crop, contrast at least 4.5:1 for every text and color pair, text at least 12 px tall when the image is shown 200 px wide.

`$K deliver` copies the cover and thumbnail into the delivery (from `final/`, else the newest in `work/thumbnail/`).

## Use my reference style

When the user shares a thumbnail they like (a screenshot, an image file or a saved style name):

1. Read the image yourself. No code analyzes it.
2. Write `$STATE/thumbnails/<name>.json` with what you see. Leave out any key you can't tell; the default applies.
3. Set `"thumbnail": "reference:<name>"` in the style (`$STATE/styles/<style>/style.json`) or in `reel.json` for one reel. Offer it as the default for later reels.
4. Run `make` and show the cover beside the reference. Adjust the JSON until the user says it matches.

| Key | Values | Default |
|---|---|---|
| `text_size` | px on the 1080 wide cover (raised to 93 for the cover and 110 for the YouTube size, the readable minimum) | 130 |
| `max_words` | words of cover text | 5 |
| `placement` | `top`, `middle`, `bottom` of the grid crop | `bottom` |
| `font` | `display`, `body`, `mono` (the theme's fonts) | `display` |
| `treatment` | `outline` (light text, dark outline) or `card` (dark text on a light card) | `outline` |
| `accent` | the word in the accent color: `last`, `first`, `none`, or the word itself | `last` |
| `case` | `upper` or `as-is` | `upper` |
| `colors` | `text`, `outline`, `card`, `card_text`, `accent`: a theme color name (`paper`, `ink`, `accent`...) or a hex value | `paper`, `ink`, `paper`, `ink`, `accent` |

Example: `{"text_size": 150, "max_words": 4, "placement": "top", "font": "display", "treatment": "card", "accent": "last", "case": "upper"}`.

## Changes after review

- Another frame or text: run `make` again with the new `--frame` or `--text`. Earlier versions stay in `work/thumbnail/`; `final/` gets the new one.
- A contrast row fails: change `colors` in the thumbnail style (or the theme's accent) until the pair passes.
- Text outside the grid crop: shorten the text or use `placement` `middle`.
- Another layout once: `--style <name>` uses a saved style for this run only.
