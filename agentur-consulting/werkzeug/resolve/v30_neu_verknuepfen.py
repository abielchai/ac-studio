# -*- coding: utf-8 -*-
"""Media offline nach kurzem Abmelden der X10 PRO (02.12. abends): alle Pool-Clips durchgehen, Datei vorhanden? -> RelinkClips je Ordner.
Ändert nur die Verknüpfung, nichts an Timelines, Grades oder Clip-Einstellungen.
   python v30_neu_verknuepfen.py [pruefe]"""
import os, sys, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import v30_resolve as R
NUR_PRUEFEN = len(sys.argv) > 1 and sys.argv[1] == "pruefe"

def alle(ordner, aus):
    for c in ordner.GetClipList() or []: aus.append(c)
    for u in ordner.GetSubFolderList() or []: alle(u, aus)
    return aus

def arbeit(S):
    clips = alle(S.mp.GetRootFolder(), [])
    nach_ordner = collections.defaultdict(list); fehlt = []; ohne = 0
    for c in clips:
        p = c.GetClipProperty("File Path") or ""
        if not p: ohne += 1; continue
        if os.path.exists(p): nach_ordner[os.path.dirname(p)].append(c)
        else: fehlt.append(p)
    print(f"Pool-Clips {len(clips)}, mit Datei {sum(map(len, nach_ordner.values()))}, ohne Dateipfad (Timelines, Titel …) {ohne}, Datei fehlt {len(fehlt)}")
    for p in fehlt[:20]: print("   FEHLT:", p)
    if NUR_PRUEFEN: return
    ok = schlecht = 0
    for d, cs in nach_ordner.items():
        if S.mp.RelinkClips(cs, d): ok += len(cs)
        else: schlecht += len(cs); print("   Relink nicht gelungen:", d, len(cs))
    print(f"neu verknüpft {ok}, nicht gelungen {schlecht}")
    S.pm.SaveProject()

R.laufe(arbeit, "Clips neu verknüpfen (Hauptsession)")
