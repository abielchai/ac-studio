# Before/after media for the overview page (one pair per change), written to Ads\Ad01_Aenderungen\media.
#   1 transition, 2 framing, 6 captions: clips / stills from the delivered v4 export and from the new control render
#   3 colour, 4 noise, 5 lens: the new picture chain run on the same 3 s of the source with exactly one step switched off,
#     so each pair shows only that one change
#   7 audio: voice alone, old (with room) and new (de-reverbed), same processing chain
# Run: python -I compare_clips.py
import os
import subprocess

from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
OUT = r"C:\Users\<nutzer>\Documents\Agentur Consulting\Ads\Ad01_Aenderungen\media"
SRC = r"G:\Agentur Consulting\02. Ads\Ad01 - Terminkalender\A-Roll\AZR_1300.MOV"
OLD = r"G:\Agentur Consulting\02. Ads\Ad01 - Terminkalender\Export\Ad01_Terminkalender_v4.mp4"
NEW = os.path.join(HERE, "render", "A_neu.mp4")
os.makedirs(OUT, exist_ok=True)
run = lambda cmd, **kw: subprocess.run(cmd, check=True, **kw)
X264 = ["-c:v", "libx264", "-preset", "slow", "-pix_fmt", "yuv420p", "-movflags", "+faststart"]


def clip(src, a, b, name, vf="scale=720:1280:flags=lanczos", crf=22, audio=False):
    run(["ffmpeg", "-v", "error", "-y", "-ss", str(a), "-to", str(b), "-i", src, "-vf", vf] + X264 + ["-crf", str(crf)] + (["-c:a", "aac", "-b:a", "160k"] if audio else ["-an"])
        + [os.path.join(OUT, name)])


def still(src, t, name, vf="scale=1080:1920:flags=lanczos"):
    run(["ffmpeg", "-v", "error", "-y", "-ss", str(t), "-i", src, "-frames:v", "1", "-vf", vf, "-q:v", "2", "-update", "1", os.path.join(OUT, name)])


# ---- 1 transition, 2 framing, 6 captions
clip(OLD, 0.0, 4.2, "1_fahrt_alt.mp4", audio=True)
clip(NEW, 0.0, 4.2, "1_fahrt_neu.mp4", audio=True)
clip(OLD, 5.6, 11.4, "2_bild_alt.mp4")
clip(NEW, 5.6, 11.4, "2_bild_neu.mp4")
still(OLD, 9.3, "2_bild_alt.jpg")
still(NEW, 9.3, "2_bild_neu.jpg")
still(OLD, 35.45, "6_captions_alt.jpg")
still(NEW, 35.45, "6_captions_neu.jpg")
clip(OLD, 33.6, 36.9, "6_captions_alt.mp4")
clip(NEW, 33.6, 36.9, "6_captions_neu.mp4")

# ---- 3 colour, 4 noise, 5 lens: one step of the chain switched off at a time (timeline frames 380-470 = 12.7-15.7 s, the wide shot)
DN = "atadenoise=0a=0.012:0b=0.024:1a=0.02:1b=0.04:2a=0.02:2b=0.04:s=9,deflicker=s=5:m=am"
LENS = "lenscorrection=k1=-0.07:k2=0:i=bilinear"
PERSP = "perspective=x0=0:y0=0:x1=2160:y1=0:x2=100:y2=3840:x3=2060:y3=3840:interpolation=cubic:sense=source"


def chain(name, dn=True, fix=True, lens=True):
    lut = "AC_NLog_to_Look.cube" if fix else "AC_NLog_to_Look_nofix.cube"
    vf = (f"fps=30,trim=start_frame=368:end_frame=470,setpts=PTS-STARTPTS,{DN if dn else 'null'},trim=start_frame=12,setpts=PTS-STARTPTS,format=gbrp16le,"
          f"lut3d=file={lut}:interp=tetrahedral,{LENS if lens else 'null'},scale=out_color_matrix=bt709:out_range=pc:sws_dither=ed,format=yuv420p,"
          f"{PERSP if lens else 'null'},unsharp=7:7:0.55:5:5:0")
    out = os.path.join(HERE, "render", name)
    run(["ffmpeg", "-v", "error", "-y", "-ss", "8.78", "-i", SRC, "-vf", vf, "-frames:v", "90", "-c:v", "libx264", "-preset", "veryfast", "-crf", "12", "-g", "30",
         "-color_range", "pc", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-an", out], cwd=HERE)
    return out


full = chain("cmp_full.mp4")
nofix = chain("cmp_nofix.mp4", fix=False)
nodn = chain("cmp_nodn.mp4", dn=False)
nolens = chain("cmp_nolens.mp4", lens=False)
still(nofix, 1.0, "3_farbe_alt.jpg")
still(full, 1.0, "3_farbe_neu.jpg")
# noise: the dark ceiling at 100 % (540x540 px of the 4K picture), brightened so that the noise can be seen at all
NOISE = "crop=540:540:1240:90,eq=gamma=2.4:contrast=1.25,scale=540:540"
clip(nodn, 0, 3, "4_rauschen_alt.mp4", vf=NOISE, crf=12)
clip(full, 0, 3, "4_rauschen_neu.mp4", vf=NOISE, crf=12)
# lens: stills with thin guide lines (vertical along the pillar)
for src, name in ((nolens, "5_objektiv_alt.jpg"), (full, "5_objektiv_neu.jpg")):
    still(src, 1.0, name)
    im = Image.open(os.path.join(OUT, name)).convert("RGB")
    d = ImageDraw.Draw(im)
    for x in (185, 331):
        d.line([(x, 70), (x, 1290)], fill=(255, 214, 10), width=2)
    im.save(os.path.join(OUT, name), quality=92)

# ---- 7 audio: 14 s of the voice alone
for src, name in ((os.path.join(HERE, "audio", "voice_v4_chain.wav"), "7_ton_alt.m4a"), (r"G:\Agentur Consulting\02. Ads\Ad01 - Terminkalender\HyperFrames\Ad01_A\assets\audio\voice.wav", "7_ton_neu.m4a")):
    run(["ffmpeg", "-v", "error", "-y", "-ss", "5.9", "-t", "14", "-i", src, "-af", "afade=t=in:d=0.05,afade=t=out:st=13.8:d=0.2", "-c:a", "aac", "-b:a", "192k", os.path.join(OUT, name)])
print("\n".join("%7.0f KB  %s" % (os.path.getsize(os.path.join(OUT, f)) / 1024, f) for f in sorted(os.listdir(OUT))))
