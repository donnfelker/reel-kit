"""Clean a transparent cutout with a person-only mask (MediaPipe selfie_multiclass): keeps hair, skin, clothes and the cap,
drops non-person objects the matting grabbed (ceiling fan). final alpha = matte alpha * feathered(dilated person mask, holes filled).
Writes a per-frame report: alpha pixels above the frame line outside the dilated person mask before cleaning, and after (must be 0).
usage: python clean_person.py <matte.webm> <source.mp4> <out.webm> <report.json> [--line 725] [--model selfie_multiclass.tflite]
  line  = y of the split frame top in source px: matte above it, outside the person, is counted and removed
  model = https://storage.googleapis.com/mediapipe-models/image_segmenter/selfie_multiclass_256x256/float32/latest/selfie_multiclass_256x256.tflite
Needs mediapipe (Tasks API; 1.x has no mp.solutions), opencv-python-headless<5, numpy. From Stop Stopping, 2026-11-10."""
import sys, json, subprocess, numpy as np, cv2, mediapipe as mp
from mediapipe.tasks.python import vision, BaseOptions
import argparse
ap = argparse.ArgumentParser(); ap.add_argument('matte'); ap.add_argument('src'); ap.add_argument('dst'); ap.add_argument('rep')
ap.add_argument('--line', type=int, default=725); ap.add_argument('--model', default='selfie_multiclass.tflite')
A = ap.parse_args(); matte, srcv, dst, rep = A.matte, A.src, A.dst, A.rep
W, H, LINE = 1080, 1920, A.line
seg = vision.ImageSegmenter.create_from_options(vision.ImageSegmenterOptions(
    base_options=BaseOptions(model_asset_path=A.model), running_mode=vision.RunningMode.VIDEO, output_category_mask=True))
dm = subprocess.Popen(["ffmpeg", "-v", "error", "-c:v", "libvpx-vp9", "-i", matte, "-f", "rawvideo", "-pix_fmt", "rgba", "-"], stdout=subprocess.PIPE)
ds = subprocess.Popen(["ffmpeg", "-v", "error", "-i", srcv, "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE)
enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgba", "-s", f"{W}x{H}", "-r", "30", "-i", "-",
                        "-c:v", "libvpx-vp9", "-pix_fmt", "yuva420p", "-g", "30", "-crf", "28", "-b:v", "0", "-auto-alt-ref", "0", "-row-mt", "1", dst], stdin=subprocess.PIPE)
GROW = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (13, 13))
out = []; n = 0
while True:
    b1 = dm.stdout.read(W * H * 4); b2 = ds.stdout.read(W * H * 3)
    if len(b1) < W * H * 4 or len(b2) < W * H * 3: break
    f = np.frombuffer(b1, np.uint8).reshape(H, W, 4).copy()
    rgb = np.frombuffer(b2, np.uint8).reshape(H, W, 3)
    cm = seg.segment_for_video(mp.Image(image_format=mp.ImageFormat.SRGB, data=np.ascontiguousarray(rgb)), int(n * 1000 / 30)).category_mask.numpy_view()
    p = (cm > 0).astype(np.uint8)
    if p.shape != (H, W): p = cv2.resize(p, (W, H), interpolation=cv2.INTER_NEAREST)
    k, lab, st, _ = cv2.connectedComponentsWithStats(p, 8)          # the person is the biggest blob
    if k > 1: p = (lab == 1 + int(np.argmax(st[1:, cv2.CC_STAT_AREA]))).astype(np.uint8)
    p = cv2.dilate(p, GROW)
    inv = (1 - p).astype(np.uint8); ff = inv.copy(); cv2.floodFill(ff, np.zeros((H + 2, W + 2), np.uint8), (0, 0), 2); p[ff == 1] = 1
    soft = cv2.GaussianBlur(p.astype(np.float32), (0, 0), 3)
    before = int(((f[:LINE, :, 3] > 40) & (p[:LINE] == 0)).sum())
    f[:, :, 3] = (f[:, :, 3].astype(np.float32) * np.clip(soft * 1.4, 0, 1)).astype(np.uint8)
    after = int(((f[:LINE, :, 3] > 40) & (p[:LINE] == 0)).sum())
    # top skin of the cap: only white mesh belongs within 14 px of the outline's top edge (above y 600).
    # dark or faint pixels there are fan-blade edge or ceiling haze riding on the cap.
    a = f[:, :, 3]; m = (a > 40)
    tops = np.argmax(m, axis=0); has = m.any(axis=0)
    yy = np.arange(H)[:, None]
    band = has[None, :] & (yy >= tops[None, :]) & (yy < tops[None, :] + 14) & (yy < 600)
    dark = rgb[:, :, :3].max(axis=2) < 110
    kill = band & (dark | (a < 160))
    kill = cv2.dilate(kill.astype(np.uint8), np.ones((3, 3), np.uint8)).astype(bool) & (yy < 600)
    f[:, :, 3][kill] = 0
    out.append({"frame": n, "fan_px_removed": before, "left_outside_person": after})
    enc.stdin.write(f.tobytes()); n += 1
enc.stdin.close(); enc.wait()
json.dump(out, open(rep, "w"))
print(n, "frames; frames with matte outside person (before):", sum(r["fan_px_removed"] > 200 for r in out), "; after:", sum(r["left_outside_person"] > 0 for r in out))
