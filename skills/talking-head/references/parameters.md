# Parameters

| Name | Default | Class | How to derive | Source |
|---|---|---|---|---|
| Whisper model | `mlx-community/whisper-large-v3-turbo` | invariant | | S1 |
| Whisper input | mono 16 kHz wav | invariant | | S1 |
| Body silence threshold | `n=-40dB:d=0.6` | invariant | | S2 |
| Hooks silence threshold | `n=-40dB:d=0.4` | invariant | | S10.1 |
| Silence pad | 0.1 s each side | invariant | | S2 |
| Head / tail | 0.62 / 75.15 (example) | variable | First/last speech ± pad [INFERRED] | S2 |
| Cut fade | 12 ms audio | invariant | | S2 |
| Reframe | `scale=1199:2131,crop=1080:1920:60:211` (example) | variable | Fit face to y 350 to 1100; none if already high | S2, S10 |
| Video encode | `-c:v libx264 -crf 17 -g 30 -r 30 -pix_fmt yuv420p` | invariant | | S2 |
| Dialogue loudnorm | `loudnorm=I=-14:TP=-1.5:LRA=11`, `-ar 48000 -c:a aac -b:a 192k` | invariant | | S3 |
| A-cut measured loudness | -14.6 LUFS (example) | variable | Measure after loudnorm | S3 |
| SFX peak | -15.7 dBFS, `data-volume="1"` | invariant | `gain = -15.7 - peak` | S5.1 |
| Pop pitches | `asetrate=44100*{1, 1.0595, 1.1225, 1.1892, 1.2599},aresample=48000` | invariant | | S5.2 |
| Typing length | 0.95 s (example) | unclear | Typed-text length [INFERRED] | §3 |
| Caption words per pill | 2 to 4 | invariant | | S6 |
| Caption active scale / gap | 1.06 / 24 px | invariant | | S6 |
| Final gain | G | variable | `-14.5 - I` measured after the 35 Hz high-pass (`scripts/ig_master.sh`) | S9 |
| Limiter | `aresample=192000,alimiter=limit=0.794:attack=5:release=60:level=disabled,aresample=48000` (true-peak safe); the 0.841 limiter at 48 kHz is only for A-cut working levels | invariant | | S9 |
| Target loudness | -14.5 LUFS (-14 to -15), true peak ≤ -1.5 dBTP, 35 Hz high-pass (Instagram master, references/audio.md) | invariant | | S9 |
| True peak | ≤ -1.5 dBTP on the encoded MP4 (master lands at -2.0) | invariant | | S9 |
| Hook pad | 0.12 s before, 0.15 s after | invariant | | S10.2 |
| Hook fades | 30/40 ms (TODO) | unclear | | S10.2 |
| Hooks loudness | match A-cut measured value | invariant rule | | S10.3 |
| Wipe | 0.18 s accent (cutout: dark + accent) | invariant | | S8.2, S10.8 |
| Body shift H | clip length | variable | `clipEnd - clipStart` | S8.2, §5 |
| Cold-open SFX | drop sfx-01; w8 on card, w1 on wipe | invariant | | S8.2 |
| Cutout hook offset | 80 px up (example) | variable | Head height in hooks minus body footage | S10.8 |
| VP9 alpha encode | `-c:v libvpx-vp9 -pix_fmt yuva420p -g 30 -crf 28 -b:v 0 -auto-alt-ref 0 -row-mt 1` | invariant | | S9.2 |
| remove-background quality | `--quality balanced` | invariant | | S9.2 |
| Filename | `name_YYYY-MM-DD_HH-MM-SS.mp4` | invariant | `date +%Y-%m-%d_%H-%M-%S` | §2.8 |
| CTA | "Comment BOOK" (example) | variable | From the creator | S4 |
| HyperFrames | 0.9.13/0.9.14 | invariant | | §3 |
| Remotion | 4.0.540 | invariant | | §3 |

