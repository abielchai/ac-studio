# -*- coding: utf-8 -*-
"""Satzkarte als Grafik-Clip (statt Fusion-Text): große, linksbündige Schrift, Schlüsselwörter blau, Wörter kommen im Sprechtakt.
Feedback Abiel 26.11.: die alte Karte (kleine Schrift mittig auf Grau) „sieht nicht gut aus“.
karte(ziel, zeilen, zeiten, n): zeilen = [[(wort, blau?), ...], ...], zeiten = Frame je Wort (relativ), n = Länge in Frames."""
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont
import szenen

FONT = str(Path.home() / "Library/Fonts/Inter-Bold-slnt=0.ttf")
GRAU, DUNKEL, BLAU = (245, 245, 247), (29, 29, 31), (0, 98, 245)
W, H, SS = 1080, 1920, 2


MITTIG = False


def karte(ziel, zeilen, zeiten, n, klein=92, gross=140, rand=84, mitte=700, vorschau=None):
    f = lambda px: ImageFont.truetype(FONT, px * SS)
    # Maße: Zeilen mit blauen Wörtern groß, sonst klein
    lay, y = [], 0
    k = 0
    for z in zeilen:
        px = gross if any(b for _, b in z) else klein
        ft = f(px)
        x = rand * SS
        for wort, blau in z:
            lay.append(dict(t=wort, blau=blau, x=x, y=y, px=px, f=ft, ab=zeiten[k])); k += 1
            x += ft.getlength(wort + " ") - px * SS * 0.012 * len(wort)
        y += int(px * SS * 1.06)
    hoehe = y
    breite = max(l["x"] + l["f"].getlength(l["t"]) for l in lay)
    if breite > (W - rand * 0.6) * SS:
        raise ValueError(f"Zeile zu breit: {breite / SS:.0f} px")
    if MITTIG:                               # Feedback 27.11.: Satz mittig in x und y
        mitte = H // 2 - 20
        i0 = 0
        for z in zeilen:
            teil = lay[i0:i0 + len(z)]
            b = teil[-1]["x"] + teil[-1]["f"].getlength(teil[-1]["t"]) - teil[0]["x"]
            dx = (W * SS - b) / 2 - teil[0]["x"]
            for l in teil:
                l["x"] += dx
            i0 += len(z)
    y0 = mitte * SS - hoehe // 2
    sch = szenen.Schreiber(ziel) if ziel else None
    erg = None
    for i in range(n):
        im = Image.new("RGB", (W * SS, H * SS), GRAU)
        d = ImageDraw.Draw(im, "RGBA")
        for l in lay:
            p = szenen.aus((i - l["ab"] + 1) / 5.0) if l["ab"] > 0 else 1.0       # erstes Wort steht sofort
            farbe = BLAU if l["blau"] else DUNKEL
            a = 0.14 + 0.86 * p                                                    # noch nicht gesprochen: blass
            mix = tuple(int(g + (c - g) * a) for g, c in zip(GRAU, farbe))
            dy = int(10 * SS * (1 - p))
            d.text((l["x"], y0 + l["y"] + dy), l["t"], font=l["f"], fill=mix)
        # ruhiges Heranfahren
        z = 1 + 0.03 * i / max(1, n - 1)
        im = im.resize((W, H), Image.LANCZOS)
        a = np.asarray(im, np.float32)
        if z > 1:
            import cv2
            M = np.float32([[z, 0, (W / 2 if MITTIG else rand) * (1 - z)], [0, z, mitte * (1 - z)]])     # um den Text herum
            a = cv2.warpAffine(a, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
        if sch:
            sch.bild(a, np.ones((H, W), np.float32))
        if vorschau is not None and i == vorschau:
            erg = a.copy()
    if sch:
        sch.zu()
    return erg


def cta_inhalt(ziel, n, ab_mail, vorschau=None, bw=1000, bh=300):
    """Schluss-Karte (Inhalt für ein Fenster hinter dem Sprecher): „Kommentiere“ und groß in Blau „Mail“, das sich eintippt, sobald er es sagt."""
    import subprocess, cv2
    f = lambda px: ImageFont.truetype(FONT, px * SS)
    wort = "„Mail“"
    f1, f2 = f(64), f(150)
    bilder, erg = [], None
    for i in range(n):
        im = Image.new("RGB", (bw * SS, bh * SS), GRAU)
        d = ImageDraw.Draw(im)
        d.text((50 * SS, 24 * SS), "Kommentiere", font=f1, fill=DUNKEL)
        k = max(0, min(len(wort), (i - ab_mail) // 3 + 1)) if i >= ab_mail else 0          # ein Zeichen alle 3 Frames
        blass = tuple(int(g + (c - g) * 0.14) for g, c in zip(GRAU, BLAU))
        x, y = 44 * SS, 96 * SS
        d.text((x, y), wort, font=f2, fill=blass)
        if k:
            d.text((x, y), wort[:k], font=f2, fill=BLAU)
        if i >= ab_mail - 12 and (k < len(wort) or (i // 14) % 2 == 0):                      # Schreibmarke
            cx = x + f2.getlength(wort[:k]) + 6 * SS
            d.rounded_rectangle((cx, y + 30 * SS, cx + 8 * SS, y + 162 * SS), 4 * SS, fill=DUNKEL)
        a = np.asarray(im.resize((bw, bh), Image.LANCZOS), np.float32)
        bilder.append(a)
        if vorschau is not None and i == vorschau:
            erg = a.copy()
    if ziel:
        p = subprocess.Popen([szenen.FF, "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{bw}x{bh}", "-r", "30000/1001", "-i", "-",
                              "-c:v", "libx264", "-crf", "8", "-pix_fmt", "yuv444p", str(ziel)], stdin=subprocess.PIPE)
        for b in bilder:
            p.stdin.write(np.clip(b, 0, 255).astype(np.uint8).tobytes())
        p.stdin.close(); p.wait()
    return erg


def _rgba(im):
    a = np.asarray(im.resize((W, H), Image.LANCZOS), np.float32)
    return a[..., :3], a[..., 3] / 255


def _schatten(im, staerke=0.5, radius=14, dy=6):
    from PIL import ImageFilter
    al = im.getchannel("A").filter(ImageFilter.GaussianBlur(radius * SS))
    sch = Image.new("RGBA", im.size, (0, 0, 0, 0))
    sch.putalpha(al.point(lambda v: int(v * staerke)))
    out = Image.new("RGBA", im.size, (0, 0, 0, 0))
    out.alpha_composite(sch, (0, dy * SS))
    out.alpha_composite(im)
    return out


def cta_frei(n, ab_mail):
    """Schluss ohne Kasten (Feedback 27.11.: „dicker weißer Block“): „Kommentiere“ in Weiß direkt im Bild, darunter eine blaue Pille,
    in die sich „Mail“ eintippt. Liefert je Frame (rgb, alpha)."""
    f = lambda px: ImageFont.truetype(FONT, px * SS)
    f1, f2 = f(82), f(132)
    wort = "Mail"
    bw = f2.getlength(wort)
    for i in range(n):
        im = Image.new("RGBA", (W * SS, H * SS), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        d.text((62 * SS, 212 * SS), "Kommentiere", font=f1, fill=(255, 255, 255, 255))
        x0, y0 = 58 * SS, 326 * SS
        d.rounded_rectangle((x0, y0, x0 + bw + 84 * SS, y0 + 178 * SS), 46 * SS, fill=BLAU + (255,))
        k = max(0, min(len(wort), (i - ab_mail) // 3 + 1)) if i >= ab_mail else 0
        tx, ty = x0 + 40 * SS, y0 + 10 * SS
        d.text((tx, ty), wort, font=f2, fill=(255, 255, 255, 70))
        if k:
            d.text((tx, ty), wort[:k], font=f2, fill=(255, 255, 255, 255))
        if (k < len(wort) and i >= ab_mail - 14) or (k == len(wort) and (i // 14) % 2 == 0):
            cx = tx + f2.getlength(wort[:k]) + 5 * SS
            d.rounded_rectangle((cx, y0 + 30 * SS, cx + 7 * SS, y0 + 148 * SS), 3 * SS, fill=(255, 255, 255, 255))
        rgb, al = _rgba(_schatten(im))
        ein = szenen.aus(i / 8.0)
        if ein < 1:                                              # von unten hereinschieben
            import cv2
            M = np.float32([[1, 0, 0], [0, 1, 30 * (1 - ein)]])
            rgb, al = cv2.warpAffine(rgb, M, (W, H)), cv2.warpAffine(al, M, (W, H)) * ein
        yield rgb, al


SFNS = "/System/Library/Fonts/SFNS.ttf"


def _sfp(px, gewicht):
    ft = ImageFont.truetype(SFNS, px * SS)
    try:
        ft.set_variation_by_name(gewicht)
    except Exception:
        pass
    return ft


def mitteilungen_zeiten(n, takt=7, start=2):
    """Frames, an denen eine neue Mitteilung kommt (schneller Takt)."""
    return list(range(start, n - 12, takt))


def mitteilungen(n, takt=7):
    """Handy-Mitteilungen nachgebaut (Text wie im Handy-Video: „New Sales Opportunity“, „You just received a reply“), ohne Namen.
    Sehr viele in schnellem Takt: jede neue kommt unten herein und schiebt die anderen nach oben, oben blenden sie aus. Liefert (rgb, alpha)."""
    bh, luecke, x0, y0, bw, sicht = 136, 14, 56, 206, 968, 3
    im0 = Image.new("RGBA", (bw * SS, bh * SS), (0, 0, 0, 0))
    d = ImageDraw.Draw(im0)
    d.rounded_rectangle((0, 0, bw * SS - 1, bh * SS - 1), 34 * SS, fill=(36, 37, 42, 238))
    d.rounded_rectangle((26 * SS, 30 * SS, 102 * SS, 106 * SS), 18 * SS, fill=(31, 111, 255, 255))
    d.polygon([(x * SS, y * SS) for x, y in [(70, 40), (46, 72), (62, 72), (56, 98), (82, 62), (66, 62)]], fill=(255, 255, 255, 255))
    d.text((124 * SS, 26 * SS), "New Sales Opportunity", font=_sfp(31, "Semibold"), fill=(255, 255, 255, 255))
    d.text((124 * SS, 70 * SS), "You just received a reply", font=_sfp(29, "Regular"), fill=(235, 235, 245, 205))
    ft = _sfp(24, "Regular")
    d.text((bw * SS - ft.getlength("jetzt") - 30 * SS, 32 * SS), "jetzt", font=ft, fill=(235, 235, 245, 150))
    zeiten = mitteilungen_zeiten(n, takt)
    schritt = bh + luecke
    for i in range(n):
        im = Image.new("RGBA", (W * SS, H * SS), (0, 0, 0, 0))
        for k, t in enumerate(zeiten):
            if i < t:
                continue
            ein = szenen.aus((i - t + 1) / 5.0)
            pos = sum(szenen.aus((i - t2 + 1) / 5.0) for t2 in zeiten[k + 1:] if i >= t2)      # wie viele nach ihr gekommen sind
            if pos > sicht:
                continue
            y = y0 + (sicht - 1 - pos) * schritt + 44 * (1 - ein)
            a = ein * min(1.0, max(0.0, sicht - pos) / 0.9)                                       # oben ausblenden
            bb = im0 if a >= 0.999 else im0.copy()
            if a < 0.999:
                bb.putalpha(bb.getchannel("A").point(lambda v, a=a: int(v * a)))
            im.alpha_composite(bb, (x0 * SS, int(y * SS)))
        rgb, al = _rgba(_schatten(im, 0.45, 18, 10))
        yield rgb, al * min(1.0, (n - 1 - i) / 6.0)


def mitteilungs_ton(ziel, n, takt=7, fps=30000 / 1001, sr=48000):
    """Kurzer, selbst erzeugter Mitteilungston (zwei abklingende Sinustöne) zu jeder Mitteilung, als WAV in Länge der Szene."""
    from scipy.io import wavfile
    out = np.zeros(int(n / fps * sr) + sr // 2)
    t = np.arange(int(0.22 * sr)) / sr
    ding = (np.sin(2 * np.pi * 1568 * t) * np.exp(-t * 26) + 0.6 * np.sin(2 * np.pi * 2093 * (t + 0.0)) * np.exp(-t * 34)) * np.minimum(1, t * 900)
    for k, f in enumerate(mitteilungen_zeiten(n, takt)):
        a = int(f / fps * sr)
        out[a:a + len(ding)] += ding * (0.5 if k else 0.62)
    out = out / max(1e-6, np.abs(out).max()) * 0.5
    wavfile.write(str(ziel), sr, (np.stack([out, out], 1) * 32767).astype(np.int16))


def cta_kommentar(n, ab_mail):
    """Schluss als Kommentarfeld (dritte Fassung, 27.11.): „Kommentiere“ weiß im Bild, darunter ein dunkles Kommentarfeld im Stil der
    Mitteilungen, in das sich „Mail“ eintippt; danach leuchtet der Senden-Knopf auf. Liefert je Frame (rgb, alpha)."""
    f1 = ImageFont.truetype(FONT, 82 * SS)
    ft, fp = _sfp(62, "Semibold"), _sfp(44, "Regular")
    wort = "Mail"
    x0, y0, bw, bh = 56, 330, 968, 132
    for i in range(n):
        im = Image.new("RGBA", (W * SS, H * SS), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        d.text((62 * SS, 212 * SS), "Kommentiere", font=f1, fill=(255, 255, 255, 255))
        d.rounded_rectangle((x0 * SS, y0 * SS, (x0 + bw) * SS, (y0 + bh) * SS), 66 * SS, fill=(36, 37, 42, 240))
        ax, ay = (x0 + 66) * SS, (y0 + bh / 2) * SS                                  # Profilbild-Platzhalter
        d.ellipse((ax - 42 * SS, ay - 42 * SS, ax + 42 * SS, ay + 42 * SS), fill=(92, 96, 108, 255))
        d.ellipse((ax - 15 * SS, ay - 26 * SS, ax + 15 * SS, ay + 4 * SS), fill=(190, 194, 204, 255))
        d.pieslice((ax - 30 * SS, ay + 8 * SS, ax + 30 * SS, ay + 68 * SS), 180, 360, fill=(190, 194, 204, 255))
        k = max(0, min(len(wort), (i - ab_mail) // 3 + 1)) if i >= ab_mail else 0
        tx = (x0 + 132) * SS
        if k == 0:
            d.text((tx, (y0 + 38) * SS), "Kommentar hinzufügen …", font=fp, fill=(235, 235, 245, 110))
        else:
            d.text((tx, (y0 + 26) * SS), wort[:k], font=ft, fill=(255, 255, 255, 255))
        if (k and k < len(wort)) or (i // 13) % 2 == 0:
            cx = tx + (ft.getlength(wort[:k]) + 5 * SS if k else -8 * SS)
            d.rounded_rectangle((cx, (y0 + 30) * SS, cx + 5 * SS, (y0 + 102) * SS), 2 * SS, fill=(64, 140, 255, 255))
        fertig = ab_mail + 3 * len(wort) + 4
        puls = max(0.0, 1 - abs(i - (fertig + 5)) / 5.0) if i >= fertig else 0.0
        r = (44 + 7 * puls) * SS
        sx, sy = (x0 + bw - 66) * SS, (y0 + bh / 2) * SS
        d.ellipse((sx - r, sy - r, sx + r, sy + r), fill=(0, 98, 245, 255) if i >= fertig else (58, 62, 74, 255))
        pf = (255, 255, 255, 255) if i >= fertig else (150, 154, 166, 255)
        d.line((sx, sy + 20 * SS, sx, sy - 18 * SS), fill=pf, width=8 * SS)
        d.line((sx - 17 * SS, sy - 2 * SS, sx, sy - 20 * SS, sx + 17 * SS, sy - 2 * SS), fill=pf, width=8 * SS, joint="curve")
        rgb, al = _rgba(_schatten(im, 0.45, 16, 8))
        ein = szenen.aus(i / 8.0)
        if ein < 1:
            import cv2
            M = np.float32([[1, 0, 0], [0, 1, 30 * (1 - ein)]])
            rgb, al = cv2.warpAffine(rgb, M, (W, H)), cv2.warpAffine(al, M, (W, H)) * ein
        yield rgb, al


def cta_text(n, ab_mail, wort="Mail"):
    """Schluss, vierte Fassung (27.11.): keine Animation, nur der Text „Mail“ oben mittig, weiß mit weichem Schatten. Liefert (rgb, alpha)."""
    ft = ImageFont.truetype(FONT, 190 * SS)
    im = Image.new("RGBA", (W * SS, H * SS), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    b = d.textbbox((0, 0), wort, font=ft)
    d.text(((W * SS - (b[2] - b[0])) / 2 - b[0], 250 * SS - b[1]), wort, font=ft, fill=(255, 255, 255, 255))
    rgb, al = _rgba(_schatten(im, 0.5, 16, 8))
    for i in range(n):
        yield rgb, al * szenen.aus((i - ab_mail + 1) / 6.0)


def wort_gruppen(woerter):
    """Satz in Gruppen von höchstens zwei Wörtern; nach einem Satzzeichen beginnt eine neue Gruppe. woerter = [(text, startframe)]."""
    import re
    out, cur = [], []
    for t, f in woerter:
        cur.append((t, f))
        if len(cur) == 2 or t[-1:] in ",.;:!?":
            out.append(cur); cur = []
    if cur:
        out.append(cur)
    res = []
    for k, g in enumerate(out):
        txt = " ".join(re.sub(r"[,;:]+$", "", t) for t, _ in g)
        res.append((txt, g[0][1]))
    return res


WORT_PX = 64


def wort_karte(ziel, gruppen, n):
    """Karte, die immer nur ein bis zwei Wörter zeigt (Feedback 27.11.: nicht der ganze Satz auf einer Seite). Letzte Gruppe blau."""
    import cv2
    sch = szenen.Schreiber(ziel)
    bilder = []
    for k, (txt, ab) in enumerate(gruppen):
        px = WORT_PX                       # so klein wie die Untertitel (Feedback 27.11.: 190 px war viel zu groß)
        ft = ImageFont.truetype(FONT, px * SS)
        im = Image.new("RGB", (W * SS, H * SS), GRAU)
        d = ImageDraw.Draw(im)
        b = d.textbbox((0, 0), txt, font=ft)
        d.text(((W * SS - (b[2] - b[0])) / 2 - b[0], (H // 2 - 40) * SS - (b[3] - b[1]) / 2 - b[1]), txt, font=ft, fill=BLAU if k == len(gruppen) - 1 else DUNKEL)
        bilder.append(np.asarray(im.resize((W, H), Image.LANCZOS), np.float32))
    grau = np.empty((H, W, 3), np.float32); grau[:] = GRAU
    eins = np.ones((H, W), np.float32)
    for i in range(n):
        k = max([j for j, (_, ab) in enumerate(gruppen) if ab <= i] or [0])
        p = szenen.aus((i - gruppen[k][1] + 1) / 4.0) if k else 1.0
        a = bilder[k]
        if p < 1:
            z = 0.94 + 0.06 * p
            M = np.float32([[z, 0, W / 2 * (1 - z)], [0, z, (H / 2 - 40) * (1 - z)]])
            a = cv2.warpAffine(a, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE) * p + grau * (1 - p)
        sch.bild(a, eins)
    sch.zu()


def text_oben(n, text, ein=0):
    """Kurzer Text oben mittig, weiß mit weichem Schatten (wie „Mail“ am Schluss). Liefert (rgb, alpha)."""
    px = 170
    while px > 70 and ImageFont.truetype(FONT, px * SS).getlength(text) > 960 * SS:
        px -= 6
    ft = ImageFont.truetype(FONT, px * SS)
    im = Image.new("RGBA", (W * SS, H * SS), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    b = d.textbbox((0, 0), text, font=ft)
    d.text(((W * SS - (b[2] - b[0])) / 2 - b[0], 262 * SS - b[1]), text, font=ft, fill=(255, 255, 255, 255))
    rgb, al = _rgba(_schatten(im, 0.5, 16, 8))
    for i in range(n):
        yield rgb, al * szenen.aus((i - ein + 1) / 6.0) * min(1.0, (n - 1 - i) / 6.0)
