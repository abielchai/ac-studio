"""Farbabgleich Mac-Render -> PC-Render (30.11.2026).
Auf dem Mac fehlt die LUT "WAHLA VFX/LUTS - WVFX (9).cube" aus Abiels A-Roll-Grade. Für drei Bereiche gibt es dieselben Bilder
einmal vom PC (mit LUT: roh_zitat/roh_ki/roh_mio) und einmal vom Mac (ohne: roh_t_*). Daraus wird eine 3D-LUT gerechnet,
die den Mac-Render auf den PC-Look bringt, und an Bildern geprüft, die nicht in die Rechnung eingegangen sind.
  python reels_farbe.py          rechnet arbeit/mac_nach_pc.cube und druckt die Abweichungen
"""
import os, subprocess, sys
import numpy as np
from scipy import sparse
from scipy.sparse.linalg import lsqr

P = "/Volumes/My Passport/Agentur Consulting/03. YouTube/01 - 26 Agenturen geholfen/Export/Shorts/roh"
A = os.path.expanduser("~/Agentur Consulting/YouTube/01 - Reels/arbeit")
PAARE = {"zitat": 5.4, "ki": 8.0, "mio": 5.3}        # mio nur bis vor die B-Roll (ab Bild 162, dort gibt es keinen Unterschied)
N = 25                                    # Gitterpunkte je Achse
BW, BH = 480, 270


def bilder(datei, dauer, schritt=6):
    """Nur die rechten 45 % des Bilds (dort liegt keine Grafik, die in beiden Renders gleich wäre). Jedes schritt-te Bild, flächig auf 480x270 verkleinert (mittelt Rauschen), als float 0..1."""
    pr = subprocess.run(["ffmpeg", "-v", "error", "-t", "%.3f" % dauer, "-i", datei, "-vf", "select='not(mod(n,%d))',crop=iw*0.45:ih:iw*0.55:0,scale=%d:%d:flags=area" % (schritt, BW, BH),
                         "-fps_mode", "passthrough", "-f", "rawvideo", "-pix_fmt", "rgb48le", "-"], stdout=subprocess.PIPE, check=True)
    return np.frombuffer(pr.stdout, np.uint16).reshape(-1, BH, BW, 3).astype(np.float64) / 65535


def gewichte(x):
    """Trilineare Gewichte der Punkte x (n,3) im NxNxN-Gitter als dünne Matrix."""
    g = np.clip(x, 0, 1) * (N - 1); i0 = np.minimum(g.astype(int), N - 2); f = g - i0
    n = len(x); zeilen, spalten, werte = [], [], []
    for dr in (0, 1):
        for dg in (0, 1):
            for db in (0, 1):
                w = (f[:, 0] if dr else 1 - f[:, 0]) * (f[:, 1] if dg else 1 - f[:, 1]) * (f[:, 2] if db else 1 - f[:, 2])
                zeilen.append(np.arange(n)); spalten.append(((i0[:, 0] + dr) * N + i0[:, 1] + dg) * N + i0[:, 2] + db); werte.append(w)
    return sparse.csr_matrix((np.concatenate(werte), (np.concatenate(zeilen), np.concatenate(spalten))), shape=(n, N ** 3))


def glaette():
    """Zweite Differenzen entlang jeder Achse: hält das Gitter glatt und setzt es dort fort, wo keine Daten liegen."""
    idx = np.arange(N ** 3).reshape(N, N, N); bl = []
    for ax in range(3):
        a = np.take(idx, range(0, N - 2), ax).ravel(); b = np.take(idx, range(1, N - 1), ax).ravel(); c = np.take(idx, range(2, N), ax).ravel()
        m = len(a); bl.append(sparse.csr_matrix((np.r_[np.ones(m), -2 * np.ones(m), np.ones(m)], (np.r_[np.arange(m)] .repeat(1).tolist() * 3, np.r_[a, b, c])), shape=(m, N ** 3)))
    return sparse.vstack(bl)


def rechne(namen, lam=0.6):
    X = np.concatenate([bilder(os.path.join(A, "roh_t_%s.mov" % n), PAARE[n]).reshape(-1, 3) for n in namen])
    Y = np.concatenate([bilder(os.path.join(P, "roh_%s.mov" % n), PAARE[n]).reshape(-1, 3) for n in namen])
    rng = np.random.RandomState(1); wahl = rng.choice(len(X), min(len(X), 600000), replace=False); X, Y = X[wahl], Y[wahl]
    Wm = gewichte(X); G = glaette() * lam * np.sqrt(len(X) / N ** 3)
    M = sparse.vstack([Wm, G]).tocsr()
    gitter = np.stack(np.meshgrid(*[np.linspace(0, 1, N)] * 3, indexing="ij"), -1).reshape(-1, 3)
    lut = np.zeros((N ** 3, 3))
    for k in range(3):                              # gelöst wird die Abweichung von der Identität
        r = np.r_[Y[:, k] - X[:, k], np.zeros(G.shape[0])]
        lut[:, k] = gitter[:, k] + lsqr(M, r, atol=1e-7, btol=1e-7, iter_lim=400)[0]
    return np.clip(lut, 0, 1)


def wende_an(lut, x):
    return gewichte(x.reshape(-1, 3)) @ lut


def schreibe(lut, pfad):
    L = lut.reshape(N, N, N, 3)
    with open(pfad, "w") as f:
        f.write('TITLE "Mac-Render nach PC-Render (YT01, ersetzt die fehlende WVFX 9)"\nLUT_3D_SIZE %d\n' % N)
        for b in range(N):
            for g in range(N):
                for r in range(N): f.write("%.6f %.6f %.6f\n" % tuple(L[r, g, b]))


def pruefe(lut, name):
    X = bilder(os.path.join(A, "roh_t_%s.mov" % name), PAARE[name], 12); Y = bilder(os.path.join(P, "roh_%s.mov" % name), PAARE[name], 12)
    Z = wende_an(lut, X).reshape(X.shape)
    haut = (Y[..., 0] > Y[..., 1] * 1.15) & (Y[..., 1] > Y[..., 2] * 1.05) & (Y[..., 0] > 0.25)       # grob: Hauttöne im Zielbild
    f = lambda a: 255 * np.abs(a - Y)
    print("  %-6s ohne Abgleich: mittel %.2f (Haut %.2f)  |  mit: mittel %.2f, 99 %% unter %.2f, Haut mittel %.2f, Haut-Versatz RGB %s" % (
        name, f(X).mean(), f(X)[haut].mean(), f(Z).mean(), np.percentile(f(Z), 99), f(Z)[haut].mean(),
        np.round(255 * (Z - Y)[haut].mean(0), 2)))


if __name__ == "__main__":
    print("Gegenprobe (gerechnet ohne den geprüften Bereich), Abweichung in Stufen von 255:")
    for test in PAARE:
        pruefe(rechne([n for n in PAARE if n != test]), test)
    lut = rechne(list(PAARE)); schreibe(lut, os.path.join(A, "mac_nach_pc.cube"))
    print("Alle drei Bereiche zusammen:")
    for n in PAARE: pruefe(lut, n)
    print("->", os.path.join(A, "mac_nach_pc.cube"))
