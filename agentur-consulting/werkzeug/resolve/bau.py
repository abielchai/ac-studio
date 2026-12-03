# -*- coding: utf-8 -*-
"""Baut je Ad eine Timeline in Resolve aus schnitt/<Ad>.json (planen.py).
Spuren: V1 A-Roll (Original, Look-LUT als Startpunkt, Zoom/Lage je Abschnitt), V2 Screens, V3 Karten und Wörter (Fusion-Text),
A1 Stimme (Original-Ton), A2 Musik. Marker: blau Screen, lila Karte, gelb Wort, rot prüfen.
Aufruf: python bau.py [--still ordner | --nur-still ordner] "A01 Terminkalender" ...   ACHTUNG: eine Timeline gleichen Namens wird ersetzt."""
import json, math, os, sys, time
from pathlib import Path
import plan
from resolve_verbinden import resolve

HIER = Path(__file__).parent
GRAFIK = HIER.parent / "Grafik"
FPS = 30000 / 1001
AUGEN = json.load(open(HIER / "augen.json"))
W, H = 1080, 1920
SPLIT_Z, SPLIT_AUGE = 1.30, 1340


def lage_aroll(take, z):
    ex, ey, _ = AUGEN[take.split("_")[1]]
    if z == "split":
        eye = 960 + (ey * 1920 - 960) * SPLIT_Z
        return SPLIT_Z, 0.0, eye - SPLIT_AUGE
    eye = 960 + (ey * 1920 - 960) * z
    tilt = max(-960 * (z - 1), min(960 * (z - 1), eye - 640))
    x = 540 + (ex * 1080 - 540) * z
    pan = max(-540 * (z - 1), min(540 * (z - 1), -(x - 540) * 0.5))
    return z, pan, tilt


def lage_screen(m, fx, fy, wfrac, voll):
    """Pan/Tilt/Zoom/CropBottom für ein Bild im Panel oben (0..960) oder im ganzen Bild. Gemessen in Resolve 21.1:
    Pan wirkt 1:1 in Timeline-Pixeln bei Bildern, die die Breite füllen; Tilt wirkt mit dem Faktor (eingepasste Höhe / 1920);
    Crop zählt in eingepassten Pixeln vor dem Zoom."""
    sw, sh = m["w"], m["h"]
    s0 = min(W / sw, H / sh)
    fw, fh = sw * s0, sh * s0
    ph, pc = (1920, 960) if voll else (960, 480)
    zmin = max(W / fw, ph / fh)
    z = max(zmin, 1.0 / wfrac)
    k = s0 * z
    dx = -(fx * sw - sw / 2) * k
    lim = sw * k / 2 - 540
    dx = max(-lim, min(lim, dx))
    dy = 960 + (fy * sh - sh / 2) * k - pc          # Bild nach oben schieben
    lo, hi = (960 - sh * k / 2, sh * k / 2) if not voll else (-(sh * k / 2 - 960), sh * k / 2 - 960)
    dy = max(lo, min(hi, dy))
    crop = 0.0
    if not voll:
        unten = 960 - dy + sh * k / 2
        crop = max(0.0, (unten - 960) / z)
    return dict(ZoomX=z, ZoomY=z, Pan=dx * (W / fw), Tilt=dy / (fh / 1920), CropBottom=crop)


def main():
    args = sys.argv[1:]
    still, nur_still = None, False
    if args and args[0] == "--nur-still":           # nur Standbilder aus den vorhandenen Timelines, nichts bauen
        nur_still, args = True, ["--still"] + args[1:]
    if args and args[0] == "--still":
        still, args = os.path.abspath(args[1]), args[2:]   # absolut: Resolve speichert relativ zu seinem eigenen Ordner
    r = resolve(); pm = r.GetProjectManager()
    p = pm.GetCurrentProject()
    if not p or p.GetName() != plan.PROJEKT:
        pm.SaveProject()
        if not pm.LoadProject(plan.PROJEKT):
            pm.CreateProject(plan.PROJEKT)
        p = pm.GetCurrentProject()
        for k, v in dict(timelineResolutionWidth="1080", timelineResolutionHeight="1920", timelineFrameRate="29.97").items():
            p.SetSetting(k, v)
    assert p.GetName() == plan.PROJEKT
    p.RefreshLUTList()
    mp = p.GetMediaPool(); root = mp.GetRootFolder()
    ordner = {f.GetName(): f for f in root.GetSubFolderList()}

    def rein(name, pfade):
        f = ordner.get(name) or mp.AddSubFolder(root, name)
        ordner[name] = f
        mp.SetCurrentFolder(f)
        da = {(c.GetClipProperty("File Path") or "").lower() for c in f.GetClipList()}
        neu = [str(x) for x in pfade if str(x).lower() not in da and os.path.exists(x)]
        if neu:
            mp.ImportMedia(neu)

    for ad in args:
        S = json.load(open(HIER / "schnitt" / f"{ad}.json", encoding="utf-8"))
        if nur_still:
            tl = next(x for x in (p.GetTimelineByIndex(i) for i in range(1, p.GetTimelineCount() + 1)) if x and x.GetName() == ad)
            p.SetCurrentTimeline(tl)
            standbilder(r, p, tl, S, ad, os.path.join(still, ad[:3]))
            continue
        take = S["take"]
        rein("01 A-Roll", [os.path.join(plan.AROLL, take + ".MOV")])
        rein("02 Screens", sorted({plan.MAT[e["mat"]]["pfad"] for e in S["ereignisse"] if e.get("mat")}))
        rein("03 Musik", [plan.MUSIK])
        rein("04 Grafik-Träger", [GRAFIK / "Traeger_grau.mp4"])
        clips = {}
        for f in root.GetSubFolderList():
            for c in f.GetClipList():
                clips[(c.GetClipProperty("File Path") or "").lower()] = c
        clip = lambda pfad: clips[str(pfad).lower()]
        mp.SetCurrentFolder(root)
        alt = [x for x in (p.GetTimelineByIndex(i) for i in range(1, p.GetTimelineCount() + 1)) if x and (x.GetName() == ad or x.GetName().startswith(ad + " - AC Captions"))]
        if alt:
            mp.DeleteTimelines(alt)
        tl = mp.CreateEmptyTimeline(ad)
        p.SetCurrentTimeline(tl)
        T0 = tl.GetStartFrame()
        tl.AddTrack("video"); tl.AddTrack("video")
        for i, n in enumerate(("A-Roll", "Screens", "Karten und Wörter"), 1):
            tl.SetTrackName("video", i, n)

        # ---------- V1 A-Roll + A1 Stimme ----------
        a = clip(os.path.join(plan.AROLL, take + ".MOV"))
        stuecke = []
        for L in S["lagen"]:
            t = next(x for x in reversed(S["teile"]) if x["t0"] <= L["f0"])
            stuecke.append((t["q0"] + L["f0"] - t["t0"], L["f1"] - L["f0"], L["f0"], L["lage"]))
        items = mp.AppendToTimeline([dict(mediaPoolItem=a, startFrame=q, endFrame=q + n, trackIndex=1, recordFrame=T0 + f, mediaType=1)
                                     for q, n, f, _ in stuecke]) or []
        ok_lut = 0
        for it, (q, n, f, lage) in zip(items, stuecke):
            z, pan, tilt = lage_aroll(take, lage)
            for k, v in dict(ZoomX=z, ZoomY=z, Pan=pan, Tilt=tilt).items():
                it.SetProperty(k, float(v))
            try:
                ok_lut += bool(it.SetLUT(1, plan.LUT))
            except Exception:
                pass
        ton = mp.AppendToTimeline([dict(mediaPoolItem=a, startFrame=t["q0"], endFrame=t["q1"], trackIndex=1, recordFrame=T0 + t["t0"], mediaType=2)
                                   for t in S["teile"]]) or []
        for it in ton:
            it.SetProperty("AudioVolume", plan.STIMME_DB)
        print(f"{ad}: A-Roll {len([x for x in items if x])}/{len(stuecke)} Clips, LUT {ok_lut}, Ton {len(ton)}")

        # ---------- V2 Screens ----------
        n_sc = 0
        for e in S["ereignisse"]:
            if not e.get("mat"):
                continue
            m = plan.MAT[e["mat"]]
            stuecke_q, fx, fy, wf = m["teile"][e["teil"]]
            c = clip(m["pfad"])
            voll = e["art"] == "voll" or m.get("voll")
            props = lage_screen(m, fx, fy, wf, voll)
            pos, bleibt = e["f0"], e["f1"] - e["f0"]
            infos = []
            for j, (ab, lang) in enumerate(stuecke_q):
                if bleibt <= 0:
                    break
                n = bleibt if j == len(stuecke_q) - 1 else min(bleibt, int(round(lang * FPS)))
                if m["fps"]:
                    s0 = int(round(ab * m["fps"]))
                    q = max(1, math.ceil(n / FPS * m["fps"] - 1e-6))
                    q = min(q, int(float(c.GetClipProperty("Frames") or 10 ** 7)) - s0)
                    infos.append(dict(mediaPoolItem=c, startFrame=s0, endFrame=s0 + q, trackIndex=2, recordFrame=T0 + pos, mediaType=1))
                else:
                    infos.append(dict(mediaPoolItem=c, startFrame=0, endFrame=n, trackIndex=2, recordFrame=T0 + pos, mediaType=1))
                pos += n; bleibt -= n
            for it in mp.AppendToTimeline(infos) or []:
                if not it:
                    continue
                n_sc += 1
                for k, v in props.items():
                    it.SetProperty(k, float(v))
            tl.AddMarker(e["f0"], "Blue", e["mat"] + " " + e["teil"], e["text"], max(1, e["f1"] - e["f0"]))

        # ---------- V3 Karten und Wörter (Fusion-Text, in Resolve frei änderbar) ----------
        grau = clip(GRAFIK / "Traeger_grau.mp4")       # Video, kein PNG: PNG-Clips ließen sich nicht kürzer als 5 s legen
        n_tx = 0
        for e in S["ereignisse"]:
            if e["art"] not in ("karte", "wort") and not e.get("cta_wort"):
                continue
            trg, f0, f1 = grau, e["f0"], e["f1"]          # Wort und CTA: Fusion legt sie auf eine durchsichtige Fläche
            it = (mp.AppendToTimeline([dict(mediaPoolItem=trg, startFrame=0, endFrame=f1 - f0, trackIndex=3, recordFrame=T0 + f0, mediaType=1)]) or [None])[0]
            if not it:
                print("  Träger fehlt bei", e["text"]); continue
            n = f1 - f0
            comp = it.AddFusionComp()
            mi, mo = comp.FindToolByID("MediaIn"), comp.FindToolByID("MediaOut")
            unten = mi if e["art"] == "karte" else flaeche(comp, (0, 0, 0, 0))
            if e["art"] == "karte":
                zeilen = karten_zeilen([S["woerter"][i] for i in e["woerter"]])
                n_z = len(zeilen)
                for k, (txt, ts) in enumerate(zeilen):
                    rel = max(0, int(round((ts - f0 / FPS) * FPS)))
                    y = 0.5 + (n_z - 1) * 0.04 - k * 0.08
                    unten = text_tool(comp, unten, txt, 0.084, (0.114, 0.114, 0.122), y, rel, n, 9, f"Zeile{k + 1}")
                tl.AddMarker(f0, "Purple", "Karte", e["text"], max(1, n))
            elif e.get("cta_wort"):
                unten = pille(comp, unten, 0.548, n)
                unten = text_tool(comp, unten, e["cta_wort"], 0.080, (0.0, 0.384, 0.961), 0.548, 0, n + 30, 7, "CTA")
                tl.AddMarker(f0, "Yellow", "CTA", e["cta_wort"], max(1, n))
            else:
                unten = text_tool(comp, unten, e["text"], 0.115, (1.0, 1.0, 1.0), 0.30, 0, n, 7, "GrossesWort", schatten=True)
                tl.AddMarker(f0, "Yellow", "Wort", e["text"], max(1, n))
            mo.ConnectInput("Input", unten)
            n_tx += 1
        for pr in S.get("pruefen", []):
            # Quellzeit -> Timeline
            t = next((x for x in S["teile"] if x["q0"] <= pr["q"] * FPS < x["q1"]), None)
            if t:
                tl.AddMarker(t["t0"] + int(pr["q"] * FPS) - t["q0"], "Red", "Prüfen", "Versprecher im Wort: " + pr["w"], 1)

        # ---------- A2 Musik ----------
        while tl.GetTrackCount("audio") < 2:
            tl.AddTrack("audio", "stereo")
        mu = clip(plan.MUSIK)
        lang = int(float(mu.GetClipProperty("Frames") or 0)) or int(70 * FPS)
        infos, pos = [], 0
        while pos < S["ende"]:
            n = min(lang, S["ende"] - pos)
            infos.append(dict(mediaPoolItem=mu, startFrame=0, endFrame=n, trackIndex=2, recordFrame=T0 + pos, mediaType=2))
            pos += n
        for it in mp.AppendToTimeline(infos) or []:
            it.SetProperty("AudioVolume", plan.MUSIK_DB)
        tl.SetTrackName("audio", 1, "Stimme"); tl.SetTrackName("audio", 2, "Musik")
        print(f"   Screens {n_sc}, Text {n_tx}, Ende {tl.GetEndFrame() - T0} (Soll {S['ende']})")
        pm.SaveProject()
        if still:
            standbilder(r, p, tl, S, ad, os.path.join(still, ad[:3]))


def standbilder(r, p, tl, S, ad, ordner):
    os.makedirs(ordner, exist_ok=True)
    r.OpenPage("edit")
    T0 = tl.GetStartFrame()
    for e in S["ereignisse"] + [dict(f0=L["f0"], f1=L["f1"]) for L in S["lagen"][:6]]:
        b = (e["f0"] + e["f1"]) // 2
        ziel = tc(T0 + b)
        for _ in range(30):
            tl.SetCurrentTimecode(ziel)
            if tl.GetCurrentTimecode() == ziel:
                break
            time.sleep(0.2)
        ziel_datei = os.path.join(ordner, f"{ad[:3]}_{b:05d}.png")
        if os.path.exists(ziel_datei):
            continue
        time.sleep(3.5)
        for _ in range(3):                    # Resolve meldet Fehler nicht immer: nachsehen und notfalls wiederholen
            p.ExportCurrentFrameAsStill(ziel_datei)
            if os.path.exists(ziel_datei):
                break
            time.sleep(3.0)

def tc(frame):
    n = 30
    return f"{frame // (3600 * n):02d}:{frame // (60 * n) % 60:02d}:{frame // n % 60:02d}:{frame % n:02d}"


def karten_zeilen(ws, max_z=20):
    zeilen, cur = [], []
    for w in ws:
        t = w["w"]
        if cur and len(" ".join(x["w"] for x in cur + [w])) > max_z:
            zeilen.append(cur); cur = []
        cur.append(w)
    if cur:
        zeilen.append(cur)
    return [(" ".join(x["w"] for x in z), z[0]["s"]) for z in zeilen]


def flaeche(comp, rgba):
    bg = comp.AddTool("Background")
    bg.SetInput("UseFrameFormatSettings", 0)
    bg.SetInput("Width", 1080); bg.SetInput("Height", 1920)
    for k, v in zip(("TopLeftRed", "TopLeftGreen", "TopLeftBlue", "TopLeftAlpha"), rgba):
        bg.SetInput(k, float(v))
    return bg


def pille(comp, unten, y, dauer):
    """Hellgraue Fläche mit runden Ecken hinter der CTA-Zeile, damit sie ruhig auf der Seite steht."""
    p = flaeche(comp, (0.961, 0.961, 0.969, 1.0))
    m = comp.AddTool("RectangleMask")
    m.SetInput("Center", {1: 0.5, 2: y})   # y von unten
    m.SetInput("Width", 0.96); m.SetInput("Height", 0.095); m.SetInput("CornerRadius", 0.6)
    p.ConnectInput("EffectMask", m)
    mg = comp.AddTool("Merge")
    mg.ConnectInput("Background", unten); mg.ConnectInput("Foreground", p)
    mg.Blend.SetExpression(f"max(0, min(1, time/6))")
    return mg


def text_tool(comp, unten, txt, size, rgb, y, start, dauer, ein, name, schatten=False):
    tx = comp.AddTool("TextPlus")
    tx.SetAttrs({"TOOLS_Name": name})
    tx.SetInput("StyledText", txt)
    tx.SetInput("Font", "Inter")
    tx.SetInput("Style", "Bold")
    tx.SetInput("Size", size)
    tx.SetInput("CharacterSpacing", 0.98)
    tx.SetInput("Red1", rgb[0]); tx.SetInput("Green1", rgb[1]); tx.SetInput("Blue1", rgb[2])
    if schatten:
        try:
            tx.SetInput("Enabled3", 1); tx.SetInput("Red3", 0.0); tx.SetInput("Green3", 0.0); tx.SetInput("Blue3", 0.0)
            tx.SetInput("Alpha3", 0.55); tx.SetInput("Softness3", 12.0); tx.SetInput("Offset3", {1: 0.0, 2: -0.004, 3: 0.0})
        except Exception:
            pass
    u = f"max(0, min(1, (time-{start})/{ein}))"
    e = f"(1-(1-{u})^3)"
    tx.Center.SetExpression(f"Point(0.5, {y:.4f} - 0.025*(1-{e}))")
    mg = comp.AddTool("Merge")
    mg.ConnectInput("Background", unten)
    mg.ConnectInput("Foreground", tx)
    raus = f"max(0, min(1, ({dauer}-time)/6))"
    mg.Blend.SetExpression(f"{e}*{raus}")
    return mg


if __name__ == "__main__":
    main()
