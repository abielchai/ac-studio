# Cuts the breathing pauses out of version A, in place in HyperFrames\Ad01_A\index.html (client feedback 2, 19 Nov).
# Every pause of 0.3 s or more between two words is shortened to about 0.15 s (frame-snapped). The A-roll is not re-encoded:
# it is played as one <video> per kept range (data-media-start); everything that carries a time (captions, camera table,
# screen scenes, sounds, the page behind the speaker, the grey card) is moved by the same map, and the voice is cut the same way.
# Run once: python retime.py   (a backup of index.html is written first)
import json
import math
import os
import re
import shutil

import numpy as np
from scipy.io import wavfile

HERE = os.path.dirname(os.path.abspath(__file__))
PROJ = r"G:\Agentur Consulting\02. Ads\Ad01 - Terminkalender\HyperFrames\Ad01_A"
IDX = os.path.join(PROJ, "index.html")
s = open(IDX, encoding="utf-8").read()
assert "const SRC" not in s, "already retimed"
shutil.copy2(IDX, os.path.join(PROJ, "index_vor_Atmer.html.bak"))
W = json.load(open(os.path.join(HERE, "..", "cut", "cut.json"), encoding="utf-8"))["words"]
OLD = 67.41
F = 30.0
cuts = []                                             # removed ranges in old time, frame aligned
for i in range(len(W) - 1):
    e, n = W[i]["e"], W[i + 1]["s"]
    if n - e >= 0.3:
        a, b = math.ceil((e + 0.07) * F) / F, math.floor((n - 0.08) * F) / F
        if b - a >= 2 / F - 1e-9:
            cuts.append((a, b))
removed = sum(b - a for a, b in cuts)
DUR = round(OLD - removed, 2)


def new(t):
    out = t
    for a, b in cuts:
        if t >= b:
            out -= b - a
        elif t > a:
            out -= t - a
    return out


r3 = lambda t: round(new(t), 3)
fr = lambda t: math.floor(round(new(t) * F) / F * 1e4) / 1e4            # frame aligned, rounded down (as in build_A)
kept, p = [], 0.0
for a, b in cuts:
    kept.append((p, a))
    p = b
kept.append((p, OLD))


def one(old, repl):
    global s
    assert s.count(old) == 1, (old[:70], s.count(old))
    s = s.replace(old, repl)


def segs(t0, t1, media0):
    """kept pieces of the old range [t0, t1) as (new start, duration, media start); media0 = media time at old t0"""
    out = []
    for a, b in kept:
        x, y = max(a, t0), min(b, t1)
        if y - x > 1e-6:
            out.append((round(new(x), 4), round(y - x + 0.002, 4), round(media0 + x - t0, 4)))
    return out


# ---- 1. video that must stay in step with the footage: A-roll, the speaker's matte, the page recording
one('<video id="aroll" class="clip" src="assets/aroll.mp4" muted playsinline data-start="0" data-duration="67.41" data-media-start="0" data-track-index="0"></video>',
    "".join(f'<video id="aroll-{i + 1}" class="clip" src="assets/aroll.mp4" muted playsinline data-start="{a}" data-duration="{d}" data-media-start="{m}" data-track-index="0"></video>'
            for i, (a, d, m) in enumerate(segs(0, OLD, 0))))
one('<video id="pgv" src="assets/screen/cases_sync.mp4" muted playsinline data-start="46.7" data-duration="5.76" data-media-start="0.567" data-track-index="2"></video>',
    "".join(f'<video id="pgv-{i + 1}" src="assets/screen/cases_sync.mp4" muted playsinline data-start="{a}" data-duration="{d}" data-media-start="{m}" data-track-index="2"></video>'
            for i, (a, d, m) in enumerate(segs(46.7, 52.46, 0.567))))
one('<video id="mat" class="clip" src="assets/matte_p9.webm" muted playsinline data-start="46.7" data-duration="5.76" data-media-start="3.2" data-track-index="1"></video>',
    "".join(f'<video id="mat-{i + 1}" class="clip" src="assets/matte_p9.webm" muted playsinline data-start="{a}" data-duration="{d}" data-media-start="{m}" data-track-index="1"></video>'
            for i, (a, d, m) in enumerate(segs(46.7, 52.46, 3.2))))
assert "#aroll" not in s and "#pgv" not in s and "#mat" not in s

# ---- 2. every other timed element
def timed(m):
    tag = m.group(0)
    if re.search(r'id="(aroll|pgv|mat)-\d+"', tag):
        return tag
    st = float(re.search(r'data-start="([\d.]+)"', tag).group(1))
    dm = re.search(r'data-duration="([\d.]+)"', tag)
    if 'id="root"' in tag or 'id="vo"' in tag or 'id="music"' in tag:
        return tag.replace(dm.group(0), f'data-duration="{DUR}"')
    tag = tag.replace(f'data-start="{st:g}"' if f'data-start="{st:g}"' in tag else re.search(r'data-start="[\d.]+"', tag).group(0), f'data-start="{r3(st)}"')
    if dm and "<audio" not in tag:
        d = float(dm.group(1))
        tag = tag.replace(dm.group(0), f'data-duration="{round(new(st + d) - new(st), 3)}"')
    return tag


s = re.sub(r'<(?:div|video|audio)\b[^>]*\bdata-start="[\d.]+"[^>]*>', timed, s)
s = re.sub(r'data-t="([\d.]+)"', lambda m: f'data-t="{r3(float(m.group(1)))}"', s)
s = re.sub(r'data-a="([\d.]+)"', lambda m: f'data-a="{r3(float(m.group(1)))}"', s)
s = re.sub(r"data-x='(\[\[.*?\]\])'", lambda m: "data-x='" + json.dumps([[r3(t), x, d] for t, x, d in json.loads(m.group(1))]) + "'", s)
pts = [(0, 0), (0.25, 0.233), (5.5, 0.233), (7.0, 0.093), (round(DUR - 1.3, 2), 0.093), (DUR, 0)]
s, n = re.subn(r'"points":\[\{"t":0,"v":0\}.*?\]\}\]\}', '"points":[' + ",".join('{"t":%s,"v":%s}' % p for p in pts) + "]}]}", s, count=1)
assert n == 1

# ---- 3. script: duration, camera table, screen scenes, page, card; the face track is read in source time
one("const DUR = 67.41;", f"const DUR = {DUR};")
s, n = re.subn(r"\n        \[([\d.]+), \"", lambda m: f'\n        [{fr(float(m.group(1)))}, "', s)
assert n == 15, n
one("const SPLITS = [[18.3666, 25.2666], [26.5, 32.0666], [36.8, 39.8666], [62.4, 67.41]];",
    "const SPLITS = " + json.dumps([[fr(a), fr(b) if b < OLD else DUR] for a, b in ((18.3666, 25.2666), (26.5, 32.0666), (36.8, 39.8666), (62.4, OLD))]) + ";")
for old_line, nums in (('S("#win", W1, 18.3666); Z(W1, P1, 21.55); Z(P1, P2, 23.35, 0.9);', ("18.3666", "21.55", "23.35")), ('S("#win", W1, 26.5); Z(W1, B1, 27.6);', ("26.5", "27.6")),
                       ('S("#win", B1, 36.8); Z(B1, B2, 37.12, 0.95);', ("36.8", "37.12")), ('S("#win", H1, 62.4); Z(H1, W1, 64.3, 1.1);', ("62.4", "64.3")),
                       ('ease: "power3.out" }, 46.85);', ("46.85",)), ('ease: "power2.in" }, 52.17);', ("52.17",)), ('duration: 0.26, ease: "power2.out" }, 39.55);', ("39.55",)),
                       ("+all[i + 1].dataset.a - 0.08 : 44.05;", ("44.05",)), ('duration: 0.3, ease: "power2.inOut" }, 44.08);', ("44.08",))):
    line = old_line
    for x in nums:
        line = line.replace(", " + x, ", " + str(fr(float(x)) if "." in x and len(x.split(".")[1]) == 4 or x in ("26.5", "36.8", "62.4") else r3(float(x)))) if ", " + x in line else line.replace(x, str(r3(float(x))))
    one(old_line, line)
acc, table = 0.0, []
for a, b in cuts:
    table.append([round(a - acc, 4), round(acc + b - a, 4)])
    acc += b - a
one("      const eyeAt = (t) => {\n        const i = Math.max(0, Math.min(FACE.length - 1, t * 10)),",
    "      // Die Atempausen sind herausgeschnitten: CUTS = [Zeit im Video, bis dahin entfernte Sekunden]. SRC rechnet zurueck auf die Zeit im Material.\n"
    f"      const CUTS = {json.dumps(table)};\n"
    "      const SRC = (t) => { let d = 0; for (const [at, off] of CUTS) if (t >= at) d = off; return t + d; };\n"
    "      const eyeAt = (t) => {\n        const i = Math.max(0, Math.min(FACE.length - 1, SRC(t) * 10)),")
open(IDX, "w", encoding="utf-8", newline="\n").write(s)

# ---- 4. the voice, cut the same way (3 ms fades at every join)
vp = os.path.join(PROJ, "assets", "audio", "voice.wav")
keep = os.path.join(PROJ, "assets", "audio", "voice_mit_Atmern.wav")
if not os.path.exists(keep):
    shutil.copy2(vp, keep)
sr, x = wavfile.read(keep)
parts, fade = [], int(0.003 * sr)
for a, b in kept:
    seg = x[int(round(a * sr)):int(round(b * sr))].astype(np.float32)
    ramp = np.linspace(0, 1, fade, dtype=np.float32)[:, None] if seg.ndim == 2 else np.linspace(0, 1, fade, dtype=np.float32)
    seg[:fade] *= ramp
    seg[-fade:] *= ramp[::-1]
    parts.append(seg)
wavfile.write(vp, sr, np.concatenate(parts).round().astype(np.int16))
print("cuts: %d, removed %.2f s, new duration %.2f s" % (len(cuts), removed, DUR))
print("removed ranges (old time):", [(round(a, 2), round(b, 2)) for a, b in cuts])
