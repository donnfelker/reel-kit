# Stage details

The reference for each stage of talking-head: the reasons behind Stages 1 to 9 (run by the kit), the steps for hooks and variants (Stages 10 and 11), and the copy rules (Stage 13).

Stages 1 to 9 are run by the kit through the stage skills. This file keeps the reasons behind them; the commands and the steps live in the skills. **Never do these stages by hand** (raw ffmpeg cut lists, hand-written storyboard HTML, a copied `build.py`): the kit encodes every check below, and a hand-built step skips them.

| Stages | Skill and commands | Why it works this way |
|---|---|---|
| 1. Transcribe | reel-acut: `$K transcribe` | Whisper with word timestamps. Writes the full Whisper output (`.json`, `.srt`, `.vtt`, `.txt`, `.tsv`), `<clip>.words.json` (every word: `start`, `end`, `gap` before it, confidence `p`; `pauses` lists gaps of 0.6 s or more) and `<clip>.transcript.md` (readable, `[m:ss]` per segment, pauses marked `(1.2 s)`, low-confidence words marked `word?`). Read `words.json` for timing, never Whisper's nested segments. Split numbers are merged ("2" ",300" to "2,300"). |
| 2. A-cut | reel-acut: `$K paragraphs --retranscribe --draft`, `$K acut` | Paragraphs come from real silences in the audio, because Whisper's times drift across long gaps. Keep the last full take of each section. Pauses over 0.6 s are shortened to 0.6 s, never removed: pauses carry cadence. 12 ms fades at every cut stop clicks. The A-cut is re-transcribed and diffed against the kept words: a missing word means a cut swallowed it, so `protect` that silence instead of widening the cut for everything. Audio is trimmed under the video so the last frame is never black. Filler words are cut only when the user asks. |
| 3. Framing | reel-acut step 6 | Report where the face sits; cards at y 1260+ can land on a low chin. Never move the video without the user's approval. If they approve, reframe up rather than lowering cards, which would run into the Instagram UI. |
| 4. Dialogue loudness | reel-acut (`$K acut`), reel-audio | -14 LUFS working level. Retakes from other clips get a measured `gain_db`, and then one fixed gain plus a limiter keeps the matched levels (`references/audio.md` section 2). |
| Captions (after the A-cut, before the storyboard) | reel-captions: `$K captions`, `$K captions --preview`, `$K verify captions` | From the A-cut words, never the raw clip, so the contact sheet shows the real captions. Groups break at `max_words` (3 for word-pop), on punctuation or a 0.35 s gap; the active word in the accent at 1.06x, words about 0.36 of the font size apart (bigger or tighter collapses the spacing). `word_fixes` in `reel.json` fixes Whisper's known mishearings in captions and the SRT. The SRT is written by default (`delivery`: both). |
| 5. Storyboard and contact sheet | reel-storyboard: `$K titlecheck`, `$K validate`, `$K sheet` | One `scenes.json` drives the sheet and the build, so what's approved is what renders. Each plate is classified and saved templates are reused. The title slot comes from the face track in every frame (top, top one line, bottom), never a fixed `top`. The sheet is drawn with the build's own HTML and the saved theme. |
| 6. Build | reel-build: `$K picture`, `$K build` | One baked picture track (`-g 30`) is more reliable in HyperFrames than seeking several clips. Plates sit in the zones in `references/layout.md`, inside x 60 to 1020. |
| 7. Sound design | automatic: `$K sheet` writes the events, `$K build` places them | A whoosh on every plate enter and exit, slightly before the motion (about 1 per 4 s; fewer feels flat); w6 on mid-card swaps; rising pops on runs; typing under typed text. Approved at Stop 2 from `storyboard.md`; at most 3 per 10 s (exits dropped first, then B-roll whooshes); each at the voice level minus `sfx_level`. Roles, budget and added SFX: `references/sfx.md`. |
| 8. Captions | drawn by `$K build` | The build draws `work/captions/captions.json` from the captions stage and never regroups words. It holds groups back while an intro title is up and moves them to y 902 in ink inside a split window. |
| 9. Render and master | reel-build: `$K render` | Check, picture render, then reel-audio: voice + SFX + music summed with nothing on the sum, the two-sided SFX check on that mix, and a master per platform: 35 Hz high-pass, a fixed gain to -14 LUFS, a 4x-oversampled limiter, 24-bit WAV and 320k AAC MP4. Target on the encoded MP4: -14 ± 0.5 LUFS, true peak ≤ -1.0 dBTP, LRA reported. |
| Thumbnail (after the render, shown at Stop 3) | reel-thumbnail: `$K thumbnail candidates`, `$K thumbnail make --frame <s>`, `$K verify thumbnail` | Frames come from the A-cut, so no burned captions or plates sit under the cover text. Candidates are one per third of the reel: a face with both eyes open first, then the sharpest (sharpness only without `work/.venv`). Text sits inside the 4:5 grid crop because the profile grid shows only that part. The `thumbnail` style key picks `frame`, `reference:<name>` or `none`. |

### Stage 10: Hooks (optional)
Hooks come from a hooks recording when there is one. Without one, offer hooks cut from the body: 2 or 3 lines from the A-cut transcript that work on their own as an opener (a bold claim, a number, a question, a surprising result), each 1.5 to 4 s and a full sentence. A body hook plays as a cold open and stays where it was in the body too, so the reel says it twice; say so when offering it. Cut it from `work/acut-norm.mp4` with the same edge rules (step 2); it is already at the A-cut level, so skip step 3.
1. Transcribe the hooks file. Find gaps with `silencedetect=n=-40dB:d=0.4`.
2. Cut each hook from 0.12 s before speech to 0.15 s after, with short edge fades (about 30 ms in, 40 ms out).
3. Join all hooks into `work/project/assets/hooks-norm.mp4`, `-g 30`. Fixed gain + the limiter (`references/audio.md` section 2) to match the A-cut's measured loudness (`$K loud work/acut-norm.mp4`).
4. Rank them and give the user a pick. **Checkpoint:** user picks.
5. Write each hook into `reel-variants/spec/reel-data.json`: `n`, `src` (`assets/hooks-norm.mp4`), `clipStart`, `clipEnd`, `spoken`, `card`, `em`. Keep replaced hooks under `oldHooks`. HTML-unescape all text.

### Stage 11: Variants (optional)
Tools in `$SKILL/scripts/variants/`, run from the video folder (or set `REEL_ROOT`). They expect `work/project/` (the base build; `project/` in folders made before 2.0) and `reel-variants/`.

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
4. Hooks: `python3 $SKILL/scripts/variants/make_cutout_hook.py <n> <dest> [<cutout variant>]` (copies `reel-variants/cutout` unless you name another variant). Offset the hook clip by the head-height difference between hooks and body footage so the head breaks out at the same height.

### Stage 12: Deliver
- Render each variant (`$K render --project <variant>`). A variant edited by hand after the build is mastered from its own HyperFrames mix: the A-cut audio and the SFX stem at their placed levels, without the voice chain. Name `<slug>_<theme>[_hook<N>][_clean]_ig-master_<TS>.mp4` (plus the `.wav`).
- Report paths, length, integrated loudness, LRA and true peak per file.
- After the copy is approved, `$K deliver` copies the chosen master, the copy files, the SRT and thumbnails (whichever exist) into `final/` with the names in the talking-head layout, and writes `final/README.md`. An earlier delivery moves to `final/versions/v<n>/`; nothing is overwritten. Passing: every chosen platform has an MP4 and a `.txt` beside it in `final/`, and `missing` lists only files not made yet.
- Then go straight on to copy. The project line and the retro are written once, in the `record` stage (reel-publish section 3).

### Stage 13: Captions, titles and descriptions
Write them after the final render, from the A-cut transcript and the storyboard, so they match what's on screen. One body serves Instagram and the Facebook Page; YouTube gets a title plus the same body as its description.
1. If the profile names a `voice_skill`, load it and read its voice guide first. Apply the profile's `writing_rules`.
2. Structure, in order:
   - **Hook line** under ~125 characters, so it shows before Instagram's "more" cutoff. Confront the viewer's problem.
   - **One or two lines** naming the real problem.
   - **The content, one short block per point,** matching the reel's tips. Use the same names as the plates. For an opinion reel with no tips, turn its stated points into short numbered blocks and end on the line the video closes with.
   - **Anything put on screen to copy** (like a full-screen prompt), pasted verbatim from its source file (the `file` of its `page` plate).
   - **The reel's CTA,** then one save/share line.
   - **About 5 hashtags** on the last line.
3. Rules: plain text only (Instagram doesn't render markdown; numbered lines and `-` bullets are fine). **2,200 characters max** (`wc -m`); trim your own prose, never the verbatim on-screen text. No invented personal claims: only say the creator built, did or uses something if they said so in the video or told you.
4. Save as `final/<slug>-instagram.txt`, copy it to the clipboard (`$K clip final/<slug>-instagram.txt`), and show it in a code block. It is also the Facebook Page text.
5. **YouTube**, saved as `final/<slug>-youtube.txt` with a `TITLE` and a `DESCRIPTION` section:
   - **Title:** the user's exact words if given; otherwise the pinned title or the hook line. Title Case, 100 characters max, no hashtags, nothing the video doesn't pay off.
   - **Description:** the caption body (the first 2 lines show before "more"). Hashtags on the last line, starting with `#Shorts` when the reel is under 3 minutes. 5,000 characters max.

**Check:** under 2,200 characters, writing rules pass, the hook line fits before the cutoff, on-screen text matches its source exactly, the YouTube file has both sections.

### Stage 14: Handoff
See the reel-publish skill, section 2. The kit does not upload or schedule: `$K deliver`, show the final MP4 in `final/`, copy the caption to the clipboard, print the YouTube copy. The user posts it.

**Check:** the handoff message has the MP4 path and both copy files.

