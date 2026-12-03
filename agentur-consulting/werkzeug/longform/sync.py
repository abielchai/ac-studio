"""Findet den Zeitversatz zwischen Kameraton und dem Ton der Screenrecordings (Kreuzkorrelation der Lautstärke-Hüllkurve)."""
import sys
import wave
from pathlib import Path

import numpy as np
from scipy.signal import fftconvolve

ORDNER = Path(__file__).parent / "ton"
RATE = 200  # Hüllkurve mit 200 Werten pro Sekunde


def huelle(name: str) -> np.ndarray:
    with wave.open(str(ORDNER / name)) as w:
        x = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float32)
        sr = w.getframerate()
    n = sr // RATE
    e = np.abs(x[: len(x) // n * n]).reshape(-1, n).mean(axis=1)
    e = np.log1p(e)
    return (e - e.mean()) / (e.std() + 1e-9)


kamera = huelle("kamera_16k.wav")
for name in ("screen1_16k.wav", "screen2_16k.wav"):
    s = huelle(name)
    k = fftconvolve(kamera, s[::-1], mode="full")
    i = int(np.argmax(k))
    versatz = (i - (len(s) - 1)) / RATE          # > 0: Screenrecording beginnt so viele Sekunden nach der Kamera
    ueberlapp = min(len(kamera), len(s))
    guete = k[i] / ueberlapp
    zweit = np.partition(np.delete(k, range(max(0, i - RATE), min(len(k), i + RATE))), -1)[-1] / ueberlapp
    print(f"{name}: Versatz {versatz:+.3f} s (Screen-Zeit = Kamera-Zeit - Versatz), Güte {guete:.3f}, zweitbester {zweit:.3f}, "
          f"Länge {len(s) / RATE:.1f} s")
print(f"Kamera: {len(kamera) / RATE:.1f} s")
