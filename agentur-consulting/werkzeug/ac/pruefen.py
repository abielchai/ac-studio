# -*- coding: utf-8 -*-
"""ac pruefen: misst einen fertigen Export, bevor er zur Abnahme geht. Nur Messungen, keine Geschmacksurteile (ARB-13).

Die Videoart (ad, short, youtube) bestimmt, welche Regeln gelten. Sie wird am Ordner/Namen und am Bild erkannt (Ordner „Ads“/„A03 …“
→ ad, „Shorts“/„Reels“ → short, Querformat → youtube, sonst Hochformat bis 60 s → short, länger → ad) und lässt sich mit --art setzen.
Reine Tondateien (wav, m4a, mp3) werden nur im Ton geprüft.

Fehler (✗, Rückgabewert 1) – nur, wo das Stilbuch einen klaren Grenzwert nennt:
  - Schrift über einem Gesicht in Sprechergröße, mindestens 2 Bilder lang (0,4 s)            GRA-02, CAP-03
  - Lautheit außerhalb −14 ± 1 LUFS, Spitze über −1 dBTP, Abtastwerte am Vollausschlag        TON-03
  - Schwarzbild mitten im Video
  - Format nicht 9:16 (Ad) bzw. nicht 1080×1920 (Short)                                       AD-01, SF-06
  - Short: Gesicht im Median mehr als 2 % der Bildbreite aus der Mitte                         SF-07
  - Short: Stimme der Endkarte mehr als 1 LU anders als die Stimme davor                       SF-10
Hinweise (!) – ansehen bzw. anhören, dann entscheiden: siehe ANLEITUNG.md (Tabelle).
Ergebnis `pruefung-2.json` im Speicherordner: alle Messwerte (Schriftzeilen, Gesichter, Ton) und die Bewertung.
"""
import json
import re
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import grund
import ton
from gesicht import _kopf, _sprung

VERSION = 2              # Format der Prüf-Datei; ältere Messungen werden neu gemessen
DATEI = f"pruefung-{VERSION}.json"   # eigener Name je Version: ältere ac-Fassungen (0.8.0 liest „pruefung.json“ ohne
                                    # Versionsprüfung) teilen sich den Speicher auf der X10 und dürfen nicht über das neue Format stolpern
FPS = 5                  # Bilder je Sekunde für Gesicht + Schrift
LANG = 960
SPRECHER_MIN = 0.12      # Gesichtsbreite (Anteil der Bildbreite), ab der ein Gesicht als Sprecher zählt
UEBERLAPP = 0.04         # so viel Gesichtsfläche darf Schrift höchstens bedecken
KOPF_TIEFE = 0.25        # so weit (Anteil der Gesichtsgröße) muss Schrift in die Kopf-Sperrzone ragen, um als „am Kopf“ zu zählen.
                         # Die Sperrzone (+55 % über dem Gesicht) liegt ~10 % über dem echten Haaransatz; Untertitel der abgenommenen
                         # Split-Shorts ragen bis 0,22 hinein und bleiben 0–25 px über den Haaren (Eichung 04.12.)
OBEN_PX = {"ad": 250, "short": 110}   # BLD-07 (~250 px); Shorts: Grafik im Split ab ~110 px (SF-06). Bezogen auf 1920 px Höhe
YT_OBEN = 0.15           # YouTube: kleine Zeilen im obersten Siebtel (YT-10)
YT_KLEIN = 0.035         # YouTube: Zeilenhöhe darunter gilt als „klein“
SCHRIFT_GROSS = 0.018    # Zeilenhöhe (Anteil der Bildhöhe), ab der Schrift als Untertitel/Titel zählt
TEXT_MAX_H = 0.15        # höhere „Zeilen“ sind keine Schrift, sondern Fehlerkennungen (Hände, Shirt, Unschärfe)
SCHWARZ_ENDE_INFO = 0.5  # Schwarz am Ende bis zu dieser Länge ist eine Ausblendung (nur Info)
CAP_BREITE = 0.72        # CAP-01: Zeile höchstens 72 % der Bildbreite
SF07_MITTE = 0.02        # SF-07: Gesicht im Median < 2 % der Breite aus der Mitte
AD_DAUER = (30, 95)      # AD-01
AD_SPRECHER_AB = 1.0     # AD-02: Sprecher ab Bild 0 oder nach höchstens 1 s
CTA_FENSTER = 10.0       # PRF-09: die letzten 8–10 s zeigen den Mail-CTA
HOOK_BEI = (0.3, 0.9)    # SF-11: bei 0,5 s ist der Titel lesbar
HOOK_H = 0.03            # Titel-Zeilen sind höher als Untertitel (~0,022)
ARTEN = ("ad", "short", "youtube", "ton")
TON_ENDUNGEN = {".wav", ".m4a", ".mp3", ".aac", ".aif", ".aiff", ".flac"}


# ------------------------------------------------------------------ Messen
def _schwarz_und_schnitte(datei):
    """Schwarzbilder und harte Schnitte (Szenenwechsel) in einem ffmpeg-Lauf auf 270 px Breite."""
    r = subprocess.run(["ffmpeg", "-nostats", "-hwaccel", "videotoolbox", "-i", str(datei), "-an", "-vf",
                        "scale=270:-2,scdet=threshold=12,blackdetect=d=0.03:pix_th=0.06:pic_th=0.97", "-f", "null", "-"],
                       capture_output=True, text=True)
    schwarz = [(float(a), float(b)) for a, b in re.findall(r"black_start:([\d.]+) black_end:([\d.]+)", r.stderr)]
    schnitte = [(round(float(t), 3), round(float(s), 1)) for s, t in re.findall(r"lavfi\.scd\.score: ([\d.]+), lavfi\.scd\.time: ([\d.]+)", r.stderr)]
    return schwarz, schnitte


def _worte_im_speicher(o):
    """Wortzeiten aus `ac worte`, falls für diese Datei schon gemessen (beliebiges Modell)."""
    for p in sorted(o.glob("worte-*.json")):
        try:
            return json.loads(p.read_text())["worte"]
        except (ValueError, KeyError):
            pass
    return None


def _ton_messen(datei, worte):
    e128 = ton.ebur128(datei)
    m = ton.messen(datei, worte)
    return e128, m


def messen(datei, o):
    e = grund.eckdaten(datei)
    video = e.get("video") and Path(datei).suffix.lower() not in TON_ENDUNGEN
    worte = _worte_im_speicher(o)
    with ThreadPoolExecutor(3) as ex:
        f_ton = ex.submit(_ton_messen, datei, worte) if e["ton"] else None
        f_bild = ex.submit(_schwarz_und_schnitte, datei) if video else None
        bilder = []
        if video:
            roh, _, _ = grund.vision_lauf(datei, "alles", FPS, LANG, "", grund.fortschritt_zeiger("Prüfen"))
            for b in roh:
                g = [x[:4] + [x[4]] + x[7:11] for x in b["g"] if x[4] >= 0.4]      # x, y, b, h, sicher, Augen lx ly rx ry
                t = [x for x in b["t"] if x[5] >= 0.5]
                bilder.append({"t": round(b["i"] / FPS, 2), "g": g, "s": t})
            print(file=sys.stderr)
        e128, tm = f_ton.result() if f_ton else (None, None)
        schwarz, schnitte = f_bild.result() if f_bild else ([], [])

    # Stimme der Endkarte: Endkarte = Strecke ohne Gesicht bis zum Ende (Bild); ohne Bild: letzter kurzer Sprechblock
    endkarte = None
    if tm:
        ab, quelle = None, None
        if video:
            ohne = [b["t"] for b in bilder if not any(g[2] >= SPRECHER_MIN for g in b["g"])]
            if ohne and ohne[-1] >= e["dauer"] - 0.5:
                t0 = ohne[-1]
                for t in reversed(ohne):
                    if t0 - t > 1.01 / FPS:
                        break
                    t0 = t
                if 2.0 <= e["dauer"] - t0 <= 8.0:          # Endkarte: 2–8 s ohne Sprecher bis zum Schluss
                    ab, quelle = t0, "bild"
        else:
            ab, quelle = ton.letzter_block(tm), "ton"
        endkarte = ton.stimme_vergleich(tm, ab)
        if endkarte:
            endkarte["quelle"] = quelle
        tm = {k: v for k, v in tm.items() if not k.startswith("_")}
    return {"version": VERSION, "datei": str(datei), "eckdaten": e, "video": bool(video), "bilder": bilder,
            "schwarz": schwarz, "schnitte": schnitte, "ebur128": e128, "ton": tm, "endkarte": endkarte,
            "worte_aus_speicher": worte is not None}


# ------------------------------------------------------------------ Videoart
def art_erkennen(datei, e, video):
    if not video:
        return "ton", "reine Tondatei"
    p = str(datei).lower()
    name = Path(datei).name
    if e["breite"] > e["hoehe"]:
        return "youtube", "Querformat"
    if "/02. ads/" in p or "/ads/" in p or re.match(r"(?i)a\d\d[ _]", name) or re.search(r"(?i)\bad\d\d", name):
        return "ad", "Ordner/Name"
    if re.search(r"(?i)short|reel", p):
        return "short", "Ordner/Name"
    return ("short", "Hochformat bis 60 s") if e["dauer"] <= 60 else ("ad", "Hochformat über 60 s")


# ------------------------------------------------------------------ Bewerten
def _abschnitte(zeiten, luecke=0.45):
    """[(t, info)] -> [(von, bis, [info…], anzahl_bilder)], Nachbarn bis `luecke` s Abstand zusammengefasst."""
    aus = []
    for t, info in sorted(zeiten, key=lambda x: x[0]):
        if aus and t - aus[-1][1] <= luecke:
            if t + 1 / FPS > aus[-1][1]:
                aus[-1][1] = t + 1 / FPS
                aus[-1][3] += 1
            if info not in aus[-1][2]:
                aus[-1][2].append(info)
        else:
            aus.append([t, t + 1 / FPS, [info], 1])
    return [(round(a, 2), round(b, 2), i, n) for a, b, i, n in aus]


def _flaeche_schnitt(a, b):
    x0, y0 = max(a[0], b[0]), max(a[1], b[1])
    x1, y1 = min(a[0] + a[2], b[0] + b[2]), min(a[1] + a[3], b[1] + b[3])
    return max(0, x1 - x0) * max(0, y1 - y0), max(0, x1 - x0), max(0, y1 - y0)


def _ist_schrift(s):
    x, y, w, h, txt, sicher = s
    buchst = sum(c.isalpha() for c in txt)
    if sicher < 0.5 or buchst < 3 or buchst < 0.6 * len(txt.replace(" ", "")):
        return False                    # Zeichensalat aus Grafikteilen
    return h <= TEXT_MAX_H              # „Zeilen“ über 15 % der Bildhöhe sind Hände, Shirt, Unschärfe


def _lesbar(txt):
    """Anteil 'normaler' Buchstaben und kein I/l/1-Salat: für die Auswahl des Beispieltexts"""
    buchst = [c for c in txt if c.isalpha()]
    salat = sum(c in "Iil|" for c in buchst)
    return len(buchst) - 2 * salat


def bewerten(d, art):
    e = d["eckdaten"]
    fehler, hinweise, info = [], [], []
    video = d["video"]
    if video:
        _bild_bewerten(d, art, fehler, hinweise, info)
    if d["ton"] and d["ebur128"]:
        f, h, i = ton.bewerten(d["ton"], d["ebur128"], art, d.get("endkarte"))
        fehler += f; hinweise += h; info += i
    elif e.get("ton") is False:
        hinweise.append({"art": "kein_ton"})
    return fehler, hinweise, info


def _bild_bewerten(d, art, fehler, hinweise, info):
    e = d["eckdaten"]
    B, H = e["breite"], e["hoehe"]
    hoch = H > B
    bilder = d["bilder"]
    ueber, haare, oben, ohne, breit = [], [], [], [], []
    sprecher_je_bild = {}
    for b in bilder:
        t = b["t"]
        sprecher = [g[:4] for g in b["g"] if g[2] >= SPRECHER_MIN]
        sprecher_je_bild[t] = max(sprecher, key=lambda g: g[2], default=None)
        if not b["g"]:
            ohne.append((t, ""))
        for s in b["s"]:
            if not _ist_schrift(s):
                continue
            x, y, w, h, txt, _ = s
            for g in sprecher:
                if _flaeche_schnitt([x, y, w, h], g)[0] > UEBERLAPP * g[2] * g[3]:
                    ueber.append((t, txt))
                else:
                    _, ow, oh = _flaeche_schnitt([x, y, w, h], _kopf(g))
                    if min(ow / g[2], oh / g[3]) > KOPF_TIEFE:
                        haare.append((t, txt))
            if art in OBEN_PX and hoch and h >= SCHRIFT_GROSS and y * 1920 < OBEN_PX[art]:
                oben.append((t, txt))
            if art == "youtube" and y < YT_OBEN and h < YT_KLEIN:
                oben.append((t, txt))
            if art in ("ad", "short") and w > CAP_BREITE and 0.012 <= h <= 0.035 and abs(x + w / 2 - 0.5) < 0.06:
                breit.append((t, txt, (x, y, w, h)))

    # Schrift über dem Gesicht: Fehler ab 2 Bildern (0,4 s), ein einzelnes Bild ist meist Bewegungsunschärfe
    for a, z, txt, n in _abschnitte(ueber):
        x = {"art": "schrift_ueber_gesicht", "von": a, "bis": z, "text": " / ".join(sorted(txt, key=_lesbar, reverse=True)[:3]),
             "regel": "GRA-02/CAP-03"}
        if n >= 2:
            fehler.append(x)
        else:
            hinweise.append({**x, "art": "schrift_ueber_gesicht_kurz"})
    stellen = [(a, z) for a, z, _, _ in _abschnitte(haare) if z - a >= 0.4]
    if stellen:
        hinweise.append({"art": "schrift_am_kopf", "stellen": stellen, "regel": "GRA-02"})
    for a, z, txt, _ in [o for o in _abschnitte(oben) if o[1] - o[0] >= 0.4]:
        hinweise.append({"art": "schrift_oben", "von": a, "bis": z, "text": max(txt, key=_lesbar),
                         "zone": OBEN_PX.get(art), "regel": "YT-10" if art == "youtube" else ("SF-06/BLD-07" if art == "short" else "BLD-07")})
    # Untertitel wechseln alle 1–2 s; eine Zeile, die 2,5 s früher oder später genauso dasteht, ist Grafik (Folie, Beleg), kein Untertitel
    def steht(t, r):
        return any(abs(abs(t2 - t) - 2.5) < 0.11 and abs(r2[1] - r[1]) < 0.005 and abs(r2[2] - r[2]) < 0.01 for t2, _, r2 in breit)
    breit = [(t, txt) for t, txt, r in breit if not steht(t, r)]
    for a, z, txt, _ in [o for o in _abschnitte(breit) if o[1] - o[0] >= 0.4]:
        hinweise.append({"art": "zeile_breit", "von": a, "bis": z, "text": max(txt, key=_lesbar), "regel": "CAP-01"})

    # Gesicht verschwindet kurz und taucht an derselben Stelle wieder auf: vermutlich von einer Grafik verdeckt
    for a, z, _, _ in _abschnitte(ohne):
        z = min(z, e["dauer"])
        vor = sprecher_je_bild.get(round(a - 1 / FPS, 2))
        nach = sprecher_je_bild.get(round(z, 2))
        if z - a <= 1.5 and vor and nach and not _sprung(vor, nach):
            hinweise.append({"art": "gesicht_verdeckt", "von": a, "bis": z})
        elif z - a >= 0.4:
            info.append({"art": "ohne_gesicht", "von": a, "bis": z})

    # Schwarzbilder
    for a, z in d["schwarz"]:
        if z >= e["dauer"] - 0.6:
            (info if z - a <= SCHWARZ_ENDE_INFO else hinweise).append({"art": "schwarz_ende", "von": a, "bis": z})
        elif a < 0.05 and z - a < 0.1:
            info.append({"art": "schwarz_anfang", "von": a, "bis": z})
        else:
            fehler.append({"art": "schwarz", "von": a, "bis": z})

    # Harter Schnitt, davor und danach der Sprecher, aber Größe oder Lage springt (Jump-Cut am Sprecher)
    for t, s in d.get("schnitte", []):
        vor = sprecher_je_bild.get(round((int(t * FPS)) / FPS - 1 / FPS, 2)) or sprecher_je_bild.get(round(int(t * FPS) / FPS, 2))
        nach = sprecher_je_bild.get(round((int(t * FPS) + 2) / FPS, 2))
        mitte = lambda g: (g[0] + g[2] / 2, g[1] + g[3] / 2)
        if (vor and nach and _sprung(vor, nach) and abs(mitte(vor)[0] - mitte(nach)[0]) < 0.1
                and abs(mitte(vor)[1] - mitte(nach)[1]) < 0.1 and 0.7 < nach[2] / vor[2] < 1.43):
            # gleiche Lage im Bild, Größe springt: derselbe Sprecher in einer anderen Einstellung (kein Formwechsel, keine B-Roll)
            hinweise.append({"art": "sprung_am_sprecher", "bei": t, "groesse": round(nach[2] / vor[2], 2),
                             "regel": "SF-07/SF-08" if art == "short" else "SCH-09"})

    # Format und Dauer
    if art == "short" and (B, H) != (1080, 1920):
        fehler.append({"art": "format", "wert": f"{B}×{H}", "ziel": "1080×1920", "regel": "SF-06"})
    if art == "ad":
        if abs(B / H - 9 / 16) > 0.01:
            fehler.append({"art": "format", "wert": f"{B}×{H}", "ziel": "9:16", "regel": "AD-01"})
        if not AD_DAUER[0] <= e["dauer"] <= AD_DAUER[1]:
            hinweise.append({"art": "dauer", "wert": round(e["dauer"], 1), "ziel": f"{AD_DAUER[0]}–{AD_DAUER[1]} s", "regel": "AD-01"})
        erst = next((b["t"] for b in bilder if sprecher_je_bild.get(b["t"])), None)
        if erst is None or erst > AD_SPRECHER_AB:
            hinweise.append({"art": "sprecher_spaet", "wert": erst, "regel": "AD-02"})

    # Short: Gesicht mittig (SF-07)
    if art == "short":
        mitten = [g[0] + g[2] / 2 for g in sprecher_je_bild.values() if g]
        if len(mitten) >= max(10, 0.3 * len(bilder)):   # nur, wo Sprecher groß im Bild ist (nicht in der alten 16:9-Bauart)
            import statistics
            ab = statistics.median(abs(m - 0.5) for m in mitten)
            eintrag = {"art": "gesicht_mitte", "wert": round(ab * 100, 1), "ziel": f"< {SF07_MITTE * 100:.0f} %", "regel": "SF-07"}
            (fehler if ab >= SF07_MITTE else info).append(eintrag)

    # CTA am Ende: Ad „Kommentiere ‚Mail‘“ (PRF-09), Short-Endkarte „Kommentiere ‚Link‘“ (SF-10)
    if art in ("ad", "short"):
        ende = " ".join(s[4] for b in bilder if b["t"] >= e["dauer"] - CTA_FENSTER for s in b["s"]).lower()
        wort = "mail" if art == "ad" else "link"
        if "kommentier" not in ende or wort not in ende:
            hinweise.append({"art": "cta_fehlt", "wort": wort, "regel": "PRF-09" if art == "ad" else "SF-10",
                             "gelesen": "kommentier" in ende})
    # Short: Hook-Titel bei 0,5 s über dem Kopf (SF-11)
    if art == "short":
        titel = []
        for b in bilder:
            if HOOK_BEI[0] <= b["t"] <= HOOK_BEI[1]:
                kopf = sprecher_je_bild.get(b["t"])
                for s in b["s"]:
                    if _ist_schrift(s) and s[3] >= HOOK_H and (kopf is None or s[1] + s[3] <= _kopf(kopf)[1] + 0.01):
                        titel.append(s[4])
        if not titel:
            hinweise.append({"art": "hook_titel", "regel": "SF-11"})
        else:
            info.append({"art": "hook_titel_ok", "text": max(titel, key=_lesbar)})


# ------------------------------------------------------------------ Ausgabe
def _zeile(x):
    z = lambda k: grund.zeit(x[k])
    art = x["art"]
    r = f" ({x['regel']})" if x.get("regel") else ""
    zt = lambda lst: ", ".join(f"{grund.zeit(a)}–{grund.zeit(b)}" for a, b, *_ in lst)
    if art == "schrift_ueber_gesicht":
        return f"Schrift über dem Gesicht {z('von')}–{z('bis')}: „{x['text'][:60]}“{r}"
    if art == "schrift_ueber_gesicht_kurz":
        return f"Schrift streift das Gesicht nur ein Bild lang {z('von')}: „{x['text'][:40]}“ (Bewegung/Unschärfe? ansehen){r}"
    if art == "lautheit":
        return f"Lautheit {x['wert']} LUFS (Ziel {x['ziel']}){r}"
    if art == "spitze":
        return f"Spitze {x['wert']} dBTP (Ziel {x['ziel']}){r}"
    if art == "uebersteuert":
        return f"Übersteuert: {x['wert']} Abtastwerte am Vollausschlag, z. B. {zt(x['stellen'][:4])}{r}"
    if art == "schwarz":
        return f"Schwarzbild {z('von')}–{z('bis')}"
    if art == "schwarz_ende":
        return f"Schwarz am Ende {z('von')}–{z('bis')} ({x['bis'] - x['von']:.1f} s)"
    if art == "stille":
        return f"Stille {z('von')}–{z('bis')}"
    if art == "schrift_am_kopf":
        return "Schrift ragt in Haare/Kinn (Kopf-Sperrzone), nicht ins Gesicht: " + zt(x["stellen"]) + r
    if art == "schrift_oben":
        wo = f"in den obersten {x['zone']} px" if x.get("zone") else "klein ganz oben"
        return f"Schrift {wo} {z('von')}–{z('bis')}: „{x['text'][:50]}“{r}"
    if art == "zeile_breit":
        return f"Zeile breiter als {CAP_BREITE * 100:.0f} % des Bilds {z('von')}–{z('bis')}: „{x['text'][:50]}“{r}"
    if art == "gesicht_verdeckt":
        return f"Gesicht kurz weg {z('von')}–{z('bis')}, davor und danach an derselben Stelle – von Grafik verdeckt?"
    if art == "sprung_am_sprecher":
        return f"Harter Schnitt am Sprecher bei {grund.zeit(x['bei'])}, Größe ×{x['groesse']} – Jump-Cut?{r}"
    if art == "format":
        return f"Format {x['wert']} (Ziel {x['ziel']}){r}"
    if art == "dauer":
        return f"Dauer {x['wert']} s (Richtwert {x['ziel']}){r}"
    if art == "sprecher_spaet":
        return (f"Sprecher erst ab {grund.zeit(x['wert'])} im Bild (spätestens nach 1 s){r}" if x["wert"] is not None
                else f"Kein Sprecher im Bild gefunden{r}")
    if art == "gesicht_mitte":
        return f"Gesicht im Median {x['wert']} % der Breite aus der Mitte (Ziel {x['ziel']}){r}"
    if art == "cta_fehlt":
        return (f"Am Ende kein „Kommentiere ‚{x['wort'].capitalize()}‘“ gelesen"
                + (" (nur „Kommentiere“ erkannt)" if x["gelesen"] else "") + f" – Endkarte ansehen{r}")
    if art == "hook_titel":
        return f"Bei 0,5 s kein Titel über dem Kopf gelesen{r}"
    if art == "kein_ton":
        return "Kein Ton im Export"
    if art == "phase":
        return (f"Stereo: in Mono (Handy-Lautsprecher) {x['wert']} dB leiser, Korrelation {x['korrelation']} – "
                f"ein Kanal verpolt?")
    if art == "kanal_ungleich":
        return f"Links/rechts {x['wert']:+.1f} dB verschieden – ein Kanal leiser oder stumm?"
    if art == "musik_laut":
        wo = f", v. a. {zt(x['stellen'])}" if x.get("stellen") else ""
        return (f"Musik/Bett nur {x['wert']} dB unter der Stimme (Stimme {x['stimme']}, Pausen {x['bett']} LUFS, Hinweis unter "
                f"{x['grenze']:.0f} dB; {x['geeicht']}){wo}{r}")
    if art == "sprung":
        return f"Lautstärkesprung {x['wert']:+.1f} dB ({x['was']}) bei {grund.zeit(x['bei'])}"
    if art == "stimme_schwankt":
        return ("Stimme je Abschnitt ungleich laut (Median " + str(x["median"]) + " LUFS): "
                + ", ".join(f"{grund.zeit(a)}–{grund.zeit(b)} {d:+.1f} dB" for a, b, d in x["stellen"]))
    if art == "stimme_ende":
        return (f"Stimme der Endkarte {x['ende']} LUFS, davor {x['davor']} LUFS: {x['diff']:+.1f} LU (Ziel {x['ziel']}, "
                f"ab {grund.zeit(x['ab'])}){r}")
    if art == "knackser":
        return "Knackser/harter Schnitt im Ton (Impuls über 16,5 kHz): " + ", ".join(grund.zeit(t) for t, *_ in x["stellen"])
    if art == "loch":
        return "Ton fällt kurz ganz weg: " + zt(x["stellen"])
    if art == "dc":
        return f"Gleichspannung im Ton {x['wert']} – Knackser beim Schneiden möglich"
    if art == "ohne_gesicht":
        return f"{z('von')}–{z('bis')}"
    return json.dumps(x, ensure_ascii=False)


def holen(datei, neu=False):
    """Messung aus dem Speicher (passende Version) oder neu messen."""
    o = grund.ordner(datei)
    d = None if neu else grund.lade(o, DATEI)
    if d is None or d.get("version") != VERSION or "bilder" not in d:
        d = messen(datei, o)
        grund.sichere(o, DATEI, d)
    return d, o


def befehl(a):
    datei = Path(a.datei).expanduser().resolve()
    d, o = holen(datei, a.neu)
    e = d["eckdaten"]
    art, grund_art = (a.art, "Schalter --art") if getattr(a, "art", None) else art_erkennen(datei, e, d["video"])
    fehler, hinweise, info = bewerten(d, art)
    # Bewertung mitspeichern (die Messung bleibt dieselbe; eine andere --art bewertet nur neu)
    d.update({"art": art, "fehler": fehler, "hinweise": hinweise, "info": info})
    grund.sichere(o, DATEI, d)
    if a.json:
        alles = getattr(a, "alles", False)
        aus = {k: v for k, v in d.items() if alles or k != "bilder"}
        # „ton“ hat dieselbe Form wie bis Version 1 (lufs, spitze, lra, stille); die neuen Ton-Messwerte stehen in „ton_mess“,
        # die Lautheits-Reihen (alle 0,1 s) nur mit --alles in „ton_reihen“
        aus["ton"] = d["ebur128"]
        aus["ton_mess"] = {k: v for k, v in (d["ton"] or {}).items() if not k.startswith("reihe_")}
        if alles:
            aus["ton_reihen"] = {k: v for k, v in (d["ton"] or {}).items() if k.startswith("reihe_")}
        aus["schrift"] = [{"t": b["t"], "rahmen": s[:4], "text": s[4]} for b in d["bilder"] for s in b["s"] if _ist_schrift(s)]
        print(json.dumps(aus, ensure_ascii=False))
        return 1 if fehler else 0
    namen = {"ad": "Ad", "short": "Short", "youtube": "YouTube", "ton": "nur Ton"}
    kopf = f"Prüfung: {datei.name} · "
    if d["video"]:
        kopf += f"{e['breite']}×{e['hoehe']} · {e['fps']} fps · "
    print(kopf + f"{e['dauer']:.1f} s · Art: {namen[art]} ({grund_art}; ändern mit --art)")
    arten = {x["art"] for x in fehler}
    if d["video"]:
        if "schrift_ueber_gesicht" not in arten:
            print("✓ Keine Schrift über dem Gesicht")
        if "schwarz" not in arten:
            print("✓ Keine Schwarzbilder im Video")
    t = next((x for x in info if x["art"] == "ton_werte"), None)
    if t and not arten & {"lautheit", "spitze", "uebersteuert"}:
        print(f"✓ Ton {t['lufs']} LUFS, Spitze {t['spitze']} dBTP")
    for x in fehler:
        print("✗ " + _zeile(x))
    for x in hinweise:
        print("! " + _zeile(x))
    if t:
        print(f"· Ton gemessen (nicht gehört): Stimme {t['stimme']} LUFS beim Sprechen, Pausen/Musik {t['bett']} LUFS "
              f"(Abstand {t['abstand']} dB; 90./15. Perzentil {t['p90_p15']} dB), LRA {t['lra']} LU, Mono {t['mono']} dB, "
              f"Korrelation {t['korrelation']} · Sprechzeiten aus {'ac worte' if t['quelle'] == 'worte' else t['quelle']}"
              + ("" if t.get("knackser_pruefbar") else " · Knackser nicht prüfbar (nichts über 16,5 kHz)"))
    for x in info:
        if x["art"] == "stimme_ende_ok":
            print(f"· Endkarte: Stimme {x['ende']} LUFS, davor {x['davor']} LUFS ({x['diff']:+.1f} LU, SF-10 ± 1)")
        elif x["art"] == "gesicht_mitte":
            print(f"· Gesicht im Median {x['wert']} % aus der Mitte (SF-07 < 2 %)")
        elif x["art"] == "hook_titel_ok":
            print(f"· Hook-Titel bei 0,5 s: „{x['text'][:40]}“")
        elif x["art"] == "schwarz_ende":
            print(f"· Ausblendung: {_zeile(x)}")
    og = [x for x in info if x["art"] == "ohne_gesicht"]
    if og:
        print("· Ohne Gesicht: " + ", ".join(_zeile(x) for x in og))
    if d.get("schnitte"):
        print(f"· Harte Schnitte: {len(d['schnitte'])}")
    print(f"Ergebnis: {len(fehler)} Fehler, {len(hinweise)} Hinweise · {o / DATEI}")
    return 1 if fehler else 0
