# Changelog

## 2.9.2 (2026-12-22)

- `reelkit render --picture` checks that the picture still matches the build. Each picture render now has a `picture_<ts>.json` beside it with the hash of every file it was drawn from. A changed title, caption, plate, font or video stops the command and is named. A new SFX level, music or voice still reuses the picture. Renders made before this version have no such file: render once without `--picture`.
- The voice is AAC-compressed once, in the master. `reelkit acut` writes the A-cut audio as 48 kHz PCM beside each MP4 (`acut.wav`, `acut-norm.wav`), from the same cut, and `reelkit voice` reads it. Older A-cuts still work from the MP4, with a note.
- Fixed: leveling the A-cut cut up to 0.1 s off the end of its audio.
- JSON Schemas for `reel.json`, `acut.keep.json`, `scenes.json`, `build.json` and `picture_<ts>.json` in `skills/reel-kit/schemas/`.

## 2.9.0 (2026-12-15)

- New skill `reel-motion-library`: use your own motion graphics in every reel, or make a set. It copies 3 or 4 graphics from a video you like and plays each copy beside the original, then helps you change them into your own style (or keeps the exact look), offers 30 font pairings plus colors and backgrounds on your own graphics, builds 50 graphics with 5 subagents in parallel, and saves them under a name you choose.
- A library is a folder in the workspace (`motion/<name>/`): two files per graphic, one that draws it and one that says when to use it. With one in use, `reelkit motion list` and the storyboard pick from it by what is said. The ready-made set stays for everyone else, and older reels and templates still draw.
- New commands: `reelkit motion new`, `frames`, `compare`, `check`, `page`, `save`, `use`. `check` runs every graphic in Chrome and exits 1 on one that draws differently when the video jumps to a time, leaves its area or breaks a data rule.
- Style key `motion_library`. talking-head asks once per style where the motion graphics come from, in place of the offer to build templates. `reelkit state` lists the libraries.
- Motion graphics can use phones, laptops and app screens made with HTML, their own way of leaving, and a background (`background` on the plate). Themes can carry extra colors.
- `reelkit style export` leaves a motion graphics library out of the pack and says how to send it.

## 2.8.1 (2026-12-08)

- README: how to add reel-kit in the Claude desktop app through a plugin marketplace, next to the terminal steps.

## 2.8.0 (2026-12-07)

- New plate type `motion`: 30 ready-made motion graphics that take the reel's own words and numbers and draw in the user's theme. Charts (bars, a bar race, lines, donut, ring, funnel, gauge, streak and more), bullets and lists, numbers, steps and flows, comparisons and a quote. Each part lands on a spoken word, the graphic moves clear of the title and captions by itself, and the contact sheet frame is the rendered frame.
- `reelkit motion list`, `motion show <graphic>` and `motion gallery`: every graphic has a name, when to use it, phrases to listen for and when not to. `skills/reel-kit/references/motion.md` maps what the speaker is doing to a graphic, and reel-storyboard picks from it after saved templates.
- `reelkit validate` stops on data a graphic can't show honestly (a funnel that grows, progress past its goal, a highlighted phrase that isn't in the quote) and warns on labels that are too long or no blur scene underneath.
- New plate category `chart`. The usual type for `progress`, `comparison` and `process` is now `motion`; `board` is for custom pictures. A motion plate saves as a template like any other: the look is kept, the data comes from each reel.
- New README: what reel-kit does in plain words, with moving examples (`docs/readme/`), all 30 built-in motion graphics listed, and the technical detail in a Reference section.

## 2.7.0 (2026-12-07)

- New skill `reel-templates`: build the motion graphics library up front. Drafts 2 or 3 templates per category in the user's theme (in parallel with subagents), `reelkit template gallery --drafts <folder>` draws every saved template and draft over the reel's own frame (`review/template-gallery.png`, `review/templates/gallery.html` with a Keep box per draft), and `reelkit template add <draft.json>` saves the picks. `reelkit template coverage` counts templates per category. talking-head offers it once on an early reel.
- `reelkit themeexplore <options.json>`: a page that switches palettes, font pairings, card styles and caption case live on the user's own frame, with a contrast warning per palette; `--pick "<line>" --name <theme>` writes the chosen theme and copies its fonts. reel-design-system step 3 now builds a look this way instead of from 2 or 3 fixed directions.
- Theme key `card`: `lifted` (default, unchanged), `flat`, `outline` or `accent-line`. Themes without the key render as before.
- `reelkit timings`: every stage command appends its seconds to `work/timings.jsonl`; the report gives seconds per stage, the slowest stage and the total against the reel's length. Stop 3 shows it.
- Style key `cut_cues`: spoken phrases that end a bad take ("scratch that", "let me start over"). `reelkit paragraphs` drops a paragraph that ends with one and flags one that has it earlier; `--cues` overrides for one run.
- Style keys `opener` and `opener_within`, and a new `verify storyboard` row: the picture changes inside the first 3 s. With `opener` set to a template name the first plate must use it (a miss fails); without it the row is advice and never blocks.

## 2.6.7 (2026-11-30)

- Fix: acut silence mode split a pause at the start of a segment like one mid-segment, leaving a 0.3 s stub of silence and then a jump to the first word (a visible jump on frame 1). A pause at a segment's start or end is now trimmed off instead.

## 2.6.6 (2026-11-30)

- Fix: acut: always trim the leveled audio under the video. loudnorm could pad it past the video even when the source audio was shorter, and the build stopped with "audio still longer than video".

## 2.6.5 (2026-11-30)

- `reelkit graphics`: `review/graphics/graphics.html` now has a "Save as a template" checkbox and a name box on each new graphic, and a "Copy my picks" button that copies a `save templates: ...` line to paste back. reel-build step 7 asks the user to pick there instead of in a chat question.

## 2.6.4 (2026-11-30)

- Fix: board `box` items were a fixed 520 px, so longer text (`/travel-planner`) ran past the dashed border. The box now grows to fit, from 520 to 860 px.

## 2.6.3 (2026-11-30)

- Fix: `verify master` failed the SFX margin row when a typing sound started 0.3 s after a whoosh: the loudness window measured both. Sounds that overlap another sound's window are now listed as "overlapping, not judged" instead of failing.

## 2.6.2 (2026-11-30)

- `reelkit validate` fails a blur scene that has nothing on screen for more than 0.5 s (a blurred frame with no plate reads as broken). Start the blur on the first item, or bring an item in sooner.

## 2.6.1 (2026-11-30)

- Fix: `verify acut` failed the longest-kept-pause row on clips with soft word endings. Silence detection counts the quiet end and start of the words either side, so a pause the cut kept at 0.6 s measures up to 0.7 s. The row now passes from keep -0.05 to keep +0.1.

## 2.6.0 (2026-11-29)

- New command `reelkit graphics [--only ids]`: `review/graphics.png` shows every plate on its own over its own frame (no captions or other plates), motion plates as a strip from entrance through each step to exit.
- reel-build and talking-head: never ask to save a graphic or motion plate as a template before the user has seen it alone in `review/graphics.png`.

## 2.5.3 (2026-11-27)

- Fix: masters could end with audio past the last frame (AAC pads its last packet, and `-shortest` then cut the video too). The master now ends the audio 60 ms before the video with a short fade, and keeps every video frame.
- Board `word` items take `"color"` (accent, ink, paper or a CSS color), for a CTA word that has to read on a light wall.

## 2.5.2 (2026-11-27)

- Cutout windows take `"fade": "bottom"`: an edge the source frame cut straight fades out instead of ending in a hard line.

## 2.5.1 (2026-11-27)

- `window` plates have no border, and cutouts no white sticker edge: a rounded card or a cutout with a soft shadow only.

## 2.5.0 (2026-11-27)

- New command `reelkit termshot <lines.txt> --out <png>`: a terminal window PNG from a text file (prompt, red, green, dim and accent lines), for B-roll windows when there's no real screenshot.
- reel-broll: real screenshots beat stock; mock missing ones with `termshot`, with made-up values only; blur private details in real ones.

## 2.4.2 (2026-11-27)

- Board items: `word` (big white text, no box, `size` px) for reference-style titles and CTA words; `"enter": "none"` shows an item from its first frame (a title on frame 0).
- Board lines get a dark shadow so they read on light backgrounds.

## 2.4.1 (2026-11-27)

- `window` plates take `"frame": "cutout"`: a transparent PNG with no box, a white sticker edge, a soft shadow and a slow push. Cut a person out of a still with `npx hyperframes remove-background still.jpg -o still.png` (people only; objects come out empty).
- Fix: images on the contact sheet (phone, split and window plates) were looked up at `work/raw/...` since the 2.0 layout and drew empty; the sheet now uses the file itself.

## 2.4.0 (2026-11-27)

- New plate `window`: a clip or image in a tilted card over the A-roll (pop, slide or cut in), for B-roll that keeps the speaker on screen. The build cuts each clip to its own 30 fps, `-g 30` file; the contact sheet shows the real frame.
- Boards take `"canvas": "top"` and `canvas_h`: a paper panel over the top of the frame for a step-by-step explainer with the speaker below.

## 2.3.11 (2026-11-27)

- reel-reference: a required visual timeline. `reelkit reference` writes `timeline.json` (one row per shot, its words and frames); Claude fills in what fills the frame and every layer over it (window B-roll, screenshots, memes, diagrams, titles) with placement and enter/exit moves. `reelkit reference --flow <ref> --style <name>` checks it and saves `flow.json` (rows, the mix per kind, the opening) to the style; `flow.md` describes the flow in plain words.
- reel-storyboard: a style with a flow is followed beat for beat, matching its kinds, placements and shares; a kind at 0% is not used.
- reel-storyboard: the style's `pacing` (from reel-reference) sets the cut rate and B-roll share; the stop reports achieved against target. Missing B-roll is sourced, not replaced with plates.
- reel-broll: a Finding footage section (Mixkit Free License clips only, Pexels and Pixabay with a key, `raw/broll/SOURCES.json`).

## 2.3.10 (2026-11-27)

- Safe zone: one loose zone instead of the union of every platform's UI. Instagram by default: top 150 (notch), bottom 320 (username and first caption line), 60 px each side. Captions now sit at y 1472 to 1584, the title can start at y 150 and the column is x 60 to 1020. `"safe_zone"` picks another platform profile; `"platforms"` no longer changes the zone.
- The contact sheet no longer draws soft lines, the right rail or the grid crop. The grid crop is checked on the cover only (reel-thumbnail).

## 2.3.9 (2026-11-27)

- reel-reference: new `references/fetch-fallbacks.md`, a ladder for when yt-dlp can't get a reference reel even with browser cookies (Open Graph video, a no-key X mirror, the user's logged-in browser, ScrapeCreators or Apify with a key and the user's yes, Wayback, then the user saves the file). Adapted from the MIT-licensed `social-fetch` skill in makerskills.

## 2.3.8 (2026-11-27)

- Fix: the Auphonic free plan puts a 6.4 s jingle before the voice. `reelkit voice` used to keep it and cut the last 6.4 s of the voice; it now finds the voice in Auphonic's file and keeps only that.
- `verify audio`: new row, voice in sync with the A-cut (0 ± 0.05 s, searched up to 10 s either way).
- Fix: titles are at most 800 px wide, so a centered title stays inside the column (x 80 to 940) instead of reaching x 970.

## 2.3.7 (2026-11-27)

- Captions: `word_fixes` keys with a space join words (`{"tail scale": "Tailscale"}`).
- Fix: `captions --preview` draws the reel's chosen style with its own settings (frame, words, lines); the other styles still show their defaults.

## 2.3.6 (2026-11-27)

- Fix: API keys are also read from `~/.config/reel-kit/.env` when the profile still lives in the old `~/.config/talking-head-reel` folder.

## 2.3.5 (2026-11-27)

- Fix: `verify acut` measured kept pauses on the normalized A-cut, so a quiet clip (raised 15 dB or more) showed no pauses and failed. It now measures `acut.mp4` before loudnorm.
- Fix: the A-cut word diff only counts a missing word when it sits within 0.3 s of a join; words heard differently mid-phrase are listed as `respelled` and don't fail the check.
- Fix: the platform name `facebook_page` (older profiles) maps to `facebook-reels`.

## 2.3.4 (2026-11-27)

- reel-reference: asks what to name the style (with 2 or 3 suggestions) instead of picking a name itself. The measurement files keep a working name.

## 2.3.3 (2026-11-27)

- reel-reference: the approval question explains what a style is and offers plain options (Save it, Save and use for every reel, Change something first, Throw it away). `reelkit reference` now says a sign-in is needed when Instagram returns an empty media response, instead of blaming an old yt-dlp.

## 2.3.2 (2026-11-27)

- Fix: `reelkit voice --provider auphonic` failed on the download (HTTP 400 from storage) because the API key header followed the redirect. Tested end to end against the live API.

## 2.3.1 (2026-11-25)

- Docs: README rewritten (install per OS, workspaces, folder layout, stages, stops, providers, style packs, troubleshooting), plus new `docs/configuration.md`, `audio.md`, `stages.md` and `contributing.md`. Stale lines fixed in the talking-head, reel-captions and reel-kit skills. reel-publish writes a TikTok caption when TikTok is a platform.

## 2.3.0 (2026-11-25)

- New `reel-reference` skill and `reelkit reference <url|file>`: measures a reel's cuts, shot looks, motion, colors, loudness and speech pace, samples frames into a reference sheet, and maps it onto a named style (new `pacing` key). `--compare` shows it beside your footage. yt-dlp is an optional `doctor` item.
- Style packs: `reelkit style export <name>` writes `<name>.reelstyle.zip` (style, theme, licensed fonts, DESIGN.md, templates, SFX with sources, thumbnail style, voice preset, music, a manifest with sha256s). `reelkit style import <file> [--as name]` installs it without overwriting, refuses unsafe or changed packs, and checks the themepreview hash.

## 2.2.0 (2026-11-25)

- Named styles (`$STATE/styles/<name>/style.json`, `reelkit style list|show|new|confirm|default`). The brief runs once per new style; a confirmed style asks nothing before the A-cut. Every stage reads style keys as bundled < profile < style < reel.json.
- `stops` in the workspace profile (`reelkit stops --set fast|unattended|default`). Hooks can be cut from the body. Runs end as `final`.
- New `reel-thumbnail` skill and `reelkit thumbnail candidates|make`: 3 candidate frames, a 1080x1920 cover and a 1280x720 YouTube thumbnail with title text in the theme or a saved reference style, the `thumbnail` style option (`frame`, `reference:<name>`, `none`), and `reelkit verify thumbnail`.

## 2.1.0 (2026-11-25)

- Audio is a DSP stage: `reelkit voice` (local, Auphonic or none; `natural` and `broadcast` presets, `sm7b` kept as an alias; Stop 1 before/after preview). SFX and music stems placed against the voice, a plain summed mix, per-platform masters at -14 LUFS and -1.0 dBTP, a two-sided SFX check. Keys come from the environment, then the workspace `.reel-kit/.env`.
- SFX library by role with per-sound trims (`library.json`), automatic events written into `scenes.json` and approved in the storyboard, a budget of 3 per 10 s.
- Layout and safe zones: platform profiles (Instagram, Facebook, TikTok, YouTube Shorts, Stories), `layout` in the style, a zone and overlap check in `validate` and `verify storyboard`, a zone overlay and legend on the contact sheet and frame grids (`--no-zones` hides it).
- New `reel-captions` skill and `reelkit captions`: word-pop, one-word, line and karaoke styles from `captions.json`, burned in plus SRT by default, preview strips, `reelkit verify captions`.
- `reel.json` stores the folder version as `folder_layout` (it was `layout`, which clashed with layout settings).

## 2.0.0 (2026-11-25)

Breaking: legacy templates removed, uploading removed, new folder layout and workspaces.

- `reelkit verify <stage>`: checks that gate every stop, saved to `review/checks-<stage>.json`, with `checks` levels full, essential and off. Fixed black last-frame detection.
- Video folder layout: `raw/`, `work/`, `review/`, `final/` with `versions/`, every path in `core.paths()`. New commands `reelkit new`, `reelkit deliver`, `reelkit workspace init/list` and `reelkit migrate` (old video folders and the `$REEL_KIT_HOME` profile). The state folder is the nearest workspace `.reel-kit/`.
- Removed uploading: `reelkit upload`, Postiz, scheduler and direct posting, and the Stop 4 publish questions. reel-publish writes and lints the copy, hands over the MP4 and copy from `final/`, and records the project.
- Removed the old hand-built templates (`simple`, `full-example`, `acut`, `storyboard/build_sheet.py`, `captions_head.html`), `build_keep.py`, stale Remotion rules and source codes. One silence rule (pauses over 0.6 s become 0.6 s) and one `caption_words` setting. Neutral example copy, a plate category-to-type table, more private terms.
- Cross-platform: `reelkit doctor` (one JSON report with install commands), `reelkit clip` and `reelkit reveal`, Chrome found on Windows and Linux, Whisper order mlx-whisper, then faster-whisper, then openai-whisper. `ig_master.sh` replaced by `reelkit master`.
- `picture` no longer fails on a second run and rebakes only when scenes, band or sources changed (hash in `work/picture.json` and `build.json`). The duplicate HyperFrames snapshot step is gone. New `reelkit colormatch` matches exposure and color between clips, with a before/after image in `review/`.

## 1.2.2 (2026-11-20)

- Never move or resize the subject without the user's approval: no reframe, zoom, crop, punch-in or band shift unless they said yes in this run. Framing is a report-only check at the A-cut; a new Framing question at Stop 1 asks before moving anything, and a title over the head is the default when the top slot fails.
- Band shift fill: the top of the room is stretched down in one piece instead of a pasted, blurred strip that broke lines at the seam.
- `reelkit picture` no longer drops the last frames (`-shortest` removed).

## 1.2.1 (2026-11-14)

- Stops ask every decision with AskUserQuestion: one decision per question, plain-language context, a description on every option (`talking-head/references/questions.md`). No more bare "Full or Simple?"; despeck, hooks and the CTA each get their own question, and options that don't apply get their own report line with the reason.

## 1.2.0 (2026-11-14)

- Title styles: `none`, `pinned`, or a large `intro` title for the first 3 to 5 s with an exit and a whoosh; captions wait for it; `titlecheck` sizes the card from reel.json and adds a chest slot.
- Plate templates: `reelkit template save/list/show/categories`; the storyboard classifies and reuses them, Stop 3 offers to save new ones.
- No-skip checklist and a saved-state table in talking-head; stage skills write resume status.
- Whisper fallback to openai-whisper off Apple Silicon.
- Fixed: `reelkit qa` crashed (read the wrong argument).

## 1.0.0 (2026-11-14)

First release as a plugin.

- `talking-head` (was `talking-head-reel`) and the stage skills `reel-acut`, `reel-storyboard`, `reel-build`, `reel-broll`, `reel-cutout`, `reel-audio`, `reel-publish` and the `reel-kit` library, moved from personal skills into one plugin.
- New `reel-design-system`: use an existing design system (skill, brand guide, site) or build one from screenshots, preview it on the creator's footage, save it once, export or import it for a team.
- State folder is now `$REEL_KIT_HOME` (default `~/.config/reel-kit`); `~/.config/talking-head-reel` is still read when it's the only one.
- New CLI commands: `themepreview`, `sfxadd`, `sfxlist`, `state`.
- SFX lookup: profile `sfx_dir`, then `$REEL_KIT_HOME/sfx`, then the bundled set. Free-library sources and licenses documented.
- Copy lint reads the creator's `writing_rules` from the profile instead of a hard-coded list.
- Chrome is found on macOS or Linux, or set with `CHROME`.
- Removed every creator-specific name, color and font from skills and templates; `scripts/validate.py` blocks them from coming back.
