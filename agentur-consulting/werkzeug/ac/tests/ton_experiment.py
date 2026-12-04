# -*- coding: utf-8 -*-
"""Experiment für die Ton-Prüfung von `ac pruefen`: In den Ton eines abgenommenen Videos werden absichtlich Fehler eingebaut.
Jede Fehlerart muss gefunden werden, das unveränderte Video darf keine Ton-Meldung bekommen.

  ~/.venvs/ac/bin/python werkzeug/ac/tests/ton_experiment.py [VIDEO] [--ordner DIR]

VIDEO: ein abgenommener Export (Standard: das Short „200 Anrufe 2 Termine“ aus YouTube 01, Fertig Split; nicht „KI ist eine
Ausrede“, das hat schon im Original eine zu leise Endkarte, SF-10).
Die Testdateien (nur Ton, AAC 320 kbit/s wie die Exporte) und ein eigener Zwischenspeicher landen in DIR (Standard: neuer
temporärer Ordner). Rückgabewert 0, wenn alle Fehler gefunden wurden.
"""
import argparse
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np

HIER = Path(__file__).resolve().parent
AC = HIER.parent / "ac"
sys.path.insert(0, str(HIER.parent))
import ton  # noqa: E402

STANDARD = Path.home() / "Agentur Consulting/YouTube/02 - Shorts/Fertig Split/200 Anrufe 2 Termine.mp4"
R = ton.RATE


def schreiben(x, ziel):
    """float32 (n, 2) -> AAC 320k in .m4a (wie die Exporte)"""
    roh = np.ascontiguousarray(x, dtype=np.float32).tobytes()
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "f32le", "-ar", str(R), "-ac", "2", "-i", "-", "-c:a", "aac", "-b:a", "320k",
                    str(ziel)], input=roh, check=True)


def flaeche(n, seed=1):
    """Synthetisches Musikbett: weiche Akkord-Fläche (Sinus mit leichter Verstimmung), links/rechts verschieden, langsam pulsierend."""
    t = np.arange(n) / R
    rng = np.random.default_rng(seed)
    l = np.zeros(n); r = np.zeros(n)
    for f in (110, 164.8, 220, 277.2, 329.6, 440, 659.3):
        ph = rng.uniform(0, 2 * np.pi, 2)
        l += np.sin(2 * np.pi * f * 1.001 * t + ph[0]); r += np.sin(2 * np.pi * f * 0.999 * t + ph[1])
    puls = 0.75 + 0.25 * np.sin(2 * np.pi * 2.0 * t)          # 120 bpm, wie ein ruhiger Puls
    return (np.stack([l, r], 1) * puls[:, None]).astype(np.float32)


def auf_lufs(sig, ziel):
    """Signal auf eine Lautheit (eigene Messung, ungegatet über 400-ms-Blöcke) bringen"""
    k = ton.k_filter(sig.astype(np.float64))
    p = float((k ** 2).mean(axis=0).sum())
    return sig * 10 ** ((ziel - (-0.691 + 10 * np.log10(p))) / 20)


def varianten(x, m):
    """{name: (signal, erwartete Art, Beschreibung)}; m = Messung des Originals"""
    n = len(x)
    d = len(x) / R
    out = {"original": (x, None, "unverändert")}
    # 1) Musik +10 dB: eine Fläche dazu, die das Bett in den Sprechpausen um ~10 dB anhebt
    bett = m["bett_lufs"] if m.get("bett_lufs") is not None else -34.0
    musik = auf_lufs(flaeche(n), bett + 9.6)
    out["musik_plus10"] = (x + musik, "musik_laut", f"Musikfläche {bett + 9.6:.1f} LUFS dazu (Bett ~+10 dB)")
    # 2) Lautstärkesprung: ab 40 % der Dauer für 6 s alles −8 dB, hart ohne Blende
    y = x.copy(); a = int(0.4 * n); z = a + 6 * R
    y[a:z] *= 10 ** (-8 / 20)
    out["sprung"] = (y, "sprung", f"{a / R:.1f}–{z / R:.1f} s um 8 dB leiser, hart")
    # 3) Übersteuerung: +9 dB und hart bei Vollausschlag abgeschnitten
    y = np.clip(x * 10 ** (9 / 20), -1, 1)
    out["uebersteuert"] = (y, "uebersteuert", "+9 dB, hart abgeschnitten bei 0 dBFS")
    # 4) ein Kanal invertiert (Phase gedreht): auf dem Handy-Lautsprecher (Mono) löscht sich die Stimme aus
    y = x.copy(); y[:, 1] *= -1
    out["phase"] = (y, "phase", "rechter Kanal invertiert")
    # 5) ein Kanal stumm
    y = x.copy(); y[:, 1] *= 0.0
    out["kanal_stumm"] = (y, "kanal_ungleich", "rechter Kanal stumm")
    # 6) Knackser: an 5 Stellen hart geschnitten (Ton springt ohne Blende an eine andere Stelle, wie ein Schnitt ohne Blende)
    y = x.copy(); stellen = []
    for i, t in enumerate(np.linspace(0.15, 0.75, 5) * d):
        s = int(t * R)
        quelle = s + int((0.137 + 0.05 * i) * R)               # Ton von 0,14–0,34 s später: Wellenform springt
        y[s:s + R // 2] = x[quelle:quelle + R // 2] if quelle + R // 2 < n else y[s:s + R // 2]
        y[s] += 0.25                                         # dazu ein Gleichspannungssprung von 1 Abtastwert
        stellen.append(round(float(t), 2))
    out["knackser"] = (y, "knackser", f"harte Schnitte mit Sprung bei {stellen} s")
    # 7) Löcher: an 3 Stellen 80 ms ganz still
    y = x.copy(); stellen = []
    for t in np.linspace(0.25, 0.65, 3) * d:
        s = int(t * R); y[s:s + int(0.08 * R)] = 0; stellen.append(round(float(t), 2))
    out["loch"] = (y, "loch", f"80 ms Stille bei {stellen} s")
    # 8) Stimme der Endkarte 4 dB leiser (SF-10: ±1 LU)
    ab = ton.letzter_block(m)                                # Beginn des Endkarten-Satzes (wie pruefen ohne Bild)
    if ab is not None:
        y = x.copy(); a = int(ab * R) - R // 10
        y[a:] *= 10 ** (-4 / 20)
        out["ende_leise"] = (y, "stimme_ende", f"ab {a / R:.1f} s (Endkarte) 4 dB leiser")
    # 9) alles 6 dB leiser (Lautheit, gibt es schon seit 0.8.0)
    out["leise"] = (x * 10 ** (-6 / 20), "lautheit", "alles −6 dB")
    return out


def pruefen(datei, speicher, art):
    env = dict(os.environ, AC_SPEICHER=str(speicher))
    r = subprocess.run([str(AC), "pruefen", str(datei), "--json", "--art", art, "--neu"], capture_output=True, text=True, env=env)
    if not r.stdout.strip():
        raise RuntimeError(r.stderr[-800:])
    return json.loads(r.stdout)


TON_ARTEN = {"lautheit", "spitze", "uebersteuert", "phase", "kanal_ungleich", "musik_laut", "sprung", "stimme_schwankt",
             "stimme_ende", "knackser", "loch", "dc", "stille"}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("video", nargs="?", default=str(STANDARD))
    ap.add_argument("--ordner")
    ap.add_argument("--art", default="short")
    a = ap.parse_args()
    ordner = Path(a.ordner) if a.ordner else Path(tempfile.mkdtemp(prefix="ac-ton-"))
    ordner.mkdir(parents=True, exist_ok=True)
    speicher = ordner / "speicher"
    x = ton.lesen(a.video)
    m = ton.messen(a.video)
    ok = True
    zeilen = []
    for name, (sig, erwartet, text) in varianten(x, m).items():
        ziel = ordner / f"ton_{name}.m4a"
        schreiben(sig, ziel)
        d = pruefen(ziel, speicher, a.art)
        gefunden = {e["art"] for e in d["fehler"] + d["hinweise"]} & TON_ARTEN
        if erwartet is None:
            treffer = not gefunden
        else:
            treffer = erwartet in gefunden
        ok &= treffer
        t = d.get("ton_mess") or {}
        zeilen.append(f"{'✓' if treffer else '✗'} {name:13s} erwartet {erwartet or '–':15s} gefunden {sorted(gefunden) or '–'}"
                      f" · {d['ton']['lufs']} LUFS, Bett-Abstand {t.get('bett_abstand')} dB, Mono {t.get('mono_verlust')} dB · {text}")
    print("\n".join(zeilen))
    print(f"Testdateien: {ordner}")
    print("Alle Fehlerarten gefunden, Original sauber." if ok else "NICHT alles gefunden.")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
