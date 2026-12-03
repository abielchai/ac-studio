# Contact strip: python strip.py <out.jpg> <cols> <scale> <img> [<img> ...]   (labels each tile with its file name)
import os, sys
from PIL import Image, ImageDraw

out, cols, scale = sys.argv[1], int(sys.argv[2]), float(sys.argv[3])
files = sys.argv[4:]
ims = [Image.open(f).convert("RGB") for f in files]
w, h = int(ims[0].width * scale), int(ims[0].height * scale)
rows = (len(ims) + cols - 1) // cols
sheet = Image.new("RGB", (cols * w, rows * h), (20, 20, 20))
d = ImageDraw.Draw(sheet)
for i, (im, f) in enumerate(zip(ims, files)):
    x, y = (i % cols) * w, (i // cols) * h
    sheet.paste(im.resize((w, h), Image.LANCZOS), (x, y))
    d.rectangle([x, y, x + 8 * len(os.path.basename(f)) + 8, y + 16], fill=(0, 0, 0))
    d.text((x + 4, y + 2), os.path.basename(f), fill=(255, 255, 0))
sheet.save(out, quality=88)
print(out, sheet.size)
