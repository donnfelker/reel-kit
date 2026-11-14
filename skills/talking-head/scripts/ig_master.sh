#!/bin/zsh
# Instagram master for a rendered mix (see references/audio.md).
# usage: ig_master.sh <in.mp4> <out-basename> [target LUFS, default -14.5]
# writes <out>.wav (24-bit) and <out>.mp4 (video copied, 320k AAC), then prints I / LRA / true peak for both.
set -e
IN=$1; OUT=$2; T=${3:--14.5}
[[ -z "$IN" || -z "$OUT" ]] && { echo "usage: ig_master.sh <in.mp4> <out-basename> [target LUFS]"; exit 1; }
# measure after the high-pass so the gain lands on target
I=$(ffmpeg -hide_banner -nostats -i "$IN" -af "highpass=f=35:poles=2,ebur128" -f null - 2>&1 | grep -E "^\s+I:" | tail -1 | awk '{print $2}')
G=$(python3 -c "print(round($T - ($I), 2))")
echo "measured $I LUFS, gain $G dB"
ffmpeg -hide_banner -loglevel error -y -i "$IN" -vn \
  -af "highpass=f=35:poles=2,volume=${G}dB,aresample=192000,alimiter=limit=0.794:attack=5:release=60:level=disabled,aresample=48000" \
  -c:a pcm_s24le "$OUT.wav"
ffmpeg -hide_banner -loglevel error -y -i "$IN" -i "$OUT.wav" -map 0:v -map 1:a -c:v copy -c:a aac -b:a 320k -ar 48000 -movflags +faststart "$OUT.mp4"
for f in "$OUT.wav" "$OUT.mp4"; do
  printf "%s: " "${f:t}"
  ffmpeg -hide_banner -nostats -i "$f" -af ebur128=peak=true -f null - 2>&1 | grep -E "^\s+(I|LRA|Peak):" | tr -s ' ' | tr '\n' ' '
  echo
done
echo "targets: I -14 to -15 LUFS, true peak <= -1.5 dBTP, LRA 5 to 8 LU (spoken word often sits ~4.5 to 5; don't expand it)"
