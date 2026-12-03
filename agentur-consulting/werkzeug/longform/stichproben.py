"""Stichproben aus einem Video als ein Übersichtsbild.
Aufruf: python stichproben.py <video> <ausgabe.jpg> <t1,t2,...> [lut]     lut = Platzhalter-LUT anwenden (für die Log-Ebene)"""
import subprocess
import sys
from pathlib import Path
from PIL import Image, ImageDraw

video, ziel, zeiten = sys.argv[1], Path(sys.argv[2]), [float(x) for x in sys.argv[3].split(",")]
lut = len(sys.argv) > 4
esc = lambda p: str(p).replace("\\", "/").replace(":", "\\:")
NLOG = esc(r"C:\Users\<nutzer>\Documents\Agentur Consulting\Plugin\agentur-consulting\skills\ad\luts\AC_NLog_to_Look_w2.cube")
B, H = 640, 360
spalten = 3
blatt = Image.new("RGB", (spalten * B, -(-len(zeiten) // spalten) * (H + 22)), "#101012")
for n, t in enumerate(zeiten):
    tmp = ziel.with_name(f"_tmp{n}.jpg")
    vf = (f"format=gbrp16le,lut3d=file='{NLOG}':interp=tetrahedral," if lut else "") + f"scale={B}:{H}"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{t}", "-i", video, "-frames:v", "1", "-vf", vf, str(tmp)])
    x, y = (n % spalten) * B, (n // spalten) * (H + 22)
    if tmp.exists():
        blatt.paste(Image.open(tmp), (x, y + 22))
        tmp.unlink()
    ImageDraw.Draw(blatt).text((x + 6, y + 5), f"{int(t // 60)}:{t % 60:04.1f}", fill="#ffffff")
blatt.save(ziel, quality=85)
print(ziel)
