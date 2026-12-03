"""Holt die Reel-Stellen als 4K-ProRes aus Resolve (Mac, 30.11.2026). Ändert an der Timeline nichts.
  python reels_render.py pruefen    Projekt/Timeline/Offline-Clips anzeigen
  python reels_render.py verbinden  Offline-Clips (Windows-Pfade D:\\...) mit der SSD verbinden
  python reels_render.py render [name ...]
Voraussetzung: Projekt AC_YT01_26-Agenturen ist in Resolve offen (Abiel wechselt selbst oder gibt das Ja dazu).
"""
import os, sys, time, collections
os.environ.setdefault("RESOLVE_SCRIPT_API", "/Library/Application Support/Blackmagic Design/DaVinci Resolve/Developer/Scripting")
os.environ.setdefault("RESOLVE_SCRIPT_LIB", "/Applications/DaVinci Resolve/DaVinci Resolve.app/Contents/Libraries/Fusion/fusionscript.so")
sys.path.append(os.path.join(os.environ["RESOLVE_SCRIPT_API"], "Modules"))
import DaVinciResolveScript as dvr

F = 30000 / 1001
# t_*: dieselben Bilder wie die PC-Renders roh_zitat/roh_ki/roh_mio, zum Abgleich der Farbe (auf dem Mac fehlt die LUT WVFX 9)
TEST = {"t_zitat": (16738 / F, 16738 / F + 5.4), "t_ki": (14206 / F, 14206 / F + 8.0), "t_mio": (29281 / F, 29281 / F + 8.0)}
STELLEN = {"emo": (856.5, 906.6), "kaputt": (524.6, 570.2), "markt": (647.6, 751.8), "neid": (942.5, 979.0), "mail": (1084.5, 1163.5)}
STELLEN.update(TEST)
ZIEL = os.path.expanduser("~/Agentur Consulting/YouTube/01 - Reels/arbeit")
SSD = next((p for p in ("/Volumes/My Passport", "/Volumes/X10 PRO") if os.path.isdir(p + "/Agentur Consulting/03. YouTube")), None)
WIN = [("D:/", SSD + "/"), ("G:/", SSD + "/"), ("C:/Users/<nutzer>/Documents/", os.path.expanduser("~/"))]

r = dvr.scriptapp("Resolve"); pm = r.GetProjectManager(); p = pm.GetCurrentProject()
assert p and p.GetName().startswith("AC_YT01"), "offen ist: %s" % (p.GetName() if p else None)
mp = p.GetMediaPool()


def mac(pfad):
    pfad = pfad.replace("\\", "/")
    for a, b in WIN:
        if pfad.startswith(a): return b + pfad[len(a):]
    return pfad


def clips(ordner=None):
    ordner = ordner or mp.GetRootFolder()
    for c in ordner.GetClipList() or []: yield c
    for u in ordner.GetSubFolderList() or []: yield from clips(u)


# Die Reels kommen aus einer Kopie von v9 ohne die Spuren Kartenwand, Sneak Peek und Grafik (SetTrackEnable wirkt im Render nicht);
# die Farb-Testbereiche t_* aus v9 selbst, weil die PC-Renders die Grafik auch enthalten.
NAME = "YT01 Schnitt v9" if any(a.startswith("t_") for a in sys.argv[2:]) else "YT01 Reels (v9 ohne Grafik"


def timeline():
    for i in range(1, p.GetTimelineCount() + 1):
        t = p.GetTimelineByIndex(i)
        if t.GetName().startswith(NAME): return t


def offline():
    aus = []
    for c in clips():
        pf = c.GetClipProperty("File Path")
        if pf and not os.path.exists(pf): aus.append((c, pf))
    return aus


art = sys.argv[1] if len(sys.argv) > 1 else "pruefen"
if art == "pruefen":
    tl = timeline(); print("Projekt:", p.GetName(), "| Timeline:", tl.GetName() if tl else None, "| Bilder:", tl.GetEndFrame() - tl.GetStartFrame() if tl else None)
    off = offline(); print("Clips ohne Datei:", len(off))
    for c, pf in off[:12]: print("  ", pf, "->", mac(pf), os.path.exists(mac(pf)))
elif art == "verbinden":
    gruppen = collections.defaultdict(list)
    for c, pf in offline():
        neu = mac(pf)
        if os.path.exists(neu): gruppen[os.path.dirname(neu)].append(c)
        else: print("fehlt auch auf der SSD:", pf)
    for ordner, cs in gruppen.items(): print(len(cs), ordner, mp.RelinkClips(cs, ordner))
    print("noch ohne Datei:", len(offline()))
elif art == "render":
    tl = timeline(); assert tl, "Timeline v9 fehlt"; p.SetCurrentTimeline(tl); T0 = tl.GetStartFrame()
    os.makedirs(ZIEL, exist_ok=True)
    fmt = p.GetCurrentRenderFormatAndCodec(); an = {i: tl.GetIsTrackEnabled("video", i) for i in (3, 4, 5)}; jobs = []
    try:
        for i in an: tl.SetTrackEnable("video", i, False)
        print("Format:", p.SetCurrentRenderFormatAndCodec("mov", "ProRes422"))
        for name in sys.argv[2:] or [n for n in STELLEN if not os.path.exists(os.path.join(ZIEL, "roh_" + n + ".mov"))]:
            a, b = STELLEN[name]; fa, fb = round(a * F), round(b * F)
            ok = p.SetRenderSettings(dict(MarkIn=T0 + fa, MarkOut=T0 + fb - 1, TargetDir=ZIEL, CustomName="roh_" + name, SelectAllFrames=False,
                                          ExportVideo=True, ExportAudio=True, FormatWidth=3840, FormatHeight=2160, AudioCodec="lpcm"))
            j = p.AddRenderJob(); jobs.append(j); print(name, fa, fb, ok, j)
        t = time.time(); print("Start:", p.StartRendering(jobs, False))
        while p.IsRenderingInProgress(): time.sleep(3)
        for j in jobs: print(p.GetRenderJobStatus(j)); p.DeleteRenderJob(j)
        print("fertig nach %.0f s" % (time.time() - t))
    finally:
        for i, v in an.items(): tl.SetTrackEnable("video", i, v)
        print("Format zurück:", p.SetCurrentRenderFormatAndCodec(fmt["format"], fmt["codec"]))
