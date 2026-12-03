# -*- coding: utf-8 -*-
"""Timeline „<Ad> v30“ bauen: Duplikat von „<Ad> v26“ im Bin „00 Aktuelle Ads“, eingesetzt nach plan.json (02.12.2026).
   python v30_setze.py <Ad> [--projekt <Name>] [--name "<Timeline-Name>"]     bauen (prüft erst den Plan; bei Fehlern passiert in Resolve nichts)
   python v30_setze.py <Ad> pruefe [--projekt <Name>]                          nur den Plan prüfen (ohne Resolve)
   python v30_setze.py <Ad> sperre "<Grund>" [--projekt <Name>]                legt GESPERRT.txt an: ab dann wird nichts mehr neu gebaut
Spuren im Duplikat (von unten): V1 „A-Roll“ bleibt an · alte Spuren V2 … (B-Roll, Belege, AC Captions, abgelegt) AUS (Spur aus und Clips aus, nichts gelöscht)
   · „v30 Stil“ (deckende Renders) · „v30 B-Roll (ungegradet)“ (Originalclips ohne Grade, Lage über Zoom/Pan/Tilt, stabilisiert)
   · „v30 Oben (Alpha)“ (ProRes 4444) · „v30 Untertitel“ · Ton: A1 Stimme und A2 Musik bleiben, „Klicks“ aus, neu „v30 Geräusche (ElevenLabs)“.
Wiederholbar: Gibt es die Timeline schon UND hat dieses Werkzeug sie gebaut (stand.json), wird sie gelöscht und neu gebaut. Mit GESPERRT.txt nie.
Schema von plan.json: siehe Ads v30/_gemeinsam/WERKZEUG.md. Alle Zeiten in Timeline-Bildern, `bis` ausschließend."""
import os, sys, json, re, time
import v30_basis as G, v30_resolve as R
SPUREN = ["v30 Stil", "v30 B-Roll (ungegradet)", "v30 Oben (Alpha)", "v30 Untertitel"]
TON = "v30 Geräusche (ElevenLabs)"
BIN_AKT = "00 Aktuelle Ads"


# ---------------------------------------------------------------------------------------------------------------- Plan prüfen (ohne Resolve)
def pruefe(P, plan):
    """Liefert (Fehler, Hinweise, aufbereiteter Plan). Fehler = es wird nicht gebaut."""
    N = P.laenge(); F, Hw = [], []; stand = P.stand(); gemerkt = stand.get("importiert", {})
    def liste(feld, pflicht):
        out = []
        for i, c in enumerate(plan.get(feld) or []):
            fehlt = [k for k in pflicht if k not in c]
            if fehlt: F.append(f"{feld}[{i}]: Feld fehlt: {', '.join(fehlt)}"); continue
            if not (isinstance(c["ab"], int) and isinstance(c["bis"], int) and 0 <= c["ab"] < c["bis"] <= N):
                F.append(f"{feld}[{i}] {c.get('datei')}: ab/bis {c['ab']}–{c['bis']} müssen ganze Bilder in 0–{N} sein"); continue
            out.append(dict(c))
        out.sort(key=lambda c: c["ab"])
        for a, b in zip(out, out[1:]):
            if b["ab"] < a["bis"]: F.append(f"{feld}: Überlappung in der Spur: {a['ab']}–{a['bis']} und {b['ab']}–{b['bis']}")
        return out
    def neu_gerendert(pf):
        g = gemerkt.get(pf)
        if g and os.path.exists(pf) and (os.path.getsize(pf) != g[0] or abs(os.path.getmtime(pf) - g[1]) > 2):
            F.append(f"{os.path.basename(pf)}: wurde nach dem Einsetzen NEU gerendert. Resolve zeigt unter dem alten Namen weiter die alte Fassung -> unter neuem Namen speichern (z. B. _b) und plan.json anpassen")
    stil, broll, oben = liste("stil", ("datei", "ab", "bis")), liste("broll", ("datei", "quelle_ab_s", "ab", "bis")), liste("oben", ("datei", "ab", "bis"))
    for feld, cs in (("stil", stil), ("oben", oben)):
        for c in cs:
            c["pfad"] = P.pfad(c["datei"]); c.setdefault("ab_datei", 0)
            if not os.path.exists(c["pfad"]): F.append(f"{feld} {c['ab']}: Datei fehlt: {c['pfad']}"); continue
            n = G.bildzahl(c["pfad"])
            if n < c["ab_datei"] + c["bis"] - c["ab"]: F.append(f"{feld} {c['ab']}–{c['bis']}: {c['datei']} hat {n} Bilder, gebraucht {c['ab_datei'] + c['bis'] - c['ab']}")
            vi = G.video_info(c["pfad"]) or {}
            if (vi.get("w"), vi.get("h")) != (G.W, G.H): F.append(f"{feld} {c['ab']}: {c['datei']} ist {vi.get('w')}×{vi.get('h')}, nicht 1080×1920")
            if abs((vi.get("fps") or 0) - G.FPS) > 0.01: F.append(f"{feld} {c['ab']}: {c['datei']} hat {vi.get('fps')} B/s statt 29,97")
            if feld == "oben" and "a" not in (vi.get("pix_fmt") or "").replace("yuv", ""): Hw.append(f"oben {c['ab']}: {c['datei']} hat kein Alpha ({vi.get('pix_fmt')}): deckt alles darunter zu")
            if feld == "stil" and n > c["ab_datei"] + c["bis"] - c["ab"]: Hw.append(f"stil {c['ab']}: {c['datei']} hat {n} Bilder, benutzt werden {c['bis'] - c['ab']} ab Bild {c['ab_datei']}")
            neu_gerendert(c["pfad"])
    for c in broll:
        c["pfad"] = c["datei"]; c.setdefault("mitte_x", 0.5); c.setdefault("zoom", 1.0); c.setdefault("tilt_px", 0); c.setdefault("stabil", True)
        if not os.path.isabs(c["pfad"]): F.append(f"broll {c['ab']}: datei muss ein absoluter Pfad zum Original sein: {c['datei']}"); continue
        if not os.path.exists(c["pfad"]): F.append(f"broll {c['ab']}: Datei fehlt: {c['pfad']}"); continue
        vi = G.video_info(c["pfad"])
        if not vi: F.append(f"broll {c['ab']}: nicht lesbar: {c['pfad']}"); continue
        c["quelle"] = vi; brauch = c["quelle_ab_s"] + (c["bis"] - c["ab"]) / G.FPS
        if c["quelle_ab_s"] < 0 or brauch > vi["dauer"] - 1 / vi["fps"]: F.append(f"broll {c['ab']}–{c['bis']}: {os.path.basename(c['pfad'])} ist {vi['dauer']:.2f} s lang, gebraucht bis {brauch:.2f} s")
        if not (0 <= c["mitte_x"] <= 1): F.append(f"broll {c['ab']}: mitte_x {c['mitte_x']} muss zwischen 0 und 1 liegen")
        if not (1.0 <= c["zoom"] <= 4): F.append(f"broll {c['ab']}: zoom {c['zoom']} muss zwischen 1.0 und 4 liegen (1.0 = Bildhöhe füllt 1920)")
        if abs(vi["fps"] - G.FPS) > 0.01: Hw.append(f"broll {c['ab']}: {os.path.basename(c['pfad'])} hat {vi['fps']:.2f} B/s (Timeline 29,97): Länge wird nach dem Legen geprüft")
        w, h = (vi["h"], vi["w"]) if abs(vi["drehung"]) in (90, 270) else (vi["w"], vi["h"])
        c["lage"] = G.broll_lage(w, h, c["mitte_x"], c["zoom"], c["tilt_px"])
        if abs(c["lage"]["mitte_x_wirksam"] - c["mitte_x"]) > 0.005: Hw.append(f"broll {c['ab']}: mitte_x {c['mitte_x']} auf {c['lage']['mitte_x_wirksam']} begrenzt (sonst schwarzer Rand)")
        if abs(c["lage"]["tilt_px_wirksam"] - c["tilt_px"]) > 0.5: Hw.append(f"broll {c['ab']}: tilt_px {c['tilt_px']} auf {c['lage']['tilt_px_wirksam']} begrenzt (bei zoom {c['zoom']} ist nicht mehr Spielraum)")
    # Deckung: Stil und B-Roll zusammen müssen 0..N lückenlos decken (B-Roll liegt über Stil, darf überlappen)
    pos = 0
    for a, b in sorted((c["ab"], c["bis"]) for c in stil + broll):
        if a > pos: F.append(f"Lücke {pos}–{a} ({(a - pos)} Bilder): weder Stil noch B-Roll (dort käme die alte A-Roll-Lage von v26 durch)")
        pos = max(pos, b)
    if pos < N: F.append(f"Lücke {pos}–{N} am Ende: weder Stil noch B-Roll")
    # Untertitel und Geräusche: aus stand.json (v30_untertitel.py / v30_sfx.py) oder ausdrücklich in plan.json
    ut = plan.get("untertitel_datei") or stand.get("untertitel_datei"); sf = plan.get("sfx_datei") or stand.get("sfx_datei")
    if plan.get("untertitel") and not ut: F.append("plan.json hat Untertitel-Bereiche, aber es gibt keine Untertitel-Datei: erst v30_untertitel.py")
    if plan.get("sfx") and not sf: F.append("plan.json hat Geräusche, aber es gibt keine Geräusch-Datei: erst v30_sfx.py")
    # Passt die Datei noch zum Plan? (Bereiche/Ereignisse, aus denen sie gerechnet wurde, stehen in stand.json)
    ut_plan = [dict(ab=b["ab"], bis=b["bis"], art=b.get("art", "hell"), y=b.get("y", 1040)) for b in sorted(plan.get("untertitel") or [], key=lambda b: b["ab"])]
    sf_plan = sorted([[e.get("bild"), e.get("art"), e.get("pegel")] for e in plan.get("sfx") or []], key=lambda e: (e[0], str(e[1])))
    if ut:
        ut = P.pfad(ut)
        if not os.path.exists(ut): F.append(f"Untertitel-Datei fehlt: {ut}")
        elif G.bildzahl(ut) < N: F.append(f"Untertitel-Datei hat {G.bildzahl(ut)} Bilder, Ad hat {N}")
        elif not plan.get("untertitel_datei") and stand.get("untertitel_plan") != ut_plan: F.append("Untertitel-Bereiche in plan.json wurden seit dem letzten v30_untertitel.py geändert: v30_untertitel.py neu laufen lassen")
    else: Hw.append("keine Untertitel (plan.json ohne `untertitel`)")
    if sf:
        sf = P.pfad(sf)
        if not os.path.exists(sf): F.append(f"Geräusch-Datei fehlt: {sf}")
        elif not plan.get("sfx_datei") and sorted(stand.get("sfx_plan") or [], key=lambda e: (e[0], str(e[1]))) != sf_plan: F.append("Geräusche in plan.json wurden seit dem letzten v30_sfx.py geändert: v30_sfx.py neu laufen lassen")
    else: Hw.append("keine Geräusche (plan.json ohne `sfx`)")
    return F, Hw, dict(N=N, stil=stil, broll=broll, oben=oben, untertitel=ut, sfx=sf)


# ---------------------------------------------------------------------------------------------------------------- Bauen (Resolve)
def _lege(S, tl, T0, m, q0, n, spur, ab, art=1):
    """Ein Clip auf die Spur; prüft, dass er wirklich dort liegt (AppendToTimeline liefert auf belegter Stelle ein Objekt, legt aber nichts)."""
    neu = S.mp.AppendToTimeline([dict(mediaPoolItem=m, startFrame=q0, endFrame=q0 + n, trackIndex=spur, recordFrame=T0 + ab, mediaType=art)])
    if not neu or not neu[0]: raise R.ResolveWeg(f"AppendToTimeline lieferte nichts (Spur {spur}, Bild {ab})")
    it = neu[0]; a, e = it.GetStart() - T0, it.GetEnd() - T0
    liegt = any(x.GetStart() - T0 == a and x.GetEnd() - T0 == e for x in tl.GetItemListInTrack("video" if art == 1 else "audio", spur) or [])
    return it, a, e, liegt


def baue(S, P, D, name):
    mp, p, pm = S.mp, S.p, S.pm; tls = S.tls(); stand = P.stand(); eigene = stand.get("timelines", [])
    assert name not in R.GESCHUETZT and not re.fullmatch(r"A0\d v2\d.*|A03 .*", name), f"„{name}“ ist geschützt: anderen Namen wählen"
    if os.path.exists(P.sperr_datei): raise SystemExit(f"GESPERRT ({P.sperr_datei}): {open(P.sperr_datei, encoding='utf-8').read().strip()}\nEs wird nichts neu gebaut.")
    assert P.quelle_tl in tls, f"Timeline „{P.quelle_tl}“ fehlt"
    if name in tls:
        if name not in eigene: raise SystemExit(f"Timeline „{name}“ gibt es schon, sie wurde aber nicht von v30_setze.py für dieses Projekt gebaut (stand.json): nicht angefasst.")
        assert mp.DeleteTimelines([tls[name]]), f"„{name}“ ließ sich nicht löschen"; print(f"vorhandene „{name}“ (eigene) gelöscht, wird neu gebaut", flush=True)
    else:
        P.merke(timelines=sorted(set(eigene + [name])))                 # VOR dem Anlegen merken: stürzt Resolve mittendrin ab, darf der zweite Lauf sie ersetzen
    quelle = tls[P.quelle_tl]; akt = S.ordner(BIN_AKT)
    assert p.SetCurrentTimeline(quelle); mp.SetCurrentFolder(akt)
    tl = quelle.DuplicateTimeline(name)
    if not tl: raise R.ResolveWeg("DuplicateTimeline lieferte nichts")
    assert p.SetCurrentTimeline(tl); T0 = tl.GetStartFrame(); N = tl.GetEndFrame() - T0
    def im_bin(f): return next((c for c in f.GetClipList() or [] if c.GetName() == name and c.GetClipProperty("Type") == "Timeline"), None)
    if not im_bin(akt):                                                  # Duplikat liegt neben der Quelle statt im Ziel-Bin: dorthin schieben
        def suche(f):
            c = im_bin(f)
            if c: return c
            for u in f.GetSubFolderList() or []:
                c = suche(u)
                if c: return c
        c = suche(S.root)
        if c: print("Duplikat in den Bin", BIN_AKT, "geschoben:", mp.MoveClips([c], akt))
    assert N == D["N"], f"„{name}“ hat {N} Bilder, die Platte {D['N']}"
    # ---- alte Spuren aus (zweimal: SetClipEnabled hält manchmal erst beim zweiten Aufruf zusammen mit SetTrackEnable)
    if S.r.GetCurrentPage() != "edit": S.r.OpenPage("edit")                # Spur-Schalter wirken auf der Deliver-Seite nicht (02.12. A04); sitzung() stellt die Seite am Ende wieder her
    nv = tl.GetTrackCount("video"); aus = []
    for runde in range(2):
        for i in range(2, nv + 1):
            for it in tl.GetItemListInTrack("video", i) or []: it.SetClipEnabled(False)
            tl.SetTrackEnable("video", i, False)
        for i in range(1, tl.GetTrackCount("audio") + 1):
            if "klick" in (tl.GetTrackName("audio", i) or "").lower():
                for it in tl.GetItemListInTrack("audio", i) or []: it.SetClipEnabled(False)
                tl.SetTrackEnable("audio", i, False)
    for i in range(2, nv + 1):
        an_clips = sum(1 for it in tl.GetItemListInTrack("video", i) or [] if it.GetClipEnabled())
        aus.append(f"V{i} „{tl.GetTrackName('video', i)}“: Spur {'AN (!)' if tl.GetIsTrackEnabled('video', i) else 'aus'}, {len(tl.GetItemListInTrack('video', i) or [])} Clips, davon an {an_clips}")
        assert not tl.GetIsTrackEnabled("video", i) and an_clips == 0, f"alte Spur V{i} ließ sich nicht abschalten"
    ton_aus = [f"A{i} „{tl.GetTrackName('audio', i)}“ {'aus' if not tl.GetIsTrackEnabled('audio', i) else 'an'}" for i in range(1, tl.GetTrackCount("audio") + 1)]
    # ---- neue Spuren
    spur = {}
    for n in SPUREN:
        assert tl.AddTrack("video"), f"Spur „{n}“ nicht angelegt"; spur[n] = tl.GetTrackCount("video"); tl.SetTrackName("video", spur[n], n)
    assert tl.AddTrack("audio", "stereo"); at = tl.GetTrackCount("audio"); tl.SetTrackName("audio", at, TON)
    bericht = {n: [] for n in SPUREN}; bericht[TON] = []; importiert = dict(stand.get("importiert", {})); meldungen = []
    def merke_datei(pf): importiert[pf] = [os.path.getsize(pf), os.path.getmtime(pf)]
    grafik_bin = (BIN_AKT, "v30 Grafik", P.name)
    # ---- Stil (deckend) und Oben (Alpha)
    for feld, sp in (("stil", "v30 Stil"), ("oben", "v30 Oben (Alpha)")):
        for c in D[feld]:
            m = S.importiere(c["pfad"], *grafik_bin); merke_datei(c["pfad"])
            it, a, e, liegt = _lege(S, tl, T0, m, c["ab_datei"], c["bis"] - c["ab"], spur[sp], c["ab"])
            assert liegt and a == c["ab"] and e == c["bis"], f"{feld} {c['datei']}: liegt {a}–{e} statt {c['ab']}–{c['bis']}"
            bericht[sp].append(f"{c['ab']:5d}–{c['bis']:5d}  {c['datei']}")
    # ---- B-Roll: Original aus dem Medienpool, ohne Grade, Lage, Stabilisierung
    alle = S.clips()
    for c in D["broll"]:
        m = alle.get(c["pfad"]) or S.importiere(c["pfad"], "06 B-Roll"); alle[c["pfad"]] = m
        fps = float(m.GetClipProperty("FPS") or c["quelle"]["fps"]); q = int(round(c["quelle_ab_s"] * fps)); n = c["bis"] - c["ab"]; dq = int(round(n / G.FPS * fps))
        it, a, e, liegt = _lege(S, tl, T0, m, q, dq, spur["v30 B-Roll (ungegradet)"], c["ab"])
        assert liegt and a == c["ab"], f"broll {os.path.basename(c['pfad'])}: liegt bei {a} statt {c['ab']}"
        assert abs(e - c["bis"]) <= (0 if abs(fps - G.FPS) < 0.01 else 1), f"broll {os.path.basename(c['pfad'])}: endet bei {e} statt {c['bis']} (Bildrate der Quelle {fps})"
        g = it.GetNodeGraph(); grade = ""
        try:                                                              # Grade nur zurücksetzen, wenn wirklich einer mitkam (frisch gelegte Clips haben keinen)
            if g and (g.GetNumNodes() > 1 or (g.GetToolsInNode(1) or []) or (g.GetLUT(1) or "")):
                grade = " | Grade kam mit -> zurückgesetzt: " + str(g.ResetAllGrades())
        except Exception as ex: grade = f" | Grade nicht prüfbar ({ex})"
        for k, v in c["lage"]["resolve"].items(): it.SetProperty(k, float(v))
        ist = it.GetProperty() or {}
        assert abs(float(ist.get("ZoomX", 0)) - c["lage"]["resolve"]["ZoomX"]) < 0.01 and abs(float(ist.get("Pan", 0)) - c["lage"]["resolve"]["Pan"]) < 0.6, f"broll {os.path.basename(c['pfad'])}: Lage nicht gesetzt ({ist.get('ZoomX')}, {ist.get('Pan')})"
        stabi = "aus (plan)"
        if c["stabil"]:
            try: stabi = "ok" if it.Stabilize() else "FEHLGESCHLAGEN"
            except Exception as ex: stabi = f"FEHLER {ex}"
            if stabi != "ok": meldungen.append(f"Stabilize() bei {c['ab']} {os.path.basename(c['pfad'])}: {stabi}")
        S.puls()
        bericht["v30 B-Roll (ungegradet)"].append(f"{a:5d}–{e:5d}  {os.path.basename(c['pfad'])} ab {c['quelle_ab_s']} s | mitte_x {c['lage']['mitte_x_wirksam']} zoom {c['zoom']} tilt {c['lage']['tilt_px_wirksam']} | Stabi {stabi}{grade}")
    # ---- Untertitel und Geräusche
    if D["untertitel"]:
        m = S.importiere(D["untertitel"], *grafik_bin); merke_datei(D["untertitel"])
        it, a, e, liegt = _lege(S, tl, T0, m, 0, N, spur["v30 Untertitel"], 0)
        assert liegt and a == 0 and e == N, f"Untertitel liegen {a}–{e} statt 0–{N}"
        bericht["v30 Untertitel"].append(f"{a:5d}–{e:5d}  {os.path.basename(D['untertitel'])}")
    if D["sfx"]:
        m = S.importiere(D["sfx"], *grafik_bin); merke_datei(D["sfx"])
        it, a, e, liegt = _lege(S, tl, T0, m, 0, N, at, 0, art=2)
        assert liegt and a == 0 and abs(e - N) <= 1, f"Geräusche liegen {a}–{e} statt 0–{N}"
        bericht[TON].append(f"{a:5d}–{e:5d}  {os.path.basename(D['sfx'])}")
    assert tl.GetEndFrame() - T0 == N, f"Timeline ist jetzt {tl.GetEndFrame() - T0} Bilder lang statt {N}: ein Clip ragt über das Ende"
    assert pm.SaveProject(), "SaveProject schlug fehl"
    P.merke(importiert=importiert, timeline=name, gebaut=time.strftime("%d.%m.%Y %H:%M"), spuren=bericht, meldungen=meldungen)
    print(f"\n„{name}“ gebaut ({N} Bilder, Duplikat von „{P.quelle_tl}“, Bin {BIN_AKT}) und gespeichert")
    print("  V1 „A-Roll“ bleibt an |", " | ".join(ton_aus))
    for z in aus: print("  aus:", z)
    for n in SPUREN + [TON]:
        print(f"  {n}: {len(bericht[n])} Clip(s)")
        for z in bericht[n]: print("      " + z)
    for z in meldungen: print("  MELDUNG:", z)
    return bericht


if __name__ == "__main__":
    frei, opt = G.argumente()
    if not frei: raise SystemExit(__doc__)
    P = G.Projekt(frei[0], opt.get("projekt")).anlegen()
    if len(frei) >= 2 and frei[1] == "sperre":
        grund = " ".join(frei[2:]) or "ohne Angabe"
        open(P.sperr_datei, "w", encoding="utf-8").write(f"{time.strftime('%d.%m.%Y %H:%M')}: {grund}\n"); print("gesperrt:", P.sperr_datei); raise SystemExit(0)
    name = opt.get("name") or (f"{P.ad} v30" if P.name == P.ad else None)
    if not name and not (len(frei) >= 2 and frei[1] == "pruefe"): raise SystemExit("Mit --projekt bitte auch --name \"<Timeline-Name>\" angeben.")
    F, Hw, D = pruefe(P, P.plan())
    for h in Hw: print("Hinweis:", h)
    if F: raise SystemExit("plan.json hat Fehler, nichts gebaut:\n  - " + "\n  - ".join(F))
    print(f"Plan in Ordnung: {len(D['stil'])} Stil, {len(D['broll'])} B-Roll, {len(D['oben'])} Oben, Untertitel {'ja' if D['untertitel'] else 'nein'}, Geräusche {'ja' if D['sfx'] else 'nein'}, {D['N']} Bilder", flush=True)
    if len(frei) >= 2 and frei[1] == "pruefe": raise SystemExit(0)
    if os.path.exists(P.sperr_datei): raise SystemExit(f"GESPERRT ({P.sperr_datei}): {open(P.sperr_datei, encoding='utf-8').read().strip()}\nEs wird nichts neu gebaut.")
    R.laufe(lambda S: baue(S, P, D, name), f"{P.name} setze")
