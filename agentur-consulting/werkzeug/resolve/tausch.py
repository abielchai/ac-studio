# -*- coding: utf-8 -*-
"""Tauscht einzelne B-Roll-Clips in einer bestehenden Timeline an Ort und Stelle (Abiel 29.11.: nur noch genannte Stellen ändern).
Der alte Clip wird nicht gelöscht, sondern mit Grade und Lage abgeschaltet auf die oberste Spur "abgelegt (aus)" gelegt.
   tausche("A07 v24", [(Frame in der Timeline, neue Datei, Sekunde, Bildmitte x, (Spender-Timeline, Spur, Clipname) oder None), ...])"""
import bau
from resolve_verbinden import resolve
BROLL = "/Volumes/X10 PRO/B-Roll/"


def tausche(timeline, liste):
    r = resolve(); pm = r.GetProjectManager(); p = pm.GetCurrentProject(); mp = p.GetMediaPool(); root = mp.GetRootFolder()
    tls = {p.GetTimelineByIndex(i).GetName(): p.GetTimelineByIndex(i) for i in range(1, p.GetTimelineCount() + 1)}
    tl = tls[timeline]; T0 = tl.GetStartFrame(); p.SetCurrentTimeline(tl)
    clips = {}
    def sammle(f):
        for c in f.GetClipList() or []:
            clips[c.GetClipProperty("File Path") or ""] = c
        for s in f.GetSubFolderList() or []:
            sammle(s)
    sammle(root)
    namen = [tl.GetTrackName("video", i) for i in range(1, tl.GetTrackCount("video") + 1)]
    if "abgelegt (aus)" not in namen:
        tl.AddTrack("video"); tl.SetTrackName("video", tl.GetTrackCount("video"), "abgelegt (aus)")
        namen.append("abgelegt (aus)")
    ablage = namen.index("abgelegt (aus)") + 1
    for frame, datei, ab, fx, spender in liste:
        alt = next(i for i in tl.GetItemListInTrack("video", 2) if i.GetStart() - T0 <= frame < i.GetEnd() - T0)
        a, e = alt.GetStart(), alt.GetEnd(); s0 = alt.GetSourceStartFrame()
        kopie = (mp.AppendToTimeline([dict(mediaPoolItem=alt.GetMediaPoolItem(), startFrame=s0, endFrame=s0 + e - a, trackIndex=ablage, recordFrame=a, mediaType=1)]) or [None])[0]
        assert kopie, "Ablage fehlgeschlagen: nichts gelöscht"
        for k, v in alt.GetProperty().items():
            kopie.SetProperty(k, v)
        assert alt.CopyGrades([kopie]), "Grade nicht kopiert: nichts gelöscht"
        kopie.SetClipEnabled(False)
        alt_name = alt.GetName()
        pfad = BROLL + datei
        if pfad not in clips:
            mp.SetCurrentFolder(next(f for f in root.GetSubFolderList() if f.GetName() == "06 B-Roll"))
            clips[pfad] = mp.ImportMedia([pfad])[0]
        tl.DeleteClips([alt], False)
        q = int(round(ab * 30))
        neu = (mp.AppendToTimeline([dict(mediaPoolItem=clips[pfad], startFrame=q, endFrame=q + e - a, trackIndex=2, recordFrame=a, mediaType=1)]) or [None])[0]
        assert neu, "neuer Clip nicht gelegt"
        for k, v in bau.lage_screen(dict(w=3840, h=2160), fx, 0.5, 0.3164, True).items():
            neu.SetProperty(k, float(v))
        g = None
        if spender:
            st_, spur, cn = spender
            src = next(i for i in tls[st_].GetItemListInTrack("video", spur) if cn in i.GetName())
            g = src.CopyGrades([neu])
        print(f"{timeline} {(a - T0) / 30:.1f}–{(e - T0) / 30:.1f} s: {alt_name} -> {datei} (Grade {g}); alter Clip abgeschaltet auf V{ablage}")
    pm.SaveProject()
    return tl, T0
