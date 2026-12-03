# -*- coding: utf-8 -*-
"""Probe-Export einer v30-Timeline, Messung, Kontaktbögen und Nahtprüfung (02.12.2026; Export wie export31.py, Nähte wie naht27.py).
   python v30_export.py <Ad> [--projekt <Name>] [--name "<Timeline-Name>"]
        Export -> ~/Agentur Consulting/02. Ads/Batch Nov 26/Export/Probe v30/<Projekt> v30 <HHMM>.mp4 (H.264, 12000 kbit/s, AAC; alte Proben bleiben)
        Messung: Bildzahl = Soll, Schwarzbilder (blackdetect), LUFS/Spitze
        Kontaktbögen: alle 15 Bilder ein Bild, 12 je Bogen, mit Bildnummer -> ~/Agentur Consulting/Studio/Ads v30 Proben/<Projekt>/bogen_<von>-<bis>.jpg
                      (alte Bögen des Projekts werden ersetzt)
        Nahtprüfung -> …/<Projekt>/pruefung.json + Kurzfassung: Shots von 1–3 Bildern, Schnitte ohne Clipgrenze laut plan.json, Sprünge im Bild
        B-Roll-Prüfung: je B-Roll, ob der Ausschnitt im Export dem von v30_brollbild.py entspricht (Stabilize() schneidet enger: wird in % gemeldet)
   python v30_export.py <Ad> bilder <a> <b> [schritt] [--projekt <Name>]
        enger Bogen der Bilder a…b (Standard jedes Bild, bei mehr als 48 Bildern automatisch gröber) aus dem LETZTEN Export
        -> …/<Projekt>/bereich_<a>-<b>.jpg   (braucht kein Resolve)
   python v30_export.py <Ad> pruefe [--projekt <Name>]     Messung, Bögen und Nahtprüfung am letzten Export wiederholen (ohne Resolve)
Die Timeline wird nicht verändert. Der Bildvergleich misst nur Einzelbilder: Bewegung und Ton hat damit niemand angesehen oder gehört."""
import os, sys, json, re, glob, subprocess, time
import numpy as np
from PIL import Image, ImageDraw, ImageFont
import v30_basis as G, v30_resolve as R


def exportiere(S, P, name):
    tls = S.tls(); assert name in tls, f"Timeline „{name}“ gibt es nicht"
    tl = tls[name]; soll = tl.GetEndFrame() - tl.GetStartFrame(); os.makedirs(G.EXPORT, exist_ok=True)
    datei = f"{P.name} v30 {G.hhmm()}"; k = 0
    while os.path.exists(os.path.join(G.EXPORT, datei + ("" if not k else "bcdefghij"[k - 1]) + ".mp4")): k += 1
    datei += "" if not k else "bcdefghij"[k - 1]
    st = S.rendere(tl, G.EXPORT, datei, "mp4", "H264", ExportAudio=True, AudioCodec="aac", VideoQuality=12000)
    return dict(status=st, pfad=os.path.join(G.EXPORT, datei + ".mp4"), soll=soll, timeline=name)


def messe(pfad):
    n = G.bildzahl(pfad)
    e = subprocess.run([G.FF, "-hide_banner", "-i", pfad, "-vf", "blackdetect=d=0.03:pix_th=0.06", "-af", "ebur128=peak=true", "-f", "null", "-"], capture_output=True, text=True).stderr
    schwarz = [(round(float(a) * G.FPS), round(float(b) * G.FPS)) for a, b in re.findall(r"black_start:([0-9.]+) black_end:([0-9.]+)", e)]
    lufs = re.findall(r"I:\s+(-?[0-9.]+) LUFS", e); spitze = re.findall(r"Peak:\s+(-?[0-9.]+) dBFS", e)
    return dict(bilder=n, schwarz=schwarz, lufs=float(lufs[-1]) if lufs else None, spitze_dbfs=float(spitze[-1]) if spitze else None, mb=round(os.path.getsize(pfad) / 1e6, 1))


def _schrift(px):
    try: return ImageFont.truetype("/System/Library/Fonts/SFNS.ttf", px)
    except Exception: return ImageFont.load_default()


def _bogen(bilder, nummern, ziel, spalten, bw, bh):
    zeilen = -(-len(bilder) // spalten); im = Image.new("RGB", (spalten * bw, zeilen * bh), (20, 20, 22)); d = ImageDraw.Draw(im); f = _schrift(max(18, bw // 11))
    for i, (b, n) in enumerate(zip(bilder, nummern)):
        x, y = (i % spalten) * bw, (i // spalten) * bh; im.paste(Image.fromarray(b), (x, y))
        t = f"{n}  {n / G.FPS:.2f}s"; tw = d.textlength(t, font=f)
        d.rectangle([x, y, x + tw + 12, y + f.size + 10], fill=(0, 0, 0)); d.text((x + 6, y + 4), t, font=f, fill=(255, 230, 0))
    im.save(ziel, quality=88)


def boegen(P, pfad, schritt=15, je=12):
    """Alle `schritt` Bilder ein Bild, `je` Bilder pro Bogen (6 Spalten × 2 Zeilen, je 300×533), beschriftet mit der Bildnummer."""
    os.makedirs(P.proben, exist_ok=True); bw, bh = 300, 533
    for alt in glob.glob(os.path.join(P.proben, "bogen_*.jpg")): os.remove(alt)                 # nur die eigenen Bögen dieses Projekts
    raw = subprocess.run([G.FF, "-v", "error", "-i", pfad, "-vf", f"select='not(mod(n\\,{schritt}))',scale={bw}:{bh}", "-fps_mode", "passthrough", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True).stdout
    F = np.frombuffer(raw, np.uint8).reshape(-1, bh, bw, 3); out = []
    for i in range(0, len(F), je):
        nr = [k * schritt for k in range(i, min(i + je, len(F)))]
        z = os.path.join(P.proben, f"bogen_{nr[0]:05d}-{nr[-1]:05d}.jpg"); _bogen(F[i:i + je], nr, z, 6, bw, bh); out.append(z)
    return out


def bereich(P, pfad, a, b, schritt=None):
    """Enger Bogen der Bilder a…b (einschließlich) aus dem Export."""
    n = b - a + 1; schritt = schritt or max(1, -(-n // 48)); bw, bh = 300, 533; os.makedirs(P.proben, exist_ok=True)
    raw = subprocess.run([G.FF, "-v", "error", "-i", pfad, "-vf", f"select='between(n\\,{a}\\,{b})*not(mod(n-{a}\\,{schritt}))',scale={bw}:{bh}", "-fps_mode", "passthrough", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True).stdout
    F = np.frombuffer(raw, np.uint8).reshape(-1, bh, bw, 3); nr = [a + k * schritt for k in range(len(F))]
    z = os.path.join(P.proben, f"bereich_{a:05d}-{b:05d}.jpg"); _bogen(F, nr, z, 6 if len(F) > 4 else max(1, len(F)), bw, bh)
    return z, len(F), schritt


def naehte(pfad, grenzen):
    """Wie naht27.py: Bildunterschied von Bild zu Bild (160×284, Grau). Liefert Schnitte, Blitzer (Shots von 1–3 Bildern), Schnitte ohne Clipgrenze,
    Clipgrenzen ohne sichtbaren Schnitt (bei Stil->Stil gewollt: nahtlos), mögliche Sprünge im Bild (Zoom-/Lage-Sprung ohne Schnitt)."""
    w, h = 160, 284
    raw = subprocess.run([G.FF, "-v", "error", "-i", pfad, "-vf", f"scale={w}:{h}", "-f", "rawvideo", "-pix_fmt", "gray", "-"], capture_output=True).stdout
    F = np.frombuffer(raw, np.uint8).reshape(-1, h, w).astype(np.int16); n = len(F)
    d = np.concatenate([[0], np.abs(F[1:] - F[:-1]).mean((1, 2))])               # d[k] = Unterschied Bild k-1 -> k
    schnitte = [k for k in range(1, n) if d[k] > 14 and d[k] > 4 * np.median(d[max(1, k - 6):k + 7])]
    blitz = [(a, b) for a, b in zip(schnitte, schnitte[1:]) if b - a <= 3]
    ohne = [(k, round(k / G.FPS, 2), round(float(d[k]), 1)) for k in schnitte if not grenzen or min(abs(k - g) for g in grenzen) > 1]
    still = [(g, round(g / G.FPS, 2), round(float(d[g]), 1)) for g in grenzen if 0 < g < n and not any(abs(g - k) <= 1 for k in schnitte)]
    klein = [(k, round(k / G.FPS, 2), round(float(d[k]), 1)) for k in range(2, n - 1) if 5 < d[k] <= 14 and d[k] > 3.2 * max(d[k - 1], d[k + 1], 0.6)]
    steht = []                                                                    # Standbild-Strecken (Bild bewegt sich gar nicht): Hinweis auf eingefrorenen Clip
    k = 1
    while k < n:
        j = k
        while j < n and d[j] < 0.02: j += 1
        if j - k >= 8: steht.append((k - 1, j - 1))
        k = max(j, k) + 1
    alle = [0] + schnitte + [n]
    lang = [(a, b, round((b - a) / G.FPS, 1)) for a, b in zip(alle, alle[1:]) if (b - a) / G.FPS > (1.0 if a / G.FPS < 10 else 2.0 if a / G.FPS < 25 else 3.0)]
    # Nahtwerte je Clipgrenze: Unterschied AN der Grenze gegen den üblichen Unterschied der 6 Bilder davor/danach (nahtlos = etwa gleich groß)
    naht = [dict(bild=g, an_der_naht=round(float(d[g]), 1), daneben=round(float(np.median(np.concatenate([d[max(1, g - 6):g], d[g + 1:g + 7]]))), 1), schnitt=any(abs(g - k) <= 1 for k in schnitte)) for g in grenzen if 0 < g < n - 1]
    return dict(bilder=n, median_unterschied=round(float(np.median(d)), 2), schnitte=schnitte, blitzer=blitz, schnitte_ohne_clipgrenze=ohne, clipgrenzen_ohne_schnitt=still, naht_werte=naht,
                spruenge_im_bild=klein, standbild_strecken=steht, strecken_ueber_tempokurve=lang)


def grenzen_aus_plan(P):
    try: plan = P.plan()
    except AssertionError: return []
    g = set()
    for feld in ("stil", "broll", "oben"):
        for c in plan.get(feld) or []: g |= {int(c["ab"]), int(c["bis"])}
    for z in plan.get("schnitte_innen") or []: g.add(int(z))                     # bekannte Schnitte INNERHALB eines Stil-Renders (optional im Plan)
    return sorted(g)


def _bild(pfad, n, fps=G.FPS, filter_=None):
    """Bild n einer Datei (bildgenau: Ziel einen halben Bildabstand vor dem Bild) als RGB-Feld 1080×1920."""
    vf = (filter_ + "," if filter_ else "") + f"scale={G.W}:{G.H}:flags=bilinear"
    r = subprocess.run([G.FF, "-v", "error", "-ss", f"{max(0, n - 0.5) / fps:.5f}", "-i", pfad, "-frames:v", "1", "-vf", vf, "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True).stdout
    return np.frombuffer(r, np.uint8).reshape(G.H, G.W, 3) if len(r) == G.W * G.H * 3 else None


def broll_pruefung(P, pfad):
    """Je B-Roll aus plan.json: liegt im Export der Ausschnitt, den v30_brollbild.py zeigt? Vergleicht das mittlere Bild des Clips im Export mit dem
    vorhergesagten Ausschnitt desselben Quellbilds (ECC, affin). `naeher` = Faktor, um den der Export enger ist (Stabilisierung schneidet zu),
    `versatz_px` = Verschiebung in Timeline-Pixeln. Untertitel-Zeilen und Clips der Spur „Oben“ werden ausgespart."""
    import cv2
    try: plan = P.plan()
    except AssertionError: return []
    zeilen = P.stand().get("untertitel_zeilen") or []; out = []
    for c in plan.get("broll") or []:
        e = dict(ab=c["ab"], bis=c["bis"], datei=os.path.basename(c["datei"]), stabil=c.get("stabil", True))
        try:
            vi = G.video_info(c["datei"]); k = (c["bis"] - c["ab"]) // 2; n = c["ab"] + k; q = int(round(c["quelle_ab_s"] * vi["fps"])) + int(round(k / G.FPS * vi["fps"]))
            w, h = (vi["h"], vi["w"]) if abs(vi["drehung"]) in (90, 270) else (vi["w"], vi["h"])
            x, y, bw, bh = G.broll_lage(w, h, c.get("mitte_x", 0.5), c.get("zoom", 1.0), c.get("tilt_px", 0))["ausschnitt"]
            soll = _bild(c["datei"], q, vi["fps"], f"crop={bw:.3f}:{bh:.3f}:{x:.3f}:{y:.3f}:exact=1"); ist = _bild(pfad, n)
            if soll is None or ist is None: raise RuntimeError("Bild nicht lesbar")
            mk = np.full((G.H, G.W), 255, np.uint8)
            for z in zeilen:
                if z["a"] <= n < z["e"]: mk[max(0, z["y"] - 45):z["y"] + 45] = 0
            if any(o["ab"] <= n < o["bis"] for o in plan.get("oben") or []): e["hinweis"] = "ein Clip der Spur Oben liegt darüber: Messung unsicher"
            g = lambda b, gr: cv2.resize(cv2.cvtColor(b, cv2.COLOR_RGB2GRAY), gr, interpolation=cv2.INTER_AREA).astype(np.float32)
            Wm = np.eye(2, 3, dtype=np.float32); krit = (cv2.TERM_CRITERIA_EPS | cv2.TERM_CRITERIA_COUNT, 300, 1e-6)
            for gr, f in (((270, 480), 4.0), ((540, 960), 2.0)):                    # erst grob, dann fein
                cc, Wm = cv2.findTransformECC(g(soll, gr), g(ist, gr), Wm, cv2.MOTION_AFFINE, krit, cv2.resize(mk, gr, interpolation=cv2.INTER_NEAREST), 5)
                if f == 4.0: Wm[:, 2] *= 2
            s = float((np.hypot(Wm[0, 0], Wm[1, 0]) + np.hypot(Wm[0, 1], Wm[1, 1])) / 2)
            mx, my = (Wm @ np.array([270, 480, 1.0], np.float32)) * 2                # wohin die Bildmitte der Vorhersage im Export wandert
            e.update(bild=n, naeher=round(s, 3), versatz_px=[round(float(mx - 540), 1), round(float(my - 960), 1)], ecc=round(float(cc), 4),
                     wie_vorhergesagt=bool(abs(s - 1) < 0.01 and abs(mx - 540) < 6 and abs(my - 960) < 6))
        except Exception as ex:
            e["fehler"] = f"{type(ex).__name__}: {ex}"[:160]
        out.append(e)
    return out


def auswerten(P, pfad, soll=None, status=None, timeline=None):
    soll = soll or P.laenge(); M = messe(pfad); B = boegen(P, pfad); Nh = naehte(pfad, grenzen_aus_plan(P)); Br = broll_pruefung(P, pfad)
    ok = M["bilder"] == soll and not M["schwarz"] and not Nh["blitzer"]
    erg = dict(export=pfad, timeline=timeline, status=status, zeit=time.strftime("%d.%m.%Y %H:%M"), soll=soll, **M, boegen=[os.path.basename(b) for b in B], naehte=Nh, broll=Br,
               in_ordnung=ok, hinweis="Gemessen an Einzelbildern. Bewegung nicht angesehen, Ton nicht gehört.")
    os.makedirs(P.proben, exist_ok=True); json.dump(erg, open(os.path.join(P.proben, "pruefung.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    P.merke(export_datei=pfad, export_zeit=erg["zeit"])
    print(f"{status or 'geprüft'} | {pfad}")
    print(f"  Bilder {M['bilder']} (Soll {soll}) {'OK' if M['bilder'] == soll else 'FALSCH'} | Schwarz {M['schwarz'] or 'keine'} | {M['lufs']} LUFS, Spitze {M['spitze_dbfs']} dBFS | {M['mb']} MB")
    print(f"  {len(Nh['schnitte'])} Schnitte, Median-Unterschied {Nh['median_unterschied']}")
    print(f"  Shots von 1–3 Bildern: {Nh['blitzer'] or 'keine'}")
    print(f"  Schnitte ohne Clipgrenze (±1): {Nh['schnitte_ohne_clipgrenze'] or 'keine'}")
    print(f"  Sprünge im Bild ohne Schnitt: {Nh['spruenge_im_bild'] or 'keine'}")
    print("  Nähte an den Clipgrenzen (Bild: Unterschied an der Naht / daneben; S = harter Schnitt): " + " · ".join(f"{x['bild']}: {x['an_der_naht']}/{x['daneben']}{' S' if x['schnitt'] else ''}" for x in Nh["naht_werte"]))
    print(f"  Standbild-Strecken (8+ Bilder ohne jede Änderung): {Nh['standbild_strecken'] or 'keine'}")
    for b in Br:
        if "fehler" in b: print(f"  B-Roll {b['ab']}–{b['bis']} {b['datei']}: nicht messbar ({b['fehler']})")
        else: print(f"  B-Roll {b['ab']}–{b['bis']} {b['datei']}: " + ("Ausschnitt wie in der Vorschau" if b["wie_vorhergesagt"] else f"im Export {100 * (b['naeher'] - 1):+.0f} % näher, Bildmitte um {b['versatz_px']} px verschoben" + (" (Stabilisierung)" if b["stabil"] else " (OHNE Stabilisierung: Lage prüfen!)")) + (f" | {b['hinweis']}" if b.get("hinweis") else ""))
    print(f"  {len(B)} Kontaktbögen in {P.proben} | Prüfung: {os.path.join(P.proben, 'pruefung.json')}")
    return erg


def letzter_export(P):
    pf = P.stand().get("export_datei")
    if pf and os.path.exists(pf): return pf
    alle = sorted(glob.glob(os.path.join(G.EXPORT, f"{P.name} v30 *.mp4")), key=os.path.getmtime)
    assert alle, f"kein Export für {P.name} in {G.EXPORT}"; return alle[-1]


if __name__ == "__main__":
    frei, opt = G.argumente()
    if not frei: raise SystemExit(__doc__)
    P = G.Projekt(frei[0], opt.get("projekt"))
    if len(frei) >= 4 and frei[1] == "bilder":
        z, n, schritt = bereich(P, letzter_export(P), int(frei[2]), int(frei[3]), int(frei[4]) if len(frei) > 4 else None)
        print(f"{z} | {n} Bilder, Schritt {schritt} | aus {letzter_export(P)}")
    elif len(frei) >= 2 and frei[1] == "pruefe":
        auswerten(P, letzter_export(P), timeline=P.stand().get("timeline"))
    else:
        name = opt.get("name") or P.stand().get("timeline") or (f"{P.ad} v30" if P.name == P.ad else None)
        assert name, "Timeline-Name unbekannt: --name angeben"
        E = R.laufe(lambda S: exportiere(S, P, name), f"{P.name} export")
        assert os.path.exists(E["pfad"]), f"Export fehlt ({E['status']}): {E['pfad']}"
        auswerten(P, E["pfad"], E["soll"], E["status"], E["timeline"])
