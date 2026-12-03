"""Weiche Sprecher-Fahrten in Resolve. Die ganze Fahrt liegt in dem A-Roll-Clip, dessen Bild den Rahmen füllt;
dort bewegt ein Fusion-Transform (Zeit-Ausdruck) das Bild von der Nachbar-Lage in die eigene.
Aufruf: python fahrt2.py "Timeline" [erste] [anzahl]"""
import sys, json
AD = r"D:\Agentur Consulting\03. YouTube\01 - 26 Agenturen geholfen\Arbeitsdateien"
sys.path.insert(0, AD)
from resolve_verbinden import resolve
r = resolve(); pm = r.GetProjectManager(); p = pm.GetCurrentProject(); mp = p.GetMediaPool()
tl = next(p.GetTimelineByIndex(i) for i in range(1, p.GetTimelineCount() + 1) if p.GetTimelineByIndex(i).GetName() == sys.argv[1])
p.SetCurrentTimeline(tl)
LAY = json.load(open(AD + r"\layout_v2.json", encoding="utf-8"))["segmente"]
FPS, T0 = 30000 / 1001, 108000
its = tl.GetItemListInTrack("video", 1)
C = [dict(it=it, a=it.GetStart() - T0, e=it.GetEnd() - T0, off=it.GetLeftOffset(), z=float(it.GetProperty("ZoomX")), pan=float(it.GetProperty("Pan")),
          tilt=float(it.GetProperty("Tilt")), rein=None, raus=None) for it in its]
for c in C:
    c["a0"], c["e0"] = c["a"], c["e"]
    c["voll"] = abs(c["pan"]) <= 960 * (c["z"] - 1) + 0.5 and abs(c["tilt"]) <= 540 * (c["z"] - 1) + 0.5
fahrten = [s for s in LAY if s["modus"] == "fahrt"]
ab = int(sys.argv[2]) if len(sys.argv) > 2 else 0
fahrten = fahrten[ab:ab + (int(sys.argv[3]) if len(sys.argv) > 3 else len(fahrten))]
for s in fahrten:
    f0, f1, m = round(s["t0"] * FPS), round(s["t1"] * FPS), round((s["t0"] + s["t1"]) / 2 * FPS)
    k = next((i for i, c in enumerate(C) if c["e0"] == m and i + 1 < len(C) and C[i + 1]["a0"] == m), None)
    if k is None or f1 - f0 < 2:
        print(f"{s['t0']:8.2f} übersprungen: kein Clip-Wechsel bei Bild {m}"); continue
    A, B = C[k], C[k + 1]
    if B["voll"] and A["a"] < f0:
        A["e"] = B["a"] = f0; B["rein"] = (f0, f1, A)
    elif A["voll"] and B["e"] > f1:
        A["e"] = B["a"] = f1; A["raus"] = (f0, f1, B)
    else:
        print(f"{s['t0']:8.2f} übersprungen: keine der beiden Lagen füllt den Rahmen"); continue
neu = [c for c in C if (c["a"], c["e"]) != (c["a0"], c["e0"])]
vorlage = C[0]["it"]
if neu:
    mpi = {id(c): c["it"].GetMediaPoolItem() for c in neu}
    print("lösche", len(neu), "Clips:", tl.DeleteClips([c["it"] for c in neu], False))
    infos = [dict(mediaPoolItem=mpi[id(c)], startFrame=c["off"] + c["a"] - c["a0"], endFrame=c["off"] + c["a"] - c["a0"] + c["e"] - c["a"],
                  trackIndex=1, recordFrame=T0 + c["a"], mediaType=1) for c in neu]
    ok = mp.AppendToTimeline(infos)
    print("neu gelegt:", len([x for x in ok if x]), "von", len(infos))
    for c, it in zip(neu, ok):
        c["it"] = it
        it.SetProperty("ZoomX", c["z"]); it.SetProperty("ZoomY", c["z"]); it.SetProperty("Pan", c["pan"]); it.SetProperty("Tilt", c["tilt"])
    if C[0] in neu:
        vorlage = next(c["it"] for c in C if c not in neu)
    print("Grade übernommen:", vorlage.CopyGrades([c["it"] for c in neu]))

def ease(c, f0, f1):
    u = f"max(0, min(1, (time-({f0 - c['a']}))/{f1 - f0}))"
    return f"iif({u}<0.5, 2*({u})^2, 1-2*(1-({u}))^2)"

n = 0
for c in C:
    if not (c["rein"] or c["raus"]):
        continue
    gr, cx, cy = "1", "0.5", "0.5"
    for art in ("rein", "raus"):
        if not c[art]:
            continue
        f0, f1, o = c[art]
        e = ease(c, f0, f1)
        w = f"(1-({e}))" if art == "rein" else f"({e})"
        gr += f"+({o['z'] / c['z'] - 1:.6f})*{w}"
        cx += f"+({(o['pan'] - c['pan']) / c['z'] / 1920:.6f})*{w}"
        cy += f"+({(o['tilt'] - c['tilt']) / c['z'] / 1080:.6f})*{w}"
    it = c["it"]
    if it.GetFusionCompCount():
        print("hat schon Fusion:", c["a"]); continue
    comp = it.AddFusionComp()
    mi, mo = comp.FindToolByID("MediaIn"), comp.FindToolByID("MediaOut")
    xf = comp.AddTool("Transform")
    xf.SetAttrs({"TOOLS_Name": "SprecherFahrt"})
    xf.ConnectInput("Input", mi); mo.ConnectInput("Input", xf)
    xf.SetInput("Edges", "Mirror")
    xf.Size.SetExpression(gr); xf.Center.SetExpression(f"Point({cx}, {cy})")
    n += 1
print(n, "Clips mit Fahrt |", sum(bool(c["rein"]) + bool(c["raus"]) for c in C), "Fahrten weich von", len(fahrten))
print("Ende", tl.GetEndFrame() - T0, "| A-Roll-Clips", len(tl.GetItemListInTrack("video", 1)))
pm.SaveProject()
