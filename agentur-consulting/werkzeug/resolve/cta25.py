# -*- coding: utf-8 -*-
"""Schluss-Einblendung (Mail-Formular) ohne den Zoom ins Formular (Abiel 30.11.2026: in A04 "alles abgecuttet"; dieselbe Grafik steckt in A02-A09).
   python cta25.py A04 [...]   rechnet Grafik/<Ad>v25/<f0>_cta.mov und tauscht den Clip an Ort und Stelle (alter Clip abgeschaltet auf "abgelegt (aus)")."""
import os, sys
os.environ.setdefault("AC_VER", "v24")
import ads20, v25
from resolve_verbinden import resolve
for kurz in sys.argv[1:]:
    ads20.lade(kurz)
    r = resolve(); pm = r.GetProjectManager(); p = pm.GetCurrentProject(); mp = p.GetMediaPool()
    tl = next(p.GetTimelineByIndex(i) for i in range(1, p.GetTimelineCount() + 1) if p.GetTimelineByIndex(i).GetName() == f"{kurz} v24")
    p.SetCurrentTimeline(tl); T0 = tl.GetStartFrame()
    namen = [tl.GetTrackName("video", i) for i in range(1, tl.GetTrackCount("video") + 1)]
    spur = next(i for i, n in enumerate(namen, 1) if n.startswith("Belege"))
    if "abgelegt (aus)" not in namen:
        tl.AddTrack("video"); tl.SetTrackName("video", tl.GetTrackCount("video"), "abgelegt (aus)"); namen.append("abgelegt (aus)")
    ablage = namen.index("abgelegt (aus)") + 1
    alt = next(i for i in tl.GetItemListInTrack("video", spur) if i.GetName().endswith("_cta.mov"))
    a, e, s0 = alt.GetStart(), alt.GetEnd(), alt.GetSourceStartFrame()
    n = e - a
    ziel = v25.grafik_pfad(kurz, a - T0, "cta"); ziel.parent.mkdir(parents=True, exist_ok=True)
    ads20.naht(ads20.szene(dict(art="cta", p=dict(ruhig=True), name=ziel.stem, f0=a - T0, f1=e - T0), n + s0)).schreibe(ziel)
    eig = alt.GetProperty()
    kopie = mp.AppendToTimeline([dict(mediaPoolItem=alt.GetMediaPoolItem(), startFrame=s0, endFrame=s0 + n, trackIndex=ablage, recordFrame=a, mediaType=1)])[0]
    for k, v in eig.items(): kopie.SetProperty(k, v)
    kopie.SetClipEnabled(False)
    tl.DeleteClips([alt], False)
    ordner = next((f for f in mp.GetRootFolder().GetSubFolderList() if f.GetName() == "00 Aktuelle Ads"), mp.GetRootFolder())
    mp.SetCurrentFolder(next((f for f in ordner.GetSubFolderList() if f.GetName().startswith("Grafik")), ordner))
    clip = mp.ImportMedia([str(ziel)])[0]
    neu = mp.AppendToTimeline([dict(mediaPoolItem=clip, startFrame=s0, endFrame=s0 + n, trackIndex=spur, recordFrame=a, mediaType=1)])[0]
    for k, v in eig.items(): neu.SetProperty(k, v)
    pm.SaveProject()
    print(f"{kurz}: Schluss {(a - T0) / 30:.1f}–{(e - T0) / 30:.1f} s neu ({n} Frames, Quelle ab {s0})", flush=True)
