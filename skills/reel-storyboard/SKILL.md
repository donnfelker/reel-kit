---
name: reel-storyboard
description: Plan a reel after the A-cut is approved: one scene per beat in scenes.json (A-roll, punch-ins, B-roll, photos, plates, title, captions), place the title with the safe-area check, and produce the contact sheet and storyboard.md for approval. Use before any HyperFrames build or render, or when the user asks to see the storyboard or a contact sheet. Not for a new reel: /reel-kit:talking-head runs this stage as part of the whole flow.
---

# Reel storyboard and contact sheet

> Part of the `/reel-kit:talking-head` flow, which runs this skill at the right stage. For a new reel, start with `/reel-kit:talking-head`; use this skill directly only to redo this one part. `$STATE` is the user's state folder (`$K state` prints it). When you start this stage and when you stop for the user, write `reel.json` → `status` (`stage`, `waiting_on`, `updated`) so `/reel-kit:talking-head` can resume.

No build or render before the user approves this. The sheet is mocked with the build's own HTML, so it shows what will render. `K=${CLAUDE_PLUGIN_ROOT}/skills/reel-kit/bin/reelkit`. Formats: the reel-kit skill.

## Steps

1. **reel.json:**
   - `acut` and `duration` come from the approved A-cut.
   - `title` and its line break are the user's exact text and case.
   - `title_style`: `pinned` (54 px card), `intro` (large, fitted to the column, for the first 3 to 5 s) or `none`, as chosen at Stop 1.
   - `title_end`: `null` pins a `pinned` title for the whole reel; a time (seconds or an anchor like `"@habits"`) makes it leave early with an exit and a whoosh. For `intro` it defaults to 4 s.
   - An intro title holds the captions until it leaves (`"captions_during_title": true` to keep them). Start no card or counter under it: `validate` warns when one does.
   - `captions`: set by the captions stage (reel-captions) before the storyboard; change it there and re-run `$K captions`.
   - `keys`: the words that stay accent.
   - `questions`: anything you need answered.
2. **Title placement** (any reel with a title):
   ```sh
   [ -d work/.venv ] || if command -v uv >/dev/null; then uv venv --python 3.12 work/.venv; else python3 -m venv work/.venv; fi
   PY=work/.venv/bin/python; [ -e "$PY" ] || PY=work/.venv/Scripts/python.exe    # Windows
   if command -v uv >/dev/null; then uv pip install --python "$PY" "opencv-python-headless<5" numpy fonttools
   else "$PY" -m pip install "opencv-python-headless<5" numpy fonttools; fi
   $K titlecheck work/acut-norm.mp4
   ```
   With uv on PATH the venv gets Python 3.12, which uv fetches if needed and every package the kit installs has wheels for. With no `--title-h` it sizes the card from `reel.json` (style, text, size), checks only the frames the title is on screen, and prints the `title_y` to set. It uses the reel's safe zone (`references/layout.md` in talking-head; Instagram: top y 150, bottom y 1600). Pinned slots: top, top on one line, bottom (under the captions). Intro slots: top, then the chest (just below the lowest chin); if neither fits, it prints the `title_size` that does. If it isn't the top, tell the user why, with the numbers (example: "head top reaches y 259, so both top slots fail"), and ask where it goes: over the head at the top, one line, the bottom slot, or move the video. Spot-check the `worst_at_s` frame. **Never set `"band"` (shifting the video down) or reframe to make room without the user's approval;** a title over the cap is a fine default.
3. **scenes.json.** Skip it for the Simple preset.
   - **A style with a flow is followed beat for beat.** When `$K style show` lists `flow`, read `$STATE/styles/<name>/flow.md` and `flow.json` before writing a scene. Map the reference's beats onto this reel's beats in order (cold open, problem, title, explainer, proof, result, CTA), and match the mix: the same base kinds at about the same shares, the same layer kinds at the same placements, the same enter and exit moves. A kind at 0% in the flow is not used (no `broll_full` when the reference never cuts away from the speaker: put footage in a window instead). Show a table at the stop: reference beat, this reel's beat, the kinds used.
   - **Pacing comes from the style first.** `$K style show` → `pacing` (`cut_every`, `broll_share`, `wpm`; set by reel-reference) is the target: change the picture (a punch-in, a wide, B-roll or a plate) about every `cut_every` seconds, and fill about `broll_share` of the length with B-roll. Without `pacing`, use reel-broll's 2 to 3 s. A reference style asks for its look, so match it: footage and floating plates over A-roll, not one long blurred board per beat. Report the achieved mean shot length and B-roll share next to the targets at the stop.
   - **No footage for the B-roll the style asks for:** find licensed clips (reel-broll, Sources) instead of replacing B-roll with plates.
   - **Opener.** The picture changes inside the first 3 s (`opener_within`): a hook plate, B-roll, an approved punch-in or an intro title. When `$K style show` lists `opener` as a template name, the first plate uses that template (`{"template": "<name>", "category": "hook", ...}`) and starts by then, the same way on every reel; `"any"` asks only for some change. `$K verify storyboard` checks it: with `opener` set a miss fails, without it the row is advice and never blocks. Use the user's own footage, a screenshot or a plate; never someone else's clip.
   - One scene per beat of `work/transcripts/acut.transcript.md`. Each claim gets a picture.
   - Use word anchors (`"@streak-0.1"`) for anything that lands on a word.
   - Punch-ins (`"zoom"` on an `aroll` scene) move the subject: use them only when the user approved punch-ins for this reel, and list them on the storyboard.
   - B-roll cadence and clip choice: reel-broll.
   - Plates: motion graphics for charts, lists, numbers, steps and comparisons, a card or counter when the speaker stays in view, a phone for screenshots, a page for a prompt to copy, split windows for a cutout layout (reel-cutout).
   - **Classify every plate** before writing it: give it a `category` (`$K template categories`: listicle, quote, stat, chart, progress, comparison, definition, process, screenshot, code, cta, hook, other). Write it on the plate (`"category": "listicle"`); `$K template save` uses it at Stop 3, and storyboard.md should list it per plate.
   - **Reuse saved templates first:** run `$K template list`. When a plate's category matches a saved template, use it: `{"id": "h2", "template": "<name>", "s": ..., "e": ..., "mid": "...", "sub": "..."}`. The template gives the look and structure; the reel gives the times and copy. Say on the storyboard which plates came from templates ("h1 to h3: tip-card template").
   - **With the user's own library, go there first.** When `$K style show` (or `reel.json`) has a `motion_library` other than `builtin`, `$K motion list` shows that library's graphics. Match every beat against them before any template. Use a saved template only when it draws one of this library's graphics, or the library has nothing for the beat. A ready-made graphic or a board comes last, because it has another style: say so on the storyboard, and offer to add one to the library (reel-motion-library).
   - **Then pick a motion graphic by meaning.** When no saved template fits the beat, read `${CLAUDE_PLUGIN_ROOT}/skills/reel-kit/references/motion.md` and run `$K motion list`. Match what the speaker is doing to a graphic's `use_when` and `listen_for`, and rule out near-misses with `not_when`. Then:
     - `$K motion show <graphic>` gives the fields and an example plate to copy.
     - Anchor each item's `at` and the `land` to the words that name them, and put a `blur` scene under it.
     - Use only numbers, labels and steps the speaker said or the user gave. With less data, use the simpler graphic the guide names; never fill a gap.
     - Build a `board` when no graphic shows the idea.
     - On the storyboard, list each one with its name and the reason in one line ("wk: Bars that grow, because Friday being double is the point").
   - Use the saved design system for plate copy and look: load `design_system.skill`, or read `design_system.path` (DESIGN.md). Colors and fonts come only from the theme.
4. **Validate and mock:**
   ```sh
   $K validate      # gaps, missing files, clips too short, cards overlapping; must print ok with no ERROR before the stop
   $K sheet         # --plain 5 adds a plain talking-head row when two versions are being compared
   ```
   - Both commands apply the saved design system's theme (`theme.css` and fonts) on their own; check the sheet shows the user's colors and fonts, not the bundled `clean` look, unless that's what they chose.
   - If B-roll is baked (`$K picture`), the sheet uses the real frames from `work/picture.mp4`; otherwise it rebuilds each still from its source.
   - Visual options the user picked (grade, despeck) go on the sheet from their real output files.
   - It writes the automatic sound effects into `scenes.json` → `sfx` (`auto: true`), lists them in storyboard.md (time, sound, why, any dropped by the 3-per-10-s budget) and draws them as a track under the frames. They are approved with the rest. To drop one, set `"sfx": false` on its plate, item or scene and run `$K sheet` again (talking-head `references/sfx.md`).
5. **Look at the sheet yourself** before sending it. Check for:
   - text in a shaded red zone (notch, username and caption, screen edges) or past the blue column;
   - plates on the chin;
   - a caption wider than the column;
   - a title over hair;
   - a frame with no picture for its claim.

   Then `$K verify storyboard` (validate, title slot, sheet and storyboard.md newer than scenes.json, elements inside the safe zones, no overlaps); passing is `0 failed`. Then `open review/contact-sheet.png review/storyboard.md`.
6. **Checkpoint (stop):** show the verify table and its skipped rows. The user approves, answers the open questions and supplies any on-screen text. Fix only what they asked, re-run `$K sheet`, and show it again.

## Notes

- When the A-cut changes, anchored times move with it; fixed seconds don't. Re-run `validate` after any A-cut change.
- Two versions to compare (B-roll vs plain): one storyboard; the plain cut is `$K build --simple --project work/project-plain` (A-roll, title, captions, no scenes). `$K sheet --plain 5` shows it on the same sheet.
