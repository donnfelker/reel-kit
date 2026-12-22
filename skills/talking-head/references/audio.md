# Audio

Every audio step from raw clip to the platform masters, in order, with the targets and why. The commands are in the reel-audio skill.

## Targets (defaults; all set in the profile or reel.json `audio`)

| Layer | Target |
|---|---|
| Voice (`work/audio/voice.wav`) | -14 LUFS integrated, sample peak under -1 dBFS, pauses ≤ -55 dBFS |
| Sound effects | 10 to 20 dB under the voice (`sfx_level`: subtle 20, standard 15, punchy 10), plus a per-sound trim; peaks never above -8 dBFS |
| Music bed (optional) | `music_level` 22 dB under the voice, ducked `music_duck` 6 dB more while speech plays |
| Master | -14 LUFS integrated, true peak ≤ -1.0 dBTP measured on the **encoded** MP4, LRA reported |

"Under the voice" compares like with like: the voice's integrated loudness against the sound's loudest 400 ms (momentary loudness), both measured as they play in the stereo mix.

## 1. Dialogue level on the A-cut (reel-acut)

`$K acut` levels the A-cut to -14 LUFS as a working level for review and captions. It is not the voice chain. It also trims the audio just under the video length: audio that outlasts the video shows a black last frame.

The cut writes its audio twice from one ffmpeg graph: AAC in the MP4 (for preview, transcription and checks) and 48 kHz float WAV beside it (`acut.wav`, `acut-norm.wav`). Both have the same timing, including the silence the concat adds where a segment's audio is shorter than its video, so never cut the WAV on its own from the keep list.

## 2. Matching takes from different clips

When a retake comes from another file, the levels differ (mic distance, delivery).

1. Measure each kept range on the **raw** files before cutting (`$K loud <clip> --ss a --to b`).
2. Put a per-segment `gain_db` in `keep_config.json` so the new take matches the paragraphs around it.
3. With any gain, the A-cut is leveled with **one fixed gain** plus a limiter, not `loudnorm`, so matched segments keep their relative levels.
4. Check per paragraph on the result: every paragraph within about 0.5 dB.
5. Check tone with band RMS (`$K bands`): within about 2 dB per band is a match.
6. Check the noise floor of each clip in a pause (`astats` RMS). A big difference shows as a jump in room tone at the cut.

Example: a retake from a second clip was -35.2 LUFS against -32 for the first, so +2.9 dB; the closer was 2.5 dB hot, so -2.2 dB; paragraphs then landed at -14.1, -14.2, -13.9, -13.4.

## 3. Voice chain (`$K voice`)

On the A-cut audio only (downmixed to mono, written as stereo 24-bit). It reads the WAV beside `reel.json` `acut` (default `work/acut-norm.wav`), so the voice hasn't been through AAC before the master. With no WAV (an A-cut from before 2.9.2, or a video made from one) it says so and reads the video's AAC audio. A WAV that isn't 48 kHz, or is more than 1 frame longer or shorter than the video's audio, stops the run. The report's `source` is the file it read.

| Provider | Chain |
|---|---|
| `local` | `highpass=80` → `adeclick` → `afftdn` (noise reduction) → EQ preset → `deesser` → `acompressor` 3:1 → fixed gain to -14 LUFS → gentle gate on pauses (at most 12 dB) → 4x-oversampled limiter |
| `auphonic` | leveler, noise and reverb reduction, filtering, -14 LUFS target, silence/filler/cough cutting off; then the same fixed gain and limiter |
| `none` | fixed gain and limiter only |

- Presets: `natural` (`anull`) and `broadcast` (`talking-head/scripts/eq/`): +3 dB at 150 Hz, -3 dB at 400 Hz, -1.5 dB at 2.6 kHz, +1.5 dB at 4.5 kHz, -7 dB shelf at 7.5 kHz, low-pass 15 kHz. A -3 dB shelf at 10 kHz came out brighter on top (the compressor and presence boost lift it); -7 dB at 7.5 kHz fixed it. Users add their own as `$STATE/eq/<name>.txt`.
- Timing: `afftdn` delays the signal 25 ms at 48 kHz and the limiter 5 ms. The chain trims the first and runs the limiter with `latency=1`, so the voice stays on the picture (measured offset under 1 ms).
- Check broadcast against natural with `$K bands`: lows up about 3 dB, 400 Hz down about 1 dB, nothing brighter above 10 kHz.

## 4. Stems, mix and master (`$K build`, `$K render`)

- **SFX stem:** each kept event at `voice − sfx_level + trim` (its loudest 400 ms), placed with `adelay`, summed. The budget (default 3 per 10 s) drops plate and title exits first, then B-roll cut whooshes.
- **Music stem:** the track looped to the reel length, faded in 0.5 s and out 1.5 s, `sidechaincompress` keyed on the voice (ratio 8, threshold set for about `music_duck` dB at voice level).
- **Mix:** voice + SFX + music summed with `amix normalize=0` into 32-bit float. No EQ, compression or limiting on the sum.
- **Master:** `highpass=35` → fixed gain to the target → `aresample=192000` → `alimiter` 0.5 dB under the ceiling with `latency=1` → `aresample=48000`. If the limiter took more than 0.2 LU off, the gain is raised and the pass repeated (at most twice). Writes a 24-bit WAV and the MP4 (picture copied, 320k AAC, 48 kHz). One master per platform tag: `ig` (Instagram, Facebook, TikTok) and `yt` when YouTube is a platform.

**Why a fixed gain and not two-pass `loudnorm`:** `loudnorm` with `linear=true` falls back to dynamic mode whenever the input's true peak plus the gain is over the target TP, which mixes usually are. **Why 4x oversampling:** at 48 kHz `alimiter` limits sample peaks, and mixes measured -0.2 dBTP afterwards.

## 5. SFX check (two-sided)

`$K render` and `$K verify master` run it on `mix_<TS>.wav`:
- **Audible:** subtract the voice from the mix; RMS of 0.25 s at the event is ≥ 10 dB over the quietest of three windows 0.5 to 1.5 s before it, and above -45 dB. With stems the voice cancels exactly, so the residue between sounds is the music bed or silence.
- **Under the voice:** the event's loudest 400 ms on the SFX stem, against the voice's integrated loudness, is within ± 3 dB of the margin it was placed at (`under_db` in build.json). Overlapping sounds are the usual reason for a miss.

A mastered file can't be used for the first check: it doesn't cancel against the voice, so its residue sits near -10 dB and hides every effect.
