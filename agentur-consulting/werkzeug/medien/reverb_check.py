# reverb_check.py <original.wav> <processed audio> <out_aligned.wav>
# Aligns the processed voice to the original (cross-correlation), matches its speech level, writes it as 48 kHz mono wav and
# measures the room: how fast the level falls after a word that is followed by a pause (word times from cut\cut.json).
# A dry studio voice falls much faster and lower than a voice with reverb.
import json
import subprocess
import sys

import numpy as np

SR = 48000
ROOT = r"G:\Agentur Consulting\02. Ads\Ad01 - Terminkalender\Arbeitsdateien"


def load(p):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", p, "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"], capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.float32).astype(np.float64)


a, b = load(sys.argv[1]), load(sys.argv[2])
n = min(len(a), len(b))
# lag: correlate the envelopes of a 20 s stretch, search +-80 ms
seg = slice(5 * SR, 25 * SR)
best, lag = -1, 0
for L in range(-3840, 3841, 8):
    x, y = a[seg], b[seg.start + L:seg.stop + L]
    c = float(np.dot(x, y) / (np.linalg.norm(x) * np.linalg.norm(y) + 1e-12))
    if c > best:
        best, lag = c, L
b = np.roll(b, -lag)[:n]
a = a[:n]
W = json.load(open(ROOT + r"\cut\cut.json", encoding="utf-8"))["words"]
speech = np.zeros(n, bool)
for w in W:
    speech[int(w["s"] * SR):int(w["e"] * SR)] = True
gain = np.sqrt((a[speech] ** 2).mean() / (b[speech] ** 2).mean())
b *= gain
subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "f32le", "-ar", str(SR), "-ac", "1", "-i", "-", "-c:a", "pcm_s24le", sys.argv[3]], input=b.astype(np.float32).tobytes(), check=True)


def db(x):
    return 10 * np.log10((x ** 2).mean() + 1e-12)


def decay(x):
    rows = []
    for i, w in enumerate(W[:-1]):
        gap = W[i + 1]["s"] - w["e"]
        if gap < 0.30:
            continue
        e = int(w["e"] * SR)
        ref = db(x[e - int(0.15 * SR):e])
        rows.append([db(x[e + int(t0 * SR):e + int(t1 * SR)]) - ref for t0, t1 in ((0.02, 0.07), (0.07, 0.15), (0.15, 0.25))])
    return np.mean(rows, 0), len(rows)


pause = ~speech
pause[:int(0.2 * SR)] = False
(da, k), (dbb, _) = decay(a), decay(b)
print("lag %.1f ms, correlation %.3f, level match %+.1f dB, %d word ends with a pause" % (lag / SR * 1000, best, 20 * np.log10(gain), k))
print("level after the word ends, relative to the word (dB):   20-70 ms   70-150 ms   150-250 ms")
print("  original   %38.1f %10.1f %11.1f" % tuple(da))
print("  processed  %38.1f %10.1f %11.1f" % tuple(dbb))
print("level in all pauses relative to speech: original %.1f dB, processed %.1f dB" % (db(a[pause]) - db(a[speech]), db(b[pause]) - db(b[speech])))
