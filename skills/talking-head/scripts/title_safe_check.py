"""Title placement check for a 1080x1920 reel.

Rules:
  1. Top safe area: nothing above SAFE_TOP (iPhone status bar / Dynamic Island + Instagram Reels header).
  2. The title must clear the head in every sampled frame (head top = face top - HAIR * face height, minus MARGIN).
  3. If the top slot fails, recommend the next slot that passes: top (one line, smaller), then the bottom slot.
     Never move the video to make room without the user's approval.

Usage: python title_safe_check.py <video> --title-h <px> [--one-line-h <px>] [--until <s>] [--every 0.5] [--captions-top 1122]
  --until: only check frames up to this time (a title that leaves early, like an intro title)
Prints JSON: head-top stats, whether each slot passes, and the recommendation.
"""
import argparse, json, cv2, numpy as np
SAFE_TOP = 270          # y px: Instagram's top hard line; `reelkit titlecheck` passes the chosen platforms' line
SAFE_BOTTOM = 1250      # y px: Instagram's bottom hard line (1920 - 670); same
HAIR, MARGIN, CHIN = 0.32, 16, 1.12   # hair above the Haar face box, calibrated on the 2026-11-08 reel (0.29 measured)
ap = argparse.ArgumentParser()
ap.add_argument("video"); ap.add_argument("--title-h", type=int, required=True, help="title card height in px at its current size")
ap.add_argument("--one-line-h", type=int, default=0, help="height if set on one line, smaller (0 = skip)")
ap.add_argument("--every", type=float, default=0.5); ap.add_argument("--captions-top", type=int, default=1122)
ap.add_argument("--captions-h", type=int, default=112)
ap.add_argument("--safe-top", type=int, default=SAFE_TOP); ap.add_argument("--safe-bottom", type=int, default=SAFE_BOTTOM)
ap.add_argument("--until", type=float, default=0, help="only check frames before this time (s)")
ap.add_argument("--intro", action="store_true", help="a large intro title: captions wait for it, so try the chest slot (below the chin) after the top")
a = ap.parse_args()
SAFE_TOP, SAFE_BOTTOM = a.safe_top, a.safe_bottom
cas = cv2.CascadeClassifier(cv2.data.haarcascades + "haarcascade_frontalface_default.xml")
cap = cv2.VideoCapture(a.video); fps = cap.get(5); n = int(cap.get(7)); step = max(1, int(round(fps * a.every)))
tops, chins, missed, worst_t = [], [], 0, None
last = int(a.until * fps) if a.until else n
for i in range(0, min(n, last + 1), step):
    cap.set(cv2.CAP_PROP_POS_FRAMES, i); ok, f = cap.read()
    if not ok: break
    g = cv2.cvtColor(f, cv2.COLOR_BGR2GRAY)
    faces = cas.detectMultiScale(cv2.resize(g, None, fx=0.5, fy=0.5), 1.1, 6, minSize=(120, 120))
    if len(faces) == 0: missed += 1; continue
    x, y, w, h = [2 * v for v in max(faces, key=lambda r: r[2] * r[3])]
    ht = int(y - HAIR * h)
    if not tops or ht < min(tops): worst_t = round(i / fps, 2)
    tops.append(ht)
    chins.append(int(y + CHIN * h))
if not tops: print(json.dumps({"error": "no face found; inspect stills by eye"})); raise SystemExit(1)
head_min = min(tops); limit = head_min - MARGIN
slots = {}
slots["top"] = {"top": SAFE_TOP, "bottom": SAFE_TOP + a.title_h, "pass": SAFE_TOP + a.title_h <= limit}
if a.one_line_h:
    slots["top_one_line"] = {"top": SAFE_TOP, "bottom": SAFE_TOP + a.one_line_h, "pass": SAFE_TOP + a.one_line_h <= limit}
cap_bottom = a.captions_top + a.captions_h
bt = cap_bottom + 40
slots["bottom"] = {"top": bt, "bottom": bt + a.title_h, "pass": bt + a.title_h <= SAFE_BOTTOM}
if a.intro:   # captions are held until the intro title leaves, so the chest is free
    ct = max(chins) + MARGIN
    slots = {"top": slots["top"], "chest": {"top": ct, "bottom": ct + a.title_h, "pass": ct + a.title_h <= SAFE_BOTTOM}}
for k, v in slots.items():   # the tallest card that would fit in this slot
    v["room"] = (limit - SAFE_TOP) if k.startswith("top") else (SAFE_BOTTOM - v["top"])
order = ("top", "chest") if a.intro else ("top", "top_one_line", "bottom")
rec = next((k for k in order if k in slots and slots[k]["pass"]), "none: shrink the title, or ask the user before moving the video")
print(json.dumps({"safe_top": SAFE_TOP, "head_top_min": head_min, "chin_max": max(chins), "head_top_median": int(np.median(tops)), "worst_at_s": worst_t,
                  "frames_checked": len(tops), "frames_no_face": missed, "slots": slots, "recommend": rec}, indent=1))
