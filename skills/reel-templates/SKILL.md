---
name: reel-templates
description: Build a motion graphics template library up front, so the first reels reuse finished graphics instead of making each one from scratch. Drafts 2 or 3 templates per plate category (listicle, quote, stat, chart, progress, comparison, definition, process, code, cta, hook) in the user's theme, in parallel when subagents are available, draws them all on one gallery page over the user's own footage, and saves the ones they tick. Use when the user says "build my template library", "seed my templates", "make me a set of motion graphics", "show me my templates", or when a new look has no saved templates. Needs a video folder (any reel with an A-cut) to draw on.
---

# Reel templates

> Optional. Runs when the user asks for templates, in any video folder that has an A-cut. A template is a saved plate: one layout in the current theme. For a full set of graphics in a style of their own, or like a video they like, use `/reel-kit:reel-motion-library`.

`K=${CLAUDE_PLUGIN_ROOT}/skills/reel-kit/bin/reelkit`. `$STATE` is the active state folder (`$K state` prints it). Run from the video folder.

Coming up with a graphic is slow; picking from a wall of them is fast. So make many, show them all at once, and let the user choose.

| Reads | Writes |
|---|---|
| the theme, `$STATE/templates/`, the A-cut (as the background) | `work/template-drafts/<name>.json`, `review/template-gallery.png`, `review/templates/gallery.html`, `$STATE/templates/<name>.json` for each pick |

## 1. See what's missing

```sh
$K template coverage
```

`empty` lists the categories with no saved template. Seed those first. Passing: you know how many drafts each category needs (default 2 or 3 each, 20 to 30 in all; ask only if the user named a number).

The kit also has ready-made motion graphics that need no template (`$K motion gallery` draws them all in this look). Show that page first: the user may only want templates for what it doesn't cover.

## 2. Write the drafts

One file per draft in `work/template-drafts/`. A draft is a plate exactly as in `scenes.json` (reel-kit skill, Plates) with no times, plus a name and a category:

```json
{"name": "stat-count-up", "category": "stat", "description": "A number that counts up, with a label",
 "type": "counter", "to": 2300, "suffix": "+", "sub": "days in a row"}
```

Rules:
- **Media-free types only:** `card`, `counter`, `motion`, `board`, and `page` with `text`. A `phone`, `window` or `split` needs a picture from a real reel; save those from a reel at Stop 3 instead.
- **A `motion` draft** is for a graphic the user wants every time, at a set size or place. It keeps the graphic, `y`, `scale` and its few look fields; the words and numbers are only the example, and each reel brings its own. Start from `$K motion show <graphic>`.
- **Boards are for what the ready-made graphics don't draw.** Don't rebuild one as a board.
- **Example copy is generic** ("Example", "Step one", "2,300+"), short, and shaped like real copy. Nothing from the user's footage.
- **Vary structure inside a category, not color.** Three listicle drafts differ in layout (one card per item, a stacked board, a checklist that ticks), never in hex values. Colors and fonts come only from the theme.
- **Boards** place items by center in frame px. Stay inside x 60 to 1020. A board that fills the frame is drawn over a blurred frame; a board with `"canvas": "top"` keeps the speaker visible below.
- Names are lowercase with dashes, and say the structure (`compare-two-columns`, `steps-three-nodes`).
- Load the saved design system for taste (`design_system.skill` or DESIGN.md) before writing.

**In parallel, when you can.** With a subagent tool, split the categories across 3 to 5 subagents and give each: this section, the plate spec (the top of `${CLAUDE_PLUGIN_ROOT}/skills/reel-kit/reelkit/plates.py` and reel-kit's Plates section), the theme name, its categories, and the folder to write to. Each writes its drafts and reports the file names. Without subagents, write them yourself, one category at a time.

Passing: every file in `work/template-drafts/` loads (step 3 stops on the first one that doesn't, and names it).

## 3. Show the gallery

```sh
$K template gallery --drafts work/template-drafts     # --category <c> for one category
```

It draws every saved template and every draft once, settled, with its example copy, over this reel's frame in the reel's theme. Passing: the JSON shows `shown` equal to saved plus drafts, minus `skipped` (each skipped one says why).

**Look at `review/template-gallery.png` yourself first.** Fix or delete a draft whose text overflows its card, runs past x 1020, sits on the face, or looks the same as another. Then run the gallery again.

Open `review/templates/gallery.html` for the user (`$K reveal`). Ask them to tick the drafts to keep and press **Copy my picks**, then paste the line back. It reads `keep templates: stat-count-up, steps-three-nodes`.

## 4. Save the picks

For each name in the line:

```sh
$K template add work/template-drafts/<name>.json
```

It never overwrites: a taken name stops with a message, so rename the draft. Drafts the user didn't tick stay in `work/template-drafts/`; delete nothing.

Passing: `$K template coverage` shows the new counts. Say in one line how many were saved and which categories are still empty.

## 5. Use them

The storyboard reuses saved templates by category on its own (reel-storyboard step 3). To make one of them the way every reel opens, set the style's `opener` to its name (reel-storyboard, Opener).

## Changes after review

- "More like this one": write 3 to 5 new drafts that vary that draft's structure, then the gallery again with `--category`.
- "Wrong look on all of them": the theme is wrong, not the drafts. Go to reel-design-system, then run the gallery again; nothing in a draft holds a color.
- A saved template the user no longer wants: give them the exact delete command for `$STATE/templates/<name>.json`; never run it.
