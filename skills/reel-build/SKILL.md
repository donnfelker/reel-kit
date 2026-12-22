---
name: reel-build
description: Turn an approved reel storyboard into a HyperFrames project and render it: motion plates (animated charts, lists, steps and comparisons, cards, counters, phone frames, prompt pages, cutout split windows), the title card, word-pop or one-word captions, and SFX on every plate in and out - then render, master and QA it. Use after the storyboard is approved, or when the user asks to re-render, change a plate, caption style or title, or fix something in a rendered reel. Not for a new reel: /reel-kit:talking-head runs this stage as part of the whole flow.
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
   - It places the SFX approved in `scenes.json` at the voice level minus `sfx_level` into `work/audio/sfx.wav`, keeps at most 3 per 10 s (plate and title exits dropped first, then B-roll whooshes) and lists what it dropped. Show the dropped list at Stop 3.
   - It won't write into a project it didn't create. Use a new `--project` folder for those.
3. **Render** (the contact sheet approved at Stop 2 is the look-before-render; no separate snapshot step):
   ```sh
   $K render --name <slug>_<theme>[_variant]
   ```
   This runs, in order:
   1. `hyperframes check` (stops on errors, prints warnings).
   2. The picture render to `work/renders/picture_<TS>.mp4`, and `picture_<TS>.json` with the hash of every file it was drawn from.
   3. The mix (reel-audio): `work/audio/voice.wav` + the SFX stem + the music stem, summed into `work/renders/mix_<TS>.wav`.
   4. The two-sided SFX check on that mix: every sound audible, and under the voice by its placed margin ± 3 dB.
   5. A master per platform: `work/renders/<name>_ig-master_<TS>.mp4` and `.wav` (and `_yt-` when YouTube is a platform).
   6. QA: length, audio not longer than video, last frame not black.
   7. A frame grid in `review/`.

   Only the SFX level, music or voice changed? `$K build`, then `$K render --name <name> --picture work/renders/picture_<TS>.mp4` skips the picture render. It stops and lists what changed when the picture no longer matches the build, or when the render has no `picture_<TS>.json` (made before 2.9.2): render once without `--picture`.

   A 48 s reel with 18 SFX takes under a minute end to end.
4. **Run the checks:** `$K verify build` after `$K build` (assets, plates, HyperFrames check), then `$K verify master` and `$K verify render` after the render (loudness, true peak, length, 1080x1920 at 30 fps, frame count, black and frozen frames, SFX audible). Passing is `0 failed` on each; Stop 3 is never shown with a failure. Then check the report and the grid yourself:
   - `sfx.not_audible` and `sfx.off_margin` are empty;
   - `master.ok` is true for every master (-14 ± 0.5 LUFS, TP ≤ -1.0 dBTP);
   - `qa.last_frame_black` is false.
   - on the grid, no card wraps onto a second line where the contact sheet showed one (orphans like "on.").

   Then give the user the path, length, I, LRA and TP.
5. **Hooks and variants**, if chosen at Stop 1: run talking-head Stages 10 and 11 (`references/stages.md`) now, then master each the same way.
6. **Go straight on to copy** (reel-publish section 1). Stop 3 is one message: the render report, the copy files, and the template question below.
7. **Offer to save templates (part of Stop 3, never skipped).** First show every graphic on its own: run `$K graphics` (or `--only <ids>`) and open `review/graphics.png`. Each plate is drawn alone over its own frame, with no captions or other plates, and motion plates get a strip from entrance through each step to exit. **Never ask to save a graphic or motion plate the user hasn't seen on its own in this run.** If they haven't looked yet, show the page and wait. **The user picks on the page, not in chat:** open `review/graphics/graphics.html` in a browser. Each graphic built fresh this time (no `template` field) has a "Save as a template" checkbox and an optional name; "Copy my picks" puts a line like `save templates: vs, planner as command-steps` on the clipboard for the user to paste back. Ask them to tick and paste; save what the line lists. For each pick:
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
  - Drawn from `work/captions/captions.json` (reel-captions). The build never regroups words; with no captions.json it makes the same groups in memory and says so.
  - Style, position and size come from captions.json: change them with reel-captions and `$K captions`, then rebuild.
  - During split windows, captions move to y 902 in ink.
  - Short-group tweens are clamped (avoids `gsap_tween_tail`).
- **Layers:**
  - Cards sit at y 1290, under the captions. Captions stay visible while a card is up.
  - Everything stays inside the x 60 to 1020 column.
- **Video wrappers:** no wrapper gets `data-start` around a `<video>` (avoids `video_nested_in_timed_element`). SFX lengths come from the files (avoids `clip_media_fit`).

## Changes after review

- Plate copy, timing or type: edit `scenes.json`, then run `$K validate`, `$K sheet`, `$K build` and `$K render` again. The old render stays.
- A whoosh is too much: `"sfx": false` on that plate or scene, or move it in `sfx`.
- A new plate kind every video will want: add it to `reelkit/plates.py` (reel-kit, Adding to the kit). Don't patch `index.html` by hand; the next build rewrites it.
- Hook variants and cold opens: talking-head Stages 10 and 11.
