import sys, json, os, time
AD = r"D:\Agentur Consulting\03. YouTube\01 - 26 Agenturen geholfen\Arbeitsdateien"
sys.path.insert(0, AD)
from resolve_verbinden import resolve
ZIEL = os.path.join(os.path.dirname(AD), "Export", "B-Roll-Kontrolle"); os.makedirs(ZIEL, exist_ok=True)
r = resolve(); p = r.GetProjectManager().GetCurrentProject(); tl = p.GetCurrentTimeline(); T0 = tl.GetStartFrame()
seite = r.GetCurrentPage(); tc = tl.GetCurrentTimecode()
A = json.load(open("jetzt.json", encoding="utf-8")); C = A["spuren"]["video2"]["clips"]; ENDE = A["ende"] - T0
G = []
for c in C:
    s, e = c["start"] - T0, c["ende"] - T0
    if G and s - G[-1]["clips"][-1]["e"] <= 105: G[-1]["clips"].append(dict(s=s, e=e, c=c))
    else: G.append(dict(clips=[dict(s=s, e=e, c=c)]))
for i, g in enumerate(G):
    g["nr"] = i + 1; g["a"] = max(0, g["clips"][0]["s"] - 60); g["b"] = min(ENDE, g["clips"][-1]["e"] + 45); g["datei"] = "s%02d" % (i + 1)
print(len(G), "Stellen,", sum(g["b"] - g["a"] for g in G), "Bilder")
nur = int(sys.argv[1]) if len(sys.argv) > 1 else None
print("Format:", p.SetCurrentRenderFormatAndCodec("mov", "ProRes422"), p.GetCurrentRenderFormatAndCodec())
jobs = []
for g in G:
    if nur and g["nr"] != nur: continue
    if os.path.exists(os.path.join(ZIEL, g["datei"] + ".mov")): continue
    ok = p.SetRenderSettings(dict(MarkIn=T0 + g["a"], MarkOut=T0 + g["b"] - 1, TargetDir=ZIEL, CustomName=g["datei"],
                                  ExportVideo=True, ExportAudio=True, FormatWidth=1920, FormatHeight=1080, AudioCodec="lpcm"))
    j = p.AddRenderJob(); jobs.append(j)
    if not ok or not j: print("Fehler bei", g["datei"], ok, j)
print(len(jobs), "Aufträge"); t = time.time()
print("Start:", p.StartRendering(jobs, False))
while p.IsRenderingInProgress(): time.sleep(3)
for j in jobs:
    s = p.GetRenderJobStatus(j)
    if s.get("JobStatus") != "Complete": print(j, s)
    p.DeleteRenderJob(j)
print("fertig nach %.0f s" % (time.time() - t), len(os.listdir(ZIEL)), "Dateien")
r.OpenPage(seite); tl.SetCurrentTimecode(tc)
json.dump([dict(nr=g["nr"], a=g["a"], b=g["b"], datei=g["datei"], clips=[dict(s=k["s"], e=k["e"], name=k["c"]["name"], eig=k["c"]["eig"], nodes=k["c"].get("nodes")) for k in g["clips"]]) for g in G],
          open("stellen.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
