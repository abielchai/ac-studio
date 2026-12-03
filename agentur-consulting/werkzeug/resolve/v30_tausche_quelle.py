# -*- coding: utf-8 -*-
"""Quelle eines Grafik-Clips in einer gesperrten „<Ad> v30“ an Ort und Stelle tauschen (ReplaceClip): Lage, Länge, Einstellungen bleiben.
Nur wenn der Pool-Clip in keiner anderen Timeline benutzt wird.
   python v30_tausche_quelle.py "A04 v30" gs_sp3_b.mov "/…/Grafik/v30/A04/gs_sp3_c.mov" [weitere Paare: alt neu …]"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import v30_resolve as R

def arbeit(S):
    tln = sys.argv[1]; paare = list(zip(sys.argv[2::2], sys.argv[3::2])); tls = S.tls(); tl = tls[tln]
    for alt, neu in paare:
        assert os.path.exists(neu), neu
        treffer = [(i, it) for i in range(1, tl.GetTrackCount("video") + 1) for it in tl.GetItemListInTrack("video", i) or []
                   if it.GetMediaPoolItem() and os.path.basename(it.GetMediaPoolItem().GetClipProperty("File Path") or "") == alt]
        assert len(treffer) == 1, f"{alt}: {len(treffer)}x in {tln}"
        i, it = treffer[0]; m = it.GetMediaPoolItem(); mid = m.GetMediaId()
        andere = {n for n, t in tls.items() if n != tln for k in range(1, t.GetTrackCount("video") + 1) for x in t.GetItemListInTrack("video", k) or []
                  if x.GetMediaPoolItem() and x.GetMediaPoolItem().GetMediaId() == mid}
        assert not andere, f"{alt} auch in {andere}"
        assert m.ReplaceClip(neu), "ReplaceClip fehlgeschlagen"
        print(tln, "Spur", i, it.GetStart() - tl.GetStartFrame(), "-", it.GetEnd() - tl.GetStartFrame(), ":", alt, "->", os.path.basename(m.GetClipProperty("File Path")))
    S.pm.SaveProject()

R.laufe(arbeit, "Quelle tauschen " + sys.argv[1] + " (Hauptsession)")
