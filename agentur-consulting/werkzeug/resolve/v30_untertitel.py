# -*- coding: utf-8 -*-
"""Untertitel einer v30-Ad als Grafik (02.12.2026; Zeilenbau aus captions27.py, Wort-Hervorhebung aus captions31.py). Braucht KEIN Resolve.
   python v30_untertitel.py <Ad> [--projekt <Name>] [--nur-plan]
Liest Ads v30/<Projekt>/plan.json -> `untertitel`: [{"ab": 300, "bis": 900, "art": "hell", "y": 1040}, …]   (Timeline-Bilder, bis ausschließend)
   art "hell"   = Zeile grau #8E8E93, gesprochenes Wort #F5F5F7   (auf Video)
   art "dunkel" = Zeile grau #A6A6AC, gesprochenes Wort #1D1D1F   (auf heller Fläche)
   y            = Mitte der Zeile in Pixeln von oben (Standard 1040; über der Instagram-Leiste bleiben: höchstens etwa 1240)
AUSSERHALB der Bereiche gibt es keine Untertitel (dort trägt die Schrift der Komposition den Text).
Zeilen: SF Pro Semibold 50 px, EINE Zeile, höchstens 26 Zeichen, kein Schatten, kein Balken; die Zeile steht und wechselt hart; ein Wort wird hell,
sobald es gesprochen wird. Eine Zeile überschreitet nie eine Bereichsgrenze. Wörter: schnitt/<Ad> v24.json (A01: v19), Stotter-Wörter bereinigt.
Ausgabe: Grafik/v30/<Projekt>/untertitel_<Projekt>_<HHMM>.mov (ProRes 4444 mit Alpha, ganze Länge der Ad); Name + Zeilen -> stand.json
(`untertitel_datei`, `untertitel_zeilen`). `--nur-plan` druckt nur die Zeilen (zum Prüfen der Umbrüche), rendert nichts."""
import os, sys, json, subprocess
import numpy as np
from PIL import Image, ImageDraw, ImageFont
import v30_basis as G
PX, MAXZ, SS = 50, 26, 3
FARBEN = dict(hell=((0x8E, 0x8E, 0x93), (0xF5, 0xF5, 0xF7)), dunkel=((0xA6, 0xA6, 0xAC), (0x1D, 0x1D, 0x1F)))     # (Zeile grau, gesprochenes Wort)


def schrift(px):
    f = ImageFont.truetype("/System/Library/Fonts/SFNS.ttf", int(px))
    achsen = [a["name"] if isinstance(a["name"], str) else a["name"].decode() for a in f.get_variation_axes()]; werte = []
    for a, ax in zip(achsen, f.get_variation_axes()):
        werte.append(600 if "eight" in a else (min(ax["maximum"], max(ax["minimum"], 28)) if "ptical" in a else ax["default"]))
    f.set_variation_by_axes(werte); return f


def bereiche(plan, N):
    bs = sorted(plan.get("untertitel") or [], key=lambda b: b["ab"]); fehler = []
    for b in bs:
        b.setdefault("y", 1040); b.setdefault("art", "hell")
        if b["art"] not in FARBEN: fehler.append(f"untertitel {b['ab']}: art {b['art']!r} gibt es nicht (hell | dunkel)")
        if not (0 <= b["ab"] < b["bis"] <= N): fehler.append(f"untertitel {b['ab']}–{b['bis']}: liegt nicht in 0–{N}")
        if not (60 <= b["y"] <= H_MAX): fehler.append(f"untertitel {b['ab']}: y {b['y']} außerhalb 60–{H_MAX}")
    for a, b in zip(bs, bs[1:]):
        if b["ab"] < a["bis"]: fehler.append(f"untertitel: Bereiche {a['ab']}–{a['bis']} und {b['ab']}–{b['bis']} überlappen")
    return bs, fehler
H_MAX = G.H - 60


def zeilen(ad, bs):
    """Zeilen aus den Wortzeiten: Sinnabschnitte (Satzzeichen, Pause über 12 Bilder, Bereichswechsel), lange Abschnitte in gleich lange Zeilen,
    ein kurzer Rest hängt an der Zeile davor. Jedes Wort gehört zu dem Bereich, in dem es BEGINNT; Wörter außerhalb entfallen."""
    def wo(f): return next((i for i, b in enumerate(bs) if b["ab"] <= f < b["bis"]), None)
    ws = [dict(w, b=wo(w["a"]), i=i) for i, w in enumerate(G.woerter(ad))]
    teile, akt = [], []
    for w in ws:
        if w["b"] is None:
            if akt: teile.append(akt); akt = []
            continue
        if akt and (akt[-1]["w"][-1] in ".,?!" or w["a"] - akt[-1]["e"] > 12 or akt[-1]["b"] != w["b"]):
            teile.append(akt); akt = []
        akt.append(w)
    if akt: teile.append(akt)
    txt = lambda t: " ".join(w["w"] for w in t)
    i = 1
    while i < len(teile):                                           # kurzen Rest anhängen (nur direkt aufeinanderfolgende Wörter im selben Bereich)
        v, t = teile[i - 1], teile[i]
        if len(txt(t)) <= 8 and v[0]["b"] == t[-1]["b"] and t[0]["i"] == v[-1]["i"] + 1 and t[0]["a"] - v[-1]["e"] < 40 and v[-1]["w"][-1] not in ".?!":
            teile[i - 1] = v + t; del teile[i]
        else: i += 1
    def versuch(t, n):                                              # Abschnitt in n etwa gleich lange Zeilen
        rest, zs = list(t), []
        for k in range(n, 0, -1):
            if k == 1: zs.append(rest); break
            ziel = len(txt(rest)) / k; z = [rest[0]]
            for w in rest[1:len(rest) - (k - 1)]:
                if len(txt(z)) + 1 + len(w["w"]) > MAXZ or len(txt(z)) + (1 + len(w["w"])) / 2 > ziel: break
                z.append(w)
            zs.append(z); rest = rest[len(z):]
        return zs
    out = []
    for t in teile:
        n = -(-len(txt(t)) // MAXZ)
        while True:                                                 # keine Zeile über 26 Zeichen (ein einzelnes längeres Wort steht allein)
            zs = versuch(t, n)
            if all(len(txt(z)) <= MAXZ or len(z) == 1 for z in zs) or n >= len(t): break
            n += 1
        out += zs
    Z = [dict(text=txt(z), a=z[0]["a"], e=z[-1]["e"], b=z[0]["b"], ws=[dict(w=w["w"], a=w["a"]) for w in z]) for z in out]
    for z, n in zip(Z, Z[1:] + [None]):                             # stehen lassen bis zur nächsten Zeile, wenn die Lücke kurz ist; nie über die Bereichsgrenze
        ende = z["e"] + 6
        if n and n["a"] - z["e"] < 18: ende = n["a"]
        z["e"] = min(ende, bs[z["b"]]["bis"])
        if n: z["e"] = min(z["e"], max(n["a"], z["a"]))
        z["y"], z["art"] = bs[z["b"]]["y"], bs[z["b"]]["art"]
    return [z for z in Z if z["e"] - z["a"] >= 3]


def bild(z, f, n):
    im = Image.new("RGBA", (G.W * SS, 80 * SS), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    grau, an_farbe = FARBEN[z["art"]]; x0 = G.W * SS / 2 - f.getlength(z["text"]) / 2; vor = ""
    for w in z["ws"]:
        d.text((x0 + f.getlength(vor), 40 * SS), w["w"], font=f, fill=(an_farbe if n >= w["a"] else grau) + (255,), anchor="lm"); vor += w["w"] + " "
    return np.array(im.resize((G.W, 80), Image.LANCZOS))


def rechne(ad, projekt=None, nur_plan=False):
    P = G.Projekt(ad, projekt).anlegen(); N = P.laenge(); plan = P.plan()
    bs, fehler = bereiche(plan, N)
    if fehler: raise SystemExit("plan.json, Untertitel:\n  " + "\n  ".join(fehler))
    Z = zeilen(ad, bs); f = schrift(PX * SS)
    for z in Z:
        z["breite"] = int(f.getlength(z["text"]) / SS) + 1
        if z["breite"] > 1000: print(f"   ACHTUNG Zeile breiter als 1000 px ({z['breite']}): {z['text']}")
    print(f"{P.name}: {len(Z)} Zeilen in {len(bs)} Bereichen (außerhalb keine Untertitel)")
    for z in Z: print(f"  {z['a']:5d}–{z['e']:5d}  {z['a'] / G.FPS:6.2f} s  y{z['y']:4d} {z['art']:6}  {z['text']}")
    if nur_plan: return None
    name = f"untertitel_{P.name}_{G.hhmm()}"; k = 0
    while os.path.exists(os.path.join(P.grafik, name + ("" if not k else "bcdefghij"[k - 1]) + ".mov")): k += 1          # nie einen vorhandenen Namen überschreiben (Resolve zeigt sonst die alte Fassung)
    ziel = os.path.join(P.grafik, name + ("" if not k else "bcdefghij"[k - 1]) + ".mov")
    pr = subprocess.Popen([G.FF, "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgba", "-s", f"{G.W}x{G.H}", "-r", "30000/1001", "-i", "-",
                           "-c:v", "prores_ks", "-profile:v", "4444", "-pix_fmt", "yuva444p10le", "-vendor", "apl0", "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709", ziel], stdin=subprocess.PIPE)
    leer = np.zeros((G.H, G.W, 4), np.uint8); leer_b = leer.tobytes(); cache = (None, None)
    for n in range(N):
        z = next((z for z in Z if z["a"] <= n < z["e"]), None)
        if z is None: pr.stdin.write(leer_b); continue
        key = (z["a"], sum(1 for w in z["ws"] if n >= w["a"]))
        if cache[0] != key:
            b = leer.copy(); b[z["y"] - 40:z["y"] + 40] = bild(z, f, n); cache = (key, b.tobytes())
        pr.stdin.write(cache[1])
    pr.stdin.close(); pr.wait()
    nb = G.bildzahl(ziel); assert nb == N, f"Untertitel-Datei hat {nb} Bilder statt {N}"
    P.merke(untertitel_plan=[dict(ab=b["ab"], bis=b["bis"], art=b["art"], y=b["y"]) for b in bs], untertitel_datei=os.path.basename(ziel), untertitel_zeilen=[{k: z[k] for k in ("text", "a", "e", "y", "art", "ws")} for z in Z])
    print(f"fertig: {ziel} ({nb} Bilder) -> stand.json untertitel_datei")
    return ziel


if __name__ == "__main__":
    frei, opt = G.argumente()
    if len(frei) != 1: raise SystemExit(__doc__)
    rechne(frei[0], opt.get("projekt"), bool(opt.get("nur-plan")))
