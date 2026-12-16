---
name: talking-head
version: 4.1.0
description: Start here for any new reel. Use when the user hands over a raw vertical talking-head clip, or says "make a reel from this clip", "edit my talking-head video", "turn this into a Short" or "run the reel flow". Runs the whole flow and every other reel-kit skill in order: design system setup on first use, A-cut, storyboard and contact sheet, motion graphics with templates, SFX, captions, voice chain (local or Auphonic), SFX at a set level under the voice, platform masters (-14 LUFS, -1.0 dBTP) and post copy. The run ends with the final MP4 and copy in final/ for the user to post by hand (the kit does not upload or schedule). Asks a short brief once per new style and nothing before the A-cut once the style is confirmed; stops at the A-cut, storyboard and render (configurable down to none); resumes from reel.json; saves preferences, design system and templates in a per-user state folder so later reels are faster.
---

# Talking head

Turn one raw 1080x1920 talking-head clip into a finished vertical Reel/Short in the user's look, then optionally build hook variants. The run ends with files the user posts by hand; the kit does not upload or schedule.

`$SKILL` below means this skill's folder (`${CLAUDE_PLUGIN_ROOT}/skills/talking-head`). `$STATE` means the active state folder: the nearest `.reel-kit/` above the video folder (a workspace, for example one per client), else `$REEL_KIT_HOME`, else `~/.config/reel-kit`. Each workspace is complete on its own; anything it doesn't set comes from the bundled defaults. `$K state` prints the folder in use; `$K workspace list` lists the workspaces.

## Stage 0: Load state (every run, before anything else)

1. Read `$STATE/profile.json`, `$STATE/learnings.md`, and the last 5 lines of `$STATE/projects.jsonl`.
2. **No profile yet, or an incomplete one** (no `profile.json`, `creator` still "Your Name", or no `platforms`; reel-design-system can create a bare profile first): create `$STATE` if needed. Copy `$SKILL/templates/state/profile.example.json` to `profile.json` and `$SKILL/templates/state/learnings.md` to `learnings.md` **only if those files don't exist**. An existing profile is never replaced: add the missing fields from the example and keep everything already there (`design_system`, defaults). Then ask these in one message and write the answers into `profile.json`:
   - Name or channel name.
   - A voice or ghostwriter skill for captions, if they have one, and any writing rules (save as `writing_rules`: `no_dashes`, a `banned` word list, `notes`).
   - Where video folders live (`videos_root`; in a workspace it defaults to the workspace folder).
   Platforms, graphics, captions and the rest of the look are style answers, asked in the brief (below), not here.
3. **Design system (once per user):** if `profile.design_system` is missing, run the reel-design-system skill before the A-cut is built. It asks whether they have a design system (a skill, a brand guide, a site) or helps them make one from screenshots they like, previews it on their clip, and saves it. Never ask again once it's saved; the user changes it by asking ("change my look"). An older profile with only `design_skill` counts as `{"kind": "skill", "skill": <design_skill>, "theme": <theme>}`: write that to `design_system` and go on.
4. **Style:** `$K style list`. The reel uses `reel.json` → `style`, else the profile's `default_style`. **A confirmed style means no brief:** nothing is asked before the A-cut. No style, or an unconfirmed one on a reel that isn't its first, means the brief runs once (`references/questions.md`, Brief) and its answers are saved as a new style. Every stage reads its settings through the style: bundled defaults, then the profile (older profiles kept these keys there), then the style, then `reel.json`.
5. **Precedence:** a rule in `learnings.md` beats the style and the profile, and those beat this file's defaults. When a learning contradicts a step here, follow the learning and say so in one line.
6. If `design_system.skill` or `voice_skill` is set, load that skill at the stage that needs it (styling: the `storyboard` and `build` stages; captions: the `copy` stage). If `design_system.path` is set, read that DESIGN.md at the `storyboard` stage. The theme named in `design_system.theme` is what the code reads.

## Learning loop (during and after every run)

- **Record corrections as they happen,** not at the end (sessions can run out of context). When the user corrects a choice, rejects a result, or approves a non-default option, append to `$STATE/learnings.md`:
  ```
  ## YYYY-MM-DD: <the rule, stated so a future run can follow it>
  **Why:** <what they said or rejected, quoted where possible>
  **How to apply:** <the concrete default or check it changes>
  ```
  Update an existing entry instead of adding a near-duplicate. Delete an entry the user reverses.
- **Once, in the `record` stage (reel-publish section 3), append one line to `$STATE/projects.jsonl`:** date, folder, title, preset, theme, captions, title-card slot, options used (grade, voice EQ, despeck, hooks), templates used and saved, length, what changed after review.
- **Retro (one short message after delivery):** compare this run with the profile defaults. Read `$K timings` and `projects.jsonl`: when the same stage is the slowest on 2 of the last 3 reels, say so with its seconds and offer one fix for that stage (for a render, `--picture` reuse or `checks: essential`); never trade a check for speed without a yes. If the user picked the same non-default option on 2 or more of the last 3 projects, propose making it the default. Write to `profile.json` only after they say yes.
- **Skill fixes vs. preferences:** a learning that is a bug or a missing step in this skill (a wrong command, a tool version issue, a check that should exist) is a skill fix, not a preference. Mark it `**Skill fix:** yes` in the entry and offer to patch `$SKILL` (or, if the skill came from someone else, to write the patch to `$STATE/skill-patches/` for them to send back).

## Ground rules

- **SFX:** use the bundled set first. When a beat needs a sound it doesn't have (a ding, a riser, a camera shutter), get one from a free library and add it with `$K sfxadd` (`references/sfx.md`).
- **Audio:** every loudness, level-matching and mastering step is in `references/audio.md`. Every delivered file gets its platform's master (`$K render` makes one per platform; `$K master` for a single mix).

- **Never move or resize the subject without approval.** No reframe, zoom, crop, punch-in or band shift (`"band"` in reel.json, `"zoom"` on a scene) unless the user said yes to it in this run. Ask with AskUserQuestion first (the Framing question in `references/questions.md`), with the numbers and a before/after still. The default is the video as shot: a title or card may overlap the head rather than move the person.
- **A-cut first.** Never time a plate, caption or SFX to the raw clip. Everything is timed to the A-cut.
- **Order is fixed: A-cut → user reviews it → storyboard + contact sheet → user approves → build → render.** No storyboard before the A-cut is approved; no build or render before the storyboard is approved.
- **Never overwrite or delete.** Every render gets `name_YYYY-MM-DD_HH-MM-SS.mp4`. If something must be removed, give the user the exact `! ...` command.
- **Every video HyperFrames seeks is encoded with `-g 30`.** Long keyframe gaps freeze frames.
- **One root `index.html` per HyperFrames project.**
- **Look:** colors and fonts come only from the theme (`scripts/apply_theme.py`). Don't hard-code hex values or font names in compositions; use `var(--paper|ink|accent|line|muted|dark|shadow)` and the families `"Display"`, `"Body"`, `"Mono"`.
- Use Python for batch work, not shell loops (the kit runs on macOS, Linux and Windows).

## Reel kit (use it instead of per-video scripts)

The stages below are done with the `reelkit` CLI (`$K`, below) and the focused reel skills. Load the one for the stage you're on; it holds the commands, the checks and the gotchas. Don't write a new `build.py`, storyboard script or loudness pipeline per video. If a video needs something the kit can't do, add it to the kit (reel-kit, Adding to the kit).

| Stages | Skill | Main commands |
|---|---|---|
| 1 to 4 (transcribe, A-cut, retakes, dialogue level) | reel-acut | `transcribe`, `paragraphs --retranscribe --draft`, `acut` |
| Captions (groups, timing, style, SRT) | reel-captions | `captions`, `captions --preview` |
| 5 (storyboard, title placement, contact sheet) | reel-storyboard | `titlecheck`, `validate`, `sheet` |
| B-roll | reel-broll | `picture` |
| Cutouts, split windows | reel-cutout | `scripts/clean_person.py`, `mattecheck` |
| The user's own motion graphics library (from a video they like, or their own files) | reel-motion-library | `motion frames`, `motion compare`, `motion check`, `motion page`, `motion save`, `motion use` |
| Template library (drafts, gallery, picks) | reel-templates | `template coverage`, `template gallery`, `template add` |
| 6 to 9 (build, SFX, captions, render, master) | reel-build | `build`, `render` |
| Voice chain, levels, broadcast EQ, Auphonic, music, retake matching | reel-audio | `voice`, `loud`, `bands`, `master`, `sfxcheck` |
| 13 to 14 (copy, handoff), decision record | reel-publish | `lint` |

File formats (`reel.json`, `keep_config.json`, `scenes.json`): the reel-kit skill. Hooks and variants (Stages 10 and 11) still use `scripts/variants/`.

## Video folder layout

```
<videos_root>/<YYYYMMDD-slug>/
  reel.json       state, brief, status, title, keys, duration (shared by every stage)
  raw/            the source clip(s)
  work/           everything in between:
    transcripts/  Whisper output, <stem>.words.json and <stem>.transcript.md for the raw clip and the A-cut
    audio/ cutout/ captions/
    project/      the HyperFrames build
    renders/      raw mixes and masters, timestamped
    storyboard/   the sheet's stills and HTML
    keep_config.json, acut.mp4, acut-norm.mp4, picture.mp4, scenes.json, .venv/
  review/         what the stops show: contact-sheet.png, storyboard.md, frame grids, colormatch stills
  final/          what gets posted (written by `$K deliver`): <slug>-instagram.mp4 + .txt, <slug>-youtube.mp4 + .txt,
                  <slug>.srt, <slug>-cover.jpg, <slug>-thumb.jpg, README.md; earlier deliveries in versions/v<n>/
```

## Inputs

Ask for anything missing, in one question:

| Input | From |
|---|---|
| Body clip (vertical 1080x1920) | user |
| Hooks recording (several hooks in one file, pauses between them), if hooks are wanted | user |
| Which hooks to ship | user, after you rank them (use a hooks skill if one is installed) |
| CTA keyword or line, if any | the style's `cta` (the same every reel) |
| Workflow options (below) | the style (the brief, when there is no confirmed style) |
| Title style (none, pinned, intro) | the style's `title_style` |
| Title text, exact case, and the hook | proposed from the transcript, approved at Stop 2 |
| YouTube title | user; else the pinned title or the hook line |
| Platforms to write copy for | the style's `platforms` |

Everything else you derive. See `references/parameters.md`.

## Workflow options

Options come from the style (`$K style show`); the brief asks them when there is no confirmed style. Show any visual option on the contact sheet before building it. Older profiles keep defaults in `profile.json` → `defaults`; the style wins.

| Option | Choices | Skill default | Notes |
|---|---|---|---|
| Style preset (style `motion`) | **Full** (`full`: motion plates, tags, SFX) or **Simple** (`talking-head`: A-roll, a pinned title card and captions only) | Full | Simple has no scenes.json: no plates and no plate SFX (`$K build` builds A-roll, title and captions). |
| Theme | the saved design system's theme, `clean` (bundled), or any theme in `$STATE/themes/` | profile `design_system.theme` | `clean`: Montserrat 900 display and captions, Inter body, Roboto Mono code, white cards, near-black ink, one red-orange accent. All three fonts are SIL OFL and bundled in `assets/fonts/`. |
| Title | **none**, **pinned** (a small card, 54 px, for the whole reel or until a time), or **intro** (a large title, fitted to the column at about 96 to 120 px, on screen for the first 3 to 5 s, then it leaves with an exit and a whoosh; captions wait for it) | the style's `title_style` (`pinned`) | The user's exact text, line breaks and case; ink on paper; no accent unless asked. **Placement comes from `$K titlecheck`, never a fixed `top`**: it sizes the card from `reel.json` and tests the slots (pinned: top, top on one line, bottom; intro: top, then the chest below the chin, shrinking the title until it fits). Nothing above y 150. **Fully visible on frame 0** with no entrance, so it's in the thumbnail. A pinned title with a `title_end` also gets the exit and whoosh. |
| Captions | `word-pop` (groups of up to 3, the spoken word pops in the accent), `one-word`, `line` (1 or 2 lines), `karaoke` or `none`; burned in plus an SRT by default | `word-pop` | Keep the same caption style across a user's videos unless they ask for a change. Set in `reel.json` `captions` (a style name or the settings in reel-captions). `$K captions --preview` shows each style on their clip. |
| Color grade | none, or a grade baked into the A-cut with ffmpeg | none | Grades are easy to get wrong on skin (a warm grade read as "too reddish"). If asked, show an ungraded/graded pair first and keep red changes small. Bake into a new file (`acut-graded.mp4`) so the contact sheet shows the real result. |
| Voice ("sound like an SM7B") | `natural` or `broadcast` preset; provider `local`, `auphonic` (needs the user's key) or `none` | profile `audio` (natural, local) | Play `review/voice-preview.wav` (`$K voice --preview`: as recorded, natural, broadcast) before asking. Runs on the voice only, after Stop 1 (reel-audio). |
| Lint and specks on dark clothing | none or despeck | offer it if you see white dots on a dark shirt in the stills | See below. Run on the A-cut before the HyperFrames build so overlays aren't touched. |

**Voice chain:** `$K voice` writes `work/audio/voice.wav` from the A-cut audio with the chosen provider and preset; SFX and music never go through it. Chains, presets and targets: reel-audio and `references/audio.md`.

**Despeck** (`$SKILL/scripts/despeck.py`):
```sh
[ -d work/.venv ] || if command -v uv >/dev/null; then uv venv --python 3.12 work/.venv; else python3 -m venv work/.venv; fi
PY=work/.venv/bin/python; [ -e "$PY" ] || PY=work/.venv/Scripts/python.exe    # Windows
if command -v uv >/dev/null; then uv pip install --python "$PY" "opencv-python-headless<5" numpy
else "$PY" -m pip install "opencv-python-headless<5" numpy; fi
"$PY" $SKILL/scripts/despeck.py work/acut-norm.mp4 work/acut-clean.mp4
```
Per frame, a pixel is a speck when it is more than 14 levels above its 9 px median, on dark fabric (median < 60), low saturation (excludes LEDs), in a blob ≤ 12 px with nothing else nearby in a 25 px window, and on flat fabric (std of the median over 21 px < 5) **or** more than 40 levels above the fabric (catches specks beside a seam). It's replaced with the median. Before the full run, draw the mask on 3 frames and look: loose settings flag seam stitching, collar edges and a lav mic. After, compare zoomed before/after crops at the times the user pointed to. Then set `"video": "assets/acut-clean.mp4"` in `reel.json` and re-render.

## Run: one command, three stops

`K=${CLAUDE_PLUGIN_ROOT}/skills/reel-kit/bin/reelkit` (if `CLAUDE_PLUGIN_ROOT` isn't set, the `reel-kit` skill folder next to this one). `/reel-kit:talking-head` runs the whole flow, from a raw clip to a finished reel and its copy in `final/`. At each stage, load the skill the table names and follow it. **Between stops, keep going without asking.** Never leave the user to ask "is the A-cut done?" or "where are the captions?". Hooks and variants (Stages 10 and 11) and copy rules (Stage 13) are in `references/stages.md`.

**Resume.** Progress lives in `reel.json` → `"status": {"stage": "...", "waiting_on": "...", "updated": "<ISO time>"}`. Write it at every stage change and at every stop. On start:
- `reel.json` in the folder: read `status`, say in one line where it left off, and continue. If `waiting_on` is set, the user's message is the answer.
- A clip path given: `$K new <clip> [--slug <slug>]`, then `$K verify ingest` in the new folder. It makes the video folder (layout below), puts the clip in `raw/` and writes `reel.json` with `"status": {"stage": "acut"}`. If it stops with "which workspace?" (a clip from outside every workspace, such as Downloads), ask with AskUserQuestion, one option per workspace from the message, then run it again with `--workspace <name>`. If it copied the clip across volumes, pass on its delete command for the original; never run it.
- An old folder (`storyboard/`, `project/` or `transcripts/` at the top, or a warning saying so): run `$K migrate` in it first. It records the old paths in `reel.json` and moves nothing.
- Neither: ask for the clip.

| Stage | Skill | Ends at |
|---|---|---|
| `setup` (first run only): profile, then the design system (use theirs or build one) | Stage 0, reel-design-system | goes straight on once saved |
| `brief` (only without a confirmed style): the brief questions, saved as a new style | `references/questions.md`, Brief | goes straight on once saved |
| `acut`: transcribe, cut, level, framing check (report only) | reel-acut | **Stop 1** |
| `templates` (Full preset, and `$K style show` has no `motion_library`): ask once where the motion graphics come from (`references/questions.md`, Motion graphics library). The answer is saved as the style's `motion_library`, so it is never asked again | reel-motion-library (reel-templates only when the user asks for templates) | goes straight on; with "make my own set", after the library is saved, or right away when the user wants this reel first |
| `audio`: voice chain to `work/audio/voice.wav` with the Stop 1 choice, `$K verify audio` | reel-audio | goes straight on |
| `captions`: group and time the A-cut words in the chosen style, write captions.json and the SRT | reel-captions | goes straight on |
| `hooks` (style `hooks` is `offer`): cut from the hooks recording, else from the body, and rank | `references/stages.md` Stage 10 | goes straight on |
| `storyboard`: scenes, proposed title text and hook, title check, contact sheet (B-roll and cutout prep if chosen) | reel-storyboard (reel-broll, reel-cutout) | **Stop 2** (title, hook and storyboard approved together) |
| `build`: picture track, motion plates, SFX, captions, render, audio master, QA; hooks and variants if chosen | reel-build, reel-audio (Stages 10 and 11) | goes straight on |
| `thumbnail`: 3 candidate frames, then the cover (and YouTube thumbnail) with title text; skipped when the `thumbnail` option is `none` | reel-thumbnail | goes straight on |
| `copy`: caption, YouTube title and description, lint; show each graphic alone (`$K graphics`), then ask which to save as templates | reel-publish section 1, reel-build step 7 | **Stop 3** |
| `handoff`: `$K deliver` to `final/`, show the final MP4, copy the caption; the user posts it | reel-publish section 2 | goes straight on |
| `record`: projects.jsonl, DECISIONS.md, retro; `$K style confirm <name>` if this was the style's first approved reel | reel-publish section 3 | `"stage": "done", "end": "final"` |

**Nothing is skipped.** Every run does each of these, in this order, or says in one line why one doesn't apply (for example "Simple preset: no plates or SFX"):
1. Design system loaded (or set up on the first run) and its theme applied.
2. A-cut: transcribe (word-level `words.json` and readable `transcript.md`, for the raw clip and again for the A-cut), drop retakes, keep pauses at 0.6 s, level the dialogue to -14 LUFS, check framing and report it (move the video only after the user approves).
3. The style is loaded, or the brief runs once (motion graphics or talking head only, and the rest) and is saved as a style.
4. Storyboard: one scene per beat, each plate classified (listicle, quote, stat, chart, progress, comparison, definition, process, screenshot, code, cta, hook), then a motion graphic picked by what the line means (`$K motion list`: the user's own library when they have one, else the ready-made set) or a saved template reused, title placement checked, contact sheet made and shown.
5. Build: motion plates (Full), SFX on every plate in and out (Full), captions, the title in the chosen style (and its exit whoosh if it leaves early).
6. Voice chain, render, mix of voice + SFX + music, two-sided SFX check, a master per platform (-14 LUFS, -1.0 dBTP), QA and frame grid.
7. Offer to save the plates the user liked as templates.
8. Copy, hand off the files, then record the project and run the retro.

**The stops.** Each stop is a short report as text (paths, numbers, cuts, checks, one item per line), then **every decision asked with the AskUserQuestion tool**: one decision per question, each explaining in plain words what it changes, with a description on every option. Follow `references/questions.md` (the question bank and its rules); never ask a bare "Full or Simple?". Skip a question only when the answer is already known, and then state it on its own line. Set `waiting_on` and end the turn.
1. **A-cut.** Approve the cut, pick the take, hear the voice chain. Open `acut-norm.mp4`. Show its length, loudness and every dropped range, and include the self-checks. Run `$K voice --preview` and give the path to `review/voice-preview.wav`. Then ask the Stop 1 questions from `references/questions.md` (take, voice, and despeck, color or framing only when they apply). List the style's answers as one line each ("Captions: word-pop, lower (style <name>)") so the user can change one.
2. **Storyboard.** Open `review/contact-sheet.png` and `review/storyboard.md`. Ask the title text and the hook (proposed from the transcript), then approval, and list the open questions. Nothing is built before the user approves.
3. **Render and copy.** Show the final master path(s) with length, I, LRA and TP, open the frame grid, and include the self-checks. Add one **Time** line from `$K timings`: the total, how many times the reel's length that is, and the slowest stage ("Time: 4 min 10 s, 5.2x the reel, slowest: render 2 min 40 s"). Show `final/<slug>-instagram.txt` and `final/<slug>-youtube.txt` (the caption is already on the clipboard). Open `review/thumbnail-candidates.png` and `final/<slug>-cover.jpg` (unless the `thumbnail` option is `none`). Ask: any changes, which frame to use for the cover (reel-thumbnail), and which new plates to save as templates (reel-build step 7). Once approved, confirm an unconfirmed style (`$K style confirm <name>`), hand off the files, record and run the retro without stopping again. The cutout mock is shown with the storyboard at Stop 2.

**Stops are config.** The profile's `stops` lists the stops that ask (`$K stops`; default `["acut", "storyboard", "render"]`). `$K stops --set fast` keeps storyboard and render, `--set unattended` asks nothing and runs from the clip to `final/`, `--set default` brings all three back. At a skipped stop, pick the recommended or saved answer for each question, write it where it belongs, say in one line what was chosen, and go on. **A skipped stop still needs its verify to pass:** a failed check stops the run there, shows the report and asks, as if the stop were on. The brief is not a stop: without a confirmed style it runs even when `stops` is empty.

**Changes at a stop.** Use the stage skill's "Changes after review", then re-run every later stage up to the same stop on your own. An A-cut change re-runs the title check and the sheet. A scene change re-runs validate, sheet, build and render. Then show that stop again.

**Checks before every stop.** Every stage ends with `$K verify <stage>` (`ingest` after `new`, then `acut`, `captions`, `audio`, `storyboard`, `build`, `master`, `render`, `thumbnail`, `deliver`). It writes `review/checks-<stage>.json` (value, target, pass per row), prints the table and exits 1 on a failure. Passing looks like `0 failed`. **A stop is never shown with a failed check:** fix it and run verify again. Put the table in the stop report and list each skipped row with its reason (a row whose stage doesn't exist yet, such as safe zones, says so).
- Level: `checks` in `reel.json`, else the style, else the profile, else `full`; `--checks essential|off` for one run. `essential` skips the rows that decode video (black, frozen, pauses, HyperFrames check, SFX audibility, title check); `off` keeps only the final-file rows. Both still check loudness, true peak, length and resolution on `master`, `render` and `deliver`.
- AI review (advisory): with `"ai_review": true` in `reel.json` or the profile (default false), at Stop 3 read the frame grid and contact sheet for text overlap, faces covered, readability and pacing gaps. List the findings; they never block.

The verify rows don't cover these; check them yourself and report each in one line:
- **Stop 1:** word diff clean; `tail_s` 0.05 to 0.5; last frame not black; longest kept pause about 0.6 s; face position reported; the video is not moved unless the user approved it. At every join, look at the frames between the last word and the cut (4 fps tile) for turning away, looking down or reaching.
- **Stop 2:** `$K validate` clean; the opener row read out (what changes on screen in the first 3 s, or the advice when nothing does); title check passed for the slot used; the contact sheet has no overflow, nothing on the chin, nothing past x 1020, nothing above y 150.
- **Stop 3:** render report `sfx.not_audible` empty, `master.ok` true, last frame not black. On the frame grid, check that no card text wraps where the sheet showed one line. If a cutout ran, check its frames on magenta (reel-cutout). Both copy files pass `$K lint`. The template question is in the message (or a line saying every plate came from a template).

Stage-by-stage commands, checks and gotchas: `references/stages.md`.

## What's saved, and where

Everything a later run reuses is in `$STATE` (`$K state` lists it). Write to it as you go; a run that ends early keeps what it learned.

| What | File | Written when | Read when |
|---|---|---|---|
| Profile: name, platforms, folder layout, defaults, writing rules | `profile.json` | first run; retro changes after a yes | every run, Stage 0 |
| Design system (kind, skill or DESIGN.md path, theme) | `profile.json` → `design_system`, `themes/`, `design-system/` | first run, or "change my look" | Stage 0, storyboard, build |
| Corrections and confirmed choices | `learnings.md` | the moment the user corrects something | every stage |
| One line per finished reel (options, templates used and saved, what changed) | `projects.jsonl` | the `record` stage | Stage 0 (last 5), retro |
| Styles: the brief answers (platforms, captions, layout, title style, SFX level, music, thumbnail, audio, CTA, hooks, B-roll), `confirmed` | `styles/<name>/style.json`; `default_style` and `stops` in `profile.json` | the brief; confirmed after the first approved reel | Stage 0, every stage |
| Motion graphics library (the graphics, when to use each, their theme) | `motion/<name>/`; the style's `motion_library` | reel-motion-library, after the user approves the set | storyboard, build |
| Plate templates (listicle, quote, stat, progress...) | `templates/<name>.json` | reel-templates (the library, built once), and Stop 3 after the user says yes | storyboard |
| Added sound effects and their licenses | `sfx/`, `sfx/SOURCES.md` | when a new sound is added | build |

Per video (in the video folder, not `$STATE`): `work/transcripts/` holds Whisper's full output plus `<name>.words.json` (word-level timings) and `<name>.transcript.md` (readable) for the raw clip and the A-cut; `reel.json` → `status` holds where the run is, so `/reel-kit:talking-head` in that folder resumes instead of starting over.

## Acceptance checks

Before calling a render done:
- [ ] Masters (`references/audio.md`): -14 ± 0.5 LUFS integrated, true peak ≤ -1.0 dBTP on the encoded MP4, LRA reported; 24-bit WAV and 320k AAC MP4 written per platform
- [ ] 1080x1920, 30 fps
- [ ] `npx hyperframes check --json`: no errors
- [ ] No pause longer than about 0.6 s (longer ones shortened to 0.6 s, never removed), no clicks at cuts; tail ends after the last word
- [ ] Subject not moved, zoomed or shifted unless the user approved it; nothing on the chin
- [ ] All graphics inside x 60 to 1020 and the safe zone (`$K verify storyboard`)
- [ ] Title or hook card fully visible at frame 0 (first tile of the frame grid); title placement check passes for the slot used, re-run if the cut changed
- [ ] No black frame at a cold-open join
- [ ] SFX onsets just before their motion (Full)
- [ ] Captions match speech; no collapsed spacing; no `&#x27;`
- [ ] Theme-only colors and fonts (no hard-coded hex or font names in compositions)
- [ ] Timestamped filename
- [ ] Contact sheet and frame grid reviewed

## Human checkpoints

The three stops in **Run** above (fewer when `stops` skips some), the brief for a new style, any delete or overwrite (exact `! ...` command for the user), and any proposed profile default change from the retro.

## Decision rules

See `references/decision-rules.md`.

## Pitfalls

See `references/pitfalls.md`.

## What's in this folder

- `themes/clean.json`: the default theme. User themes go in `$STATE/themes/`.
- `assets/fonts/`: Montserrat, Inter, Roboto Mono (SIL OFL, licenses alongside).
- `assets/sfx/`: the bundled set (whooshes, pops, typing), normalized to -15.7 dBFS. More from free libraries: `references/sfx.md`.
- `scripts/apply_theme.py`: writes `theme.css` + fonts into a folder.
- `scripts/transcript.py`: Whisper JSON to `<stem>.words.json` (word-level, for the agent) and `<stem>.transcript.md` (readable, pauses marked).
- `scripts/title_safe_check.py`: title placement check.
- `scripts/despeck.py`: lint removal on dark clothing.
- `scripts/eq/`: voice EQ presets (`natural`, `broadcast`).
- `scripts/variants/`: hook and cutout variant tools.
- `templates/state/`: the first-run profile and learnings.
- `references/questions.md`: how every stop asks its questions (AskUserQuestion, one decision each, plain-language context) and the Stop 1 question bank.
- `references/stages.md`: every stage in detail (commands, checks, reasons), hooks and variants, copy rules.
- `references/`: audio (loudness, take matching, Instagram master, SFX checks), parameters, layout, sfx, decision rules, pitfalls, a worked example.

Requirements: ffmpeg, Node (for `npx hyperframes`), Python 3, Google Chrome (headless screenshots), a Whisper with word timestamps. `$K doctor` checks them all and prints an install command for each missing one.
