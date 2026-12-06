# Icon für die Mac-App: das blaue Zeichen aus logo.svg auf dunklem, abgerundetem Quadrat (macOS-Raster 824/1024)
import sys
from PIL import Image, ImageDraw
N = 4096; S = N / 1024
img = Image.new("RGBA", (N, N), (0, 0, 0, 0)); d = ImageDraw.Draw(img)
k0, k1 = 100 * S, 924 * S
for i in range(int(k1 - k0)):                 # leichter Verlauf von oben nach unten
    t = i / (k1 - k0); c = tuple(int(a + (b - a) * t) for a, b in zip((34, 34, 40), (10, 10, 13)))
    d.line([(k0, k0 + i), (k1, k0 + i)], fill=c + (255,))
maske = Image.new("L", (N, N), 0); ImageDraw.Draw(maske).rounded_rectangle([k0, k0, k1, k1], radius=185 * S, fill=255)
hg = Image.new("RGBA", (N, N), (0, 0, 0, 0)); hg.paste(img, (0, 0), maske); img = hg; d = ImageDraw.Draw(img)
P = [([(11.272, .694), (2.565, .694), (0, 22.999), (8.708, 22.999)], (0, 122, 255)),
     ([(10.664, 5.988), (0, 23), (8.707, 23)], (0, 109, 227)),
     ([(19.365, 5.988), (10.657, 5.988), (8.093, 28.293), (16.8, 28.293)], (20, 168, 255))]
w, h, y0 = 19.365, 28.293 - .694, .694
s = 470 * S / h; ox = N / 2 - w * s / 2; oy = N / 2 - h * s / 2
for pts, c in P:
    d.polygon([(ox + x * s, oy + (y - y0) * s) for x, y in pts], fill=c + (255,))
img.resize((1024, 1024), Image.LANCZOS).save(sys.argv[1])
