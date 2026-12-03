"""25.11. abends: die zwei B-Rolls unter dem Sneak Peek an passende Stellen kopieren (mit Grade) und Klicks an die Jump Cuts im Intro."""
import sys, os, json
AD = os.path.join("D:" + os.sep, "Agentur Consulting", "03. YouTube", "01 - 26 Agenturen geholfen", "Arbeitsdateien")
sys.path.insert(0, AD); sys.path.insert(0, os.getcwd())
from resolve_verbinden import resolve
from abdruck import abdruck
r = resolve(); p = r.GetProjectManager().GetCurrentProject(); mp = p.GetMediaPool(); tl = p.GetCurrentTimeline()
assert tl.GetName() == "YT01 Schnitt v9 (Intro Team + Kartenwand)", tl.GetName()
T0 = tl.GetStartFrame(); tc = tl.GetCurrentTimecode()
V2 = tl.GetItemListInTrack("video", 2)
def finde(name, s): return next(c for c in V2 if name in c.GetName() and c.GetStart() - T0 == s)
q1102, q1337 = finde("DSC_1102", 250), finde("DSC_1337", 292)
# Ziel: (Quelle, Start, Ende)
ZIEL = [(q1337, 1365, 1429), (q1102, 16562, 16630)]
for _, a, b in ZIEL:
    belegt = [c.GetName() for c in V2 if c.GetEnd() - T0 > a and c.GetStart() - T0 < b]
    assert not belegt, belegt
json.dump(abdruck(tl), open("vor_umsetzen.json", "w", encoding="utf-8"), ensure_ascii=False, default=str)
print("Sicherung:", tl.Export(os.path.join(AD, "Sicherung v9 vor B-Roll-Umzug und Klicks (25.11.).drt"), r.EXPORT_DRT))
for q, a, b in ZIEL:
    m = q.GetMediaPoolItem(); s0 = q.GetLeftOffset()
    neu = mp.AppendToTimeline([dict(mediaPoolItem=m, startFrame=s0, endFrame=s0 + (b - a), trackIndex=2, recordFrame=T0 + a, mediaType=1)])
    n = neu[0]
    for k, v in q.GetProperty().items():
        if n.GetProperty(k) != v: n.SetProperty(k, v)
    ok = q.CopyGrades([n])
    print(n.GetName(), n.GetStart() - T0, n.GetEnd() - T0, "links", n.GetLeftOffset(), "| Grade kopiert:", ok, "| Nodes", q.GetNodeGraph().GetNumNodes(), "->", n.GetNodeGraph().GetNumNodes(), "| Zoom", n.GetProperty("ZoomX"), n.GetProperty("RotationAngle"))
# Klicks
def alle(f, aus=None):
    aus = {} if aus is None else aus
    for c in f.GetClipList() or []: aus[c.GetName()] = c
    for u in f.GetSubFolderList() or []: alle(u, aus)
    return aus
pool = alle(mp.GetRootFolder()); ta, tb = pool["fx003_fx_tick_a.wav"], pool["fx004_fx_tick_b.wav"]
# tick_a setzt 6 Bilder nach Clipanfang ein, tick_b sofort
NEU = [(tb, 82), (tb, 250), (tb, 271), (ta, 313 - 6), (tb, 334)]
A4 = tl.GetItemListInTrack("audio", 4) or []
for _, s in NEU: assert not [c for c in A4 if c.GetEnd() - T0 > s and c.GetStart() - T0 < s + 14]
neu = mp.AppendToTimeline([dict(mediaPoolItem=m, startFrame=0, endFrame=14, trackIndex=4, recordFrame=T0 + s, mediaType=2) for m, s in NEU])
print("Klicks neu:", [(c.GetName(), c.GetStart() - T0, c.GetEnd() - T0, c.GetTrackTypeAndIndex()) for c in neu or []])
laut = []
for sp in (3, 4):
    for c in tl.GetItemListInTrack("audio", sp) or []:
        if "tick" in c.GetName() and c.GetStart() - T0 < 360:
            c.SetProperty("AudioVolume", 6.0); laut.append((c.GetName(), c.GetStart() - T0, c.GetProperty("AudioVolume")))
print("Klicks +6 dB:", laut)
tl.SetCurrentTimecode(tc)
json.dump(abdruck(tl), open("nach_umsetzen.json", "w", encoding="utf-8"), ensure_ascii=False, default=str)
