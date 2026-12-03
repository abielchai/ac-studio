import sys, json
AD = r"D:\Agentur Consulting\03. YouTube\01 - 26 Agenturen geholfen\Arbeitsdateien"
sys.path.insert(0, AD)
from resolve_verbinden import resolve
def abdruck(tl):
    A = {"ende": tl.GetEndFrame(), "marker": tl.GetMarkers(), "spuren": {}}
    for art in ("video", "audio"):
        for i in range(1, tl.GetTrackCount(art) + 1):
            L = []
            for c in tl.GetItemListInTrack(art, i) or []:
                d = dict(name=c.GetName(), start=c.GetStart(), ende=c.GetEnd(), links=c.GetLeftOffset(), eig=c.GetProperty(), fusion=c.GetFusionCompCount(), an=c.GetClipEnabled(), farbe=c.GetClipColor())
                if art == "video":
                    g = c.GetNodeGraph()
                    if g:
                        n = g.GetNumNodes(); d["nodes"] = [[g.GetNodeLabel(k), g.GetLUT(k), g.GetToolsInNode(k)] for k in range(1, n + 1)]
                    d["version"] = c.GetCurrentVersion()
                L.append(d)
            A["spuren"]["%s%d" % (art, i)] = dict(name=tl.GetTrackName(art, i), an=tl.GetIsTrackEnabled(art, i), clips=L)
    return A
if __name__ == "__main__":
    r = resolve(); tl = r.GetProjectManager().GetCurrentProject().GetCurrentTimeline()
    A = abdruck(tl); json.dump(A, open(sys.argv[1], "w", encoding="utf-8"), ensure_ascii=False, indent=1, default=str)
    print(tl.GetName(), {k: len(v["clips"]) for k, v in A["spuren"].items()}, "Seite", r.GetCurrentPage(), "TC", tl.GetCurrentTimecode())
