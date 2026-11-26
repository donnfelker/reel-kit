# Parameters

| Name | Default | Class | How to derive |
|---|---|---|---|
| Whisper model | `mlx-community/whisper-large-v3-turbo` | invariant | |
| Whisper input | mono 16 kHz wav | invariant | |
| Body silence threshold | `n=-40dB:d=0.6` | invariant | |
| Hooks silence threshold | `n=-40dB:d=0.4` | invariant | |
| Kept pause | 0.6 s: a pause over 0.6 s is shortened to 0.6 s, never removed (`silence.keep`) | invariant | |
| Head / tail | 0.62 / 75.15 (example) | variable | First/last speech, 0.15 s before and 0.2 s after |
| Cut fade | 12 ms audio | invariant | |
| Reframe | `scale=1199:2131,crop=1080:1920:60:211` (example) | variable | Only with the user's approval; default none |
| Video encode | `-c:v libx264 -crf 17 -g 30 -r 30 -pix_fmt yuv420p` | invariant | |
| Dialogue loudnorm | `loudnorm=I=-14:TP=-1.5:LRA=11`, `-ar 48000 -c:a aac -b:a 192k` | invariant | |
| A-cut measured loudness | -14.6 LUFS (example) | variable | Measure after loudnorm |
| SFX peak | -15.7 dBFS, `data-volume="1"` | invariant | `gain = -15.7 - peak` |
| Pop pitches | `asetrate=44100*{1, 1.0595, 1.1225, 1.1892, 1.2599},aresample=48000` | invariant | |
| Typing length | 0.95 s (example) | unclear | Typed-text length [INFERRED] |
| Caption words per group | 3 (`caption_words` in reel.json or profile) | variable | Fewer for big type, more for small |
| Caption active scale / gap | 1.06 / 24 px | invariant | |
| Final gain | G | variable | `target - I` measured after the 35 Hz high-pass, raised again if the limiter took more than 0.2 LU (`reelkit master`) |
| Limiter | `aresample=192000,alimiter=limit=0.794:attack=5:release=60:level=disabled,aresample=48000` (true-peak safe); the 0.841 limiter at 48 kHz is only for A-cut working levels | invariant | |
| Target loudness | -14 ± 0.5 LUFS, 35 Hz high-pass (`audio.master_lufs`, per platform in `audio.platforms`; references/audio.md) | default | |
| True peak | ≤ -1.0 dBTP on the encoded MP4 (`audio.true_peak`; the limiter sits 0.5 dB under it) | default | |
| Hook pad | 0.12 s before, 0.15 s after | invariant | |
| Hook fades | 30/40 ms | unclear | |
| Hooks loudness | match A-cut measured value | invariant rule | |
| Wipe | 0.18 s accent (cutout: dark + accent) | invariant | |
| Body shift H | clip length | variable | `clipEnd - clipStart` |
| Cold-open SFX | drop sfx-01; w8 on card, w1 on wipe | invariant | |
| Cutout hook offset | 80 px up (example) | variable | Head height in hooks minus body footage |
| VP9 alpha encode | `-c:v libvpx-vp9 -pix_fmt yuva420p -g 30 -crf 28 -b:v 0 -auto-alt-ref 0 -row-mt 1` | invariant | |
| remove-background quality | `--quality balanced` | invariant | |
| Filename | `name_YYYY-MM-DD_HH-MM-SS.mp4` | invariant | `date +%Y-%m-%d_%H-%M-%S` |
| CTA | "Comment LINK" (example) | variable | From the creator |
| HyperFrames | 0.9.13/0.9.14 | invariant | |

