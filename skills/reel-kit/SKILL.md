---
name: reel-kit
description: Shared library and file formats behind the reel skills (reel-acut, reel-storyboard, reel-build, reel-broll, reel-cutout, reel-audio, reel-publish, reel-design-system) and talking-head. Use when you need the reelkit CLI, the reel.json / keep_config.json / scenes.json formats, or to add a plate type, caption style or check that every video should get.
---

# Reel kit

One CLI, `reelkit`, replaces the code each video used to re-write: the A-cut builder, the storyboard script, the HyperFrames `build.py`, the picture-track bake, loudness passes, frame grids and the SFX check. The other reel skills say which commands to run and when. This file is the reference.

```sh
K=${CLAUDE_PLUGIN_ROOT}/skills/reel-kit/bin/reelkit     # run from the video folder (the one holding reel.json)
```

If `CLAUDE_PLUGIN_ROOT` isn't set (the skills were copied into another agent), `bin/reelkit` is in this skill's folder. The kit finds its sibling `talking-head` skill on its own.

**State folder** (`$K state` prints it): the nearest `.reel-kit/` above the current folder (a workspace), else `$REEL_KIT_HOME`, else `~/.config/reel-kit`. It holds `profile.json` (with the saved `design_system`), `learnings.md`, `projects.jsonl`, `themes/`, `templates/`, `motion/` (the user's own graphics libraries), `design-system/`, `sfx/` and, in a workspace, `.env` (git-ignored). `$REEL_KIT_HOME/workspaces.json` lists the workspaces. Nothing personal lives in the plugin.

**Video folder** (made by `$K new`):
```
<videos_root>/<YYYYMMDD-slug>/
  reel.json      state, brief, status, ingest hashes
  raw/           the clip(s)
  work/          transcripts/ audio/ cutout/ captions/ project/ renders/ storyboard/, keep_config.json, acut-norm.mp4 + .wav, picture.mp4, scenes.json
  review/        what the stops show: contact-sheet.png, storyboard.md, frame grids, checks-*.json
  final/         <slug>-<platform>.mp4 and .txt, <slug>.srt, <slug>-cover.jpg, <slug>-thumb.jpg, README.md, versions/v<n>/
```
Code gets every path from `core.paths(root)` (`p.acut`, `p.scenes`, `p.transcripts`, `p.renders`, `p.final_file("-instagram.mp4")`...); never write a folder name into a module. A folder made before 2.0 (`storyboard/`, `project/`, `transcripts/` at the top) works after `$K migrate`, which records those paths in `reel.json` → `paths` and moves nothing.

Ground rules (from talking-head, enforced by the kit where it can):
- **Never overwrite.** A second A-cut becomes `acut-v2.mp4`. Renders are timestamped. `master`, `colormatch` and `paragraphs --draft` refuse existing paths; `picture` rewrites only its own `work/picture.mp4`, and only when its inputs changed. Generated project files are rewritten only in folders the kit built (`build.json` marks them).
- **Everything is timed to the A-cut**, in seconds or word anchors (below).
- **One source of truth.** `scenes.json` drives the contact sheet and the build, so what was approved is what renders.
- Every video HyperFrames seeks is `-g 30`. HyperFrames is pinned from `profile.json` (`hyperframes_version`).

## Commands

| Stage | Command | What it does |
|---|---|---|
| Ingest | `$K new <clip> [--slug s] [--workspace w]` | the video folder under `videos_root`, the clip in `raw/` (same volume: moved; other volume: copied, size and SHA-256 checked, original kept and its delete command printed), `reel.json`. A clip outside every workspace stops with "which workspace?" |
| Workspaces | `$K workspace init <folder> [--from <workspace>]`, `$K workspace list` | a `.reel-kit/` with default files (or a copy of another workspace, without its history), registered in `workspaces.json` |
| Styles | `$K style list`, `show [name]`, `new <name> [--from <name>]`, `confirm <name>`, `default <name>`; `$K stops [--set fast\|unattended\|default\|<list>]` | `$STATE/styles/<name>/style.json` holds the brief answers and `confirmed`; the profile names `default_style` and `stops`. Every stage reads style keys as bundled default < profile < style < `reel.json` (`style.get(reel, key, default)`) |
| | `$K migrate [<video folder>]`, `$K migrate --profile [--to <folder>]` | an old video folder: record its paths; the `$REEL_KIT_HOME` profile: copied into a first workspace (default: at its `videos_root`), never moved |
| Transcribe | `$K transcribe raw/IMG_1.mov` | Whisper (mlx-whisper on Apple Silicon, else faster-whisper, else openai-whisper; `REELKIT_WHISPER` picks one), then `work/transcripts/<name>.words.json` (word-level, for the agent) and `<name>.transcript.md` (readable, pauses ≥ 0.6 s marked) |
| | `$K words work/transcripts/x.json` | the two files from an existing Whisper JSON |
| A-cut | `$K paragraphs work/transcripts/IMG_1.words.json --input raw/IMG_1.mov --gap 1.5 --retranscribe --draft work/keep_config.json [--cues "a,b"]` | paragraphs from real silences, retakes, stalls, noise and spoken cue phrases (the style's `cut_cues`, such as "scratch that") flagged, a keep_config draft keeping the last take |
| | `$K acut [work/keep_config.json] [--name acut-v2]` | concat with 12 ms fades, normalize, stream-length fix, transcript, word diff, tail check; writes `acut-norm.mp4` and the same audio as 48 kHz PCM in `acut-norm.wav` |
| | `$K colormatch <ref clip> <other clip> [--out] [--at 1.0]` | shift the other clip's mean Y/U/V (signalstats) to the reference; writes `<clip>-matched.mp4` and `review/colormatch-<clip>.png` (reference, before, after) |
| Audio | `$K loud <file> [--ss --to]`, `$K bands <file>` | I / LRA / true peak; band RMS for tone matching |
| | `$K voice [--provider local\|auphonic\|none] [--preset natural\|broadcast] [--preview]` | the voice chain on the A-cut audio (the WAV beside it): `work/audio/voice.wav`; `--preview` writes `review/voice-preview.wav` (as recorded, natural, broadcast) |
| | `$K master <mix> <outbase> [--video f] [--target -14] [--tp -1.0]` | master any mix (WAV + MP4) |
| | `$K sfx [--write]` | the reel's SFX: time, sound, why, kept or dropped by the budget; `--write` puts the automatic ones in scenes.json (`$K sheet` does this) |
| | `$K sfxcheck <mix_TS.wav>` | every SFX in build.json: audible over the residue, and under the voice by its margin |
| Storyboard | `$K validate` | reel.json + scenes.json errors (gaps, missing files, clips too short) |
| | `$K titlecheck work/acut-norm.mp4` | title placement: sizes the card from reel.json, prints the `title_y` (and `title_size` for an intro that needs to shrink) |
| | `$K sheet [--plain 5] [--no-zones]` | `review/contact-sheet.png` + `review/storyboard.md`, mocked with the build's own HTML, with the safe zone and its legend |
| Build | `$K picture` | bake `work/picture.mp4` when scenes need it; a second run with nothing changed prints `up to date` |
| | `$K build [--project work/project]` | the HyperFrames project |
| Render | `$K render --name <slug>_<theme>[_variant] [--picture <earlier picture_TS.mp4>]` | check, picture render, mix of the stems, two-sided SFX check, a master per platform, stream/black-frame QA into `work/renders/`; frame grid in `review/`. `--picture` needs the `picture_TS.json` beside the video and stops with the list of changes when the picture would look different now |
| QA | `$K probe`, `$K qa`, `$K grid <video> [--no-zones]`, `$K mattecheck <webm> --line 725` | |
| Checks | `$K verify <stage> [--checks full\|essential\|off] [--file f]` | stage is ingest, acut, audio, storyboard, build, master, render or deliver; writes `review/checks-<stage>.json` (name, value, target, pass, or skipped with the reason), prints the table, exits 1 on a failure |
| Publish | `$K lint final/<slug>-instagram.txt --limit 2200` | the profile's `writing_rules` (dashes, banned words) + length |
| Deliver | `$K deliver [--platforms instagram,youtube]` | copies the newest master, copy files, SRT and thumbnails to `final/<slug>-*` (only what exists; the rest is listed as missing), moves an earlier delivery to `final/versions/v<n>/`, writes `final/README.md` |
| Look | `$K themepreview <theme> [--still <clip or image>]` | PNG of a theme drawn with the build's CSS (reel-design-system) |
| | `$K themeexplore <options.json> [--still <clip or image>]`, then `--pick "palette=<n> fonts=<n> card=<n> case=<n>" --name <theme>` | a page that switches palettes, font pairings, card styles and caption case live on the user's frame; `--pick` writes the chosen theme and its fonts, never over an existing one (reel-design-system step 3) |
| Screens | `$K termshot <lines.txt> --out <png> [--title] [--prompt] [--width]` | a text file drawn as a terminal window PNG for a `window` plate when there's no real screenshot (`$ ` prompt, `! ` red, `+ ` green, `~ ` dim, `* ` accent) |
| SFX | `$K sfxlist`, `$K sfxadd <file> <name> [--ss --to] [--role ding] [--trim -3] --source "<url> (<license>)"` | every usable SFX name; add a downloaded sound, trimmed and normalized to -15.7 dBFS (talking-head `references/sfx.md`) |
| Review | `$K graphics [--only id,id]` | `review/graphics.png`: each plate alone over its own frame, entrance to exit; shown before any template save question |
| Motion | `$K motion list [--group g] [--category c]`, `$K motion show <graphic>`, `$K motion gallery [--category c]` | the motion graphics in use (the user's own library, else the ready-made set; `--library <name>` or `--library builtin` to look at another): when to use each, its fields and an example plate, and all of them drawn in this reel's look (`review/motion-gallery.png`, `review/motion/gallery.html`) |
| Own library | `$K motion new <name>`, `motion frames <video> --from --to [--crop w:h:x:y]`, `motion compare <graphic>`, `motion check [--only a,b]`, `motion page [--looks <options.json>] [--no-reference]`, `motion save <draft> --name <n>`, `motion use <name or builtin> [--style <s>]` | a motion graphics library in the state folder's `motion/`: measure and copy a reference, test every graphic in Chrome (exits 1 on a failure), show them playing, save and switch (reel-motion-library) |
| Templates | `$K template categories`, `$K template list [--category c]`, `$K template show <name>`, `$K template save <plate id> --name <n> [--category <c>]`, `$K template coverage`, `$K template gallery [--drafts <folder>] [--category c]`, `$K template add <draft.json>` | reusable plates in the state folder's `templates/`; category defaults to the plate's `category`; a plate with `"template": "<name>"` expands to the saved look with its own times and copy. `coverage` counts saved templates per category; `gallery` draws every saved template and every draft over this reel's frame (`review/template-gallery.png`, `review/templates/gallery.html` with a Keep box per draft); `add` saves a draft file (reel-templates) |
| Time | `$K timings` | seconds per stage for this reel, the slowest stage, and the total against the reel's length. Every stage command appends a line to `work/timings.jsonl` as it runs |
| State | `$K state` | state folder, workspace, profile, design system, themes, SFX folders |
| Setup | `$K doctor` | JSON report of OS, ffmpeg (and the filters the kit uses), Node, Chrome, Whisper backend, clipboard, optional packages and keys; an install command for each missing item; last line `ok` when nothing required is missing |
| | `$K clip <file>`, `$K reveal <path>` | copy a text file to the clipboard; show a file in the file manager (macOS, Windows, Linux) |

## reel.json

```json
{"slug": "one-daily-habit", "theme": "clean",
 "title": "1 daily habit →<br>2,300 days in a row", "title_y": 150, "title_end": 8.2,
 "acut": "work/acut-norm.mp4", "transcript": "work/transcripts/acut.words.json", "duration": 48.5,
 "captions": "word-pop", "keys": ["streak", "2,300"], "word_fixes": {"Cloud": "Claude"},
 "scenes": "work/scenes.json", "questions": ["Full screen or card for the B-roll?"]}
```
- `title_style`: `pinned` (default; Display 54 px), `intro` (large, fitted to the column, 72 to 120 px, default `title_end` 4 s, captions held until it leaves) or `none`. `title_size` overrides the size.
- `title_end`: seconds or an anchor; `null` pins the title for the whole reel. A title that leaves early gets a 0.28 s exit and a w1 whoosh (`"title_sfx": false` to drop it). Leave `title` out for no title. Symbols like → are set in the Body font automatically (many display fonts have no arrow).
- `theme`: leave it out to use the saved design system's theme (`profile.design_system.theme`).
- `title_y` comes from `titlecheck`, never a guess.
- `captions`: a style (`word-pop`, `one-word`, `line`, `karaoke`, `none`) or the settings object in the reel-captions skill. `reelkit captions` turns it into `work/captions/captions.json`, which the sheet and the build draw. `caption_words` is an alias of `max_words`.
- `acut`, `scenes` and `transcript` default to `work/acut-norm.mp4`, `work/scenes.json` and `work/transcripts/<acut stem without -norm>.words.json`.
- Written by the kit: `slug`, `folder_layout` (2; 1 for a migrated folder), `ingest` (each raw clip's size and SHA-256), `paths` (old locations, from `migrate`), `status`.
- No `scenes.json` = the Simple preset (A-roll, title, captions).

## keep_config.json (A-cut)

```json
{"inputs": ["raw/clip-1.mov", "raw/clip-2.mov"], "mode": "paragraph",
 "segments": [{"in": 0, "start": 6.55, "end": 19.45, "gain_db": 0, "note": "P1"},
              {"in": 1, "start": 24.55, "end": 35.2, "gain_db": 2.9, "note": "P3 retake from clip-2"}],
 "silence": {"min": 0.6, "db": -40, "keep": 0.6}, "protect": [{"in": 0, "at": 51.2}], "fade_ms": 12}
```
- `mode: silence` (default) shortens each silence ≥ `silence.min` inside a segment to `silence.keep` seconds (0.6) and leaves shorter pauses alone. Pauses are pacing, so they are never cut to nothing. Old configs with `pad` still work. `paragraph` keeps each segment whole (cut only between paragraphs).
- Several inputs or any `gain_db` switch the normalize step to one fixed gain plus a limiter, so matched takes keep their relative levels.

## scenes.json (storyboard and build)

```json
{"version": 1,
 "sources": {"bike": {"file": "raw/working-out.mov", "vf": "scale=1080:1920:flags=lanczos"},
             "hat": {"file": "raw/desk-1.MOV", "vf": "crop=608:1080:{x}:0,scale=1080:1920"}},
 "scenes": [{"s": 0, "e": 4.25, "kind": "aroll"},
            {"s": 4.25, "e": 8.2, "kind": "aroll", "zoom": 1.15},
            {"s": 9.6, "e": 12.7, "kind": "broll", "src": "bike", "in": 1.6},
            {"s": 35.5, "e": 38.9, "kind": "broll", "src": "hat", "in": 2.0, "pan": [450, 1250]},
            {"s": 27.1, "e": 30.7, "kind": "blur"},
            {"s": 43.6, "e": 44.4, "kind": "broll", "src": "bike", "in": 3.0, "montage": 0},
            {"s": 50, "e": 52, "kind": "photo", "image": "raw/beach.jpg", "zoom": [1.0, 1.08]}],
 "plates": [{"id": "cnt", "type": "counter", "s": 12.75, "e": 16.05, "to": 2300, "suffix": "+", "sub": "days in a row", "land": 14.6},
            {"id": "nv", "type": "card", "s": "@never-0.15", "e": 24.3, "mid": "Never skip a day."},
            {"id": "ph", "type": "phone", "s": 27.12, "e": 30.65, "image": "raw/streak.png", "zoom_at": "@streak-0.1", "zoom": 1.7, "origin": "28% 36%"}],
 "sfx": [{"t": 44.4, "name": "pop1"}], "sfx_auto": true}
```
- **Scenes** cover 0 to the duration with no gaps. Kinds:
  - `aroll`: `zoom` 1.15 is a punch-in around the face. Only with the user's approval (it moves the subject).
  - `broll`: a full-screen source clip. `vf` defaults to cover-crop. `{x}` in `vf` plus `pan` pans across the scene.
  - `blur`: darkened, blurred A-roll, used behind a phone plate.
  - `photo`: a still with a slow push.
  - `montage: n`: a pop instead of a whoosh on the cut.
- **Plates**, in `reelkit/plates.py`:
  - `card` (`big`/`mid`/`sub`): text card at y 1290, under the captions.
  - `counter`: counts up and pops on `land`.
  - `phone`: zooms the screen content, not the phone, so the frame stays below y 150. `cut: true` shows it with no animation and no SFX.
  - `page`: full-screen paper with mono text from `file`, for a prompt to copy.
  - `split`: the cutout split window, described in reel-cutout.
  - `board`: motion graphics from items placed by center (chips, rows, a typed search box, wiki nodes and lines, chat bubbles, a gather box), each popping in on its own anchor; `gather_at` flies items into a box, `drift_at` scatters them, `sheet_at` adds contact-sheet frames per step. Full-frame boards go over a `blur` scene; chest boards sit below the captions. Spec in `plates.py`.
  - `window`: a clip (`video`, `in`) or `image` in a tilted card (`x`, `y` center, `w`, `h`, `r`, `enter`: pop, slide or cut) over A-roll that keeps playing; the build cuts the clip to its own 30 fps, `-g 30` file. The reference look for B-roll that never leaves the speaker. A board with `"canvas": "top"` (and `canvas_h`) draws on a paper panel over the top: the split explainer.
  - `motion`: an animated graphic picked by `graphic`, from the user's own library (`motion_library`) or the ready-made set: charts, bullets and lists, big numbers, steps and flows, comparisons. Takes `items` and `land`, each on its own word, and goes over a `blur` scene. Choose one by what the line means, with `references/motion.md`; fields with `$K motion show <graphic>`. Numbers come from the speaker or the user, never made up.
- **Templates:** any plate can be `{"template": "<name>", "s": ..., "e": ..., <copy>}`. The saved plate is laid under it; fields on the plate win. Templates never hold times. `category` on a plate is a label for the storyboard and template saving; the build ignores it.
- **Plate categories.** Each plate gets a `category`; it picks the usual `type` (`templates.TYPES`, `$K template categories`):

  | `category` | Usual `type` | For |
  |---|---|---|
  | `listicle` | `card` | numbered tips, one card per item |
  | `quote` | `card` | a line said on camera, set big |
  | `stat` | `counter` | a number that counts up or lands big |
  | `chart` | `motion` | amounts, trends, shares, a funnel |
  | `progress` | `motion` | a goal, a checklist, a streak |
  | `comparison` | `motion` | X vs Y, do/don't, before/after |
  | `definition` | `card` | a term and what it means |
  | `process` | `motion` | steps, a loop, a decision, a plan |
  | `screenshot` | `phone` | an app, site or message in a phone frame |
  | `code` | `page` | a prompt, command or code to copy |
  | `cta` | `card` | comment a keyword, follow, link in bio |
  | `hook` | `card` | an opening card that names the topic |
  | `other` | any | anything else |

  The type is the usual one, not a rule: a listicle, quote or stat that should fill the frame is a `motion` plate, and a picture no ready-made graphic draws is a `board`.
- **Times** are seconds or word anchors: `"@streak"`, `"@never#2-0.15"` (2nd "never", 0.15 s early). Anchors survive A-cut changes.
- **SFX** are automatic:
  - A whoosh on every plate enter and exit, and on every cut into or out of B-roll, photo or blur that no plate covers.
  - w6 on a phone zoom or slide change.
  - Pops on counters, motion graphic items and landings, montage cuts and labels, rising a semitone each.
  - Typing under typed text.
  - Add extras in `sfx`; turn the automatic ones off with `sfx_auto: false`, or per plate or scene with `"sfx": false`.

## Adding to the kit

- **A new plate type:** add its CSS, `html_for` (live and static), `js_for` and `sfx_for` in `reelkit/plates.py`, plus the type in `scenes.PLATES` and `schemas/scenes.schema.json`. The sheet and the build both pick it up.
- **A new motion graphic for one user:** it goes in their library (reel-motion-library), never in the plugin.
- **A new motion graphic for everyone:** add `G['<id>']` in `motion/motion.js` (draws any moment from `seek(t)`; theme variables only), its entry in `motion/catalog.json` (name, group, category, `use_when`, `listen_for`, `not_when`, fields, example), any data rule in `motion._rules`, and its row in `references/motion.md`. Passing: `$K motion gallery` draws it with no overflow.
- **A new caption style:** add it to `STYLES`, `PER_STYLE`, `CLS` and `CSS` in `captions.py`, and its word animation to `templates/captions.html` (one template for every style, keyed on `CFG.mode`).
- **A new file or folder in the video folder:** add its key to `core.LAYOUT` and read it as `paths(root).<key>`.
- **A rule that every video needs** (a check, a default): put it in the kit, not in a per-video script. Note it in talking-head's learnings if it came from a correction.

## Files

- `bin/reelkit`: CLI entry.
- `reelkit/`:
  - `core.py`: state and workspace lookup, the video folder layout (`LAYOUT`, `paths()`), ffmpeg, Chrome (`CHROME` env wins), clipboard, reveal, never-overwrite.
  - `doctor.py`: `reelkit doctor`.
  - `ingest.py`: `new`, `migrate` (video folder), `deliver`. `workspace.py`: `workspace init/list`, `migrate --profile`.
  - `style.py`: named styles, the one resolver for style keys (`get`, `value`), `style` and `stops`.
  - `transcript.py`: words, anchors. `timings.py`: `work/timings.jsonl` and `timings`. `explore.py`: `themeexplore`. `templates.py`: templates, drafts, coverage.
  - `motion.py`: the motion graphics (catalog, which library is in use, checks, placement, cues). `library.py`: making, testing, showing, saving and switching the user's own library.
  - `acut.py`, `audio.py`, `scenes.py`, `picture.py`, `plates.py`, `captions.py`, `title.py`, `layout.py` (safe zones, positions, the zone check), `build.py`, `sheet.py`, `render.py`, `qa.py`, `publish.py`.
- `motion/`: `motion.js` draws every motion graphic, for the sheet and the build alike; `catalog.json` says what each is for. `library-base.js` is the start of a new library's `base.js`; `check.js`, `review.js` and `review.css` run the library test and the review pages.
- `references/motion.md`: how to choose a motion graphic.
- `schemas/`: a JSON Schema each for `reel.json`, `<acut>.keep.json`, `scenes.json`, `build.json` and `picture_<TS>.json`, for editors and tests. They describe shape only and allow extra keys; `$K validate` checks times, files and word anchors.
- `templates/captions.html`: the captions composition for every style (filled from captions.json).
- `scripts/clean_person.py`: MediaPipe person-mask cleanup for cutouts.
- `reelkit/preview.py`: `themepreview`.
- Theme, title check, voice EQ presets and bundled SFX stay in the sibling `talking-head` skill (`scripts/apply_theme.py`, `scripts/title_safe_check.py`, `scripts/eq/`, `assets/sfx/` with `library.json`, `themes/clean.json`); the kit reads them from there. User themes and added SFX are in the state folder.
