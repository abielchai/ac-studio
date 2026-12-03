"""Reels aus YouTube 01 (30.11.2026, Mac): Hochkant 1080x1920, Hook vorn, gestrafft, einzeilige weiße Untertitel,
keine Karten, keine Titelzeile. Stimme + leises Musikbett, -14 LUFS. Abgeleitet aus shorts_bau.py (PC, 25.11.).
Quelle: 4K-Ausschnitte roh_*.mov aus Resolve (Timeline v9) und gesicht_*.json (gesicht.py).
Aufruf: python reels_bau.py [name ...]      (ohne Namen: alle, deren Rohdatei da ist)
"""
import json, os, subprocess, sys
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont, ImageFilter

AD = os.path.dirname(os.path.abspath(__file__))
P = next(p for p in ("/Volumes/My Passport/Agentur Consulting/03. YouTube/01 - 26 Agenturen geholfen",
                     "/Volumes/X10 PRO/Agentur Consulting/03. YouTube/01 - 26 Agenturen geholfen")
         if os.path.exists(p + "/HyperFrames/assets/stimme.wav"))
ZIEL = os.path.expanduser("~/Agentur Consulting/YouTube/01 - Reels")
ARBEIT = ZIEL + "/arbeit"                       # Ton-Zwischendateien, neue Rohdateien, Gesichtsspuren
ROHS = [ARBEIT, P + "/Export/Shorts/roh"]
FONTS = P + "/HyperFrames/assets/fonts"
STIMME = P + "/HyperFrames/assets/stimme.wav"
MUSIK = P + "/Export/Resolve/Ton v5/Musik (Pegel eingerechnet).wav"


def rohpfad(datei):
    for o in ROHS:
        if os.path.exists(os.path.join(o, datei)): return os.path.join(o, datei)
    return os.path.join(ARBEIT, datei)
F = 30000 / 1001
W, H, SW, SH = 1080, 1920, 3414, 1920
ROH0 = {"ki": 14206, "pool": 8362, "mio": 29281, "zitat": 16738}          # erstes Timeline-Bild je Rohdatei
BROLL = {"pool": [(8502, 8657, 0.40), (9393, 9467, 0.60), (10196, 10258, 0.50)],  # Bild von, bis, Ausschnittmitte
         "mio": [(29443, 29504, 0.41), (30447, 30524, 0.70)], "ki": [], "zitat": []}
BLAU, WEISS, GRAU = (77, 148, 255), (255, 255, 255), (170, 176, 186)
WORTE = json.load(open(AD + "/plan.json", encoding="utf-8"))["worte"]


def font(kursiv, size):
    f = ImageFont.truetype(FONTS + ("/Newsreader-Italic_opsz-wght.ttf" if kursiv else "/InterTight_wght.ttf"), size)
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
V = {
 "ki": dict(nr=1, titel="KI ist eine Ausrede", freeze=None,
   segs=[("ki", 481.17, 491.81, 1.0), ("ki", 476.95, 480.65, 1.1), ("ki", 492.49, 499.25, 1.0), ("ki", 508.15, 510.41, 1.1),
         ("ki", 511.93, 524.61, 1.0)]),                       # das Zitat am Ende gehört jetzt zu Reel 5
 "mio": dict(nr=2, titel="Eine Million ist nicht stressiger", freeze=1018.38,
   segs=[("mio", 998.58, 1003.32, 1.0), ("mio", 1004.24, 1011.36, 1.1), ("mio", 978.88, 984.54, 1.0), ("mio", 985.20, 989.68, 1.1),
         ("mio", 1011.70, 1013.96, 1.0), ("mio", 1015.96, 1018.32, 1.0)]),
 "emo": dict(nr=3, titel="Emotionen sind nicht dein Kompass", freeze=None,
   segs=[("emo", 857.53, 871.27, 1.0), ("emo", 883.69, 900.66, 1.1), ("emo", 901.74, 905.30, 1.0)]),
 "kaputt": dict(nr=5, titel="Lass Sachen kaputtgehen", freeze=None,
   segs=[("kaputt", 540.54, 545.56, 1.0), ("kaputt", 525.64, 539.52, 1.1), ("kaputt", 548.68, 555.78, 1.0),
         ("kaputt", 559.52, 562.68, 1.1), ("kaputt", 563.36, 568.98, 1.0)]),
 "markt": dict(nr=6, titel="Der Markt ist nicht das Problem", freeze=None,
   segs=[("markt", 648.66, 650.42, 1.0), ("markt", 654.02, 673.73, 1.1), ("markt", 682.90, 689.58, 1.0),
         ("markt", 697.41, 705.59, 1.1), ("markt", 740.01, 750.62, 1.0)]),
 "neid": dict(nr=8, titel="Neidisch sein oder lernen", freeze=None,
   segs=[("neid", 963.67, 977.91, 1.0), ("neid", 943.55, 957.27, 1.1), ("neid", 957.65, 961.09, 1.0)]),
 "mail": dict(nr=10, titel="Cold Mail schlägt Cold Calling", freeze=None,
   segs=[("mail", 1085.54, 1088.80, 1.0), ("mail", 1094.02, 1099.64, 1.1), ("mail", 1105.48, 1109.10, 1.0),
         ("mail", 1109.95, 1116.61, 1.1), ("mail", 1127.47, 1132.59, 1.0), ("mail", 1156.14, 1162.34, 1.1)]),
}
# Bereiche, die reels_render.py aus Resolve holt (Videosekunden, mit Fleisch)
STELLEN = {"emo": (856.5, 906.6), "kaputt": (524.6, 570.2), "markt": (647.6, 751.8), "neid": (942.5, 979.0), "mail": (1084.5, 1163.5)}
ROH0.update({n: round(a * F) for n, (a, b) in STELLEN.items()})
OHNE_BROLL = {32532}                             # in der Render-Kopie gelöscht: Reel 10 soll mit Sprecher anfangen, nicht mit einer B-Roll
LUT = ARBEIT + "/mac_nach_pc.cube"               # reels_farbe.py: ersetzt die auf dem Mac fehlende LUT WVFX 9, nur auf A-Roll-Bildern
if os.path.exists(ARBEIT + "/timeline_v9.json"):  # B-Roll-Clips (Spur 2) der Timeline v9: Bild von, bis
    _t = json.load(open(ARBEIT + "/timeline_v9.json"))["2"]
    for n, (a, b) in STELLEN.items():
        BROLL[n] = [(x["a"], x["b"], None) for x in _t if x["b"] > round(a * F) and x["a"] < round(b * F) and x["a"] not in OHNE_BROLL]


def grenzen(a, b, letzter):
    """Schnittpunkte um die Worte: kurz vor dem ersten, kurz nach dem letzten, nie in ein Nachbarwort."""
    i = min(range(len(WORTE)), key=lambda k: abs(WORTE[k]["start"] - a)); j = min(range(len(WORTE)), key=lambda k: abs(WORTE[k]["start"] - b))
    t0 = max(WORTE[i]["start"] - 0.08, (WORTE[i - 1]["end"] + WORTE[i]["start"]) / 2)
    nach = 0.38 if letzter else 0.14
    t1 = min(WORTE[j]["end"] + nach, max(WORTE[j]["end"] + 0.02, WORTE[j + 1]["start"] - 0.03))
    return t0, t1, i, j


def spur(roh):
    """Ausschnittmitte (Anteil der Bildbreite) je Quellbild: folgt der Sprecherposition, steht in ruhigen Phasen still."""
    R = json.load(open(rohpfad("gesicht_%s.json" % roh)))
    roh_x = [r[0] for r in R]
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
    for a, b, c in BROLL.get(roh, []):
        if c is None:
            g = [x for x in roh_x[max(0, (a - ROH0[roh]) // 3):max(0, (b - ROH0[roh]) // 3 + 1)] if x]
            c = float(np.median(g)) if len(g) >= 4 else 0.5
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


# Schreibweise im Untertitel: Zahlen als Ziffern, Verhörer des Transkripts
ERSATZ = {"Seven-Figure-Agenturen-Haber": "Seven-Figure-Agenturinhaber", "zweihundert": "200", "zwanzig": "20", "hunderttausend": "100.000",
          "Sind": "sind", "VSL": "VSL", "Mini": "Mini"}
ZAHL_VOR = {("zwei", "Termine"): "2", ("minus", "zehn"): None}


def captions(seq, blau, ohne):
    """Kurze einzeilige Blöcke aus den Worten der Fassung. seq: [(wort, t_aus, seg_nr)]"""
    B, akt = [], []
    def zu():
        if akt: B.append(list(akt)); akt.clear()
    for n, (w, t, s) in enumerate(seq):
        if s in ohne: zu(); continue
        roh = w["text"].replace("„", "").replace("“", "").replace('"', "").replace("--", "")
        kern = roh.rstrip(".,?!:"); nachher = seq[n + 1][0]["text"].rstrip(".,?!:") if n + 1 < len(seq) else ""
        if kern in ERSATZ: roh = ERSATZ[kern] + roh[len(kern):]
        elif ZAHL_VOR.get((kern, nachher)): roh = ZAHL_VOR[(kern, nachher)] + roh[len(kern):]
        if n == 0 or seq[n - 1][2] != s: roh = roh[:1].upper() + roh[1:]            # jedes Stück beginnt groß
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
CAP_Y_BROLL = 1500                              # in B-Rolls tiefer, damit die Zeile nicht auf Gesichtern liegt
def male_caption(bild, b, t, CAP_Y=CAP_Y):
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


# ---------- Bau ----------
def baue(name):
    v = V[name]; segs = []; t_aus = 0.0
    for n, (roh, a, b, zoom) in enumerate(v["segs"]):
        t0, t1, i, j = grenzen(a, b, n == len(v["segs"]) - 1)
        nb = round((t1 - t0) * F); segs.append(dict(roh=roh, t0=t0, t1=t0 + nb / F, n=nb, zoom=zoom, aus=t_aus, i=i, j=j, nr=n)); t_aus += nb / F
    gesamt = sum(s["n"] for s in segs)
    print(name, "%.1f s" % t_aus, [(s["roh"], round(s["t0"], 2), round(s["t1"], 2)) for s in segs])
    seq = [(WORTE[k], s["aus"] + WORTE[k]["start"] - s["t0"], s["nr"]) for s in segs for k in range(s["i"], s["j"] + 1)]
    caps = captions(seq, set(), [])
    spuren = {r: spur(r) for r in {s["roh"] for s in segs}}
    inbs = np.array([any(a <= round(s["t0"] * F) + k < b for a, b, _ in BROLL.get(s["roh"], [])) for s in segs for k in range(s["n"])])
    for b in caps:                                  # Höhe je Block: tief, sobald in seiner Zeit eine B-Roll im Bild ist
        k0, k1 = int(max(0, b[0]["t"] - 0.05) * F), int(min(b[0]["bis"], t_aus) * F) + 1
        b[0]["y"] = CAP_Y_BROLL if inbs[k0:k1].any() else CAP_Y

    # Ton: Stimme aus stimme.wav an den Schnitten, darunter das Musikbett des Videos
    os.makedirs(ARBEIT, exist_ok=True)
    ton = os.path.join(ARBEIT, "ton_%s.wav" % name); fc = ""
    for k, s in enumerate(segs):
        fc += "[0:a]atrim=%.4f:%.4f,asetpts=PTS-STARTPTS,afade=t=in:d=0.012,afade=t=out:st=%.4f:d=0.02[s%d];" % (s["t0"], s["t1"], s["n"] / F - 0.02, k)
    fc += "".join("[s%d]" % k for k in range(len(segs))) + "concat=n=%d:v=0:a=1[st];" % len(segs)
    fc += "[1:a]atrim=%.3f:%.3f,asetpts=PTS-STARTPTS,volume=-2dB,afade=t=in:d=0.3,afade=t=out:st=%.3f:d=0.6[mu];[st][mu]amix=inputs=2:normalize=0,loudnorm=I=-14:TP=-1.5:LRA=11[a]" % (segs[0]["t0"], segs[0]["t0"] + t_aus, t_aus - 0.6)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", STIMME, "-i", MUSIK, "-filter_complex", fc, "-map", "[a]", "-ar", "48000", ton], check=True)

    ziel = os.path.join(ZIEL, "Reel %d - %s.mp4" % (v["nr"], v["titel"]))
    json.dump(dict(dauer=t_aus, segs=[(s["roh"], s["t0"], s["t1"]) for s in segs],
                   captions=[dict(text=" ".join(a["txt"] for a in b), von=round(b[0]["t"], 2), bis=round(min(b[0]["bis"], t_aus), 2), y=b[0]["y"]) for b in caps]),
              open(os.path.join(ARBEIT, "%s.json" % name), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    aus = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "%dx%d" % (W, H), "-r", "30000/1001", "-i", "-", "-i", ton,
                            "-c:v", "libx264", "-crf", "16", "-preset", "medium", "-pix_fmt", "yuv420p", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709",
                            "-c:a", "aac", "-b:a", "256k", "-movflags", "+faststart", "-shortest", ziel], stdin=subprocess.PIPE)
    nr = 0
    for s in segs:
        f0 = round(s["t0"] * F) - ROH0[s["roh"]]; br = [(a - ROH0[s["roh"]], b - ROH0[s["roh"]]) for a, b, _ in BROLL.get(s["roh"], [])]
        vf = "scale=%d:%d:flags=bicubic" % (SW, SH)
        if rohpfad("roh_%s.mov" % s["roh"]).startswith(ARBEIT):          # Mac-Render: Farbe auf den PC-Look, B-Roll-Bilder ausgenommen
            aus_ = "+".join("between(n,%d,%d)" % (a - f0, b - 1 - f0) for a, b in br) or "0"
            vf += ",format=rgb48le,lut3d=file='%s':interp=tetrahedral:enable='not(%s)'" % (LUT, aus_)
        ein = subprocess.Popen(["ffmpeg", "-v", "error", "-ss", "%.5f" % (f0 / F), "-i", rohpfad("roh_%s.mov" % s["roh"]), "-frames:v", str(s["n"]),
                                "-vf", vf, "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE)
        sp = spuren[s["roh"]]; letztes = None; inb = False
        for k in range(s["n"]):
            roh = ein.stdout.read(SW * SH * 3)
            if len(roh) < SW * SH * 3: roh = None
            q = f0 + k; tq = (q + ROH0[s["roh"]]) / F
            if roh is not None and not (v["freeze"] and tq > v["freeze"] and letztes is not None):
                bild = np.frombuffer(roh, np.uint8).reshape(SH, SW, 3)
                inb = any(a <= q + ROH0[s["roh"]] < b for a, b, _ in BROLL.get(s["roh"], []))
                z = 1.0 if inb else s["zoom"] * (1 + 0.03 * k / s["n"])          # sehr langsamer Push je Stück
                cx = min(max(sp[min(q, len(sp) - 1)] * SW, W / 2 / z), SW - W / 2 / z); ay = 0.37 * SH
                M = np.float32([[z, 0, W / 2 - z * cx], [0, z, ay - z * ay]])
                letztes = cv2.warpAffine(bild, M, (W, H), flags=cv2.INTER_CUBIC)
            fr = letztes.copy(); t = nr / F
            lay = None
            cy = CAP_Y
            for b in caps:
                if b[0]["t"] - 0.05 <= t < b[0]["bis"]:
                    cy = b[0]["y"]; lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); male_caption(lay, b, t, cy)
            if lay is not None:
                y0, y1 = cy - 140, cy + 80
                L = np.asarray(lay, np.float32)[y0:y1]; al = L[..., 3:4] / 255
                fr[y0:y1] = (fr[y0:y1] * (1 - al) + L[..., :3] * al).astype(np.uint8)
            aus.stdin.write(fr.tobytes()); nr += 1
        ein.stdout.close(); ein.wait()
    aus.stdin.close(); aus.wait()
    print("  ->", ziel, nr, "Bilder (Soll %d)" % gesamt)


if __name__ == "__main__":
    namen = sys.argv[1:] or [n for n in V if all(os.path.exists(rohpfad("roh_%s.mov" % r)) for r, *_ in V[n]["segs"])]
    for n in namen: baue(n)
