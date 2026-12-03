# -*- coding: utf-8 -*-
"""Gegradete Sprecher-Platte einer Ad: die GANZE A-Roll von „<Ad> v26“ als eine Datei, Bild n der Platte = Timeline-Bild n (02.12.2026).
Weg wie platten30.py: Hilfs-Timeline „<Ad> Platte v30 (Hilfe)“ (Bin „00 Aktuelle Ads/v30 Hilfe (Platten)“), je V1-Stück derselbe Quellbereich an
derselben Stelle, Vollbild (ZoomX/ZoomY 1,06, kein Pan/Tilt), RotationAngle und Distortion vom V1-Stück, Grade per CopyGrades. Die Ad-Timeline
wird nur gelesen. Danach Gesichtslage an 5 Bildern (Apple Vision `v30_gesicht`, Kopf-Oberkante aus der Freisteller-Maske).
   python v30_platte.py <Ad> [<Ad> …]         rendert -> Grafik/v30/<Ad>/platte_<Ad>.mov (ProRes 422 HQ, 1080×1920, kein Ton) + platte_info.json
   python v30_platte.py <Ad> info             nur die Messung/platte_info.json neu (Platte muss da sein, braucht Resolve nur zum Lesen von V1)
Hat V1 eine Lücke, wird sie gefüllt, indem das Stück DAVOR weiterläuft (gleiche Quelle, gleicher Grade); steht dann in platte_info.json unter `luecken`."""
import os, sys, json, subprocess, tempfile, shutil
import numpy as np
import v30_basis as G, v30_resolve as R
ZOOM = 1.06


def lies_v1(S, ad):
    tl = S.tls()[f"{ad} v26"]; T = tl.GetStartFrame(); N = tl.GetEndFrame() - T
    v1 = [i for i in sorted(tl.GetItemListInTrack("video", 1) or [], key=lambda i: i.GetStart()) if i.GetClipEnabled()]
    assert v1, f"{ad} v26: V1 ist leer"
    st = []
    for c in v1:
        pr = c.GetProperty() or {}; m = c.GetMediaPoolItem()
        st.append(dict(ab=c.GetStart() - T, bis=c.GetEnd() - T, quelle_ab=c.GetSourceStartFrame(), datei=m.GetClipProperty("File Path"), item=c,
                       drehung=float(pr.get("RotationAngle", 0)), distortion=float(pr.get("Distortion", 0)),
                       lage_v26=dict(zoom=round(float(pr.get("ZoomX", 1)), 4), pan=round(float(pr.get("Pan", 0)), 2), tilt=round(float(pr.get("Tilt", 0)), 2))))
    return tl, N, st


def decke(N, st):
    """Stücke so strecken, dass 0..N lückenlos gedeckt ist. Liefert (Stücke, Liste der gefüllten Lücken)."""
    luecken = []; out = [dict(s) for s in st]
    if out[0]["ab"] > 0:                                   # Lücke am Anfang: erstes Stück früher beginnen lassen
        g = out[0]["ab"]; assert out[0]["quelle_ab"] >= g, "Lücke am Anfang, Quelle reicht nicht zurück"
        luecken.append([0, g, "erstes Stück beginnt früher"]); out[0]["quelle_ab"] -= g; out[0]["ab"] = 0
    for a, b in zip(out, out[1:] + [None]):
        ende = b["ab"] if b else N
        if a["bis"] < ende: luecken.append([a["bis"], ende, "Stück davor läuft weiter"]); a["bis"] = ende
        assert a["bis"] == ende, f"V1 überlappt bei {ende}"
    return out, luecken


def rendere(S, ad):
    P = G.Projekt(ad); os.makedirs(os.path.dirname(P.platte), exist_ok=True)
    tl_ad, N, roh = lies_v1(S, ad); st, luecken = decke(N, roh)
    name = f"{ad} Platte v30 (Hilfe)"; tls = S.tls(); mp, p = S.mp, S.p
    if name in tls: assert mp.DeleteTimelines([tls[name]]), "alte Hilfs-Timeline ließ sich nicht löschen"       # nur die eigene Hilfs-Timeline
    mp.SetCurrentFolder(S.ordner("00 Aktuelle Ads", "v30 Hilfe (Platten)"))
    tl = mp.CreateEmptyTimeline(name)
    if not tl: raise R.ResolveWeg("CreateEmptyTimeline lieferte nichts")
    tl.SetSetting("useCustomSettings", "1"); tl.SetSetting("timelineResolutionWidth", "1080"); tl.SetSetting("timelineResolutionHeight", "1920")
    assert p.SetCurrentTimeline(tl); T0 = tl.GetStartFrame()
    for s in st:
        c = s["item"]; n = s["bis"] - s["ab"]
        neu = mp.AppendToTimeline([dict(mediaPoolItem=c.GetMediaPoolItem(), startFrame=s["quelle_ab"], endFrame=s["quelle_ab"] + n, trackIndex=1, recordFrame=T0 + s["ab"], mediaType=1)])
        if not neu or not neu[0]: raise R.ResolveWeg(f"AppendToTimeline lieferte nichts bei {s['ab']}")
        it = neu[0]
        assert it.GetStart() - T0 == s["ab"] and it.GetEnd() - T0 == s["bis"], f"{ad}: Stück liegt falsch: {it.GetStart() - T0}–{it.GetEnd() - T0} statt {s['ab']}–{s['bis']}"
        assert it.GetSourceStartFrame() == s["quelle_ab"], f"{ad}: Quellanfang {it.GetSourceStartFrame()} statt {s['quelle_ab']}"
        it.SetProperty("RotationAngle", s["drehung"]); it.SetProperty("Distortion", s["distortion"])
        it.SetProperty("ZoomX", ZOOM); it.SetProperty("ZoomY", ZOOM)
        assert c.CopyGrades([it]), f"{ad}: Grade nicht kopiert bei {s['ab']}"
    assert tl.GetEndFrame() - T0 == N, f"Hilfs-Timeline {tl.GetEndFrame() - T0} Bilder statt {N}"
    S.pm.SaveProject()
    if os.path.exists(P.platte): G.loesche_eigene(P.platte)
    status = S.rendere(tl, os.path.dirname(P.platte), f"platte_{ad}", "mov", "ProRes422HQ")
    return dict(status=status, N=N, stuecke=[{k: v for k, v in s.items() if k != "item"} for s in roh], luecken=luecken)


def bild(pfad, n, ziel):
    """Bild n einer Datei als PNG (ProRes ist bildgenau spulbar)."""
    subprocess.run([G.FF, "-v", "error", "-y", "-ss", f"{max(0, (n - 0.5)) / G.FPS:.5f}", "-i", pfad, "-frames:v", "1", ziel], check=True)


def messe(ad, N):
    """Gesichtslage an 5 Bildern: Gesichts-Rechteck (Apple Vision) und Kopf-Oberkante/Kopfbreite aus der Personenmaske des Freistellers."""
    P = G.Projekt(ad); tmp = tempfile.mkdtemp(prefix="v30_platte_"); b, m = os.path.join(tmp, "bild"), os.path.join(tmp, "maske"); os.makedirs(b); os.makedirs(m)
    bilder = [int(N * f) for f in (0.1, 0.3, 0.5, 0.7, 0.9)]; out = []
    try:
        for n in bilder: bild(P.platte, n, os.path.join(b, f"{n:06d}.png"))
        subprocess.run([G.FREISTELLER, b, m], capture_output=True)
        ges = subprocess.run([os.path.join(G.ARB, "v30_gesicht")] + [os.path.join(b, f"{n:06d}.png") for n in bilder], capture_output=True, text=True).stdout.strip().split("\n")
        import cv2
        for n, z in zip(bilder, ges):
            t = z.split("\t"); e = dict(bild=n)
            if len(t) == 5:
                x, y, w, h = map(int, t[1:]); e.update(gesicht_x=x + w // 2, gesicht_y=y + h // 2, gesicht_b=w, gesicht_h=h)
            mk = cv2.imread(os.path.join(m, f"{n:06d}.png"), cv2.IMREAD_GRAYSCALE)
            if mk is not None and "gesicht_x" in e:
                sp = mk[:, max(0, e["gesicht_x"] - 40):e["gesicht_x"] + 40] > 128; zeilen = np.where(sp.any(1))[0]
                if len(zeilen):
                    e["kopf_oben"] = int(zeilen[0])
                    reihe = np.where(mk[e["gesicht_y"]] > 128)[0]                      # Kopfbreite auf Höhe der Gesichtsmitte (zusammenhängend um die Mitte)
                    if len(reihe):
                        l = r = e["gesicht_x"]
                        while l > 0 and mk[e["gesicht_y"], l - 1] > 128: l -= 1
                        while r < G.W - 1 and mk[e["gesicht_y"], r + 1] > 128: r += 1
                        e["kopf_links"], e["kopf_rechts"] = int(l), int(r)
            out.append(e)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    med = lambda k: (int(np.median([e[k] for e in out if k in e])) if any(k in e for e in out) else None)
    return dict(gesicht_mitte=[med("gesicht_x"), med("gesicht_y")], gesicht_groesse=[med("gesicht_b"), med("gesicht_h")], kopf_oben=med("kopf_oben"),
                kopf_breite=[med("kopf_links"), med("kopf_rechts")], messbilder=out)


def info(ad, erg):
    P = G.Projekt(ad); n = G.bildzahl(P.platte); vi = G.video_info(P.platte) or {}
    d = dict(ad=ad, datei=P.platte, bilder=n, soll=erg["N"], stimmt=(n == erg["N"]), fps="30000/1001", format=f"{vi.get('codec')} {vi.get('pix_fmt')} {vi.get('w')}x{vi.get('h')}",
             hinweis="Bild n der Platte = Timeline-Bild n von „%s v26“. Vollbild Zoom 1,06 mit Drehung/Distortion/Grade von V1; die Lage (Zoom/Pan/Tilt) der v26 ist NICHT eingerechnet (steht je Stück unter lage_v26)." % ad,
             quelle=os.path.basename(erg["stuecke"][0]["datei"]), stuecke=erg["stuecke"], luecken=erg["luecken"], wortzeiten=G.WORT_DATEI[ad], woerter=len(G.woerter(ad)))
    d.update(messe(ad, n))
    json.dump(d, open(P.platte_info, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(f"{ad}: {erg.get('status', 'Info')} | Bilder {n} (Soll {erg['N']}) {'OK' if n == erg['N'] else 'FALSCH'} | {len(erg['stuecke'])} Stück(e) aus {d['quelle']} | Lücken {erg['luecken'] or 'keine'} | "
          f"Gesichtsmitte {d['gesicht_mitte']} Kopf oben {d['kopf_oben']} Kopfbreite {d['kopf_breite']} | {os.path.getsize(P.platte) / 1e9:.2f} GB", flush=True)
    return d


if __name__ == "__main__":
    frei, opt = G.argumente()
    nur_info = "info" in frei; ads = [a for a in frei if a != "info"]
    for ad in ads:
        if nur_info:
            def lies(S, ad=ad):
                tl, N, roh = lies_v1(S, ad); st, lu = decke(N, roh)
                return dict(N=N, stuecke=[{k: v for k, v in s.items() if k != "item"} for s in roh], luecken=lu)
            erg = R.laufe(lies, f"{ad} Platte lesen")
        else:
            erg = R.laufe(lambda S, ad=ad: rendere(S, ad), f"{ad} Platte rendern")
        info(ad, erg)
