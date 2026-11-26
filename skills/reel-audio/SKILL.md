---
name: reel-audio
description: Audio for talking-head reels: dialogue leveling on the A-cut, matching retakes recorded in different clips, the SM7B-style voice EQ, the Instagram master (-14.5 LUFS, -1.5 dBTP true peak, 35 Hz high-pass, 24-bit WAV + 320k AAC), loudness and band checks, and proving every SFX is audible. Use when the user asks about levels, loudness, "sound like an SM7B", mastering for Instagram/YouTube, or a retake that sounds different. Not for a new reel: /reel-kit:talking-head runs this stage as part of the whole flow.
---

# Reel audio

> Part of the `/reel-kit:talking-head` flow, which runs this skill at the right stage. For a new reel, start with `/reel-kit:talking-head`; use this skill directly only to redo this one part. `$STATE` is the user's state folder (`$K state` prints it). When you start this stage and when you stop for the user, write `reel.json` → `status` (`stage`, `waiting_on`, `updated`) so `/reel-kit:talking-head` can resume.

`K=${CLAUDE_PLUGIN_ROOT}/skills/reel-kit/bin/reelkit`. Targets and the reasons behind them are in `${CLAUDE_PLUGIN_ROOT}/skills/talking-head/references/audio.md`; this file says which command does what.

| Job | Command | Target |
|---|---|---|
| Measure | `$K loud <file> [--ss a --to b]` | prints I, LRA, true peak |
| Tone | `$K bands <file> [--ss --to]` | within ~2 dB per band between takes |
| A-cut level | automatic in `$K acut` | -14 LUFS working level; audio trimmed under video |
| Master | automatic in `$K render`, or `$K master <mix.mp4> <outbase> [--sm7b]` | -14 to -15 LUFS (aim -14.5), TP ≤ -1.5 dBTP on the encoded MP4, LRA 5 to 8 (spoken word near 4.5 to 5 is fine; don't expand it) |
| SFX audible | automatic in `$K render`, or `$K sfxcheck <raw mix>` | every effect ≥ 10 dB over the residue and above -45 dB |
| Checks | `$K verify audio` (on `work/audio/voice.wav`), `$K verify master` (newest master) | `0 failed`; voice -14 ± 1 LUFS, pauses ≤ -55 dBFS; master in range, TP ≤ -1.0 dBTP |

## Matching a retake from another clip

1. Measure each kept range on the **raw** files: `$K loud raw/clip-2.mov --ss 24.55 --to 35.2`.
2. Set `gain_db` on that segment in `keep_config.json` so it matches its neighbors. A short punchy opener can sit about 1 dB hot.
3. `$K acut`. With several inputs or any gain, it normalizes with one fixed gain plus a limiter, keeping the matched levels.
4. Check each paragraph: `$K loud work/acut-norm.mp4 --ss a --to b`, all within about 0.5 dB. Then `$K bands <file> --ss a --to b` on the new take against a neighbor. If it's off by more than 2 dB per band, it needs an EQ match.

Example: a retake from a second clip got +2.9 dB and a hot closer -2.2 dB. Paragraphs landed at -14.4 and -14.2.

## SM7B voice EQ

`--sm7b` on `$K render` or `$K master` applies `talking-head/scripts/sm7b_eq.txt` before the master. Verify with `$K bands` against the plain master: lows up about 3 dB, 400 Hz down about 1 dB, nothing brighter above 10 kHz. If the user picks it on 2 of the last 3 reels, offer to make it their default (talking-head, Learning loop).

## Rules

- Master the **raw** HyperFrames mix (`work/renders/mix_*.mp4`), never an already-limited file. Run the SFX check on the raw mix too, since a limited file doesn't cancel against the voice.
- The master limiter is 4x oversampled (true-peak safe). The old 48 kHz `alimiter` let mixes reach -0.2 dBTP.
- Two-pass `loudnorm` with `linear=true` falls back to dynamic mode on these mixes; that's why the master uses a fixed gain.
- Bundled SFX are peak-normalized to -15.7 dBFS and play at volume 1 (`talking-head/references/sfx.md`).
