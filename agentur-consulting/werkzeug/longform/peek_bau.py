"""Sneak Peek fürs Intro: Momente aus dem fertigen Export, auf 78 % verkleinert, auf unscharfem dunklem Hintergrund mit Glow.
Aufruf: python peek_bau.py   -> Export\Resolve\Sneak Peek\peek_N_<Name>.mov (ProRes 422 HQ, je 36 Bilder, mittlere 22 sind gedacht)"""
import os, subprocess, sys
from PIL import Image, ImageDraw, ImageFilter
P = os.path.join("D:" + os.sep, "Agentur Consulting", "03. YouTube", "01 - 26 Agenturen geholfen")
QUELLE = os.path.join(P, "Export", "Export_02.mov"); ZIEL = os.path.join(P, "Export", "Resolve", "Sneak Peek"); os.makedirs(ZIEL, exist_ok=True)
F = 30000 / 1001; W, H = 1498, 842; X, Y = (1920 - W) // 2, (1080 - H) // 2; R = 30
# (Name, Bild in der Timeline, bei dem der Ausschnitt beginnt)
WAHL = [("Garantie", 4517 + 400), ("Bewerberpool", 8952 + 260), ("Wochenplan", 12886 + 220), ("Zwei Ergebnisse", 20895 + 235), ("Rechnung", 32784 + 300)]
maske = Image.new("L", (W, H), 0); ImageDraw.Draw(maske).rounded_rectangle((0, 0, W - 1, H - 1), R, fill=255); maske.save(os.path.join(ZIEL, "_maske.png"))
g = Image.new("L", (1920, 1080), 0); ImageDraw.Draw(g).rounded_rectangle((X - 6, Y - 6, X + W + 6, Y + H + 6), R + 6, fill=255)
a = g.filter(ImageFilter.GaussianBlur(46)).point(lambda v: int(v * 0.55))
glow = Image.new("RGBA", (1920, 1080), (120, 168, 255, 0)); glow.putalpha(a)
rand = Image.new("L", (1920, 1080), 0); ImageDraw.Draw(rand).rounded_rectangle((X - 2, Y - 2, X + W + 1, Y + H + 1), R + 2, fill=90)
glow.alpha_composite(Image.merge("RGBA", [Image.new("L", (1920, 1080), 255)] * 3 + [rand])); glow.save(os.path.join(ZIEL, "_glow.png"))
N = int(sys.argv[1]) if len(sys.argv) > 1 else 36
for i, (name, bild) in enumerate(WAHL):
    aus = os.path.join(ZIEL, "peek_%d_%s.mov" % (i + 1, name))
    fg = ("[0:v]split=2[a][b];[a]scale=2496:1404,crop=1920:1080,gblur=sigma=34,lutyuv=y=val*0.5[bg];"
          "[b]scale=%d:%d:flags=lanczos,format=rgba[c];[c][1:v]alphamerge[k];[bg][2:v]overlay=0:0[bg2];[bg2][k]overlay=%d:%d,format=yuv422p10le" % (W, H, X, Y))
    r = subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", "%.4f" % ((bild - 7) / F), "-i", QUELLE, "-loop", "1", "-i", os.path.join(ZIEL, "_maske.png"), "-loop", "1", "-i", os.path.join(ZIEL, "_glow.png"),
                        "-filter_complex", fg, "-frames:v", str(N), "-r", "30000/1001", "-an", "-c:v", "prores_ks", "-profile:v", "3", "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709", aus])
    print(name, r.returncode, os.path.getsize(aus) if os.path.exists(aus) else 0)
