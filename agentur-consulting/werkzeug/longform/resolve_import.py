"""Legt das Resolve-Projekt an und importiert die Medien (ungegradet, Originaldateien)."""
import json
from pathlib import Path
from resolve_verbinden import resolve
HIER = Path(__file__).parent
S = json.loads((HIER / "resolve_spec.json").read_text(encoding="utf-8"))
NAME = "AC_YT01_26-Agenturen"
r = resolve(); pm = r.GetProjectManager()
p = pm.GetCurrentProject()
if not p or p.GetName() != NAME:
    p = pm.LoadProject(NAME) if NAME in pm.GetProjectListInCurrentFolder() else pm.CreateProject(NAME)
assert p, "Projekt nicht angelegt"
for k, v in (("timelineFrameRate", "29.97"), ("timelinePlaybackFrameRate", "29.97"), ("timelineResolutionWidth", "1920"), ("timelineResolutionHeight", "1080")):
    print(k, p.SetSetting(k, v), p.GetSetting(k))
mp = p.GetMediaPool(); root = mp.GetRootFolder()
vorh = {f.GetName(): f for f in root.GetSubFolderList()}
def ordner(n):
    return vorh.get(n) or mp.AddSubFolder(root, n)
def rein(n, pfade):
    f = ordner(n); mp.SetCurrentFolder(f)
    da = {c.GetClipProperty("File Path") for c in f.GetClipList()}
    neu = [x for x in pfade if x not in da]
    items = mp.ImportMedia(neu) if neu else []
    print(n, "neu", len(items or []), "von", len(neu), "| gesamt", len(f.GetClipList()))
rein("01 A-Roll", [S["aroll"]])
rein("02 B-Roll", sorted({b["pfad"] for b in S["broll"]}))
rein("03 Stimme", [t["pfad"] for t in S["ton"] if t["id"] == "stimme"])
rein("04 Musik", [t["pfad"] for t in S["ton"] if t["id"] == "musik"])
rein("05 Geraeusche", [t["pfad"] for t in S["ton"] if t["id"].startswith("fx")])
pm.SaveProject()
