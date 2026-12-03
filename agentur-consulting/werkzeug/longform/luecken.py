"""Zeigt, wo lange nur der Sprecher zu sehen ist (keine Folie, keine Einblendung), mit dem Text an dieser Stelle.
Aufruf: python luecken.py [mindestdauer_s]"""
import json
import sys
from pathlib import Path
import grafik
import folien

mind = float(sys.argv[1]) if len(sys.argv) > 1 else 25
vis = grafik.loese(folien.VISUALS)
W = grafik.W
t = 0.0
for v in vis + [None]:
    ende = v["t0"] if v else grafik.GESAMT
    if ende - t >= mind:
        worte = [w["text"] for w in W if t <= w["start"] < ende]
        print(f"{t:7.1f} - {ende:7.1f}  ({ende - t:4.0f} s)  {' '.join(worte[:14])} … {' '.join(worte[-10:])}")
    if v:
        t = v["t1"]
