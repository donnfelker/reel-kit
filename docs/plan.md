# reel-kit open-source plan

Built from `docs/workflow-review.md`. Round 2: revised from section feedback; the questions still open for the maintainer are on the review page (Q1 to Q24). The work is split into workstreams (WS). Each one ships on its own branch and PR, bumps the version, and leaves the kit working. A workstream lists what it needs from others; when that isn't there yet, it uses the fallback named in its section.

## Principles

1. **Modular stages with file contracts.** Every stage reads named files and writes named files (table below). Any stage runs alone (`/reel-kit:<stage>` or `reelkit <command>`) as long as its inputs exist. The orchestrator (`talking-head`) only chains them.
2. **Everything about the look is config.** Theme, layout, caption position, title slot, SFX level, safe zones, thumbnail style: all read from the style and profile, never hard-coded. Bundled values are defaults.
3. **Checks are code.** Every stage ends with `reelkit verify <stage>`, which writes `review/checks-<stage>.json` with numbers and pass/fail. A stop is never shown with a failed check; skipped checks are listed (WS4).
4. **Never delete, never overwrite.** New names for new versions; deletes go to the user as exact commands.
5. **Nothing personal in the plugin.** Personal data lives in `$REEL_KIT_HOME`.
6. **macOS, Linux and Windows.** Python for scripts, no shell-specific code, CI on all three.
7. **Config per workspace folder.** A workspace is any folder with a `.reel-kit/` inside (for example one per client). It holds that workspace's profile, styles, publish setup, learnings and `.env`. A run uses the nearest `.reel-kit/` above the video folder; each workspace is complete on its own (no merge with other workspaces), and anything it doesn't set comes from the bundled defaults. `reelkit workspace init <folder> [--from <workspace>]` makes one, optionally as a copy of an existing workspace to modify from there; `$REEL_KIT_HOME/workspaces.json` lists them so the kit can ask "which workspace?" when a clip comes from outside all of them.

## Stage contracts

| Stage | Command / skill | Reads | Writes |
|---|---|---|---|
| ingest | `reelkit new <clip>` | a clip path | video folder, `raw/<clip>`, `reel.json` |
| brief | reel-brief | `reel.json`, profile, style | `reel.json` → `brief` |
| reference (opt.) | reel-reference | a URL or file | `$STATE/styles/<name>/style.json`, review sheet |
| acut | reel-acut | `raw/*`, `brief` | `work/acut.mp4`, `work/transcripts/acut.words.json` |
| captions | reel-captions | `acut.words.json`, `word_fixes`, caption style | `work/captions/captions.json` (groups, timing, style), `final/<slug>.srt` |
| audio | reel-audio | `work/acut.mp4`, audio preset | `work/audio/voice.wav` |
| storyboard | reel-storyboard | A-cut, transcript, style | `work/scenes.json`, `review/contact-sheet.png`, `review/storyboard.md` |
| build | reel-build | `scenes.json`, `voice.wav`, `captions.json` | `work/project/`, `work/audio/sfx.wav`, `work/audio/music.wav` |
| mix + master | reel-audio | voice, sfx, music stems | `work/renders/mix_<ts>.wav`, masters per platform |
| render | reel-build | project, master | `work/renders/<slug>_<ts>.mp4` |
| thumbnail | reel-thumbnail | render, thumbnail style | `final/<slug>-cover.jpg` (and YouTube size) |
| copy | reel-copy | transcript, storyboard | `final/<slug>-<platform>.txt` |
| deliver | `reelkit deliver` | renders, copy, thumbnail | `final/` (below) |
| publish | reel-publish | `final/` | provider post, `reel.json` → `published` |
| record | reel-publish | `reel.json` | `projects.jsonl`, `DECISIONS.md`, learnings |

`$STATE` below means the active workspace's `.reel-kit/` (principle 7). `$REEL_KIT_HOME` keeps only the workspace list and machine-wide settings (tool paths, Whisper backend).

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
- Workspaces (principle 7): `reelkit workspace init <folder> [--from <workspace>]` writes `<folder>/.reel-kit/` (empty defaults, or a copy of the named workspace) and registers it; video folders go inside the workspace. A clip from outside every workspace (for example Downloads) prompts "which workspace?". `reelkit migrate` turns an existing `$REEL_KIT_HOME` profile into the first workspace.
- Migration: `reelkit migrate` reads the old layout (storyboard/, project/ at the top) and writes paths into `reel.json` instead of moving files.

**Checks:** `reelkit verify ingest` (clip in `raw/`, hash matches, `reel.json` valid); `reelkit verify deliver` (every file in the table exists for each chosen platform, each MP4 has a caption file beside it, README lists them).
**Version:** y bump.

## WS3: Cross-platform

**Goal:** the same commands work on macOS, Linux and Windows.

- `core.clipboard(text)`: `pbcopy`, `wl-copy`/`xclip`, `clip.exe`.
- `core.reveal(path)`: `open -R`, `xdg-open`, `explorer /select,`.
- Rewrite `ig_master.sh` in Python (it is already duplicated in `audio.master`); remove zsh-only notes (`${=p}`).
- Whisper backend order: mlx-whisper on Apple Silicon, faster-whisper elsewhere (GPU when present), then a hosted service only after the user agrees. 
- Chrome detection for Windows and Linux paths; `CHROME` env still wins.
- `reelkit doctor`: one JSON report of OS, ffmpeg (with the filters the kit needs), Node, Chrome, Whisper backend, Python packages, with an install command per missing item.
- Tests are written with each change (unit tests per module, WS4); a workstream isn't done without them.
- Every script and CLI command has unit tests; no full-pipeline render in CI.
- CI: `.github/workflows/ci.yml` runs `validate.py` and the unit tests on `ubuntu-latest`, `macos-latest`, `windows-latest` on every push to `main` and every pull request targeting `main`. Not a required merge check for now.

**Checks:** CI green on all three; every module under `reelkit/` and every script under `skills/*/scripts/` has a test file; `reelkit doctor` prints `ok` on a fresh machine after its install commands.
**Version:** z bump.

## WS4: Quality checks (`reelkit verify`) and tests

**Recommendation:** deterministic checks gate every stop; an AI review is advisory only.

**Time and skipping:**
- Budget: each `verify <stage>` takes ≤ 10 s on a 60 s reel (≤ 60 s for the whole run). Unit tests time each check; CI fails a check that goes over.
- `checks` setting in the profile or workspace: `full` (default), `essential`, `off`; `--checks <level>` for one run.
- `essential` and `off` still run the final-file checks (integrated loudness, true peak, length and resolution; about 2 s), because those are what a platform rejects or turns down.
- Skipped checks are listed as skipped at the stop.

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
   - A fixture: a 10 s vertical talking-head clip with one retake, recorded by the maintainer and released CC0. Unit tests use short cuts of it (word timing, retake detection, face track on a few frames). The full run (`new → acut → … → deliver` against golden numbers) is a local command, `reelkit selftest`, not a CI job.
3. **AI review (advisory, off by default):** when turned on (`ai_review: true`), Claude reads the frame grid and contact sheet at Stop 3 against a fixed rubric (text overlap, faces covered, readability, pacing gaps). Findings are listed; they never block.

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
   - `auphonic` provider (works on the free plan with an API key): upload with the settings sent inline in the request (no saved preset needed in the user's account): leveler, noise and reverb reduction, filtering, loudness target -14 LUFS; download. Silence cutting, filler cutting and any edit that changes length are forced off.
   - `none`: level only.
2. **SFX stem:** each event placed at the voice level minus `sfx_level`, plus the per-sound trim; never processed by the voice chain.
3. **Music stem (optional):** library track at its level, `sidechaincompress` keyed on the voice.
4. **Mix:** voice + SFX + music, no processing on the sum.
5. **Master per platform:** fixed gain to the target, true-peak limiter at the ceiling, 24-bit WAV and 320k AAC.

- Profile: `audio: {"provider": "local|auphonic|none", "preset": "broadcast|natural|...", "sfx_level": "standard", "music": false}`.
- Auphonic needs an API key before it can be chosen. Lookup: `AUPHONIC_API_KEY` in the environment first, then the workspace `.reel-kit/.env`. When the user picks `auphonic` and no key is found, the kit stops, prints the exact `.env` path to create (git-ignored, owner-only permissions) and the line to add, and offers `local` meanwhile. Never in the profile, chat or logs; `reelkit doctor` reports only "found in <place>". Each workspace can have its own key. The same lookup is used for every key the kit reads.
- The true-peak ceiling is -1.0 dBTP (decided). The current Instagram master uses -1.5; WS5 changes the default.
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

Built on the maintainer's watch-video skill (MIT, the maintainer owns it): copy its scripts and tests into `skills/reel-reference/scripts/` and keep only what a reference needs, a transcript and a frame-level look. No author names or upstream URLs in `skills/` (private-terms rule); the upstream commit is recorded in `scripts/vendored.json` outside the shipped skills, with `scripts/sync_vendored.py` to pull updates.

| Step | watch-video script | Change here |
|---|---|---|
| Tool check | `preflight.py` | becomes part of `reelkit doctor` (WS3) |
| Fetch | `fetch.py` | output goes to the video folder's `work/reference/`, not a documents folder; a file the user downloaded when the site blocks downloads |
| Transcript | `transcribe.py` | platform captions first, then Whisper (shared backend with WS3): words per minute, pauses, hook wording |
| Frames | `frames.py` | adds per-frame measures from ffmpeg: cut points (scene score), punch-ins (scale change), motion, color stats |
| Frame look | (new) | Claude reads sampled frames, every cut plus 2 per second, capped at 120: caption position, case, highlight, font class, title treatment, plates, B-roll share |
| Reference sheet | `frames.py --contact-sheets` | sampled frames in a grid with the measures beside them |

Dropped: the summary and moments templates, the second-brain capture and `gemini.py`.

**Steps:**
1. Fetch, or take a file the user downloaded when the site blocks automated downloads.
2. Measure: cut cadence (scene detection), B-roll share, punch-in rate, words per minute and pause length, caption position/group size/case/highlight/font class, title and hook treatment, palette (graphics only, not skin), music presence, SFX density and roles, loudness.
3. Write `$STATE/styles/<name>/style.json`, mapped onto existing settings: theme, `layout`, caption style, title style, B-roll cadence, `sfx_level`, music. Fonts matched to an OFL font that looks close.
4. Review sheet: reference frames beside the same beats on the user's footage. The user approves or edits; then it can become the default.
5. Rule: take the style, never the footage, logos or fonts.

**Version:** y bump (new skill). Add to the README routing table and the marketplace description.

## WS8: Layout config and safe zones

**Goal:** every position is the user's choice, and the contact sheet shows the safe zones.

- `platforms/<name>.json` (bundled), each zone as a range in px on 1080x1920 (values from the maintainer, November 2026):

  | Profile | Top | Bottom | Sides |
  |---|---|---|---|
  | `instagram-reels` (also `facebook-reels`) | 220 to 270 | 430 to 670 (caption, audio, CTA) | 65 to 130 (right rail of like, comment, share) |
  | `instagram-stories` | 250 (profile icon, close) | 250 (reply bar, link stickers) | none |
  | `tiktok` | 130 to 160 | 480 to 485 (caption stack, overlays) | 120 to 140 |
  | `youtube-shorts` | 110 | 420 | 140 |

  Plus the Instagram grid crop (1080x1350 center). The larger number of each range is the hard limit (`validate` fails); the smaller is a soft line (a warning). The overlay shades the hard zone and draws the soft line dashed.
- `layout` in the style, defaults from the `clean` theme:
  ```json
  {"captions": {"position": "lower|middle|upper|over-face|custom", "y": null, "max_width": 860},
   "title": {"slot": "auto|top|bottom|chest", "y": null},
   "cards": {"zone": "lower|upper|center"},
   "column": [80, 940]}
  ```
  `auto` keeps today's face-tracked title placement. `over-face` is allowed when the user picks it.
- Safe-zone overlay on every contact sheet and review grid: shaded UI zones for the user's platforms (union), the grid crop outline, and labels. `reelkit sheet --no-zones` hides it.
- A legend beside the sheet says what covers each zone and why to stay inside it, for example: "Bottom 22%: Instagram puts the username, caption and audio line here; text placed here is hidden." "Right rail: like, comment, share and remix buttons." "Grid crop: the profile grid shows only this 4:5 middle; a title outside it is cut off on your profile." The same notes appear in `storyboard.md`.
- With several platforms chosen, the overlay uses the union (the largest zone on each edge).
- `validate` checks every element against the zones and against each other (fixes the overlap issue), and names the element and the numbers.
- Questions: caption position joins the brief (with a preview strip of each option on the user's frame).

**Version:** y bump.

## WS9: Thumbnail and cover (`reel-thumbnail`)

Ask in the brief, one question: **"How should the cover and thumbnail be made? (1) Match a reference style you have, (2) pick a frame from this video and add title text, or (3) no thumbnail, you'll set it on the platform."** A saved thumbnail style is offered first when one exists. The answers:

| Option | What happens |
|---|---|
| **Use my reference style** (a link, screenshot or saved thumbnail style) | analyze it (shares WS7 code): text size and word count, placement, font class, outline or card, face crop, background treatment, accent; save `$STATE/thumbnails/<name>.json`; offer it as the default |
| **Pick a frame and add text** | 3 candidate frames from the face track (eyes open, on camera, no blink, sharp); title text in the theme |
| **No thumbnail** | the user sets it on the platform; nothing is made |

- Output: `final/<slug>-cover.jpg` (1080x1920) and `final/<slug>-thumb.jpg` (1280x720) when YouTube is a platform.
- Stop 3 shows the candidates side by side; the user picks one.
- Checks: WS4 thumbnail row.

**Version:** y bump (new skill).

## WS10: Publishing (schedulers, or the browser)

**Goal:** post through the tool the user already has; no platform API code in the kit.

- Remove `reelkit upload` and the Postiz code in `publish.py` (keep `lint`).
- `profile.publish.route` per platform: `scheduler`, `browser` or `manual`.
- **Scheduler** (the default suggestion): guides as references, `skills/reel-publish/references/providers/{postiz,blotato,buffer,generic}.md`: how upload works, which fields map to the caption, title and cover, trial reel support where the tool has it, and a read-only connection check. Reached by MCP, API or CLI, whichever the tool offers. A new tool is one new file.
- **Browser** (when the user wants direct upload): Claude drives the user's connected browser (a browser automation tool such as Claude in Chrome) on the platform's own upload page, already logged in by the user. Guides in `references/browser/{instagram,youtube,tiktok}.md`: the upload flow, where the caption, cover and trial reel option are. The kit never stores passwords.
- **Manual:** the kit opens `final/` and puts the caption on the clipboard.
- Trial reels: `publish.instagram.trial: true|false`, set per workspace, overridable per reel.
- The steps that worked are saved to `profile.publish.notes`. Publish reads only from `final/` and uses the WS9 cover.

**Version:** x bump if bundled with WS1, else y.

## WS11: Brief only for a new style; fast runs

**Goal:** with a confirmed style, `/reel-kit:talking-head clip.mov` asks nothing before the A-cut.

- A style is **confirmed** after the user approves it once (a first reel or a reference review). The workspace's default style is used.
- **Confirmed style:** no brief. Platforms, captions, SFX level, music, thumbnail option and audio all come from the style and workspace. The CTA is fixed in the style (the same every reel). Title text and hook are proposed from the transcript and approved at Stop 2 with the storyboard.
- **No confirmed style:** the brief runs once (goal, audience, CTA, platforms, motion graphics or talking head only, B-roll, hooks, title style, caption position, SFX level, music, thumbnail option, optional reference link) and its answers are saved as a new style.
- **Stops are config:** `stops: ["acut", "storyboard", "render", "publish"]` in the workspace; remove any to skip it. A skipped stop still requires its checks to pass; a failed check stops the run there and asks.
- Default: all four. `fast` preset: `["storyboard", "render", "publish"]`. `unattended` preset: `[]`, the run goes from the clip to `final/` without asking, then hands off to publishing per `publish.unattended`.
- Stop 1, when shown: approve the cut, pick the take, hear the voice chain (WS5).
- Hooks: also offer hooks cut from the body when there is no hooks recording.

**Version:** y bump.

## WS12: Build fixes

- `picture` rebakes only when `scenes.json` changed (hash in `build.json`); no second-run failure.
- Remove the duplicate HyperFrames snapshot step, or snapshot only plates changed after Stop 2.
- Optional color/exposure match between takes from different clips (`signalstats` means), shown as a before/after at Stop 1.
- SRT of the final cut moves to WS15 (Captions stage).

**Version:** z bump.

## WS13: Shareable style packs

- `reelkit style export <name>` → `<name>.reelstyle.zip`; `reelkit style import <file>`.
- Contents: theme and fonts with licenses, DESIGN.md, layout, caption/title/plate templates, SFX role map and added sounds with sources, `sfx_level`, music, pacing, thumbnail style, audio preset (no keys), `manifest.json` (name, author, schema version, kit version, hashes).
- Never included: learnings, personal profile fields, publish settings, keys, projects.
- Files the user added (SFX, music, images): included when the license is CC0, Pixabay or Mixkit (source noted), or when the user confirms they own it or have the right to share it. The confirmation is recorded per file in `manifest.json` (`license: "owned"`, date).
- Fonts: included only with an OFL or Apache license, or when the user confirms their font license allows sharing; otherwise listed with a link.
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

## WS15: Captions stage (`reel-captions`)

**Goal:** captions are their own stage with their own settings, because creators want them very differently.

- Reads the A-cut words and `word_fixes`; writes `work/captions/captions.json` (groups, timing, style) and `final/<slug>.srt`. Build only renders it.
- Styles: `word-pop` and `one-word` (today), `line` (a phrase per line, 1 or 2 lines), `karaoke` (the phrase stays, the spoken word is highlighted), `none`.
- Settings in the style: `style`, `position` (WS8), `case` (as spoken, upper, lower), `max_words`, `max_lines`, `highlight` color, `font`, `stroke` or `box`, `delivery` (`burned`, `srt`, `both`; default `both`: burned in, plus the SRT), filler words shown or hidden.
- Preview: one strip of three frames per style on the user's footage, shown in the brief or at Stop 2.

**Checks:** WS4 render row (captions match the transcript); every group inside the safe zone; no group over `max_words`.
**Needs:** WS8 for position (fallback: today's fixed position).
**Version:** y bump (new skill).

---

## Order

| Phase | Workstreams | Why this order |
|---|---|---|
| 1 | WS1, WS3, WS12 | clean repo, works everywhere, known bugs gone |
| 2 | WS2, WS4 | folder contract and checks that every later stage reports into |
| 3 | WS5, WS6, WS8, WS15 | audio, SFX, layout and captions: the core quality of the reel |
| 4 | WS11, WS9, WS10 | brief, thumbnail, providers |
| 5 | WS7, WS13 | reference style and style packs build on 3 and 4 |
| 6 | WS14 | final docs pass (each WS also updates its own docs) |

Within a phase, the workstreams don't depend on each other and can run in parallel. WS1's removals and the WS2 workspace layout are breaking, so 2.0.0 ships at the end of phase 2 with both.

## Decided

- True-peak ceiling: -1.0 dBTP (WS5).
- Auphonic: free plan with an API key, settings sent inline (WS5).
- Workspaces are self-contained; a new one can copy an existing one (principle 7).
- No full render in CI; every script unit tested; CI not required to merge yet (WS3).
- Checks: 10 s per stage budget, final-file checks always run, AI review off by default (WS4).
- Safe zones: the maintainer's numbers (WS8).
- Publishing: schedulers or the user's browser; no platform API code (WS10).
- Same CTA every reel; stops are configurable down to none (WS11).
- Captions: all five styles; burned in plus SRT by default (WS15).
- Fonts in style packs need a license confirmation (WS13).
- 2.0.0 ships at the end of phase 2 (Order).
- The maintainer records the fixture clip (WS4).

## Open questions

Listed on the review page as Q25 to Q30.
