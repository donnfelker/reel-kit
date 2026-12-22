# Audio

The audio targets, the order the kit processes sound in, and why. Filter chains, retake matching and the full SFX check are in `skills/talking-head/references/audio.md`; the commands are in the reel-audio skill. Every key below is in [configuration.md](configuration.md#audio).

## Targets

| Layer | Target | Key |
|---|---|---|
| Voice (`work/audio/voice.wav`) | -14 ± 1 LUFS integrated, sample peak under 0 dBFS, pauses at most -55 dBFS | `voice_lufs` |
| Sound effects | 15 dB under the voice by default (`subtle` 20, `standard` 15, `punchy` 10), plus a per-sound trim; peaks never above -8 dBFS | `sfx_level` |
| SFX budget | at most 3 sounds per 10 s | `sfx_budget` |
| Music (optional) | 22 dB under the voice, 6 dB lower while speech plays | `music_level`, `music_duck` |
| Master, per platform | -14 ± 0.5 LUFS integrated, true peak at most -1.0 dBTP on the encoded MP4, LRA reported | `master_lufs`, `true_peak`, `platforms` |

"Under the voice" compares the voice's integrated loudness with the sound's loudest 400 ms (momentary loudness), both as they play in the stereo mix.

**Why -14 LUFS and -1.0 dBTP:** -14 LUFS is the level YouTube normalizes playback to, and the kit uses it for every platform: a louder master gets turned down and has only lost dynamics. AAC encoding adds a little peak, so the ceiling is measured on the encoded file and the limiter sits 0.5 dB under it.

## Order

| # | Step | Command | Writes | Why here |
|---|---|---|---|---|
| 1 | Dialogue level on the A-cut | `reelkit acut` | `work/acut-norm.mp4`, `work/acut-norm.wav` | a -14 LUFS working level for review and captions. The WAV is the same audio before AAC. Retakes from other clips get a measured `gain_db`, then one fixed gain and a limiter keep their matched levels |
| 2 | Voice chain | `reelkit voice` | `work/audio/voice.wav` | reads the WAV, so the voice is AAC-compressed once, in the master. Cleanup and EQ on the voice only, so SFX and music are never colored by it |
| 3 | SFX stem | `reelkit build` | `work/audio/sfx.wav` | each sound placed at the voice level minus `sfx_level` plus its trim, so the level is set against the real voice, not a guess |
| 4 | Music stem (only when `music` is a file) | `reelkit build` | `work/audio/music.wav` | looped to length, faded, ducked under the voice with a sidechain compressor |
| 5 | Mix | `reelkit render` | `work/renders/mix_<ts>.wav` | voice, SFX and music summed with nothing on the sum, so each stem keeps the level it was placed at |
| 6 | SFX check | `reelkit render`, `reelkit verify master` | report rows | runs on the summed mix, where the voice can be subtracted exactly |
| 7 | Master per platform | `reelkit render` (or `reelkit master` for one mix) | `work/renders/<name>_ig-master_<ts>.wav` and `.mp4`, `_yt-master_` when YouTube is a platform | one fixed gain to the target, then a true-peak limiter |

Only the SFX level, music or voice changed? `reelkit build`, then `reelkit render --name <name> --picture work/renders/picture_<ts>.mp4` remixes and remasters without rendering the picture again. `picture_<ts>.json` holds the hashes of what the picture was drawn from; when they no longer match the build, the command stops and says what changed.

## Voice chain

| Provider | Chain |
|---|---|
| `local` (default) | high-pass 80 Hz, de-click, noise reduction, EQ preset, de-esser, 3:1 compressor, fixed gain to -14 LUFS, a gentle gate on pauses (at most 12 dB), 4x-oversampled limiter |
| `auphonic` | Auphonic's leveler, noise and reverb reduction and filtering with a -14 LUFS target, sent inline with each job (nothing that changes the length), then the same fixed gain and limiter |
| `none` | fixed gain and limiter only |

Presets: `natural` (no tone change) and `broadcast` (fuller lows, less boxiness, softer highs: a lav closer to a studio dynamic mic). Add your own as `$STATE/eq/<name>.txt`, one ffmpeg filter chain. `reelkit voice --preview` writes `review/voice-preview.wav`: 10 s as recorded, then natural, then broadcast.

The noise reduction delays the signal 25 ms at 48 kHz. The chain trims it back and runs the limiter with latency compensation, so the voice stays on the picture (measured offset under 1 ms).

## Master

35 Hz high-pass, fixed gain to the target, resample to 192 kHz, limiter 0.5 dB under the ceiling, back to 48 kHz. If the limiter took more than 0.2 LU off, the gain goes up and the pass repeats (at most twice). Output: a 24-bit WAV and an MP4 with the picture copied and 320k AAC audio.

One master per platform tag: `ig` serves Instagram, Facebook and TikTok; `yt` is added when YouTube is a platform. `reelkit deliver` copies them to `final/<slug>-<platform>.mp4`.

**Why a fixed gain and not two-pass `loudnorm`:** `loudnorm` with `linear=true` falls back to dynamic mode whenever the input's true peak plus the gain is over the target, which a mix with SFX usually is. **Why 4x oversampling:** at 48 kHz the limiter catches sample peaks only, and mixes measured -0.2 dBTP after it.

## SFX check

Two sides, both on `mix_<ts>.wav`:

| Check | Passing |
|---|---|
| Audible | the voice subtracted from the mix: 0.25 s at the event is at least 10 dB over the quietest of three windows 0.5 to 1.5 s before it, and above -45 dB |
| Under the voice | the event's loudest 400 ms on the SFX stem is within ± 3 dB of the margin it was placed at |

A mastered file can't be used for the first check: it doesn't cancel against the voice, so the residue hides every effect. Overlapping sounds are the usual reason for a margin miss.
