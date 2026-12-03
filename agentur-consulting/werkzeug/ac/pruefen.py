# -*- coding: utf-8 -*-
"""ac pruefen: misst einen fertigen Export, bevor er zur Abnahme geht. Nur Messungen, keine Geschmacksurteile.

Fehler (✗, Rückgabewert 1):
  - Schrift liegt über einem Gesicht in Sprechergröße                      (Grundidee des Werkzeugs, BLD/GRA)
  - Lautheit außerhalb −14 ± 1 LUFS, Spitze über −1 dBTP                   (TON-Regel)
  - Schwarzbilder mitten im Video
Hinweise (!):
  - Schrift berührt die Kopf-Sperrzone (Haare, Kinn), aber nicht das Gesicht
  - Schrift in Untertitelgröße in den obersten 250 px eines Hochkant-Videos (BLD-07; Shorts-Titel dürfen dort stehen, SF-10)
  - Gesicht verschwindet bis 1,5 s und kommt an derselben Stelle wieder (verdeckt eine Grafik das Gesicht?)
  - Stille ab 1,5 s, Schwarz ganz am Ende
Zur Info (·): Stellen ohne Gesicht, Bildformat.
Ergebnis `pruefung.json` im Speicherordner des Exports, mit allen erkannten Schriftzeilen und Zeiten (für den Abgleich mit dem Text).
"""
import json
import re
import subprocess
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import grund
from gesicht import _kopf

FPS = 5                  # Bilder je Sekunde für Gesicht + Schrift
LANG = 960
SPRECHER_MIN = 0.12      # Gesichtsbreite (Anteil der Bildbreite), ab der ein Gesicht als Sprecher zählt
UEBERLAPP = 0.04         # so viel Gesichtsfläche darf Schrift höchstens bedecken
OBEN_PX = 250            # BLD-07, bezogen auf 1920 px Höhe
SCHRIFT_GROSS = 0.018    # Zeilenhöhe (Anteil der Bildhöhe), ab der Schrift als Untertitel/Titel zählt
LUFS, LUFS_TOL, SPITZE = -14.0, 1.0, -1.0


def _ton(datei):
    r = subprocess.run(["ffmpeg", "-nostats", "-i", str(datei), "-vn", "-af",
                        "ebur128=peak=true,silencedetect=n=-45dB:d=1.5", "-f", "null", "-"], capture_output=True, text=True)
    err = r.stderr
    zus = err[err.rfind("Summary:"):] if "Summary:" in err else ""
    i = re.search(r"I:\s*(-?[\d.]+|-inf) LUFS", zus)
    p = re.search(r"Peak:\s*(-?[\d.]+|-inf) dBFS", zus)
    stille = []
    for a, b in zip(re.findall(r"silence_start: (-?[\d.]+)", err), re.findall(r"silence_end: (-?[\d.]+)", err)):
        stille.append((float(a), float(b)))
    wert = lambda m: None if not m or "inf" in m.group(1) else float(m.group(1))
    return {"lufs": wert(i), "spitze": wert(p), "stille": stille}


def _schwarz(datei):
    r = subprocess.run(["ffmpeg", "-nostats", "-hwaccel", "videotoolbox", "-i", str(datei), "-an", "-vf",
                        "scale=270:-2,blackdetect=d=0.03:pix_th=0.06:pic_th=0.97", "-f", "null", "-"], capture_output=True, text=True)
    return [(float(a), float(b)) for a, b in re.findall(r"black_start:([\d.]+) black_end:([\d.]+)", r.stderr)]


def _abschnitte(zeiten, luecke=0.45):
    """[(t, info)] -> [(von, bis, [info…])], Nachbarn bis `luecke` s Abstand zusammengefasst."""
    aus = []
    for t, info in sorted(zeiten, key=lambda x: x[0]):
        if aus and t - aus[-1][1] <= luecke:
            aus[-1][1] = t + 1 / FPS
            if info not in aus[-1][2]:
                aus[-1][2].append(info)
        else:
            aus.append([t, t + 1 / FPS, [info]])
    return [(round(a, 2), round(b, 2), i) for a, b, i in aus]


def _flaeche_schnitt(a, b):
    x0, y0 = max(a[0], b[0]), max(a[1], b[1])
    x1, y1 = min(a[0] + a[2], b[0] + b[2]), min(a[1] + a[3], b[1] + b[3])
    return max(0, x1 - x0) * max(0, y1 - y0)


def messen(datei):
    e = grund.eckdaten(datei)
    with ThreadPoolExecutor(3) as ex:
        f_ton = ex.submit(_ton, datei) if e["ton"] else None
        f_schwarz = ex.submit(_schwarz, datei)
        bilder, _, _ = grund.vision_lauf(datei, "alles", FPS, LANG, "", grund.fortschritt_zeiger("Prüfen"))
        ton = f_ton.result() if f_ton else None
        schwarz = f_schwarz.result()
    print(file=grund.sys.stderr)

    hoch = e["hoehe"] > e["breite"]
    ueber, haare, oben, ohne, schrift = [], [], [], [], []
    for b in bilder:
        t = round(b["i"] / FPS, 2)
        sprecher = [g[:4] for g in b["g"] if g[4] >= 0.4 and g[2] >= SPRECHER_MIN]
        if not any(g[4] >= 0.4 for g in b["g"]):
            ohne.append((t, ""))
        for x, y, w, h, txt, sicher in b["t"]:
            buchst = sum(c.isalpha() for c in txt)
            if sicher < 0.5 or buchst < 3 or buchst < 0.6 * len(txt.replace(" ", "")):
                continue                               # Zeichensalat aus Grafikteilen
            schrift.append({"t": t, "rahmen": [x, y, w, h], "text": txt})
            for g in sprecher:
                if _flaeche_schnitt([x, y, w, h], g) > UEBERLAPP * g[2] * g[3]:
                    ueber.append((t, txt))
                elif _flaeche_schnitt([x, y, w, h], (k := _kopf(g))) > 0.02 * k[2] * k[3]:
                    haare.append((t, txt))
            if hoch and h >= SCHRIFT_GROSS and y * 1920 < OBEN_PX:
                oben.append((t, txt))

    fehler, hinweise, info = [], [], []
    for a, z, txt in _abschnitte(ueber):
        fehler.append({"art": "schrift_ueber_gesicht", "von": a, "bis": z, "text": " / ".join(txt[:3])})
    if ton:
        if ton["lufs"] is None or abs(ton["lufs"] - LUFS) > LUFS_TOL:
            fehler.append({"art": "lautheit", "wert": ton["lufs"], "ziel": f"{LUFS} ± {LUFS_TOL} LUFS"})
        if ton["spitze"] is not None and ton["spitze"] > SPITZE:
            fehler.append({"art": "spitze", "wert": ton["spitze"], "ziel": f"unter {SPITZE} dBTP"})
        for a, z in ton["stille"]:
            hinweise.append({"art": "stille", "von": round(a, 2), "bis": round(z, 2)})
    else:
        hinweise.append({"art": "kein_ton"})
    for a, z in schwarz:
        if z >= e["dauer"] - 0.6 or a < 0.05 and z - a < 0.1:
            hinweise.append({"art": "schwarz_rand", "von": a, "bis": z})
        else:
            fehler.append({"art": "schwarz", "von": a, "bis": z})
    stellen = [(a, z) for a, z, _ in _abschnitte(haare) if z - a >= 0.4]
    if stellen:
        hinweise.append({"art": "schrift_am_kopf", "stellen": stellen})
    for a, z, txt in [o for o in _abschnitte(oben) if o[1] - o[0] >= 0.4]:
        hinweise.append({"art": "schrift_oben", "von": a, "bis": z, "text": max(txt, key=len)})
    # Gesicht verschwindet kurz und taucht an derselben Stelle wieder auf: vermutlich von einer Grafik verdeckt
    from gesicht import _sprung
    spr = {round(b["i"] / FPS, 2): max((g for g in b["g"] if g[4] >= 0.4 and g[2] >= SPRECHER_MIN), key=lambda g: g[2], default=None)
           for b in bilder}
    for a, z, _ in _abschnitte(ohne):
        z = min(z, e["dauer"])
        vor = spr.get(round(a - 1 / FPS, 2))
        nach = spr.get(round(z, 2))
        if z - a <= 1.5 and vor and nach and not _sprung(vor[:4], nach[:4]):
            hinweise.append({"art": "gesicht_verdeckt", "von": a, "bis": z})
        elif z - a >= 0.4:
            info.append({"art": "ohne_gesicht", "von": a, "bis": z})

    return {"version": 1, "datei": str(datei), "eckdaten": e, "ton": ton, "fehler": fehler, "hinweise": hinweise,
            "info": info, "schrift": schrift}


def _zeile(x):
    z = lambda k: grund.zeit(x[k])
    art = x["art"]
    if art == "schrift_ueber_gesicht":
        return f"Schrift über dem Gesicht {z('von')}–{z('bis')}: „{x['text'][:60]}“"
    if art == "lautheit":
        return f"Lautheit {x['wert']} LUFS (Ziel {x['ziel']})"
    if art == "spitze":
        return f"Spitze {x['wert']} dBTP (Ziel {x['ziel']})"
    if art == "schwarz":
        return f"Schwarzbild {z('von')}–{z('bis')}"
    if art == "schwarz_rand":
        return f"Schwarz am Rand {z('von')}–{z('bis')}"
    if art == "stille":
        return f"Stille {z('von')}–{z('bis')}"
    if art == "schrift_am_kopf":
        return "Schrift berührt Haare/Kinn, nicht das Gesicht: " + ", ".join(f"{grund.zeit(a)}–{grund.zeit(b)}" for a, b in x["stellen"])
    if art == "schrift_oben":
        return f"Schrift in den obersten {OBEN_PX} px {z('von')}–{z('bis')}: „{x['text'][:60]}“ (BLD-07; Shorts-Titel erlaubt)"
    if art == "gesicht_verdeckt":
        return f"Gesicht kurz weg {z('von')}–{z('bis')}, davor und danach an derselben Stelle – von Grafik verdeckt?"
    if art == "kein_ton":
        return "Kein Ton im Export"
    if art == "ohne_gesicht":
        return f"{z('von')}–{z('bis')}"
    return json.dumps(x, ensure_ascii=False)


def befehl(a):
    datei = Path(a.datei).expanduser().resolve()
    o = grund.ordner(datei)
    d = None if a.neu else grund.lade(o, "pruefung.json")
    if d is None:
        d = messen(datei)
        grund.sichere(o, "pruefung.json", d)
    if a.json:
        print(json.dumps(d, ensure_ascii=False))
        return 1 if d["fehler"] else 0
    e, ton = d["eckdaten"], d["ton"]
    print(f"Prüfung: {datei.name} · {e['breite']}×{e['hoehe']} · {e['fps']} fps · {e['dauer']:.1f} s")
    arten = {x["art"] for x in d["fehler"]}
    if "schrift_ueber_gesicht" not in arten:
        print("✓ Keine Schrift über dem Gesicht")
    if ton and not arten & {"lautheit", "spitze"}:
        print(f"✓ Ton {ton['lufs']} LUFS, Spitze {ton['spitze']} dBTP")
    if "schwarz" not in arten:
        print("✓ Keine Schwarzbilder im Video")
    for x in d["fehler"]:
        print("✗ " + _zeile(x))
    for x in d["hinweise"]:
        print("! " + _zeile(x))
    if d["info"]:
        print("· Ohne Gesicht: " + ", ".join(_zeile(x) for x in d["info"]))
    print(f"Ergebnis: {len(d['fehler'])} Fehler, {len(d['hinweise'])} Hinweise · {o / 'pruefung.json'}")
    return 1 if d["fehler"] else 0
