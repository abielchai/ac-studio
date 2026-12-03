# -*- coding: utf-8 -*-
"""Sprecher-Vollbild-Stellen aus v25.py mit Zoomfahrten statt harter Sprünge (Abiel 30.11.2026: "keine harten Cuts rein und raus, Fahrten dürfen schnell sein").
Einzelne Clips bekommen über die Schnittstelle keine Keyframes. Deshalb: je Ad eine Hilfs-Timeline "<A0x> Sprecher-Fahrten" per XML (wie die A-Roll beim Bau,
Keyframes alle 2 Frames), darin dieselben A-Roll-Stücke an derselben Stelle, Grade/Drehung/Distortion vom A-Roll-Clip der Ad kopiert. Diese Timeline liegt
stückweise als verschachtelter Clip auf der Belege-Spur, wo vorher meine Clips mit festem Zoom lagen.
Zoomverlauf je Stelle: beginnt und endet mit dem Zoom der A-Roll davor/danach (nahtlos), fährt in FAHRT Frames auf den Zielzoom; zwei Zielwerte hintereinander
werden mit einer Fahrt verbunden. Grenzt die Stelle an eine Einblendung oder ein B-Roll (dort ist ohnehin ein Bildwechsel), beginnt sie direkt im Zielzoom.
   python fahrt25.py baue A06            Hilfs-Timeline bauen
   python fahrt25.py setze A06 [Name]    in die Ad legen (Vorgabe "A06 v24")"""
import os, sys, json, math, subprocess
os.environ.setdefault("AC_VER", "v24")
from urllib.parse import quote
import ads20, bau, v25, studio as st
from ads20 import Z, HIER
from resolve_verbinden import resolve

FAHRT = 16
VERSATZ = {"A07": (2011, 27)}          # in A07 hat Abiel bei Frame 2011 27 Frames herausschneiden lassen: Plan-Frame = Timeline-Frame + 27 dahinter
sm = lambda x: (lambda t: t * t * (3 - 2 * t))(max(0.0, min(1.0, x)))


def laeufe(kurz):
    r = []
    for was, f0, f1, *rest in v25.PLAN[kurz]:
        if was != "voll":
            continue
        if r and r[-1]["f1"] == f0:
            r[-1]["ziele"].append((f0, f1, rest[0])); r[-1]["f1"] = f1
        else:
            r.append(dict(f0=f0, f1=f1, ziele=[(f0, f1, rest[0])]))
    return r


def umgebung(kurz, name=None):
    r = resolve(); pm = r.GetProjectManager(); p = pm.GetCurrentProject(); mp = p.GetMediaPool()
    tls = {p.GetTimelineByIndex(i).GetName(): p.GetTimelineByIndex(i) for i in range(1, p.GetTimelineCount() + 1)}
    tl = tls[name or f"{kurz} v24"]
    namen = [tl.GetTrackName("video", i) for i in range(1, tl.GetTrackCount("video") + 1)]
    spur = next(i for i, n in enumerate(namen, 1) if n.startswith("Belege"))
    return r, pm, p, mp, tls, tl, spur


def kurve(kurz, lauf, tl, spur):
    """Zoom je Frame des Laufs."""
    T0 = tl.GetStartFrame(); f0, f1 = lauf["f0"], lauf["f1"]
    def plan_f(f):
        v = VERSATZ.get(kurz)
        return f + v[1] if v and f >= v[0] else f
    def frei(f):                                     # liegt bei Frame f nur die A-Roll im Bild?
        for sp in (2, spur):
            for it in tl.GetItemListInTrack("video", sp) or []:
                if it.GetStart() - T0 <= f < it.GetEnd() - T0 and it.GetClipEnabled():
                    return False
        return 0 <= f < tl.GetEndFrame() - T0
    zs = ads20.z_normal(plan_f(f0 - 1), 10 ** 9) if frei(f0 - 1) else None
    ze = ads20.z_normal(plan_f(f1), 10 ** 9) if frei(f1) else None
    ziele = lauf["ziele"]
    kn = []                                           # Stützpunkte (Frame, Zoom)
    kn.append((f0, zs if zs else ziele[0][2]))
    if zs:
        kn.append((f0 + FAHRT, ziele[0][2]))
    for (_, b_, za), (_, _, zb) in zip(ziele, ziele[1:]):
        kn += [(b_ - FAHRT // 2, za), (b_ + FAHRT // 2, zb)]
    if ze:
        kn.append((f1 - 1 - FAHRT, ziele[-1][2]))
    kn.append((f1 - 1, ze if ze else ziele[-1][2]))
    def z(f):
        for (a, za), (b_, zb) in zip(kn, kn[1:]):
            if a <= f <= b_:
                return math.exp(st.lerp(math.log(za), math.log(zb), sm((f - a) / max(1, b_ - a))))
        return kn[-1][1]
    return z, zs, ze


def baue(kurz, name=None):
    ads20.lade(kurz)
    S = json.load(open(HIER / "schnitt" / f"{kurz} v24.json", encoding="utf-8"))
    r, pm, p, mp, tls, tl, spur = umgebung(kurz, name)
    T0 = tl.GetStartFrame(); ende = tl.GetEndFrame() - T0
    dauer = int(subprocess.run([st.FP, "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=nb_frames", "-of", "csv=p=0", str(Z.aroll)],
                               capture_output=True, text=True, check=True).stdout.strip())
    dn = Z.aroll.name
    items, info = [], []
    for lauf in laeufe(kurz):
        f0, f1 = lauf["f0"], lauf["f1"]
        z, zs, ze = kurve(kurz, lauf, tl, spur)
        # die A-Roll kann mitten in der Stelle geschnitten sein (Pause entfernt): je A-Roll-Stück ein Clip, der Zoomverlauf läuft durch
        for v1 in [i for i in tl.GetItemListInTrack("video", 1) if i.GetStart() - T0 < f1 and i.GetEnd() - T0 > f0]:
            a, e = max(f0, v1.GetStart() - T0), min(f1, v1.GetEnd() - T0)
            q = v1.GetSourceStartFrame() + (T0 + a - v1.GetStart())
            kfs = [(f,) + bau.lage_aroll(S["take"], z(f)) for f in sorted(set(range(a, e, 2)) | {e - 1})]
            sc = "".join(f"<keyframe><when>{q + f - a}</when><value>{zz * 100:.4f}</value></keyframe>" for f, zz, _, _ in kfs)
            ce = "".join(f"<keyframe><when>{q + f - a}</when><value><horiz>{pa / 1080:.6f}</horiz><vert>{-ti / 1920:.6f}</vert></value></keyframe>" for f, _, pa, ti in kfs)
            _, z0, p0, t0 = kfs[0]
            n = len(items) + 1
            datei = "" if n > 1 else (f"<name>{dn}</name><pathurl>file://localhost{quote(str(Z.aroll))}</pathurl><duration>{dauer}</duration>"
                                      "<rate><timebase>30</timebase><ntsc>TRUE</ntsc></rate>"
                                      "<media><video><samplecharacteristics><width>2160</width><height>3840</height></samplecharacteristics></video></media>")
            items.append(
                f"<clipitem id='a{n}'><name>{dn}</name><duration>{dauer}</duration><enabled>TRUE</enabled><rate><timebase>30</timebase><ntsc>TRUE</ntsc></rate>"
                f"<start>{a}</start><end>{e}</end><in>{q}</in><out>{q + e - a}</out><file id='f1'>{datei}</file>"
                "<filter><effect><name>Basic Motion</name><effectid>basic</effectid><effectcategory>motion</effectcategory>"
                "<effecttype>motion</effecttype><mediatype>video</mediatype>"
                f"<parameter><parameterid>scale</parameterid><name>Scale</name><valuemin>0</valuemin><valuemax>1000</valuemax><value>{z0 * 100:.4f}</value>{sc}</parameter>"
                f"<parameter><parameterid>center</parameterid><name>Center</name><value><horiz>{p0 / 1080:.6f}</horiz><vert>{-t0 / 1920:.6f}</vert></value>{ce}</parameter>"
                "</effect></filter></clipitem>")
        info.append(f"  {f0 / 30:5.1f}–{f1 / 30:5.1f} s: Zoom {('%.2f' % zs) if zs else 'Bildwechsel'} -> {' -> '.join('%.2f' % x[2] for x in lauf['ziele'])} -> {('%.2f' % ze) if ze else 'Bildwechsel'}")
    hn = f"{kurz} Sprecher-Fahrten"
    xml = HIER / "schnitt" / f"{hn}.xml"
    xml.write_text("<?xml version='1.0' encoding='UTF-8'?><!DOCTYPE xmeml><xmeml version='5'><sequence id='s1'>"
                   f"<name>{hn}</name><duration>{ende}</duration><rate><timebase>30</timebase><ntsc>TRUE</ntsc></rate>"
                   "<media><video><format><samplecharacteristics><width>1080</width><height>1920</height><pixelaspectratio>square</pixelaspectratio>"
                   "<rate><timebase>30</timebase><ntsc>TRUE</ntsc></rate></samplecharacteristics></format><track>"
                   + "".join(items) + "</track></video></media></sequence></xmeml>", encoding="utf-8")
    if hn in tls:
        mp.DeleteTimelines([tls[hn]])                 # nur die eigene Hilfs-Timeline
    root = mp.GetRootFolder()
    akt = next(f for f in root.GetSubFolderList() if f.GetName() == "00 Aktuelle Ads")
    ord_ = next((f for f in akt.GetSubFolderList() if f.GetName().startswith("Sprecher-Fahrten")), None) or mp.AddSubFolder(akt, "Sprecher-Fahrten (gehören zu den Ads)")
    mp.SetCurrentFolder(ord_)
    h = mp.ImportTimelineFromFile(str(xml), {"timelineName": hn, "importSourceClips": True})
    assert h, "XML-Import fehlgeschlagen (Hinweisfenster in Resolve?)"
    p.SetCurrentTimeline(h); H0 = h.GetStartFrame()
    for it in h.GetItemListInTrack("video", 1):
        f0 = it.GetStart() - H0
        v1 = next(i for i in tl.GetItemListInTrack("video", 1) if i.GetStart() - T0 <= f0 < i.GetEnd() - T0)
        it.SetProperty("RotationAngle", float(v1.GetProperty("RotationAngle"))); it.SetProperty("Distortion", float(v1.GetProperty("Distortion")))
        assert v1.CopyGrades([it]), "Grade nicht kopiert"
    pm.SaveProject()
    print(kurz, "Hilfs-Timeline", hn, len(items), "Stellen"); print("\n".join(info), flush=True)


def setze(kurz, name=None):
    r, pm, p, mp, tls, tl, spur = umgebung(kurz, name)
    h = tls[f"{kurz} Sprecher-Fahrten"]; hm = h.GetMediaPoolItem()
    p.SetCurrentTimeline(tl); T0 = tl.GetStartFrame()
    for lauf in laeufe(kurz):
        f0, f1 = lauf["f0"], lauf["f1"]
        alt = [i for i in tl.GetItemListInTrack("video", spur) or [] if f0 <= i.GetStart() - T0 and i.GetEnd() - T0 <= f1]
        assert alt and all("entrauscht" in i.GetName() or "Sprecher-Fahrten" in i.GetName() for i in alt), f"{kurz} {f0}: dort liegt etwas anderes: {[i.GetName() for i in alt]}"
        tl.DeleteClips(alt, False)                    # nur meine eigenen Vollbild-Clips vom 30.11.
        neu = (mp.AppendToTimeline([dict(mediaPoolItem=hm, startFrame=f0, endFrame=f1, trackIndex=spur, recordFrame=T0 + f0, mediaType=1)]) or [None])[0]
        assert neu and neu.GetStart() == T0 + f0 and neu.GetEnd() == T0 + f1, f"{kurz} {f0}: verschachtelter Clip liegt falsch"
    pm.SaveProject()
    print(tl.GetName(), len(laeufe(kurz)), "Stellen mit Fahrt gesetzt", flush=True)


if __name__ == "__main__":
    {"baue": baue, "setze": setze}[sys.argv[1]](*sys.argv[2:])
