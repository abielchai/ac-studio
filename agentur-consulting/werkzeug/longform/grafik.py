"""Baut aus plan.json (Schnitt) und folien.py (Inhalte) die HyperFrames-Komposition des ganzen Videos.

  python grafik.py            schreibt HyperFrames\\index.html (Vorschau mit Sprecher und Ton),
                              HyperFrames\\overlay.html (nur Grafik, durchsichtig, für den Export nach Resolve)
                              und layout.json (Lage von Sprecher und Unschärfe pro Abschnitt, für bild.py)
  python grafik.py bilder     rechnet danach von jeder Folie ein Standbild (stills\\folien\\)

Aufbau des Bildes: Der Sprecher füllt immer das ganze Bild. Für die Präsentation rückt er nach rechts und von links
schiebt sich eine weichgezeichnete, abgedunkelte Fläche herein ("Glas"), auf der die Folie steht.
Modi: voll (nur Sprecher), split (Folie links), betont (großer Text über dem Sprecher), karte (Kapitel, alles unscharf),
broll (B-Roll statt Sprecher).
"""
import html
import json
import os
import re
import subprocess
import sys
from pathlib import Path

HIER = Path(__file__).parent
HF = HIER.parent / "HyperFrames"
# Abiel 23.11.: zwei Versionen des Anfangs. VARIANTE=2 baut die Effekt-Version in einen eigenen Vorschau-Ordner auf C:
# (eigene index.html; assets ist dort eine Verknüpfung auf HyperFrames\assets, auf der exFAT-SSD geht das nicht).
# Ohne Angabe die normale Version mit B-Roll-Jump-Cuts in HyperFrames.
VARIANTE = os.environ.get("VARIANTE", "1")
ZIEL = {"1": HF, "2": Path(r"C:\Users\<nutzer>\Documents\Agentur Consulting\YouTube\01 - Version 2 (Effekte)"),
        # VARIANTE=3: Version 2 + nummerierte B-Roll-Optionen zum Abnicken (Abiel 23.11. nachmittags)
        "3": Path(r"C:\Users\<nutzer>\Documents\Agentur Consulting\YouTube\01 - B-Roll-Optionen")}[VARIANTE]
PLAN = json.loads((HIER / "plan.json").read_text(encoding="utf-8"))
FPS = 30000 / 1001
W = PLAN["worte"]
GESAMT = PLAN["bilder"] / FPS
norm = lambda s: s.lower().strip(" ,.?!:;\"„“”'-…")
WN = [norm(w["text"]) for w in W]
AUGE = (0.513, 0.435)          # Augenpunkt im A-Roll (Anteil von Breite, Höhe)
AUGE_Y = 396                   # Augenhöhe im fertigen Bild (oberes Drittel)

# Modus: Augen-x, Größen (wechseln an Schnitten), Glas-Kante, Breite des Verlaufs, Abdunklung
MODI = {
    "voll":   dict(ex=960,  s=(1.10, 1.19), edge=0,    fade=300, tint=0.0),
    # Auftraggeber 24.11.: Schrift überall zu groß -> Folie auf 0,78 verkleinert, Fläche entsprechend schmaler (vorher ex 1440, edge 1010)
    "split":  dict(ex=1400, s=(1.06, 1.13), edge=900, fade=220, tint=0.88),
    # Auftraggeber 24.11.: für zwei Wörter nicht abdunkeln und nicht die Kamera schieben -> Sprecher bleibt wie bei „voll“,
    # die Wörter stehen links und rechts neben dem Kopf (vorher ex 1310, s 1.15/1.21, edge 1240, fade 980, tint 0.80)
    "betont": dict(ex=960,  s=(1.10, 1.19), edge=0,    fade=300, tint=0.0),
    # Kapitelkarte: alles unscharf; der Sprecher steht wie bei den Folien rechts, damit beim Wechsel zur Folie nichts springt
    "karte":  dict(ex=1400, s=(1.06, 1.13), edge=2800, fade=800, tint=0.70),
    "broll":  dict(ex=960,  s=(1.10, 1.10), edge=0,    fade=300, tint=0.0),
}
WEICH = 0.8                    # Dauer einer weichen Fahrt zwischen zwei Modi


def suche(phrase, ab):
    ziel = [norm(x) for x in phrase.split()]
    for i in range(ab, len(W) - len(ziel) + 1):
        if WN[i:i + len(ziel)] == ziel:
            return i, i + len(ziel) - 1
    um = " ".join(w["text"] for w in W[ab:ab + 40])
    raise SystemExit(f"Anker nicht gefunden: {phrase!r}\n  gesucht ab: {um}")


def bildzeit(t):
    return round(t * FPS) / FPS


def loese(visuals):
    """Setzt für jedes Visual von/bis und ersetzt @[Wörter] im HTML durch data-t (Sekunden)."""
    cur, aus = 0, []
    for v in visuals:
        v = dict(v)
        if v.get("von_i") is not None:                 # B-Roll aus dem Plan: Wortstelle steht fest (kein Suchen)
            i = v["von_i"]
            cur = max(cur, i)
        else:
            i, _ = suche(v["von"], cur)
            cur = i
        v["t0"] = bildzeit(max(0, W[i]["start"] - v.get("vor", 0.25)))

        def anker(m):
            nonlocal cur
            p = m.group(1)
            if p.startswith("+"):
                return f'data-r="{float(p):.3f}"'            # relativ zum Beginn des Visuals (der kann sich noch auf einen Schnitt verschieben)
            j, _ = suche(p, cur)
            cur = j
            return f'data-t="{W[j]["start"]:.3f}"'
        v["h"] = re.sub(r"@\[(.*?)\]", anker, v.get("h", ""))
        # @v[Versatz|Dauer] an einem <video>: Start und Dauer des eingebetteten Clips
        zaehler = [0]

        def clip(m):
            zaehler[0] += 1
            rel, dauer = (float(x) for x in m.group(1).split("|"))
            return f'id="vc{len(aus):02d}{zaehler[0]}" data-start="%%{rel}%%" data-duration="{dauer:.3f}"'
        v["h"] = re.sub(r"@v\[(.*?)\]", clip, v["h"])
        b = v.get("bis")
        if b is None:
            v["t1"] = None
        elif b.startswith("+"):
            v["t1"] = bildzeit(v["t0"] + float(b))
        else:
            j, k = suche(b, cur)
            cur = j
            v["t1"] = bildzeit(W[k]["end"] + v.get("nach", 0.4))
        aus.append(v)
    for a, b in zip(aus, aus[1:] + [None]):
        if a["t1"] is None:
            a["t1"] = bildzeit(b["t0"] - 0.04) if b else GESAMT
        if b and b.get("plan") and a["t1"] > b["t0"]:              # B-Roll aus dem Plan schneidet über das Ende einer Folie
            a["t1"] = bildzeit(b["t0"])
        if b and 0 < a["t1"] - b["t0"] < 0.7:                      # knappe Überschneidung: das frühere endet eher
            a["t1"] = bildzeit(b["t0"] - 0.04)
        if b and a["t1"] > b["t0"]:
            raise SystemExit(f"Visuals überlappen: {a['von']!r} endet {a['t1']:.2f}, {b['von']!r} beginnt {b['t0']:.2f}")
    return aus


def lage(modus, s):
    """x, y, s des Sprecherbildes (1920x1080, Ursprung oben links)."""
    m = MODI[modus]
    x = m["ex"] - AUGE[0] * 1920 * s
    x = max(1920 - 1920 * s, x)
    if modus in ("voll", "karte", "broll"):
        x = min(0, x)
    y = min(0, max(1080 - 1080 * s, AUGE_Y - AUGE[1] * 1080 * s))
    return [round(x, 2), round(y, 2), round(s, 5), m["edge"], m["fade"], m["tint"]]


MIN_LUECKE = 4.0      # kürzere Pausen zwischen zwei Visuals gibt es nicht: das vorige bleibt stehen, bis das nächste kommt
MIN_DAUER = 2.6       # so lange steht ein Visual mindestens
VOR_SCHNITT, NACH_SCHNITT = 1.6, 0.7   # liegt ein Schnitt so nah vor/nach einem Einsatz, fällt der Einsatz auf den Schnitt
DECKEN = 0.4          # B-Rolls beginnen so viel vor einem Schnitt (und enden so viel danach), damit der Schnitt darunter liegt


def ordne(vis):
    """Feedback Abiel 20.11.: keine Schnitte kurz vor einer Grafik, nichts verschwindet und kommt eine Sekunde später wieder.
    Legt Beginn und Ende der Visuals auf Schnitte in der Nähe, schließt kurze Lücken, sorgt für Mindestdauern."""
    takes = [bildzeit(t["bild"] / FPS) for t in PLAN["takes"]]
    schnitte = sorted({bildzeit(s["bild"] / FPS) for s in PLAN["stuecke"]} - {0.0})      # der Filmanfang ist kein Schnitt
    takes = [t for t in takes if t > 0]
    nahe = lambda t, vor, nach, liste=schnitte: min((c for c in liste if -vor <= c - t <= nach), key=lambda c: abs(c - t), default=None)
    n = len(vis)
    # 1. Mindestdauer und kurze Lücken
    for i, v in enumerate(vis):
        nxt = vis[i + 1] if i + 1 < n else None
        grenze = nxt["t0"] if nxt else GESAMT
        if v["m"] != "broll" and v["t1"] - v["t0"] < MIN_DAUER:
            v["t1"] = min(grenze, v["t0"] + MIN_DAUER)
        if nxt:
            luecke = nxt["t0"] - v["t1"]
            if v["m"] != "broll" and 0 < luecke < (MIN_LUECKE if nxt["m"] != "broll" else 1.6):
                v["t1"] = nxt["t0"]                                    # stehen lassen, bis das Nächste kommt
            elif v["m"] == "broll" and 0 < luecke < 1.6:
                nxt["t0"] = v["t1"]                                    # nach dem B-Roll gleich weiter (auch B-Roll auf B-Roll)
    # 2. Einsätze und Enden auf nahe Schnitte legen
    for i, v in enumerate(vis):
        vor = vis[i - 1] if i else None
        nxt = vis[i + 1] if i + 1 < n else None
        uebergabe = vor is not None and abs(vor["t1"] - v["t0"]) < 0.06
        if v["m"] == "karte":
            c = nahe(v["t0"], VOR_SCHNITT, NACH_SCHNITT, takes)
            if c is not None:                                           # Kapitelkarte: Unschärfe kommt vor dem Schnitt, der Schnitt liegt darunter
                v["t0"], v["lt0"] = bildzeit(c - 0.3), bildzeit(c - 0.45)
                if vor is not None and vor["t1"] > v["lt0"] - MIN_LUECKE:
                    vor["t1"] = v["lt0"]                               # vorige Folie bleibt, bis die Karte übernimmt
                continue
        c = nahe(v["t0"], VOR_SCHNITT, NACH_SCHNITT)
        if c is not None and c < v["t1"] - 1.2 and (vor is None or c >= vor["t0"] + 1.2):
            if v["m"] == "broll" and v["t1"] - c > v.get("max_dauer", 4.4):
                c = None
        else:
            c = None
        if c is not None:
            if v["m"] == "broll":
                # Abiel 22.11.: B-Roll nicht genau auf den Schnitt, sondern kurz davor: der Schnitt liegt dann unter der B-Roll
                # und ist nie zu sehen (auch nicht, wenn die B-Roll in der Vorschau einen Moment zu spät lädt).
                c = bildzeit(c - DECKEN)
                if vor is not None and c < vor["t0"] + 1.2:
                    c = None
            if c is not None:
                v["t0"], v["hart_a"] = c, True
                if vor is not None and (uebergabe or vor["t1"] > c):
                    vor["t1"] = c
                    if v["m"] == "broll":
                        vor["hart_e"] = True                           # vorige Folie bleibt bis zur B-Roll stehen, kein Ausblenden davor
    for i, v in enumerate(vis):
        nxt = vis[i + 1] if i + 1 < n else None
        if nxt is not None and abs(nxt["t0"] - v["t1"]) < 0.06:
            continue                                                    # direkte Übergabe, schon geregelt
        grenze = (nxt.get("lt0", nxt["t0"]) - 3.0) if nxt else GESAMT
        c = nahe(v["t1"], 0.7, VOR_SCHNITT)
        if v["m"] == "broll" and c is not None:
            # B-Roll endet erst kurz nach dem Schnitt (deckt ihn ab), statt genau darauf
            c = bildzeit(c + DECKEN)
            if v["t0"] + 1.5 < c <= (nxt.get("lt0", nxt["t0"]) if nxt else GESAMT) and c - v["t0"] <= v.get("max_dauer", 4.4) + DECKEN:
                v["t1"], v["hart_e"] = c, True
            continue
        if c is not None and v["t0"] + 1.5 < c <= grenze:
            v["t1"], v["hart_e"] = c, True
    for a, b in zip(vis, vis[1:]):
        if a["t1"] > b.get("lt0", b["t0"]) + 1e-6:
            a["t1"] = b.get("lt0", b["t0"])
        # nach dem Vorziehen einer B-Roll keine kurze Sprecher-Lücke davor: die Folie bleibt bis zur B-Roll stehen
        if b["m"] == "broll" and a["m"] != "broll" and 0 < b["t0"] - a["t1"] < 1.6:
            a["t1"], a["hart_e"] = b["t0"], True
    return vis


def bericht(vis):
    """Liste aller Einsätze mit Abstand zum nächsten Schnitt davor: zeigt, ob noch ein Schnitt kurz vor einer Grafik liegt."""
    schnitte = sorted({bildzeit(s["bild"] / FPS) for s in PLAN["stuecke"]} - {0.0})
    auff = 0
    for i, v in enumerate(vis):
        davor = [v["t0"] - c for c in schnitte if 0.04 < v.get("lt0", v["t0"]) - c < 1.8]
        danach = [c - v["t0"] for c in schnitte if 0.04 < c - v["t0"] < 0.8]
        nxt = vis[i + 1].get("lt0", vis[i + 1]["t0"]) - v["t1"] if i + 1 < len(vis) else 99
        probleme = []
        if v["m"] == "broll":
            # B-Roll: jeder Schnitt in der Nähe muss mindestens 0,25 s unter der B-Roll liegen
            for c in schnitte:
                if v["t0"] - 1.8 < c < v["t0"] + 0.25:
                    probleme.append(f"Schnitt {v['t0'] - c:+.2f} s am Beginn nicht abgedeckt")
                if v["t1"] - 0.25 < c < v["t1"] + 0.8:
                    probleme.append(f"Schnitt {c - v['t1']:+.2f} s am Ende nicht abgedeckt")
        elif v["m"] != "karte":
            if davor:
                probleme.append(f"Schnitt {davor[-1]:.2f} s davor")
            if danach:
                probleme.append(f"Schnitt {danach[0]:.2f} s danach")
        if 0.06 < nxt < MIN_LUECKE - 0.01 and not (v["m"] == "broll" or vis[i + 1]["m"] == "broll"):
            probleme.append(f"Lücke {nxt:.1f} s")
        if v["t1"] - v["t0"] < 1.6:
            probleme.append(f"nur {v['t1'] - v['t0']:.1f} s")
        if probleme:
            auff += 1
            print(f"  {i:2d} {v['m']:6s} {v['t0']:7.2f}-{v['t1']:7.2f}  {v['von'][:28]:28s}  " + ", ".join(probleme))
    print("Ablaufprüfung:", "nichts auffällig" if not auff else f"{auff} Stellen")


def baue_layout(vis):
    """Abschnitte mit Anfangs- und Endlage: [{t0, t1, a, b, e, modus}]"""
    takes = [bildzeit(t["bild"] / FPS) for t in PLAN["takes"]]
    stuecke = [bildzeit(s["bild"] / FPS) for s in PLAN["stuecke"]]
    pausen = [t for t in stuecke if t not in takes]
    alle = set(stuecke)
    iv, t = [], 0.0
    for v in vis:
        a = v.get("lt0", v["t0"])
        if a > t + 1e-6:
            iv.append([t, a, "voll", None])
        iv.append([a, v["t1"], v["m"], v])
        t = v["t1"]
    if t < GESAMT - 1e-6:
        iv.append([t, GESAMT, "voll", None])
    grenzen = []
    for a, b in zip(iv, iv[1:]):
        g = a[1]
        if a[2] == b[2]:
            continue
        hart = "broll" in (a[2], b[2]) or any(abs(g - c) < 1e-4 for c in alle)
        if not hart and b[2] != "karte":
            if a[2] in ("voll", "betont"):        # Fahrt soll fertig sein, wenn der Text erscheint (Betonung steht seit 24.11. wie „voll“)
                g = max(a[0] + 0.5, g - 0.32)
            elif b[2] in ("voll", "betont"):      # erst Text weg, dann zurückfahren
                g = min(b[1] - 0.5, g + 0.32)
        a[1] = b[0] = g
        grenzen.append((g, hart))
    weich = {g for g, h in grenzen if not h}
    bruch = sorted(set([0.0, GESAMT] + takes + pausen + [g for g, _ in grenzen]))
    modus_bei = lambda t: next((i[2] for i in iv if i[0] - 1e-6 <= t < i[1] - 1e-6), iv[-1][2])
    segs, zi, mikro = [], 0, 0
    for t0, t1 in zip(bruch, bruch[1:]):
        if t1 - t0 < 1e-6:
            continue
        if t0 in takes and t0 > 0:
            zi, mikro = 1 - zi, 0
        elif t0 in pausen:
            mikro = 1 - mikro
        m = modus_bei(t0 + 1e-4)
        s0 = MODI[m]["s"][zi] + 0.03 * mikro
        ha, hb = (WEICH / 2 if t0 in weich else 0), (WEICH / 2 if t1 in weich else 0)
        if t1 - t0 < ha + hb + 0.1:
            k = max(0.0, (t1 - t0 - 0.1) / max(1e-6, ha + hb))
            ha, hb = ha * k, hb * k
        drift = lambda t: min(0.035, 0.0013 * (t - t0))
        segs.append({"t0": t0 + ha, "t1": t1 - hb, "a": lage(m, s0 + drift(t0 + ha)), "b": lage(m, s0 + drift(t1 - hb)), "e": 0, "modus": m})
    aus = []
    for a, b in zip(segs, segs[1:] + [None]):
        aus.append(a)
        if b and b["t0"] - a["t1"] > 1e-6:
            aus.append({"t0": a["t1"], "t1": b["t0"], "a": a["b"], "b": b["a"], "e": 1, "modus": "fahrt"})
    for s in aus:
        s["t0"], s["t1"] = round(s["t0"], 4), round(s["t1"], 4)
    return aus, iv


def baue_layout_alt(vis):
    """(alte Fassung vom 19.11., nicht mehr benutzt)"""
    takes = [bildzeit(t["bild"] / FPS) for t in PLAN["takes"]]
    stuecke = [bildzeit(s["bild"] / FPS) for s in PLAN["stuecke"]]
    pausen = [t for t in stuecke if t not in takes]
    # Modus-Intervalle
    iv, t = [], 0.0
    for v in vis:
        if v["t0"] > t + 1e-6:
            iv.append([t, v["t0"], "voll", None])
        iv.append([v["t0"], v["t1"], v["m"], v])
        t = v["t1"]
    if t < GESAMT - 1e-6:
        iv.append([t, GESAMT, "voll", None])
    # sehr kurze "voll"-Lücken zwischen zwei Folien schließen (kein Hin und Her)
    for k in range(1, len(iv) - 1):
        if iv[k][2] == "voll" and iv[k][1] - iv[k][0] < 1.6:
            if iv[k - 1][2] not in ("voll", "broll") and iv[k + 1][2] != "voll":
                iv[k][2] = iv[k - 1][2]            # Folie bleibt stehen, bis das Nächste kommt
            elif iv[k - 1][2] == "broll" and iv[k + 1][2] not in ("voll", "broll"):
                iv[k][2] = iv[k + 1][2]            # nach einem B-Roll gleich in die Lage des nächsten Visuals schneiden
    # Grenzen: an Schnitte in der Nähe legen (dann harter Wechsel), sonst weiche Fahrt
    grenzen = []                                  # (Zeit, hart?)
    for a, b in zip(iv, iv[1:]):
        g, hart = a[1], False
        if a[2] == b[2]:
            continue
        if "broll" in (a[2], b[2]):
            hart = True
        else:
            nah = [c for c in takes if -0.7 <= c - g <= 0.2]
            if nah:
                g, hart = nah[0], True
                # Text darf nie über einen harten Lagewechsel hinaus stehen (sonst liegt er kurz auf dem Sprecher)
                if a[3] is not None and a[3]["t1"] > g:
                    a[3]["t1"] = g
                if b[3] is not None and b[3]["t0"] < g:
                    b[3]["t0"] = g
            elif a[2] == "voll":                  # Fahrt soll fertig sein, wenn der Text erscheint
                g = max(a[0] + 0.5, g - 0.32)
            elif b[2] == "voll":                  # erst Text weg, dann zurückfahren
                g = min(b[1] - 0.5, g + 0.32)
        a[1] = b[0] = g
        grenzen.append((g, hart))
    weich = {g for g, h in grenzen if not h}
    bruch = sorted(set([0.0, GESAMT] + takes + pausen + [g for g, _ in grenzen]))
    modus_bei = lambda t: next(i[2] for i in iv if i[0] - 1e-6 <= t < i[1] - 1e-6 or i is iv[-1])
    segs, zi, mikro = [], 0, 0
    for t0, t1 in zip(bruch, bruch[1:]):
        if t1 - t0 < 1e-6:
            continue
        if t0 in takes and t0 > 0:
            zi, mikro = 1 - zi, 0
        elif t0 in pausen:
            mikro = 1 - mikro
        m = modus_bei(t0 + 1e-4)
        s0 = MODI[m]["s"][zi] + 0.03 * mikro
        ha, hb = (WEICH / 2 if t0 in weich else 0), (WEICH / 2 if t1 in weich else 0)
        if t1 - t0 < ha + hb + 0.1:
            ha = hb = min(ha, hb, (t1 - t0) / 2 - 0.05) if ha and hb else min(max(ha, hb), (t1 - t0) - 0.1)
            ha, hb = (ha if t0 in weich else 0), (hb if t1 in weich else 0)
        drift = lambda t: min(0.035, 0.0013 * (t - t0))
        segs.append({"t0": t0 + ha, "t1": t1 - hb, "a": lage(m, s0 + drift(t0 + ha)), "b": lage(m, s0 + drift(t1 - hb)), "e": 0, "modus": m})
    aus = []
    for a, b in zip(segs, segs[1:] + [None]):
        aus.append(a)
        if b and b["t0"] - a["t1"] > 1e-6:
            aus.append({"t0": a["t1"], "t1": b["t0"], "a": a["b"], "b": b["a"], "e": 1, "modus": "fahrt"})
    for s in aus:
        s["t0"], s["t1"] = round(s["t0"], 4), round(s["t1"], 4)
    return aus, iv


def fmt(text):
    """*kursiv* und | als Zeilenumbruch"""
    return re.sub(r"\*(.+?)\*", r"<em>\1</em>", text).replace("|", "<br>")


CSS = r'''
@font-face { font-family: "Inter Tight"; src: url("assets/fonts/InterTight_wght.ttf") format("truetype"); font-weight: 100 900; font-display: block; }
@font-face { font-family: "Newsreader"; src: url("assets/fonts/Newsreader-Italic_opsz-wght.ttf") format("truetype"); font-weight: 200 800; font-style: italic; font-display: block; }
:root { --text: #f4f5f7; --grau: #a3a9b6; --matt: #6c7382; --strich: rgba(255,255,255,.17); --blau: #5b9dff; --blau2: #0062f5; }
* { box-sizing: border-box; }
html, body { margin: 0; background: #000; }
#root { position: relative; width: 1920px; height: 1080px; overflow: hidden; background: #080808; font-family: "Inter Tight", sans-serif; color: var(--text);
        --edge: 0; --fade: 300; --tint: 0; -webkit-font-smoothing: antialiased; }
.ebene { position: absolute; inset: 0; }
#kopf { position: absolute; inset: 0; overflow: hidden; }
#kopfbild { position: absolute; left: 0; top: 0; width: 1920px; height: 1080px; will-change: transform; transform-origin: 0 0; }
#kopfbild video, .broll { position: absolute; inset: 0; width: 100%; height: 100%; object-fit: cover; }
.broll { will-change: transform; }
#glas { backdrop-filter: blur(42px); -webkit-backdrop-filter: blur(42px);
        -webkit-mask-image: linear-gradient(90deg, #000 calc((var(--edge) - var(--fade)) * 1px), transparent calc(var(--edge) * 1px));
        mask-image: linear-gradient(90deg, #000 calc((var(--edge) - var(--fade)) * 1px), transparent calc(var(--edge) * 1px)); }
#tint { background: linear-gradient(90deg, rgb(8 8 8 / var(--tint)) calc((var(--edge) - var(--fade)) * 1px), rgb(8 8 8 / 0) calc(var(--edge) * 1px)); }
.vis { position: absolute; inset: 0; opacity: 0; }
.vis [data-t], .vis [data-r] { opacity: 0; will-change: transform, opacity; }
.zl { display: block; will-change: transform, opacity; }
.zk { display: block; overflow: hidden; padding: .12em .3em .22em .12em; margin: -.12em -.3em -.22em -.12em; }
em { font-family: "Newsreader", serif; font-style: italic; font-weight: 500; letter-spacing: -0.02em; color: var(--blau); white-space: nowrap; }
.wm { display: inline-block; clip-path: inset(-.16em -.14em -.26em -.14em); } .wm.offen { clip-path: none; } .wi { display: inline-block; }
/* ---------- Folie links ---------- */
.folie { position: absolute; left: 96px; top: 0; width: 760px; height: 1080px; transform: scale(.82); transform-origin: 0 42%; }   /* Auftraggeber 24.11.: Schrift kleiner */
.oben { position: absolute; left: 0; right: 0; top: 68px; display: flex; justify-content: space-between; align-items: center; font-size: 25px; font-weight: 500; color: var(--grau); letter-spacing: 0; }
.oben b { font-weight: 600; color: var(--text); margin-right: 12px; font-variant-numeric: tabular-nums; }
.oben .fort { display: flex; gap: 8px; } .oben .fort i { width: 44px; height: 4px; border-radius: 2px; background: rgba(255,255,255,.2); }
.oben .fort i.war { background: rgba(255,255,255,.62); } .oben .fort i.ist { background: var(--blau); }
.folie h1 { position: absolute; left: 0; top: 150px; width: 780px; margin: 0; font-weight: 600; font-size: 82px; line-height: 1.04; letter-spacing: -0.034em; }
.folie h1.gross { font-size: 112px; line-height: 1.02; letter-spacing: -0.04em; }
.folie h1 em { font-size: 1.09em; line-height: 0; }
.inhalt { position: absolute; left: 0; top: 386px; width: 760px; }
.inhalt.eins { top: 296px; } .inhalt.tief { top: 448px; } .inhalt.oben0 { top: 150px; }
.label { margin: 0 0 16px; font-size: 27px; font-weight: 500; line-height: 1.3; color: var(--grau); }
.liste { list-style: none; margin: 0; padding: 0; }
.liste li { display: flex; align-items: baseline; gap: 26px; padding: 21px 0 23px; border-top: 1px solid var(--strich); font-size: 45px; font-weight: 500; line-height: 1.14; letter-spacing: -0.02em; }
.liste li:last-child { border-bottom: 1px solid var(--strich); }
.liste.stark li { padding: 24px 0 27px; font-size: 50px; font-weight: 600; letter-spacing: -0.027em; }
.liste.klein li { padding: 18px 0 20px; font-size: 42px; }
.liste .nr { flex: none; width: 44px; font-weight: 600; color: var(--blau); font-variant-numeric: tabular-nums; }
.liste small { display: block; margin-top: 9px; font-size: 30px; font-weight: 400; line-height: 1.25; letter-spacing: -0.005em; color: var(--grau); }
.liste li.nein, .nein { color: #868d9c; text-decoration: line-through; text-decoration-color: rgba(255,255,255,.34); text-decoration-thickness: 2px; }
.gross2 { margin: 0; font-size: 58px; font-weight: 600; line-height: 1.16; letter-spacing: -0.03em; }
.mittel { margin: 0; font-size: 42px; font-weight: 500; line-height: 1.26; letter-spacing: -0.02em; }
.klein { margin: 0; font-size: 31px; font-weight: 500; line-height: 1.34; color: var(--grau); }
.klein b, .mittel b { color: var(--text); font-weight: 600; }
.trenn { height: 1px; background: var(--strich); margin: 30px 0 28px; }
.zahl { display: block; font-size: 236px; font-weight: 600; line-height: .86; letter-spacing: -0.055em; font-variant-numeric: tabular-nums; margin-left: -10px; }
.zahl.m { font-size: 150px; line-height: .95; margin-left: -4px; } .zahl span { font-size: .5em; letter-spacing: -0.03em; margin-left: .06em; }
.zitat { margin: 0; font-family: "Newsreader", serif; font-style: italic; font-weight: 500; font-size: 78px; line-height: 1.06; letter-spacing: -0.025em; }
.raster { display: grid; gap: 12px; }
.raster i { display: block; width: 100%; aspect-ratio: 1; border-radius: 50%; background: rgba(255,255,255,.24); }
.raster i.an { background: var(--blau); box-shadow: 0 0 18px rgba(91,157,255,.55); }
.balken { height: 8px; background: var(--text); transform-origin: 0 50%; } .balken.blau { background: var(--blau); }
.kasten { border: 1px solid var(--strich); border-radius: 18px; padding: 26px 28px 28px; background: rgba(255,255,255,.045); }
.kasten.blau { border-color: rgba(91,157,255,.7); background: rgba(0,98,245,.2); }
.zwei { display: grid; grid-template-columns: 1fr 1fr; gap: 18px; } .drei { display: grid; grid-template-columns: repeat(3, 1fr); gap: 14px; }
.fenster { border-radius: 18px; overflow: hidden; background: #fff; box-shadow: 0 30px 80px rgba(0,0,0,.55), 0 0 0 1px rgba(255,255,255,.12); }
.fenster .leiste { height: 40px; background: #e9eaee; display: flex; align-items: center; gap: 8px; padding: 0 16px; }
.fenster .leiste i { width: 12px; height: 12px; border-radius: 50%; background: #ff5f57; } .fenster .leiste i:nth-child(2) { background: #febc2e; } .fenster .leiste i:nth-child(3) { background: #28c840; }
.fenster .leiste span { margin: 0 auto; transform: translateX(-26px); font-size: 15px; color: #6b6f78; background: #fff; border-radius: 7px; padding: 3px 70px; }
.fenster video { display: block; width: 100%; object-fit: cover; }
/* ---------- Betonung: Wörter links und rechts neben dem Kopf (Auftraggeber 24.11.; vorher groß unten links mit Abdunklung) ---------- */
.betont h1 { position: absolute; top: 392px; margin: 0; font-size: 60px; font-weight: 620; line-height: 1.08; letter-spacing: -0.03em;
             text-shadow: 0 2px 18px rgba(0,0,0,.8), 0 0 56px rgba(0,0,0,.55); }
.betont h1.li { left: 70px; right: 1262px; text-align: right; } .betont h1.re { left: 1262px; right: 70px; text-align: left; }
.betont h1 em { font-size: 1.08em; color: #fff; }
/* ---------- Kapitelkarte ---------- */
.kapitel .klein { position: absolute; left: 160px; top: 318px; font-size: 36px; }
.kapitel h1 { position: absolute; left: 150px; top: 372px; margin: 0; font-size: 218px; font-weight: 620; line-height: 1; letter-spacing: -0.047em; }
.kapitel h1 em { font-size: 1.07em; }
.kapitel .linie { position: absolute; left: 160px; right: 160px; top: 690px; height: 2px; background: rgba(255,255,255,.75); transform-origin: 0 50%; }
.kapitel .punkte4 { position: absolute; left: 160px; right: 160px; top: 720px; display: grid; grid-template-columns: 1fr 1.5fr 1fr 1fr; font-size: 32px; font-weight: 500; letter-spacing: -0.02em; color: rgba(255,255,255,.4); }
.kapitel .punkte4 b { display: block; margin-bottom: 8px; font-size: 21px; font-weight: 600; }
.kapitel .punkte4 .ist { color: var(--text); } .kapitel .punkte4 .ist b { color: var(--blau); } .kapitel .punkte4 .war { color: rgba(255,255,255,.66); }
/* ---------- Text über B-Roll ---------- */
.aufbroll .schatten { position: absolute; inset: 0; background: linear-gradient(90deg, rgba(0,0,0,.5) 0%, rgba(0,0,0,0) 62%), linear-gradient(180deg, rgba(0,0,0,0) 38%, rgba(0,0,0,.68) 100%); }
.aufbroll h1 { position: absolute; left: 106px; bottom: 112px; margin: 0; font-size: 150px; font-weight: 650; line-height: .98; letter-spacing: -0.042em; text-shadow: 0 4px 30px rgba(0,0,0,.4); }
.aufbroll h1 em { color: #fff; font-size: 1.07em; } .aufbroll h1.m { font-size: 116px; }
.aufbroll h1 b, .betont h1 b { display: block; font-size: 2.05em; font-weight: 680; line-height: .86; font-variant-numeric: tabular-nums; }
.aufbroll .klein { position: absolute; left: 112px; bottom: var(--unten, 438px); font-size: 34px; color: rgba(255,255,255,.9); }
'''

JS = r'''
window.__timelines = window.__timelines || {};
const tl = gsap.timeline({ paused: true });
const SEG = __SEG__, GESAMT = __GESAMT__;
// Sprecher und Glas
gsap.set("#kopfbild", { force3D: true });
SEG.forEach(s => {
  const von = { x: s.a[0], y: s.a[1], scale: s.a[2] }, zu = { x: s.b[0], y: s.b[1], scale: s.b[2] }, d = s.t1 - s.t0, e = s.e ? "power3.inOut" : "none";
  tl.fromTo("#kopfbild", von, { ...zu, duration: d, ease: e, immediateRender: false }, s.t0);
  tl.fromTo("#root", { "--edge": s.a[3], "--fade": s.a[4], "--tint": s.a[5] }, { "--edge": s.b[3], "--fade": s.b[4], "--tint": s.b[5], duration: d, ease: e, immediateRender: false }, s.t0);
});
gsap.set("#kopfbild", { x: SEG[0].a[0], y: SEG[0].a[1], scale: SEG[0].a[2] });
document.querySelectorAll(".broll").forEach(v => tl.fromTo(v, { scale: +v.dataset.z0 }, { scale: +v.dataset.z1, duration: +v.dataset.duration, ease: "none", immediateRender: false }, +v.dataset.start));
// Text in Wörter teilen
function woerter(el, offen) {
  const neu = [];
  [...el.childNodes].forEach(n => {
    if (n.nodeType === 3) n.textContent.split(/(\s+)/).forEach(p => {
      if (!p) return;
      if (/^\s+$/.test(p)) { neu.push(document.createTextNode(" ")); return; }
      const a = document.createElement("span"), b = document.createElement("span");
      a.className = "wm" + (offen ? " offen" : ""); b.className = "wi"; b.textContent = p; a.appendChild(b); neu.push(a);
    });
    else if (n.tagName === "BR") neu.push(n.cloneNode());
    else { const a = document.createElement("span"), b = n.cloneNode(true); a.className = "wm" + (offen ? " offen" : ""); b.classList.add("wi"); a.appendChild(b); neu.push(a); }
  });
  el.replaceChildren(...neu);
  return el.querySelectorAll(".wi");
}
const zahl = n => Math.round(n).toLocaleString("de-DE");
// Text in Zeilen teilen (an <br>): jede Zeile blendet weich ein und steigt ein kleines Stück.
// Bleibt dauerhaft auf einer eigenen Ebene (force3D), damit am Ende der Bewegung nichts auf ganze Pixel springt.
function zeilen(el) {
  const gruppen = [[]];
  [...el.childNodes].forEach(n => { if (n.tagName === "BR") gruppen.push([]); else gruppen[gruppen.length - 1].push(n); });
  const neu = gruppen.filter(g => g.length).map(g => { const s = document.createElement("span"); s.className = "zl"; g.forEach(n => s.appendChild(n)); return s; });
  el.replaceChildren(...neu);
  return neu;
}
// Zeilen, die hinter ihrer eigenen Unterkante hochsteigen: äußere Spanne schneidet unten ab (Platz für Unterlängen)
function kanten(el) {
  return zeilen(el).map(z => { const k = document.createElement("span"); k.className = "zk"; z.replaceWith(k); k.appendChild(z); return z; });
}
// Betonung im Sprechtakt: jedes Wort erscheint, wenn es gesprochen wird (Wortzeiten aus dem Transkript in data-w)
const norm = s => s.toLowerCase().replace(/[^0-9a-zäöüß]/g, "");
function sprechtakt(e, v, t) {
  const L = [...woerter(e, true)], W = JSON.parse(v.dataset.w || "[]");
  let p = 0, last = t - 0.08;
  const zeiten = L.map(w => {
    const n = norm(w.textContent.split(/\s+/)[0] || "");
    let z = null;
    for (let k = p; k < Math.min(W.length, p + 14) && n; k++) {
      const s = norm(W[k][1]);
      if (s === n || (n.length >= 4 && (s.startsWith(n) || n.startsWith(s)) && s.length >= 3)) { z = W[k][0]; p = k + 1; break; }
    }
    z = Math.max(z === null ? last + 0.14 : z - 0.06, last + 0.07, t);
    last = z; return z;
  });
  tl.set(L, { opacity: 0, y: 10 }, t); tl.set(e, { opacity: 1 }, t);
  L.forEach((w, i) => tl.fromTo(w, { opacity: 0, y: 10 }, { opacity: 1, y: 0, duration: 0.32, ease: "power2.out", immediateRender: false }, zeiten[i]));
}
gsap.config({ force3D: true });
document.querySelectorAll(".vis").forEach(v => {
  const von = +v.dataset.von, bis = +v.dataset.bis, hart = v.dataset.hart === "1";
  // harter Einsatz: im ersten Bild schon ganz da (vorher blitzte bei B-Rolls ein Bild ohne Abdunklung auf)
  if (hart) tl.set(v, { opacity: 1 }, von);
  else tl.fromTo(v, { opacity: 0 }, { opacity: 1, duration: 0.3, ease: "power2.out", immediateRender: false }, von);
  v.querySelectorAll("[data-t], [data-r]").forEach(e => {
    const t = e.dataset.r !== undefined ? von + +e.dataset.r : Math.max(von, +e.dataset.t - 0.15), a = e.dataset.a || "auf";
    // Bei gestaffelten Einsätzen erst ALLE Teile auf den Anfangszustand setzen, dann das Element zeigen. Sonst stehen die
    // späteren Zeilen bis zu ihrem eigenen Start voll im Bild und springen dann auf 0 (Abiel 22.11.: „Schrift backt“).
    // Einblendung nach Recherche 22.11.: Deckkraft + leichte Unschärfe + kurzer Weg (16 px), kurzer Kurvenschwanz (power3, 0,65 s)
    // Abiel 23.11.: „immer von unten nach oben und reinfaden“ wirkt nach KI. Jetzt je nach Art eine eigene Bewegung:
    // Folie = Zeile steigt hinter einer Kante hoch, B-Roll = Wisch von links, Betonung = Wort für Wort im Sprechtakt,
    // Kapitel = aus der Unschärfe. Listen und Absätze gleiten von links (siehe unten).
    if (a === "maske") {
      const modus = v.classList.contains("kapitel") ? "kapitel" : v.classList.contains("betont") ? "betont" : v.classList.contains("aufbroll") ? "broll" : "folie";
      if (modus === "betont") {
        // Auftraggeber 24.11.: schlicht – Block steigt 14 px und blendet ein; der rechte Block kommt, wenn sein erstes Wort fällt
        let tt = t;
        if (e.classList.contains("re")) {
          const W = JSON.parse(v.dataset.w || "[]"), n = norm((e.textContent.trim().split(/\s+/)[0]) || "");
          const hit = W.find(w => w[0] > von + 0.3 && n && (norm(w[1]) === n || (n.length >= 4 && norm(w[1]).startsWith(n.slice(0, 4)))));
          tt = hit ? Math.max(t + 0.3, hit[0] - 0.08) : t + 0.6;
        }
        tl.set(e, { opacity: 0, yPercent: -50, y: 14 }, von);
        tl.fromTo(e, { opacity: 0, yPercent: -50, y: 14 }, { opacity: 1, yPercent: -50, y: 0, duration: 0.45, ease: "power3.out", immediateRender: false }, tt);
      }
      else if (modus === "broll") {
        const L = zeilen(e), A = { clipPath: "inset(-30% 101% -40% -6%)", x: -14 };
        tl.set(L, A, t); tl.set(e, { opacity: 1 }, t);
        tl.fromTo(L, A, { clipPath: "inset(-30% -6% -40% -6%)", x: 0, duration: 0.95, ease: "expo.out", stagger: 0.16, immediateRender: false }, t);
        tl.set(L, { clipPath: "none" }, t + 0.95 + 0.16 * L.length);
      } else if (modus === "kapitel") {
        const A = { opacity: 0, scale: 1.035, filter: "blur(16px)", transformOrigin: "0% 60%" };
        tl.set(e, A, t); tl.fromTo(e, A, { opacity: 1, scale: 1, filter: "blur(0px)", duration: 1.25, ease: "power2.out", immediateRender: false }, t);
      } else {
        const L = kanten(e); tl.set(L, { yPercent: 135 }, t); tl.set(e, { opacity: 1 }, t);
        tl.fromTo(L, { yPercent: 135 }, { yPercent: 0, duration: 0.85, ease: "expo.out", stagger: 0.085, immediateRender: false }, t);
      }
    }
    else if (a === "wort") { const L = woerter(e, true); tl.set(L, { opacity: 0, y: 22 }, t); tl.set(e, { opacity: 1 }, t); tl.fromTo(L, { opacity: 0, y: 22 }, { opacity: 1, y: 0, duration: 0.6, ease: "power3.out", stagger: 0.13, immediateRender: false }, t); }
    else if (a === "zieh") { tl.set(e, { scaleX: 0 }, t); tl.set(e, { opacity: 1 }, t); tl.fromTo(e, { scaleX: 0 }, { scaleX: 1, duration: 1.0, ease: "power3.out", immediateRender: false }, t); }
    else if (a === "reihe") { const L = [...e.children]; tl.set(L, { opacity: 0, scale: 0.4 }, t); tl.set(e, { opacity: 1 }, t); tl.fromTo(L, { opacity: 0, scale: 0.4 }, { opacity: 1, scale: 1, duration: 0.45, ease: "power2.out", stagger: { amount: +(e.dataset.dauer || 0.9) }, immediateRender: false }, t); }
    else if (a === "blende") tl.fromTo(e, { opacity: 0 }, { opacity: 1, duration: 0.5, ease: "power2.out", immediateRender: false }, t);
    else if (a === "weg") { tl.set(e, { opacity: 1 }, von); tl.to(e, { opacity: +(e.dataset.rest || 0.32), duration: 0.5, ease: "power2.out" }, t); }
    else tl.fromTo(e, { opacity: 0, x: -18 }, { opacity: 1, x: 0, duration: 0.55, ease: "power3.out", immediateRender: false }, t);
    [e, ...e.querySelectorAll("[data-z]:not([data-t])")].filter(q => q.dataset.z).forEach(q => {
      const z = { v: +(q.dataset.z0 || 0) }, ziel = q.querySelector(".zz") || q;      // z0: Startwert mit gleich vielen Stellen, damit die Zahl nicht in der Breite springt
      ziel.textContent = zahl(z.v);
      tl.to(z, { v: +q.dataset.z, duration: +(q.dataset.zd || 1.1), ease: "power3.out", onUpdate: () => { ziel.textContent = zahl(z.v); } }, t);
    });
  });
  if (v.dataset.hartende === "1") tl.set(v, { opacity: 0 }, bis);
  else tl.to(v, { opacity: 0, duration: 0.28, ease: "power2.in" }, Math.max(von + 0.3, bis - 0.28));
});
tl.set({}, {}, GESAMT);
window.__timelines["main"] = tl;
'''


def kopf(thema, nr, unter=""):
    """Abiel 23.11.: „alles, was oben klein ist, rauslassen“ – Kopfzeile (Kapitel, Unterpunkt, Fortschritt) entfällt."""
    return ""


def kopf_alt(thema, nr, unter=""):
    fort ="".join(f'<i class="{"war" if k < nr else "ist" if k == nr else ""}"></i>' for k in range(1, 5)) if nr else ""
    links = f"<b>{nr}</b>{thema}" if nr else thema
    if unter:
        links += f' <span style="color: var(--matt)">· {unter}</span>'
    return f'<div class="oben"><span>{links}</span><span class="fort">{fort}</span></div>'


EXTRA = dict(hinten="", vorn="", js="")      # Version 2: Grafik hinter dem Sprecher (variante2.py)


def seite(vis, segs, brolls, overlay):
    teile = []
    for n, v in enumerate(vis):
        klasse = {"split": "", "betont": " betont", "karte": " kapitel", "broll": " aufbroll", "voll": ""}[v["m"]]
        inner = f'<div class="folie">{v["h"]}</div>' if v["m"] == "split" else v["h"]
        inner = re.sub(r"%%([\d.]+)%%", lambda m: f"{v['t0'] + float(m.group(1)):.3f}", inner)
        nxt = vis[n + 1] if n + 1 < len(vis) else None
        hart = ' data-hart="1"' if v.get("hart_a") or v["m"] == "broll" else ""
        # hartes Ende: an einem Schnitt, an einer B-Roll (sie schneidet über die Folie) und am Ende einer B-Roll
        if v.get("hart_e") or v["m"] == "broll" or (nxt and nxt["m"] == "broll" and abs(nxt["t0"] - v["t1"]) < 0.06):
            hart += ' data-hartende="1"'
        if v["m"] == "betont":      # Wortzeiten für die Einblendung im Sprechtakt
            ww = [[round(w["start"], 3), w["text"]] for w in W if v["t0"] - 0.6 <= w["start"] <= v["t1"]]
            hart += f' data-w="{html.escape(json.dumps(ww, ensure_ascii=False), quote=True)}"'
        teile.append(f'  <!-- {n:02d} {v["m"]} {v["t0"]:.2f}-{v["t1"]:.2f} · {v["von"]} -->\n'
                     f'  <div class="vis{klasse}" id="v{n:02d}" data-von="{v["t0"]:.4f}" data-bis="{v["t1"]:.4f}"{hart}>{inner}</div>')
    kopfteil = ""
    if not overlay:
        n_chunks = len(sorted((HF / "assets" / "aroll").glob("a[0-9]*.mp4"))) or -(-PLAN["bilder"] // 1800)
        vids = []
        anf = HF / "assets" / "aroll" / "anfang.json"
        if anf.exists():
            # Umgestellter Anfang als eigenes Stück; danach die alten 60-s-Stücke um (neu - alt) verschoben
            j = json.loads(anf.read_text(encoding="utf-8"))
            neu, alt = j["bilder_neu"], j["bilder_alt"]
            vids.append(f'<video id="aranf" class="clip" src="assets/aroll/anfang.mp4" muted playsinline data-start="0" data-duration="{neu / FPS:.4f}" data-media-start="0" data-track-index="0"></video>')
            for k in range(n_chunks):
                q0, q1 = max(k * 1800, alt), min((k + 1) * 1800, PLAN["bilder"] - neu + alt)
                if q1 <= q0:
                    continue
                vids.append(f'<video id="ar{k:02d}" class="clip" src="assets/aroll/a{k:03d}.mp4" muted playsinline data-start="{(q0 - alt + neu) / FPS:.4f}" '
                            f'data-duration="{(q1 - q0) / FPS:.4f}" data-media-start="{(q0 - k * 1800) / FPS:.4f}" data-track-index="0"></video>')
        else:
            for k in range(n_chunks):
                a = k * 1800 / FPS
                d = min(1800, PLAN["bilder"] - k * 1800) / FPS
                vids.append(f'<video id="ar{k:02d}" class="clip" src="assets/aroll/a{k:03d}.mp4" muted playsinline data-start="{a:.4f}" data-duration="{d:.4f}" data-media-start="0" data-track-index="0"></video>')
        br = "\n  ".join(f'<video id="br{k:02d}" class="clip broll" src="assets/broll/{b["name"]}.mp4" muted playsinline data-start="{b["t0"]:.4f}" data-duration="{b["t1"] - b["t0"]:.4f}" '
                         f'data-media-start="0" data-track-index="1" data-z0="{b["z0"]}" data-z1="{b["z1"]}"></video>' for k, b in enumerate(brolls))
        kopfteil = (f'  <div id="kopf"><div id="kopfbild">\n    ' + "\n    ".join(vids) + f'\n    {EXTRA["hinten"]}\n  </div></div>\n  {br}\n  <div id="glas" class="ebene"></div>\n')
    ton = "" if overlay else f'  <audio id="stimme" src="assets/stimme.m4a" data-start="0" data-duration="{GESAMT:.4f}" data-track-index="9" data-volume="1"></audio>\n' + EXTRA.get("ton", "")
    extra ="html, body { background: transparent; } #root { background: transparent; }" if overlay else ""
    js = JS.replace("tl.set({}, {}, GESAMT);", EXTRA["js"] + "\ntl.set({}, {}, GESAMT);").replace("__SEG__", json.dumps([{k: s[k] for k in ("t0", "t1", "a", "b", "e")} for s in segs])).replace("__GESAMT__", f"{GESAMT:.4f}")
    return f'''<!doctype html>
<html lang="de">
<head>
<meta charset="utf-8">
<title>YouTube 01 - 26 Agenturen geholfen{" (nur Grafik)" if overlay else ""}</title>
<!--
Erzeugt von Arbeitsdateien\\grafik.py aus Arbeitsdateien\\folien.py. NICHT hier ändern, sonst geht es beim nächsten Lauf verloren.
  Texte, Reihenfolge, Zeitpunkte der Folien ... Arbeitsdateien\\folien.py (jeder Text hängt an Wörtern des Transkripts)
  Aussehen (Schrift, Farben, Abstände) ......... CSS in Arbeitsdateien\\grafik.py
  Wo der Sprecher steht, Zoom, Unschärfe ....... MODI in Arbeitsdateien\\grafik.py
  Schnitt (Takes, Pausen) ...................... Arbeitsdateien\\plan.py
Danach: python grafik.py
-->
<script src="https://cdn.jsdelivr.net/npm/gsap@3.15.0/dist/gsap.min.js"></script>
<style>{CSS}{extra}</style>
</head>
<body>
<div id="root" data-composition-id="main" data-start="0" data-duration="{GESAMT:.4f}" data-width="1920" data-height="1080">
{kopfteil}  <div id="tint" class="ebene"></div>
{chr(10).join(teile)}
  {EXTRA["vorn"]}
{ton}</div>
<script>{js}</script>
</body>
</html>
'''


def pruefe(vis, segs):
    """Steht während jedes Visuals auch die passende Lage (Glas an Ort und Stelle)? Meldet Stellen, an denen Text ohne Fläche stünde."""
    fehler = 0
    for n, v in enumerate(vis):
        if v["m"] in ("voll", "broll"):
            continue
        soll = MODI[v["m"]]["edge"]
        t = v["t0"] + 0.12
        while t < v["t1"] - 0.28:                      # die letzten 0,28 s blendet der Text schon aus
            s = next((x for x in segs if x["t0"] - 1e-6 <= t < x["t1"]), segs[-1])
            u = (t - s["t0"]) / max(1e-6, s["t1"] - s["t0"])
            edge = s["a"][3] + (s["b"][3] - s["a"][3]) * u
            if edge < 0.8 * min(soll, 1010):
                print(f"  LAGE PASST NICHT: Visual {n} ({v['von'][:30]}) bei {t:.2f} s: Glas-Kante {edge:.0f} statt {soll}")
                fehler += 1
                break
            t += 0.1
    print("Lageprüfung:", "alles passt" if not fehler else f"{fehler} Stellen prüfen")


def baue():
    import folien
    global CSS
    CSS = CSS + folien.CSS
    if VARIANTE in ("2", "3"):
        import variante2
        CSS = CSS + variante2.CSS
        EXTRA.update(hinten=variante2.HINTEN, vorn=variante2.VORN, js=variante2.JS)
    vis = ordne(loese(folien.VISUALS))
    if VARIANTE in ("2", "3"):                     # Abiel 23.11. abends: Musik und Geräusche (ton_v2.py)
        import ton_v2
        EXTRA["ton"] = ton_v2.ton(vis)
    segs, iv = baue_layout(vis)
    pruefe(vis, segs)
    bericht(vis)
    brolls = []
    for v in vis:
        if v["m"] == "broll":
            brolls.append({"name": v["name"], "t0": v["t0"], "t1": v["t1"], "z0": v.get("z0", 1.03), "z1": v.get("z1", 1.09),
                           "datei": v["datei"], "ab": v["ab"], "art": v.get("art", "")})
    (HIER / ("layout.json" if VARIANTE == "1" else f"layout_v{VARIANTE}.json")).write_text(json.dumps({"fps": PLAN["fps"], "bilder": PLAN["bilder"], "segmente": segs, "brolls": brolls}, ensure_ascii=False), encoding="utf-8")
    (ZIEL / "index.html").write_text(seite(vis, segs, brolls, False), encoding="utf-8", newline="\n")
    if VARIANTE == "1":
        (HF / "overlay.html").write_text(seite(vis, segs, [], True), encoding="utf-8", newline="\n")
    if os.environ.get("OVERLAY_ZIEL"):             # Nacht 25.11.: reine Grafik-Ebene (durchsichtig) als eigenes Projekt, ohne Karten/Kacheln hinter dem Sprecher
        merk = dict(EXTRA)
        EXTRA.update(hinten="", vorn="", js="")
        Path(os.environ["OVERLAY_ZIEL"]).mkdir(parents=True, exist_ok=True)
        (Path(os.environ["OVERLAY_ZIEL"]) / "index.html").write_text(seite(vis, segs, [], True), encoding="utf-8", newline="\n")
        EXTRA.update(merk)
    if os.environ.get("WAND_ZIEL") and VARIANTE in ("2", "3"):   # 25.11.: nur die Kartenwand (26 Porträts) durchsichtig, ohne Sprecher; das Loch für den Sprecher schneidet wand_loch.py
        merk = dict(EXTRA)
        hinten = re.sub(r'<video id="matte_.*?</video>', "", variante2.HINTEN)
        js = "\n".join(z for z in variante2.JS.split("\n") if 'tl.fromTo("#kopf"' not in z and 'tl.to("#kopf"' not in z
                       and 'tl.to(K, {' not in z and 'tl.set("#v2karten", {{ opacity: 0'.replace("{{", "{") not in z)      # Abiel 25.11.: Wand blendet nicht aus, die B-Roll schneidet hart darüber
        EXTRA.update(hinten="", vorn=variante2.VORN, js=js)      # VORN bleibt drin (per CSS unsichtbar): ohne die Elemente bricht das Zählen im JS ab
        h = seite([], segs, [], True).replace('  <div id="tint"', f'  <div id="kopf"><div id="kopfbild">{hinten}</div></div>\n  <div id="tint"', 1)
        Path(os.environ["WAND_ZIEL"]).mkdir(parents=True, exist_ok=True)
        (Path(os.environ["WAND_ZIEL"]) / "index.html").write_text(h, encoding="utf-8", newline="\n")
        EXTRA.update(merk)
    z = {}
    for v in vis:
        z[v["m"]] = z.get(v["m"], 0) + v["t1"] - v["t0"]
    print(f"{len(vis)} Visuals, {len(segs)} Lage-Abschnitte, {len(brolls)} B-Rolls | Sekunden je Modus:",
          {k: round(x) for k, x in z.items()}, "| nur Sprecher:", round(GESAMT - sum(z.values())))
    return vis


def bilder(vis, nur=None, zeiten=None, ordner="folien"):
    ziel = HIER / "stills" / ordner
    if zeiten is None:
        zeiten = []
        for n, v in enumerate(vis):
            if nur and not (nur[0] <= n <= nur[1]):
                continue
            zeiten.append(round(min(v["t1"] - 0.35, max(v["t0"] + 0.5, v["t1"] - 0.6)), 2))
    lock = HF / ".hyperframes" / "video-state-lock"
    if lock.exists():
        import shutil
        shutil.rmtree(lock, ignore_errors=True)
    r = subprocess.run(["npx.cmd", "--yes", "hyperframes@0.9.13", "snapshot", "--at", ",".join(str(t) for t in zeiten), "--no-end", "--output", str(ziel)],
                       cwd=HF, capture_output=True, text=True, encoding="utf-8", errors="replace")
    print("\n".join(x for x in (r.stdout + r.stderr).splitlines() if "contact-sheet" in x or "rror" in x)[-900:])


if __name__ == "__main__":
    v = baue()
    if len(sys.argv) > 1 and sys.argv[1] == "liste":
        print(" | ".join(f"{n}:{x['m'][:2]}:{x['t0']:.0f}:{x['von'][:20]}" for n, x in enumerate(v)))
    elif len(sys.argv) > 2 and sys.argv[1] == "zeiten":        # python grafik.py zeiten 12.3,45.6   oder   zeiten wort:"ein Offer"
        zeiten = []
        for z in sys.argv[2].split(","):
            if z.startswith("vis"):                           # vis12 = Mitte von Visual 12, vis12a = kurz nach Beginn, vis12f = während der Fahrt davor
                n = int(z[3:].rstrip("af"))
                zeiten.append(round({"a": v[n]["t0"] + 0.45, "f": v[n]["t0"] + 0.05}.get(z[-1], (v[n]["t0"] + v[n]["t1"]) / 2), 2))
            else:
                zeiten.append(float(z))
        bilder(v, zeiten=zeiten, ordner="zeiten")
    elif len(sys.argv) > 1 and sys.argv[1] == "bilder":
        nur = (int(sys.argv[2]), int(sys.argv[3])) if len(sys.argv) > 3 else None
        bilder(v, nur)
