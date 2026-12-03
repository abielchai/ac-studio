# -*- coding: utf-8 -*-
"""Screen-Szenen als fertige Grafik-Clips (ProRes 4444 mit Alpha, 1080x1920, 29,97), die in Resolve auf V2 über der A-Roll liegen.
Grund (Feedback Abiel 26.11. + Recherche Blickführung): Der Sprecher springt nicht mehr zwischen Vollbild und unterer Hälfte.

  hinter : Fenster mit dem Screen oben im Bild, der Sprecher bleibt, wo er ist, und steht freigestellt DAVOR (Loch im Fenster).
  insert : dunkler Grund, Fenster mittig auf der Augenhöhe (y 640), Captions darunter. Für Dinge, die man ganz sehen muss.

Die A-Roll auf V1 bleibt das Original (Abiel gradet sie selbst); nur das Fenster ist gerechnet. Freistellen: freistellen.py (macOS).
Aufruf über a01.py (rechne_szenen)."""
import os, subprocess, math
from pathlib import Path
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFilter

FF = "/opt/homebrew/bin/ffmpeg" if os.path.exists("/opt/homebrew/bin/ffmpeg") else "ffmpeg"
FPS = 30000 / 1001
W, H = 1080, 1920
ANKER = 640                      # Augenhöhe des Sprechers: hier liegt der Blick


def smooth(p):
    p = max(0.0, min(1.0, p))
    return p * p * p * (p * (6 * p - 15) + 10)


def aus(p):                      # ease-out
    p = max(0.0, min(1.0, p))
    return 1 - (1 - p) ** 3


def lies(pfad, ab, n, vf, w, h):
    """n Bilder ab Sekunde ab, auf feste 29,97 fps gebracht (CleanShot-Dateien sind VFR), als RGB-Arrays. Letztes Bild wird gehalten."""
    cmd = [FF, "-v", "error", "-ss", f"{max(0, ab):.4f}", "-i", str(pfad), "-vf", f"fps=30000/1001,{vf}", "-frames:v", str(n),
           "-f", "rawvideo", "-pix_fmt", "rgb24", "-"]
    p = subprocess.Popen(cmd, stdout=subprocess.PIPE)
    letzt = None
    for _ in range(n):
        b = p.stdout.read(w * h * 3)
        if len(b) == w * h * 3:
            letzt = np.frombuffer(b, np.uint8).reshape(h, w, 3)
        if letzt is None:
            raise RuntimeError(f"kein Bild aus {pfad} bei {ab}")
        yield letzt
    p.stdout.close(); p.wait()


def lies_aroll(take_pfad, quellframes, w=540, h=960):
    """A-Roll-Bilder zu einer Liste von Quell-Frames (zusammenhängende Läufe werden in einem Rutsch gelesen), BGR."""
    out, i = [], 0
    while i < len(quellframes):
        j = i
        while j + 1 < len(quellframes) and quellframes[j + 1] == quellframes[j] + 1:
            j += 1
        n = j - i + 1
        cmd = [FF, "-v", "error", "-ss", f"{(quellframes[i] - 0.5) / FPS:.5f}", "-i", str(take_pfad), "-vf", f"scale={w}:{h}",
               "-frames:v", str(n), "-f", "rawvideo", "-pix_fmt", "bgr24", "-"]
        roh = subprocess.run(cmd, capture_output=True, check=True).stdout
        a = np.frombuffer(roh, np.uint8).reshape(-1, h, w, 3)
        assert len(a) == n, (len(a), n)
        out += list(a)
        i = j + 1
    return out


def sprecher_matte(bild_bgr, z, pan, tilt):
    """Maske des Sprechers im Timeline-Bild (1080x1920) für die A-Roll-Lage (Zoom, Pan, Tilt wie im Inspector)."""
    import freistellen as F
    s = W / bild_bgr.shape[1]
    M = np.float32([[z * s, 0, 540 - 540 * z + pan], [0, z * s, 960 - 960 * z - tilt]])
    im = cv2.warpAffine(bild_bgr, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
    hell = F.hell(im)
    return matte_sauber(F.matte(hell), hell)


def loecher_zu(binaer):
    """Füllt alles, was von der Maske ganz umschlossen ist."""
    rand = cv2.copyMakeBorder(binaer, 1, 1, 1, 1, cv2.BORDER_CONSTANT, value=0)
    f = np.zeros((rand.shape[0] + 2, rand.shape[1] + 2), np.uint8)
    cv2.floodFill(rand, f, (0, 0), 2)
    return (rand[1:-1, 1:-1] != 2).astype(np.uint8)


def matte_sauber(m, hell):
    """Korrigiert zwei Fehler der Personen-Erkennung, ohne das Innere der Person anzutasten:
    1. Ausläufer: Helles hinter einer gehobenen Hand (weiße Säule) wird als schmaler Streifen mitgenommen. Entfernt wird eine fast weiße,
       farblose Fläche nur, wenn sie am Rand der Silhouette liegt (nirgends tiefer als 60 px im Inneren) – Stirn und Shirt liegen tiefer.
    2. Löcher im Inneren werden immer geschlossen (27.11.: eine frühere Fassung warf helle Stirn-Stellen heraus, das Fenster schien durch)."""
    m = m.copy()
    sil = loecher_zu((m > 0.5).astype(np.uint8))
    tiefe = cv2.distanceTransform(sil, cv2.DIST_L2, 5)
    hsv = cv2.cvtColor(hell, cv2.COLOR_BGR2HSV)
    weiss = ((m > 0.2) & (hsv[..., 2] > 150) & (hsv[..., 1] < 46)).astype(np.uint8)
    weiss = cv2.morphologyEx(weiss, cv2.MORPH_OPEN, np.ones((9, 9), np.uint8))
    k, lab, st, _ = cv2.connectedComponentsWithStats(weiss, connectivity=8)
    for j in range(1, k):
        teil = lab == j
        if st[j, cv2.CC_STAT_AREA] > 5000 and float(tiefe[teil].max()) < 60:
            weg = cv2.dilate(teil.astype(np.uint8), np.ones((15, 15), np.uint8)) > 0
            m[weg & (hsv[..., 1] < 60) & (hsv[..., 2] > 120) & (tiefe < 60)] = 0
    kern = (m > 0.5).astype(np.uint8)                                   # nur was am Körper hängt
    k, lab, st, _ = cv2.connectedComponentsWithStats(kern, connectivity=8)
    if k > 2:
        gross = 1 + int(np.argmax(st[1:, cv2.CC_STAT_AREA]))
        m = m * cv2.dilate((lab == gross).astype(np.uint8), np.ones((25, 25), np.uint8))
    innen = loecher_zu((m > 0.5).astype(np.uint8))                     # Löcher schließen
    m = np.maximum(m, cv2.erode(innen, np.ones((5, 5), np.uint8)).astype(np.float32))
    return cv2.GaussianBlur(m, (0, 0), 1.2)


def rund(w, h, r):
    m = Image.new("L", (w * 2, h * 2), 0)
    ImageDraw.Draw(m).rounded_rectangle((0, 0, w * 2 - 1, h * 2 - 1), r * 2, fill=255)
    return np.asarray(m.resize((w, h), Image.LANCZOS), np.float32) / 255


class Schreiber:
    def __init__(self, ziel):
        Path(ziel).parent.mkdir(parents=True, exist_ok=True)
        self.p = subprocess.Popen([FF, "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgba", "-s", f"{W}x{H}", "-r", "30000/1001",
                                   "-i", "-", "-c:v", "prores_ks", "-profile:v", "4444", "-pix_fmt", "yuva444p10le", "-vendor", "apl0",
                                   str(ziel)], stdin=subprocess.PIPE)

    def bild(self, rgb, alpha):
        a = np.clip(alpha, 0, 1)
        self.p.stdin.write(np.dstack([np.clip(rgb, 0, 255), a * 255]).astype(np.uint8).tobytes())

    def zu(self):
        self.p.stdin.close(); self.p.wait()


def grund_dunkel():
    y = np.linspace(0, 1, H, dtype=np.float32)[:, None]
    x = np.linspace(-1, 1, W, dtype=np.float32)[None, :]
    v = 1 - 0.35 * (x ** 2 + (y * 2 - 0.7) ** 2) / 2
    g = np.dstack([18 * v, 19 * v, 23 * v])
    return g + (np.random.default_rng(1).random((H, W, 1), dtype=np.float32) - 0.5) * 1.2     # gegen Streifen im Verlauf


def fenster_szene(ziel, mat_pfad, mat_wh, ab, crop, n, modus="insert", breite=1000, oben=None, push=1.045, radius=30,
                  unscharf=(), aus_unten=None, matten=None, stueck=None, rand=None, vorschau=None, filter=None, sofort=False, links=None):
    """crop = (x0, y0, x1, y1) als Anteil des Quellbilds. matten: Liste von Sprecher-Masken je Frame (nur hinter).
    stueck: weitere (ab, n_frames)-Stücke, falls die Aufnahme springen soll. aus_unten: (y_start, y_ende) weich ausblenden."""
    sw, sh = mat_wh
    cx0, cy0, cx1, cy1 = [int(round(v)) for v in (crop[0] * sw, crop[1] * sh, crop[2] * sw, crop[3] * sh)]
    cw, ch = (cx1 - cx0) // 2 * 2, (cy1 - cy0) // 2 * 2
    fw = breite
    fh = int(round(fw * ch / cw / 2)) * 2
    if modus == "voll":                     # Hochformat-Aufnahme bildfüllend (Handy)
        fw, fh, oben, radius = W, H, 0, 0
    x0 = (W - fw) // 2 if links is None else links
    y0 = oben if oben is not None else max(150, ANKER - fh // 2)
    vf = f"crop={cw}:{ch}:{cx0}:{cy0},scale={fw}:{fh}:flags=lanczos"
    teile = [(ab, n)] if not stueck else stueck
    bilder = (b for a, k in teile for b in lies(mat_pfad, a, k, vf, fw, fh))
    maske = rund(fw, fh, radius)
    grund = grund_dunkel() if modus == "insert" else None
    sch = Schreiber(ziel) if ziel else None
    erg = None
    for i, src in enumerate(bilder):
        if i >= n:
            break
        src = src.astype(np.float32)
        if filter:
            src = filter(src)
        for (bx0, by0, bx1, by1, staerke) in unscharf:                       # Anteile des Ausschnitts
            xa, ya, xb, yb = int(bx0 * fw), int(by0 * fh), int(bx1 * fw), int(by1 * fh)
            src[ya:yb, xa:xb] = cv2.GaussianBlur(src[ya:yb, xa:xb], (0, 0), staerke)
        z = 1 + (push - 1) * i / max(1, n - 1)                               # langsam aufs Fenster zu
        ein = 1.0 if modus == "voll" or sofort else aus(i / 7.0)                                                   # 7 Frames herein: hoch, größer, sichtbar
        raus = min(1.0, (n - 1 - i) / 5.0) if modus == "hinter" else min(1.0, (n - i) / 4.0)
        sk = (0.965 + 0.035 * ein)
        dy = 34 * (1 - ein)
        Mz = np.float32([[z, 0, fw / 2 * (1 - z)], [0, z, fh / 2 * (1 - z)]])
        inhalt = cv2.warpAffine(src, Mz, (fw, fh), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
        Ms = np.float32([[sk, 0, x0 + fw / 2 * (1 - sk)], [0, sk, y0 + dy + fh / 2 * (1 - sk)]])
        lage = cv2.warpAffine(inhalt, Ms, (W, H), flags=cv2.INTER_LINEAR)
        am = cv2.warpAffine(maske, Ms, (W, H), flags=cv2.INTER_LINEAR)
        if rand:                                                             # feine helle Kante, damit dunkle Screens nicht absaufen
            innen = cv2.erode(am, np.ones((3, 3), np.uint8))
            kante = np.clip(am - innen, 0, 1)[..., None]
            lage = lage * (1 - kante * rand) + 255 * kante * rand
        schatten = cv2.GaussianBlur(np.roll(am, 18, axis=0), (0, 0), 26) * 0.45
        if aus_unten:
            ya, yb = aus_unten
            verlauf = np.clip((yb - np.arange(H, dtype=np.float32)) / max(1, yb - ya), 0, 1)[:, None]
            verlauf = verlauf * verlauf * (3 - 2 * verlauf)
            am = am * verlauf; schatten = schatten * verlauf
        if modus == "voll":
            rgb, alpha = lage, np.full((H, W), min(1.0, (i + 1) / 3.0) * min(1.0, (n - i) / 3.0), np.float32)
        elif modus == "insert":
            g = grund * (1 - schatten[..., None] * 0.9)
            rgb = g * (1 - am[..., None]) + lage * am[..., None]
            alpha = np.full((H, W), min(1.0, (i + 1) / 4.0) * raus, np.float32)      # 4 Frames über die A-Roll blenden
        else:
            a_ges = am + schatten * (1 - am)
            rgb = lage * (am / np.maximum(a_ges, 1e-4))[..., None]          # Schatten = schwarz
            alpha = a_ges * ein * raus
            if matten is not None:
                alpha = alpha * (1 - matten[min(i, len(matten) - 1)])
        if sch:
            sch.bild(rgb, alpha)
        if vorschau is not None and i == vorschau:
            erg = (rgb.copy(), alpha.copy())
    if sch:
        sch.zu()
    return dict(fenster=(x0, y0, fw, fh)), erg


def betraege_unscharf(rgb):
    """Cases-Seite: Zeilen mit Euro-Beträgen (große blaue Ziffern rechts, graue links daneben) unkenntlich machen.
    Erkennung über die blaue Schrift: mehrere Zeichen mittlerer Höhe in einer Zeile."""
    h, w = rgb.shape[:2]
    r, g, b = rgb[..., 0], rgb[..., 1], rgb[..., 2]
    blau = ((b > 170) & (r < 110) & (b - r > 90) & (g < 190)).astype(np.uint8)
    n, lab, st, _ = cv2.connectedComponentsWithStats(blau, connectivity=8)
    k = w / 1000.0
    zeichen = [s for s in st[1:] if 12 * k <= s[3] <= 34 * k and s[2] <= 30 * k and s[4] >= 20 * k * k]
    zeilen = {}
    for x, y, bw, bh, _ in zeichen:
        zeilen.setdefault(int((y + bh / 2) // (14 * k)), []).append((x, y, bw, bh))
    out = rgb.copy()
    for z in zeilen.values():
        if len(z) < 3:
            continue
        x0, x1 = min(q[0] for q in z), max(q[0] + q[2] for q in z)
        y0, y1 = min(q[1] for q in z), max(q[1] + q[3] for q in z)
        if x1 - x0 < 60 * k or x1 - x0 > 260 * k:
            continue
        xa, xb = max(0, int(x0 - 300 * k)), min(w, int(x1 + 45 * k))
        ya, yb = max(0, int(y0 - 10 * k)), min(h, int(y1 + 26 * k))
        out[ya:yb, xa:xb] = cv2.GaussianBlur(out[ya:yb, xa:xb], (0, 0), 9 * k)
    return out


def ebene_hinter(ziel, bilder, matten=None):
    """Freie Ebene (z. B. Schrift ohne Kasten) hinter dem Sprecher: bilder liefert je Frame (rgb, alpha) in 1080x1920."""
    sch = Schreiber(ziel)
    for i, (rgb, alpha) in enumerate(bilder):
        if matten is not None:
            alpha = alpha * (1 - matten[min(i, len(matten) - 1)])
        sch.bild(rgb, alpha)
    sch.zu()


def matten_ausreisser(matten, grenze=0.06, runden=3):
    """Einzelne Frames, in denen die Maske gegenüber BEIDEN Nachbarn springt (Ausläufer für ein Frame, Arm kurz weg), durch das Mittel
    der Nachbarn ersetzen. Die Nachbarn müssen sich untereinander ähnlich sein, sonst ist es echte Bewegung."""
    ms = list(matten)
    ersetzt = 0
    for _ in range(runden):
        fl = [float((m > 0.5).sum()) for m in ms]
        neu = 0
        for i in range(1, len(ms) - 1):
            a, b, c = fl[i - 1], fl[i], fl[i + 1]
            unterschied = float(np.abs(ms[i - 1] - ms[i + 1]).mean()) * ms[i].size / max(a, 1)
            if abs(b - a) / max(a, 1) > grenze and abs(b - c) / max(c, 1) > grenze and abs(a - c) / max(a, 1) < grenze and unterschied < 0.12:
                ms[i] = (ms[i - 1] + ms[i + 1]) / 2
                fl[i] = float((ms[i] > 0.5).sum())
                neu += 1
        ersetzt += neu
        if not neu:
            break
    # Was in keinem Nachbar-Frame in der Nähe (45 px) zur Person gehört, gehört auch in diesem Frame nicht dazu (Streifen für ein Frame).
    kern = np.ones((91, 91), np.uint8)
    weit = [cv2.dilate((m > 0.4).astype(np.uint8), kern).astype(np.float32) for m in ms]
    aus = []
    for i, m in enumerate(ms):
        nb = [weit[j] for j in (i - 1, i + 1) if 0 <= j < len(ms)]
        erlaubt = np.maximum.reduce(nb) if nb else 1.0
        g = np.minimum(m, erlaubt)
        if float((m - g).sum()) > 2000:
            ersetzt += 1
            g = cv2.GaussianBlur(g, (0, 0), 1.2)
        aus.append(g)
    return aus, ersetzt
