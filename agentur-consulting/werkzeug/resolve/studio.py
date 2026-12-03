# -*- coding: utf-8 -*-
"""Bausteine für den Editing-Baukasten (28.11.2026, nach des Auftraggebers Feedback): Belege als schwebende Karte auf Schwarz mit Kamera im Raum,
Marker in der Ebene des Belegs, Split (Beleg oben, Sprecher rutscht nach unten). Ergebnis je Einblendung: ProRes 4444 mit Alpha, 1080x1920.

  lies()        Bilder aus einer Aufnahme (Ausschnitt, Tempo), feste 29,97 fps
  marker()      gelber Marker über einer Stelle (multipliziert auf hell, addiert auf dunkel), zieht von links nach rechts
  rahmen()      von Hand wirkender Rahmen um eine Stelle
  Szene         rechnet eine Einblendung: je Frame Textur und Kamera -> Bild; Form "voll" (ganzes Bild) oder "split" (obere Hälfte)"""
import math, subprocess, functools
from pathlib import Path
import numpy as np, cv2
from szenen import FF, FPS, W, H, smooth, aus, Schreiber, rund

FP = FF.replace("ffmpeg", "ffprobe")
HALB = 960
UT_OBEN, UT_UNTEN = 1000, 1125       # zwischen diesen Zeilen blendet ein Vollbild-Beleg nach unten aus
GELB = (255, 214, 64)
ROT = (255, 92, 74)


@functools.lru_cache(None)
def masse(pfad):
    r = subprocess.run([FP, "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height", "-of", "csv=p=0", str(pfad)],
                       capture_output=True, text=True, check=True).stdout.strip().split(",")
    return int(r[0]), int(r[1])


def lies(pfad, ab, n, crop=(0, 0, 1, 1), breite=1000, tempo=1.0):
    """n Bilder ab Sekunde ab. crop = (x0, y0, x1, y1) als Anteile. tempo > 1 = schneller. Liste von RGB-Arrays (uint8)."""
    sw, sh = masse(pfad)
    x0, y0, x1, y1 = crop
    cw, ch = int((x1 - x0) * sw) // 2 * 2, int((y1 - y0) * sh) // 2 * 2
    bw = int(breite) // 2 * 2
    bh = int(round(ch * bw / cw)) // 2 * 2
    vf = f"crop={cw}:{ch}:{int(x0 * sw)}:{int(y0 * sh)},setpts=(PTS-STARTPTS)/{tempo},fps=30000/1001,scale={bw}:{bh}:flags=area"
    cmd = [FF, "-v", "error", "-ss", f"{max(0, ab):.4f}", "-i", str(pfad), "-vf", vf, "-frames:v", str(n), "-f", "rawvideo", "-pix_fmt", "rgb24", "-"]
    roh = subprocess.run(cmd, capture_output=True, check=True).stdout
    a = np.frombuffer(roh, np.uint8).reshape(-1, bh, bw, 3)
    assert len(a) >= 1, f"kein Bild aus {pfad} bei {ab}"
    out = list(a)
    while len(out) < n:
        out.append(out[-1])
    return out


def still(pfad, t, crop=(0, 0, 1, 1), breite=1000):
    return lies(pfad, t, 1, crop, breite)[0]


# ---------------------------------------------------------------- Markierungen (in der Ebene des Belegs)
def marker(tex, box, p, farbe=GELB, dunkel=False, staerke=0.92):
    """Marker über box = (x0, y0, x1, y1) in Textur-Pixeln, p = 0..1 Fortschritt. Kanten leicht unregelmäßig wie ein Stift."""
    if p <= 0:
        return tex
    x0, y0, x1, y1 = box
    xe = x0 + (x1 - x0) * aus(p)
    xs = np.linspace(x0, xe, max(2, int((xe - x0) / 6)))
    hh = (y1 - y0)
    oben = [(x, y0 + hh * 0.05 * math.sin(x * 0.045) - hh * 0.02) for x in xs]
    unten = [(x, y1 + hh * 0.04 * math.sin(x * 0.06 + 1.3)) for x in xs[::-1]]
    m = np.zeros(tex.shape[:2], np.uint8)
    cv2.fillPoly(m, [np.int32(oben + unten)], 255, lineType=cv2.LINE_AA)
    cv2.circle(m, (int(xe), int((y0 + y1) / 2)), int(hh * 0.5), 255, -1, cv2.LINE_AA)       # runde Stiftspitze
    a = cv2.GaussianBlur(m, (0, 0), 1.2).astype(np.float32)[..., None] / 255 * staerke
    t = tex.astype(np.float32)
    f = np.float32(farbe)
    if dunkel:
        out = t + f * 0.42 * a
    else:
        out = t * (1 - a) + t * (f / 255) * a
    return np.clip(out, 0, 255).astype(np.uint8)


def rahmen(tex, box, p, farbe=ROT, dicke=5, radius=14):
    """Rahmen um box, der sich von oben links im Uhrzeigersinn schließt, leicht über die Ecke hinaus gezogen."""
    if p <= 0:
        return tex
    x0, y0, x1, y1 = box
    pts = []
    r = radius
    def bogen(cx, cy, a0, a1):
        for a in np.linspace(a0, a1, 8):
            pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    pts.append((x0 + r, y0)); pts.append((x1 - r, y0)); bogen(x1 - r, y0 + r, -math.pi / 2, 0)
    pts.append((x1, y1 - r)); bogen(x1 - r, y1 - r, 0, math.pi / 2)
    pts.append((x0 + r, y1)); bogen(x0 + r, y1 - r, math.pi / 2, math.pi)
    pts.append((x0, y0 + r)); bogen(x0 + r, y0 + r, math.pi, 1.5 * math.pi)
    pts.append((x0 + r + (x1 - x0) * 0.08, y0 - 2))
    pts = np.float32(pts)
    pts[:, 1] += 2.0 * np.sin(pts[:, 0] * 0.03)                 # nicht ganz gerade
    d = np.r_[0, np.cumsum(np.hypot(*np.diff(pts, axis=0).T))]
    ziel = d[-1] * aus(p)
    k = int(np.searchsorted(d, ziel))
    weg = pts[:max(2, k)]
    out = tex.copy()
    cv2.polylines(out, [np.int32(weg * 8)], False, farbe, dicke, cv2.LINE_AA, shift=3)
    return out


def strich(tex, x0, x1, y, p, farbe=ROT, dicke=5):
    if p <= 0:
        return tex
    xe = x0 + (x1 - x0) * aus(p)
    xs = np.linspace(x0, xe, max(2, int((xe - x0) / 8)))
    pts = np.float32([(x, y + 2.5 * math.sin(x * 0.02)) for x in xs])
    out = tex.copy()
    cv2.polylines(out, [np.int32(pts * 8)], False, farbe, dicke, cv2.LINE_AA, shift=3)
    return out


def stapel(bilder, abstand=18, grund=(255, 255, 255)):
    """Mehrere Ausschnitte gleicher Breite untereinander auf eine Fläche."""
    w = bilder[0].shape[1]
    h = sum(b.shape[0] for b in bilder) + abstand * (len(bilder) - 1)
    out = np.full((h, w, 3), grund, np.uint8)
    y = 0
    for b in bilder:
        out[y:y + b.shape[0]] = b
        y += b.shape[0] + abstand
    return out


# ---------------------------------------------------------------- Kamera im Raum
def homographie(tw, th, u, v, s, rx, ry, rz, cx, cy, f=2600.0):
    """Textur-Pixel -> Bild-Pixel. (u, v) = Blickpunkt auf der Textur (Anteile), der bei (cx, cy) landet; s = Bild-Pixel je Textur-Pixel dort;
    rx/ry/rz in Grad (rx kippt oben nach hinten, ry dreht die rechte Seite nach hinten)."""
    ax, ay, az = (math.radians(q) for q in (rx, ry, rz))
    Rx = np.float64([[1, 0, 0], [0, math.cos(ax), -math.sin(ax)], [0, math.sin(ax), math.cos(ax)]])
    Ry = np.float64([[math.cos(ay), 0, math.sin(ay)], [0, 1, 0], [-math.sin(ay), 0, math.cos(ay)]])
    Rz = np.float64([[math.cos(az), -math.sin(az), 0], [math.sin(az), math.cos(az), 0], [0, 0, 1]])
    R = Rz @ Ry @ Rx
    T1 = np.float64([[1, 0, -u * tw], [0, 1, -v * th], [0, 0, 1]])
    M = np.float64([[R[0, 0] * s, R[0, 1] * s, 0], [R[1, 0] * s, R[1, 1] * s, 0], [R[2, 0] * s, R[2, 1] * s, f]])
    K = np.float64([[f, 0, cx], [0, f, cy], [0, 0, 1]])
    return K @ M @ T1


_GRUND = {}
KACHEL = 156                   # Raster wie im Hintergrund der Website (weiche Kacheln mit runden Ecken), hier im Dunkelmodus


def grund(h, i=0):
    """Fast schwarzer Grund. Das Kachelraster (Vorbild: Hintergrund der Website) ist nur als leiser Schimmer zu sehen, der langsam wandert.
    i = Frame der Einblendung (für die Bewegung). h = 1920 oder 960 (oberer Teil desselben Bildes)."""
    if "detail" not in _GRUND:
        from PIL import Image, ImageDraw
        ss = 2
        im = Image.new("RGB", (W * ss, H * ss), (0, 0, 0))
        d = ImageDraw.Draw(im)
        rng = np.random.default_rng(11)
        x0 = (W - (W // KACHEL + 2) * KACHEL) // 2 + 30
        for gy in range(-1, H // KACHEL + 2):
            for gx in range(-1, W // KACHEL + 3):
                x, y = x0 + gx * KACHEL, gy * KACHEL - 40
                f = int(7 + rng.random() * 7)
                d.rounded_rectangle((x * ss + 5 * ss, y * ss + 5 * ss, (x + KACHEL) * ss - 5 * ss, (y + KACHEL) * ss - 5 * ss), 16 * ss,
                                    fill=(f, f + 1, f + 4), outline=(26, 29, 38), width=ss)
        _GRUND["detail"] = np.asarray(im.resize((W, H), Image.LANCZOS), np.float32)
        _GRUND["rauschen"] = (np.random.default_rng(3).random((H, W, 1), dtype=np.float32) - 0.5) * 1.2
        _GRUND["yy"] = np.linspace(-1, 1, H, dtype=np.float32)[:, None]
        _GRUND["xx"] = np.linspace(-1, 1, W, dtype=np.float32)[None, :]
    xx, yy = _GRUND["xx"], _GRUND["yy"]
    mx, my = 0.55 * math.sin(i * 0.021), 0.15 + 0.5 * math.cos(i * 0.015)
    schimmer = np.exp(-((xx - mx) ** 2 * 1.6 + (yy - my) ** 2 * 1.1))[..., None]
    g = np.float32([4, 5, 7]) + _GRUND["detail"] * (0.03 + 0.55 * schimmer) + np.float32([3, 4, 7]) * schimmer + _GRUND["rauschen"]
    return g if h == H else g[:h]


def fenster(tex):
    """Setzt den Beleg in ein Fenster wie auf dem Mac: Titelleiste mit den drei Punkten. Hell oder dunkel je nach Inhalt."""
    th, tw = tex.shape[:2]
    bh = max(24, int(tw * 0.040))
    hell = float(tex[: max(4, th // 6)].mean()) > 120
    leiste = np.full((bh, tw, 3), (236, 236, 238) if hell else (38, 40, 46), np.uint8)
    r = max(4, int(bh * 0.17))
    for k, farbe in enumerate(((255, 95, 87), (254, 188, 46), (40, 200, 64))):
        cv2.circle(leiste, (int(bh * 0.62 + k * bh * 0.52) * 4, (bh // 2) * 4), r * 4, farbe, -1, cv2.LINE_AA, shift=2)
    leiste[-1] = (208, 208, 212) if hell else (24, 25, 30)
    return np.vstack([leiste, tex])


def zoomtex(b, u, v, z, ow, oh):
    """Ausschnitt aus b um den Punkt (u, v) mit Vergrößerung z (1 = ganze Breite), immer im Format ow x oh: der Zoom passiert IM Fenster."""
    th, tw = b.shape[:2]
    w = tw / max(1.0, z)
    h = min(th, w * oh / ow)
    w = h * ow / oh
    x0 = min(max(0.0, u * tw - w / 2), tw - w)
    y0 = min(max(0.0, v * th - h / 2), th - h)
    M = np.float32([[ow / w, 0, -x0 * ow / w], [0, oh / h, -y0 * oh / h]])
    return cv2.warpAffine(b, M, (ow, oh), flags=cv2.INTER_AREA if ow / w < 1 else cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)


def wirf(tex, kam, h=H, radius=30, rand=True, i=0, chrome=True):
    """Beleg als Fenster mit runden Ecken auf den Grund setzen. kam: u, v, breit (Breite des Fensters in px), rx, ry, rz, cx, cy."""
    if chrome:
        tex = fenster(tex)
    th, tw = tex.shape[:2]
    s = kam["breit"] / tw
    if s < 0.7:                                   # stark verkleinert: vorher sauber herunterrechnen
        k = max(s / 0.9, 0.15)
        tex = cv2.resize(tex, (max(2, int(tw * k)), max(2, int(th * k))), interpolation=cv2.INTER_AREA)
        th, tw = tex.shape[:2]
        s = kam["breit"] / tw
    r = max(2, int(radius / max(s, 0.2)))
    a = rund(tw, th, r)
    rgba = np.dstack([tex.astype(np.float32), a * 255])
    if rand:
        kante = a - cv2.erode(a, np.ones((3, 3), np.uint8))
        rgba[..., :3] = rgba[..., :3] * (1 - 0.45 * kante[..., None]) + 120 * 0.45 * kante[..., None]
    Hm = homographie(tw, th, kam.get("u", 0.5), kam.get("v", 0.5), s, kam.get("rx", 0), kam.get("ry", 0), kam.get("rz", 0), kam["cx"], kam["cy"])
    bild = cv2.warpPerspective(rgba, Hm, (W, h), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=0)
    al = bild[..., 3] / 255
    rgb = bild[..., :3]
    klein = cv2.resize(rgb * al[..., None], (W // 8, h // 8), interpolation=cv2.INTER_AREA)
    schein = cv2.resize(cv2.GaussianBlur(klein, (0, 0), 16), (W, h), interpolation=cv2.INTER_LINEAR)
    ak = cv2.resize(al, (W // 8, h // 8), interpolation=cv2.INTER_AREA)
    schatten = cv2.resize(cv2.GaussianBlur(np.roll(ak, 4, axis=0), (0, 0), 6), (W, h), interpolation=cv2.INTER_LINEAR)[..., None]
    g = grund(h, i) * (1 - 0.75 * schatten) + schein * 0.13
    return g * (1 - al[..., None]) + rgb * al[..., None]


SPIEGELUNG = False        # Abiel 28.11.: die Spiegelung nach unten sieht zufällig aus -> aus


class Szene:
    """Eine Einblendung. tex(i) -> RGB-Textur des Belegs (mit Markierungen), kam(i) -> Kamera. form: "voll" oder "split".
    ein/aus: Frames, über die die obere Hälfte herein- bzw. hinausrutscht (0 = harter Schnitt). Nur für split.
    vorher = ("oben", Bild 960 hoch) oder ("voll", Bild 1920 hoch): das Bild davor wird in schub Frames nach links hinausgeschoben,
    der neue Beleg kommt von rechts (weicher Übergang statt Schnitt)."""
    def __init__(self, n, tex, kam, form="voll", ein=0, aus_=0, vorher=None, schub=12):
        self.n, self.tex, self.kam, self.form, self.ein, self.aus_, self.vorher, self.schub = n, tex, kam, form, ein, aus_, vorher, schub

    def anteil(self, i):
        g = 1.0
        if self.ein and i < self.ein:
            g = smooth((i + 1) / self.ein)
        if self.aus_ and i >= self.n - self.aus_:
            g = min(g, smooth((self.n - 1 - i) / self.aus_))
        return g

    def oben(self, i):
        return wirf(self.tex(i), self.kam(i), h=HALB, i=i)

    def voll(self, i):
        b = wirf(self.tex(i), self.kam(i), i=i)
        m = np.clip((UT_UNTEN - np.arange(H, dtype=np.float32)) / (UT_UNTEN - UT_OBEN), 0, 1)[:, None, None]
        m = m * m * (3 - 2 * m)
        return grund(H, i) * (1 - m) + b * m       # ragt ein Fenster in die Untertitel-Zone, läuft es dort ins Dunkle aus

    def bild(self, i):
        sch = np.linspace(0.45, 0, 26, dtype=np.float32)[:, None]      # weicher Schatten auf den Sprecher statt harter Linie
        if self.form == "voll":
            neu = self.voll(i)
            rgb = neu
            al = np.ones((H, W), np.float32)
            if (self.vorher or self.ein) and i < (self.schub if self.vorher else self.ein):
                # das Vollbild schiebt sich von rechts herein; links davon bleibt, was vorher da war (Sprecher bzw. der alte Beleg oben)
                d = self.schub if self.vorher else self.ein
                x = int(round(W * (1 - smooth((i + 1) / d))))
                rgb = np.zeros((H, W, 3), np.float32)
                al = np.zeros((H, W), np.float32)
                rgb[:, x:] = neu[:, :W - x]
                al[:, x:] = 1
                if self.vorher and x > 0:
                    rgb[:HALB, :x] = self.vorher[1][:, W - x:]
                    al[:HALB, :x] = 1
                    al[HALB:HALB + 26, :x] = sch
            elif self.aus_ and i >= self.n - self.aus_:
                # das Vollbild schiebt sich nach links hinaus und gibt frei, was darunter liegt (Sprecher oder B-Roll)
                x = int(round(W * smooth((i - (self.n - self.aus_) + 1) / self.aus_)))
                rgb = np.zeros((H, W, 3), np.float32)
                al = np.zeros((H, W), np.float32)
                if x < W:
                    rgb[:, :W - x] = neu[:, x:]
                    al[:, :W - x] = 1
            return rgb, al
        oben = self.oben(i)
        rgb = np.zeros((H, W, 3), np.float32)
        al = np.zeros((H, W), np.float32)
        if self.vorher and i < self.schub:
            art, alt = self.vorher
            x = int(round(W * (1 - smooth((i + 1) / self.schub))))    # so weit steht das alte Bild noch im Bild
            rgb[:HALB, x:] = oben[:, :W - x]
            al[:HALB, x:] = 1
            al[HALB:HALB + 26, x:] = sch
            if x > 0:
                if art == "voll":
                    rgb[:, :x] = alt[:, W - x:]
                    al[:, :x] = 1
                else:
                    rgb[:HALB, :x] = alt[:, W - x:]
                    al[:HALB, :x] = 1
                    al[HALB:HALB + 26, :x] = sch
            return rgb, al
        off = int(round(-HALB * (1 - self.anteil(i))))
        kante = HALB + off
        if kante > 0:
            rgb[:kante] = oben[HALB - kante:]
            al[:kante] = 1
            al[kante:kante + 26] = sch[:max(0, min(26, H - kante))]
        return rgb, al

    def schreibe(self, ziel):
        s = Schreiber(ziel)
        for i in range(self.n):
            rgb, al = self.bild(i)
            s.bild(rgb, al)
        s.zu()


def lerp(a, b, p):
    return a + (b - a) * p


def kamera(i, n, von, nach, kurve=smooth):
    """Kamera zwischen zwei Einstellungen (dicts) über die ganze Länge."""
    p = kurve(i / max(1, n - 1))
    return {k: lerp(von[k], nach.get(k, von[k]), p) for k in von}


# ================================================================ Mac-Schreibtisch (Abiel 28.11.: ein nachgebauter Bildschirm mit mehreren Fenstern)
SLOT = 1180                    # Abstand der Fenster auf dem Schreibtisch (Welt-Pixel; bei Zoom 1 = Bild-Pixel)
LEISTE = 46                    # Höhe der Menüleiste
_SFNS = "/System/Library/Fonts/SFNS.ttf"


def _schrift(px, gewicht="Regular"):
    from PIL import ImageFont
    ft = ImageFont.truetype(_SFNS, px)
    try:
        ft.set_variation_by_name(gewicht)
    except Exception:
        pass
    return ft


@functools.lru_cache(None)
def hintergrundbild(breite):
    """Eigener Hintergrund im Stil der Mac-Bildschirmhintergründe: dunkles Blau mit weichen, leuchtenden Farbwellen. Kein Apple-Bild."""
    rng = np.random.default_rng(5)
    k = 8
    w, h = breite // k + 2, H // k
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    bild = np.zeros((h, w, 3), np.float32) + np.float32([10, 14, 34])
    farben = [(34, 60, 170), (120, 50, 190), (230, 80, 120), (250, 150, 70), (30, 120, 200), (90, 40, 150)]
    n = max(6, breite // 420)
    for j in range(n):
        cx = (j + 0.5) / n * w + rng.normal(0, w / n * 0.25)
        welle = h * (0.80 + 0.10 * math.sin(j * 1.7)) + 22 * np.sin(xx / w * math.pi * (2.5 + j % 3) + j)
        d = np.exp(-((xx - cx) / (w / n * 1.3)) ** 2) * np.exp(-((yy - welle) / (h * 0.20)) ** 2)
        bild += d[..., None] * np.float32(farben[j % len(farben)]) * 0.62
    bild = cv2.GaussianBlur(bild, (0, 0), 6)
    bild = cv2.resize(bild, (breite, H), interpolation=cv2.INTER_CUBIC)
    v = np.linspace(-1, 1, H, dtype=np.float32)[:, None, None]
    bild *= (1 - 0.30 * v ** 2)
    return np.clip(bild + (rng.random((H, breite, 1), dtype=np.float32) - 0.5) * 2, 0, 255)


@functools.lru_cache(None)
def menueleiste(app):
    from PIL import Image, ImageDraw
    im = Image.new("RGBA", (W, LEISTE), (18, 20, 30, 150))
    d = ImageDraw.Draw(im)
    x = 26
    for k, t in enumerate([app, "Ablage", "Bearbeiten", "Darstellung", "Fenster", "Hilfe"]):
        ft = _schrift(22, "Bold" if k == 0 else "Medium")
        d.text((x, 10), t, font=ft, fill=(255, 255, 255, 240))
        x += d.textlength(t, font=ft) + 30
    ft = _schrift(22, "Medium")
    t = "Mo. 9:41"
    d.text((W - 26 - d.textlength(t, font=ft), 10), t, font=ft, fill=(255, 255, 255, 240))
    bx = W - 26 - d.textlength(t, font=ft) - 70                      # Batterie und Funk als einfache Zeichen
    d.rounded_rectangle((bx, 15, bx + 36, 31), 5, outline=(255, 255, 255, 220), width=2)
    d.rounded_rectangle((bx + 4, 19, bx + 28, 27), 2, fill=(255, 255, 255, 230))
    for r_ in (4, 10, 16):
        d.arc((bx - 46 - r_, 30 - r_, bx - 46 + r_, 30 + r_), 225, 315, fill=(255, 255, 255, 230), width=3)
    return np.asarray(im, np.float32)


@functools.lru_cache(None)
def dock():
    """Dock unten: Glasleiste mit neutralen, runden Symbolen (keine fremden App-Logos)."""
    from PIL import Image, ImageDraw
    n, g, a = 8, 86, 14
    bw, bh = n * g + (n + 1) * a, g + 2 * a
    im = Image.new("RGBA", (W, bh + 30), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    x0 = (W - bw) // 2
    d.rounded_rectangle((x0, 0, x0 + bw, bh), 30, fill=(235, 238, 250, 62), outline=(255, 255, 255, 70), width=2)
    paare = [((80, 150, 255), (40, 90, 230)), ((120, 220, 150), (40, 170, 90)), ((255, 190, 90), (250, 120, 50)), ((250, 110, 130), (220, 50, 90)),
             ((190, 140, 255), (120, 70, 220)), ((120, 220, 235), (40, 150, 200)), ((245, 245, 248), (200, 204, 214)), ((90, 96, 112), (44, 48, 60))]
    for k, (o, u) in enumerate(paare):
        x = x0 + a + k * (g + a)
        kachel = Image.new("RGBA", (g, g))
        dk = ImageDraw.Draw(kachel)
        for y in range(g):
            t = y / (g - 1)
            dk.line((0, y, g, y), fill=tuple(int(o[c] + (u[c] - o[c]) * t) for c in range(3)) + (255,))
        maske = Image.new("L", (g * 4, g * 4), 0)
        ImageDraw.Draw(maske).rounded_rectangle((0, 0, g * 4 - 1, g * 4 - 1), 20 * 4, fill=255)
        im.paste(kachel, (x, a), maske.resize((g, g), Image.LANCZOS))
        if k in (0, 2, 5):
            d.ellipse((x + g // 2 - 3, bh + 6, x + g // 2 + 3, bh + 12), fill=(255, 255, 255, 220))
    return np.asarray(im, np.float32)


class Schreibtisch:
    """Ein nachgebauter Mac-Bildschirm mit mehreren Fenstern nebeneinander. Die Kamera fährt von Fenster zu Fenster (wie ein Wechsel des Schreibtischs);
    Menüleiste und Dock stehen fest am Bildrand. fenster: Liste dict(tex=f(i)->RGB, breit, cy, app). kam(i) -> dict(x Welt-Mitte, s Zoom, fy Zoom-Mitte y).
    kante(i) -> bis zu welcher Zeile der Bildschirm sichtbar ist (1920 = ganz, 960 = obere Hälfte, darunter der Sprecher).
    ein/aus: Frames, über die sich der Bildschirm von rechts herein- bzw. nach links hinausschiebt."""
    def __init__(self, n, fenster, kam, kante, app, ein=0, aus_=0):
        self.n, self.fenster, self.kam, self.kante, self.app, self.ein, self.aus_ = n, fenster, kam, kante, app, ein, aus_
        self.breite = W + SLOT * (len(fenster) - 1) + 800
        self.wand = hintergrundbild(self.breite)

    def welt_x(self, k):
        return 400 + W / 2 + SLOT * k

    def bildschirm(self, i):
        k_ = self.kam(i)
        s, cx, fy = k_["s"], k_["x"], k_.get("fy", 610)
        M = np.float32([[s, 0, W / 2 - cx * s], [0, s, fy - fy * s]])
        b = cv2.warpAffine(self.wand, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
        for k, f in enumerate(self.fenster):
            sx = (self.welt_x(k) - cx) * s + W / 2
            br = f["breit"] * s
            if sx + br / 2 < -40 or sx - br / 2 > W + 40:
                continue
            tex = fenster(f["tex"](i))
            th, tw = tex.shape[:2]
            z = br / tw
            if z < 0.7:
                q = max(z / 0.9, 0.15)
                tex = cv2.resize(tex, (max(2, int(tw * q)), max(2, int(th * q))), interpolation=cv2.INTER_AREA)
                th, tw = tex.shape[:2]
                z = br / tw
            sy = (f["cy"] - fy) * s + fy
            Mf = np.float32([[z, 0, sx - br / 2], [0, z, sy - th * z / 2]])
            a = rund(tw, th, max(2, int(26 / z)))
            rgba = cv2.warpAffine(np.dstack([tex.astype(np.float32), a * 255]), Mf, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=0)
            al = rgba[..., 3:] / 255
            ak = cv2.resize(al[..., 0], (W // 8, H // 8), interpolation=cv2.INTER_AREA)
            sch = cv2.resize(cv2.GaussianBlur(np.roll(ak, 3, axis=0), (0, 0), 5), (W, H), interpolation=cv2.INTER_LINEAR)[..., None]
            b = b * (1 - 0.55 * sch)
            b = b * (1 - al) + rgba[..., :3] * al
        m = menueleiste(self.app(i))
        b[:LEISTE] = b[:LEISTE] * (1 - m[..., 3:] / 255) + m[..., :3] * (m[..., 3:] / 255)
        d = dock()
        y0 = H - d.shape[0] - 18
        b[y0:y0 + d.shape[0]] = b[y0:y0 + d.shape[0]] * (1 - d[..., 3:] / 255) + d[..., :3] * (d[..., 3:] / 255)
        return b

    def bild(self, i):
        neu = self.bildschirm(i)
        kante = int(round(max(0, min(H, self.kante(i)))))
        al = np.zeros((H, W), np.float32)
        al[:kante] = 1
        if 0 < kante < H:
            al[kante:kante + 26] = np.linspace(0.45, 0, 26, dtype=np.float32)[:, None][:max(0, min(26, H - kante))]
        rgb = neu
        if self.ein and i < self.ein:
            x = int(round(W * (1 - smooth((i + 1) / self.ein))))
            rgb = np.zeros_like(neu); rgb[:, x:] = neu[:, :W - x]
            al[:, :x] = 0
        elif self.aus_ and i >= self.n - self.aus_:
            x = int(round(W * smooth((i - (self.n - self.aus_) + 1) / self.aus_)))
            rgb = np.zeros_like(neu)
            if x < W:
                rgb[:, :W - x] = neu[:, x:]
            al[:, max(0, W - x):] = 0
        return rgb, al


class Teil:
    """Ausschnitt aus einem Schreibtisch-Clip (ein Eintrag der Timeline)."""
    def __init__(self, tisch, ab, n):
        self.tisch, self.ab, self.n = tisch, ab, n

    def bild(self, i):
        return self.tisch.bild(self.ab + i)

    def schreibe(self, ziel):
        s = Schreiber(ziel)
        for i in range(self.n):
            rgb, al = self.bild(i)
            s.bild(rgb, al)
        s.zu()


# ================================================================ Echter Mac-Bildschirm im 16:9-Format (Abiel 28.11. abends)
MAC = Path(__file__).parent / "mac"          # hintergrund (Apple „iMac Blue“), Symbole von diesem Mac, AC-Logo
WELT_W, WELT_H = 5760, 3240                   # ein 16:9-Bildschirm; die Kamera (Hochformat) sieht immer nur einen Ausschnitt
TITEL = 56                                     # Höhe der Titelleiste eines Fensters


def squircle(w, h, r, n=5.0, oben=True, unten=True):
    """Maske mit Apples „Squircle“-Ecken (Superellipse statt Kreisbogen): der Bogen beginnt früher und läuft weicher in die Gerade."""
    ss = 3
    W_, H_ = w * ss, h * ss
    c = min(r * 1.53 * ss, W_ / 2, H_ / 2)
    yy, xx = np.mgrid[0:H_, 0:W_].astype(np.float32)
    dx = np.clip(np.maximum(c - xx, xx - (W_ - 1 - c)), 0, None) / c
    dy_o = np.clip(c - yy, 0, None) / c if oben else np.zeros_like(yy)
    dy_u = np.clip(yy - (H_ - 1 - c), 0, None) / c if unten else np.zeros_like(yy)
    dy = np.maximum(dy_o, dy_u)
    m = ((dx ** n + dy ** n) <= 1.0).astype(np.float32)
    return cv2.resize(m, (w, h), interpolation=cv2.INTER_AREA)


def _lade(name):
    b = cv2.imread(str(MAC / name), cv2.IMREAD_UNCHANGED)
    assert b is not None, name
    return cv2.cvtColor(b, cv2.COLOR_BGRA2RGBA if b.shape[2] == 4 else cv2.COLOR_BGR2RGB)


def _ueber(ziel, rgba, x, y):
    """RGBA-Bild an (x, y) über ziel (RGB uint8) legen, beschnitten."""
    h, w = rgba.shape[:2]
    x0, y0, x1, y1 = max(0, x), max(0, y), min(ziel.shape[1], x + w), min(ziel.shape[0], y + h)
    if x1 <= x0 or y1 <= y0:
        return
    t = rgba[y0 - y:y1 - y, x0 - x:x1 - x].astype(np.float32)
    a = t[..., 3:] / 255 if t.shape[2] == 4 else 1.0
    ziel[y0:y1, x0:x1] = (ziel[y0:y1, x0:x1] * (1 - a) + t[..., :3] * a).astype(np.uint8)


class MacBildschirm:
    """16:9-Bildschirm mit echtem Hintergrund, Menüleiste, Dock und mehreren Fenstern gleichzeitig. fenster: Liste dict(name, cx, cy, w, h, titel,
    tex=f(i)->RGB oder None (= Loch: dort liegt in Resolve die A-Roll, das Fenster ist der „Recorder“), dunkel=bool).
    kam(i) -> dict(cx, cy, s, ay): Welt-Punkt (cx, cy) liegt im Bild bei (540, ay), s = Bild-Pixel je Welt-Pixel."""
    def __init__(self, n, fenster, kam, app="Chrome"):
        from PIL import Image, ImageDraw
        self.n, self.fenster, self.kam = n, fenster, kam
        wand = _lade("imac_blue.png")[..., :3]
        hh = int(wand.shape[1] * WELT_H / WELT_W)
        y0 = (wand.shape[0] - hh) // 2
        welt = cv2.resize(wand[y0:y0 + hh], (WELT_W, WELT_H), interpolation=cv2.INTER_AREA)
        # --- Menüleiste
        im = Image.new("RGBA", (WELT_W, 52), (255, 255, 255, 70))
        d = ImageDraw.Draw(im)
        x = 34
        d.text((x, 9), "", font=_schrift(30, "Regular"), fill=(20, 20, 24, 255)); x += 62
        for k, t in enumerate([app, "Ablage", "Bearbeiten", "Anzeigen", "Verlauf", "Lesezeichen", "Profile", "Tab", "Fenster", "Hilfe"]):
            ft = _schrift(25, "Bold" if k == 0 else "Medium")
            d.text((x, 11), t, font=ft, fill=(20, 20, 24, 255))
            x += d.textlength(t, font=ft) + 36
        ft = _schrift(25, "Medium")
        t = "Sa. 28. Nov.  13:24"
        xr = WELT_W - 34 - d.textlength(t, font=ft)
        d.text((xr, 11), t, font=ft, fill=(20, 20, 24, 255))
        bx = xr - 96
        d.rounded_rectangle((bx, 16, bx + 44, 36), 6, outline=(20, 20, 24, 230), width=2)
        d.rounded_rectangle((bx + 4, 20, bx + 34, 32), 3, fill=(20, 20, 24, 235))
        for r_ in (5, 12, 19):
            d.arc((bx - 60 - r_, 36 - r_, bx - 60 + r_, 36 + r_), 225, 315, fill=(20, 20, 24, 235), width=4)
        _ueber(welt, np.asarray(im), 0, 0)
        # --- Dock: Glasleiste, echte Symbole, Trennstrich vor dem Papierkorb
        g, luft, rand = 132, 18, 20
        logo = _lade("ac_logo.png")
        marke = logo[:, :int(logo.shape[0] * 0.80)]                              # nur das Zeichen links im Schriftzug
        kachel = np.full((g, g, 4), 255, np.uint8)
        kachel[..., 3] = (squircle(g, g, 30) * 255).astype(np.uint8)
        kk = cv2.resize(marke, (int(g * 0.52 * marke.shape[1] / marke.shape[0]), int(g * 0.52)), interpolation=cv2.INTER_AREA)
        _k = kachel[..., :3].copy(); _ueber(_k, kk, (g - kk.shape[1]) // 2, (g - kk.shape[0]) // 2); kachel[..., :3] = _k
        kachel = cv2.copyMakeBorder(kachel[10:-10, 10:-10], 10, 10, 10, 10, cv2.BORDER_CONSTANT, value=(0, 0, 0, 0)) if False else kachel
        symbole = [cv2.resize(_lade(f), (g, g), interpolation=cv2.INTER_AREA) for f in ("finder.png", "apps.png", "chrome.png")] + \
                  [cv2.resize(kachel, (int(g * 0.84), int(g * 0.84)), interpolation=cv2.INTER_AREA)] + \
                  [cv2.resize(_lade(f), (g, g), interpolation=cv2.INTER_AREA) for f in ("settings.png", "trash.png")]
        bw = len(symbole) * g + (len(symbole) + 1) * luft + 30
        bh = g + 2 * rand
        dx, dy = (WELT_W - bw) // 2, WELT_H - bh - 16
        glas = cv2.GaussianBlur(welt[dy:dy + bh, dx:dx + bw], (0, 0), 18).astype(np.float32) * 0.72 + 255 * 0.28
        m = squircle(bw, bh, 46)[..., None]
        kante = (m - cv2.erode(m[..., 0], np.ones((3, 3), np.uint8))[..., None])
        welt[dy:dy + bh, dx:dx + bw] = (welt[dy:dy + bh, dx:dx + bw] * (1 - m) + (glas * (1 - 0.5 * kante) + 255 * 0.5 * kante) * m).astype(np.uint8)
        x = dx + luft
        for k, s_ in enumerate(symbole):
            if k == len(symbole) - 1:
                cv2.line(welt, (x + 6, dy + 26), (x + 6, dy + bh - 26), (235, 240, 250), 2, cv2.LINE_AA); x += 30
            off = (g - s_.shape[0]) // 2
            _ueber(welt, s_, x + off, dy + rand + off)
            if k in (0, 2, 3):
                cv2.circle(welt, (x + g // 2, dy + bh - 9), 4, (40, 44, 56), -1, cv2.LINE_AA)
            x += g + luft
        # --- Fenster: Schatten, Titelleiste; Inhalt kommt je Frame
        self.loch = np.zeros((WELT_H, WELT_W), np.uint8)
        for f in fenster:
            w, h = f["w"], f["h"] + TITEL
            x0, y0 = int(f["cx"] - w / 2), int(f["cy"] - h / 2)
            f["rect"] = (x0, y0, w, h)
            f["maske"] = squircle(w, h, 26)
            pad = 120
            sch = np.zeros((h + 2 * pad, w + 2 * pad), np.float32)
            sch[pad:pad + h, pad:pad + w] = f["maske"]
            sch = cv2.GaussianBlur(sch, (0, 0), 34)[..., None] * 0.42
            ya, xa = y0 - pad + 26, x0 - pad
            aus = welt[max(0, ya):ya + sch.shape[0], max(0, xa):xa + sch.shape[1]]
            sch = sch[max(0, -ya):max(0, -ya) + aus.shape[0], max(0, -xa):max(0, -xa) + aus.shape[1]]
            aus[:] = (aus * (1 - sch)).astype(np.uint8)
            dunkel = f.get("dunkel", False)
            leiste = Image.new("RGB", (w, TITEL), (44, 45, 50) if dunkel else (238, 238, 240))
            dl = ImageDraw.Draw(leiste)
            for k, farbe in enumerate(((255, 95, 87), (254, 188, 46), (40, 200, 64))):
                dl.ellipse((22 + k * 30, TITEL // 2 - 9, 40 + k * 30, TITEL // 2 + 9), fill=farbe)
            ft = _schrift(22, "Semibold")
            tw_ = dl.textlength(f["titel"], font=ft)
            dl.text(((w - tw_) / 2, 14), f["titel"], font=ft, fill=(235, 235, 240) if dunkel else (60, 60, 66))
            if f.get("tex") is None:
                dl.ellipse(((w - tw_) / 2 - 30, TITEL // 2 - 8, (w - tw_) / 2 - 14, TITEL // 2 + 8), fill=(255, 69, 58))
            f["leiste"] = np.asarray(leiste)
            if f.get("tex") is None:
                self.loch[y0 + TITEL:y0 + h, x0:x0 + w] = (f["maske"][TITEL:] * 255).astype(np.uint8)
        self.welt = welt

    def bild(self, i):
        k = self.kam(i)
        s, cx, cy, ay = k["s"], k["cx"], k["cy"], k["ay"]
        # sichtbarer Ausschnitt der Welt (mit Rand)
        wx0, wx1 = int(cx - W / 2 / s) - 4, int(cx + W / 2 / s) + 4
        wy0, wy1 = int(cy - ay / s) - 4, int(cy + (H - ay) / s) + 4
        ax0, ay0, ax1, ay1 = max(0, wx0), max(0, wy0), min(WELT_W, wx1), min(WELT_H, wy1)
        teil = self.welt[ay0:ay1, ax0:ax1].copy()
        for f in self.fenster:
            x0, y0, w, h = f["rect"]
            if x0 > ax1 or x0 + w < ax0 or y0 > ay1 or y0 + h < ay0:
                continue
            if f.get("tex") is None:
                inhalt = np.zeros((h - TITEL, w, 3), np.uint8)
            else:
                inhalt = cv2.resize(f["tex"](i), (w, h - TITEL), interpolation=cv2.INTER_AREA)
            ganz = np.dstack([np.vstack([f["leiste"], inhalt]), (f["maske"] * 255).astype(np.uint8)])
            _ueber(teil, ganz, x0 - ax0, y0 - ay0)
        M = np.float32([[s, 0, W / 2 - (cx - ax0) * s], [0, s, ay - (cy - ay0) * s]])
        rgb = cv2.warpAffine(teil, M, (W, H), flags=cv2.INTER_AREA if s < 0.8 else cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE).astype(np.float32)
        loch = cv2.warpAffine(self.loch[ay0:ay1, ax0:ax1], M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=0)
        al = 1 - loch.astype(np.float32) / 255
        if getattr(self, "unschaerfe", 0):
            # Bewegungsunschärfe wie bei einer echten Kamera (halbe Belichtungszeit): Fahrt = Wisch in Fahrtrichtung, Zoom = radial
            a_, b_ = self.kam(i - 0.5), self.kam(i + 0.5)
            dx, dy = -(b_["cx"] - a_["cx"]) * s, -(b_["cy"] - a_["cy"]) * s + (b_["ay"] - a_["ay"])
            lang = math.hypot(dx, dy) * self.unschaerfe
            if lang > 3:
                n_ = int(min(121, lang)) | 1
                kern = np.zeros((n_, n_), np.float32)
                c_ = n_ // 2
                cv2.line(kern, (int(round(c_ - dx / max(1e-6, math.hypot(dx, dy)) * c_)), int(round(c_ - dy / max(1e-6, math.hypot(dx, dy)) * c_))),
                         (int(round(c_ + dx / max(1e-6, math.hypot(dx, dy)) * c_)), int(round(c_ + dy / max(1e-6, math.hypot(dx, dy)) * c_))), 1.0, 1, cv2.LINE_AA)
                kern /= kern.sum()
                rgb = cv2.filter2D(rgb, -1, kern, borderType=cv2.BORDER_REPLICATE)
                al = cv2.filter2D(al, -1, kern, borderType=cv2.BORDER_REPLICATE)
            r_ = b_["s"] / a_["s"]
            if abs(r_ - 1) > 0.012 and lang < 40:
                sum_rgb, sum_al = np.zeros_like(rgb), np.zeros_like(al)
                stufen = np.exp(np.linspace(-0.5, 0.5, 5) * math.log(r_) * self.unschaerfe * 0.5)
                for q_ in stufen:
                    Mz = np.float32([[q_, 0, (1 - q_) * W / 2], [0, q_, (1 - q_) * ay]])
                    sum_rgb += cv2.warpAffine(rgb, Mz, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
                    sum_al += cv2.warpAffine(al, Mz, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
                rgb, al = sum_rgb / len(stufen), sum_al / len(stufen)
        if k.get("offen"):                       # Kamera steht genau auf dem Recorder: das ganze Bild ist die A-Roll
            al[:] = 0
        return rgb, al

    def schreibe(self, ziel):
        s = Schreiber(ziel)
        for i in range(self.n):
            rgb, al = self.bild(i)
            s.bild(rgb, al)
        s.zu()


# ================================================================ Split wie im Vorbild-Video (28.11.2026, Referenzen/Reel-Referenzen/Ad-Vorbild 2026-11-28)
# Gemessen am Vorbild: obere Bildhälfte (bis 50 %) mit blauem Verlauf (oben links hell, unten rechts tief), darauf die Bildschirmaufnahme als Fenster
# mit runden Ecken und Schatten (Rand links 8,5 %, oben 4,7 %), oder die Aufnahme herangezoomt randlos über die ganze obere Hälfte.
# Harte Schnitte hinein und hinaus, keine Blenden. Unten der Sprecher, deutlich näher. Untertitel sitzen genau auf der Naht.
@functools.lru_cache(None)
def blau_grund():
    yy, xx = np.mgrid[0:HALB, 0:W].astype(np.float32)
    u, v = xx / (W - 1), yy / (HALB - 1)
    ol, or_, ul, ur = (np.float32(c) for c in ((82, 173, 212), (27, 125, 196), (0, 74, 176), (1, 33, 129)))      # Farben aus dem Vorbild
    g = (ol * (1 - u)[..., None] + or_ * u[..., None]) * (1 - v)[..., None] + (ul * (1 - u)[..., None] + ur * u[..., None]) * v[..., None]
    return g + (np.random.default_rng(2).random((HALB, W, 1), dtype=np.float32) - 0.5) * 1.5


class SplitBlau:
    """Obere Hälfte wie im Vorbild. tex(i) -> RGB. randlos=False: Fenster (Breite breit px, oben verankert bei y = oben) auf blauem Verlauf;
    randlos=True: die Aufnahme füllt die obere Hälfte. chrome: Titelleiste mit drei Punkten dazurechnen."""
    form = "split"

    def __init__(self, n, tex, breit=920, oben=62, randlos=False, chrome=True):
        self.n, self.tex, self.breit, self.oben, self.randlos, self.chrome = n, tex, breit, oben, randlos, chrome

    def oben_bild(self, i):
        t = self.tex(i)
        if self.randlos:
            th, tw = t.shape[:2]
            k = max(W / tw, HALB / th)
            t = cv2.resize(t, (int(math.ceil(tw * k)), int(math.ceil(th * k))), interpolation=cv2.INTER_AREA if k < 1 else cv2.INTER_CUBIC)
            y0, x0 = 0, (t.shape[1] - W) // 2
            b = t[y0:y0 + HALB, x0:x0 + W].astype(np.float32)
            # die schmale Untertitel-Schrift sitzt auf der Naht: dort läuft die Aufnahme leicht ins Dunkle, sonst ist Weiß auf Weiß unlesbar
            ab = np.clip((np.arange(HALB, dtype=np.float32) - (HALB - 150)) / 150, 0, 1)[:, None, None] ** 1.5 * 0.62
            return b * (1 - ab)
        if self.chrome:
            t = fenster(t)
        th, tw = t.shape[:2]
        w = int(self.breit)
        h = int(round(th * w / tw))
        t = cv2.resize(t, (w, h), interpolation=cv2.INTER_AREA if w < tw else cv2.INTER_CUBIC)
        m = squircle(w, h, 20)
        b = blau_grund().copy()
        x0 = (W - w) // 2
        if self.oben is None:                                # mittig zwischen Bildrand oben und den Untertiteln auf der Naht (Abiel 28.11.: keine leere blaue Fläche)
            self.oben = max(26, (HALB - 56 - h) // 2)
        pad = 90
        sch = np.zeros((HALB + 2 * pad, W + 2 * pad), np.float32)
        ya, yb = self.oben, min(HALB + pad, self.oben + h)
        sch[pad + ya + 18:pad + yb + 18, pad + x0:pad + x0 + w] = m[:yb - ya]
        sch = cv2.GaussianBlur(sch, (0, 0), 22)[pad:pad + HALB, pad:pad + W, None] * 0.45
        b *= (1 - sch)
        hh = min(h, HALB - self.oben)                       # ragt das Fenster über die Naht, wird es dort abgeschnitten (wie im Vorbild)
        a = m[:hh, :, None]
        b[self.oben:self.oben + hh, x0:x0 + w] = b[self.oben:self.oben + hh, x0:x0 + w] * (1 - a) + t[:hh].astype(np.float32) * a
        return b

    def bild(self, i):
        rgb = np.zeros((H, W, 3), np.float32)
        al = np.zeros((H, W), np.float32)
        rgb[:HALB] = self.oben_bild(i)
        al[:HALB] = 1
        return rgb, al

    def schreibe(self, ziel):
        s = Schreiber(ziel)
        for i in range(self.n):
            rgb, al = self.bild(i)
            s.bild(rgb, al)
        s.zu()


# ---------------------------------------------------------------- Zoom im Fenster ohne Seitwärts-Wackeln (Abiel 28.11.: „Video“ rutschte kurz aus dem Bild)
# zoomtex() hat Mittelpunkt und Vergrößerung getrennt überblendet und am Rand begrenzt: dadurch wanderte der Ausschnitt erst zur Seite und wieder zurück.
# Hier wird der Ausschnitt selbst überblendet: Größe geometrisch, Lage im gleichen Verhältnis. Jede Kante bewegt sich nur in eine Richtung.
def ausschnitt(b, u, v, z, ow, oh):
    """Ausschnitt (x0, y0, w, h) um den Punkt (u, v) bei Vergrößerung z, im Format ow:oh, ganz innerhalb von b."""
    th, tw = b.shape[:2]
    w = tw / max(1.0, z)
    h = min(th, w * oh / ow)
    w = h * ow / oh
    return (min(max(0.0, u * tw - w / 2), tw - w), min(max(0.0, v * th - h / 2), th - h), w, h)


def zwischen(r0, r1, p):
    """Ausschnitt zwischen r0 und r1 (p = 0..1). Bei gleicher Größe reine Fahrt, sonst Zoom auf einen festen Fluchtpunkt."""
    (x0, y0, w0, h0), (x1, y1, w1, h1) = r0, r1
    if abs(w0 - w1) < 1e-6:
        return (lerp(x0, x1, p), lerp(y0, y1, p), w0, h0)
    w = w0 * (w1 / w0) ** p
    k = (w0 - w) / (w0 - w1)
    return (lerp(x0, x1, k), lerp(y0, y1, k), w, lerp(h0, h1, k))


def schneide(b, r, ow, oh):
    x0, y0, w, h = r
    M = np.float32([[ow / w, 0, -x0 * ow / w], [0, oh / h, -y0 * oh / h]])
    return cv2.warpAffine(b, M, (ow, oh), flags=cv2.INTER_AREA if ow / w < 1 else cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)
