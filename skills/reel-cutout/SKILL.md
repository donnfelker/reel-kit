---
name: reel-cutout
description: Cutout layouts for talking-head reels: remove the background, clean the matte with a person mask so ceiling fans and props don't ride along, check it frame by frame, and build the split window (A-roll shrinks into a frame at the bottom, the head breaks out above it, a B-roll or photo card plays on top with labels). Use when the user wants "me cut out below and B-roll on top", a cutout hook, or reports junk around their head in a cutout. Not for a new reel: /reel-kit:talking-head runs this stage as part of the whole flow.
---

# Reel cutout and split window

> Part of the `/reel-kit:talking-head` flow, which runs this skill at the right stage. For a new reel, start with `/reel-kit:talking-head`; use this skill directly only to redo this one part. `$STATE` is the user's state folder (`$K state` prints it). When you start this stage and when you stop for the user, write `reel.json` → `status` (`stage`, `waiting_on`, `updated`) so `/reel-kit:talking-head` can resume.

`K=${CLAUDE_PLUGIN_ROOT}/skills/reel-kit/bin/reelkit`. Show the look on a contact sheet first (`$K sheet`), and build only after approval.

## 1. Background removal: on the windows only

Version: profile `hyperframes_version` (default 0.9.13). Removing the background is slow, so run it only on the stretches the split windows cover, and start it early in the background.
```sh
ffmpeg -ss <cut_at> -to <window end + 0.6> -i work/acut-norm.mp4 -c:v libx264 -crf 17 -g 30 -an work/cutout/seg1.mp4
npx --yes hyperframes@<version> remove-background work/cutout/seg1.mp4 -o work/cutout/seg1-cutout.webm --quality balanced
```

## 2. Clean the matte with a person mask

The matting grabs objects near the head (a ceiling fan, a lamp). Largest-blob and color cleanups eat hair at the edges and inside a hat, so use the person mask instead:
```sh
[ -d work/.venv ] || if command -v uv >/dev/null; then uv venv --python 3.12 work/.venv; else python3 -m venv work/.venv; fi
PY=work/.venv/bin/python; [ -e "$PY" ] || PY=work/.venv/Scripts/python.exe    # Windows
if command -v uv >/dev/null; then uv pip install --python "$PY" mediapipe "opencv-python-headless<5" "opencv-contrib-python<5" numpy
else "$PY" -m pip install mediapipe "opencv-python-headless<5" "opencv-contrib-python<5" numpy; fi
curl -sSLo work/cutout/selfie_multiclass.tflite https://storage.googleapis.com/mediapipe-models/image_segmenter/selfie_multiclass_256x256/float32/latest/selfie_multiclass_256x256.tflite
"$PY" ${CLAUDE_PLUGIN_ROOT}/skills/reel-kit/scripts/clean_person.py work/cutout/seg1-cutout.webm work/cutout/seg1.mp4 \
  work/cutout/seg1-clean-g30.webm work/cutout/seg1-report.json --line 725 --model work/cutout/selfie_multiclass.tflite
```
- Run the install even when reel-storyboard already made `work/.venv`: that venv has no mediapipe. mediapipe pulls in `opencv-contrib-python`, so it is pinned `<5` too, or it swaps the venv's OpenCV 4 for 5.
- It writes a `-g 30` VP9 file with alpha.
- The report counts, per frame, the matte left above the frame line outside the person. After cleaning it must be 0 in every frame.
- MediaPipe 1.x has no `mp.solutions`; the script uses the Tasks `ImageSegmenter`.

## 3. Check it frame by frame (before saying it's done)

```sh
$K mattecheck work/cutout/seg1-clean-g30.webm --line 725
```
This puts 12 frames over magenta, with the frame line in yellow. Look for blades, ceiling haze and holes in the hair or cap. Rule: check every frame of the cut, and never block out the head. For a problem time, grab single frames at full size.

## 4. The split plate (scenes.json)

```json
{"id": "w1", "type": "split", "s": 1.62, "e": 9.40, "cutout": "work/cutout/seg1-clean-g30.webm", "cut_at": 1.5,
 "slides": [{"s": 1.62, "e": 3.37, "video": "raw/broll/gym.mp4", "pos": "50% 55%"},
            {"s": 12.5, "e": 14.7, "text": "I was…", "type": true},
            {"s": 14.7, "e": 16.8, "image": "raw/where/dog.jpg", "label": "I was… hanging with the dog", "kb": "in"},
            {"s": 18.8, "e": 20.8, "image": "raw/where/beach.jpg", "label": "I was… at the beach", "kb": "out", "label_side": "right"}]}
```
- **Layout:**
  - The A-roll scales to 0.8 into a frame at x 110 to 970, y 1220 to 1860.
  - The head breaks out above it from the cutout layer.
  - The card sits at y 350 to 890.
  - Captions move to y 902 in ink during the window.
  - The page turns paper-colored.
- **`cut_at`** is where the segment file starts in A-cut time. The window's `s` must be at or after it.
- **Slides:** `video`, `image` or `text`.
  - `kb: "in"` pushes in, `"out"` pulls back. Use `"out"` with `kb_origin` toward the face side to show more of the person.
  - `type: true` types the text out under the typing SFX.
  - Labels pop in with a rising pop each. Use `label_side: "right"` to keep a label off a face.
  - Labels repeat the lead-in ("I was… at the beach").
- **SFX** are automatic: w1 in and out, w6 on each slide change, pops on labels, typing.

Then `$K validate && $K sheet` and show the sheet plus the `mattecheck` grids: this is the **cutout mock** stop, part of Stop 2 (Storyboard). Only after the user approves: `$K build && $K render --name <slug>_<theme>_cutout` (reel-build). Look at frames inside each window in the grid. A test render had all 16 SFX audible and came in at -14.6 LUFS.

## Cutout hooks and the full-reel cutout

The full-reel cutout (head over a paper background, pill at y 1450) and cutout hook variants use talking-head Stage 11 and `${CLAUDE_PLUGIN_ROOT}/skills/talking-head/scripts/variants/make_cutout_hook.py`. Offset the hook clip by the head-height difference so the head breaks out at the same height.
