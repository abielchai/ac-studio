"""Findet die Stellen des fertigen YouTube-Videos im ungeschnittenen Rohmaterial (03.12.2026).
Vergleich über den Ton: Hüllkurven in 16 Frequenzbändern (10 ms), normierte Kreuzkorrelation.
Für jedes Stück eines Shorts (Videosekunden des Longforms) entsteht eine Liste von Teilen mit festem Versatz
(Longform-Zeit + Versatz = Rohzeit). Wechselt der Versatz innerhalb eines Stücks, war dort im Longform ein Schnitt
(z. B. ein herausgeschnittener Versprecher); die Rohfassung schneidet an derselben Stelle.

Aufruf: python roh_abgleich.py <rohdatei mit Ton> [name ...]   -> arbeit/roh_teile.json
"""
import json, os, subprocess, sys
import numpy as np

AD = os.path.dirname(os.path.abspath(__file__))
SR, HOP = 8000, 80                       # 100 Merkmale je Sekunde
STIMME = "/Volumes/X10 PRO/Agentur Consulting/03. YouTube/01 - 26 Agenturen geholfen/HyperFrames/assets/stimme.wav"
SHORTS = os.path.expanduser("~/Agentur Consulting/YouTube/02 - Shorts/arbeit")
JSONS = {"intro": "intro_v1", "anrufe": "anrufe_v4", "ki": "ki_v4", "branding": "branding_v4", "sales": "sales_v4"}


def ton(pfad, spur=None):
    cmd = ["ffmpeg", "-v", "error", "-i", pfad] + (["-map", spur] if spur else []) + ["-ac", "1", "-ar", str(SR), "-f", "f32le", "-"]
    return np.frombuffer(subprocess.run(cmd, capture_output=True, check=True).stdout, np.float32)


def merkmale(x):
    n = (len(x) - 256) // HOP
    idx = np.arange(256)[None, :] + HOP * np.arange(n)[:, None]
    S = np.abs(np.fft.rfft(x[idx] * np.hanning(256), axis=1))          # 129 Bins, 0–4 kHz
    kanten = np.unique(np.round(np.geomspace(2, 128, 17)).astype(int))
    B = np.stack([S[:, a:b].sum(1) for a, b in zip(kanten[:-1], kanten[1:])], 1)
    L = np.log(B + 1e-4)
    D = np.diff(L, axis=0, prepend=L[:1])                               # Einsätze machen die Spitze scharf
    M = np.concatenate([L, 2 * D], 1)
    return ((M - M.mean(0)) / (M.std(0) + 1e-6)).astype(np.float32)


def suche(R, Wn, lo=0, hi=None):
    """normierte Kreuzkorrelation von Wn (L x B) in R[lo:hi]; liefert (Versatz in Merkmalen, Wert)."""
    hi = len(R) if hi is None else min(hi, len(R)); lo = max(0, lo)
    Rs = R[lo:hi]; L = len(Wn)
    if len(Rs) < L: return lo, -1.0
    n = 1 << int(np.ceil(np.log2(len(Rs) + L)))
    num = np.fft.irfft(np.fft.rfft(Rs, n, axis=0) * np.conj(np.fft.rfft(Wn, n, axis=0)), n, axis=0).sum(1)[:len(Rs) - L + 1]
    e = np.concatenate([[0], np.cumsum((Rs ** 2).sum(1))]); den = np.sqrt(np.maximum(e[L:] - e[:-L], 1e-6))
    c = num / den
    k = int(np.argmax(c)); return lo + k, float(c[k])


def fenster(M, a, L):
    W = M[a:a + L]; W = W - W.mean(0); return W / (np.linalg.norm(W) + 1e-6)


def teile(Lf, R, t0, t1, schritt=10, L=150):
    """Versatz je 0,1 s im Longform-Abschnitt [t0, t1]; daraus Teile mit festem Versatz."""
    a0, a1 = int(t0 * 100), int(t1 * 100)
    pos = list(range(a0, max(a0 + 1, a1 - L + 1), schritt)) + [max(a0, a1 - L)]
    off, wert, vor = [], [], None
    for p in pos:
        W = fenster(Lf, p, L)
        if vor is not None:
            k, c = suche(R, W, p + vor - 1500, p + vor + 1500 + L)
            if c < 0.55: k, c = suche(R, W)
        else:
            k, c = suche(R, W)
        off.append(k - p); wert.append(c); vor = k - p
    off = np.array(off); wert = np.array(wert)
    # Gruppen gleichen Versatzes (±3 Merkmale = 30 ms)
    gruppen = [[0]]
    for i in range(1, len(off)):
        (gruppen[-1].append(i) if abs(off[i] - off[gruppen[-1][-1]]) <= 3 else gruppen.append([i]))
    gruppen = [g for g in gruppen if len(g) >= 2 or len(gruppen) == 1]
    erg = []
    for gi, g in enumerate(gruppen):
        o = int(np.median(off[g]))
        erg.append(dict(off=o / 100.0, wert=round(float(np.median(wert[g])), 3), von=pos[g[0]], bis=pos[g[-1]] + L))
    # Grenze zwischen zwei Teilen fein: in 0,2-s-Fenstern prüfen, welcher Versatz besser passt
    for A, B_ in zip(erg[:-1], erg[1:]):
        lo, hi = B_["von"], A["bis"]
        if hi <= lo: lo, hi = A["bis"] - L, B_["von"] + L
        best, bt = -1e9, (lo + hi) // 2
        for t in range(max(a0, lo - 20), min(a1, hi + 20)):
            sa = sum(float((fenster(Lf, u, 20) * fenster(R, u + int(A["off"] * 100), 20)).sum()) for u in range(max(a0, t - 40), t, 10))
            sb = sum(float((fenster(Lf, u, 20) * fenster(R, u + int(B_["off"] * 100), 20)).sum()) for u in range(t, min(a1, t + 40), 10))
            if sa + sb > best: best, bt = sa + sb, t
        A["bis"] = B_["von"] = bt
    erg[0]["von"] = a0; erg[-1]["bis"] = a1
    return [dict(lf_von=e["von"] / 100, lf_bis=e["bis"] / 100, versatz=e["off"], wert=e["wert"]) for e in erg]


if __name__ == "__main__":
    roh = sys.argv[1]; namen = sys.argv[2:] or list(JSONS)
    print("lese Ton …", flush=True)
    Lf = merkmale(ton(STIMME)); R = merkmale(ton(roh))
    print("Longform %.0f s, Roh %.0f s" % (len(Lf) / 100, len(R) / 100), flush=True)
    ziel = SHORTS + "/roh_teile.json"
    alle = json.load(open(ziel)) if os.path.exists(ziel) else {}
    for name in namen:
        J = json.load(open("%s/%s.json" % (SHORTS, JSONS[name])))
        F = 30000 / 1001; alle[name] = []
        for s in J["segs"]:
            t0 = s["ab"] - s["vorlauf"] / F; t1 = s["ab"] + s["bilder"] / F
            tl = teile(Lf, R, t0, t1)
            alle[name].append(dict(ab=s["ab"], bilder=s["bilder"], vorlauf=s["vorlauf"], text=s["text"], teile=tl))
            print("%s %.2f–%.2f:" % (name, t0, t1), "; ".join("%.2f–%.2f → Roh +%.2f (%.2f)" % (x["lf_von"], x["lf_bis"], x["versatz"], x["wert"]) for x in tl), flush=True)
    json.dump(alle, open(ziel, "w"), indent=1, ensure_ascii=False)
    print("->", ziel)
