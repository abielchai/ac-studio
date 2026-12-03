# Builds the single N-Log LUT for version A: camera N-Log (as decoded RGB) -> approved look, in one step and at full precision.
#   stage 1 = the old first grade (AC_NLog_Look.cube + curves + colorbalance + saturation 1.06), sampled by pushing an identity
#             image through the same ffmpeg filters
#   stage 2 = AC_Final.cube (the look Abiel set at the Farb-Pult, input = stage 1)
#   stage 3 = neutral fix: cool, weakly saturated tones (table, pillar, walls, ceiling) lose their green-blue cast; skin hues and
#             strong blues (windows) are left alone.  Strength via argv[1] (default 0.65, 0 = off).
# Writes AC_NLog_to_Look.cube (source -> final), AC_Cut_to_Look.cube (old graded A-roll -> final, for the calendar patch)
# and, with strength 0, the *_nofix variants for the before/after comparison.   Run: python -I make_lut.py [strength]
import os
import subprocess
import sys

import cv2
import numpy as np
from scipy.interpolate import RegularGridInterpolator

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
LUTS = r"C:\Users\<nutzer>\.claude\skills\reel-edit\assets\luts"
STRENGTH = float(sys.argv[1]) if len(sys.argv) > 1 else 0.65
WHITE = float(sys.argv[2]) if len(sys.argv) > 2 else 0.0      # lifts bright, colourless tones (table, pillar, wall) towards white
SFX = sys.argv[3] if len(sys.argv) > 3 else ""
N = 65
ax = np.linspace(0, 1, N)
bb, gg, rr = np.meshgrid(ax, ax, ax, indexing="ij")                 # .cube order: red fastest
grid = np.stack([rr.ravel(), gg.ravel(), bb.ravel()], 1)

# ---- stage 1 through ffmpeg (identity image, 16 bit)
idp, outp = os.path.join(HERE, "_id.png"), os.path.join(HERE, "_id_out.png")
img = (grid.reshape(N * N, N, 3)[..., ::-1] * 65535 + 0.5).astype(np.uint16)
cv2.imwrite(idp, img)
GRADE = "curves=master='0/0.012 0.25/0.215 0.5/0.495 0.75/0.785 1/0.975',colorbalance=rs=-0.015:bs=0.015:rm=0.02:bm=-0.02:rh=0.04:gh=0.01:bh=-0.045"
subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", idp, "-vf", f"format=rgb48le,lut3d=file=AC_NLog_Look.cube:interp=tetrahedral,{GRADE},format=rgb48le", outp], check=True, cwd=LUTS)
s1 = cv2.imread(outp, cv2.IMREAD_UNCHANGED).astype(np.float64)[..., ::-1].reshape(-1, 3) / 65535
y = s1 @ np.array([0.299, 0.587, 0.114])                            # eq=saturation=1.06 worked on BT.601 chroma
s1 = np.clip(y[:, None] + 1.06 * (s1 - y[:, None]), 0, 1)
# The old chain went through 8 bit YUV at this point and lost about 2.4 levels of red and blue (rounding, measured with
# chain_check.py: cut = a * emulation + b per channel). The approved look was set on top of that, so it is reproduced here.
s1 = np.clip(s1 * np.array([1.0007, 1.0022, 0.9940]) + np.array([-2.38, 0.0, -2.29]) / 255, 0, 1)


def read_cube(path):
    n, rows = None, []
    for line in open(path):
        t = line.split()
        if t and t[0] == "LUT_3D_SIZE":
            n = int(t[1])
        elif t and (t[0][0].isdigit() or t[0][0] in "-."):
            rows.append([float(v) for v in t[:3]])
    return RegularGridInterpolator((np.linspace(0, 1, n),) * 3, np.array(rows).reshape(n, n, n, 3))


final = read_cube(os.path.join(ROOT, "grade2", "AC_Final.cube"))


def sstep(x, a, b):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def neutral_fix(rgb, k):
    if k <= 0:
        return rgb
    hsv = cv2.cvtColor(rgb.astype(np.float32).reshape(-1, 1, 3), cv2.COLOR_RGB2HSV).reshape(-1, 3).astype(np.float64)
    h, s = hsv[:, 0], hsv[:, 1]
    d = np.abs(np.mod(h - 190 + 180, 360) - 180)
    w = (1 - sstep(d, 55, 85)) * (1 - 0.55 * sstep(s, 0.30, 0.60))   # cool hues; strong blues keep most of their colour
    # towards the pixel's own luma (not HSV saturation, which would keep the brightest channel and so lift the dark ceiling)
    y = rgb @ np.array([0.2126, 0.7152, 0.0722])
    return np.clip(y[:, None] + (1 - k * w)[:, None] * (rgb - y[:, None]), 0, 1)


def write(name, data):
    with open(os.path.join(HERE, name), "w") as f:
        f.write('TITLE "%s"\nLUT_3D_SIZE %d\nDOMAIN_MIN 0 0 0\nDOMAIN_MAX 1 1 1\n' % (name, N))
        for r, g, b in data:
            f.write("%.6f %.6f %.6f\n" % (r, g, b))
    print("written", name)


def look(x, k):
    out = neutral_fix(np.clip(final(np.clip(x[:, ::-1], 0, 1)), 0, 1), k)
    if WHITE > 0:
        mx, mn = out.max(1), out.min(1)
        sat = (mx - mn) / np.maximum(mx, 1e-6)
        w = (1 - sstep(sat, 0.10, 0.26)) * sstep(mx, 0.28, 0.50)        # colourless and not dark: skin (saturation ~0.47) and the dark ceiling stay
        out = np.clip(out * (1 + WHITE * w)[:, None], 0, 1)
    return out


sfx = SFX or ("" if STRENGTH > 0 else "_nofix")
write(f"AC_NLog_to_Look{sfx}.cube", look(s1, STRENGTH))
write(f"AC_Cut_to_Look{sfx}.cube", look(grid, STRENGTH))
for p in (idp, outp):
    os.remove(p)
