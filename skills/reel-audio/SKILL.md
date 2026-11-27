---
name: reel-audio
description: Audio for talking-head reels as a DSP stage: the voice chain on the A-cut (local cleanup with a natural or broadcast EQ, Auphonic with the user's API key, or level only) into work/audio/voice.wav, SFX and music stems placed against the voice, a plain summed mix, and one master per platform (-14 LUFS, true peak -1.0 dBTP, 24-bit WAV and 320k AAC). Also matching retakes from different clips, loudness and band checks, and the two-sided SFX check (audible, and under the voice by its margin). Use when the user asks about levels, loudness, noise, "sound like an SM7B", Auphonic, music under the voice, SFX too loud or too quiet, or mastering for Instagram or YouTube. Not for a new reel: /reel-kit:talking-head runs this stage as part of the whole flow.
---

# Reel audio

> Part of the `/reel-kit:talking-head` flow, which runs this skill at the right stage. For a new reel, start with `/reel-kit:talking-head`; use this skill directly only to redo this one part. `$STATE` is the user's state folder (`$K state` prints it). When you start this stage and when you stop for the user, write `reel.json` → `status` (`stage`, `waiting_on`, `updated`) so `/reel-kit:talking-head` can resume.

`K=${CLAUDE_PLUGIN_ROOT}/skills/reel-kit/bin/reelkit`. Targets and the reasons behind them: `${CLAUDE_PLUGIN_ROOT}/skills/talking-head/references/audio.md`. SFX library and roles: `${CLAUDE_PLUGIN_ROOT}/skills/talking-head/references/sfx.md`.

## The order

| Step | Command | Writes | Passing looks like |
|---|---|---|---|
| 1. Voice chain (A-cut audio only) | `$K voice` | `work/audio/voice.wav` | `$K verify audio`: 0 failed (length change ≤ 1 frame, -14 ± 1 LUFS, pauses ≤ -55 dBFS, sample peak < 0) |
| 2. SFX stem | automatic in `$K build` | `work/audio/sfx.wav` | build prints `N at most in any 10 s` ≤ the budget |
| 3. Music stem (only when `audio.music` is a file) | automatic in `$K build` | `work/audio/music.wav` | 18 to 25 dB under the voice, about 6 dB lower while speech plays |
| 4. Mix (voice + SFX + music, nothing on the sum) | automatic in `$K render` | `work/renders/mix_<TS>.wav` | |
| 5. Master per platform | automatic in `$K render` | `work/renders/<name>_ig-master_<TS>.mp4/.wav` (and `_yt-` when YouTube is a platform) | `$K verify master`: I -14 ± 0.5 LUFS, TP ≤ -1.0 dBTP on the MP4, every SFX audible and within ± 3 dB of its margin |

Only a change of SFX level, music or voice? `$K build`, then `$K render --name <name> --picture work/renders/picture_<TS>.mp4` remixes and remasters without rendering the picture again.

## Settings

Profile `audio` (per reel: `reel.json` → `audio`, same keys). Anything not set uses these defaults:

```json
"audio": {"provider": "local", "preset": "natural", "sfx_level": "standard", "sfx_budget": 3, "music": false,
          "voice_lufs": -14, "master_lufs": -14, "true_peak": -1.0, "platforms": {"youtube": {"master_lufs": -14}}}
```

| Key | Choices |
|---|---|
| `provider` | `local` (high-pass, de-click, noise reduction, EQ preset, de-ess, compression, level, gentle pause gate), `auphonic` (leveler, noise and reverb reduction, filtering, -14 LUFS; needs a key), `none` (level only) |
| `preset` | `natural` (no tone change), `broadcast` (fuller lows, less boxiness, softer highs: a lav closer to a studio dynamic mic; `sm7b` still works), or your own `$STATE/eq/<name>.txt` (one ffmpeg filter chain) |
| `sfx_level` | `none`, `subtle` (20 dB under the voice), `standard` (15), `punchy` (10), or a number |
| `music` | `false`, or a path to a track the user has the rights to (no music is bundled) |

## Stop 1: let the user hear the voice chain

```sh
$K voice --preview      # review/voice-preview.wav: 10 s as recorded, then natural, then broadcast, 1 s apart
```
Play it (or give the path), then ask the voice question (`talking-head/references/questions.md`). Save the answer in `reel.json` → `audio.preset`; if the user picks the same one on 2 of the last 3 reels, offer to make it the profile default. After Stop 1: `$K voice`, then `$K verify audio`.

## Auphonic

1. The user needs an Auphonic account (the free plan works) and its API key.
2. The key comes from `AUPHONIC_API_KEY` in the environment, else the workspace `.reel-kit/.env`, else `~/.config/reel-kit/.env` (a line `AUPHONIC_API_KEY=<key>`). `$K doctor` says only where it was found.
3. Never put the key in the profile, reel.json, chat or a log. Never echo it. If the user pastes it in chat, tell them to put it in the file instead.
4. With no key, `$K voice --provider auphonic` stops and prints the exact `.env` path and line. Offer `local` meanwhile.
5. Every setting is sent with the production (no preset in their account). Silence, filler and cough cutting are always off, so the length can't change; `verify audio` fails if it moves by more than 1 frame.
6. The free plan adds a jingle (about 6.4 s, before the voice). `$K voice` finds the voice in Auphonic's file and keeps only that, and prints `dropped <n> s of jingle`. `verify audio` has a sync row: passing is `0 ± 0.05` s; a jingle left in shows as about -6.4.

## Matching a retake from another clip

1. Measure each kept range on the **raw** files: `$K loud raw/clip-2.mov --ss 24.55 --to 35.2`.
2. Set `gain_db` on that segment in `keep_config.json` so it matches its neighbors. A short punchy opener can sit about 1 dB hot.
3. `$K acut`. With several inputs or any gain, it normalizes with one fixed gain plus a limiter, keeping the matched levels.
4. Check each paragraph: `$K loud work/acut-norm.mp4 --ss a --to b`, all within about 0.5 dB. Then `$K bands <file> --ss a --to b` on the new take against a neighbor. Off by more than 2 dB in a band means it needs an EQ match.

## Other commands

| Job | Command |
|---|---|
| Measure | `$K loud <file> [--ss a --to b]` (I, LRA, true peak) |
| Tone | `$K bands <file> [--ss --to]` (within about 2 dB per band between takes) |
| Master any mix | `$K master <mix> <outbase> [--video <mp4>] [--target -14] [--tp -1.0]` |
| SFX check | `$K sfxcheck work/renders/mix_<TS>.wav` (audible ≥ 10 dB over the residue; `under_db` within ± 3 of `target_under_db`) |

## Rules

- The voice EQ and compressor touch the voice only. SFX and music never go through them.
- Nothing processes the summed mix. The master is a fixed gain and a 4x-oversampled true-peak limiter (it adds back what the limiter takes off, at most twice).
- Run the SFX check on the summed mix (`mix_*.wav`), never a master: a limited file doesn't cancel against the voice.
- A HyperFrames project edited by hand after `$K build` (a hook variant) is mastered from its own HyperFrames mix; `$K render` says so.
