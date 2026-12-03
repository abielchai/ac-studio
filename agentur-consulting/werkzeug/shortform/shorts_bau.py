"""Baut aus drei Stellen von YouTube 01 je zwei Hochkant-Fassungen (1080x1920):
  B = "gecroppt": Stelle am Stück, Ausschnitt folgt dem Sprecher, Ton wie im Video.
  A = "umgebaut": Hook nach vorn, gestrafft, Captions, Grafik neu für Hochkant, Stimme + Musikbett.
Quelle: Export\\Shorts\\roh\\roh_*.mov (4K aus Resolve, shorts_render.py) und gesicht_*.json (gesicht.py).
Aufruf: python shorts_bau.py [ki|pool|mio] [A|B]
"""
import json, os, subprocess, sys
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont, ImageFilter

P = r"D:\Agentur Consulting\03. YouTube\01 - 26 Agenturen geholfen"
AD, ROH = P + r"\Arbeitsdateien", P + r"\Export\Shorts\roh"
ZIEL = r"C:\Users\<nutzer>\Documents\Agentur Consulting\YouTube\01 - Shorts"
FONTS = P + r"\HyperFrames\assets\fonts"
STIMME = P + r"\HyperFrames\assets\stimme.wav"
MUSIK = P + r"\Export\Resolve\Ton v5\Musik (Pegel eingerechnet).wav"
F = 30000 / 1001
W, H, SW, SH = 1080, 1920, 3414, 1920
ROH0 = {"ki": 14206, "pool": 8362, "mio": 29281, "zitat": 16738}          # erstes Timeline-Bild je Rohdatei
BROLL = {"pool": [(8502, 8657, 0.40), (9393, 9467, 0.60), (10196, 10258, 0.50)],  # Bild von, bis, Ausschnittmitte
         "mio": [(29443, 29504, 0.41), (30447, 30524, 0.70)], "ki": [], "zitat": []}
BLAU, WEISS, GRAU = (77, 148, 255), (255, 255, 255), (170, 176, 186)
WORTE = json.load(open(AD + r"\plan.json", encoding="utf-8"))["worte"]


def font(kursiv, size):
    f = ImageFont.truetype(FONTS + ("\\Newsreader-Italic_opsz-wght.ttf" if kursiv else "\\InterTight_wght.ttf"), size)
    ax = [a["name"] if isinstance(a["name"], str) else a["name"].decode() for a in f.get_variation_axes()]
    f.set_variation_by_axes([{"Weight": 500 if kursiv else 600, "Optical Size": 40}.get(n, 40) for n in ax])
    return f


_fc = {}
def fnt(kursiv, size):
    if (kursiv, size) not in _fc: _fc[(kursiv, size)] = font(kursiv, size)
    return _fc[(kursiv, size)]


def ease(x):
    x = min(1.0, max(0.0, x)); return 1 - (1 - x) ** 3


# ---------- Stellen ----------
# seg: (Rohdatei, erstes Wort ab, letztes Wort ab, Zoom); Wortzeiten in Videosekunden (plan.json)
TITEL2 = {"ki": ["Was hat dir KI wirklich", "an Umsatz gebracht?"], "mio": ["1 Million ist nicht stressiger", "als 100.000."], "pool": ["Bewerberpool und Anfragenpool"]}
V = {
 "ki": dict(titel="KI ist eine Ausrede", freeze=None,
   B=[("ki", 476.95, 524.61, 1.0)],
   A=[("ki", 481.17, 491.81, 1.0), ("ki", 476.95, 480.65, 1.1), ("ki", 492.49, 499.25, 1.0), ("ki", 508.15, 510.41, 1.1),
      ("ki", 511.93, 524.61, 1.0), ("zitat", 559.52, 562.68, 1.1)],
   blau={"nichts", "shiny", "object", "hörer", "ausrede"}, ohne_captions=[5]),
 "pool": dict(titel="Bewerberpool und Anfragenpool", freeze=None,
   B=[("pool", 280.37, 347.64, 1.0)],
   A=[("pool", 280.37, 290.23, 1.0), ("pool", 298.96, 300.46, 1.1), ("pool", 301.62, 307.99, 1.0), ("pool", 308.58, 320.46, 1.1),
      ("pool", 324.74, 327.40, 1.0), ("pool", 331.88, 333.56, 1.1), ("pool", 338.26, 341.00, 1.0)],
   blau={"million", "bewerberpool", "anfragenpool", "glauben", "siehst"}, ohne_captions=[]),
 "mio": dict(titel="Eine Million ist nicht stressiger", freeze=1018.38,
   B=[("mio", 978.88, 1018.32, 1.0)],
   A=[("mio", 998.58, 1003.32, 1.0), ("mio", 1004.24, 1011.36, 1.1), ("mio", 978.88, 984.54, 1.0), ("mio", 985.20, 989.68, 1.1),
      ("mio", 1011.70, 1013.96, 1.0), ("mio", 1015.96, 1018.32, 1.0)],
   blau={"stressiger", "null", "prozent", "bullshit", "reißen"}, ohne_captions=[]),
}


def grenzen(a, b, letzter):
    """Schnittpunkte um die Worte: kurz vor dem ersten, kurz nach dem letzten, nie in ein Nachbarwort."""
    i = min(range(len(WORTE)), key=lambda k: abs(WORTE[k]["start"] - a)); j = min(range(len(WORTE)), key=lambda k: abs(WORTE[k]["start"] - b))
    t0 = max(WORTE[i]["start"] - 0.08, (WORTE[i - 1]["end"] + WORTE[i]["start"]) / 2)
    nach = 0.38 if letzter else 0.14
    t1 = min(WORTE[j]["end"] + nach, max(WORTE[j]["end"] + 0.02, WORTE[j + 1]["start"] - 0.03))
    return t0, t1, i, j


def spur(roh):
    """Ausschnittmitte (Anteil der Bildbreite) je Quellbild: folgt der Sprecherposition, steht in ruhigen Phasen still."""
    R = json.load(open(os.path.join(ROH, "gesicht_%s.json" % roh)))
    x = np.array([r[0] if r[0] and 0.25 < r[1] < 0.5 and 0.09 < r[2] < 0.17 else np.nan for r in R], float)
    n = len(x); idx = np.arange(n); ok = ~np.isnan(x)
    x = np.interp(idx, idx[ok], x[ok])
    x = np.array([np.median(x[max(0, k - 4):k + 5]) for k in range(n)])
    z = np.where(np.abs(x - 0.505) < 0.045, 0, np.where(np.abs(x - 0.725) < 0.05, 1, 2))
    k = 0
    while k < n:                                   # ruhige Phase: ein fester Wert (Median der Phase)
        m = k
        while m < n and z[m] == z[k]: m += 1
        if z[k] != 2: x[k:m] = np.median(x[k:m])
        k = m
    x = np.convolve(np.pad(x, 4, mode="edge"), np.ones(9) / 9, "valid")
    voll = np.interp(np.arange(n * 3) / 3.0, idx, x)
    for a, b, c in BROLL[roh]:
        voll[max(0, a - ROH0[roh]):max(0, b - ROH0[roh])] = c
    return voll


# ---------- Text ----------
def zeile(d, x, y, runs, size, alpha=1.0, anker="l"):
    """runs: [(text, kursiv, farbe)]; zeichnet eine Zeile, gibt Breite zurück."""
    br = sum(d.textlength(t, font=fnt(k, int(size * (1.06 if k else 1)))) for t, k, _ in runs)
    if anker == "m": x -= br / 2
    for t, k, c in runs:
        f = fnt(k, int(size * (1.06 if k else 1)))
        d.text((x, y), t, font=f, fill=c + (int(255 * alpha),), anchor="ls")
        x += d.textlength(t, font=f)
    return br


def captions(seq, blau, ohne):
    """Kurze einzeilige Blöcke aus den Worten der Fassung. seq: [(wort, t_aus, seg_nr)]"""
    B, akt = [], []
    def zu():
        if akt: B.append(list(akt)); akt.clear()
    for n, (w, t, s) in enumerate(seq):
        if s in ohne: zu(); continue
        roh = w["text"].replace("„", "").replace("“", "").replace('"', "").replace("--", "")
        ende = roh[-1:] in ".,?!:"
        txt = roh.rstrip(".,:") if ende else roh
        if akt and (akt[-1]["seg"] != s or t - akt[-1]["t"] > 0.9 or sum(len(a["txt"]) + 1 for a in akt) + len(txt) > 20 or len(akt) >= 4): zu()
        akt.append(dict(txt=txt, t=t, seg=s, blau=txt.lower().strip("?!.") in blau, ende_t=t + (w["end"] - w["start"])))
        if ende: zu()
    zu()
    for k, b in enumerate(B):
        b[0]["bis"] = min(B[k + 1][0]["t"] - 0.06 if k + 1 < len(B) else 1e9, b[-1]["ende_t"] + 0.7)
    return B


CAP_Y = 1118
def male_caption(bild, b, t):
    d = ImageDraw.Draw(bild); size = 74
    def breite(sz):
        return sum(d.textlength(a["txt"], font=fnt(a["blau"], int(sz * (1.08 if a["blau"] else 1)))) for a in b) + (len(b) - 1) * sz * 0.26
    while breite(size) > 900: size -= 4
    x = W / 2 - breite(size) / 2
    sch = Image.new("RGBA", bild.size, (0, 0, 0, 0)); ds = ImageDraw.Draw(sch); pos = []
    for a in b:
        f = fnt(a["blau"], int(size * (1.08 if a["blau"] else 1))); al = ease((t - a["t"] + 0.04) / 0.16)
        pos.append((x, f, al, a)); x += d.textlength(a["txt"], font=f) + size * 0.26
    for x, f, al, a in pos:
        if al > 0: ds.text((x, CAP_Y + 14 * (1 - al) + 3), a["txt"], font=f, fill=(0, 0, 0, int(215 * al)), anchor="ls")
    kiste = (0, CAP_Y - 130, W, CAP_Y + 70)
    weich = sch.crop(kiste).filter(ImageFilter.GaussianBlur(9)); bild.alpha_composite(weich, (0, kiste[1])); bild.alpha_composite(weich, (0, kiste[1]))
    for x, f, al, a in pos:
        if al > 0: d.text((x, CAP_Y + 14 * (1 - al)), a["txt"], font=f, fill=(BLAU if a["blau"] else WEISS) + (int(255 * al),), anchor="ls")


# ---------- Karten (Grafik neu für Hochkant) ----------
KX, KB, KY = 80, 920, 1196
def karte_ki1(d, y, a):
    zeile(d, KX + 44, y + 78, [("Deine letzten", 0, WEISS)], 50, a(482.6))
    zeile(d, KX + 44, y + 138, [("6 Monate", 1, BLAU), (" KI-Projekte", 0, WEISS)], 50, a(483.1))
    bw = (KB - 88 - 50) / 6
    for i in range(6):
        al = a(484.3 + i * 0.5); x = KX + 44 + i * (bw + 10)
        d.rounded_rectangle((x, y + 172, x + bw, y + 262), 12, fill=(255, 255, 255, int(20 * al)), outline=(255, 255, 255, int(46 * al)))
        zeile(d, x + 12, y + 206, [("Monat %d" % (i + 1), 0, WEISS)], 23, al)
        zeile(d, x + 12, y + 232, [("Automation", 0, GRAU)], 17, al); zeile(d, x + 12, y + 252, [("gebaut", 0, GRAU)], 17, al)
    zeile(d, KX + 44, y + 332, [("Mehr Umsatz dadurch:", 0, GRAU)], 34, a(489.2))
    zeile(d, KX + 44 + 390, y + 336, [("Nichts.", 0, WEISS)], 58, a(491.75))


def reihen(d, y, a, kopf, R, haken=False):
    for k, (runs, t) in enumerate(kopf): zeile(d, KX + 44, y + 78 + k * 60, runs, 50, a(t))
    y0 = y + 78 + len(kopf) * 60 + 6
    for k, (txt, t) in enumerate(R):
        al = a(t); yy = y0 + k * 64
        d.line((KX + 44, yy - 44, KX + KB - 44, yy - 44), fill=(255, 255, 255, int(38 * al)), width=1)
        if haken:
            d.ellipse((KX + 44, yy - 26, KX + 70, yy), fill=BLAU + (int(255 * al),))
            d.line((KX + 51, yy - 13, KX + 56, yy - 8, KX + 64, yy - 18), fill=(255, 255, 255, int(255 * al)), width=3)
        zeile(d, KX + 44 + (40 if haken else 0), yy, [(txt, 0, (232, 235, 240))], 36, al)


def karte_ki2(d, y, a):
    reihen(d, y, a, [([("Was wirklich", 0, WEISS)], 492.6), ([("Umsatz", 1, BLAU), (" bringt", 0, WEISS)], 492.9)],
           [("Bestandskunden anrufen", 494.6), ("Neukunden anrufen", 496.9), ("Upsells verkaufen", 498.9)])


def karte_zitat(d, y, a):
    for k, (txt, t) in enumerate([("“The magic you are looking for", 559.5), ("is in the work", 561.3), ("you want to avoid.”", 562.1)]):
        zeile(d, W / 2, y + 96 + k * 72, [(txt, 1, WEISS if k == 0 else BLAU)], 56, a(t), "m")


def karte_pool1(d, y, a):
    zeile(d, KX + 44, y + 78, [("Bewerberpool,", 0, WEISS)], 50, a(299.0)); zeile(d, KX + 44, y + 138, [("Anfragenpool", 1, BLAU)], 50, a(300.2))
    rng = np.random.RandomState(4)
    for r in range(3):
        for c in range(16):
            al = a(302.9 + (c + r * 3) * 0.07); x = KX + 44 + c * 52; yy = y + 176 + r * 46
            d.ellipse((x, yy, x + 34, yy + 34), fill=(BLAU if rng.rand() < 0.6 else (95, 100, 110)) + (int(255 * al),))
    zeile(d, KX + 44, y + 356, [("Die Bewerber oder Anfragen, die dein", 0, (232, 235, 240))], 34, a(303.9))
    zeile(d, KX + 44, y + 400, [("Kunde will, hast du schon.", 0, (232, 235, 240))], 34, a(303.9))


def karte_pool2(d, y, a):
    reihen(d, y, a, [([("„Du musst mir", 0, WEISS)], 316.1), ([("nicht ", 0, WEISS), ("glauben", 1, BLAU), (".“", 0, WEISS)], 316.5)],
           [("Passende Bewerber: schon da", 319.5), ("Unternehmen mit Bedarf: schon da", 325.3), ("Kauf = Zugriff auf die Datenbank", 332.7)], True)


def karte_mio(d, y, a):
    zeile(d, KX + 44, y + 78, [("Dieselben ", 0, WEISS), ("Gefühle", 1, BLAU)], 50, a(1000.2))
    for k, (txt, t) in enumerate([("1 Million im Jahr", 1000.6), ("100.000 im Jahr", 1002.4)]):
        al = a(t); yy = y + 150 + k * 62
        zeile(d, KX + 44, yy, [(txt, 0, (232, 235, 240))], 32, al)
        d.rounded_rectangle((KX + 330, yy - 22, KX + 330 + int(546 * ease(al)), yy - 8), 7, fill=BLAU + (int(255 * al),))
    al = a(1006.9)
    for txt, x in (("−10", KX + 330), ("0", KX + 603), ("+10", KX + 876)): zeile(d, x, y + 250, [(txt, 0, GRAU)], 22, al, "m")
    zeile(d, KX + 44, y + 322, [("0 % Unterschied im Gefühl", 0, WEISS)], 46, a(1004.4))


KARTEN = {"ki": [(karte_ki1, 482.5, 492.2, 372), (karte_ki2, 492.55, 510.9, 372), (karte_zitat, 559.45, 563.3, 290)],
          "pool": [(karte_pool1, 298.95, 308.45, 440), (karte_pool2, 316.0, 338.1, 372)],
          "mio": [(karte_mio, 1000.1, 1011.55, 372)]}


def glas(frame, y, h, al):
    """Weichgezeichnete dunkle Fläche mit runden Ecken unter der Karte."""
    reg = frame[y:y + h, KX:KX + KB].astype(np.float32)
    w = cv2.GaussianBlur(reg, (0, 0), 22) * 0.36 + np.array([10, 12, 16], np.float32) * 0.64
    m = Image.new("L", (KB, h), 0); ImageDraw.Draw(m).rounded_rectangle((0, 0, KB - 1, h - 1), 38, fill=255)
    m = (np.asarray(m, np.float32) / 255 * al)[..., None]
    frame[y:y + h, KX:KX + KB] = (reg * (1 - m) + w * m).astype(np.uint8)


# ---------- Bau ----------
def baue(name, art):
    v = V[name]; segs = []; t_aus = 0.0; sk = "B" if art in ("B", "V2") else "A"
    for n, (roh, a, b, zoom) in enumerate(v[sk]):
        t0, t1, i, j = grenzen(a, b, n == len(v[sk]) - 1)
        nb = round((t1 - t0) * F); segs.append(dict(roh=roh, t0=t0, t1=t0 + nb / F, n=nb, zoom=zoom, aus=t_aus, i=i, j=j, nr=n)); t_aus += nb / F
    gesamt = sum(s["n"] for s in segs)
    print(name, art, "%.1f s" % t_aus, [(s["roh"], round(s["t0"], 2), round(s["t1"], 2)) for s in segs])

    def nach_aus(t):                                # Quellzeit -> Zeit in der Fassung
        for s in segs:
            if s["t0"] <= t < s["t1"]: return s["aus"] + t - s["t0"]
        sp = [s for s in segs if s["t0"] >= t]
        return min(sp, key=lambda s: s["t0"])["aus"] if sp else t_aus

    seq = [(WORTE[k], s["aus"] + WORTE[k]["start"] - s["t0"], s["nr"]) for s in segs for k in range(s["i"], s["j"] + 1)]
    caps = captions(seq, v["blau"], v["ohne_captions"]) if art == "A" else []
    karten = [(f, nach_aus(a), nach_aus(b), h) for f, a, b, h in KARTEN[name]] if art == "A" else []
    spuren = {r: spur(r) for r in {s["roh"] for s in segs}}

    # Ton
    os.makedirs(ZIEL, exist_ok=True)
    ton = os.path.join(ROH, "ton_%s_%s.wav" % (name, art)); teile = []; fc = ""
    if sk == "A":
        for k, s in enumerate(segs):
            fc += "[0:a]atrim=%.4f:%.4f,asetpts=PTS-STARTPTS,afade=t=in:d=0.012,afade=t=out:st=%.4f:d=0.02[s%d];" % (s["t0"], s["t1"], s["n"] / F - 0.02, k)
        fc += "".join("[s%d]" % k for k in range(len(segs))) + "concat=n=%d:v=0:a=1[st];" % len(segs)
        fc += "[1:a]atrim=%.3f:%.3f,asetpts=PTS-STARTPTS,volume=-2dB,afade=t=in:d=0.3,afade=t=out:st=%.3f:d=0.6[mu];[st][mu]amix=inputs=2:normalize=0,loudnorm=I=-14:TP=-1.5:LRA=11[a]" % (segs[0]["t0"], segs[0]["t0"] + t_aus, t_aus - 0.6)
        ein = ["-i", STIMME, "-i", MUSIK]
    else:
        s = segs[0]; off = s["t0"] - ROH0[s["roh"]] / F
        fc = "[0:a]atrim=%.4f:%.4f,asetpts=PTS-STARTPTS,afade=t=in:d=0.03,afade=t=out:st=%.3f:d=0.18,loudnorm=I=-14:TP=-1.5:LRA=11[a]" % (off, off + t_aus, t_aus - 0.18)
        ein = ["-i", os.path.join(ROH, "roh_%s.mov" % s["roh"])]
    subprocess.run(["ffmpeg", "-v", "error", "-y"] + ein + ["-filter_complex", fc, "-map", "[a]", "-ar", "48000", ton], check=True)

    ziel = os.path.join(ROH, "%s_v1_basis.mp4" % name) if art == "V1" else os.path.join(ZIEL, "%s_%s.mp4" % (name, "2" if art == "V2" else art))
    if art == "V1":
        json.dump(dict(dauer=t_aus, worte=[dict(text=w["text"], t=t, ende=t + w["end"] - w["start"], seg=sn, quelle=w["start"]) for w, t, sn in seq]),
                  open(os.path.join(ROH, "%s_v1.json" % name), "w", encoding="utf-8"), ensure_ascii=False)
    titel = None
    if art == "V2":
        titel = Image.new("RGBA", (W, H), (0, 0, 0, 0)); sch = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        for k, z_ in enumerate(TITEL2[name]):
            zeile(ImageDraw.Draw(sch), W / 2, 1243 + k * 76, [(z_, 0, (0, 0, 0))], 60, 0.9, "m")
        sch = sch.filter(ImageFilter.GaussianBlur(10)); titel.alpha_composite(sch); titel.alpha_composite(sch)
        for k, z_ in enumerate(TITEL2[name]):
            zeile(ImageDraw.Draw(titel), W / 2, 1240 + k * 76, [(z_, 0, WEISS)], 60, 1.0, "m")
        titel = np.asarray(titel, np.float32)
    aus = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "%dx%d" % (W, H), "-r", "30000/1001", "-i", "-", "-i", ton,
                            "-c:v", "libx264", "-crf", "17", "-preset", "medium", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "256k", "-movflags", "+faststart", "-shortest", ziel], stdin=subprocess.PIPE)
    nr = 0
    for s in segs:
        f0 = round(s["t0"] * F) - ROH0[s["roh"]]
        ein = subprocess.Popen(["ffmpeg", "-v", "error", "-ss", "%.5f" % (f0 / F), "-i", os.path.join(ROH, "roh_%s.mov" % s["roh"]), "-frames:v", str(s["n"]),
                                "-vf", "scale=%d:%d:flags=bicubic" % (SW, SH), "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE)
        sp = spuren[s["roh"]]; letztes = None
        for k in range(s["n"]):
            roh = ein.stdout.read(SW * SH * 3)
            if len(roh) < SW * SH * 3: roh = None
            q = f0 + k; tq = (q + ROH0[s["roh"]]) / F
            if roh is not None and not (v["freeze"] and tq > v["freeze"] and letztes is not None):
                bild = np.frombuffer(roh, np.uint8).reshape(SH, SW, 3)
                inb = any(a <= q + ROH0[s["roh"]] < b for a, b, _ in BROLL[s["roh"]])
                z = 1.0 if inb else s["zoom"] * (1 + (0.035 * k / s["n"] if art == "V1" else 0))
                cx = min(max(sp[min(q, len(sp) - 1)] * SW, W / 2 / z), SW - W / 2 / z); ay = 0.37 * SH
                M = np.float32([[z, 0, W / 2 - z * cx], [0, z, ay - z * ay]])
                letztes = cv2.warpAffine(bild, M, (W, H), flags=cv2.INTER_CUBIC)
            fr = letztes.copy(); t = nr / F
            if art == "A":
                lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay); etwas = False
                for fn, ka, kb, kh in karten:
                    if ka - 0.05 <= t < kb + 0.3:
                        al = ease((t - ka) / 0.4) * (1 - ease((t - kb) / 0.28)); y = KY + int(22 * (1 - ease((t - ka) / 0.5)))
                        if al > 0.01:
                            glas(fr, y, kh, al)
                            eb = Image.new("RGBA", (W, H), (0, 0, 0, 0))
                            fn(ImageDraw.Draw(eb), y, lambda tq_, al=al: al * ease((t - nach_aus(tq_)) / 0.35))
                            lay.alpha_composite(eb); etwas = True
                for b in caps:
                    if b[0]["t"] - 0.05 <= t < b[0]["bis"]: male_caption(lay, b, t); etwas = True
                if etwas:
                    L = np.asarray(lay, np.float32); al = L[..., 3:4] / 255
                    fr = (fr * (1 - al) + L[..., :3] * al).astype(np.uint8)
            if titel is not None:
                al = titel[..., 3:4] / 255 * ease((t - 0.15) / 0.5)
                fr = (fr * (1 - al) + titel[..., :3] * al).astype(np.uint8)
            aus.stdin.write(fr.tobytes()); nr += 1
        ein.stdout.close(); ein.wait()
    aus.stdin.close(); aus.wait()
    print("  ->", ziel, nr, "Bilder (Soll %d)" % gesamt)
    return dict(datei=os.path.basename(ziel), dauer=round(t_aus, 1), segs=[(s["roh"], round(s["t0"], 2), round(s["t1"], 2)) for s in segs])


if __name__ == "__main__":
    namen = [sys.argv[1]] if len(sys.argv) > 1 else list(V); arten = [sys.argv[2]] if len(sys.argv) > 2 else ["B", "A"]
    for n in namen:
        for a in arten: baue(n, a)
