# Audio

Every audio step from raw clip to the Instagram master: dialogue loudness, matching takes from different clips, the final master, the voice EQ, and the checks. SKILL.md Stages 4, 9 and 12 point here.

## 1. Dialogue loudness on the A-cut (Stage 4)

```sh
ffmpeg -i work/acut.mp4 -c:v copy -af "loudnorm=I=-14:TP=-1.5:LRA=11" -ar 48000 -c:a aac -b:a 192k work/acut-norm.mp4
```
This is a working level for review and captions, not the master. Measure it and record the value (hooks match it in Stage 10).

**Stream-length check (always):** `ffprobe -show_entries stream=codec_type,duration` on the A-cut. If audio outlasts video, players show a black last frame. Trim the audio just under the video length with a short fade:
```sh
ffmpeg -i acut-norm.mp4 -c:v copy -af "atrim=end=<video_dur - 0.01>,afade=t=out:st=<end - 0.05>:d=0.05" -c:a aac -b:a 192k -ar 48000 acut-norm-trim.mp4
```

## 2. Matching takes from different clips

When a retake comes from another file (a new recording of one paragraph, a new opening line), the levels differ: mic distance and delivery change between recordings.

1. Measure each kept range on the **raw** files before cutting: `ffmpeg -ss <a> -to <b> -i raw/<clip> -af ebur128 -f null -` (integrated `I:`).
2. Put a per-segment gain into `acut_filter.txt` (`volume=<g>dB` before the edge fades) so the new take matches the paragraphs around it. A short punchy line (an opener) can sit ~1 dB hot, as it did in the original.
3. Normalize the whole cut with **one fixed gain** plus the limiter, not `loudnorm` dynamic mode, so the matched segments keep their relative levels:
   ```sh
   ffmpeg -i acut.mp4 -c:v copy -af "volume=<-14 - measured I>dB,alimiter=limit=0.841:attack=5:release=50:level=disabled" -ar 48000 -c:a aac -b:a 192k acut-norm.mp4
   ```
4. Check per paragraph on the result (`-ss/-to` with `ebur128`). Target: every paragraph within about 0.5 dB.
5. Check tone: band RMS (`lowpass=f=120`, `bandpass=f=400:width_type=o:w=1`, `bandpass=f=5000:width_type=o:w=1`, `highpass=f=10000`, each with `astats`) of the new take against a neighboring paragraph. Within ~2 dB per band is a match; more means an EQ match is needed.
6. Check the noise floor of each clip in a pause (`astats` RMS). A big difference shows as a jump in room tone at the cut.

Example: a retake from a second clip was -35.2 LUFS against -32 for the first, so +2.9 dB; the closer was 2.5 dB hot, so -2.2 dB; paragraphs then landed at -14.1, -14.2, -13.9, -13.4.

## 3. Instagram master (final pass on every delivered render)

The kit default. Applies to Reels, Stories and Feed, and to YouTube and Facebook uploads of the same file.

| Target | Value |
|---|---|
| Integrated loudness | -14 to -15 LUFS (aim -14.5) for spoken word. A commercial music master may sit at -7 to -9. |
| True peak ceiling | -1.5 dBTP hard, measured on the **encoded** file (headroom for AAC/MP3 transcoding on upload) |
| Loudness range | 5 to 8 LU. Spoken-word reels often measure ~4.5 to 5. That is fine; don't add an expander to raise it. |
| Low end | high-pass at 35 Hz (cleans sub energy below 30 to 40 Hz that strains phone speakers) |
| Limiter | look-ahead, true-peak aware |
| Export | 24-bit WAV plus an MP4 with 320k AAC, 48 kHz |

Run:
```sh
$K master work/renders/mix_$TS.mp4 work/renders/<slug>_<theme>[_variant]_ig-master_$TS   # K=${CLAUDE_PLUGIN_ROOT}/skills/reel-kit/bin/reelkit
```
The chain is `highpass=f=35:poles=2` → fixed gain to -14.5 LUFS → `aresample=192000` → `alimiter=limit=0.794:attack=5:release=60:level=disabled` (-2.0 dBFS at 4x oversampling, which works as a true-peak limiter with about 0.5 dB of margin) → `aresample=48000`. Feed it the raw HyperFrames `mix_*.mp4`, not a file that has already been limited.

**Why not the old Stage 9 limiter alone:** `alimiter` at 48 kHz limits sample peaks. HyperFrames mixes measured -0.2 dBTP true peak; at 48 kHz the limiter left about -1.5 dBTP, with no margin once the file is re-encoded. Two-pass `loudnorm` with `linear=true` also falls back to dynamic mode whenever the input's true peak plus the gain is above the target TP, which these mixes usually are.

**Verify (both files):** `ffmpeg -i <file> -af ebur128=peak=true -f null -` and read `I:`, `LRA:` and the true-peak `Peak:`. Report all three per file. Check that the high-pass worked: `lowpass=f=30:poles=2,lowpass=f=30:poles=2,astats` RMS drops (it went from -62 to -66 dB).

## 4. Voice EQ (SM7B chain)

The chain itself, its verification and its tuning notes are in SKILL.md (Workflow options, SM7B chain) and `scripts/sm7b_eq.txt`. Run it on the raw mix, then run the Instagram master (section 3) on the EQ'd copy instead of the older two-pass loudnorm. Name the file `..._sm7b_ig-master_$TS`.

## 5. SFX audibility check

Subtract the voice to isolate the effects, using the **raw** HyperFrames mix (`work/renders/mix_*.mp4`). A limited or mastered file doesn't cancel against the A-cut, so its residue sits near -10 dB and hides every effect.
```sh
ffmpeg -i work/renders/mix_$TS.mp4 -i work/project/assets/acut-norm.mp4 -filter_complex "[0:a]aformat=sample_rates=48000:channel_layouts=mono[a];[1:a]aformat=sample_rates=48000:channel_layouts=mono,volume=-1[b];[a][b]amix=inputs=2:normalize=0[d]" -map "[d]" -ac 1 sfx_only.wav
```
Then measure RMS for 0.25 s at each SFX time and 0.5 s before it. Residue between effects should be about -55 dB or lower; whooshes land around -28, pops around -33, typing around -38. Bundled SFX levels and placement rules are in `references/sfx.md`.
