"""Score frames for a cover: face on camera, eyes open, sharp. Runs in the video folder's work/.venv (OpenCV).

Usage: python frame_scores.py <video> <t> [<t> ...]
Prints JSON, one row per time: {"t", "face": [x, y, w, h] or null (px of the source frame), "eyes": n, "sharp": float}.
eyes counts open eyes the Haar eye cascade finds in the top half of the face (it misses most closed eyes).
sharp is the variance of the Laplacian over the face (the whole frame when there is no face).
"""
import json, sys, cv2

video, times = sys.argv[1], [float(x) for x in sys.argv[2:]]
faces = cv2.CascadeClassifier(cv2.data.haarcascades + "haarcascade_frontalface_default.xml")
eyes = cv2.CascadeClassifier(cv2.data.haarcascades + "haarcascade_eye.xml")
cap = cv2.VideoCapture(video)
rows = []
for t in times:
    cap.set(cv2.CAP_PROP_POS_MSEC, t * 1000)
    ok, f = cap.read()
    if not ok:
        rows.append({"t": t, "face": None, "eyes": 0, "sharp": 0.0})
        continue
    g = cv2.cvtColor(f, cv2.COLOR_BGR2GRAY)
    k = 0.5
    fs = faces.detectMultiScale(cv2.resize(g, None, fx=k, fy=k), 1.1, 6, minSize=(60, 60))
    box, n, roi = None, 0, g
    if len(fs):
        x, y, w, h = [int(v / k) for v in max(fs, key=lambda r: r[2] * r[3])]
        box, roi = [x, y, w, h], g[y:y + h, x:x + w]
        top = roi[: h // 2]
        n = len(eyes.detectMultiScale(top, 1.1, 5, minSize=(max(12, w // 10), max(12, w // 10))))
    rows.append({"t": t, "face": box, "eyes": min(n, 2), "sharp": round(float(cv2.Laplacian(roi, cv2.CV_64F).var()), 1)})
print(json.dumps(rows))
