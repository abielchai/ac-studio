# -*- coding: utf-8 -*-
"""Prüft die Caption-Timelines eines Ads: jeder Titel muss einen gesetzten Text haben. Titel mit dem Platzhalter
("Erste Caption // zweite ...") oder ohne Text sind Reste des Einfügens und werden gelöscht (nur in "<Ad> - AC Captions*").
Aufruf: python captions_pruefen.py [--nur-zeigen] "A01 Terminkalender" ..."""
import sys, time
import plan
from resolve_verbinden import resolve

TEXT = "DynParamText0"
PLATZHALTER = "Erste Caption"


def tc(frame):
    n = 30
    return f"{frame // (3600 * n):02d}:{frame // (60 * n) % 60:02d}:{frame // n % 60:02d}:{frame % n:02d}"


def loader_of(item):
    comp = item.GetFusionCompByIndex(1)
    if not comp:
        return None
    for t in comp.GetToolList(False).values():
        if t.GetAttrs().get("TOOLS_RegID") == "OGrafLoader":
            return t
    return None


def main(args):
    zeigen = "--nur-zeigen" in args
    ads = [a for a in args if a != "--nur-zeigen"]
    import ablauf, time as _t                 # Resolve stürzt ~20 min nach dem Start ab: vorher neu starten
    t0 = ablauf.startzeit()
    if t0 is None or _t.time() - t0 + 240 > ablauf.FENSTER:
        ablauf.beenden(); ablauf.starten()
    r = resolve(); p = r.GetProjectManager().GetCurrentProject()
    assert p.GetName() == plan.PROJEKT
    r.OpenPage("edit")
    alle = [p.GetTimelineByIndex(i) for i in range(1, p.GetTimelineCount() + 1)]
    for ad in ads:
        for tl in [t for t in alle if t.GetName().startswith(ad + " - AC Captions")]:
            p.SetCurrentTimeline(tl)
            weg, ok = [], 0
            for it in tl.GetItemListInTrack("video", 1) or []:
                ld = loader_of(it)
                txt = None
                for _ in range(20):
                    try:
                        txt = ld and ld.GetInput(TEXT)
                    except Exception:
                        txt = None
                    if txt:
                        break
                    tl.SetCurrentTimecode(tc(it.GetStart() + 1))
                    time.sleep(0.25)
                if not txt or str(txt).startswith(PLATZHALTER):
                    weg.append(it)
                else:
                    ok += 1
            print(f"{tl.GetName()}: {ok} Titel mit Text, {len(weg)} Reste " + str([(it.GetStart() - tl.GetStartFrame(), it.GetDuration()) for it in weg]))
            if weg and not zeigen:
                tl.DeleteClips(weg, False)
    r.GetProjectManager().SaveProject()


if __name__ == "__main__":
    main(sys.argv[1:])
