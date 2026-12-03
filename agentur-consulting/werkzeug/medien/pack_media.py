# Compact copies of all media of the overview page, small enough to be embedded in ONE html file (artifact limit: 16 MB
# for the whole page including data URIs, i.e. about 11.5 MB of raw media). Output: A5\pack\  +  a size table.
# Run: python -I pack_media.py
import os
import subprocess

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "pack")
MEDIA = r"C:\Users\<nutzer>\Documents\Agentur Consulting\Ads\Ad01_Aenderungen\media"
OLD = r"G:\Agentur Consulting\02. Ads\Ad01 - Terminkalender\Export\Ad01_Terminkalender_v4.mp4"
NEW = os.path.join(HERE, "render", "A_neu.mp4")
TESTS = os.path.join(HERE, "render", "tests")
os.makedirs(OUT, exist_ok=True)
X = ["-c:v", "libx264", "-preset", "veryslow", "-pix_fmt", "yuv420p", "-movflags", "+faststart"]


def enc(src, name, vf, crf, a=None, b=None, audio=None):
    cmd = ["ffmpeg", "-v", "error", "-y"]
    if a is not None:
        cmd += ["-ss", str(a), "-to", str(b)]
    cmd += ["-i", src, "-vf", vf] + X + ["-crf", str(crf)] + (["-c:a", "aac", "-b:a", audio, "-ac", "2"] if audio else ["-an"]) + [os.path.join(OUT, name)]
    subprocess.run(cmd, check=True)


S = "scale=432:768:flags=lanczos"
enc(NEW, "full.mp4", "scale=540:960:flags=lanczos", 27, audio="80k")
for n, (a, b) in {"1_fahrt": (0.0, 4.2), "2_bild": (5.6, 11.4), "6_captions": (33.6, 36.9)}.items():
    enc(OLD, n + "_alt.mp4", S, 26, a, b)
    enc(NEW, n + "_neu.mp4", S, 26, a, b)
NOISE = "crop=540:540:1240:90,eq=gamma=2.4:contrast=1.25,scale=400:400:flags=lanczos"
enc(os.path.join(HERE, "render", "cmp_nodn.mp4"), "4_rauschen_alt.mp4", NOISE, 21, 0, 2)
enc(os.path.join(HERE, "render", "cmp_full.mp4"), "4_rauschen_neu.mp4", NOISE, 21, 0, 2)
tests = sorted(f[:-4] for f in os.listdir(TESTS) if f.endswith(".mp4") and f[0] in "189" and "_" in f)
for t in tests:
    enc(os.path.join(TESTS, t + ".mp4"), t + ".mp4", S, 27, audio="64k")
    Image.open(os.path.join(MEDIA, t + ".jpg")).convert("RGB").resize((432, 768), Image.LANCZOS).save(os.path.join(OUT, t + ".jpg"), quality=72, optimize=True)
for n in ("3_farbe_alt", "3_farbe_neu", "5_objektiv_alt", "5_objektiv_neu"):
    Image.open(os.path.join(MEDIA, n + ".jpg")).convert("RGB").resize((720, 1280), Image.LANCZOS).save(os.path.join(OUT, n + ".jpg"), quality=80, optimize=True)
subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", "9.0", "-i", NEW, "-frames:v", "1", "-vf", "scale=540:960:flags=lanczos", "-q:v", "4", "-update", "1", os.path.join(OUT, "full.jpg")], check=True)
for src, name in ((os.path.join(HERE, "audio", "voice_v4_chain.wav"), "7_ton_alt.m4a"), (r"G:\Agentur Consulting\02. Ads\Ad01 - Terminkalender\HyperFrames\Ad01_A\assets\audio\voice.wav", "7_ton_neu.m4a")):
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", "5.9", "-t", "14", "-i", src, "-af", "afade=t=in:d=0.05,afade=t=out:st=13.8:d=0.2", "-ac", "1", "-c:a", "aac", "-b:a", "96k",
                    os.path.join(OUT, name)], check=True)
tot = 0
for f in sorted(os.listdir(OUT)):
    n = os.path.getsize(os.path.join(OUT, f))
    tot += n
    print("%7.0f KB  %s" % (n / 1024, f))
print("total %.2f MB raw -> about %.2f MB as data URIs" % (tot / 1e6, tot * 4 / 3 / 1e6))
