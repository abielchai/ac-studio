"""Shorts im Split-Format (Abiel 03.12.2026 spätabends; Stilbuch SF-06, SF-07, SF-10, SF-11, BLD-06, CAP-01..04).
Dieselben Stücke wie die abgenommenen v4 (shorts02_bau.V), Quelle das editierte YouTube 01:
- Sprecher: 4K-Render ohne Grafikspur (roh_<roh>.mov + mac_nach_pc.cube), Gesicht waagrecht mittig, Größe fest je Einstellung,
  waagrecht nur eine stark geglättete, langsame Nachführung (keine Sprünge).
- Steht im Longform links eine Grafik: Split, oben die Grafik aus dem Export (Export_03.mov), unten Sprecher. Sonst Sprecher im Vollbild.
  Wechsel mit S-Kurve und Bewegungsunschärfe.
- Hook: die ersten HOOK Sekunden Sprecher im Vollbild mit großem Titel (weich mit Blur), danach das Format.
- Untertitel einzeilig, SF Pro Semibold, Zeile grau, gesprochenes Wort hell; im Split auf der Naht, im Vollbild unter dem Kinn.
- Ende: Vollbild-Karte „Kommentiere ‚Link‘“; liegt arbeit/cta_stimme.wav vor (des Sprechers Stimme, ElevenLabs), läuft sie darunter.
Ton: Stimme an den Schnitten wie v4, Musikbett −2 dB bis zum Ende der Karte, −14 LUFS.
Aufruf: python shorts_split_bau.py <name ...> [--version v5] [--bild t1,t2,...]
"""
import difflib, json, os, re, subprocess, sys
import numpy as np, cv2
from PIL import Image, ImageDraw
AD = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AD)
_argv = sys.argv; sys.argv = [sys.argv[0]]
import shorts02_bau as b
import shorts169_bau as m
sys.argv = _argv

W, H, F = 1080, 1920, b.F
QW, QH = 3840, 2160
ARB = b.ZIEL + "/arbeit"
EXPORT = m.EXPORT
GRAFIK = b.YT01 + "/Export/Resolve/Grafik v7 (Alpha).mov"
BLENDE = b.BLENDE
ZV = 400            # Gesichtsbreite (px) im Vollbild
ZS = 250            # Gesichtsbreite (px) im Split
FY_V = 0.41 * H     # Gesichtsmitte senkrecht im Vollbild
NAHT = 880          # Split: Grafik oben 0..NAHT, Sprecher darunter (Abiel nach v7: höher)
OBEN = 110          # Grafik ab hier (Abiel: kein dicker Abstand oben)
FY_S = 1200         # Gesichtsmitte senkrecht im Split (BLD-06: Luft über dem Haar)
HOOK = 2.8          # s Vollbild mit Titel am Anfang (SF-11)
RAMPE = 20          # Bilder für den Wechsel Split <-> Vollbild
EINBLENDEN = 10     # Bilder: erste Grafik nach dem Hook-Titel weich ins obere Feld
LUECKE = 2.0        # kürzere Lücken zwischen Grafiken bleiben Split
MIN_GRAFIK = 1.5    # kürzere Grafiken bleiben Vollbild
KARTE = 3.0         # s Endkarte ohne Stimme
CAP_PX, CAP_MAXB = 54, int(0.72 * W)
CAP_Y = {0: 1330, 1: NAHT}     # Mitte der Untertitelzeile: Vollbild / Split
HELL, GRAU = (245, 245, 247), (150, 150, 156)
HG = np.array([7, 7, 9], np.float32)                  # Fläche hinter der Grafik

# Whisper -> richtiger Text (Untertitel); Zeiten werden über den Abgleich übertragen
FIX = [(r"7 -Figerniveau Agentur", "7-Figure-Agentur"), (r"Marketing -Team", "Marketing-Team"), (r"Mini V -Sale", "Mini-VSL"),
       (r"Loom Video", "Loom-Video"), (r"^Wie so", "wie so"), (r"KI Projekten", "KI-Projekten"), (r"Absells", "Upsells"),
       (r"den Hörern die Hand nimmt", "den Hörer in die Hand nimmst"), (r"in einer Webseite arbeitest", "an einer Webseite arbeitest"),
       (r"Sales oder Money Mindset", "Sales- oder Money-Mindset")]
SCHWACH = set("der die das den dem des ein eine einen einem einer und oder aber wenn dass mit von zu für an auf in im am bei als wie so "
              "du ich er sie es wir ihr dich dir mich mir sich ist hat nur noch auch dann denn weil sondern davon dabei einfach".split())
ZUSAMMEN = {("Cold", "Mail"), ("Cold", "Caller"), ("Cold", "Calling"), ("Shiny", "Object"), ("all", "the"), ("the", "time"), ("Money-Mindset", "hast")}
CTA_STIMME = ARB + "/cta_stimme.wav"


def ease(u):
    u = min(max(u, 0.0), 1.0)
    return 4 * u ** 3 if u < 0.5 else 1 - 4 * (1 - u) ** 3      # S-Kurve (SCH-07)


# ---------------------------------------------------------------- Stücke, Zeiten
def stuecke(name):
    v = b.V[name]; segs = []; aus = 0
    for n, (roh, a, e, *st) in enumerate(v["segs"]):
        t0, t1, i, j = b.grenzen(a, e, n == len(v["segs"]) - 1, st[0] if st else None)
        nb = round((t1 - t0) * F)
        segs.append(dict(roh=roh, t0=t0, n=nb, vor=BLENDE if n else 0, aus=aus, i=i, j=j)); aus += nb
    return segs, aus


def alpha_maske(t0, n):
    r = subprocess.run(["ffmpeg", "-v", "error", "-ss", "%.5f" % t0, "-i", GRAFIK, "-frames:v", str(n), "-vf",
                        "scale=384:216,format=yuva444p,alphaextract", "-f", "rawvideo", "-pix_fmt", "gray", "-"], capture_output=True, check=True)
    a = np.frombuffer(r.stdout, np.uint8).reshape(-1, 216, 384) > 235
    if len(a) < n: a = np.concatenate([a, np.repeat(a[-1:], n - len(a), 0)])
    return a


def modus(segs, N):
    """1 = Split (Grafik links), 0 = Vollbild, je Ausgabebild; dazu je Split-Lauf die Grafik-Box (Export-Pixel)."""
    g = np.zeros(N, bool); masken = np.zeros((N, 216, 384), bool)
    for s in segs:
        a = alpha_maske(s["t0"], s["n"])
        links = a[:, :, :192].sum((1, 2)) > 20; rechts = a[:, :, 211:].sum((1, 2)) > 20     # Schrift rechts vom Kopf = keine Split-Grafik
        g[s["aus"]:s["aus"] + s["n"]] = links & ~rechts; masken[s["aus"]:s["aus"] + s["n"]] = a
    hk = round(HOOK * F); g[:hk] = False; g_roh = g.copy()
    laeufe = lambda x: [(k, k + len(list(grp))) for k, grp in _gruppen(x)]
    for a, e in laeufe(~g):                                       # kurze Lücken füllen
        if a > 0 and e < N and (e - a) < LUECKE * F: g[a:e] = True
    for a, e in laeufe(g):
        if (e - a) < MIN_GRAFIK * F: g[a:e] = False
    boxen = []
    for a, e in laeufe(g):                                        # je Grafik eine eigene Box; Wechsel nur, wo das Feld kurz leer ist
        teil = [(max(x, a), min(y, e)) for x, y in laeufe(g_roh) if y > a and x < e] or [(a, e)]
        grenzen_ = [a] + [(teil[q][1] + teil[q + 1][0]) // 2 for q in range(len(teil) - 1)] + [e]
        for (x, y), z0, z1 in zip(teil, grenzen_[:-1], grenzen_[1:]):
            mk = masken[x:y, :, :200].any(0); ys, xs = np.nonzero(mk)
            if not len(xs): continue
            boxen.append((z0, z1, xs.min() * 5, ys.min() * 5, (xs.max() + 1) * 5, (ys.max() + 1) * 5))
    md = g.astype(int); md[:hk] = 1                               # Hook: Titel im oberen Feld, Sprecher darunter (SF-11)
    return md, boxen


def _gruppen(x):
    out = []; k = 0
    while k < len(x):
        e = k
        while e < len(x) and x[e] == x[k]: e += 1
        if x[k]: out.append((k, range(k, e)))
        k = e
    return out


def p_kurve(md):
    """Lage 0 (Vollbild) .. 1 (Split) je Ausgabebild, Rampen ab jedem Wechsel."""
    N = len(md); p = md.astype(float).copy()
    for k in range(1, N):
        if md[k] != md[k - 1]:
            von = md[k - 1]
            for r in range(RAMPE):
                if k + r < N and md[k + r] == md[k]: p[k + r] = von + (md[k] - von) * ease((r + 1) / (RAMPE + 1))
    return p


# ---------------------------------------------------------------- Gesicht
_rohspur = {}
def rohspur(roh):
    if roh not in _rohspur:
        R = json.load(open(b.rohpfad("gesicht_%s.json" % roh)))
        A = np.array([r[:3] if r and r[0] and 0.25 < r[1] < 0.55 and 0.06 < r[2] < 0.2 else [np.nan] * 3 for r in R], float)
        idx = np.arange(len(A)); ok = ~np.isnan(A[:, 0])
        _rohspur[roh] = np.stack([np.interp(idx, idx[ok], A[ok, c]) for c in range(3)], 1)
    return _rohspur[roh]


def gesicht(s):
    """(cx, cy, g) in 4K-Pixeln je Bild k = -vor .. n-1. Teile an Schnitten des Longforms; je Teil y und Größe fest,
    x stark geglättet (Median 0,9 s, dann Gauß 0,5 s); bewegt sich Sprecher kaum, ganz fest."""
    A = rohspur(s["roh"]); f0 = round((s["t0"] - b.ROH0[s["roh"]]) * F)
    i0, i1 = max(f0 // 3, 0), min((f0 + s["n"]) // 3 + 2, len(A))
    X = A[i0:i1].copy()
    med = np.stack([[np.median(X[max(0, k - 1):k + 2, c]) for k in range(len(X))] for c in range(3)], 1)
    teile = [0] + [k for k in range(1, len(X)) if abs(med[k, 0] - med[k - 1, 0]) > 0.03 or abs(med[k, 2] - med[k - 1, 2]) > 0.012] + [len(X)]
    teile = [t for q, t in enumerate(teile) if q in (0, len(teile) - 1) or t - teile[q - 1] >= 4]
    G = np.empty_like(X)
    for a, e in zip(teile[:-1], teile[1:]):
        x = X[a:e, 0]
        if np.percentile(x, 95) - np.percentile(x, 5) < 0.012: xs = np.full(e - a, np.median(x))
        else:
            xm = np.array([np.median(x[max(0, k - 4):k + 5]) for k in range(len(x))])
            pad = np.pad(xm, 12, mode="edge"); ker = np.exp(-0.5 * (np.arange(-12, 13) / 5.0) ** 2); ker /= ker.sum()
            xs = np.convolve(pad, ker, "valid")
        G[a:e, 0] = xs; G[a:e, 1] = np.median(X[a:e, 1]); G[a:e, 2] = np.median(X[a:e, 2])
    out = []
    for k in range(-s["vor"], s["n"]):
        q = min(max((f0 + max(k, 0)) / 3.0 - i0, 0), len(G) - 1); q0 = int(q); q1 = min(q0 + 1, len(G) - 1); w = q - q0
        v = G[q0] * (1 - w) + G[q1] * w
        if abs(G[q0, 2] - G[q1, 2]) > 1e-6: v = G[q0] if w < 0.5 else G[q1]     # an Schnitten nicht zwischen zwei Größen mitteln
        out.append((v[0] * QW, v[1] * QH, v[2] * QW))
    return out


# ---------------------------------------------------------------- Bild
def alex_ebene(src, cx, cy, g, p):
    """Sprecher-Bild 1080x1920 für Lage p; Rückgabe Bild und Oberkante seines Bereichs."""
    zv = max(ZV / g, H / QH); zs = ZS / g
    z = float(np.exp(np.log(zv) * (1 - p) + np.log(zs) * p))
    yd = NAHT * p; fy = FY_V * (1 - p) + FY_S * p; hd = H - yd
    x0 = min(max(cx - (W / 2) / z, 0), QW - W / z); y0 = min(max(cy - (fy - yd) / z, 0), QH - hd / z)
    M = np.float32([[z, 0, -x0 * z], [0, z, -y0 * z + yd]])
    return cv2.warpAffine(src, M, (W, H), flags=cv2.INTER_AREA if z < 1 else cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE), yd


_grafik_lage = {}
def grafik_lage(box):
    """Skalierung und Lage des Grafik-Ausschnitts (Export 1920x1080) im oberen Feld; Maske mit weicher Kante."""
    if box in _grafik_lage: return _grafik_lage[box]
    _, _, x0, y0, x1, y1 = box; rand = 36
    x0, y0, x1, y1 = x0 - rand, y0 - rand, x1 + rand, y1 + rand
    s = min(1000 / (x1 - x0), (NAHT - 50 - OBEN) / (y1 - y0), 1.7)
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2; mx, my = W / 2, OBEN + (NAHT - 30 - OBEN) / 2
    M = np.float32([[s, 0, mx - cx * s], [0, s, my - cy * s]])
    mk = np.zeros((1080, 1920), np.float32); mk[max(int(y0), 0):int(y1), max(int(x0), 0):int(x1)] = 1
    mk = cv2.GaussianBlur(mk, (0, 0), 14)
    mk = cv2.warpAffine(mk, M, (W, NAHT), flags=cv2.INTER_LINEAR)[..., None]
    _grafik_lage[box] = (M, mk, s)
    return _grafik_lage[box]


def grafik_ebene(exp, box):
    M, mk, s = grafik_lage(box)
    gb = cv2.warpAffine(exp, M, (W, NAHT), flags=cv2.INTER_LANCZOS4 if s > 1 else cv2.INTER_AREA).astype(np.float32)
    return gb * mk + HG * (1 - mk)


def zusammen(src, exp, ges, p, box, deck=1.0):
    cx, cy, g = ges
    al, yd = alex_ebene(src, cx, cy, g, p)
    out = al.astype(np.float32)
    if p > 0.001:
        top = grafik_ebene(exp, box) * deck + HG * (1 - deck) if box is not None else np.broadcast_to(HG, (NAHT, W, 3))
        oy = int(round(yd - NAHT))                                 # das Feld rutscht von oben herein
        a, e = max(oy, 0), int(round(yd))
        if e > a:
            out[a:e] = top[a - oy:e - oy]
            kante = min(48, e - a)                                 # weiche Naht
            w = np.linspace(0, 1, kante, dtype=np.float32)[:, None, None]; w = w * w * (3 - 2 * w)
            out[e - kante:e] = top[e - kante - oy:e - oy] * (1 - w) + al[e - kante:e].astype(np.float32) * w
    return out


# ---------------------------------------------------------------- Lesen
def lese_roh(s):
    roh = b.rohpfad("roh_%s.mov" % s["roh"]); f0 = round((s["t0"] - b.ROH0[s["roh"]]) * F) - s["vor"]
    vf = "format=rgb48le,lut3d=file='%s':interp=tetrahedral" % b.LUT
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-ss", "%.5f" % (max(f0, 0) / F), "-i", roh, "-frames:v", str(s["n"] + s["vor"]), "-vf", vf,
                          "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE)
    letztes = None
    for _ in range(s["n"] + s["vor"]):
        r = p.stdout.read(QW * QH * 3)
        if len(r) == QW * QH * 3: letztes = np.frombuffer(r, np.uint8).reshape(QH, QW, 3)
        yield letztes
    p.stdout.close(); p.wait()


def lese_export(s):
    f0 = round(s["t0"] * F) - s["vor"]
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-ss", "%.5f" % (f0 / F), "-i", EXPORT, "-frames:v", str(s["n"] + s["vor"]),
                          "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE)
    letztes = None
    for _ in range(s["n"] + s["vor"]):
        r = p.stdout.read(1920 * 1080 * 3)
        if len(r) == 1920 * 1080 * 3: letztes = np.frombuffer(r, np.uint8).reshape(1080, 1920, 3)
        yield letztes
    p.stdout.close(); p.wait()


# ---------------------------------------------------------------- Untertitel
def woerter(segs):
    """(Text, ab, bis) in Ausgabesekunden, Text berichtigt."""
    out = []
    for s in segs:
        ws = [w for w in b.WORTE[s["i"]:s["j"] + 1]]
        roh = " ".join(w["w"].strip() for w in ws); txt = roh
        for a, e in FIX: txt = re.sub(a, e, txt)
        A = roh.split(); B = txt.split()
        sm = difflib.SequenceMatcher(a=[x.lower() for x in A], b=[x.lower() for x in B], autojunk=False)
        zeit = lambda k: (ws[k]["ab"], ws[k]["bis"])
        for op, a0, a1, b0, b1 in sm.get_opcodes():
            if op == "equal":
                for q in range(a1 - a0): out.append((B[b0 + q],) + zeit(a0 + q) + (s,))
            elif b1 > b0:
                t0 = ws[min(a0, len(ws) - 1)]["ab"]; t1 = ws[max(a1 - 1, a0)]["bis"] if a1 > a0 else t0 + 0.2
                for q in range(b1 - b0):
                    out.append((B[b0 + q], t0 + (t1 - t0) * q / (b1 - b0), t0 + (t1 - t0) * (q + 1) / (b1 - b0), s))
    res = []
    for t, a, e, s in out:
        a2 = s["aus"] / F + (a - s["t0"]); e2 = s["aus"] / F + (min(e, s["t0"] + s["n"] / F) - s["t0"])
        res.append((t, max(a2, s["aus"] / F), max(e2, a2 + 0.05), s["aus"]))
    return res


def captions(ws, md):
    """Zeilen: Liste (Wörter[(text, ab, bis)], von, bis). Satzteile (Satzzeichen, Pausen > 0,6 s) werden gleichmäßig in Zeilen
    bis ~24 Zeichen geteilt; keine Zeile endet auf Artikel/Präposition/Konjunktion, Einzelwörter nur, wenn der Satzteil eins ist."""
    sauber = lambda t: t.rstrip(",.;:")
    wechsel = [k / F for k in range(1, len(md)) if md[k] != md[k - 1]]
    teile = [[]]
    vor_si = None
    for q, (t, a, e, si) in enumerate(ws):
        if teile[-1] and (a - teile[-1][-1][2] > 0.6 or si != vor_si): teile.append([])
        teile[-1].append((t, a, e)); vor_si = si
        if re.search(r"[.,?!;:]$", t): teile.append([])
    teile = [x for x in teile if x]
    q = 0                                                         # einzelnes Wort mit Komma an den nächsten Satzteil hängen
    while q < len(teile) - 1:
        x = teile[q]
        if len(x) == 1 and not re.search(r"[.?!]$", x[0][0]) \
                and teile[q + 1][0][1] - x[0][2] < 0.6:
            teile[q + 1] = [(sauber(x[0][0]),) + x[0][1:]] + teile[q + 1]; teile.pop(q); continue
        q += 1
    # Formatwechsel trennt, wenn beide Seiten mindestens zwei Wörter haben
    t2 = []
    for x in teile:
        cut = [q for q in range(1, len(x)) if any(x[q - 1][1] < w <= x[q][1] for w in wechsel) and q >= 2 and len(x) - q >= 2]
        for a_, e_ in zip([0] + cut, cut + [len(x)]): t2.append(x[a_:e_])
    zeilen = []
    for x in t2:
        L = [len(sauber(w[0])) for w in x]; n = len(x)
        laenge = lambda i, j: sum(L[i:j]) + (j - i - 1)
        best = {0: (0.0, None)}
        for j in range(1, n + 1):
            kand = []
            for i in range(j):
                if i not in best: continue
                l = laenge(i, j)
                if l > 30 and j - i > 1: continue
                c = best[i][0] + (l - 18) ** 2 * 0.3 + 60
                if j < n and sauber(x[j - 1][0]).lower() in SCHWACH: c += 400
                if j < n and (x[j - 1][0].endswith("-") or (x[j - 1][0], x[j][0]) in ZUSAMMEN): c += 500
                if j - i == 1 and n > 1: c += 250
                kand.append((c, i))
            if kand: best[j] = min(kand)
        grenzen_ = []; j = n
        while j > 0: i = best[j][1]; grenzen_.append((i, j)); j = i
        for i, j in reversed(grenzen_): zeilen.append(x[i:j])
    out = []
    for q, z in enumerate(zeilen):
        von = z[0][1]; bis = z[-1][2] + 0.35
        if q + 1 < len(zeilen): bis = min(bis, zeilen[q + 1][0][1])
        out.append(([(sauber(t) if not t.endswith("?") else t, a, e) for t, a, e in z], von, bis))
    return out


_cap = {}
def caption_bild(z, aktiv):
    key = (tuple(x[0] for x in z), aktiv)
    if key in _cap: return _cap[key]
    f = m.schrift("sf", CAP_PX)
    sp = f.getlength(" "); teile = [x[0] for x in z]; br = sum(f.getlength(t) for t in teile) + sp * (len(teile) - 1)
    sk = min(1.0, CAP_MAXB / br)
    if sk < 1: f = m.schrift("sf", round(CAP_PX * sk)); sp = f.getlength(" "); br = sum(f.getlength(t) for t in teile) + sp * (len(teile) - 1)
    im = Image.new("RGBA", (W, 100), (0, 0, 0, 0)); d = ImageDraw.Draw(im); x = (W - br) / 2
    for q, t in enumerate(teile):
        d.text((x, 50), t, font=f, fill=HELL if q == aktiv else GRAU, anchor="lm"); x += f.getlength(t) + sp
    a = np.asarray(im).astype(np.float32); _cap[key] = (a[..., :3], a[..., 3:] / 255.0)
    return _cap[key]


def lege(out, ebene, y, deck=1.0):
    farbe, al = ebene; h = farbe.shape[0]; a, e = max(y, 0), min(y + h, H)
    if e <= a: return
    al = al[a - y:e - y] * deck
    out[a:e] = out[a:e] * (1 - al) + farbe[a - y:e - y] * al


def weich(ebene, blur, deck):
    farbe, al = ebene
    if blur > 0.3:
        farbe = cv2.GaussianBlur(farbe * al, (0, 0), blur); al = cv2.GaussianBlur(al[..., 0], (0, 0), blur)[..., None]
        farbe = farbe / np.maximum(al, 1e-4)
    return (farbe, al * deck)


# ---------------------------------------------------------------- Ton
def ton(name, segs, N, karte):
    ziel = ARB + "/ton_%s_split.wav" % name; fc = ""; dauer = N / F + karte
    for k, s in enumerate(segs):
        fc += "[0:a]atrim=%.4f:%.4f,asetpts=PTS-STARTPTS,afade=t=in:d=0.012,afade=t=out:st=%.4f:d=0.02[s%d];" % (s["t0"], s["t0"] + s["n"] / F, s["n"] / F - 0.02, k)
    fc += "".join("[s%d]" % k for k in range(len(segs))) + "concat=n=%d:v=0:a=1,apad=whole_dur=%.3f[st];" % (len(segs), dauer)
    ein = ["-i", b.STIMME, "-i", b.MUSIK]
    fc += "[1:a]atrim=%.3f:%.3f,asetpts=PTS-STARTPTS,volume=-2dB,afade=t=in:d=0.3,afade=t=out:st=%.3f:d=1.2[mu];" % (segs[0]["t0"], segs[0]["t0"] + dauer, dauer - 1.2)
    if os.path.exists(CTA_STIMME):
        ein += ["-i", CTA_STIMME]
        fc += "[2:a]adelay=%d:all=1,apad=whole_dur=%.3f[cta];[st][cta]amix=inputs=2:normalize=0[st2];" % (round((N / F + 0.35) * 1000), dauer)
        fc += "[st2][mu]amix=inputs=2:normalize=0,loudnorm=I=-14:TP=-1.5:LRA=11[a]"
    else:
        fc += "[st][mu]amix=inputs=2:normalize=0,loudnorm=I=-14:TP=-1.5:LRA=11[a]"
    subprocess.run(["ffmpeg", "-v", "error", "-y"] + ein + ["-filter_complex", fc, "-map", "[a]", "-ar", "48000", "-t", "%.3f" % dauer, ziel], check=True)
    return ziel


def karten_dauer():
    if not os.path.exists(CTA_STIMME): return KARTE
    d = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", CTA_STIMME], capture_output=True, text=True).stdout)
    return max(KARTE, d + 1.1)


# ---------------------------------------------------------------- Bauen
def baue(name, version="v5", bilder=None):
    segs, N = stuecke(name)
    md, boxen = modus(segs, N); p = p_kurve(md)
    box_von = [None] * N
    for a, e, *bx in boxen:
        for k in range(a, min(N, e + (RAMPE + 2 if e >= N or md[e] == 0 else 0))): box_von[k] = (a, e) + tuple(bx)
    hk = round(HOOK * F); deck = np.ones(N)
    if box_von[hk] is not None: deck[hk:hk + EINBLENDEN] = [ease((q + 1) / (EINBLENDEN + 1)) for q in range(min(EINBLENDEN, N - hk))]
    ws = woerter(segs); zeilen = captions(ws, md)
    titel = m.textblock(m.TITEL[name], 1.25); titel = (titel[..., :3], titel[..., 3:] / 255.0)
    cta = m.textblock([[("Kommentiere „", "sf"), ("Link", "ny"), ("“", "sf")]], 1.2); cta = (cta[..., :3], cta[..., 3:] / 255.0)
    klein = m.textblock([[("und du bekommst das ganze Video", "klein")]], 1.15); klein = (klein[..., :3], klein[..., 3:] / 255.0)
    karte = karten_dauer(); NK = round(karte * F)
    print("%s: %.1f s + Karte %.1f s, %d Stücke; Split %.0f %% der Zeit; Grafik-Läufe %s" % (
        name, N / F, karte, len(segs), 100 * md.mean(), [("%.1f-%.1f" % (a / F, e / F), "Box %d-%d x %d-%d" % (x0, x1, y0, y1), "s %.2f" % grafik_lage((a, e, x0, y0, x1, y1))[2]) for a, e, x0, y0, x1, y1 in boxen]))
    json.dump(dict(dauer=N / F, karte=karte, modus=md.tolist(), zeilen=[(" ".join(t for t, _, _ in z), a, e) for z, a, e in zeilen],
                   segs=[dict(roh=s["roh"], ab=round(s["t0"], 3), bilder=s["n"], vorlauf=s["vor"]) for s in segs]),
              open(ARB + "/%s_split_%s.json" % (name, version), "w"), ensure_ascii=False, indent=1)

    def overlay(fr, kout):
        t = kout / F
        if t < HOOK:                                        # Titel: weich mit Blur herein, vor dem Wechsel weich hinaus
            ein = ease((t - 0.05) / 0.5); aus_ = ease((t - (HOOK - 0.4)) / 0.4); d = ein * (1 - aus_)
            if d > 0.01: lege(fr, weich(titel, 14 * (1 - ein) + 10 * aus_, d), (220 + NAHT - 40) // 2 - titel[0].shape[0] // 2 + int(18 * (1 - ein)))
        for z, a, e in zeilen:
            if a <= t < e:
                akt = max([q for q, (_, wa, _) in enumerate(z) if wa <= t] or [0])
                pp = p[min(kout, N - 1)]; y = CAP_Y[0] * (1 - pp) + CAP_Y[1] * pp
                lege(fr, caption_bild(z, akt), int(round(y)) - 50, min(1.0, (t - a) * F / 3 + 0.34))
                break
        return fr

    def mach(src, exp, ges, kout):
        if kout < 0: kout = 0
        pk = p[min(kout, N - 1)]; bx = box_von[min(kout, N - 1)]
        if 0 < pk < 1:                                            # Wechsel: Bewegungsunschärfe aus 4 Zwischenlagen (SCH-08)
            pv = p[max(kout - 1, 0)]
            return sum(zusammen(src, exp, ges, pv + (pk - pv) * (q + 1) / 8, bx, deck[kout]) for q in range(8)) / 8
        return zusammen(src, exp, ges, pk, bx, deck[kout])

    if bilder:
        for t in bilder:
            kout = round(t * F)
            if kout >= N:
                print("  Karte:", t); continue
            s = max((x for x in segs if x["aus"] <= kout), key=lambda x: x["aus"]); k = kout - s["aus"]
            sv = dict(s, t0=s["t0"] + k / F, n=1, vor=0)
            src = next(lese_roh(sv)); exp = next(lese_export(sv)); ges = gesicht(s)[k + s["vor"]]
            fr = overlay(mach(src, exp, ges, kout), kout)
            out = ARB + "/%s_split_%s_bild_%05.2f.jpg" % (name, version, t)
            cv2.imwrite(out, cv2.cvtColor(fr.clip(0, 255).astype(np.uint8), cv2.COLOR_RGB2BGR), [cv2.IMWRITE_JPEG_QUALITY, 90]); print(" ", out)
        return

    tonpfad = ton(name, segs, N, karte)
    ziel = b.ZIEL + "/%s Split %s.mp4" % (b.V[name]["titel"].replace(",", ""), version)
    aus = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "%dx%d" % (W, H), "-r", "30000/1001", "-i", "-",
                            "-i", tonpfad, "-c:v", "libx264", "-crf", "17", "-preset", "medium", "-pix_fmt", "yuv420p", "-colorspace", "bt709",
                            "-color_primaries", "bt709", "-color_trc", "bt709", "-c:a", "aac", "-b:a", "256k", "-movflags", "+faststart", ziel],
                           stdin=subprocess.PIPE)
    nr = 0; puffer = []; letztes = None
    def schreibe(fr):
        nonlocal nr, letztes
        fr = overlay(fr, nr); letztes_roh[0] = fr if nr == N - 1 else letztes_roh[0]
        aus.stdin.write(fr.clip(0, 255).astype(np.uint8).tobytes()); nr += 1
    letztes_roh = [None]
    for s in segs:
        ges = gesicht(s)
        for k, (src, exp) in enumerate(zip(lese_roh(s), lese_export(s))):
            kk = k - s["vor"]; kout = s["aus"] + kk
            fr = mach(src, exp, ges[k], kout)
            if kk < 0:                                            # Vorlauf: in die letzten Bilder des vorigen Stücks blenden (SF-08)
                al = (k + 1) / (s["vor"] + 1); a = puffer.pop(0); schreibe(a * (1 - al) + fr * al); continue
            puffer.append(fr)
            if len(puffer) > BLENDE: schreibe(puffer.pop(0))
        sys.stdout.write("."); sys.stdout.flush()
    for fr in puffer: schreibe(fr)
    # Endkarte (SF-10): letztes Bild weich und dunkel, Text weich herein
    basis = letztes_roh[0]
    for q in range(NK):
        t = q / F; u = ease(t / 0.6)
        hg = cv2.GaussianBlur(cv2.resize(basis, (W // 4, H // 4), interpolation=cv2.INTER_AREA), (0, 0), 1 + 9 * u)
        hg = cv2.resize(hg, (W, H), interpolation=cv2.INTER_CUBIC) * (1 - 0.78 * u)
        hg = basis * (1 - min(t / 0.25, 1)) + hg * min(t / 0.25, 1)
        ein = ease((t - 0.15) / 0.55); ein2 = ease((t - 0.45) / 0.55)
        lege(hg, weich(cta, 12 * (1 - ein), ein), 800 + int(16 * (1 - ein)))
        lege(hg, weich(klein, 10 * (1 - ein2), ein2), 800 + cta[0].shape[0] + 34 + int(12 * (1 - ein2)))
        if q >= NK - 9: hg = hg * ((NK - q) / 10)                 # zum Schluss in Schwarz
        aus.stdin.write(hg.clip(0, 255).astype(np.uint8).tobytes()); nr += 1
    aus.stdin.close(); aus.wait()
    print("\n  ->", ziel, nr, "Bilder (Soll %d)" % (N + NK))
    return ziel


if __name__ == "__main__":
    args = sys.argv[1:]
    version = args[args.index("--version") + 1] if "--version" in args else "v5"
    bilder = [float(x) for x in args[args.index("--bild") + 1].split(",")] if "--bild" in args else None
    for n in [a for a in args if a in b.V]: baue(n, version, bilder)
