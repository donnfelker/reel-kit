---
name: reel-storyboard
description: Plan a reel after the A-cut is approved - one scene per beat in scenes.json (A-roll, punch-ins, B-roll, photos, plates, title, captions), place the title with the safe-area check, and produce the contact sheet and storyboard.md for approval. Use before any HyperFrames build or render, or when the user asks to see the storyboard or a contact sheet.
---

# Reel storyboard and contact sheet

No build or render before the user approves this. The sheet is mocked with the build's own HTML, so it shows what will render. `K=${CLAUDE_PLUGIN_ROOT}/skills/reel-kit/bin/reelkit`. Formats: the reel-kit skill.

## Steps

1. **reel.json:**
   - `acut` and `duration` come from the approved A-cut.
   - `title` and its line break are the user's exact text and case.
   - `title_end`: `null` to pin the title for the whole reel; "show only at the start" means a time (seconds or an anchor).
   - `captions`: `pills`, unless the user asked for one white word at a time (`oneword`).
   - `keys`: the words that stay accent.
   - `questions`: anything you need answered.
2. **Title placement** (any reel with a title):
   ```sh
   python3 -m venv work/.venv && work/.venv/bin/pip install "opencv-python-headless<5" numpy fonttools
   $K titlecheck work/acut-norm.mp4 --title-h <card px> --one-line-h <one-line px>
   ```
   Set `title_y` from the first slot that passes (top at y 220, top on one line, bottom at y 1274). If it isn't the top, tell the user why, with the numbers (example: "head top reaches y 259, so both top slots fail"). Spot-check the `worst_at_s` frame.
3. **scenes.json.** Skip it for the Simple preset.
   - One scene per beat of `transcripts/acut.transcript.md`. Each claim gets a picture.
   - Use word anchors (`"@debt-0.1"`) for anything that lands on a word.
   - B-roll cadence and clip choice: reel-broll.
   - Plates: cards and counters for numbers and rules, a phone for screenshots, a page for a prompt to copy, split windows for a cutout layout (reel-cutout).
   - Use the saved design system for plate copy and look: load `design_system.skill`, or read `design_system.path` (DESIGN.md). Colors and fonts come only from the theme.
4. **Validate and mock:**
   ```sh
   $K validate      # gaps, missing files, clips too short, cards overlapping
   $K sheet         # --plain 5 adds a plain talking-head row when two versions are being compared
   ```
   - If B-roll is baked (`$K picture`), the sheet uses the real frames from `work/picture.mp4`; otherwise it rebuilds each still from its source.
   - Visual options the user picked (grade, despeck) go on the sheet from their real output files.
5. **Look at the sheet yourself** before sending it. Check for:
   - text past x 940 or above the red y 220 line;
   - plates on the chin;
   - a caption wider than the column;
   - a title over hair;
   - a frame with no picture for its claim.

   Then `open storyboard/contact-sheet.png storyboard/storyboard.md`.
6. **Checkpoint (stop):** the user approves, answers the open questions and supplies any on-screen text. Fix only what they asked, re-run `$K sheet`, and show it again.

## Notes

- When the A-cut changes, anchored times move with it; fixed seconds don't. Re-run `validate` after any A-cut change.
- Two versions to compare (B-roll vs plain): one storyboard; the plain cut is `$K build --simple --project project-plain` (A-roll, title, captions, no scenes). `$K sheet --plain 5` shows it on the same sheet.
