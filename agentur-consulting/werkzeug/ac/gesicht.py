# -*- coding: utf-8 -*-
"""ac gesicht: misst, wo Gesicht, Augen und Kopf sind – alle 0,1 s, ohne KI-Bilderkennung durch Claude (Apple Vision).

Ergebnis `gesicht.json` im Speicherordner der Datei:
  spur: je 0,1 s  {"t", "gesicht":[x,y,b,h], "kopf":[x,y,b,h], "augen":[lx,ly,rx,ry] | null, "augenlinie", "personen", "geschaetzt"}
        oder {"t", "gesicht": null} – Koordinaten 0..1, Ursprung oben links, bezogen auf das Bild, wie es abgespielt wird
  abschnitte: Zeiträume, in denen der Kopf ungefähr stillsteht, mit Sperrzone (Vereinigung aller Kopfrahmen) und freien Rändern
Kopf = Gesichtsrahmen von Vision plus Haare und Kinn (Ränder unten in KOPF_RAND). Diese Fläche nie mit Schrift oder Grafik verdecken.
"""
import statistics

import grund

SCHRITT = 0.1            # s zwischen zwei Messungen
LANG = 960               # lange Bildseite für die Messung in px
LUECKE_MAX = 0.5         # kürzere Lücken (s) werden überbrückt und als geschätzt markiert
# Vision rahmt Stirn bis Kinn. Der Kopf mit Haaren ist größer: Anteile der Gesichtsrahmen-Größe, die außen dazukommen.
KOPF_RAND = {"oben": 0.55, "unten": 0.22, "seite": 0.18}


def _hauptgesicht(gesichter, vorher):
    """Größtes sicheres Gesicht; sind zwei fast gleich groß, das nächste zum vorigen (Sprecher springt nicht zur Nebenperson)."""
    gs = [g for g in gesichter if g[4] >= 0.4]
    if not gs:
        return None
    gs.sort(key=lambda g: g[2] * g[3], reverse=True)
    if vorher and len(gs) > 1 and gs[1][2] * gs[1][3] > 0.6 * gs[0][2] * gs[0][3]:
        mx, my = vorher[0] + vorher[2] / 2, vorher[1] + vorher[3] / 2
        gs[:2] = sorted(gs[:2], key=lambda g: (g[0] + g[2] / 2 - mx) ** 2 + (g[1] + g[3] / 2 - my) ** 2)
    return gs[0]


def _kopf(g):
    x, y, b, h = g
    return [x - KOPF_RAND["seite"] * b, y - KOPF_RAND["oben"] * h, b * (1 + 2 * KOPF_RAND["seite"]), h * (1 + KOPF_RAND["oben"] + KOPF_RAND["unten"])]


def _sprung(a, b):
    """Schnitt oder Sprung zwischen zwei Messungen: Mitte springt um mehr als 40 % der Gesichtsbreite oder Größe um mehr als 25 %."""
    ma, mb = (a[0] + a[2] / 2, a[1] + a[3] / 2), (b[0] + b[2] / 2, b[1] + b[3] / 2)
    weg = ((ma[0] - mb[0]) ** 2 + (ma[1] - mb[1]) ** 2) ** 0.5
    return weg > 0.4 * max(a[2], b[2]) or abs(a[2] - b[2]) > 0.25 * max(a[2], b[2])


def messen(datei, fortschritt=None):
    bilder, bw, bh = grund.vision_lauf(datei, "gesicht", 1 / SCHRITT, LANG, "normalize=smoothing=20", fortschritt)
    e = grund.eckdaten(datei)
    roh, vorher = [], None
    for b in bilder:
        g = _hauptgesicht(b["g"], vorher)
        roh.append({"g": g, "n": sum(1 for x in b["g"] if x[4] >= 0.4)})
        if g:
            vorher = g
    n = len(roh)

    # Lücken bis LUECKE_MAX überbrücken (linear), aber nicht über einen Sprung hinweg
    i = 0
    while i < n:
        if roh[i]["g"] is None:
            j = i
            while j < n and roh[j]["g"] is None:
                j += 1
            if 0 < i and j < n and (j - i) * SCHRITT <= LUECKE_MAX and not _sprung(roh[i - 1]["g"], roh[j]["g"]):
                a, z = roh[i - 1]["g"], roh[j]["g"]
                for k in range(i, j):
                    f = (k - i + 1) / (j - i + 1)
                    g = [a[m] + (z[m] - a[m]) * f if a[m] is not None and z[m] is not None else None for m in range(len(a))]
                    roh[k] = {"g": g, "n": roh[k]["n"], "geschaetzt": True}
            i = j
        else:
            i += 1

    # Glätten über ±1 Messung (0,3 s), nie über Lücken oder Sprünge
    glatt = []
    for i, r in enumerate(roh):
        g = r["g"]
        if g is None:
            glatt.append(None)
            continue
        nachbarn = [g]
        for k in (i - 1, i + 1):
            if 0 <= k < n and roh[k]["g"] is not None and not _sprung(g, roh[k]["g"]):
                nachbarn.append(roh[k]["g"])
        glatt.append([statistics.fmean(x[m] for x in nachbarn) for m in range(4)])

    spur = []
    for i, r in enumerate(roh):
        t = round(i * SCHRITT, 2)
        if glatt[i] is None:
            spur.append({"t": t, "gesicht": None})
            continue
        g = r["g"]
        augen = [round(v, 4) for v in g[7:11]] if g[7] is not None else None
        s = {"t": t, "gesicht": [round(v, 4) for v in glatt[i]], "kopf": [round(v, 4) for v in _kopf(glatt[i])],
             "augen": augen, "augenlinie": round((augen[1] + augen[3]) / 2, 4) if augen else round(glatt[i][1] + 0.35 * glatt[i][3], 4),
             "personen": r["n"]}
        if r.get("geschaetzt"):
            s["geschaetzt"] = True
        spur.append(s)

    daten = {"version": 1, "datei": str(datei), "breite": e["breite"], "hoehe": e["hoehe"], "fps": e["fps"],
             "dauer": e["dauer"], "schritt": SCHRITT, "kopf_rand": KOPF_RAND, "spur": spur}
    daten["abschnitte"] = abschnitte(daten)
    daten["anteil_mit_gesicht"] = round(sum(1 for s in spur if s["gesicht"]) / max(1, len(spur)), 3)
    return daten


def vereinige(rahmen):
    x0 = min(r[0] for r in rahmen); y0 = min(r[1] for r in rahmen)
    x1 = max(r[0] + r[2] for r in rahmen); y1 = max(r[1] + r[3] for r in rahmen)
    return [x0, y0, x1 - x0, y1 - y0]


def abschnitte(daten, faktor=1.8, mindest=2.0):
    """Zeiträume, in denen der Kopf ungefähr am selben Fleck bleibt. Grenzen: Schnitt/Sprung, kein Gesicht, oder die Vereinigung
    der Kopfrahmen wird mehr als `faktor`-mal so groß wie der mittlere Kopf. Stücke unter `mindest` s gehen im Nachbarn auf."""
    spur, teile, akt = daten["spur"], [], []

    def schliessen(hart):
        if akt:
            teile.append({"spur": list(akt), "hart": hart})

    for s in spur:
        if s["gesicht"] is None:
            schliessen(True); akt = []
            continue
        if akt:
            if _sprung(akt[-1]["gesicht"], s["gesicht"]):
                schliessen(True); akt = []
            else:
                k = vereinige([x["kopf"] for x in akt] + [s["kopf"]])
                mittel = statistics.fmean(x["kopf"][2] * x["kopf"][3] for x in akt + [s])
                if k[2] * k[3] > faktor * mittel:
                    schliessen(False); akt = []
        akt.append(s)
    schliessen(True)

    # kurze Stücke ohne harte Grenze davor mit dem vorigen zusammenlegen
    zus = []
    for t in teile:
        dauer = len(t["spur"]) * daten["schritt"]
        if zus and not zus[-1]["hart"] and dauer < mindest:
            zus[-1]["spur"] += t["spur"]; zus[-1]["hart"] = t["hart"]
        elif zus and not zus[-1]["hart"] and len(zus[-1]["spur"]) * daten["schritt"] < mindest:
            zus[-1]["spur"] += t["spur"]; zus[-1]["hart"] = t["hart"]
        else:
            zus.append(t)
    aus = []
    for t in zus:
        sp = t["spur"]
        aus.append({"von": sp[0]["t"], "bis": round(sp[-1]["t"] + daten["schritt"], 2),
                    "kopf": [round(v, 4) for v in vereinige([s["kopf"] for s in sp])],
                    "augenlinie": round(statistics.fmean(s["augenlinie"] for s in sp), 4)})
    return aus


def frei(kopf, breite, hoehe):
    """Freie Ränder um eine Sperrzone in px des Bildes: oben, unten, links, rechts."""
    x, y, b, h = kopf
    return {"oben": max(0, round(y * hoehe)), "unten": max(0, round((1 - y - h) * hoehe)),
            "links": max(0, round(x * breite)), "rechts": max(0, round((1 - x - b) * breite))}


def px(kopf, breite, hoehe):
    x, y, b, h = kopf
    x0, y0 = max(0, x), max(0, y)
    x1, y1 = min(1, x + b), min(1, y + h)
    return f"x {round(x0 * breite)}–{round(x1 * breite)}, y {round(y0 * hoehe)}–{round(y1 * hoehe)}"


def holen(datei, neu=False, still=False):
    o = grund.ordner(datei)
    d = None if neu else grund.lade(o, "gesicht.json")
    if d is None:
        d = messen(grund.Path(datei).expanduser().resolve(), None if still else grund.fortschritt_zeiger("Gesicht"))
        if not still:
            print(file=grund.sys.stderr)
        grund.sichere(o, "gesicht.json", d)
    return d, o


def bereich(d, von, bis):
    teil = [s for s in d["spur"] if von <= s["t"] < bis and s["gesicht"]]
    if not teil:
        return None
    k = vereinige([s["kopf"] for s in teil])
    return {"von": von, "bis": bis, "kopf": k, "augenlinie": statistics.fmean(s["augenlinie"] for s in teil),
            "anteil": len(teil) / max(1, round((bis - von) / d["schritt"]))}


def ausgabe_kurz(d, o):
    B, H = d["breite"], d["hoehe"]
    z = [f"{grund.Path(d['datei']).name} · {B}×{H} · {d['dauer']:.1f} s · Gesicht in {d['anteil_mit_gesicht'] * 100:.0f} % der Zeit",
         f"Speicher: {o}",
         "Sperrzone Kopf (px), Augenlinie, freie Ränder (px):"]
    alle = [s for s in d["spur"] if s["gesicht"]]
    if alle:
        k = vereinige([s["kopf"] for s in alle])
        f = frei(k, B, H)
        z.append(f"  ganzer Clip   {px(k, B, H)} · Augen y {round(statistics.fmean(s['augenlinie'] for s in alle) * H)}"
                 f" · frei oben {f['oben']}, unten {f['unten']}, links {f['links']}, rechts {f['rechts']}")
    for a in d["abschnitte"]:
        f = frei(a["kopf"], B, H)
        z.append(f"  {grund.zeit(a['von'])}–{grund.zeit(a['bis'])}  {px(a['kopf'], B, H)} · Augen y {round(a['augenlinie'] * H)}"
                 f" · frei oben {f['oben']}, unten {f['unten']}, links {f['links']}, rechts {f['rechts']}")
    ohne = luecken(d)
    if ohne:
        z.append("Ohne Gesicht: " + ", ".join(f"{grund.zeit(a)}–{grund.zeit(b)}" for a, b in ohne))
    return "\n".join(z)


def luecken(d, mindest=0.3):
    aus, start = [], None
    for s in d["spur"] + [{"t": d["dauer"], "gesicht": [0]}]:
        if s["gesicht"] is None and start is None:
            start = s["t"]
        elif s["gesicht"] is not None and start is not None:
            if s["t"] - start >= mindest:
                aus.append((start, min(s["t"], d["dauer"])))
            start = None
    return aus
