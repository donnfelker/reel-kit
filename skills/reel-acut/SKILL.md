---
name: reel-acut
description: Build the A-cut of a raw talking-head clip: transcribe with word timestamps, find paragraphs and retakes from real silences, keep the last full take, cut, level the dialogue, and check words, tail and stream lengths. Use when someone hands over a raw recording (or a retake to splice in) and wants it trimmed before any plates, captions or storyboard. Not for a new reel: /reel-kit:talking-head runs this stage as part of the whole flow.
---

# Reel A-cut

> Part of the `/reel-kit:talking-head` flow, which runs this skill at the right stage. For a new reel, start with `/reel-kit:talking-head`; use this skill directly only to redo this one part. `$STATE` is the user's state folder (`$K state` prints it). When you start this stage and when you stop for the user, write `reel.json` → `status` (`stage`, `waiting_on`, `updated`) so `/reel-kit:talking-head` can resume.

Everything later (storyboard, plates, captions, SFX) is timed to the A-cut, so it comes first and the user approves it before anything else. Commands are `reelkit` (see the reel-kit skill): `K=${CLAUDE_PLUGIN_ROOT}/skills/reel-kit/bin/reelkit`, run from the video folder.

Before starting, read `$STATE/learnings.md`. A learning beats this file. The kit default is: **never cut a pause shorter than 0.6 s, and shorten longer ones to 0.6 s instead of removing them.** Many creators pause for depth and cadence; a cut that's too deep kills it. A user who wants tighter cuts sets that in `learnings.md`. Retakes and false starts are still dropped whole.

## Steps

1. **Transcribe** each raw clip:
   ```sh
   $K transcribe raw/clip.mov
   ```
   This writes `work/transcripts/clip.json` (Whisper's full output, plus `.srt`, `.vtt`, `.txt`, `.tsv`), `clip.words.json` (word-level: every word with start, end, the gap before it and confidence; read it for timing) and `clip.transcript.md` (read it to understand the take; give it to the user if they ask for the transcript).
2. **Paragraphs and retakes:**
   ```sh
   $K paragraphs work/transcripts/clip.words.json --input raw/clip.mov --gap 1.5 --retranscribe --draft work/keep_config.json
   ```
   - Paragraphs come from real silences in the audio. Whisper's word times run across long gaps.
   - `--retranscribe` runs Whisper on each region on its own. Use it whenever there are retakes: it fixes drift and catches words Whisper dropped or invented in long gaps.
   - Flags:
     - `DROP: retaken by Pn`: a later paragraph opens the same way, so keep the last full take.
     - `ends mid-sentence: stall?`
     - `restarts inside`: a restart with no long pause before it. Split that segment by hand.
     - `DROP: short noise`: a blip Whisper hears as "Thank you."
     - `DROP: cue phrase '<phrase>' ends this take`: the speaker called the take bad out loud ("scratch that", "let me start over"). The phrases come from the style's `cut_cues` (`$K style show`); `--cues "a,b"` sets them for one run and `--cues ""` turns them off. A paragraph is dropped only when the phrase is in its last 8 words, or the paragraph is 12 words or fewer.
     - `cue phrase '<phrase>' mid-paragraph`: the phrase came early in a long paragraph, so nothing is dropped. Split the segment by hand before the phrase.
   - On a test clip the draft matched a hand-picked cut within 0.05 s on every paragraph.
3. **Edit the draft.** Check every DROP against `transcript.md`. When the user asks for a spoken cue of their own ("cut when I say redo"), add it to the style's `cut_cues` and record it in learnings. Choose the mode:
   - `silence` (default): pauses under 0.6 s stay untouched; a longer pause is shortened to 0.6 s (`silence.keep`), never removed.
   - `paragraph`: segments kept whole, every pause inside left as recorded. Use it when a longer pause is clearly on purpose.

   Other edits:
   - **Retakes from another file:** add it to `inputs` and point the segment at `"in": 1`.
   - **Color between files:** if takes from different files differ in brightness or tint, run `$K colormatch raw/clip-1.mov raw/clip-2.mov` and point `inputs` at `raw/clip-2-matched.mp4`. It prints the Y/U/V means (passing: `after_yuv` within 2 of `ref_yuv`) and writes `review/colormatch-clip-2.png` (reference, before, after). Show that image at Stop 1. Skip it when the clips already match.
   - **Levels:** measure each take on the raw files (`$K loud raw/x.mov --ss a --to b`) and set `gain_db` so they match.
   - **Filler words:** ask before cutting them.
4. **Build:**
   ```sh
   $K acut
   ```
   - It writes `work/acut.mp4`, then `acut-norm.mp4`, plus `work/transcripts/acut.words.json` and the report. Each video gets a `.wav` beside it (`acut.wav`, `acut-norm.wav`): the same audio before AAC, which the voice chain reads. A rebuild becomes `acut-v2`; nothing is overwritten.
   - Loudness: loudnorm to -14 LUFS, or one fixed gain plus a limiter when takes come from several clips or carry gains.
   - The audio is always trimmed under the video length, so the last frame is never black.
5. **Read the report:**
   - `word_diff.missing`: a cut swallowed a quiet word. Add that silence's start to `protect` (`{"in": 0, "at": <start>}`) and rebuild; don't raise `keep` for the whole cut.
   - `word_diff.extra` and replace pairs are usually Whisper spelling. Re-check a suspicious one by re-transcribing a short snippet.
   - `tail_s` should be 0.05 to 0.5. A longer tail usually means a noise blip (reaching for the camera). End the last segment 0.1 to 0.3 s after the last word.
   - `longest_kept_pause_s`: in silence mode it should be about 0.6 s. Much shorter means a cut went too deep.
   - **Join frames:** at every join, tile the frames between the last kept word and the segment end at 4 fps (`$K grid work/acut-norm.mp4` around the join, or ffmpeg `fps=4,tile`) and look. If the speaker turns, looks down or reaches, end that segment 0.2 to 0.3 s after the last word. Check each segment start the same way.
   - For several clips: check each paragraph's loudness (`$K loud work/acut-norm.mp4 --ss a --to b`). Paragraphs should be within about 0.5 dB, and `$K bands work/acut-norm.mp4 --ss a --to b` within about 2 dB per band.
6. **Framing (report only):** `$K grid work/acut-norm.mp4` and look. Report where the face sits (head top and chin y). **Never move or resize the subject without the user's approval:** no reframe, zoom, crop or shift. The video stays as shot. If the face sits outside y 350 to 1100, say so with the numbers and ask the Framing question at Stop 1 (talking-head `references/questions.md`). Only after a yes, reframe into a new file: `ffmpeg -i work/acut-norm.mp4 -vf "scale=1199:2131,crop=1080:1920:60:211" -c:v libx264 -crf 17 -g 30 -r 30 -pix_fmt yuv420p -c:a copy work/acut-reframed.mp4 && cp work/acut-norm.wav work/acut-reframed.wav` (the WAV is the audio `$K voice` reads; 11% zoom, moved up; tune the crop y), show a before/after still, point `reel.json` `acut` at it, and grid it again.
7. **Self-checks:** `$K verify acut` (word diff, tail, longest pause, black and frozen frames, last frame, audio not longer than video); passing is `0 failed`. Fix and re-run until it is. Then report each in one line: word diff clean; `tail_s` 0.05 to 0.5; last frame not black (`$K qa work/acut-norm.mp4`); longest kept pause about 0.6 s; join frames checked; face position reported (head top and chin y), video not moved.
8. **Checkpoint (Stop 1).** First a report as text, one item per line:
   - the `acut-norm.mp4` path (open it), its length and the loudness;
   - every dropped range (raw times and first words);
   - the `verify acut` table and any skipped rows with their reasons;
   - any option that doesn't apply or is already settled, each on its own line with the reason ("Despeck: not needed. It removes lint and white specks on dark clothing, and this shirt has none.").

   Then ask every open decision with the **AskUserQuestion** tool, following talking-head `references/questions.md`: one decision per question, plain-language context, a description on every option, up to 4 per call. The decisions:
   - **motion graphics or not:** animated cards and diagrams with sound effects (Full) or just the speaker, captions and a title (Simple). Always ask, with the profile default first; a default is not an answer;
   - **title style:** none, pinned (a small card for the whole reel or until a time), or intro (a large title for the first 3 to 5 s, then it leaves); and its exact text. Always list all three;
   - voice EQ, captions style, color grade, extra footage (B-roll or cutout), each its own question;
   - despeck, as its own question, only when specks were seen on dark clothing;
   - hooks (any recorded?) and the CTA keyword, as two separate questions;
   - which take, only when there are alternate full takes;
   - any on-screen text you'll need (a prompt they said "copy this" about).

   Set `status.waiting_on` and wait for an OK. If they want it in one pass, it's fine to follow straight on with reel-storyboard, as long as the A-cut is shown first.

## Changes after review

- "More pause after X": move that segment's `end` later, or its `start` earlier on the next one.
- "Use this new take": add the file, transcribe it, run `paragraphs` on it, then swap the segment and match its gain.
- "Go back to the earlier one": the earlier build is still in `work/`; point `reel.json` `acut` at it.

Record each correction in `learnings.md` as it happens (talking-head, Learning loop).
