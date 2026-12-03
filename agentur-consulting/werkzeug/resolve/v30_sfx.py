# -*- coding: utf-8 -*-
"""Geräusch-Spur einer v30-Ad (02.12.2026; Pegel und Behandlung je Art aus „A03 Intro v3 Aslani/sfx/alles30b.py“). Braucht KEIN Resolve.
Es wird NICHTS erzeugt: nur die vorhandenen ElevenLabs-Dateien (sfx/roh/*.mp3) ab ihrem Einsatz geschnitten, in der Tonhöhe leicht variiert,
gepegelt und auf die Bilder gelegt.
   python v30_sfx.py <Ad> [--projekt <Name>]
Liest plan.json -> `sfx`: [{"bild": 123, "art": "klick"}, {"bild": 200, "art": "schlag", "pegel": -15}, …]
   art          Datei             Spitze   Behandlung (wie alles30b.py)
   klick        klick_b           −22 dB   Hochpass 300 Hz, Tonhöhe 1,00–1,09 in vier Stufen
   klick_hart   klick_hart_c      −22 dB   0,10 s
   pop          pop_trocken       −19 dB   Tonhöhe 0,90–0,98 in drei Stufen, abwechselnd links/rechts (±0,4)
   schlag       schlag_punch      −17 dB   0,45 s, Hochpass 45 Hz, dazu klick_hart_c −16 dB (Tonhöhe 0,8) als Anschlag  [= schlag(bild, −13) im Original]
   whoosh       whoosh_klar       −21 dB   beginnt 0,07 s VOR dem Bild, 0,6 s, Hochpass 500 Hz (Kamerafahrt, Fläche fährt)
   morph        morph2_c          −21 dB   beginnt 0,03 s vor dem Bild, 0,55 s (Wort/Form verwandelt sich)
   morph_gross  morph2_a          −22 dB   0,75 s (große Fläche kommt/geht, z. B. Whiteboard)   [Zusatz, im Original „morph2_a“]
   pegel (optional) = Spitze in dBFS statt des Standardwerts (negativ; bei schlag der Wert des Schlags, Original −13).
Tonhöhe und Seite werden fest aus der Bildnummer abgeleitet (kein Zufall): gleicher Plan = gleiche Datei.
Seit 02.12. nachmittags (Abiel: „nicht immer dieselbe SFX … zwei, drei Arten von Whooshes“): whoosh und klick wechseln reihum die Datei
(whoosh: whoosh_klar, whoosh_kurz, luft_tausch, luft_rein; klick: klick_b, klick_a, klick_c), nie zweimal dieselbe hintereinander.
Alte Fassung: v30_sfx.vor-wechsel-0212.py.
Die Gesamtlautstärke 0,4 (Abiel: „viel, viel leiser“) ist eingerechnet. Ausgabe: Grafik/v30/<Projekt>/sfx_<Projekt>_<HHMM>.wav (48 kHz, Stereo, 24 Bit,
Länge der Ad), Name -> stand.json `sfx_datei`. Gedruckt: Spitze, LUFS, Verteilung auf Frequenzbänder. Gehört hat das niemand: Werte sind gemessen."""
import os, sys, json, re, subprocess
import numpy as np
from scipy.signal import butter, sosfiltfilt, resample_poly
import v30_basis as G
SR = 48000; GESAMT = 0.4
ARTEN = dict(klick=("klick_b", -22), klick_hart=("klick_hart_c", -22), pop=("pop_trocken", -19), schlag=("schlag_punch", -13), whoosh=("whoosh_klar", -21),
             morph=("morph2_c", -21), morph_gross=("morph2_a", -22))
_ROH = {}


def lade(n):
    if n not in _ROH:
        r = subprocess.run([G.FF, "-v", "error", "-i", os.path.join(G.SFX_ROH, n + ".mp3"), "-f", "f32le", "-ac", "1", "-ar", str(SR), "-"], capture_output=True).stdout
        x = np.frombuffer(r, np.float32).astype(np.float64); assert len(x), f"Rohdatei fehlt oder leer: {n}.mp3"
        e = np.abs(x); an = np.argmax(e > e.max() * 0.03)                 # Einsatz: erstes Sample über −30 dB der Spitze
        _ROH[n] = x[max(0, an - 96):]
    return _ROH[n]


def lege(aus, name, bild, spitze_db, ton=1.0, pan=0.0, laenge=None, vor=0.0, ein=0.002, ab=0.02, hp=None):
    """ton: 1.0 = Original, >1 höher/kürzer; pan −1 links … +1 rechts; vor: Sekunden, die das Geräusch VOR dem Bild beginnt."""
    x = lade(name)
    if abs(ton - 1) > 1e-3: x = resample_poly(x, 1000, int(round(1000 * ton)))
    if laenge: x = x[:int(laenge * SR)]
    if hp: x = sosfiltfilt(butter(2, hp, "high", fs=SR, output="sos"), x)
    x = x.copy(); n = len(x)
    a, b = max(1, int(ein * SR)), int(ab * SR)
    x[:a] *= np.linspace(0, 1, a); x[-b:] *= np.linspace(1, 0, b)
    x *= 10 ** (spitze_db / 20) / np.abs(x).max()
    s = max(0, int((bild * G.B - vor) * SR)); n = min(n, len(aus) - s)
    if n <= 0: return
    l, r = np.cos((pan + 1) * np.pi / 4), np.sin((pan + 1) * np.pi / 4)
    aus[s:s + n, 0] += x[:n] * l * 1.414; aus[s:s + n, 1] += x[:n] * r * 1.414


WHOOSH = ("whoosh_klar", "whoosh_kurz", "luft_tausch", "luft_rein")    # reihum, Abiel 02.12.
KLICK = ("klick_b", "klick_a", "klick_c")


def ereignis(aus, bild, art, db, n=0):
    """n: wie vielte Ereignis dieser Art (0, 1, 2 …): wählt reihum die Datei."""
    k = (int(bild) // 4)                                   # Stufe aus der Bildnummer: Ereignisse im Abstand von 4–7 Bildern steigen reihum an
    if art == "klick": lege(aus, KLICK[n % len(KLICK)], bild, db, ton=1.00 + 0.03 * (k % 4), hp=300)
    elif art == "klick_hart": lege(aus, "klick_hart_c", bild, db, laenge=0.1)
    elif art == "pop": lege(aus, "pop_trocken", bild, db, ton=0.90 + 0.04 * (k % 3), pan=(-0.4 if k % 2 == 0 else 0.4))
    elif art == "schlag":                                  # kurzer tiefer Schlag + klarer Klick als Anschlag
        lege(aus, "schlag_punch", bild, db - 4, laenge=0.45, ab=0.2, hp=45); lege(aus, "klick_hart_c", bild, db - 3, ton=0.8, laenge=0.12)
    elif art == "whoosh":
        name = WHOOSH[n % len(WHOOSH)]
        lege(aus, name, bild, db, ton=(1.0, 0.96, 1.04)[(n // len(WHOOSH)) % 3], pan=(-0.15, 0.15)[n % 2], vor=0.07,
             laenge=(0.6 if name.startswith("whoosh") else 0.8), ein=0.01, ab=(0.2 if name.startswith("whoosh") else 0.35), hp=(500 if name.startswith("whoosh") else 300))
    elif art == "morph": lege(aus, "morph2_c", bild, db, vor=0.03, laenge=0.55, ein=0.01, ab=0.2)
    elif art == "morph_gross": lege(aus, "morph2_a", bild, db, laenge=0.75, ein=0.03, ab=0.3)


def rechne(ad, projekt=None):
    P = G.Projekt(ad, projekt).anlegen(); N = P.laenge(); ev = P.plan().get("sfx") or []; fehler = []
    for e in ev:
        if e.get("art") not in ARTEN: fehler.append(f"sfx Bild {e.get('bild')}: art {e.get('art')!r} gibt es nicht ({' | '.join(ARTEN)})")
        if not isinstance(e.get("bild"), (int, float)) or not (0 <= e["bild"] < N): fehler.append(f"sfx: bild {e.get('bild')!r} liegt nicht in 0–{N}")
        if "pegel" in e and not (-60 <= e["pegel"] <= -3): fehler.append(f"sfx Bild {e.get('bild')}: pegel {e['pegel']} (Spitze in dBFS, −60 … −3)")
    if fehler: raise SystemExit("plan.json, Geräusche:\n  " + "\n  ".join(fehler))
    aus = np.zeros((int(round(N * G.B * SR)), 2))
    zaehler = {}
    for e in sorted(ev, key=lambda e: e["bild"]):
        n = zaehler.get(e["art"], 0); zaehler[e["art"]] = n + 1
        ereignis(aus, e["bild"], e["art"], e.get("pegel", ARTEN[e["art"]][1]), n)
    if ev:
        aus = sosfiltfilt(butter(2, 11000, "low", fs=SR, output="sos"), aus, axis=0); aus = sosfiltfilt(butter(2, 35, "high", fs=SR, output="sos"), aus, axis=0)
    aus *= GESAMT
    name = f"sfx_{P.name}_{G.hhmm()}"; k = 0
    while os.path.exists(os.path.join(P.grafik, name + ("" if not k else "bcdefghij"[k - 1]) + ".wav")): k += 1
    ziel = os.path.join(P.grafik, name + ("" if not k else "bcdefghij"[k - 1]) + ".wav")
    p = subprocess.Popen([G.FF, "-v", "error", "-y", "-f", "f32le", "-ar", str(SR), "-ac", "2", "-i", "-", "-c:a", "pcm_s24le", ziel], stdin=subprocess.PIPE)
    p.communicate(aus.astype(np.float32).tobytes())
    spitze = 20 * np.log10(max(1e-9, np.abs(aus).max()))
    e = subprocess.run([G.FF, "-hide_banner", "-i", ziel, "-af", "ebur128=peak=true", "-f", "null", "-"], capture_output=True, text=True).stderr
    lufs = (re.findall(r"I:\s+(-?[0-9.]+) LUFS", e) or ["?"])[-1]
    m = aus.mean(1); X = np.abs(np.fft.rfft(m)) ** 2; f = np.fft.rfftfreq(len(m), 1 / SR); ges = max(X.sum(), 1e-20)
    band = lambda a, c: X[(f >= a) & (f < c)].sum() / ges * 100
    je_art = {a: sum(1 for x in ev if x["art"] == a) for a in ARTEN if any(x["art"] == a for x in ev)}
    P.merke(sfx_plan=sorted([[e["bild"], e["art"], e.get("pegel")] for e in ev]), sfx_datei=os.path.basename(ziel), sfx_ereignisse=len(ev), sfx_spitze_dbfs=round(float(spitze), 1), sfx_lufs=lufs)
    print(f"{P.name}: {len(ev)} Ereignisse {je_art} -> {ziel}")
    print(f"   Länge {len(aus) / SR:.2f} s (Ad {N * G.B:.2f} s) | Spitze {spitze:.1f} dBFS | {lufs} LUFS | Bänder: <250 Hz {band(0, 250):.0f} % · 250–2k {band(250, 2000):.0f} % · 2–6k {band(2000, 6000):.0f} % · >6k {band(6000, 24000):.0f} %")
    return ziel


if __name__ == "__main__":
    frei, opt = G.argumente()
    if len(frei) != 1: raise SystemExit(__doc__)
    rechne(frei[0], opt.get("projekt"))
