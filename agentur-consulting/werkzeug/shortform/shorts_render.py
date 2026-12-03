"""Rendert die drei Short-Stellen aus Resolve: 4K, ohne Grafikspuren (V3-V5 nur für den Render aus), mit Tonmischung."""
import sys, os, time
AD = r"D:\Agentur Consulting\03. YouTube\01 - 26 Agenturen geholfen\Arbeitsdateien"
sys.path.insert(0, AD)
from resolve_verbinden import resolve
ZIEL = os.path.join(os.path.dirname(AD), "Export", "Shorts", "roh"); os.makedirs(ZIEL, exist_ok=True)
F = 30000 / 1001
STELLEN = [("zitat", 558.5, 564.0)]
r = resolve(); p = r.GetProjectManager().GetCurrentProject(); tl = p.GetCurrentTimeline(); T0 = tl.GetStartFrame()
assert tl.GetName().startswith("YT01 Schnitt v9"), tl.GetName()
seite = r.GetCurrentPage(); tc = tl.GetCurrentTimecode(); fmt = p.GetCurrentRenderFormatAndCodec(); print("vorher:", fmt)
an = {i: tl.GetIsTrackEnabled("video", i) for i in (3, 4, 5)}
jobs = []
try:
    for i in an: tl.SetTrackEnable("video", i, False)
    print("Format:", p.SetCurrentRenderFormatAndCodec("mov", "ProRes422"))
    for name, a, b in STELLEN:
        fa, fb = round(a * F), round(b * F)
        ok = p.SetRenderSettings(dict(MarkIn=T0 + fa, MarkOut=T0 + fb - 1, TargetDir=ZIEL, CustomName="roh_" + name,
                                      ExportVideo=True, ExportAudio=True, FormatWidth=3840, FormatHeight=2160, AudioCodec="lpcm"))
        j = p.AddRenderJob(); jobs.append(j); print(name, fa, fb, ok, j)
    t = time.time(); print("Start:", p.StartRendering(jobs, False))
    while p.IsRenderingInProgress(): time.sleep(3)
    for j in jobs:
        print(p.GetRenderJobStatus(j)); p.DeleteRenderJob(j)
    print("fertig nach %.0f s" % (time.time() - t))
finally:
    for i, v in an.items(): tl.SetTrackEnable("video", i, v)
    print("Format zurück:", p.SetCurrentRenderFormatAndCodec("mov", "H264_NVIDIA"), p.GetCurrentRenderFormatAndCodec())
    r.OpenPage(seite); tl.SetCurrentTimecode(tc)
    print("Spuren:", [tl.GetIsTrackEnabled("video", i) for i in range(1, 6)], "| Aufträge in der Liste:", len(p.GetRenderJobList()))
