# Face track on the new A-roll (aroll_a5.mp4) for the camera of version A.
#   - Haar face detection on every 2nd frame (540x960), nearest-to-previous, gaps interpolated
#   - eye point = centre of the face box in x, 0.39 of the box height from its top in y
#   - written every 0.1 s, raw and smoothed (Gaussian, sigma 0.35 s; the cut at frame 1196 is not smoothed across)
#   - maps the old framing points (laptop etc.) from the v4 picture into the new, lens-corrected picture (homography from ORB matches)
# Output: face_track.json  (px of the 1080x1920 frame).   Run: python -I track.py
import json
import os
import subprocess

import cv2
import numpy as np
from scipy.ndimage import gaussian_filter1d

HERE = os.path.dirname(os.path.abspath(__file__))
NEW = os.path.join(HERE, "..", "..", "HyperFrames", "Ad01_A", "assets", "aroll.mp4")
OLD = os.path.join(HERE, "..", "v4", "hf", "assets", "aroll.mp4")
W, H, N, CUT = 540, 960, 2022, 1196
p = subprocess.Popen(["ffmpeg", "-v", "error", "-threads", "6", "-i", NEW, "-vf", f"scale={W}:{H}:flags=area", "-f", "rawvideo", "-pix_fmt", "gray", "-"], stdout=subprocess.PIPE)
casc = cv2.CascadeClassifier(cv2.data.haarcascades + "haarcascade_frontalface_default.xml")
det, last = {}, None
for n in range(N):
    buf = p.stdout.read(W * H)
    if len(buf) < W * H:
        break
    if n % 2:
        continue
    g = np.frombuffer(buf, np.uint8).reshape(H, W)
    d = casc.detectMultiScale(g, 1.08, 5, minSize=(70, 70))
    if not len(d):
        continue
    d = sorted(d, key=(lambda b: abs(b[0] + b[2] / 2 - last[0]) + abs(b[1] + b[3] / 2 - last[1])) if last else (lambda b: -b[2]))
    x, y, w, h = [float(v) for v in d[0]]
    if last is None or abs(x + w / 2 - last[0]) + abs(y + h / 2 - last[1]) < 70 or n == CUT:
        det[n] = (2 * (x + w / 2), 2 * (y + 0.39 * h), 2 * w, 2 * y, 2 * (y + h))
        last = (x + w / 2, y + h / 2)
p.kill()
ks = np.array(sorted(det))
arr = np.array([det[k] for k in ks])
print("faces on %d of %d sampled frames; largest gap %d frames" % (len(ks), N // 2, np.diff(ks).max()))
fr = np.arange(N)
raw = np.stack([np.interp(fr, ks, arr[:, i]) for i in range(5)], 1)          # per frame: ex, ey, box width, box top, box bottom
sm = raw.copy()
for a, b in ((0, CUT), (CUT, N)):
    sm[a:b] = gaussian_filter1d(raw[a:b], 0.35 * 30, axis=0, mode="nearest")
print("eye point x %.0f-%.0f, y %.0f-%.0f; box width %.0f-%.0f; jump at the cut: dx %+.0f dy %+.0f" % (
    sm[:, 0].min(), sm[:, 0].max(), sm[:, 1].min(), sm[:, 1].max(), sm[:, 2].min(), sm[:, 2].max(), sm[CUT, 0] - sm[CUT - 1, 0], sm[CUT, 1] - sm[CUT - 1, 1]))
for a, b in ((0, 60), (60, 200), (200, 370), (370, 560), (560, 1196), (1196, 1420), (1420, 1580), (1580, 1870), (1870, 2022)):
    s = sm[a:b]
    print("  frames %4d-%4d (%.1f-%.1f s): eye x %.0f..%.0f  y %.0f..%.0f  box %.0f..%.0f" % (a, b, a / 30, b / 30, s[:, 0].min(), s[:, 0].max(), s[:, 1].min(), s[:, 1].max(), s[:, 2].min(), s[:, 2].max()))


# ---- homography old picture -> new picture (static: lens correction + keystone)
def frame(path, n):
    raw_ = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-vf", f"select='eq(n,{n})',scale=1080:1920:flags=area", "-frames:v", "1", "-f", "rawvideo", "-pix_fmt", "gray", "-"],
                          capture_output=True, check=True).stdout
    return np.frombuffer(raw_, np.uint8).reshape(1920, 1080)


o, nw = frame(OLD, 600), frame(NEW, 600)
orb = cv2.ORB_create(6000)
k1, d1 = orb.detectAndCompute(o, None)
k2, d2 = orb.detectAndCompute(nw, None)
m = sorted(cv2.BFMatcher(cv2.NORM_HAMMING, crossCheck=True).match(d1, d2), key=lambda x: x.distance)[:1500]
Hm, inl = cv2.findHomography(np.float32([k1[x.queryIdx].pt for x in m]), np.float32([k2[x.trainIdx].pt for x in m]), cv2.RANSAC, 3.0)
pts = {"FACE": (533, 667), "LAP": (358, 1300), "LAP0": (273, 1300), "LAP2": (300, 1260)}
mapped = {k: [round(float(v), 1) for v in cv2.perspectiveTransform(np.float32([[v]]), Hm)[0, 0]] for k, v in pts.items()}
print("homography inliers %d of %d; old -> new points:" % (int(inl.sum()), len(m)), mapped)
step = 3                                                                        # every 0.1 s
out = dict(fps=30, step=step, cut=CUT, old_to_new=mapped,
           t=[round(n / 30, 3) for n in range(0, N, step)],
           eye=[[round(float(v), 1) for v in sm[n, :2]] for n in range(0, N, step)],
           raw=[[round(float(v), 1) for v in raw[n]] for n in range(0, N, step)],
           box=[[round(float(v), 1) for v in sm[n, 2:]] for n in range(0, N, step)])
json.dump(out, open(os.path.join(HERE, "face_track.json"), "w"))
# check picture: eye line and box on four frames
tiles = []
for n in (120, 270, 900, 1500):
    im = cv2.cvtColor(frame(NEW, n), cv2.COLOR_GRAY2BGR)
    ex, ey, bw, bt, bb = raw[n]
    cv2.rectangle(im, (int(ex - bw / 2), int(bt)), (int(ex + bw / 2), int(bb)), (0, 255, 255), 2)
    cv2.line(im, (0, int(ey)), (1080, int(ey)), (0, 255, 0), 2)
    tiles.append(im[::2, ::2])
cv2.imwrite(os.path.join(HERE, "t_track.jpg"), np.concatenate(tiles, 1), [cv2.IMWRITE_JPEG_QUALITY, 88])
