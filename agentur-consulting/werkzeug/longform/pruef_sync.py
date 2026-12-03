"""Lippensynchronität messen: Der Kameraton gehört bildgenau zum Kamerabild. Für mehrere Stücke des Schnitts wird der
Kameraton mit dem eingesetzten Ton (aus dem Screenrecording) verglichen. Abweichung unter einem halben Bild (17 ms) ist gut."""
import json
import subprocess
from pathlib import Path
import numpy as np

HIER = Path(__file__).parent
PLAN = json.loads((HIER / "plan.json").read_text(encoding="utf-8"))
AROLL = HIER.parent / "A-Roll" / "DSC_1385.MOV"
STIMME = HIER / "stimme_roh.wav"
FPS, R = 30000 / 1001, 8000


def ton(datei, ab, dauer):
    r = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{ab:.4f}", "-t", f"{dauer:.4f}", "-i", str(datei), "-vn", "-ac", "1", "-ar", str(R), "-f", "s16le", "-"],
                       capture_output=True, check=True)
    return np.abs(np.frombuffer(r.stdout, np.int16).astype(np.float32))


stuecke = [s for s in PLAN["stuecke"] if s["n"] > 150]
wahl = [stuecke[i] for i in np.linspace(0, len(stuecke) - 1, 10).astype(int)]
werte = []
for s in wahl:
    d = min(s["n"] / FPS, 12.0)
    k = ton(AROLL, s["f0"] / FPS, d)
    e = ton(STIMME, s["bild"] / FPS, d)
    n = min(len(k), len(e)) // 8 * 8
    k, e = k[:n].reshape(-1, 8).mean(1), e[:n].reshape(-1, 8).mean(1)          # Hüllkurve mit 1 ms Auflösung
    k, e = k - k.mean(), e - e.mean()
    beste = max(range(-120, 121), key=lambda lag: float(k[max(0, lag):len(k) + min(0, lag)] @ e[max(0, -lag):len(e) + min(0, -lag)]))
    werte.append(beste)
    print(f"  Stelle {s['bild'] / FPS:7.1f} s: eingesetzter Ton liegt {beste:+4d} ms gegenüber dem Kameraton")
print(f"Mittel {np.mean(werte):+.1f} ms, größte Abweichung {max(abs(w) for w in werte)} ms (ein Bild = 33 ms)")
