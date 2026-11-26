---
name: reel-build
description: Turn an approved reel storyboard into a HyperFrames project and render it: motion plates (cards, counters, phone frames, prompt pages, cutout split windows), the title card, word-pop or one-word captions, and SFX on every plate in and out - then render, master and QA it. Use after the storyboard is approved, or when the user asks to re-render, change a plate, caption style or title, or fix something in a rendered reel. Not for a new reel: /reel-kit:talking-head runs this stage as part of the whole flow.
---

# Reel build and render

> Part of the `/reel-kit:talking-head` flow, which runs this skill at the right stage. For a new reel, start with `/reel-kit:talking-head`; use this skill directly only to redo this one part. `$STATE` is the user's state folder (`$K state` prints it). When you start this stage and when you stop for the user, write `reel.json` → `status` (`stage`, `waiting_on`, `updated`) so `/reel-kit:talking-head` can resume.

`K=${CLAUDE_PLUGIN_ROOT}/skills/reel-kit/bin/reelkit`. Plate types, caption styles and SFX rules are listed in the reel-kit skill. Never build or render before the user has approved the storyboard (reel-storyboard).

## Steps

1. **Picture track** (only when scenes have B-roll, punch-ins, blur or photos):
   ```sh
   $K picture      # work/picture.mp4, -g 30; rebakes only when scenes, band or sources changed (hash in work/picture.json)
   ```
2. **Build:**
   ```sh
   $K build                                    # work/project/
   $K build --simple --project work/project-plain   # only when comparing against a plain cut
   ```
   - The kit copies every asset in (video, images, cutouts, SFX) and writes `index.html`, `compositions/title.html`, `compositions/captions.html` and `build.json`.
   - It prints the whoosh density: aim for about 1 per 4 s, since far fewer felt flat.
   - It won't write into a project it didn't create. Use a new `--project` folder for those.
3. **Render** (the contact sheet approved at Stop 2 is the look-before-render; no separate snapshot step):
   ```sh
   $K render --name <slug>_<theme>[_variant] [--sm7b]
   ```
   This runs, in order:
   1. `hyperframes check` (stops on errors, prints warnings).
   2. The raw mix render to `work/renders/mix_<TS>.mp4`.
   3. The SFX audibility check on the raw mix.
   4. The SM7B EQ, if asked.
   5. The Instagram master: `work/renders/<name>[_sm7b]_ig-master_<TS>.mp4` and `.wav`.
   6. QA: length, audio not longer than video, last frame not black.
   7. A frame grid in `review/`.

   A 48 s reel with 18 SFX takes under a minute end to end.
4. **Run the checks:** `$K verify build` after `$K build` (assets, plates, HyperFrames check), then `$K verify master` and `$K verify render` after the render (loudness, true peak, length, 1080x1920 at 30 fps, frame count, black and frozen frames, SFX audible). Passing is `0 failed` on each; Stop 3 is never shown with a failure. Then check the report and the grid yourself:
   - `sfx.not_audible` is empty;
   - `master.ok` is true (-14 to -15 LUFS, TP ≤ -1.5 dBTP);
   - `qa.last_frame_black` is false.
   - on the grid, no card wraps onto a second line where the contact sheet showed one (orphans like "on.").

   Then give the user the path, length, I, LRA and TP.
5. **Hooks and variants**, if chosen at Stop 1: run talking-head Stages 10 and 11 (`references/stages.md`) now, then master each the same way.
6. **Go straight on to copy** (reel-publish section 1). Stop 3 is one message: the render report, the copy files, and the template question below.
7. **Offer to save templates (part of Stop 3, never skipped):** ask with AskUserQuestion (`multiSelect`) which graphics built fresh this time (no `template` field) to save for future reels: one option per plate, labeled with its id, category and copy ("h1: listicle card, 'Write the hook first'"), described in plain words ("a card that numbers each tip; next time a reel has a list, it reuses this look"). For each yes:
   ```sh
   $K template save <plate id> --name <short-name>        # category comes from the plate; --category to override
   ```
   Saved templates live in `$STATE/templates/`, never store times, and keep this reel's copy only as an example. Next time the storyboard finds a plate in the same category, it reuses the template instead of designing it again. Skip the question only when every plate came from a template, and say so in one line.

## Rules the kit already applies (don't hand-edit around them)

- **Title:**
  - Visible from frame 0, with no entrance animation, so it's in the thumbnail.
  - Centered, ink on paper, no accent.
  - `title_end` hides it after the hook. Symbols are set in the Body font.
- **Captions:**
  - Built from the A-cut words, never the raw clip.
  - `pills`: the active word in accent at 1.06x, words 24 px apart, band y 1122 to 1234.
  - `oneword`: white words at y 1330.
  - During split windows, captions move to y 902 in ink.
  - Short-group tweens are clamped (avoids `gsap_tween_tail`).
- **Layers:**
  - Cards sit at y 1290, under the captions. Captions stay visible while a card is up.
  - Everything stays inside the x 80 to 940 column.
- **Video wrappers:** no wrapper gets `data-start` around a `<video>` (avoids `video_nested_in_timed_element`). SFX lengths come from the files (avoids `clip_media_fit`).

## Changes after review

- Plate copy, timing or type: edit `scenes.json`, then run `$K validate`, `$K sheet`, `$K build` and `$K render` again. The old render stays.
- A whoosh is too much: `"sfx": false` on that plate or scene, or move it in `sfx`.
- A new plate kind every video will want: add it to `reelkit/plates.py` (reel-kit, Adding to the kit). Don't patch `index.html` by hand; the next build rewrites it.
- Hook variants and cold opens: talking-head Stages 10 and 11.
