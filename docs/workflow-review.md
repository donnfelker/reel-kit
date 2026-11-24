# Workflow review (2026-11-24)

Notes from a full read of the skills, references and CLI, aimed at an open-source release where a reel can be fully produced from a raw clip.

## Current stages

| # | Stage | Skill | Stop |
|---|---|---|---|
| 0 | Setup: profile, learnings, last 5 projects | talking-head Stage 0 | first run |
| 0b | Design system: theme from a skill, file, URL or screenshots | reel-design-system | first run |
| 1 | Transcribe (word timestamps) | reel-acut | |
| 2 | A-cut: paragraphs, retakes, 0.6 s pauses, word diff, tail and join checks | reel-acut | |
| 3 | Framing report (never moves the subject) | reel-acut | |
| 4 | Dialogue level (-14 LUFS) | reel-acut, reel-audio | Stop 1 |
| 5 | Storyboard: title check, scenes.json, plates, templates, contact sheet | reel-storyboard (+ broll, cutout) | Stop 2 |
| 5b | Hooks (optional) | stages.md Stage 10 | Hook pick |
| 6 | Build: picture track, plates, title, captions, automatic SFX | reel-build | |
| 7 | Render, SFX check, optional SM7B, Instagram master, QA | reel-build, reel-audio | |
| 8 | Copy (caption, YouTube), template question | reel-publish 1 | Stop 3 |
| 9 | Publish (direct, scheduler, manual) | reel-publish 2 | Stop 4 |
| 10 | Record: projects.jsonl, DECISIONS.md, retro | reel-publish 3 | |

## Issues found

### Contact sheets and plates
1. `picture` runs in reel-broll before Stop 2 and again in reel-build step 1. `picture.bake` calls `fresh()`, so the second run dies on the existing `work/picture.mp4`. Rebake only when scenes changed (hash in `build.json`).
2. reel-build step 3 (HyperFrames snapshot) repeats the contact sheet. Keep one, or snapshot only plates changed after Stop 2.
3. SFX density: a whoosh on every plate in and out plus every B-roll cut, with B-roll every 2 to 3 s, gives a whoosh every 1.5 to 3 s against the kit's own target of about 1 per 4 s.
4. Layout zones overlap (cards y 1260 to 1600, bottom title y 1274, one-word captions y 1330). `validate` only warns about cards under an intro title. Add a zone-collision check.
5. Plate `type` and `category` have no mapping; templates keyed by category can collide.
6. Contradictions: decision rule 4 (0.1 s pad) vs the 0.6 s keep rule; caption words "≤ 3" vs "2 to 4"; TODO in layout.md; Remotion rules 22 and 23 are stale; S2/§5 codes point to a missing document.
7. Legacy `templates/simple`, `templates/full-example` (with CLAUDE.md files) and `templates/storyboard/build_sheet.py` should be removed before release.

### Workflow
- Stop 1 asks up to 11 questions, mostly creative ones, before a plan exists. Move them to a Brief stage; Stop 1 approves the cut and the take.
- Voice EQ is chosen at Stop 1 but first heard at Stop 3.
- Missing: music bed with ducking, cover/thumbnail export, SRT of the final cut, per-platform safe zones, color/exposure matching between takes, a first-3-seconds retention review.
- Hooks must be a separate recording; a hook from the body is never offered.

### Audio
- Audio is split across the A-cut loudnorm, SM7B at render, the master and the SFX check.
- The SM7B EQ and compressor run on the full mix, SFX included (`audio.master`).
- No noise reduction, de-reverb, gate or click removal.

### Open-source readiness
- README line 20 says the repo is private.
- macOS assumptions: mlx-whisper default, `ig_master.sh` is zsh, `open`/`pbcopy`, zsh loops.
- Postiz is the only uploader in code; HyperFrames pinned to 0.9.13.
- No tests beyond `validate.py`. Add a 10 s fixture clip and a CI render with golden numbers.

## Proposals

### Reference style (`reel-reference`)
Input a link; output `$STATE/styles/<name>/style.json`.
1. Fetch with yt-dlp; fall back to a file the user downloads (Instagram and TikTok often need cookies).
2. Analyze: cut cadence (scene detection), B-roll share, palette, caption position/grouping/case/highlight, title and hook treatment, punch-in rate, words per minute and pauses, music presence, SFX onset density and the sound types used, LUFS.
3. Map onto existing parts: theme, `reel.json` defaults, SFX density and palette, B-roll cadence, caption style. Match fonts to OFL lookalikes.
4. Review sheet: reference frames beside the same beats on the user's footage.
5. Take the style, never the assets. Extend reel-design-system step 3 rather than duplicate it.

### Audio DSP stage (after Stop 1, voice only)
| Step | local | auphonic |
|---|---|---|
| Clean | afftdn/arnndn, gate, de-click | noise and reverb reduction, filtering |
| Tone | EQ presets ("broadcast", not "SM7B"), de-ess | Auphonic filtering, or local EQ after |
| Level | compressor + fixed gain | Adaptive Leveler |
| Output | `work/voice.wav` | same, via API |

- Profile: `audio: {provider, preset}`, key in a `key_file`.
- No provider may change timing: disable Auphonic silence and filler cutting; fail on drift over one frame.
- Then mix voice, SFX and music stems (music ducked with `sidechaincompress`), then master per platform.
- Stop 1 gets a 10 s before/after clip.

### Sound effects as a first-class step
What exists today: a bundled set (w1, w2, w5, w6, w8, pop0 to pop4, typing), automatic placement in `$K build` (whoosh on plate in/out and B-roll cuts, w6 on swaps, rising pops on runs, typing under typed text), manual extras in `scenes.json` `sfx`, `sfxadd`/`sfxlist` for a user library with licenses, and `sfxcheck` for audibility after render.

Gaps:
- No SFX stage or review. Sounds are placed silently inside the build; the contact sheet and `storyboard.md` don't list them (`sheet.py` and `scenes.py` have no SFX code). The user first hears them at Stop 3.
- No SFX in the Brief or Stop 1 questions (none, subtle, full).
- Only transitions and UI sounds. No impacts, risers into a payoff, dings on checklist items, or ambience.
- No budget: density is printed, not enforced (see issue 3).
- SFX are processed by the voice EQ (SM7B on the full mix).
- Audibility is checked, but not "too loud" or masking of words.

Proposed:
1. **Brief:** an SFX level (none, subtle, full), or taken from the reference style.
2. **Storyboard:** an SFX plan in `scenes.json` (automatic events written out, not hidden), shown as a track on the contact sheet and listed in `storyboard.md` with time, name and reason. Approved at Stop 2.
3. **Library:** grow the bundled set by role (transition, pop, impact, riser, ding, typing, ambience) under CC0/Pixabay/Mixkit; map roles to names so a style or theme can swap sounds.
4. **Budget:** max events per N seconds in `build`, dropping exits first, then B-roll cut whooshes.
5. **Mix:** SFX on their own stem, never through the voice chain; check each event sits 10 dB over residue and stays under the voice by a set margin around words.
6. **Stop 3:** report the SFX count, density and any dropped by the budget.

### Thumbnail / cover
Today the only thumbnail handling is "title visible at frame 0". There is no cover export and no thumbnail style.

Proposed:
1. **Brief:** ask whether they want a thumbnail, and in what style: the saved default, frame 0 as is, or a reference (a link, a screenshot, or a channel whose thumbnails they like).
2. **Reference analysis** (shares `reel-reference` code): text size and word count, placement, font class, outline or card, face crop and expression, background treatment (blur, cutout, color), accent use, arrows or stickers. Saved as `$STATE/thumbnails/<name>/style.json`; offer to make it the default.
3. **Build:** pick 3 candidate frames (face open, eyes on camera, no blink, from the face track), compose each in the thumbnail style with the theme's fonts and colors, and render 1080x1920 (Instagram cover) plus 1280x720 (YouTube) when YouTube is a platform.
4. **Checks:** text inside the grid-crop safe area (Instagram profile grid shows the center 1080x1350), legible at 200 px wide, contrast at least 4.5:1.
5. **Stop 3:** show the candidates side by side; the user picks one. Publish attaches it as the cover where the method supports it.
6. Take the style from a reference, never its images or logos.

### SFX levels and processing order
- Measured bundled levels: w1 about -30.5 LUFS, w6 about -32, pop about -34, typing about -37.5 (short-file estimates). Against a -14 LUFS voice that is 16 to 23 dB under, already near the "subtle" range a third-party Ali Abdaal-style pack quotes (-22 to -26 dB, unverified; no level found from Ali Abdaal himself).
- Order: voice processing (clean, EQ, compression) on the voice stem first, then add SFX and music relative to the voice, then master the whole mix with one fixed gain and the true-peak limiter. The master never raises SFX to voice loudness; the SM7B compressor on the full mix does squash them today.
- Add `sfx_level` to the profile and style: subtle (about 22 dB under the voice), standard (about 16), punchy (about 10). `sfxcheck` also checks each event stays under the voice by that margin.

### Shareable style packs
reel-design-system has a manual export today (copy themes, fonts and design-system into a folder, swap absolute paths). Make it one file.

- `reelkit style export <name>` writes `<name>.reelstyle.zip`; `reelkit style import <file>` installs it into `$STATE` and offers to make it the default.
- Contents, with a `manifest.json` (style name, author, schema version, kit version, file hashes):
  - theme JSON and font files with their licenses
  - DESIGN.md and reference notes (not the reference media)
  - caption, title and plate templates
  - SFX role map plus any added SFX with `SOURCES.md`
  - SFX level, B-roll cadence and pacing defaults
  - thumbnail style
  - audio DSP preset (no keys)
- Never in the pack: `learnings.md`, personal profile fields, publish settings, key files, projects.
- Paths are relative inside the pack and rewritten to `$STATE` on import.
- Export refuses a font or SFX whose license doesn't allow redistribution, and lists it as "get this yourself" with a link instead.
- Import checks the schema version: same major version installs; an older pack is upgraded; a newer one asks the user to update the plugin. Import never overwrites a style with the same name (it saves `<name>-2`).
- Check: after import, `reelkit themepreview <name>` matches the exporter's preview (hashes in the manifest match).

### Suggested order
Setup → Brief (+ reference style, SFX level, thumbnail style) → Transcribe/A-cut → Stop 1 (cut only) → Audio DSP → Storyboard (+ SFX plan) → Stop 2 → Build (SFX budget, music) → Render, mix, master per platform, thumbnail candidates, SRT → Stop 3 (pick thumbnail) → Publish → Record.
