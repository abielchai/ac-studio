# -*- coding: utf-8 -*-
"""Nimmt ein Stück [a, b) (Frames ab Timeline-Anfang) aus einer bestehenden Timeline heraus, ohne sie neu zu bauen
(Abiel 29.11.: nur noch genannte Stellen ändern). Clips werden gekürzt (SetRightOffset) und verschoben (SetPosition);
Grades, Keyframes und Lagen bleiben. Clips, die über das Stück hinweglaufen (Ton, Untertitel-Timelines), werden geteilt:
vorderer Teil gekürzt, hinterer Teil als zweiter Clip derselben Quelle angelegt. Die Musik wird nicht geteilt, sondern am Ende gekürzt.
Voraussetzung: b liegt auf einer Clipgrenze der A-Roll (Take-Schnitt), a im selben Clip davor."""
from resolve_verbinden import resolve


def raus(name, a, b, musik_spur=2):
    r = resolve(); pm = r.GetProjectManager(); p = pm.GetCurrentProject(); mp = p.GetMediaPool()
    tl = next(p.GetTimelineByIndex(i) for i in range(1, p.GetTimelineCount() + 1) if p.GetTimelineByIndex(i).GetName() == name)
    p.SetCurrentTimeline(tl)
    T0 = tl.GetStartFrame(); d = b - a; A, B = T0 + a, T0 + b
    ende = tl.GetEndFrame()
    log = []
    for art in ("video", "audio"):
        for tr in range(1, tl.GetTrackCount(art) + 1):
            items = sorted(tl.GetItemListInTrack(art, tr) or [], key=lambda i: i.GetStart())
            for it in items:
                s, e = it.GetStart(), it.GetEnd()
                if e <= A:
                    continue
                if art == "audio" and tr == musik_spur:
                    if e > ende - d:                                   # Musik läuft durch: nur hinten kürzen, weich ausblenden
                        it.SetRightOffset(it.GetRightOffset() + (e - (ende - d)))
                        try:
                            it.SetFades({"FadeIn": 0.0, "FadeOut": 30.0})
                        except Exception:
                            pass
                        log.append(f"A{tr} Musik hinten um {e - (ende - d)} gekürzt, Fades {it.GetFades()}")
                    continue
                if s >= B:
                    assert it.SetPosition({"trackType": art, "trackIndex": tr, "startFrame": s - d}), (art, tr, it.GetName())
                    log.append(f"{art[0].upper()}{tr} {it.GetName()[:26]} {s - T0}->{s - d - T0}")
                elif s < A and e > B:                                  # läuft darüber hinweg: teilen
                    eig = it.GetProperty() or {}
                    links = it.GetLeftOffset()
                    m = it.GetMediaPoolItem()
                    it.SetRightOffset(it.GetRightOffset() + (e - A))
                    q0 = links + (B - s)
                    neu = (mp.AppendToTimeline([dict(mediaPoolItem=m, startFrame=q0, endFrame=q0 + (e - B), trackIndex=tr, recordFrame=A,
                                                     mediaType=1 if art == "video" else 2)]) or [None])[0]
                    assert neu, (art, tr, it.GetName())
                    for k, v in eig.items():
                        neu.SetProperty(k, v)
                    log.append(f"{art[0].upper()}{tr} {it.GetName()[:26]} geteilt: {s - T0}-{a} und {a}-{neu.GetEnd() - T0} (Quelle ab {q0})")
                elif s < A < e <= B or (s < A and e == B):             # endet im Stück: hinten kürzen
                    it.SetRightOffset(it.GetRightOffset() + (e - A))
                    log.append(f"{art[0].upper()}{tr} {it.GetName()[:26]} Ende {e - T0}->{a}")
                else:
                    raise AssertionError(f"Clip liegt im oder am Stück: {art}{tr} {it.GetName()} {s - T0}-{e - T0}")
    for f, mk in sorted((tl.GetMarkers() or {}).items()):
        if f >= b:
            tl.DeleteMarkerAtFrame(f)
            tl.AddMarker(f - d, mk["color"], mk["name"], mk["note"], mk["duration"], mk.get("customData", ""))
    pm.SaveProject()
    print("\n".join(log)); print(f"{name}: {d} Frames heraus, Ende {tl.GetEndFrame() - T0}")
    return tl
