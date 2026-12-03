# -*- coding: utf-8 -*-
"""ac bogen: Kontaktbogen – viele Standbilder mit Zeitstempel in einem einzigen Bild.

Ein Bild kostet beim Ansehen ungefähr gleich viel, egal ob es ein Standbild oder 12 kleine zeigt. Deshalb: wenn hingeschaut
werden muss, einen Bogen ansehen statt einzelne Bilder. Mit --gesicht werden Gesicht (grün), Augenlinie (gelb) und
Kopf-Sperrzone (rot) aus der Messung von `ac gesicht` eingezeichnet – so lässt sich die Messung selbst prüfen.
"""
import math
import subprocess
from concurrent.futures import ThreadPoolExecutor
from io import BytesIO
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

import grund


def _schrift(groesse):
    for f in ("/System/Library/Fonts/SFNSMono.ttf", "/System/Library/Fonts/Menlo.ttc", "/System/Library/Fonts/Helvetica.ttc"):
        try:
            return ImageFont.truetype(f, groesse)
        except OSError:
            pass
    return ImageFont.load_default()


def _standbild(datei, t, b, h):
    r = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{t:.3f}", "-i", str(datei), "-frames:v", "1",
                        "-vf", f"scale={b}:{h}", "-f", "image2pipe", "-vcodec", "png", "-"], capture_output=True)
    if r.returncode or not r.stdout:
        return Image.new("RGB", (b, h), (40, 0, 0))
    return Image.open(BytesIO(r.stdout)).convert("RGB")


def bauen(datei, zeiten, gesamtbreite=1500, gesicht_daten=None):
    e = grund.eckdaten(datei)
    w, h = e["breite"], e["hoehe"]
    spalten = 4 if w >= h else 6
    spalten = min(spalten, len(zeiten))
    kb = (gesamtbreite - (spalten + 1) * 6) // spalten
    kh = round(kb * h / w)
    zeilen = math.ceil(len(zeiten) / spalten)
    bogen = Image.new("RGB", (gesamtbreite, zeilen * (kh + 6) + 6), (18, 18, 18))
    with ThreadPoolExecutor(6) as ex:
        bilder = list(ex.map(lambda t: _standbild(datei, t, kb, kh), zeiten))
    schrift = _schrift(max(14, kb // 14))
    for n, (t, bild) in enumerate(zip(zeiten, bilder)):
        x0 = 6 + (n % spalten) * (kb + 6)
        y0 = 6 + (n // spalten) * (kh + 6)
        z = ImageDraw.Draw(bild)
        if gesicht_daten:
            s = min(gesicht_daten["spur"], key=lambda s: abs(s["t"] - t))
            if s["gesicht"] and abs(s["t"] - t) < 0.2:
                gx, gy, gb, gh = s["gesicht"]
                z.rectangle([gx * kb, gy * kh, (gx + gb) * kb, (gy + gh) * kh], outline=(60, 220, 90), width=2)
                kx, ky, kbb, khh = s["kopf"]
                z.rectangle([kx * kb, ky * kh, (kx + kbb) * kb, (ky + khh) * kh], outline=(235, 50, 50), width=3)
                z.line([0, s["augenlinie"] * kh, kb, s["augenlinie"] * kh], fill=(250, 210, 40), width=1)
                if s["augen"]:
                    for ax, ay in ((s["augen"][0], s["augen"][1]), (s["augen"][2], s["augen"][3])):
                        z.ellipse([ax * kb - 3, ay * kh - 3, ax * kb + 3, ay * kh + 3], fill=(250, 210, 40))
        text = grund.zeit(t)
        tb = z.textbbox((0, 0), text, font=schrift)
        z.rectangle([0, 0, tb[2] + 10, tb[3] + 8], fill=(0, 0, 0))
        z.text((5, 3), text, font=schrift, fill=(255, 255, 255))
        bogen.paste(bild, (x0, y0))
    return bogen


def befehl(a):
    datei = Path(a.datei).expanduser().resolve()
    e = grund.eckdaten(datei)
    if a.zeiten:
        zeiten = [float(x) if ":" not in x else int(x.split(":")[0]) * 60 + float(x.split(":")[1]) for x in a.zeiten.split(",")]
    else:
        von = a.von or 0.0
        bis = min(a.bis or e["dauer"], e["dauer"] - 0.05)
        n = max(1, a.anzahl)
        schritt = (bis - von) / n
        zeiten = [von + schritt * (i + 0.5) for i in range(n)]
    gd = None
    if a.gesicht:
        import gesicht
        gd, _ = gesicht.holen(datei)
    bild = bauen(datei, zeiten, a.breite, gd)
    if a.aus:
        ziel = Path(a.aus).expanduser()
    else:
        o = grund.ordner(datei)
        ziel = o / f"bogen_{zeiten[0]:.1f}-{zeiten[-1]:.1f}_{len(zeiten)}{'_g' if gd else ''}.jpg"
    bild.save(ziel, quality=85)
    return str(ziel)
