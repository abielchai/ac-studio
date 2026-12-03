"""Split-Shorts v7 (Abiel 03.12.2026 nachts; Stilbuch SF-06 ergänzt).
Wie shorts_split_bau.py (Split/Vollbild, Hook, Untertitel, Endkarte), aber:
- Talking Head aus dem UNGESCHNITTENEN Kamera-Material mit Abiels Grade: arbeit/roh_gegradet_4k.mov (Resolve-Timeline
  „Shorts YT02 Roh gegradet (nur zum Rendern)“, 3840x2160), an denselben Stellen wie im Longform (roh_teile.json, Lage roh_render_lage.json).
  Gesichtsspur gesicht_rohgrade.json (Vision, jedes 3. Bild).
- Oberes Feld nur die Grafik: Export-Bild mit dem Alpha der Grafikspur auf dunklen Grund gelegt (oben = Export·α + Grund·(1−α)),
  so erscheint dort nie Sprecher oder der Raum. Blendet die Grafik im Longform aus, bleibt ihr letztes volles Bild stehen;
  kommt die nächste, blendet sie über das gehaltene Bild.
- Endkarte: Stimme „Kommentier „Link“ – und du bekommst das ganze Video.“ (ohne „einfach“, „Link“ nach 0,56 s), setzt 0,1 s nach Kartenbeginn ein, Text sofort.
Aufruf: python shorts_split2_bau.py <name ...> [--version v7] [--bild t1,t2,...]
"""
import json, os, subprocess, sys
import numpy as np, cv2
AD = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AD)
_argv = sys.argv; sys.argv = [sys.argv[0]]
import shorts_split_bau as sp
sys.argv = _argv
from shorts_split_bau import b, m, W, H, F, QW, QH, NAHT, HG, BLENDE, RAMPE, HOOK, EINBLENDEN, ease, lege, weich

ARB = sp.ARB
ROHG = ARB + "/roh_gegradet_4k.mov"
TEILE = json.load(open(ARB + "/roh_teile.json"))
LAGE = json.load(open(ARB + "/roh_render_lage.json"))
SPUR = ARB + "/gesicht_rohgrade.json"
sp.CTA_STIMME = ARB + "/cta_stimme2.wav"
STIMME_AB = 0.10           # s nach Kartenbeginn


def render_bild(rf):
    for x in LAGE:
        if x["roh_von"] <= rf < x["roh_von"] + x["dauer"]: return x["tl_von"] + rf - x["roh_von"]
    raise ValueError("Rohbild %d nicht im Render" % rf)


def bildstuecke(name, segs):
    """Teilstücke fürs Bild: an Schnitten innerhalb eines Longform-Stücks (anderer Versatz im Rohmaterial) eigene Naht mit Blende."""
    out = []
    for n, (s, T) in enumerate(zip(segs, TEILE[name])):
        assert abs(T["ab"] - s["t0"]) < 0.002 and T["bilder"] == s["n"], (name, n, T["ab"], s["t0"], T["bilder"], s["n"])
        k = 0
        for i, tl in enumerate(T["teile"]):
            ende = s["n"] if i == len(T["teile"]) - 1 else max(k + 1, round((tl["lf_bis"] - s["t0"]) * F))
            if ende <= k: continue
            vor = BLENDE if (n > 0 or i > 0) else 0
            rf0 = round((s["t0"] + k / F + tl["versatz"]) * F)
            r0 = render_bild(rf0 - vor); assert render_bild(rf0 + ende - k - 1) == r0 + vor + ende - k - 1, "Render nicht durchgehend"
            out.append(dict(t0=s["t0"] + k / F, n=ende - k, vor=vor, aus=s["aus"] + k, r0=r0))
            k = ende
    return out


_spur = None
def gesicht(bs):
    """(cx, cy, g) in 4K-Pixeln je Bild k = -vor .. n-1; Größe und Höhe fest je Teilstück, x stark geglättet."""
    global _spur
    if _spur is None:
        R = json.load(open(SPUR))
        A = np.array([r[:3] if r and r[0] is not None else [np.nan] * 3 for r in R], float)
        idx = np.arange(len(A)); ok = ~np.isnan(A[:, 0])
        _spur = np.stack([np.interp(idx, idx[ok], A[ok, c]) for c in range(3)], 1)
    r0 = bs["r0"]; nn = bs["n"] + bs["vor"]
    i0, i1 = r0 // 3, min((r0 + nn) // 3 + 2, len(_spur))
    X = _spur[i0:i1]
    x = X[:, 0]
    if np.percentile(x, 95) - np.percentile(x, 5) < 0.012: xs = np.full(len(x), np.median(x))
    else:
        xm = np.array([np.median(x[max(0, k - 4):k + 5]) for k in range(len(x))])
        pad = np.pad(xm, 12, mode="edge"); ker = np.exp(-0.5 * (np.arange(-12, 13) / 5.0) ** 2); ker /= ker.sum()
        xs = np.convolve(pad, ker, "valid")
    y, g = np.median(X[:, 1]), np.median(X[:, 2])
    return [(float(np.interp((r0 + k) / 3.0 - i0, np.arange(len(xs)), xs)) * QW, y * QH, g * QW) for k in range(nn)]


def lese(pfad, f0, n, w, h, fmt="rgb24", vf=None):
    kan = 3 if fmt == "rgb24" else 1
    cmd = ["ffmpeg", "-v", "error", "-ss", "%.5f" % (max(f0, 0) / F), "-i", pfad, "-frames:v", str(n)] + (["-vf", vf] if vf else []) + \
          ["-f", "rawvideo", "-pix_fmt", fmt, "-"]
    p = subprocess.Popen(cmd, stdout=subprocess.PIPE); letztes = None; gr = w * h * kan
    for _ in range(n):
        r = p.stdout.read(gr)
        if len(r) == gr: letztes = np.frombuffer(r, np.uint8).reshape((h, w, 3) if kan == 3 else (h, w))
        yield letztes
    p.stdout.close(); p.wait()


def lese_alpha(f0, n):
    return lese(sp.GRAFIK, f0, n, 1920, 1080, "gray", "format=yuva444p,alphaextract")


# ---------------------------------------------------------------- oberes Feld
def staerke_lesen(segs, N):
    """Zahl voll deckender Pixel (Schrift, Bilder) links je Ausgabebild; die dunkle Fläche (α ~0,85) zählt nicht."""
    st = np.zeros(N)
    for s in segs:
        r = subprocess.run(["ffmpeg", "-v", "error", "-ss", "%.5f" % s["t0"], "-i", sp.GRAFIK, "-frames:v", str(s["n"]), "-vf",
                            "scale=384:216,format=yuva444p,alphaextract", "-f", "rawvideo", "-pix_fmt", "gray", "-"], capture_output=True, check=True)
        a = (np.frombuffer(r.stdout, np.uint8).reshape(-1, 216, 384)[:, :, :180] > 235).sum((1, 2)).astype(float)
        st[s["aus"]:s["aus"] + len(a)] = a
        if len(a) < s["n"]: st[s["aus"] + len(a):s["aus"] + s["n"]] = a[-1]
    return st


def plan_oben(boxen, st, md, N):
    """je Ausgabebild: None (kein Grafik-Feld) | ("live", box) | ("halt", kh, box_kh) | ("ueber", kh, box_kh, box, w)."""
    plan = [None] * N; vor = None
    for z0, z1, *bx in boxen:
        box = (z0, z1) + tuple(bx); P = st[z0:z1].max()
        if (z1 - z0 < 15 or P <= 0) and vor is not None and vor[2] == z0:     # nur kurz aufblitzende Grafik: vorige gehalten lassen
            for k in range(z0, z1): plan[k] = ("halt", vor[0], vor[1])
            e = z1
            while e < N and md[e] == 0 and e < z1 + RAMPE + 2: plan[e] = ("halt", vor[0], vor[1]); e += 1
            vor = (vor[0], vor[1], z1); continue
        ruhig = lambda k: k - 4 >= z0 and abs(st[k] - st[k - 4]) <= 0.03 * P            # Bild steht (nicht mitten im Ein-/Ausblenden)
        voll = [k for k in range(z0, z1) if st[k] >= 0.9 * P and ruhig(k)] or [k for k in range(z0, z1) if st[k] >= 0.9 * P]; kl = voll[-1]
        kr = next(k for k in range(z0, z1) if st[k] >= 0.15 * P)      # ab hier kommt die neue Grafik sichtbar
        for k in range(z0, z1):
            if k < kr + 10 and vor is not None and vor[2] == z0:      # über das gehaltene Bild der vorigen Grafik blenden
                plan[k] = ("ueber", vor[0], vor[1], box, ease((k - kr + 1) / 11) if k >= kr else 0.0)
            elif k <= kl: plan[k] = ("live", box)
            else: plan[k] = ("halt", kl, box)
        vor = (kl, box, z1)
        e = z1                                                    # Rampe hinaus ins Vollbild: letztes volles Bild halten
        while e < N and md[e] == 0 and e < z1 + RAMPE + 2: plan[e] = ("halt", kl, box); e += 1
    return plan


def oben_live(exp, alph, box):
    M, mk, s = sp.grafik_lage(box)
    a = alph.astype(np.float32)[..., None] / 255
    bild = exp.astype(np.float32) * a + HG * (1 - a)
    gb = cv2.warpAffine(bild, M, (W, NAHT), flags=cv2.INTER_LANCZOS4 if s > 1 else cv2.INTER_AREA, borderValue=HG.tolist())
    return gb * mk + HG * (1 - mk)


_halt = {}
def oben_gehalten(kh, box, lf_zeit):
    if kh not in _halt:
        f = round(lf_zeit(kh) * F)
        exp = next(lese(sp.EXPORT, f, 1, 1920, 1080)); alph = next(lese_alpha(f, 1))
        _halt[kh] = oben_live(exp, alph, box)
    return _halt[kh]


def zusammen(src, top, ges, p):
    cx, cy, g = ges
    al, yd = sp.alex_ebene(src, cx, cy, g, p)
    out = al.astype(np.float32)
    if p > 0.001:
        if top is None: top = np.broadcast_to(HG, (NAHT, W, 3))
        oy = int(round(yd - NAHT)); a, e = max(oy, 0), int(round(yd))
        if e > a:
            out[a:e] = top[a - oy:e - oy]
            kante = min(48, e - a)
            w = np.linspace(0, 1, kante, dtype=np.float32)[:, None, None]; w = w * w * (3 - 2 * w)
            out[e - kante:e] = top[e - kante - oy:e - oy] * (1 - w) + al[e - kante:e].astype(np.float32) * w
    return out


# ---------------------------------------------------------------- Ton (Stimme der Karte früher)
def ton(name, segs, N, karte):
    ziel = ARB + "/ton_%s_split2.wav" % name; fc = ""; dauer = N / F + karte
    for k, s in enumerate(segs):
        fc += "[0:a]atrim=%.4f:%.4f,asetpts=PTS-STARTPTS,afade=t=in:d=0.012,afade=t=out:st=%.4f:d=0.02[s%d];" % (s["t0"], s["t0"] + s["n"] / F, s["n"] / F - 0.02, k)
    fc += "".join("[s%d]" % k for k in range(len(segs))) + "concat=n=%d:v=0:a=1,apad=whole_dur=%.3f[st];" % (len(segs), dauer)
    fc += "[1:a]atrim=%.3f:%.3f,asetpts=PTS-STARTPTS,volume=-2dB,afade=t=in:d=0.3,afade=t=out:st=%.3f:d=1.2[mu];" % (segs[0]["t0"], segs[0]["t0"] + dauer, dauer - 1.2)
    fc += "[2:a]adelay=%d:all=1,apad=whole_dur=%.3f[cta];[st][cta]amix=inputs=2:normalize=0[st2];" % (round((N / F + STIMME_AB) * 1000), dauer)
    fc += "[st2][mu]amix=inputs=2:normalize=0,loudnorm=I=-14:TP=-1.5:LRA=11[a]"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", b.STIMME, "-i", b.MUSIK, "-i", sp.CTA_STIMME, "-filter_complex", fc, "-map", "[a]",
                    "-ar", "48000", "-t", "%.3f" % dauer, ziel], check=True)
    return ziel


# ---------------------------------------------------------------- Bauen
def baue(name, version="v7", bilder=None):
    segs, N = sp.stuecke(name); bst = bildstuecke(name, segs)
    md, boxen = sp.modus(segs, N); p = sp.p_kurve(md); st = staerke_lesen(segs, N)
    plan = plan_oben(boxen, st, md, N)
    hk = round(HOOK * F); deck = np.ones(N)
    if plan[hk] is not None: deck[hk:hk + EINBLENDEN] = [ease((q + 1) / (EINBLENDEN + 1)) for q in range(min(EINBLENDEN, N - hk))]
    lf_zeit = lambda k: next(s["t0"] + (k - s["aus"]) / F for s in segs if s["aus"] <= k < s["aus"] + s["n"])
    ws = sp.woerter(segs); zeilen = sp.captions(ws, md)
    titel = m.textblock(m.TITEL[name], 1.25); titel = (titel[..., :3], titel[..., 3:] / 255.0)
    cta = m.textblock([[("Kommentiere „", "sf"), ("Link", "ny"), ("“", "sf")]], 1.2); cta = (cta[..., :3], cta[..., 3:] / 255.0)
    klein = m.textblock([[("und du bekommst das ganze Video", "klein")]], 1.15); klein = (klein[..., :3], klein[..., 3:] / 255.0)
    karte = sp.karten_dauer(); NK = round(karte * F)
    print("%s: %.1f s + Karte %.1f s, %d Stücke (%d Bildteile); Split %.0f %%; gehalten %d Bilder" % (
        name, N / F, karte, len(segs), len(bst), 100 * md.mean(), sum(1 for x in plan if x and x[0] == "halt")))
    json.dump(dict(dauer=N / F, karte=karte, modus=md.tolist(), zeilen=[(" ".join(t for t, _, _ in z), a, e) for z, a, e in zeilen],
                   plan=[x[0] if x else None for x in plan], bildteile=[dict(ab=round(s["t0"], 3), bilder=s["n"], vorlauf=s["vor"], render=s["r0"]) for s in bst]),
              open(ARB + "/%s_split_%s.json" % (name, version), "w"), ensure_ascii=False, indent=1)

    def top_fuer(kout, exp, alph):
        x = plan[min(max(kout, 0), N - 1)]
        if x is None: return None
        if x[0] == "live": t = oben_live(exp, alph, x[1])
        elif x[0] == "halt": t = oben_gehalten(x[1], x[2], lf_zeit)
        else: t = oben_gehalten(x[1], x[2], lf_zeit) * (1 - x[4]) + oben_live(exp, alph, x[3]) * x[4]
        d = deck[min(max(kout, 0), N - 1)]
        return t * d + HG * (1 - d) if d < 1 else t

    def mach(src, exp, alph, ges, kout):
        kout = max(kout, 0); pk = p[min(kout, N - 1)]
        top = top_fuer(kout, exp, alph) if pk > 0.001 else None
        if 0 < pk < 1:
            pv = p[max(kout - 1, 0)]
            return sum(zusammen(src, top, ges, pv + (pk - pv) * (q + 1) / 8) for q in range(8)) / 8
        return zusammen(src, top, ges, pk)

    def overlay(fr, kout):
        t = kout / F
        if t < HOOK:
            ein = ease((t - 0.05) / 0.5); aus_ = ease((t - (HOOK - 0.4)) / 0.4); d = ein * (1 - aus_)
            if d > 0.01: lege(fr, weich(titel, 14 * (1 - ein) + 10 * aus_, d), (sp.OBEN + NAHT - 40) // 2 - titel[0].shape[0] // 2 + int(18 * (1 - ein)))
        for z, a, e in zeilen:
            if a <= t < e:
                akt = max([q for q, (_, wa, _) in enumerate(z) if wa <= t] or [0])
                pp = p[min(kout, N - 1)]; y = sp.CAP_Y[0] * (1 - pp) + sp.CAP_Y[1] * pp
                lege(fr, sp.caption_bild(z, akt), int(round(y)) - 50, min(1.0, (t - a) * F / 3 + 0.34))
                break
        return fr

    if bilder:
        for t in bilder:
            kout = round(t * F)
            if kout >= N: continue
            s = max((x for x in bst if x["aus"] <= kout), key=lambda x: x["aus"]); k = kout - s["aus"]
            src = next(lese(ROHG, s["r0"] + s["vor"] + k, 1, QW, QH)); f = round((s["t0"] + k / F) * F)
            exp = next(lese(sp.EXPORT, f, 1, 1920, 1080)); alph = next(lese_alpha(f, 1))
            fr = overlay(mach(src, exp, alph, gesicht(s)[k + s["vor"]], kout), kout)
            out = ARB + "/%s_split_%s_bild_%05.2f.jpg" % (name, version, t)
            cv2.imwrite(out, cv2.cvtColor(fr.clip(0, 255).astype(np.uint8), cv2.COLOR_RGB2BGR), [cv2.IMWRITE_JPEG_QUALITY, 90]); print(" ", out)
        return

    tonpfad = ton(name, segs, N, karte)
    ziel = b.ZIEL + "/%s Split %s.mp4" % (b.V[name]["titel"].replace(",", ""), version)
    aus = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "%dx%d" % (W, H), "-r", "30000/1001", "-i", "-",
                            "-i", tonpfad, "-c:v", "libx264", "-crf", "17", "-preset", "medium", "-pix_fmt", "yuv420p", "-colorspace", "bt709",
                            "-color_primaries", "bt709", "-color_trc", "bt709", "-c:a", "aac", "-b:a", "256k", "-movflags", "+faststart", ziel],
                           stdin=subprocess.PIPE)
    zust = dict(nr=0, letztes=None); puffer = []
    def schreibe(fr):
        fr = overlay(fr, zust["nr"])
        if zust["nr"] == N - 1: zust["letztes"] = fr
        aus.stdin.write(fr.clip(0, 255).astype(np.uint8).tobytes()); zust["nr"] += 1
    for s in bst:
        ges = gesicht(s); f0 = round(s["t0"] * F) - s["vor"]; nn = s["n"] + s["vor"]
        for k, (src, exp, alph) in enumerate(zip(lese(ROHG, s["r0"], nn, QW, QH), lese(sp.EXPORT, f0, nn, 1920, 1080), lese_alpha(f0, nn))):
            kk = k - s["vor"]; kout = s["aus"] + kk
            fr = mach(src, exp, alph, ges[k], kout)
            if kk < 0:
                al = (k + 1) / (s["vor"] + 1); a = puffer.pop(0); schreibe(a * (1 - al) + fr * al); continue
            puffer.append(fr)
            if len(puffer) > BLENDE: schreibe(puffer.pop(0))
        sys.stdout.write("."); sys.stdout.flush()
    for fr in puffer: schreibe(fr)
    basis = zust["letztes"]
    for q in range(NK):
        t = q / F; u = ease(t / 0.45)
        hg = cv2.GaussianBlur(cv2.resize(basis, (W // 4, H // 4), interpolation=cv2.INTER_AREA), (0, 0), 1 + 9 * u)
        hg = cv2.resize(hg, (W, H), interpolation=cv2.INTER_CUBIC) * (1 - 0.78 * u)
        hg = basis * (1 - min(t / 0.2, 1)) + hg * min(t / 0.2, 1)
        ein = ease((t - 0.0) / 0.4); ein2 = ease((t - 0.3) / 0.5)          # „Link“ steht, bevor Sprecher es sagt (0,66 s)
        lege(hg, weich(cta, 12 * (1 - ein), ein), 800 + int(16 * (1 - ein)))
        lege(hg, weich(klein, 10 * (1 - ein2), ein2), 800 + cta[0].shape[0] + 34 + int(12 * (1 - ein2)))
        if q >= NK - 9: hg = hg * ((NK - q) / 10)
        aus.stdin.write(hg.clip(0, 255).astype(np.uint8).tobytes()); zust["nr"] += 1
    aus.stdin.close(); aus.wait()
    print("\n  ->", ziel, zust["nr"], "Bilder (Soll %d)" % (N + NK))


if __name__ == "__main__":
    args = sys.argv[1:]
    version = args[args.index("--version") + 1] if "--version" in args else "v7"
    bilder = [float(x) for x in args[args.index("--bild") + 1].split(",")] if "--bild" in args else None
    for n in [a for a in args if a in b.V]: baue(n, version, bilder)
