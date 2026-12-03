# -*- coding: utf-8 -*-
"""Vorschau eines B-Roll-Ausschnitts (02.12.2026): schreibt ein JPG 1080×1920, das genau den Hochformat-Ausschnitt zeigt, den v30_setze.py mit
diesen Werten legt (gleiche Formel: v30_basis.broll_lage). Zum Auswählen von B-Rolls und zum Einstellen von mitte_x/zoom. Braucht KEIN Resolve.
Das Material ist flach und ungegradet: das ist richtig so (Abiel gradet die B-Rolls selbst).
   python v30_brollbild.py <datei> <sekunde> [mitte_x] [zoom] [--tilt <px>] [--aus <ziel.jpg>] [--projekt <Name>] [--rahmen 0.85]
     --rahmen 0.85 zeichnet gelb ein, was nach Resolves Stabilisierung ungefähr übrig bleibt (Stabilize() schneidet enger; ohne Rahmen ist das JPG der genaue Ausschnitt)
     mitte_x  0–1, Standard 0.5 · zoom Standard 1.0 (= Bildhöhe füllt 1920) · --tilt: Bild um px nach oben (nur bei zoom > 1)
   Ziel ohne --aus: Ads v30/<Projekt>/brollbilder/<Datei>_<Sekunde>s_x<mitte>_z<zoom>.jpg  (ohne --projekt: Ads v30/_gemeinsam/brollbilder/)
   Mehrere Stellen auf einmal: Sekunden mit Komma, z. B. 4,8,12  -> je Sekunde ein JPG"""
import os, sys, re
import v30_basis as G

if __name__ == "__main__":
    frei, opt = G.argumente()
    tilt = float(opt.get("tilt") or 0)
    if len(frei) < 2: raise SystemExit(__doc__)
    datei = frei[0]; mx = float(frei[2]) if len(frei) > 2 else 0.5; zoom = float(frei[3]) if len(frei) > 3 else 1.0
    assert os.path.exists(datei), f"Datei fehlt: {datei}"
    ordner = os.path.join(G.ADS_ORDNER, opt.get("projekt") or "_gemeinsam", "brollbilder")
    for s in [float(x) for x in frei[1].split(",")]:
        kurz = re.sub(r"[^A-Za-z0-9._-]", "_", os.path.splitext(os.path.basename(datei))[0])
        ziel = opt.get("aus") or os.path.join(ordner, f"{kurz}_{s:g}s_x{mx:g}_z{zoom:g}" + (f"_t{tilt:g}" if tilt else "") + ("_rahmen" if opt.get("rahmen") else "") + ".jpg")
        L = G.broll_bild(datei, s, ziel, mx, zoom, tilt, float(opt["rahmen"]) if opt.get("rahmen") else None)
        print(f"{ziel}\n   Ausschnitt x {L['ausschnitt'][0]:.0f} y {L['ausschnitt'][1]:.0f} b {L['ausschnitt'][2]:.0f} h {L['ausschnitt'][3]:.0f} | mitte_x wirksam {L['mitte_x_wirksam']} | tilt wirksam {L['tilt_px_wirksam']} | Resolve {({k: round(v, 3) for k, v in L['resolve'].items()})}")
