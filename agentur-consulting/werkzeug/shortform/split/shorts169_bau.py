"""Shorts im 16:9-Format (03.12.2026 abends; Stilbuch SF-06, SF-09, SF-10).
Vordergrund: das ganze 16:9-Bild des fertigen YouTube-01-Exports MIT Grafik (Export_03.mov), 1080x608, senkrecht mittig.
Kein Zoom, kein Push, kein Nachführen, nichts verschoben. Hintergrund: dasselbe Bild sehr stark vergrößert, sehr weich, dunkler.
Text: Titel oben, „Kommentiere Link“ unten, von Anfang bis Ende (SF-10).
Schnitt, Ton, Nähte (6 Bilder Blende) aus shorts02_bau.py.
Aufruf: python shorts169_bau.py <name> [--version v4] [--bild t1,t2]
(--ohne-grafik --mitte: alte Probe Branding v3 aus dem Render ohne Grafik, Sprecher per Verschiebung mittig)
"""
import json, os, subprocess, sys
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import shorts02_bau as b

W, H = b.W, b.H
FH = 608; FY = (H - FH) // 2            # 16:9 über die volle Breite, y 656
BGZ = 1.6                               # Hintergrund: Vergrößerung gegenüber „Höhe füllt 1920“
BGS = 140                               # Weichzeichner (sigma, in Ausgabe-Pixeln)
BGH = 0.5                               # Hintergrund-Helligkeit
RAND = 140                              # nur --mitte: weiche Kante des verschobenen Vordergrunds
EXPORT = b.YT01 + "/Export/Export_03.mov"   # fertiges YouTube 01 mit Grafik, 1920x1080, Zeiten = Videosekunden
MIT_GRAFIK = "--ohne-grafik" not in sys.argv
MITTE = "--mitte" in sys.argv

# Text (SF-10). Zeile = Liste von (Text, Art); Art "sf" = SF Pro, "ny" = New York kursiv fett (Schlüsselwort)
HELL, GRAU = (245, 245, 247), (161, 161, 166)
SF, NY = "/System/Library/Fonts/SFNS.ttf", "/System/Library/Fonts/NewYorkItalic.ttf"
TITEL = {
    "branding": [[("Warum Branding dich", "sf")], [("nie ", "sf"), ("7-stellig", "ny"), (" macht", "sf")]],
    "ki":       [[("KI", "ny"), (" ist deine", "sf")], [("faule Ausrede", "sf")]],
    "anrufe":   [[("200 Anrufe.", "sf")], [("2 Termine.", "ny")]],
    "sales":    [[("Wer sagt, dass", "sf")], [("Sales", "ny"), (" schlecht ist?", "sf")]],
    "intro":    [[("Das haben alle", "sf")], [("7-stelligen", "ny"), (" Agenturen", "sf")]],
}

# Intro-Short (Abiel 03.12.): Hook + Vorstellung + „Punkt Nummer 1“ als Trailer fürs ganze Video. Quelle nur der Export (Zeiten = Videosekunden).
b.V["intro"] = dict(titel="Intro 26 Agenturen", segs=[
    ("export", 0.00, 16.12, 0.0),    # In den letzten Jahren habe ich 26 Agenturinhabern geholfen … ähnliche Umsätze zu erreichen.
    ("export", 43.18, 50.46),        # Mein Name ist Sprecher … 26 davon auf das 7-Figure-Niveau oder mehr gebracht,
    ("export", 55.70, 57.90, 55.98),  # Stimme setzt erst bei 56,05 ein. und einige auch zum Marktführer gemacht.
    ("export", 58.76, 65.14)])       # Punkt Nummer 1, den alle 7-Figure-Agenturen ausnahmslos gemeinsam haben, das ist ein Offer, das kracht.
CTA = [[("Kommentiere „", "sf"), ("Link", "ny"), ("“", "sf")], [("für das ganze Video", "klein")]]
GROESSE = {"sf": 78, "ny": 96, "klein": 44}
MAXB = W - 2 * 140                      # rechts verdecken die Knöpfe der Apps ~140 px; mittig, also beidseitig


def schrift(art, px):
    if art == "ny":
        f = ImageFont.truetype(NY, px); f.set_variation_by_axes([96, 760, 0])
    else:
        f = ImageFont.truetype(SF, px); f.set_variation_by_axes([100, 96, 400, 600 if art == "sf" else 500])
    return f


def textblock(zeilen, skala=1.0):
    """RGBA-Bild eines mittig gesetzten Blocks; gemeinsame Grundlinie je Zeile."""
    gemessen = []
    for z in zeilen:
        teile = []
        for t, art in z:
            f = schrift(art, round(GROESSE[art] * skala)); x0, y0, x1, y1 = f.getbbox(t, anchor="ls")
            teile.append((t, art, f, f.getlength(t) + (0.08 * GROESSE["ny"] * skala if art == "ny" else 0), -y0, y1))   # Kursiv hängt über: etwas Luft danach
        gemessen.append(teile)
    breite = max(sum(p[3] for p in z) for z in gemessen)
    if breite > MAXB: return textblock(zeilen, skala * MAXB / breite * 0.99)
    hoehen = [(max(p[4] for p in z), max(p[5] for p in z)) for z in gemessen]
    abst = [round(0.22 * GROESSE["sf"] * skala)] * len(zeilen)
    gesamt = sum(o + u for o, u in hoehen) + sum(abst[:-1])
    im = Image.new("RGBA", (W, int(gesamt) + 4), (0, 0, 0, 0)); d = ImageDraw.Draw(im); y = 0
    for z, (o, u), a in zip(gemessen, hoehen, abst):
        x = (W - sum(p[3] for p in z)) / 2; y += o
        for t, art, f, l, _, _ in z:
            d.text((x, y), t, font=f, fill=GRAU if art == "klein" else HELL, anchor="ls"); x += l
        y += u + a
    return np.asarray(im).astype(np.float32)


_ebene = {}
def textebene(name):
    """Titel unten bündig 64 px über dem Video, CTA 60 px unter dem Video; als (Farbe, Alpha) in voller Größe."""
    if name in _ebene: return _ebene[name]
    e = np.zeros((H, W, 4), np.float32)
    t = textblock(TITEL[name]); y = FY - 64 - t.shape[0]; assert y >= 220, "Titel ragt in den verdeckten Bereich"
    e[y:y + t.shape[0]] = t
    c = textblock(CTA); y = FY + FH + 60; assert y + c.shape[0] <= H - 420, "CTA ragt in den verdeckten Bereich"
    e[y:y + c.shape[0]] = c
    _ebene[name] = (e[..., :3], e[..., 3:] / 255.0)
    return _ebene[name]


_einst = {}
def einstellungen(roh):
    """nur --mitte: Gesicht x (Anteil) je Quellbild, fest je Einstellung."""
    if roh in _einst: return _einst[roh]
    R = json.load(open(b.rohpfad("gesicht_%s.json" % roh)))
    x = np.array([r[0] if r and r[0] and 0.25 < r[1] < 0.55 and 0.06 < r[2] < 0.2 else np.nan for r in R], float)
    n = len(x); idx = np.arange(n); ok = ~np.isnan(x)
    x = np.interp(idx, idx[ok], x[ok])
    m = np.array([np.median(x[max(0, k - 4):k + 5]) for k in range(n)])
    teile = [0] + [k for k in range(1, n) if abs(m[k] - m[k - 1]) > 0.04] + [n]
    teile = [t for i, t in enumerate(teile) if i in (0, len(teile) - 1) or t - teile[i - 1] >= 10]
    fest = np.empty(n)
    for a, e in zip(teile[:-1], teile[1:]): fest[a:e] = np.median(x[a:e])
    _einst[roh] = np.interp(np.arange(n * 3) / 3.0, idx, fest)
    return _einst[roh]


def rahmen(roh, t0, nb, vor):
    if not MITTE: return [(0.5, 0.0, 0.0)] * (nb + vor)
    sp = einstellungen(roh); f0 = round((t0 - b.ROH0[roh]) * b.F) - vor
    return [(float(sp[min(max(f0 + k, 0), len(sp) - 1)]), 0.0, 0.0) for k in range(nb + vor)]


def lesen_export(s, nur=None):
    """wie b.lesen, aber aus dem fertigen Export (mit Grafik, schon gegradet): (k, RGB 1920x1080)."""
    f0 = round(s["t0"] * b.F) - s["vor"]; QW, QH = 1920, 1080
    if nur is not None:
        for k in nur:
            r = subprocess.run(["ffmpeg", "-v", "error", "-ss", "%.5f" % ((f0 + s["vor"] + k) / b.F), "-i", EXPORT, "-frames:v", "1",
                                "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True, check=True).stdout
            yield k, np.frombuffer(r, np.uint8).reshape(QH, QW, 3)
        return
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-ss", "%.5f" % (f0 / b.F), "-i", EXPORT, "-frames:v", str(s["n"] + s["vor"]),
                          "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE)
    letztes = None
    for k in range(-s["vor"], s["n"]):
        r = p.stdout.read(QW * QH * 3)
        if len(r) == QW * QH * 3: letztes = np.frombuffer(r, np.uint8).reshape(QH, QW, 3)
        yield k, letztes
    p.stdout.close(); p.wait()


NAME = None
def bild(src, cx, cy, g, ziel_g, broll):
    fg = cv2.resize(src, (W, FH), interpolation=cv2.INTER_AREA).astype(np.float32)
    dx = 0 if (broll or not MITTE) else int(round(W / 2 - cx * W))
    # Hintergrund: so stark vergrößert und weich, dass nur Farbe und Licht bleiben
    kl = cv2.resize(src, (960, 540), interpolation=cv2.INTER_AREA)
    ch = 540 / BGZ; cw = ch * W / H
    mx = cx if (MITTE and not broll) else 0.5
    x0 = min(max(mx * 960 - cw / 2, 0), 960 - cw); y0 = (540 - ch) / 2
    s = H / ch
    bg = cv2.warpAffine(kl, np.float32([[s, 0, -x0 * s], [0, s, -y0 * s]]), (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
    bg = cv2.resize(cv2.GaussianBlur(cv2.resize(bg, (W // 4, H // 4), interpolation=cv2.INTER_AREA), (0, 0), BGS / 4), (W, H),
                    interpolation=cv2.INTER_CUBIC).astype(np.float32) * BGH
    al = np.zeros(W, np.float32); a, e = max(0, dx), min(W, W + dx); al[a:e] = 1
    r = np.linspace(0, 1, RAND, dtype=np.float32); r = r * r * (3 - 2 * r)
    if dx > 0: al[a:a + RAND] *= r
    if dx < 0: al[e - RAND:e] *= r[::-1]
    lage = np.zeros_like(fg); lage[:, a:e] = fg[:, a - dx:e - dx]
    bg[FY:FY + FH] = bg[FY:FY + FH] * (1 - al[None, :, None]) + lage * al[None, :, None]
    if MIT_GRAFIK:                                                # Text nur in der Bauart mit Grafik (SF-10)
        farbe, alpha = textebene(NAME)
        bg = bg * (1 - alpha) + farbe * alpha
    return bg.clip(0, 255).astype(np.uint8)


b.rahmen = rahmen
b.bild = bild
b.PUSH = 0.0
if MIT_GRAFIK: b.lesen = lesen_export

if __name__ == "__main__":
    NAME = sys.argv[1]
    version = sys.argv[sys.argv.index("--version") + 1] if "--version" in sys.argv else "v4"
    bilder = [float(x) for x in sys.argv[sys.argv.index("--bild") + 1].split(",")] if "--bild" in sys.argv else None
    b.baue(NAME, version, bilder)
