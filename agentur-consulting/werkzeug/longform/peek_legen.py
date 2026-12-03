import sys, os, json, glob
AD = os.path.join("D:" + os.sep, "Agentur Consulting", "03. YouTube", "01 - 26 Agenturen geholfen", "Arbeitsdateien")
sys.path.insert(0, AD); sys.path.insert(0, os.getcwd())
from resolve_verbinden import resolve
from abdruck import abdruck
r = resolve(); p = r.GetProjectManager().GetCurrentProject(); mp = p.GetMediaPool(); tl = p.GetCurrentTimeline()
assert tl.GetName() == "YT01 Schnitt v9 (Intro Team + Kartenwand)", tl.GetName()
T0 = tl.GetStartFrame(); tc = tl.GetCurrentTimecode()
assert not (tl.GetItemListInTrack("video", 4) or []), "V4 ist nicht leer"
json.dump(abdruck(tl), open("vor_peek.json", "w", encoding="utf-8"), ensure_ascii=False, default=str)
sich = os.path.join(AD, "Sicherung v9 vor Sneak Peek (25.11.).drt"); print("Sicherung:", tl.Export(sich, r.EXPORT_DRT))
Z = os.path.join(os.path.dirname(AD), "Export", "Resolve", "Sneak Peek"); dateien = sorted(glob.glob(os.path.join(Z, "peek_*.mov")))
wurzel = mp.GetRootFolder(); vor = mp.GetCurrentFolder()
ordner = next((u for u in wurzel.GetSubFolderList() if u.GetName() == "05 Sneak Peek"), None) or mp.AddSubFolder(wurzel, "05 Sneak Peek")
mp.SetCurrentFolder(ordner); clips = mp.ImportMedia(dateien); mp.SetCurrentFolder(vor)
clips = sorted(clips, key=lambda c: c.GetName()); print([c.GetName() for c in clips])
G = [250, 271, 292, 313, 334, 356]
infos = [dict(mediaPoolItem=c, startFrame=7, endFrame=7 + G[i + 1] - G[i], trackIndex=4, recordFrame=T0 + G[i], mediaType=1) for i, c in enumerate(clips)]
neu = mp.AppendToTimeline(infos)
for c in neu or []: print("neu:", c.GetName(), c.GetStart() - T0, c.GetEnd() - T0, c.GetTrackTypeAndIndex())
print("Spur:", tl.SetTrackName("video", 4, "Sneak Peek"), tl.SetTrackEnable("video", 4, True))
m = tl.GetItemListInTrack("audio", 2); assert len(m) == 1
print("Musik:", m[0].GetName(), m[0].GetProperty("AudioVolume"), "->", m[0].SetProperty("AudioVolume", -2.0), m[0].GetProperty("AudioVolume"))
tl.SetCurrentTimecode(tc)
json.dump(abdruck(tl), open("nach_peek.json", "w", encoding="utf-8"), ensure_ascii=False, default=str)
