"""Version 1 der Shorts: große Worte HINTER dem Kopf (Matte), kleine Captions, sonst nichts.
Braucht aus Export\\Shorts\\roh: <name>_v1_basis.mp4 (shorts_bau.py <name> V1), <name>_v1_fg.webm (hyperframes remove-background), <name>_v1.json.
Aufruf: python shorts_v1.py ki|mio [--bild t1,t2]   (--bild: nur Standbilder zur Kontrolle)
"""
import json, os, subprocess, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

P = r"D:\Agentur Consulting\03. YouTube\01 - 26 Agenturen geholfen"
ROH = P + r"\Export\Shorts\roh"; FONTS = P + r"\HyperFrames\assets\fonts"
ZIEL = r"C:\Users\<nutzer>\Documents\Agentur Consulting\YouTube\01 - Shorts"
F = 30000 / 1001; W, H = 1080, 1920
BLAU, WEISS = (77, 148, 255), (255, 255, 255)

# (Quellzeit des Worts, Dauer in s, Text, kursiv+blau) - immer ein Wort bzw. eine Zeile, auf das gesprochene Wort
WORTE = {
 "ki": [(483.17, 0.92, "6 Monate", 0), (484.11, 1.9, "KI-Projekte", 0), (491.81, 0.95, "Nichts.", 0), (478.33, 2.2, "Shiny Object", 1),
        (495.65, 3.3, "Anrufen.", 0), (518.31, 2.6, "Ausrede.", 1)],
 "mio": [(999.56, 1.05, "stressiger?", 1), (1000.64, 1.75, "1 Million", 0), (1002.44, 1.25, "100.000", 0), (1004.48, 2.6, "0 % Unterschied", 0), (984.54, 1.15, "Bullshit.", 0)],
}


def font(kursiv, size, gewicht):
    f = ImageFont.truetype(FONTS + ("\\Newsreader-Italic_opsz-wght.ttf" if kursiv else "\\InterTight_wght.ttf"), size)
    ax = [a["name"] if isinstance(a["name"], str) else a["name"].decode() for a in f.get_variation_axes()]
    f.set_variation_by_axes([{"Weight": gewicht, "Optical Size": 72}.get(n, 72) for n in ax]); return f


def ease(x):
    x = min(1.0, max(0.0, x)); return 1 - (1 - x) ** 3


def wortbild(txt, kursiv, grund):
    """Eine große Zeile, Grundlinie knapp unter der Oberkante des Kopfs, damit der Kopf nur den unteren Rand verdeckt."""
    b = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(b); g = 196 if kursiv else 184
    while d.textlength(txt, font=font(kursiv, g, 500 if kursiv else 800)) > 940: g -= 6
    d.text((W / 2, grund), txt, font=font(kursiv, g, 500 if kursiv else 800), fill=(BLAU if kursiv else WEISS) + (255,), anchor="ms")
    return b


def kopf_oben(fg, n):
    """Oberkante der Person je Bild (aus der Matte, mittlere Spalten)."""
    pr = subprocess.run(["ffmpeg", "-v", "error", "-c:v", "libvpx-vp9", "-i", fg, "-vf", "alphaextract,scale=108:192", "-r", "30000/1001", "-f", "rawvideo", "-pix_fmt", "gray", "-"], capture_output=True).stdout
    A = np.frombuffer(pr, np.uint8).reshape(-1, 192, 108)[:, :, 36:72].mean(axis=2) > 110
    return [int(np.argmax(a)) * 10 if a.any() else 400 for a in A]


def caption_bloecke(worte):
    B, akt = [], []
    for w in worte:
        roh = w["text"].replace("„", "").replace("“", "").replace('"', "").replace("--", "")
        ende = roh[-1:] in ".?!:" ; txt = roh.rstrip(".:")
        if akt and (akt[-1]["seg"] != w["seg"] or w["t"] - akt[-1]["ende"] > 0.7 or sum(len(a["txt"]) + 1 for a in akt) + len(txt) > 24 or len(akt) >= 4):
            B.append(akt); akt = []
        akt.append(dict(txt=txt, t=w["t"], ende=w["ende"], seg=w["seg"]))
        if ende: B.append(akt); akt = []
    if akt: B.append(akt)
    for k, b in enumerate(B):
        b[0]["bis"] = min(B[k + 1][0]["t"] - 0.05 if k + 1 < len(B) else 1e9, b[-1]["ende"] + 0.6)
    return B


CAP_Y, CAP_G = 1196, 54
def male_caption(lay, b, t):
    d = ImageDraw.Draw(lay); f = font(0, CAP_G, 600); lz = CAP_G * 0.27
    br = sum(d.textlength(a["txt"], font=f) for a in b) + lz * (len(b) - 1); x = W / 2 - br / 2
    ein = ease((t - b[0]["t"] + 0.05) / 0.18)
    sch = Image.new("RGBA", (W, 160), (0, 0, 0, 0)); ds = ImageDraw.Draw(sch); pos = []
    for a in b:
        pos.append((x, a)); ds.text((x, 112), a["txt"], font=f, fill=(0, 0, 0, int(230 * ein)), anchor="ls"); x += d.textlength(a["txt"], font=f) + lz
    sch = sch.filter(ImageFilter.GaussianBlur(8)); lay.alpha_composite(sch, (0, CAP_Y - 110)); lay.alpha_composite(sch, (0, CAP_Y - 110))
    for x, a in pos:
        hell = 0.42 + 0.58 * ease((t - a["t"] + 0.03) / 0.12)
        d.text((x, CAP_Y + 8 * (1 - ein)), a["txt"], font=f, fill=WEISS + (int(255 * hell * ein),), anchor="ls")


def baue(name, nur=None):
    J = json.load(open(os.path.join(ROH, name + "_v1.json"), encoding="utf-8")); worte = J["worte"]
    def aus(q): return min(worte, key=lambda w: abs(w["quelle"] - q))["t"]
    caps = caption_bloecke(worte)
    basis = os.path.join(ROH, name + "_v1_basis.mp4"); fg = os.path.join(ROH, name + "_v1_fg.webm")
    n = int(round(J["dauer"] * F)); oben = kopf_oben(fg, n); gross = []
    for q, dauer, txt, kursiv in WORTE[name]:
        t0 = aus(q); k0, k1 = int(t0 * F), min(len(oben), int((t0 + dauer + 0.2) * F))
        grund = max(330, min(sorted(oben[k0:k1])[len(oben[k0:k1]) // 10] + 52, 520))
        gross.append((t0, t0 + dauer, np.asarray(wortbild(txt, kursiv, grund), np.float32))); print(txt, round(t0, 2), "Grundlinie", grund)
    e1 = subprocess.Popen(["ffmpeg", "-v", "error", "-i", basis, "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE)
    e2 = subprocess.Popen(["ffmpeg", "-v", "error", "-c:v", "libvpx-vp9", "-i", fg, "-vf", "alphaextract,scale=%d:%d" % (W, H), "-r", "30000/1001", "-f", "rawvideo", "-pix_fmt", "gray", "-"], stdout=subprocess.PIPE)
    ziel = os.path.join(ZIEL, name + "_1.mp4"); out = None
    if not nur:
        out = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "%dx%d" % (W, H), "-r", "30000/1001", "-i", "-", "-i", basis, "-map", "0:v", "-map", "1:a",
                                "-c:v", "libx264", "-crf", "17", "-preset", "medium", "-pix_fmt", "yuv420p", "-c:a", "copy", "-movflags", "+faststart", "-shortest", ziel], stdin=subprocess.PIPE)
    m_alt = None
    for k in range(n):
        a = e1.stdout.read(W * H * 3); b = e2.stdout.read(W * H)
        if len(a) < W * H * 3: break
        t = k / F
        if nur and not any(abs(t - x) < 0.5 / F for x in nur): continue
        fr = np.frombuffer(a, np.uint8).reshape(H, W, 3).astype(np.float32)
        m = (np.frombuffer(b, np.uint8).reshape(H, W, 1).astype(np.float32) / 255) if len(b) == W * H else m_alt
        m_alt = m; bild = fr
        for t0, t1, wb in gross:
            if t0 - 0.12 <= t < t1 + 0.3:
                al = ease((t - t0 + 0.12) / 0.38) * (1 - ease((t - t1) / 0.28))
                if al > 0.004:
                    dy = int(26 * (1 - ease((t - t0 + 0.12) / 0.5)))
                    wbs = np.roll(wb, dy, axis=0) if dy else wb
                    ta = wbs[..., 3:4] / 255 * al * (1 - m if m is not None else 1)
                    bild = bild * (1 - ta) + wbs[..., :3] * ta
        lay = None
        for cb in caps:
            if cb[0]["t"] - 0.05 <= t < cb[0]["bis"]:
                lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); male_caption(lay, cb, t)
        if lay is not None:
            L = np.asarray(lay.crop((0, CAP_Y - 130, W, CAP_Y + 60)), np.float32); la = L[..., 3:4] / 255
            bild = bild.copy(); bild[CAP_Y - 130:CAP_Y + 60] = bild[CAP_Y - 130:CAP_Y + 60] * (1 - la) + L[..., :3] * la
        bild = np.clip(bild, 0, 255).astype(np.uint8)
        if nur: Image.fromarray(bild).save(os.path.join(ROH, "%s_v1_bild_%05.2f.jpg" % (name, t)), quality=90)
        else: out.stdin.write(bild.tobytes())
    e1.kill(); e2.kill()
    if out: out.stdin.close(); out.wait(); print("->", ziel, k + 1, "Bilder")


if __name__ == "__main__":
    nur = [float(x) for x in sys.argv[3].split(",")] if len(sys.argv) > 3 and sys.argv[2] == "--bild" else None
    baue(sys.argv[1], nur)
