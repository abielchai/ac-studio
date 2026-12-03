"""Musik und Geräusche für Version 2/3.

Stand 24.11. nach Feedback Auftraggeber („nur eine Art von Whoosh, zu viel, zu laut, zu monoton“; Musik „ein durchgezogener
Ton“; es soll wirken wie von einem sehr guten menschlichen Editor – weniger ist mehr). Alte Fassung: ton_v2_vor_kostja.py.

Geräusche – Regeln (gelten für jede Zahl von B-Rolls, nichts hängt an festen Zeiten):
  * Folien (split) und Betonungen (betont): KEIN Geräusch mehr.
  * Kapitelkarte: ein weicher Akzent (zwei Klänge im Wechsel).
  * B-Roll: nur am Beginn einer Gruppe (B-Rolls direkt hintereinander zählen als eine) und nur, wenn das letzte
    B-Roll-Geräusch mindestens BROLL_PAUSE Sekunden her ist (im Hook BROLL_PAUSE_HOOK) und keine Kapitelkarte in der
    Nähe liegt (KARTE_RUHE). Sechs verschiedene weiche Klänge, fest gewürfelt (SAAT), nie einer der beiden letzten
    noch einmal.
  * Schnitte in einer Montage: nichts; nur im Hook ein sehr leiser Tick (TICKS_NUR_IM_HOOK).
  * Anfang: Zoom bei 0 s, 26 Karten, 1.000 Kacheln je ein eigener, leiser Klang.
  * Mindestabstand ABSTAND zwischen zwei Geräuschen (Ticks in Montagen ausgenommen); bei Streit gewinnt
    Anfang > Kapitelkarte > B-Roll > Tick.
Alle Klänge sind aufbereitet (sfx_el/aufbereiten.py: Hochpass, weil die alten Whooshes zu 97 % unter 60 Hz lagen =
„Boom“; weiche Blenden). Jedes Geräusch ist ein eigenes <audio> mit id, damit Abiel einzelne in HyperFrames
verschieben, leiser machen oder löschen kann. Alles auf einmal lauter/leiser: FX_TRIM_DB.

Pegel: Ziel-Lautheit je Geräusch (LUFS über die Dauer der Datei) gegen die Stimme bei -14 LUFS; der Faktor data-volume
ist aus der gemessenen Lautheit der Datei gerechnet (sfx_el/messen.py). Start = Ereignis - Anker der Datei, damit die
betonte Stelle des Klangs auf dem Bildwechsel liegt.

Musik: ein Bett in ganzer Länge (musik_yt01.py), je Kapitel ein eigenes Stück, Wechsel an den Kapitelkarten. Die
Lautstärke-Kurve wird aus musik/bett_messung.json gerechnet: Hook -28 LUFS, danach -36 (Stücke mit Puls -37), an jeder
Kapitelkarte kurz -31,5 (Puls -33,5), im Schluss -30.
"""
import json
import random
import shutil
from pathlib import Path

from grafik import HF, GESAMT

HIER = Path(__file__).parent
BIB = HIER / "sfx_el"
# Name: (Datei, Dauer s, Anker s, LUFS der Datei, Ziel-LUFS)  – gemessen 24.11. (python sfx_el/messen.py fx)
FX = {
    # Anfang
    "zoom":     ("fx_zoom.mp3",     0.80, 0.28, -24.7, -36.0),   # schneller Zoom bei 0 s: weicher, kurzer Luftschub (vorher „rein“ -32)
    "karten":   ("fx_karten.mp3",   2.00, 0.04, -31.7, -39.0),   # 26 Kundenkarten: leises Auffächern von Karten, beginnt mit der ersten Karte (vorher „glanz“ -31)
    "kacheln":  ("fx_kacheln.mp3",  1.76, 0.05, -28.8, -39.0),   # 1.000 Kacheln: feines, helles Rieseln, beginnt mit den Kacheln (vorher „glanz“ -31)
    # Kapitelkarte, im Wechsel (vorher „kapitel“ -31)
    "karte_a":  ("fx_karte_a.mp3",  1.20, 0.01, -23.7, -35.0),   # weicher, gedämpfter Schlag (wie ein Buch, das zugeht)
    "karte_b":  ("fx_karte_b.mp3",  1.36, 0.50, -19.9, -35.0),   # weiches Anschwellen, das in einem leisen Tupfer endet
    # Beginn einer B-Roll-Gruppe, gewürfelt (vorher immer „rein“ -32)
    "stoff":    ("fx_stoff.mp3",    0.68, 0.20, -17.9, -38.0),   # Stoff streift vorbei
    "papier":   ("fx_papier.mp3",   0.80, 0.26, -23.0, -38.0),   # ein Blatt wird umgedreht
    "tief":     ("fx_tief.mp3",     0.88, 0.27, -22.0, -38.0),   # dunkler, runder Luftzug (ohne Sub-Bass)
    "hauch":    ("fx_hauch.mp3",    0.80, 0.35, -14.8, -39.0),   # umgekehrter Atem, steigt auf den Schnitt zu
    "schimmer": ("fx_schimmer.mp3", 1.00, 0.15, -14.9, -42.0),   # sehr heller, feiner Hauch (hell = trägt weit, darum leiser)
    "wisch":    ("fx_wisch.mp3",    0.60, 0.17, -18.4, -39.0),   # Hand wischt über den Tisch
    # Schnitt in einer Montage, nur im Hook (vorher „schnitt“ -33 an jedem Schnitt)
    "tick_a":   ("fx_tick_a.mp3",   0.48, 0.21, -26.6, -46.0),   # ganz leiser, heller Klick
    "tick_b":   ("fx_tick_b.mp3",   0.48, 0.01, -23.5, -44.0),   # ganz leiser, hölzerner Tick
}
BROLL_KLAENGE = ["stoff", "papier", "tief", "hauch", "schimmer", "wisch"]
KARTEN_KLAENGE = ["karte_a", "karte_b"]
TICKS = ["tick_a", "tick_b"]
SAAT = 2411               # Startwert des Würfels: gleicher Lauf = gleiche Klänge
FX_TRIM_DB = 0.0          # alle Geräusche gemeinsam lauter (+) oder leiser (-)
ABSTAND = 1.5             # Mindestabstand zwischen zwei Geräuschen (s)
TICK_ABSTAND = 0.3        # … zwischen zwei Ticks in einer Montage
TICK_ZU_ANDEREN = 0.6     # … zwischen einem Tick und einem anderen Geräusch
GRUPPE_LUECKE = 1.0       # B-Rolls, die höchstens so weit auseinander liegen, sind eine Gruppe
BROLL_PAUSE_HOOK = 5.0    # frühestens so viele Sekunden nach dem letzten B-Roll-Geräusch das nächste (im Hook)
BROLL_PAUSE = 45.0        # … und nach dem Hook (bei 50 B-Rolls etwa ein Geräusch je Minute)
KARTE_RUHE = 8.0          # so lange vor und nach einer Kapitelkarte kein B-Roll-Geräusch: der Akzent steht allein
TICKS_NUR_IM_HOOK = True
HOOK_BIS = 58.3           # Ende des Hooks, falls keine Kapitelkarte mit lt0 gefunden wird

HOOK_ENDE = 16.9          # „… ähnliche Umsätze zu erreichen.“ – danach Musik leiser
# Musik: Ziel-Lautheit im Mix (LUFS)
M_HOOK, M_DANACH, M_KARTE, M_SCHLUSS = -28.0, -36.0, -31.5, -30.0
M_PULS = {"sales": -37.0, "leadgen": -37.0}       # Stücke mit Puls fallen mehr auf, darum 1 dB leiser
M_KARTE_PULS = -33.5                              # … und an der Karte 2 dB leiser (Anschläge + Stimme kamen sonst über -1 dBFS)
ALT_HOOK, ALT_DANACH = 0.185, 0.093               # Faktoren vom 23.11. auf dem alten Bett (Hook -28, danach -36 LUFS)


def faktor(name):
    _, _, _, ist, ziel = FX[name]
    return min(1.0, round(10 ** ((ziel + FX_TRIM_DB - ist) / 20), 3))


def hook_bis(vis):
    """Ende des Hooks = erste Kapitelkarte mit eigener Anfangszeit lt0 („Punkt Nummer eins“)."""
    k = [v["lt0"] for v in vis if v["m"] == "karte" and v.get("lt0") is not None]
    return min(k) if k else HOOK_BIS


def ereignisse(vis):
    """Liste (Zeit, Klang, Beschreibung), nach Zeit sortiert."""
    import variante2 as V
    from brolle import MONTAGE
    wuerfel = random.Random(SAAT)
    hb = hook_bis(vis)
    # (Zeit, Rang, Klang, Beschreibung) – Rang 0 Anfang, 1 Kapitelkarte, 2 B-Roll, 3 Tick
    roh = [(0.0, 0, "zoom", "Zoom am Anfang"), (V.T26 - 0.05, 0, "karten", "26 Karten"), (V.T_MIT - 0.06, 0, "kacheln", "1.000 Kacheln")]
    karten = sorted((v.get("lt0") if v.get("lt0") is not None else v["t0"]) for v in vis if v["m"] == "karte")
    for k, t in enumerate(karten):
        roh.append((t, 1, KARTEN_KLAENGE[k % len(KARTEN_KLAENGE)], "Kapitelkarte"))
    brolls = sorted((v for v in vis if v["m"] == "broll"), key=lambda v: v["t0"])
    ende_vorher, letztes, zuletzt = -99.0, -99.0, []
    for v in brolls:
        neue_gruppe = v["t0"] - ende_vorher > GRUPPE_LUECKE
        ende_vorher = max(ende_vorher, v["t1"])
        pause = BROLL_PAUSE_HOOK if v["t0"] < hb else BROLL_PAUSE
        frei = all(abs(v["t0"] - t) >= (KARTE_RUHE if rang == 1 else ABSTAND) for t, rang, *_ in roh if rang < 2)   # nicht auf Anfang/Kapitelkarte
        if neue_gruppe and frei and v["t0"] - letztes >= pause:
            wahl = wuerfel.choice([n for n in BROLL_KLAENGE if n not in zuletzt[-2:]])
            zuletzt.append(wahl)
            letztes = v["t0"]
            roh.append((v["t0"], 2, wahl, v["name"]))
        if not TICKS_NUR_IM_HOOK or v["t0"] < hb:
            for j, (_, _, t) in enumerate(MONTAGE.get(v["name"], [])[1:]):
                if v["t0"] < t < v["t1"] - 0.1:
                    roh.append((t, 3, TICKS[j % len(TICKS)], v["name"] + " Schnitt"))
    aus = []
    for t, rang, n, w in sorted(roh, key=lambda e: (e[1], e[0])):
        def passt(t2, rang2):
            if rang == 0 and rang2 == 0:
                return True                                   # die drei Klänge am Anfang sind fest gesetzt
            if rang == 3 and rang2 == 3:
                return abs(t - t2) >= TICK_ABSTAND
            if rang == 3 or rang2 == 3:
                return abs(t - t2) >= TICK_ZU_ANDEREN
            return abs(t - t2) >= ABSTAND
        if all(passt(t2, r2) for t2, r2, *_ in aus):
            aus.append((t, rang, n, w))
    return [(t, n, w) for t, _, n, w in sorted(aus)]


def musik_kurve():
    """Punkte (t, Faktor) der Lautstärke-Kurve, gerechnet aus der gemessenen Lautheit je Teil des Betts."""
    mess = HIER / "musik" / "bett_messung.json"
    if not mess.exists():                                     # altes Bett ohne Messung: Kurve vom 23.11.
        return [(0, ALT_HOOK), (HOOK_ENDE - 0.5, ALT_HOOK), (HOOK_ENDE + 1.5, ALT_DANACH)]
    teile = json.loads(mess.read_text(encoding="utf-8"))["teile"]

    def f(teil, ziel):
        return round(10 ** ((ziel - teil["lufs"]) / 20), 4)
    hook = teile[0]
    korr = 10 ** (-hook["gain_db"] / 20)                      # der Hook ist das alte Bett mit festem Faktor: alte Werte umrechnen
    punkte = [(0, round(ALT_HOOK * korr, 4)), (HOOK_ENDE - 0.5, round(ALT_HOOK * korr, 4)), (HOOK_ENDE + 1.5, round(ALT_DANACH * korr, 4))]
    for teil in teile[1:]:
        t = teil["t0"]
        if teil["name"] == "schluss":
            punkte += [(t - 1.0, punkte[-1][1]), (t + 2.0, f(teil, M_SCHLUSS))]
            continue
        danach = f(teil, M_PULS.get(teil["name"], M_DANACH))
        karte = f(teil, M_KARTE_PULS if teil["name"] in M_PULS else M_KARTE)
        punkte += [(t - 1.0, punkte[-1][1]), (t + 1.0, karte), (t + 3.2, karte), (t + 6.5, danach)]
    return punkte


def ton(vis):
    ziel = HF / "assets" / "sfx"
    ziel.mkdir(exist_ok=True)
    for datei, *_ in FX.values():
        if not (ziel / datei).exists() or (BIB / datei).stat().st_mtime > (ziel / datei).stat().st_mtime:
            shutil.copy2(BIB / datei, ziel / datei)
    zeilen = []
    musik = HF / "assets" / "musik.m4a"
    if musik.exists():
        kurve = {"version": 1, "lanes": [{"target": "volume", "points": [{"t": round(t, 2), "v": v} for t, v in musik_kurve()]}]}
        zeilen.append(f'<audio id="musik" src="assets/musik.m4a" data-start="0" data-duration="{GESAMT:.4f}" data-track-index="8" '
                      f'data-volume="1" data-automation=\'{json.dumps(kurve)}\'></audio>')
    zahl = {}
    for k, (t, n, wo) in enumerate(ereignisse(vis)):
        datei, dauer, anker, *_ = FX[n]
        start = max(0.0, t - anker)
        zahl[n] = zahl.get(n, 0) + 1
        zeilen.append(f'<audio id="fx{k:03d}" class="fx" src="assets/sfx/{datei}" data-start="{start:.3f}" data-duration="{dauer:.2f}" '
                      f'data-track-index="{10 + k % 2}" data-volume="{faktor(n)}"></audio><!-- {n}: {wo} -->')
    print(f"Ton: Musik {'ja' if musik.exists() else 'fehlt noch'}, {len(zeilen) - musik.exists()} Geräusche", zahl)
    return "  " + "\n  ".join(zeilen) + "\n"
