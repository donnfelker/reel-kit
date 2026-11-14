# Stage details

The reference for each stage of talking-head. The focused reel skills (reel-acut, reel-storyboard, reel-build, reel-publish) are the current source where they overlap; this file holds the reasons, the hooks and variants stages (10 and 11) and the copy rules (13).

### Stage 1: Transcribe
```sh
mlx_whisper raw/<clip>.mov --model mlx-community/whisper-large-v3-turbo --word-timestamps True --output-dir transcripts --output-format all --language en
```
(Not on Apple Silicon: `whisper` or `faster-whisper` with word timestamps, same outputs.)
```sh
python3 $SKILL/scripts/transcript.py transcripts/<clip>.json
```
(Or both steps at once: `reelkit transcribe raw/<clip>.mov`.)
This writes two files next to the Whisper JSON:
- `<clip>.words.json`: word-level, for the agent. Each word has `i`, `w`, `start`, `end`, `gap` (silence before it), `seg` and `p` (confidence). `pauses` lists every gap of 0.6 s or more. Read this file for timing; don't parse Whisper's nested segments.
- `<clip>.transcript.md`: readable transcript, one line per segment with `[m:ss]`, pauses of 0.6 s or more marked inline as `(1.2 s)`, low-confidence words marked `word?`. Read it to find paragraphs and retakes, and give it to the user.

Run the same script on every re-transcribe (the A-cut in Stage 4, snippets). It also merges Whisper's split numbers ("2" ",300" to "2,300").
**Check:** words have timestamps; both files exist.

### Stage 2: A-cut
1. `ffmpeg -i raw/<clip>.mov -af silencedetect=n=-40dB:d=0.6 -f null -`, parsed with python into `work/silences.json` (`[[start, end], ...]`).
2. Write `work/keep_config.json`: `{"duration": <raw s>, "takes": [[start, end], ...], "protect": [], "head": null}` and run `python3 $SKILL/scripts/build_keep.py` from `work/`. It cuts every silence of 0.6 s or more, keeps 0.1 s each side, and writes `keep.json` plus `acut_filter.txt` with a **12 ms audio fade at every cut**. Examples: `$SKILL/templates/acut/`.
3. Render: `ffmpeg -i raw/<clip>.mov -/filter_complex work/acut_filter.txt -map "[v]" -map "[a]" -c:v libx264 -crf 18 -g 30 -c:a aac -b:a 192k work/acut.mp4` (newer ffmpeg: `-/filter_complex <file>`, not `-filter_complex_script`).
4. **Retakes.** Read the transcript for repeated sections and long gaps (several seconds of silence usually mark a reset). Keep only the last full take of each section; drop false starts and stalled tries. When the closing lines are said twice, keep the last take. List every dropped range (raw times + first words) in your report.
5. **Tail check.** Look at the last 1 s of the A-cut. A noise blip after the last word survives silence detection as "speech" (reaching for the camera). End the last take 0.1 to 0.3 s after the last word.
6. **Word check.** Re-transcribe the A-cut and diff its words against the raw transcript for the kept ranges (`difflib.SequenceMatcher` on lowercased words). A missing word means a silence cut swallowed a quiet word: add that silence's start to `protect` (don't widen the pad globally) and rebuild.
7. **A word inside a detected silence** isn't always swallowed: Whisper's start times drift. Measure RMS in 0.1 s steps across that silence (`astats`). Under about -60 dB is true silence and the word is intact.
8. Whisper can hallucinate words in a long gap. Re-transcribe a short snippet around a suspicious boundary before trusting it.

Filler words ("um", "like") are not cut automatically. Ask before cutting them.

**Check:** no pause ≥ 0.6 s left (shorter pauses are pacing and stay); no clicks at cuts; the word diff is clean.

**Checkpoint (stop, after Stages 3 and 4 so they watch the normalized file):** give the A-cut path, its length, the cut retakes, and the workflow options with their defaults. Ask about length, hooks, and any on-screen text you need (like a prompt they say "copy this" about). Wait for an OK before Stage 5.

### Stage 3: Reframe and encode
- Look at a still. If plates (cards y 1260+) would hit the chin, reframe up, e.g. `scale=1199:2131,crop=1080:1920:60:211` (11% zoom, moved up), so the face sits at y 350 to 1100. Template: `$SKILL/templates/acut/acut_reframe.txt`.
- If the face is already high, skip the reframe.
- Don't lower the plates instead: lower plates run into the Instagram UI.
```sh
-c:v libx264 -crf 17 -g 30 -r 30 -pix_fmt yuv420p
```
**Check:** stills at a few times show the face in y 350 to 1100.

To place anything timed on the raw clip: `R(t) = M(rawStart + t) - newStart`, where `M` maps raw time to A-cut time via the keep list.

### Stage 4: Dialogue loudness
```sh
ffmpeg -i work/acut.mp4 -c:v copy -af "loudnorm=I=-14:TP=-1.5:LRA=11" -ar 48000 -c:a aac -b:a 192k work/acut-norm.mp4
```
**Check:** measure and record the value. Stage 10 matches the hooks to it. Check stream lengths (audio longer than video leaves a black last frame) and trim if needed. Retakes from other clips: match levels per `references/audio.md` section 2. Then re-transcribe `acut-norm.mp4` to `transcripts/acut.json` (captions and the storyboard use it) and run `transcript.py` on it for `acut.words.json` and `acut.transcript.md`.

### Stage 5: Storyboard and contact sheet
Do this after the A-cut is approved and before any HyperFrames build.
1. `python3 $SKILL/scripts/apply_theme.py <profile theme> storyboard project` (writes `theme.css` and copies the fonts into both).
2. **Simple preset:** write `reel.json`, copy `$SKILL/templates/storyboard/build_sheet.py` into `storyboard/` and run it. It mocks 10 frames (still, title card, caption pill) with the y 220 safe line drawn, and writes `contact-sheet.png`.
   **Full preset:** plan one scene per beat of the A-cut transcript (start and end, the voiceover line, the plate content, the word each animation lands on, the SFX for every in and out, whether captions show), grab a still per scene at the moment the plate is fullest, mock each frame at 1080x1920 in HTML using the same classes as the build and `theme.css`, and write `storyboard.html` (one row per scene, open questions at the top) plus `contact-sheet.png` via headless Chrome:
   ```sh
   "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome" --headless=new --disable-gpu --hide-scrollbars --virtual-time-budget=3000 --screenshot="$PWD/contact-sheet.png" --window-size=1790,1140 "file://$PWD/contact.html"
   ```
   Keep the scene list in one data structure so Stage 6 reuses the same times and copy.
3. Use the saved design system (`design_system.skill` or `design_system.path`), if any, for the plate look.
4. **Visual options** the user chose (grade, despeck) go on the contact sheet from their real output files.
5. **Title placement check** (any reel with title text: pinned card, title plate, hook card). Run it before mocking the title:
   ```sh
   python3 -m venv work/.venv && work/.venv/bin/pip install "opencv-python-headless<5" numpy
   work/.venv/bin/python $SKILL/scripts/title_safe_check.py work/acut-norm.mp4 --title-h <card px> --one-line-h <one-line card px>
   ```
   It samples every 0.5 s, finds the face (OpenCV 4.x Haar cascade; OpenCV 5 dropped it, so pin `<5`), estimates the head top as face top minus 0.32 face heights, and tests the slots in order:
   1. **Top:** card top at y 220, card bottom at least 16 px above the highest head top in any frame.
   2. **Top, one line:** the same, with the title on one line at a smaller size.
   3. **Bottom:** card 40 px under the caption band (y 1274 with captions at 1122 to 1234), and above y 1600. Only free in the Simple preset or in gaps between cards.
   Use the first slot that passes and set `title_y` in `reel.json`. If it isn't the top, **tell the user and recommend the slot** with the numbers (example: head top reached y 146 when the creator leaned in, so both top slots failed and bottom was recommended). If nothing passes, shrink the title or ask about reframing. Spot-check the frame the script reports as `worst_at_s`.
6. Look at the contact sheet yourself before sending it: text overflow, plates on the chin, anything past x 940, anything above y 220.
7. `open` the files for the user.

**Checkpoint (stop):** the user approves the storyboard, answers the open questions, and supplies any text. No build or render before that.

### Stage 6: Build (HyperFrames)
1. **Simple:** copy `$SKILL/templates/simple/*` into `project/`, `$SKILL/templates/captions_head.html` into `project/src/`, the A-cut (or `acut-clean.mp4`) into `project/assets/`, set the name in `package.json`, then `python3 build.py`.
2. **Full:** copy `$SKILL/templates/full-example/` into `project/` (plus `captions_head.html` into `src/`, and `$SKILL/assets/sfx/*.wav` into `project/assets/sfx/m15/`). It's a worked example from a 164 s reel: keep the helpers (`T()`, `IN/OUT/POP/TYPE`, `scene()`, `clipify()`, the caption grouping) and replace `DUR`, the word fixes and the scenes with the approved storyboard. Each source in `src/` gets `/*COMMON*/` replaced with `theme.css` + `src/common.css`.
3. Place everything in the zones in `references/layout.md`, inside the x 80 to 940 column.

**Check:** `npx hyperframes check --json` has no errors; snapshot the moments you built and look.

### Stage 7: Sound design (Full preset)
1. Bundled SFX in `$SKILL/assets/sfx/` are peak-normalized to -15.7 dBFS (w1, w2, w5, w6, w8, pop0 to pop4, typing). Play at `data-volume="1"`. Adding more: `references/sfx.md`.
2. Place:
   - a whoosh on **every** plate enter and **every** exit, starting slightly before the motion; for a `power2.in` exit, near the end of the exit. A card that leaves just before the next one enters still gets its own exit whoosh. A tag and a card that enter within ~0.2 s share one whoosh.
   - w6 on mid-card swaps (a headline landing inside a card already up, a pulse on a diagram node).
   - density: about 1 whoosh per 4 s. Far fewer feels flat.
   - one pop per item in a run, each a semitone higher (pop0 to pop4).
   - typing while text types out.

**Check:** every plate in/out has a whoosh in `index.html`. Prove they're audible: subtract the voice **from the raw `mix_*.mp4`** (a limited file won't cancel) and measure RMS at each whoosh time (well above the level 0.5 s before). Onset detection alone doesn't work; speech onsets are too dense. Expected levels: `references/audio.md` section 5.
```sh
ffmpeg -i renders/mix_$TS.mp4 -i assets/acut-norm.mp4 -filter_complex "[0:a]aformat=sample_rates=48000:channel_layouts=mono[a];[1:a]aformat=sample_rates=48000:channel_layouts=mono,volume=-1[b];[a][b]amix=inputs=2:normalize=0[d]" -map "[d]" -ac 1 sfx_only.wav
```

### Stage 8: Captions
1. Use `transcripts/acut.json` (Whisper on the A-cut, never the raw clip).
2. Groups of up to 3 words, break on punctuation or a 0.35 s gap (built into both templates). `keys` in `reel.json` stay accent for the whole group.
3. Active word turns accent and scales to **1.06**, words **24 px** apart. Bigger or tighter collapses the spacing.
4. Band at y 1122 to 1234 (standard), or top 1450 dark pill (cutout).
5. Fix Whisper's known splits before grouping ("end-to-end" and "agents.md" come in pieces; product names get misheard, e.g. "Claude" as "Cloud").

### Stage 9: Base render and Instagram master
```sh
TS=$(date +%Y-%m-%d_%H-%M-%S)
npx hyperframes check --json
npx hyperframes render --format mp4 -o renders/mix_$TS.mp4 --quiet
$SKILL/scripts/ig_master.sh renders/mix_$TS.mp4 renders/<slug>_<theme>_ig-master_$TS
```
Use the pinned version from the profile (`npx --yes hyperframes@<version>`). The master is a 35 Hz high-pass, a fixed gain to -14.5 LUFS, and a look-ahead limiter at 4x oversampling (true-peak safe). It writes a 24-bit WAV and an MP4 with 320k AAC. Details and the reasons: `references/audio.md` section 3. **Check:** on the encoded MP4, -14 to -15 LUFS, true peak ≤ -1.5 dBTP, LRA reported (5 to 8 is the target; spoken word near 4.5 to 5 is fine). Look at a frame grid of the final file.

### Stage 10: Hooks (optional)
Hooks are always a separate recording. Clipping them from the body doesn't work.
1. Transcribe the hooks file. Find gaps with `silencedetect=n=-40dB:d=0.4`.
2. Cut each hook from 0.12 s before speech to 0.15 s after, with short edge fades (about 30 ms in, 40 ms out).
3. Join all hooks into `project/assets/hooks-norm.mp4`, `-g 30`. Fixed gain + the limiter (`references/audio.md` section 2) to match the A-cut's measured loudness from Stage 4.
4. Rank them and give the user a pick. **Checkpoint:** user picks.
5. Write each hook into `reel-variants/spec/reel-data.json`: `n`, `src` (`assets/hooks-norm.mp4`), `clipStart`, `clipEnd`, `spoken`, `card`, `em`. Keep replaced hooks under `oldHooks`. HTML-unescape all text.

### Stage 11: Variants (optional)
Tools in `$SKILL/scripts/variants/`, run from the video folder (or set `REEL_ROOT`). They expect `project/` (the base build) and `reel-variants/`.

**Cold open (all hook variants):**
- Hook clip plays first, hook card on top, **fully visible from frame 0** (thumbnail), passing the title placement check.
- One accent word in the card (`em`).
- 0.18 s accent wipe covering the **last** 0.18 s of the clip; the body cuts in underneath.
- Shift the body by H = clip length (not clip + wipe), or you get a black gap.
- Remove the body's first whoosh; add w8 on card enter and w1 on the wipe.

**New variant from the base:** `python3 $SKILL/scripts/variants/make_hf_variant.py <hookN> <dest>`, then restyle and rebuild.
**Swap a hook in a styled variant:** `python3 $SKILL/scripts/variants/rehook_hf.py <n> <variant dir>`. Not `make_hf_variant.py`, which overwrites styling.

**Cutout:**
1. **Checkpoint:** a contact sheet of the look, approved.
2. Remove backgrounds (slow, run once per source, start early) and re-encode with keyframes every 30 frames:
   ```sh
   npx hyperframes remove-background assets/acut-norm.mp4 -o acut-cutout.webm --quality balanced
   ffmpeg -c:v libvpx-vp9 -i acut-cutout.webm -c:v libvpx-vp9 -pix_fmt yuva420p -g 30 -crf 28 -b:v 0 -auto-alt-ref 0 -row-mt 1 acut-cutout-g30.webm
   ```
   Same for `hooks-norm.mp4` → `hooks-cutout-g30.webm`.
3. Layout in `references/layout.md`.
4. Hooks: `python3 $SKILL/scripts/variants/make_cutout_hook.py <n> <dest>`. Offset the hook clip by the head-height difference between hooks and body footage so the head breaks out at the same height.

### Stage 12: Deliver
- Render each variant, run the voice EQ if chosen, then the Instagram master (`scripts/ig_master.sh`) on each. Name `<slug>_<theme>[_hook<N>][_sm7b][_clean]_ig-master_<TS>.mp4` (plus the `.wav`).
- Report paths, length, integrated loudness, LRA and true peak per file.
- Append the project line to `$STATE/projects.jsonl` and run the retro (Learning loop).

### Stage 13: Captions, titles and descriptions
Write them after the final render, from the A-cut transcript and the storyboard, so they match what's on screen. One body serves Instagram and the Facebook Page; YouTube gets a title plus the same body as its description.
1. If the profile names a `voice_skill`, load it and read its voice guide first. Apply the profile's `writing_rules`.
2. Structure, in order:
   - **Hook line** under ~125 characters, so it shows before Instagram's "more" cutoff. Confront the viewer's problem.
   - **One or two lines** naming the real problem.
   - **The content, one short block per point,** matching the reel's tips. Use the same names as the plates. For an opinion reel with no tips, turn its stated points into short numbered blocks and end on the line the video closes with.
   - **Anything put on screen to copy** (like a full-screen prompt), pasted verbatim from its source file (`project/prompt.txt`).
   - **The reel's CTA,** then one save/share line.
   - **About 5 hashtags** on the last line.
3. Rules: plain text only (Instagram doesn't render markdown; numbered lines and `-` bullets are fine). **2,200 characters max** (`wc -m`); trim your own prose, never the verbatim on-screen text. No invented personal claims: only say the creator built, did or uses something if they said so in the video or told you.
4. Save as `instagram-caption.txt` in the video folder, copy it to the clipboard (`pbcopy` on macOS, `wl-copy` or `xclip -selection clipboard` on Linux), and show it in a code block. It is also the Facebook Page text.
5. **YouTube**, saved as `youtube.txt` with a `TITLE` and a `DESCRIPTION` section:
   - **Title:** the user's exact words if given; otherwise the pinned title or the hook line. Title Case, 100 characters max, no hashtags, nothing the video doesn't pay off.
   - **Description:** the caption body (the first 2 lines show before "more"). Hashtags on the last line, starting with `#Shorts` when the reel is under 3 minutes. 5,000 characters max.

**Check:** under 2,200 characters, writing rules pass, the hook line fits before the cutoff, on-screen text matches its source exactly, `youtube.txt` has both sections.

### Stage 14: Publish
See the reel-publish skill, section 2: the user's saved publish method (direct, a scheduler such as Postiz or Blotato, or manual), asked once and stored in `profile.publish`.

