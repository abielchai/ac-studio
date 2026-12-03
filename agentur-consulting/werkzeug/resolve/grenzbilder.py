# -*- coding: utf-8 -*-
"""Standbilder kurz vor und kurz nach jedem Szenenwechsel (Split <-> Sprecher, Karte), zur Prüfung der Captions.
Aufruf: python grenzbilder.py "A01 Terminkalender"  -> tests/<A01>grenzen/ und tests/<A01>grenzen_sheet.jpg"""
import json, os, subprocess, sys, time
import plan, captions
from resolve_verbinden import resolve
from bau import tc

HIER = os.path.dirname(os.path.abspath(__file__))


def main(ad):
    S = json.load(open(os.path.join(HIER, "schnitt", f"{ad}.json"), encoding="utf-8"))
    _, grenzen = captions.wortlisten(S)
    fps = S["fps"]
    frames = sorted({max(0, int(round(g * fps)) + d) for g in grenzen for d in (-4, 3)})
    ordner = os.path.join(HIER, "tests", ad[:3] + "grenzen")
    os.makedirs(ordner, exist_ok=True)
    import ablauf, time as _t                 # Resolve stürzt ~20 min nach dem Start ab: vorher neu starten
    t0 = ablauf.startzeit()
    if t0 is None or _t.time() - t0 + 240 > ablauf.FENSTER:
        ablauf.beenden(); ablauf.starten()
    r = resolve(); p = r.GetProjectManager().GetCurrentProject()
    assert p.GetName() == plan.PROJEKT
    tl = next(p.GetTimelineByIndex(i) for i in range(1, p.GetTimelineCount() + 1) if p.GetTimelineByIndex(i).GetName() == ad)
    p.SetCurrentTimeline(tl); r.OpenPage("edit")
    T0 = tl.GetStartFrame()
    for f in frames:
        datei = os.path.join(ordner, f"{ad[:3]}_{f:05d}.png")
        ziel = tc(T0 + f)
        for _ in range(30):
            tl.SetCurrentTimecode(ziel)
            if tl.GetCurrentTimecode() == ziel:
                break
            time.sleep(0.2)
        time.sleep(4.0)                       # Titel brauchen einen Moment, bis ihr Text geladen ist
        for _ in range(3):
            p.ExportCurrentFrameAsStill(datei)
            if os.path.exists(datei):
                break
            time.sleep(3.0)
    subprocess.run([sys.executable, "sheet.py", ordner], cwd=HIER)
    print("Fertig:", len(frames), "Bilder in", ordner)


if __name__ == "__main__":
    main(sys.argv[1])
