"""Shorts aus YouTube 01/02 (03.12.2026), Bauart SF-06/07/08: Hochformat 1080x1920, vorn das Video als 4:3 (1080x810) mittig,
oben und unten Schwarz. Keine Texte (kommen später von Abiel).
- SF-07 (Variante B, Abiel 03.12.): Gesicht überall GESICHT px breit (wenig Zoom), waagerecht und senkrecht mittig, soweit das
  Quellbild reicht (Ausschnitt an den Rand geklemmt; in der Präsentation sitzt Sprecher dann leicht rechts). Dazu 3 % Push über das ganze Short.
- SF-08: an jeder Naht 6 Bilder Bildblende (das nächste Stück läuft dafür 6 Bilder früher an), Ton hart an der Wortgrenze.
Geschnitten: Hook vorn, Nebensätze raus. Ton: Stimme (stimme.wav, enthallt) + Musikbett des Videos −2 dB, −14 LUFS.

Quelle: 4K-Renders ohne Grafikspur (shorts_render.py), Gesichtsspur gesicht_<roh>.json (gesicht_mac.sh, jedes 3. Bild).
Aufruf: python shorts02_bau.py <name> [--version v2] [--bild t1,t2,...]   (--bild: nur Standbilder bei Short-Sekunden)
"""
import json, os, subprocess, sys
import numpy as np, cv2

AD = os.path.dirname(os.path.abspath(__file__))
YT01 = "/Volumes/X10 PRO/Agentur Consulting/03. YouTube/01 - 26 Agenturen geholfen"
REELS = os.path.expanduser("~/Agentur Consulting/YouTube/01 - Reels/arbeit")     # roh_mail.mov, gesicht_mail.json, mac_nach_pc.cube (30.11.)
ROHS = [AD + "/roh", REELS]
STIMME = YT01 + "/HyperFrames/assets/stimme.wav"
MUSIK = YT01 + "/Export/Resolve/Ton v5/Musik (Pegel eingerechnet).wav"
LUT = REELS + "/mac_nach_pc.cube"       # alle Renders vom Mac ohne LUT WVFX 9 -> PC-Look (reels_farbe.py), nur auf A-Roll-Bildern
ZIEL = os.path.expanduser("~/Agentur Consulting/YouTube/02 - Shorts")
F = 30000 / 1001
W, H = 1080, 1920                       # Ausgabe
QW, QH = 3840, 2160                     # Quelle in voller Größe (Zoom bis ~1,4 ohne Hochrechnen)
FW, FH, FY = 1080, 810, 555             # Vordergrund 4:3
AUGE = 0.50                             # Gesichtsmitte senkrecht mittig (SF-07)
GESICHT = 170                           # Gesichtsbreite im Vordergrund (px), Variante B
PUSH = 0.03                             # durchgehender Push über das ganze Short
BLENDE = 6                              # Bilder Bildblende je Naht
WORTE = [w for s in json.load(open(AD + "/transkript.json"))["segmente"] for w in s["worte"]]
TL = json.load(open(REELS + "/timeline_v9.json"))   # Spur 2 = B-Rolls (Timeline-Bilder)

# Rohdatei -> erste Videosekunde (Bereich in shorts_render.py bzw. reels_render.py)
ROH0 = {"mail": 1084.5, "ki": 474.3, "branding": 73.9, "sales": 783.6}

# Stücke: (Rohdatei, erstes Wort ab, letztes Wort ab), Wortzeiten in Videosekunden (transkript.json)
V = {
 "anrufe": dict(titel="200 Anrufe, 2 Termine", segs=[
    ("mail", 1094.82, 1099.68),    # du kannst vielleicht 200 Leute anrufen am Tag, erreichst davon 20 und davon legst du vielleicht zwei Termine.
    ("mail", 1100.56, 1104.80),    # Also auch wenn du mehrere Cold Caller hast, dann halt das mal fünf, wenn du fünf Cold Caller hast.
    ("mail", 1105.36, 1109.12),    # Aber ein Cold Caller kann nur so viele Leute erreichen, … pitchen und … terminieren.
    ("mail", 1109.98, 1112.48),    # Bei einer Cold Mail hingegen, gerade wenn du mit einem Mini-VSL arbeitest,
    ("mail", 1113.76, 1116.56),    # wie so eine Art Loom-Video, wo du zum Beispiel die Webseite des Kunden zeigst,
    ("mail", 1127.16, 1129.76),    # und das wird automatisiert und skalierbar verschickt
    ("mail", 1133.30, 1135.02),    # Und das ist mit Mehrwert vollgestopft,
    ("mail", 1156.14, 1162.32)]),  # Was wiederum dazu führt, dass es viel, viel effektiver ist als Cold Calling, weil einfach mehr Leute deinen Pitch sehen.
 "ki": dict(titel="KI ist eine Ausrede", segs=[
    ("ki", 511.90, 518.32),        # Und wenn du denkst, dass die KI dabei helfen kann, dann hast du einfach keinen Bock, dich mit Sales zu beschäftigen. Ist einfach eine simple, faule Ausrede,
    ("ki", 477.02, 480.66),        # KI ist ganz lange ein Shiny Object, bevor es dir wirklich mehr Umsatz bringt.
    ("ki", 481.30, 491.88),        # Schau bitte mal auf deine letzten sechs Monate an KI-Projekten, … was davon hat dir wirklich mehr Umsatz gebracht? Nichts.
    ("ki", 492.50, 497.44),        # Du musst einfach den Hörer in die Hand nehmen, mehr Bestandskunden anrufen, mehr Neukunden anrufen,
    ("ki", 498.52, 499.40),        # Bestandskunden Upsells verkaufen,
    ("ki", 500.68, 501.50),        # aktiv Sales machen.
    ("ki", 508.18, 510.46)]),      # Das bringt dir mal Umsatz. KI kann dir dabei nicht helfen.
 "branding": dict(titel="Branding macht dich nicht 7-stellig", segs=[
    ("branding", 94.78, 103.56),   # Keine 7-Figure-Agentur, mit der wir gearbeitet haben, ist einfach nur dafür da, dem Marketing-Team die Arbeit abzunehmen … umzusetzen,
    ("branding", 104.46, 109.16),  # sondern sie positionieren sich immer als Dienstleister und lösen echte Probleme.
    ("branding", 83.86, 93.72),    # Was du also nicht machst, ist, dass du Branding anbietest oder Webseiten, die schnell laden oder schön aussehen … abnimmst.
    ("branding", 80.78, 83.18)]),  # du generierst Anfragen für Kunden oder Bewerber.
 "sales": dict(titel="Sales ist nicht schlecht", segs=[
    ("sales", 791.06, 799.34),     # Sales ist manipulativ und manipulativ ist schlecht. Wer sagt denn, dass Manipulation generell schlecht ist? Wir manipulieren uns gegenseitig … die ganze Zeit.
    ("sales", 805.52, 812.00, 805.26),  # Stimme setzt schon bei 805,30 ein (Whisper-Wortzeit zu spät). Aber Sales und Marketing zu feiern, für seine eigene Dienstleistung einzustehen und sagen, das, was ich anzubieten habe, ist geil.
    ("sales", 812.82, 815.90),     # Natürlich will ich das vermarkten. Natürlich will ich andere da voll labern mit.
    ("sales", 816.50, 823.76),     # Und ich drehe keinem was an, sondern ich mache das Leben von Unternehmen oder von Unternehmern faktisch besser.
    ("sales", 824.18, 825.64),     # Das muss dein Mindset sein.
    ("sales", 842.34, 856.90)]),   # Das heißt, diese ganzen Mikroentscheidungen … dass du ein schlechtes Sales- oder Money-Mindset hast.
}


def rohpfad(datei):
    for o in ROHS:
        if os.path.exists(os.path.join(o, datei)): return os.path.join(o, datei)
    raise FileNotFoundError(datei)


def grenzen(a, b, letzter, start=None):
    """Schnitt kurz vor dem ersten und kurz nach dem letzten Wort, nie in ein Nachbarwort. start: gemessener Schnitt, wenn die Wortzeit zu spät liegt."""
    i = min(range(len(WORTE)), key=lambda k: abs(WORTE[k]["ab"] - a)); j = min(range(len(WORTE)), key=lambda k: abs(WORTE[k]["ab"] - b))
    t0 = start if start is not None else max(WORTE[i]["ab"] - 0.08, (WORTE[i - 1]["bis"] + WORTE[i]["ab"]) / 2)
    nach = 0.38 if letzter else 0.14
    t1 = min(WORTE[j]["bis"] + nach, max(WORTE[j]["bis"] + 0.02, WORTE[j + 1]["ab"] - 0.03))
    return t0, t1, i, j


def brolls(t0, t1):
    return [(c["a"] / F, c["b"] / F) for c in TL["2"] if c["b"] / F > t0 and c["a"] / F < t1]


_spuren = {}
def spur(roh):
    """Gesicht je Quellbild: x, y (Mitte, Anteil), g (Breite, Anteil der Bildbreite); Lücken gefüllt, geglättet.
    Glättung reißt an Sprüngen ab (Schnitt in der Timeline), damit die Mitte nicht über eine Naht wandert."""
    if roh in _spuren: return _spuren[roh]
    R = json.load(open(rohpfad("gesicht_%s.json" % roh)))
    A = np.array([r[:3] if r and r[0] and 0.25 < r[1] < 0.55 and 0.06 < r[2] < 0.2 else [np.nan] * 3 for r in R], float)
    n = len(A); idx = np.arange(n); ok = ~np.isnan(A[:, 0])
    A = np.stack([np.interp(idx, idx[ok], A[ok, c]) for c in range(3)], 1)
    A = np.stack([[np.median(A[max(0, k - 3):k + 4, c]) for k in range(n)] for c in range(3)], 1)   # Ausreißer weg
    teile = [0] + [k for k in range(1, n) if abs(A[k, 0] - A[k - 1, 0]) > 0.03 or abs(A[k, 2] - A[k - 1, 2]) > 0.012] + [n]
    G = np.empty_like(A)
    for a, b in zip(teile[:-1], teile[1:]):                  # je Abschnitt glätten (±7 Werte = ±0,7 s)
        for c in range(3):
            x = np.pad(A[a:b, c], 7, mode="edge"); G[a:b, c] = np.convolve(x, np.ones(15) / 15, "valid")
    voll = np.stack([np.interp(np.arange(n * 3) / 3.0, idx, G[:, c]) for c in range(3)], 1)
    _spuren[roh] = voll
    return voll


def rahmen(roh, t0, nb, vor):
    """Gesicht (Pixel) je Bild des Stücks inkl. Vorlauf: Liste (cx, cy, g)."""
    sp = spur(roh); f0 = round((t0 - ROH0[roh]) * F) - vor
    return [tuple(sp[min(max(f0 + k, 0), len(sp) - 1)] * [QW, QH, QW]) for k in range(nb + vor)]


def max_gesicht(g, cx, cy):
    """kleinste Gesichtsbreite im Ausgabebild (px), bei der der 4:3-Ausschnitt überhaupt ins Quellbild passt (an den Rand geklemmt)."""
    return g * FW / min(QW, QH * FW / FH)


def bild(src, cx, cy, g, ziel_g, broll):
    """src 4K RGB -> 1080x1920. Vordergrund: Gesicht ziel_g px breit, mittig soweit das Bild reicht. Hintergrund Schwarz."""
    if broll:
        cw = QW * 0.75 if False else min(QW, QH * FW / FH); cx = QW / 2; x0 = (QW - cw) / 2; y0 = 0.0
    else:
        cw = g * FW / ziel_g
        x0 = min(max(cx - cw / 2, 0), QW - cw); y0 = min(max(cy - AUGE * cw * FH / FW, 0), QH - cw * FH / FW)
    s = FW / cw
    M = np.float32([[s, 0, -x0 * s], [0, s, -y0 * s]])
    fg = cv2.warpAffine(src, M, (FW, FH), flags=cv2.INTER_AREA)
    bg = np.zeros((H, W, 3), np.uint8)
    bg[FY:FY + FH] = fg
    return bg


def lesen(s, nur=None):
    """liefert (k, RGB 4K) für die Bilder des Stücks inkl. Vorlauf (k ab -vor); nur: Liste von k."""
    roh = rohpfad("roh_%s.mov" % s["roh"]); f0 = round((s["t0"] - ROH0[s["roh"]]) * F) - s["vor"]

    def ist_broll(k):
        t = s["t0"] + k / F
        return any(a <= t < b for a, b in s["br"])
    if nur is not None:
        for k in nur:
            vf = "null" if ist_broll(k) else "format=rgb48le,lut3d=file='%s':interp=tetrahedral" % LUT
            r = subprocess.run(["ffmpeg", "-v", "error", "-ss", "%.5f" % ((f0 + s["vor"] + k) / F), "-i", roh, "-frames:v", "1", "-vf", vf,
                                "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True, check=True).stdout
            yield k, np.frombuffer(r, np.uint8).reshape(QH, QW, 3)
        return
    aus_ = "+".join("between(n,%d,%d)" % (round((a - s["t0"]) * F) + s["vor"], round((b - s["t0"]) * F) + s["vor"] - 1) for a, b in s["br"]) or "0"
    vf = "format=rgb48le,lut3d=file='%s':interp=tetrahedral:enable='not(%s)'" % (LUT, aus_)
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-ss", "%.5f" % (max(f0, 0) / F), "-i", roh, "-frames:v", str(s["n"] + s["vor"]), "-vf", vf,
                          "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE)
    letztes = None
    for k in range(-s["vor"], s["n"]):
        r = p.stdout.read(QW * QH * 3)
        if len(r) == QW * QH * 3: letztes = np.frombuffer(r, np.uint8).reshape(QH, QW, 3)
        yield k, letztes
    p.stdout.close(); p.wait()


def baue(name, version="v2", bilder=None):
    v = V[name]; segs = []; t_aus = 0.0
    for n, (roh, a, b, *st) in enumerate(v["segs"]):
        t0, t1, i, j = grenzen(a, b, n == len(v["segs"]) - 1, st[0] if st else None)
        nb = round((t1 - t0) * F); vor = BLENDE if n else 0
        s = dict(roh=roh, t0=t0, n=nb, vor=vor, aus=t_aus, text=" ".join(w["w"] for w in WORTE[i:j + 1]), br=brolls(t0 - vor / F, t0 + nb / F))
        s["ges"] = rahmen(roh, t0, nb, vor)
        m = [max_gesicht(g, cx, cy) for (cx, cy, g), k in zip(s["ges"], range(-vor, nb)) if k >= 0 and not any(a <= t0 + k / F < b for a, b in s["br"])]
        s["gmin"] = float(np.percentile(m, 98)) if m else 0.0        # kleinste Gesichtsbreite, bei der der Ausschnitt noch ins Bild passt
        segs.append(s); t_aus += nb / F
    gesamt = sum(s["n"] for s in segs)
    ziel_g = max([GESICHT] + [s["gmin"] for s in segs])            # 170 px, nur mehr, wenn ein Stück sonst nicht ins Bild passt
    print("%s: %.1f s, %d Stücke, Gesicht %d px breit" % (name, t_aus, len(segs), ziel_g))
    for s in segs:
        g = np.median([x[2] for x in s["ges"]]); print("  %7.2f +%4.1f s  Gesicht x %.2f  Ausschnitt %4d px von 3840  %s%s" % (
            s["t0"], s["n"] / F, np.median([x[0] for x in s["ges"]]) / QW, g * FW / ziel_g, s["text"], "  [B-Roll]" if s["br"] else ""))
    os.makedirs(ZIEL + "/arbeit", exist_ok=True)

    def zielg(t):                                                  # durchgehender Push über das ganze Short
        return ziel_g * (1 + PUSH * min(max(t / t_aus, 0), 1))

    def mach(s, k, src):
        cx, cy, g = s["ges"][k + s["vor"]]
        return bild(src, cx, cy, g, zielg(s["aus"] + k / F), any(a <= s["t0"] + k / F < b for a, b in s["br"]))

    if bilder:                                                     # nur Standbilder (Short-Sekunden); -0.1 vor einer Naht zeigt die Blende
        for t in bilder:
            s = max((x for x in segs if x["aus"] <= t), key=lambda x: x["aus"]); k = min(round((t - s["aus"]) * F), s["n"] - 1)
            for _, src in lesen(s, [k]):
                out = ZIEL + "/arbeit/%s_%s_bild_%05.2f.jpg" % (name, version, t)
                cv2.imwrite(out, cv2.cvtColor(mach(s, k, src), cv2.COLOR_RGB2BGR), [cv2.IMWRITE_JPEG_QUALITY, 92]); print(" ", out)
        return segs

    # Ton: Stimme an den Schnitten (Blenden 12/20 ms), darunter das Musikbett des Videos −2 dB, dann −14 LUFS
    ton = ZIEL + "/arbeit/ton_%s.wav" % name; fc = ""
    for k, s in enumerate(segs):
        fc += "[0:a]atrim=%.4f:%.4f,asetpts=PTS-STARTPTS,afade=t=in:d=0.012,afade=t=out:st=%.4f:d=0.02[s%d];" % (s["t0"], s["t0"] + s["n"] / F, s["n"] / F - 0.02, k)
    fc += "".join("[s%d]" % k for k in range(len(segs))) + "concat=n=%d:v=0:a=1[st];" % len(segs)
    fc += ("[1:a]atrim=%.3f:%.3f,asetpts=PTS-STARTPTS,volume=-2dB,afade=t=in:d=0.3,afade=t=out:st=%.3f:d=0.6[mu];"
           "[st][mu]amix=inputs=2:normalize=0,loudnorm=I=-14:TP=-1.5:LRA=11[a]") % (segs[0]["t0"], segs[0]["t0"] + t_aus, t_aus - 0.6)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", STIMME, "-i", MUSIK, "-filter_complex", fc, "-map", "[a]", "-ar", "48000", ton], check=True)

    ziel = ZIEL + "/%s %s.mp4" % (v["titel"].replace(",", ""), version)
    json.dump(dict(dauer=t_aus, gesicht_px=ziel_g, segs=[dict(roh=s["roh"], ab=round(s["t0"], 3), bilder=s["n"], vorlauf=s["vor"], text=s["text"]) for s in segs]),
              open(ZIEL + "/arbeit/%s_%s.json" % (name, version), "w"), ensure_ascii=False, indent=1)
    aus = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "%dx%d" % (W, H), "-r", "30000/1001", "-i", "-", "-i", ton,
                            "-c:v", "libx264", "-crf", "16", "-preset", "medium", "-pix_fmt", "yuv420p", "-colorspace", "bt709", "-color_primaries", "bt709",
                            "-color_trc", "bt709", "-c:a", "aac", "-b:a", "256k", "-movflags", "+faststart", "-shortest", ziel], stdin=subprocess.PIPE)
    nr = 0; puffer = []                                            # die letzten BLENDE Bilder des vorigen Stücks, noch nicht geschrieben
    for s in segs:
        for k, src in lesen(s):
            fr = mach(s, k, src)
            if k < 0:                                              # Vorlauf: in die letzten Bilder des vorigen Stücks blenden
                j = k + s["vor"]; al = (j + 1) / (s["vor"] + 1)
                a = puffer.pop(0); aus.stdin.write(cv2.addWeighted(a, 1 - al, fr, al, 0).tobytes()); nr += 1
                continue
            puffer.append(fr)
            if len(puffer) > BLENDE: aus.stdin.write(puffer.pop(0).tobytes()); nr += 1
    for fr in puffer: aus.stdin.write(fr.tobytes()); nr += 1
    aus.stdin.close(); aus.wait()
    print("  ->", ziel, nr, "Bilder (Soll %d)" % gesamt)
    return segs


if __name__ == "__main__":
    name = sys.argv[1]
    version = sys.argv[sys.argv.index("--version") + 1] if "--version" in sys.argv else "v2"
    bilder = [float(x) for x in sys.argv[sys.argv.index("--bild") + 1].split(",")] if "--bild" in sys.argv else None
    baue(name, version, bilder)
