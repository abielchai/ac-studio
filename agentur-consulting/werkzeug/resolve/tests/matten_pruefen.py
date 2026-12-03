# -*- coding: utf-8 -*-
"""Prüft die Sprecher-Maske in JEDEM Frame aller Fenster-Szenen eines Schnitts: Löcher im Inneren, Sprünge der Fläche (Ausläufer), Maske oben im Bild.
Aufruf: python tests/matten_pruefen.py "A01 v8"  -> Liste auffälliger Frames und ein Bogen tests/matten_<Ad>.jpg"""
import json, os, sys
from pathlib import Path
import numpy as np, cv2
HIER = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HIER))
import plan, a01v2, a01v3 as v3, a01v4, szenen, freistellen as F

ad = sys.argv[1]
S = json.load(open(HIER / "schnitt" / f"{ad}.json", encoding="utf-8"))
take = os.path.join(plan.AROLL, S["take"] + ".MOV")
auff, bilder = [], []
for e in S["ereignisse"]:
    if e["art"] not in ("szene", "grafik"):
        continue
    f0, f1 = e["f0"], e["f1"]
    roh, ims = [], []
    for i, b in enumerate(szenen.lies_aroll(take, a01v2.quellframes(S, f0, f1))):
        z, pan, tilt = v3.lage(S, f0 + i)
        s = 1080 / b.shape[1]
        M = np.float32([[z * s, 0, 540 - 540 * z + pan], [0, z * s, 960 - 960 * z - tilt]])
        im = F.hell(cv2.warpAffine(b, M, (1080, 1920), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE))
        roh.append(szenen.matte_sauber(F.matte(im), im)); ims.append(cv2.resize(im, (270, 480)))
    ms, ersetzt = szenen.matten_ausreisser(roh)
    fl_alt = None
    for i, m in enumerate(ms):
        binaer = (m > 0.5).astype(np.uint8)
        fl = int(binaer.sum())
        oben = int(binaer[:330].sum())                       # Maske ganz oben im Bild = Ausläufer (Kopf beginnt tiefer)
        sprung = abs(fl - fl_alt) / max(fl_alt, 1) if fl_alt else 0
        fl_alt = fl
        if sprung > 0.06 or oben > 800:
            auff.append((e.get("szene", e.get("datei")), f0 + i, round(sprung, 3), oben))
            if len(bilder) < 16:
                k = cv2.resize(m, (270, 480))
                bilder.append((ims[i].astype(np.float32) * (0.3 + 0.7 * k[..., None])).astype(np.uint8))
    print(f"  {e.get('szene', e.get('datei')):8s} {f1 - f0} Frames geprüft, {ersetzt} Ausreißer ausgeglichen", flush=True)
print(f"{ad}: {len(auff)} auffällige Frames")
for a in auff[:30]:
    print("   ", a)
if bilder:
    cv2.imwrite(str(HIER / "tests" / f"matten_{ad}.jpg"), np.hstack(bilder))
