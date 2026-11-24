# reel-kit open-source plan

Built from `docs/workflow-review.md`. The work is split into workstreams (WS). Each one ships on its own branch and PR, bumps the version, and leaves the kit working. A workstream lists what it needs from others; when that isn't there yet, it uses the fallback named in its section.

## Principles

1. **Modular stages with file contracts.** Every stage reads named files and writes named files (table below). Any stage runs alone (`/reel-kit:<stage>` or `reelkit <command>`) as long as its inputs exist. The orchestrator (`talking-head`) only chains them.
2. **Everything about the look is config.** Theme, layout, caption position, title slot, SFX level, safe zones, thumbnail style: all read from the style and profile, never hard-coded. Bundled values are defaults.
3. **Checks are code.** Every stage ends with `reelkit verify <stage>`, which writes `review/checks-<stage>.json` with numbers and pass/fail. A stop is never shown with a failed or skipped check.
4. **Never delete, never overwrite.** New names for new versions; deletes go to the user as exact commands.
5. **Nothing personal in the plugin.** Personal data lives in `$REEL_KIT_HOME`.
6. **macOS, Linux and Windows.** Python for scripts, no shell-specific code, CI on all three.

## Stage contracts

| Stage | Command / skill | Reads | Writes |
|---|---|---|---|
| ingest | `reelkit new <clip>` | a clip path | video folder, `raw/<clip>`, `reel.json` |
| brief | reel-brief | `reel.json`, profile, style | `reel.json` → `brief` |
| reference (opt.) | reel-reference | a URL or file | `$STATE/styles/<name>/style.json`, review sheet |
| acut | reel-acut | `raw/*`, `brief` | `work/acut.mp4`, `work/transcripts/acut.words.json` |
| audio | reel-audio | `work/acut.mp4`, audio preset | `work/audio/voice.wav` |
| storyboard | reel-storyboard | A-cut, transcript, style | `work/scenes.json`, `review/contact-sheet.png`, `review/storyboard.md` |
| build | reel-build | `scenes.json`, `voice.wav` | `work/project/`, `work/audio/sfx.wav`, `work/audio/music.wav` |
| mix + master | reel-audio | voice, sfx, music stems | `work/renders/mix_<ts>.wav`, masters per platform |
| render | reel-build | project, master | `work/renders/<slug>_<ts>.mp4` |
| thumbnail | reel-thumbnail | render, thumbnail style | `final/<slug>-cover.jpg` (and YouTube size) |
| copy | reel-copy | transcript, storyboard | `final/<slug>-<platform>.txt` |
| deliver | `reelkit deliver` | renders, copy, thumbnail | `final/` (below) |
| publish | reel-publish | `final/` | provider post, `reel.json` → `published` |
| record | reel-publish | `reel.json` | `projects.jsonl`, `DECISIONS.md`, learnings |

`reel.json` → `status` keeps where the run is, so any stage can resume.

---

## WS1: Cleanup and private data (do first)

**Goal:** the repo can be made public.

- Remove `templates/simple`, `templates/full-example` (and their CLAUDE.md files), `templates/storyboard/build_sheet.py`, `templates/acut`, `templates/captions_head.html`. Remove references to them in talking-head SKILL.md.
- README: drop "the repo is private" and the team-only install notes.
- Remove stale references: the Remotion rules (decision rules 22 and 23, pitfalls), the "S2" and "§5" codes, the `layout.md` TODO.
- Fix contradictions: silence padding (one rule: shorten pauses over 0.6 s to 0.6 s), caption group size (one number, from config).
- Sweep for private data: run `scripts/validate.py`, then grep skills for names, hosts, URLs, folder paths and example copy that came from one creator. Add any found term to `scripts/private-terms.txt`.
- Map plate `category` to `type` in one table (reel-kit SKILL.md) and in `templates.py`.

**Checks:** `validate.py` 0 errors; `git grep` on every private term returns nothing; no file under `skills/` references a removed path.
**Version:** x bump (2.0.0), because removed templates and renamed paths are breaking.

## WS2: Folder structure and ingest

**Goal:** `/reel-kit:talking-head some-file.mov` puts everything in one predictable folder, and the finished files are easy to find.

```
<videos_root>/<YYYYMMDD-slug>/
  reel.json                 state, brief, status
  raw/                      the original clip(s), moved here
  work/                     everything in between (people rarely open it)
    transcripts/  audio/  cutout/  project/  renders/
  review/                   what the stops show: contact sheet, grids, previews, checks-*.json
  final/                    the deliverables
    <slug>-instagram.mp4
    <slug>-instagram.txt    caption, next to its video
    <slug>-youtube.mp4
    <slug>-youtube.txt      title + description
    <slug>.srt              captions file of the final cut
    <slug>-cover.jpg        Instagram cover (1080x1920)
    <slug>-thumb.jpg        YouTube thumbnail (1280x720), when YouTube is a platform
    README.md               what each file is, length, loudness, where it was posted
    versions/               earlier deliveries (v1, v2...), never overwritten
```

- `reelkit new <clip> [--slug s]`: makes the folder under `profile.videos_root`, moves the clip into `raw/`. Same volume: rename. Different volume: copy, verify size and SHA-256, leave the original, and print the exact delete command for the user.
- Run from inside a video folder with no clip: resume from `reel.json`.
- `reelkit deliver`: copies the chosen masters, copy files, SRT and thumbnails into `final/` with the names above; an earlier delivery moves to `final/versions/v<n>/`.
- Migration: `reelkit migrate` reads the old layout (storyboard/, project/ at the top) and writes paths into `reel.json` instead of moving files.

**Checks:** `reelkit verify ingest` (clip in `raw/`, hash matches, `reel.json` valid); `reelkit verify deliver` (every file in the table exists for each chosen platform, each MP4 has a caption file beside it, README lists them).
**Version:** y bump.

## WS3: Cross-platform

**Goal:** the same commands work on macOS, Linux and Windows.

- `core.clipboard(text)`: `pbcopy`, `wl-copy`/`xclip`, `clip.exe`.
- `core.reveal(path)`: `open -R`, `xdg-open`, `explorer /select,`.
- Rewrite `ig_master.sh` in Python (it is already duplicated in `audio.master`); remove zsh-only notes (`${=p}`).
- Whisper backend order: mlx-whisper on Apple Silicon, faster-whisper elsewhere (GPU when present), then a hosted service only after the user agrees. Reuse the backend detection from watch-video (WS7).
- Chrome detection for Windows and Linux paths; `CHROME` env still wins.
- `reelkit doctor`: one JSON report of OS, ffmpeg (with the filters the kit needs), Node, Chrome, Whisper backend, Python packages, with an install command per missing item. Adapted from watch-video `preflight.py`.
- CI: GitHub Actions matrix on `ubuntu-latest`, `macos-latest`, `windows-latest` running validate, unit tests and the fixture render (WS4).

**Checks:** CI green on all three; `reelkit doctor` prints `ok` on a fresh machine after its install commands.
**Version:** z bump.

## WS4: Quality checks (`reelkit verify`) and tests

**Recommendation:** deterministic checks gate every stop; an AI review is advisory only.

1. **`reelkit verify <stage>`** writes `review/checks-<stage>.json`, each check with a value, the target and pass/fail. The stop message prints the table. Checks per stage:

   | Stage | Checks (pass looks like) |
   |---|---|
   | acut | word diff 0 missing; `tail_s` 0.05 to 0.5; longest kept pause 0.6 ± 0.05 s; no black last frame (`blackdetect`); no frozen frames (`freezedetect`); audio ≤ video length |
   | audio | duration change ≤ 1 frame; voice -14 ± 1 LUFS; noise floor in pauses ≤ -55 dBFS; no clipping (sample peak < 0 dBFS) |
   | storyboard | `validate` clean; no element outside the chosen platforms' safe zones; no zone overlap; title check passed; every claim has a picture or a note why not |
   | build | asset count matches `scenes.json`; SFX count within budget; HyperFrames check 0 errors |
   | mix/master | targets in WS5 met on the encoded file; every SFX audible and under the voice by its margin |
   | render | 1080x1920, 30 fps; frame count = duration × 30 ± 1; no black or frozen frames; captions match the transcript (word error 0 against `acut.words.json`) |
   | thumbnail | text inside the grid crop; contrast ≥ 4.5:1; readable at 200 px (text height ≥ 12 px at that size) |
   | deliver | WS2 table complete |

2. **Tests:**
   - Unit tests for each module (`python -m unittest`), runnable without ffmpeg where possible.
   - A fixture: a 10 s vertical talking-head clip with one retake, recorded for this repo and released CC0. CI runs `new → acut → audio → storyboard (fixture scenes) → build → render → deliver` and compares against golden numbers (length, LUFS ± 0.5, SFX count, frame count).
3. **AI review (advisory):** at Stop 3, Claude reads the frame grid and contact sheet against a fixed rubric (text overlap, faces covered, readability, pacing gaps). With a `GEMINI_API_KEY` and the user's OK, the final render can go through watch-video multimodal mode for a second read of delivery and pacing. Findings are listed; they never block.

**Version:** y bump.

## WS5: Audio as a DSP stage

**Goal:** professional levels, processing in the right order, local or third-party.

**Targets (defaults, all configurable in the style or profile):**

| Layer | Target |
|---|---|
| Voice (dialogue) | -14 LUFS integrated for social/web delivery; on a timeline its peaks sit around -12 to -15 dBFS |
| Sound effects | 10 to 20 dB under the voice (`sfx_level`: subtle 20, standard 15, punchy 10); short crisp peaks may reach -8 dBFS; harsh sounds (whoosh, paper tear, UI click) get a further cut set per sound in the SFX library |
| Music bed | 18 to 25 dB under the voice, ducked another 6 dB while speech is present |
| Final master | -14 LUFS integrated (platform profile); true-peak ceiling -1.0 dBTP measured on the encoded MP4, with a 4x-oversampled limiter |

**Order (fixes the SFX-through-voice-EQ problem):**

1. **Voice chain** on `work/acut` audio only, written to `work/audio/voice.wav`:
   - `local` provider: high-pass, noise reduction (`afftdn` or `arnndn`), de-click, EQ preset (rename "SM7B" to `broadcast`; keep `natural`), de-ess, compression, level to -14 LUFS.
   - `auphonic` provider: upload, preset with leveler, noise and reverb reduction, filtering, loudness target -14 LUFS; download. Silence cutting, filler cutting and any edit that changes length are forced off.
   - `none`: level only.
2. **SFX stem:** each event placed at the voice level minus `sfx_level`, plus the per-sound trim; never processed by the voice chain.
3. **Music stem (optional):** library track at its level, `sidechaincompress` keyed on the voice.
4. **Mix:** voice + SFX + music, no processing on the sum.
5. **Master per platform:** fixed gain to the target, true-peak limiter at the ceiling, 24-bit WAV and 320k AAC.

- Profile: `audio: {"provider": "local|auphonic|none", "preset": "broadcast|natural|...", "sfx_level": "standard", "music": false}`; Auphonic key in a `key_file`, never in the profile or chat.
- Stop 1 gets a 10 s before/after clip of the voice chain so the user hears it before choosing.
- `reelkit sfxcheck` becomes two-sided: audible (≥ 10 dB over the residue) and under the voice by the chosen margin (± 3 dB).

**Checks:** WS4 audio and mix/master rows.
**Version:** y bump (new provider setting and commands).

## WS6: Sound effects as a first-class step

- **Brief:** SFX level (none, subtle, standard, punchy), or from the reference style.
- **Storyboard:** automatic events are written into `scenes.json` → `sfx` (marked `auto`), shown as a track on the contact sheet and listed in `storyboard.md` (time, sound, why). The user approves them at Stop 2 with the rest.
- **Budget:** max events per 10 s (default 3) in `build`; over budget, drop plate exits first, then B-roll cut whooshes. Dropped events are listed at Stop 3.
- **Library by role:** `transition`, `pop`, `impact`, `riser`, `ding`, `typing`, `ambience`; each sound has a per-sound trim (dB) and license line. A style maps roles to sound names, so a style pack can swap the sounds.
- Grow the bundled set (CC0, Pixabay, Mixkit only), peak-normalized and noted in `references/sfx.md`.

**Needs:** WS5 for the stem levels (fallback: current placement, with the budget only).
**Version:** y bump.

## WS7: Reference style (`reel-reference`)

**Goal:** "make my reel look like this" from a link.

**watch-video:** vendor its scripts into `skills/reel-reference/scripts/` (MIT, same author; keep the license header and a `SOURCE.md` with the upstream commit). Use:

| watch-video script | Use here |
|---|---|
| `preflight.py` | `reelkit doctor` (WS3) and the reference stage's tool check |
| `fetch.py` (`meta`, `media --video`) | download the reference with yt-dlp, cookies from the browser on the user's machine, clear errors for blocked sites |
| `transcribe.py` | the reference transcript (platform captions first, then Whisper) for pacing |
| `frames.py` (`--style talking`, `--contact-sheets`) | frame sampling and the reference contact sheet |
| `gemini.py` (optional) | multimodal read of the reference, only with a key and the user's OK |

Skip its summary and moments templates; the output here is a style, not notes.

**Steps:**
1. Fetch, or take a file the user downloaded when the site blocks automated downloads.
2. Measure: cut cadence (scene detection), B-roll share, punch-in rate, words per minute and pause length, caption position/group size/case/highlight/font class, title and hook treatment, palette (graphics only, not skin), music presence, SFX density and roles, loudness.
3. Write `$STATE/styles/<name>/style.json`, mapped onto existing settings: theme, `layout`, caption style, title style, B-roll cadence, `sfx_level`, music. Fonts matched to an OFL font that looks close.
4. Review sheet: reference frames beside the same beats on the user's footage. The user approves or edits; then it can become the default.
5. Rule: take the style, never the footage, logos or fonts.

**Version:** y bump (new skill). Add to the README routing table and the marketplace description.

## WS8: Layout config and safe zones

**Goal:** every position is the user's choice, and the contact sheet shows the safe zones.

- `platforms/<name>.json` (bundled): `instagram-reels`, `tiktok`, `youtube-shorts`, each with its UI zones in px (top bar, bottom caption area, right action rail) and the grid crop (Instagram 1080x1350 center). Values are researched and dated in the file.
- `layout` in the style, defaults from the `clean` theme:
  ```json
  {"captions": {"position": "lower|middle|upper|over-face|custom", "y": null, "max_width": 860},
   "title": {"slot": "auto|top|bottom|chest", "y": null},
   "cards": {"zone": "lower|upper|center"},
   "column": [80, 940]}
  ```
  `auto` keeps today's face-tracked title placement. `over-face` is allowed when the user picks it.
- Safe-zone overlay on every contact sheet and review grid: shaded UI zones for the user's platforms (union), the grid crop outline, and labels. `reelkit sheet --no-zones` hides it.
- `validate` checks every element against the zones and against each other (fixes the overlap issue), and names the element and the numbers.
- Questions: caption position joins the brief (with a preview strip of each option on the user's frame).

**Version:** y bump.

## WS9: Thumbnail and cover (`reel-thumbnail`)

Ask in the brief, one question:

| Option | What happens |
|---|---|
| **Use my reference style** (a link, screenshot or saved thumbnail style) | analyze it (shares WS7 code): text size and word count, placement, font class, outline or card, face crop, background treatment, accent; save `$STATE/thumbnails/<name>.json`; offer it as the default |
| **Pick a frame and add text** | 3 candidate frames from the face track (eyes open, on camera, no blink, sharp); title text in the theme |
| **No thumbnail** | the user sets it on the platform; nothing is made |

- Output: `final/<slug>-cover.jpg` (1080x1920) and `final/<slug>-thumb.jpg` (1280x720) when YouTube is a platform.
- Stop 3 shows the candidates side by side; the user picks one.
- Checks: WS4 thumbnail row.

**Version:** y bump (new skill).

## WS10: Publishing through providers

**Goal:** no provider code in the kit; any scheduler works.

- Remove `reelkit upload` and the Postiz code in `publish.py` (keep `lint`). Remove Postiz-specific steps from reel-publish and stages.md.
- Keep `profile.publish` (`direct`, `scheduler`, `manual`). For `scheduler`, the user names the tool and how Claude reaches it (`mcp`, `api`, `cli`).
- Provider guides as references, not code: `skills/reel-publish/references/providers/{postiz,blotato,buffer,generic}.md`, each with how upload works, which fields map to the caption and title, and a read-only connection check. A new provider is one new file.
- The steps that worked are saved to `profile.publish.notes` so the next run repeats them.
- Publish reads only from `final/` (WS2) and uses the cover from WS9 when the provider takes one.

**Version:** x bump if bundled with WS1, else y (removed command).

## WS11: Brief stage and lighter Stop 1

- New stage `brief` before the A-cut: goal, audience, CTA, platforms, motion graphics or talking head only, B-roll, hooks, title style and text, caption position, SFX level, music, thumbnail option, optional reference link. Defaults from the profile and style; asked with AskUserQuestion following `references/questions.md`.
- Stop 1 becomes: approve the cut, pick the take, hear the voice chain (WS5).
- Hooks: also offer hooks cut from the body when there is no hooks recording.

**Version:** y bump.

## WS12: Build fixes

- `picture` rebakes only when `scenes.json` changed (hash in `build.json`); no second-run failure.
- Remove the duplicate HyperFrames snapshot step, or snapshot only plates changed after Stop 2.
- Optional color/exposure match between takes from different clips (`signalstats` means), shown as a before/after at Stop 1.
- SRT of the final cut from the A-cut words and `word_fixes`.

**Version:** z bump.

## WS13: Shareable style packs

- `reelkit style export <name>` → `<name>.reelstyle.zip`; `reelkit style import <file>`.
- Contents: theme and fonts with licenses, DESIGN.md, layout, caption/title/plate templates, SFX role map and added sounds with sources, `sfx_level`, music, pacing, thumbnail style, audio preset (no keys), `manifest.json` (name, author, schema version, kit version, hashes).
- Never included: learnings, personal profile fields, publish settings, keys, projects.
- Fonts or sounds that can't be shared are listed with a link instead.
- Import: same major schema installs, older upgrades, newer asks for a plugin update; never overwrites a style of the same name.

**Checks:** after import, `themepreview` hash matches the manifest.
**Needs:** WS7 and WS8 for the full contents (fallback: theme, templates and SFX only).
**Version:** y bump.

## WS14: Documentation

- README: what the kit does, install on each OS, the folder layout (WS2), the stage table with contracts, the four stops, configuration reference, providers, style packs, troubleshooting.
- `docs/`: `configuration.md` (every profile, style, layout and audio key with its default), `audio.md` (the targets and the order in WS5, with why), `stages.md` (contracts), `contributing.md` (adding a stage, plate, provider, platform profile).
- Each skill keeps under 500 lines; detail moves to references.
- Every doc follows the AGENTS.md writing style (no dashes mid-sentence, plain words).

**Version:** z bump per change to shipped skills; docs-only changes need none.

---

## Order

| Phase | Workstreams | Why this order |
|---|---|---|
| 1 | WS1, WS3, WS12 | clean repo, works everywhere, known bugs gone |
| 2 | WS2, WS4 | folder contract and checks that every later stage reports into |
| 3 | WS5, WS6, WS8 | audio, SFX and layout: the core quality of the reel |
| 4 | WS11, WS9, WS10 | brief, thumbnail, providers |
| 5 | WS7, WS13 | reference style and style packs build on 3 and 4 |
| 6 | WS14 | final docs pass (each WS also updates its own docs) |

Within a phase, the workstreams don't depend on each other and can run in parallel.

## Open questions

1. Fixture clip for CI: who records it, and is CC0 OK?
2. Auphonic: which plan and preset to test against.
3. Default true-peak ceiling: -1.0 dBTP (the guideline) vs the current -1.5 dBTP. The plan uses -1.0 measured on the encoded file.
4. Platform UI zone numbers need a dated check on real phones before WS8 ships.
