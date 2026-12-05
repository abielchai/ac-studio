# -*- coding: utf-8 -*-
"""Prüft eine fertige Resolve-Timeline (nicht die Pläne) auf kurze Sprecher-Bilder rund um Einblendungen (SCH-04; Abiel 04.12. und 05.12.:
„schnell zu Cam B wechselst und dann in Whiteboard reingehst … Fehler, den ich mehrmals gesagt habe … Bitte überprüfe, dass sowas nicht mehr passiert“).
Misst aus jeder Grafik-Datei (Alpha), wie viele Bilder Ein- und Ausblenden dauern; B-Rolls decken ab dem ersten Bild.
Meldet:
  EINFAHRT  ein Schnitt auf V1, während eine deckende Grafik noch hereinkommt oder schon geht (man sieht das Bild nach dem Schnitt kurz)
  KURZ      ein sichtbares Sprecher-Bild zwischen zwei Bildwechseln unter 2,5 s (Kamerawechsel, Sprung, Beginn/Ende einer Deckung)
Aufruf: python kamera_pruefung.py "VSL v3"      (nur lesen, ändert nichts)"""
import os, sys, json, subprocess, re
import numpy as np
HIER = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HIER)
from resolve_verbinden import resolve
GRAFIK = os.path.expanduser("~/Agentur Consulting/YouTube/03 - VSL Danke-Seite")
FPS = 30000 / 1001; MIN = round(2.5 * FPS)
DECKT_NICHT = {"neben", "variante"}          # Text neben dem Kopf: Sprecher bleibt sichtbar
zeit = lambda f: f"{int(f / FPS // 60)}:{f / FPS % 60:05.2f} (TC {int(f // 30 // 60):02d}:{int(f // 30 % 60):02d}:{int(f % 30):02d})"

def deckung(pfad, n):
    """Anteil gedeckter Pixel je Bild aus dem Alpha (klein gerechnet); nur Anfang und Ende (je 45 Bilder)."""
    def lies(ss, k):
        r = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{ss:.3f}", "-i", pfad, "-frames:v", str(k), "-vf", "alphaextract,scale=96:54", "-f", "rawvideo", "-pix_fmt", "gray", "-"],
                           capture_output=True)
        a = np.frombuffer(r.stdout, np.uint8).reshape(-1, 54, 96)
        return [(x > 250).mean() for x in a]
    k = min(45, n)
    return lies(0, k), lies(max(0, (n - k) / FPS), k)

def main(name):
    p = resolve().GetProjectManager().GetCurrentProject()
    tl = next(p.GetTimelineByIndex(i) for i in range(1, p.GetTimelineCount() + 1) if p.GetTimelineByIndex(i).GetName() == name); T0 = tl.GetStartFrame()
    art = {e["name"]: e["art"] for e in json.load(open(os.path.join(GRAFIK, "grafik_plan_stuecke.json"), encoding="utf-8"))}
    v1 = [(i.GetStart() - T0, i.GetEnd() - T0, i.GetName(), i.GetProperty("ZoomX"), i.GetLeftOffset()) for i in tl.GetItemListInTrack("video", 1) if i.GetClipEnabled()]
    deck = []      # (a, b, name, ein, aus)  ein/aus: Bilder bis voll gedeckt / ab wann nicht mehr
    for k in range(3, tl.GetTrackCount("video") + 1):
        if tl.GetTrackName("video", k) == "abgelegt (aus)": continue
        for i in tl.GetItemListInTrack("video", k) or []:
            if not i.GetClipEnabled(): continue
            a, b, nm = i.GetStart() - T0, i.GetEnd() - T0, i.GetName()
            stamm = re.sub(r"_v\d+[a-z]?\.mov$", "", nm)
            if k == 3: deck.append((a, b, nm, 0, 0)); continue        # B-Roll: harter Schnitt
            if art.get(stamm) in DECKT_NICHT: continue
            pfad = i.GetMediaPoolItem().GetClipProperty("File Path")
            vorn, hinten = deckung(pfad, b - a)
            voll = [j for j, x in enumerate(vorn) if x > 0.995]
            if not voll and max(vorn + hinten) < 0.995: continue      # deckt nie das ganze Bild (Schrift, Fenster über dem Sprecher)
            ein = voll[0] if voll else len(vorn)
            zu = [j for j, x in enumerate(hinten) if x > 0.995]
            aus = len(hinten) - 1 - zu[-1] if zu else len(hinten)
            deck.append((a, b, nm, ein, aus))
    deck.sort()
    zu = []                                     # vereinigte voll gedeckte Strecken
    for a, b, nm, ein, aus in deck:
        x, y = a + ein, b - aus
        if zu and x <= zu[-1][1]: zu[-1][1] = max(zu[-1][1], y)
        else: zu.append([x, y])
    gedeckt = lambda f: any(x <= f < y for x, y in zu)
    schnitte = [y[0] for x, y in zip(v1, v1[1:])]
    cam = lambda f: next(("A" if "1578" in n or "1580" in n or "1577" in n else "B") + ("+Punch" if z and float(z) > 1.0 else "") for a, b, n, z, l in v1 if a <= f < b)
    funde = []
    for c in schnitte:
        for a, b, nm, ein, aus in deck:
            if a <= c < a + ein and not gedeckt(c): funde.append((c, f"EINFAHRT  Schnitt {cam(c - 1)}→{cam(c)} bei {zeit(c)}, während {nm} noch hereinkommt ({c - a} von {ein} Bildern)"))
            if b - aus < c <= b and not gedeckt(c): funde.append((c, f"AUSFAHRT  Schnitt {cam(c - 1)}→{cam(c)} bei {zeit(c)}, während {nm} noch ausblendet"))
    # Lücken zwischen voll gedeckten Strecken: dort ist der Sprecher (ganz oder teilweise) zu sehen
    N = max(b for a, b, *_ in v1)
    luecken = [(0 if not zu else 0, zu[0][0])] if zu and zu[0][0] > 0 else []
    luecken += [(x[1], y[0]) for x, y in zip(zu, zu[1:])] + ([(zu[-1][1], N)] if zu and zu[-1][1] < N else [])
    for a, b in luecken:
        innen = [c for c in schnitte if a < c < b]
        if b - a < MIN:
            art_ = "gewollt (Abiel 04.12.: Anfang bei Cam A bleiben)" if a == 0 else "BLITZER "
            funde.append((a, f"{art_} Sprecher nur {(b - a) / FPS:.2f} s ({b - a} Bilder) zwischen zwei Einblendungen {zeit(a)}–{zeit(b)}, Cam {cam(a)}" + (f", darin Schnitt bei {', '.join(zeit(c) for c in innen)}" if innen else "")))
            continue
        for x, y in zip([a] + innen, innen + [b]):
            if y - x < MIN: funde.append((x, f"KURZ      Sprecher-Bild nur {(y - x) / FPS:.2f} s ({zeit(x)}–{zeit(y)}, Cam {cam(x)})"))
    print(f"{name}: {len(v1)} Sprecher-Clips, {len(schnitte)} Schnitte, {len(deck)} deckende Einblendungen")
    for a, b, nm, ein, aus in deck:
        if ein or aus: print(f"  {nm:32} {zeit(a)}  rein {ein} Bilder, raus {aus} Bilder")
    for f, t in sorted(funde): print(" ", t)
    print("Funde:", len(funde))
    return funde

if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "VSL v3")
