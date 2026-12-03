# -*- coding: utf-8 -*-
"""B-Rolls der Timelines "A0x v24" im Stil von Abiels Grades aus "A01 v19" (29.11.2026, Abiels Auftrag).
   python grade24.py zeige            Zuordnung ausgeben, nichts ändern
   python grade24.py setze [A02 ...]  Grades kopieren (nur B-Roll-Clips auf V2 der v24-Timelines)

Vorgehen: Abiel hat in A01 v19 neun B-Rolls gegradet. Sein Grade wird mit CopyGrades übernommen:
  - gleicher Clip            -> sein Grade unverändert
  - anderer Clip, gleiche Szene/gleicher Dreh -> Grade des nächstliegenden Clips; Nodes mit Power Windows werden dort
    ausgeschaltet (die Maske sitzt auf dem Bild des Spender-Clips und läge hier an der falschen Stelle)
A01 v19 wird nur gelesen. An den Werten in den Nodes wird nichts verändert (das kann die Schnittstelle nicht)."""
import sys
from resolve_verbinden import resolve

VER = "v24"
# Ziel-Clip (Teil des Dateinamens) -> (Spender-Clip in A01 v19, Nodes, die ausgeschaltet werden, Begründung)
SPENDER = {
    "Team DSC_1280": ("Team DSC_1280", [], "derselbe Clip"),
    "Team DSC_1281": ("Team DSC_1281", [], "derselbe Clip"),
    "Team DSC_1332": ("Team DSC_1332", [], "derselbe Clip"),
    "Team DSC_1339": ("Team DSC_1339", [], "derselbe Clip"),
    "Team DSC_1333": ("Team DSC_1332", [], "gleiche Szene (Mann am Laptop vor dem Fenster)"),
    "Team DSC_1341": ("Team DSC_1339", [2], "gleiche Szene (zwei am Stehtisch); Fenster-Node aus"),
    "Team DSC_1262": ("Team DSC_1332", [], "gleicher Drehtag, Tageslicht; kein eigener Grade von Abiel für die Lounge"),
    "DSC_1357": ("Team DSC_1332", [], "Tageslicht am Fenster, gleicher Monat"),
    "DSC_1358": ("Team DSC_1332", [], "Tageslicht am Fenster, gleicher Monat"),
    "DSC_1359": ("Team DSC_1332", [], "Tageslicht am Fenster, gleicher Monat"),
    "DSC_1097": ("DSC_1091", [3, 4], "gleiche Nachtszene mit runder Lampe; Fenster-Nodes aus"),
    "AZR_0473": ("Team DSC_1332", [], "Tageslicht; Abiels einziger AZR-B-Roll (0482) hat nur die Umwandlungs-LUT"),
    "AZR_0428": ("DSC_1102", [3], "Dämmerung am Schreibtisch, kühl wie die Nachtszene; Fenster-Node aus"),
    "AZR_0429": ("DSC_1102", [3], "wie AZR_0428"),
    "AZR_0430": ("DSC_1102", [3], "wie AZR_0428"),
}


def main():
    was = sys.argv[1]
    ads = sys.argv[2:] or [f"A0{i}" for i in range(2, 10)]
    p = resolve().GetProjectManager().GetCurrentProject()
    tls = {p.GetTimelineByIndex(i).GetName(): p.GetTimelineByIndex(i) for i in range(1, p.GetTimelineCount() + 1)}
    quelle = {}
    for it in tls["A01 v19"].GetItemListInTrack("video", 2) or []:
        quelle[it.GetName().replace(".MOV", "")] = it
    def spender(name):
        for k, (q, aus, grund) in sorted(SPENDER.items(), key=lambda x: -len(x[0])):
            if k in name:
                return next(v for n, v in quelle.items() if n.endswith(q)), q, aus, grund
        return None
    for ad in ads:
        tl = tls[f"{ad} {VER}"]
        for it in tl.GetItemListInTrack("video", 2) or []:
            s = spender(it.GetName())
            if not s:
                print(f"{ad}: {it.GetName()} ohne Zuordnung"); continue
            src, q, aus, grund = s
            if was == "setze":
                p.SetCurrentTimeline(tl)
                ok = src.CopyGrades([it])
                g = it.GetNodeGraph()
                for n in aus:
                    g.SetNodeEnabled(n, False)
                print(f"{ad}: {it.GetName():28s} <- {q:14s} kopiert {ok}, Nodes {g.GetNumNodes()}, aus {aus}")
            else:
                print(f"{ad}: {it.GetName():28s} <- {q:14s} {grund}")
    if was == "setze":
        resolve().GetProjectManager().SaveProject()


if __name__ == "__main__":
    main()
