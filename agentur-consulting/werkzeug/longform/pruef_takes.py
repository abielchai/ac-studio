"""Zeigt für jeden Take, wie viel Luft vor dem ersten und nach dem letzten Wort bleibt und wie laut der Ton genau an
der Schnittkante ist (lauter Anfang = der Schnitt liegt in einem Wort)."""
import json
import subprocess
from pathlib import Path
import numpy as np
import plan

P = json.loads((Path(__file__).parent / "plan.json").read_text(encoding="utf-8"))
W, FPS, SR = plan.W, plan.FPS, 8000
r = subprocess.run(["ffmpeg", "-v", "error", "-i", str(Path(__file__).parent / "stimme_roh.wav"), "-ac", "1", "-ar", str(SR), "-f", "s16le", "-"], capture_output=True)
a = np.frombuffer(r.stdout, np.int16).astype(np.float32)
laut = lambda t0, t1: 20 * np.log10(np.sqrt(np.mean(a[int(t0 * SR):int(t1 * SR)] ** 2)) + 1) - 90.3
gesamt = laut(0, len(a) / SR)
print(f"mittlerer Pegel {gesamt:.0f} dB; Spalten: Take, Zeit, Luft davor, Pegel der ersten 25 ms, Luft danach, Pegel der letzten 25 ms")
for nr, (kap, erste, letzte, ab) in enumerate(plan.TAKES):
    i0 = plan.finde(erste, ab)
    i1 = plan.finde(letzte, W[i0]["start"], ende=True)
    t = P["takes"][nr]
    t0, t1 = t["bild"] / FPS, t["bild_ende"] / FPS
    davor = W[i0]["start"] - W[i0 - 1]["end"] if i0 else 9
    danach = W[i1 + 1]["start"] - W[i1]["end"] if i1 + 1 < len(W) else 9
    p0, p1 = laut(t0, t0 + 0.025), laut(t1 - 0.025, t1)
    marke = " <-- prüfen" if p0 > gesamt - 6 or p1 > gesamt - 6 else ""
    print(f"{nr:2d} {t0:7.1f}  vor {davor:5.2f} s  {p0:5.0f} dB | nach {danach:5.2f} s  {p1:5.0f} dB  {W[i0]['text']} … {W[i1]['text']}{marke}")
