# -*- coding: utf-8 -*-
"""Ton-Messungen für `ac pruefen` (Claude kann nicht hören, TON-02). Alles lokal: ffmpeg dekodiert, numpy/scipy rechnen.

Gemessen wird (Lautheit nach EBU R128 / ITU BS.1770, K-Filter, in LUFS bzw. LU):
  - Gesamtlautheit, Spitze (True Peak), Lautheitsumfang (LRA)                       – ffmpeg ebur128
  - Kurzzeit-Lautheit 400 ms (M) und 3 s (S), alle 0,1 s                              – eigene Rechnung, gleicher K-Filter
  - Sprechzeiten: Wortzeiten aus `ac worte`, falls im Speicher, sonst Silero-VAD (liegt faster-whisper bei), sonst Pegel
  - Stimme gegen Bett: Lautheit beim Sprechen gegen Lautheit in den Sprechpausen (Musik, Geräusche, Raum)
  - Abstand Sprache/Pause wie `technik.md` (50-ms-Fenster, 90. gegen 15. Perzentil)
  - Lautstärkesprünge: Stimme je 3 s gegen die 3 s davor, Gesamtpegel (3 s) 1,5 s danach gegen 1,5 s davor
  - Stimme je Abschnitt (5 s) und Stimme am Ende (Endkarte) gegen davor
  - Übersteuerung (Abtastwerte am Vollausschlag), Knackser (kurze Impulse im Hochton), Löcher (Ton fällt kurz ganz weg), Gleichspannung
  - Stereo: Korrelation L/R, Verlust beim Abspielen in Mono (Handy-Lautsprecher), Pegelunterschied der Kanäle
Bewertet (Fehler/Hinweis) wird in `bewerten()`; die Grenzwerte stehen unten und in ANLEITUNG.md.
"""
import json
import re
import subprocess
import sys
from pathlib import Path

import numpy as np

RATE = 48000
HOP = 0.01                 # Rasterweite der Pegelreihen (s)

# ---- Grenzwerte (Quelle in Klammern; ohne Stilbuch-Grenzwert nur Hinweis, Schwelle aus der Eichung an abgenommenen Videos)
LUFS, LUFS_TOL, SPITZE = -14.0, 1.0, -1.0          # TON-03
VOLLAUSSCHLAG = 0.999                                # |Abtastwert| ab hier gilt als übersteuert (−0,01 dBFS)
MONO_VERLUST = -6.0                                  # dB: so viel leiser wird die Stimme in Mono (Handy-Lautsprecher): Hinweis
KORR_HINWEIS = 0.2                                   # Korrelation L/R beim Sprechen darunter: Hinweis
KANAL_DIFF = 3.0                                     # dB Unterschied links/rechts: Hinweis
# dB Stimme über dem Bett (Median der Pausen); darunter Hinweis „Musik zu laut?“. Eichung 04.12.: abgenommene Shorts 21,6–26,7 dB,
# Ads v30 14,2–22,7 dB, technik.md (YouTube-Hörprobe) 14 dB im Hook, 22 dB danach
BETT_ABSTAND_MIN = {"short": 18.0, "ad": 12.0, "youtube": 12.0, "ton": 12.0}
BETT_GEEICHT = {"short": "abgenommene Shorts 21,6–26,7 dB", "ad": "Ads v30 14,2–22,7 dB", "youtube": "technik.md: Hook 14, danach 22 dB",
                "ton": "abgenommene Shorts 21,6–26,7 dB, Ads 14,2–22,7 dB"}
SPRUNG_STIMME = 6.0                                  # dB Sprung der Stimme zwischen zwei 3-s-Fenstern: Hinweis (abgenommen bis 4,4)
SPRUNG_GESAMT = 8.0                                  # dB Sprung des Gesamtpegels (Kurzzeit 3 s) innerhalb 1,5 s: Hinweis
ABSCHNITT_ABWEICHUNG = 4.0                           # dB: Abschnitt (5 s) weicht so weit vom Median der Stimme ab: Hinweis
ENDE_TOL = 1.0                                       # LU, SF-10: Stimme der Endkarte gegen Stimme davor
KNACKS_HZ = 16500                                    # Knackser: Impuls über dieser Frequenz (Isolator-Stimme hat dort nichts)
KNACKS_PEGEL = -50.0                                 # dBFS Energie des Impulses (±1 ms) über 16,5 kHz, Eichung: Plosive −50 bis −70
KNACKS_ABSTAND = 25.0                                # dB über der Umgebung (3–25 ms davor/danach)
LOCH_DB = -60.0                                      # dBFS: darunter ist der Ton „weg“
DC_HINWEIS = 0.01                                    # Gleichanteil (Anteil vom Vollausschlag)


def _ffprobe_kanaele(datei):
    r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "a:0", "-show_entries", "stream=channels,sample_rate",
                        "-of", "json", str(datei)], capture_output=True, text=True)
    try:
        s = json.loads(r.stdout)["streams"][0]
        return int(s.get("channels", 2)), int(s.get("sample_rate", RATE))
    except (ValueError, KeyError, IndexError):
        return 2, RATE


def lesen(datei):
    """Ton als (n, 2) float32 in 48 kHz. Mono-Quellen werden auf zwei gleiche Kanäle gelegt."""
    r = subprocess.run(["ffmpeg", "-v", "error", "-i", str(datei), "-vn", "-ac", "2", "-ar", str(RATE), "-f", "f32le", "-"],
                       capture_output=True)
    if r.returncode or not r.stdout:
        raise RuntimeError("ffmpeg konnte den Ton nicht lesen: " + r.stderr.decode(errors="replace")[-300:])
    return np.frombuffer(r.stdout, dtype=np.float32).reshape(-1, 2)


def ebur128(datei):
    """Gesamtlautheit, True Peak und LRA von ffmpeg (Referenz-Implementierung), dazu Stille ab 1,5 s."""
    r = subprocess.run(["ffmpeg", "-nostats", "-i", str(datei), "-vn", "-af",
                        "ebur128=peak=true,silencedetect=n=-45dB:d=1.5", "-f", "null", "-"], capture_output=True, text=True)
    err = r.stderr
    zus = err[err.rfind("Summary:"):] if "Summary:" in err else ""
    wert = lambda m: None if not m or "inf" in m.group(1) else float(m.group(1))
    stille = [(float(a), float(b)) for a, b in zip(re.findall(r"silence_start: (-?[\d.]+)", err),
                                                     re.findall(r"silence_end: (-?[\d.]+)", err))]
    return {"lufs": wert(re.search(r"I:\s*(-?[\d.]+|-inf) LUFS", zus)), "spitze": wert(re.search(r"Peak:\s*(-?[\d.]+|-inf) dBFS", zus)),
            "lra": wert(re.search(r"LRA:\s*(-?[\d.]+|-inf) LU", zus)), "stille": stille}


def k_filter(x):
    """K-Filter nach ITU-R BS.1770 (48 kHz): Hochton-Anhebung + Hochpass."""
    from scipy.signal import lfilter
    b1, a1 = [1.53512485958697, -2.69169618940638, 1.19839281085285], [1.0, -1.69065929318241, 0.73248077421585]
    b2, a2 = [1.0, -2.0, 1.0], [1.0, -1.99004745483398, 0.99007225036621]
    return lfilter(b2, a2, lfilter(b1, a1, x, axis=0), axis=0)


def _db(p, versatz=0.0):
    return versatz + 10 * np.log10(np.maximum(p, 1e-12))


def _lu(p):
    """mittlere quadrierte, K-gefilterte Summe beider Kanäle -> LUFS"""
    return _db(p, -0.691)


def _gleitend(p, n):
    """gleitender Mittelwert über n Rasterpunkte, zentriert"""
    k = np.ones(n) / n
    return np.convolve(p, k, mode="same")


def sprechzeiten(x, worte=None):
    """Bool-Reihen im 10-ms-Raster: (wird gesprochen?, sicher nicht gesprochen?, Quelle).
    Quelle: Wortzeiten aus `ac worte`, sonst Silero-VAD (Wahrscheinlichkeit ≥ 0,5 Sprache, < 0,15 sicher Pause), sonst Pegel."""
    n = int(len(x) / RATE / HOP)
    if worte:
        s = np.zeros(n, bool)
        for w in worte:
            s[int(w["von"] / HOP):int(np.ceil(w["bis"] / HOP))] = True
        return s, ~s, "worte"
    try:
        from faster_whisper.vad import get_vad_model
        from scipy.signal import resample_poly
        # Stimme liegt in der Mitte: L+R. Ist ein Kanal invertiert (L+R löscht die Stimme aus), nur den lauteren Kanal nehmen
        l, r = x[:, 0].astype(np.float64), x[:, 1].astype(np.float64)
        korr = float((l * r).sum() / max(np.sqrt((l ** 2).sum() * (r ** 2).sum()), 1e-20))
        quelle = (l + r) / 2 if korr > -0.3 else (l if (l ** 2).sum() >= (r ** 2).sum() else r)
        mono16 = resample_poly(quelle, 1, 3).astype(np.float32)
        rest = (-len(mono16)) % 512
        mono16 = np.pad(mono16, (0, rest))
        prob = np.asarray(get_vad_model()(mono16)).reshape(-1)       # je 32 ms
        t = (np.arange(n) * HOP / 0.032).astype(int).clip(0, len(prob) - 1)
        return prob[t] >= 0.5, prob[t] < 0.15, "vad"
    except Exception as e:  # noqa: BLE001 – ohne Silero einfache Pegel-Erkennung
        print(f"Sprach-Erkennung (VAD) nicht verfügbar ({str(e)[:60]}), nehme Pegel", file=sys.stderr)
        return None, None, "pegel"


def _abschnitte_bool(b, mindest=1):
    """zusammenhängende True-Läufe in einer Bool-Reihe -> [(start, ende)] (Indizes, ende exklusiv)"""
    d = np.diff(np.concatenate([[0], b.astype(np.int8), [0]]))
    an, aus = np.where(d == 1)[0], np.where(d == -1)[0]
    return [(int(a), int(z)) for a, z in zip(an, aus) if z - a >= mindest]


def messen(datei, worte=None):
    """Alle Ton-Messwerte als dict (nur Zahlen und Zeitstellen, keine Bewertung)."""
    kanaele, rate_quelle = _ffprobe_kanaele(datei)
    x = lesen(datei)
    dauer = len(x) / RATE
    m = {"version": 1, "kanaele": kanaele, "abtastrate": rate_quelle, "dauer": round(dauer, 3)}
    if len(x) < RATE:
        m["zu_kurz"] = True
        return m

    # ---- Pegelreihen im 10-ms-Raster
    h = int(RATE * HOP)
    n = len(x) // h
    k = k_filter(x[: n * h].astype(np.float64))
    pk = (k ** 2).reshape(n, h, 2).mean(axis=1)          # je Kanal
    p = pk.sum(axis=1)                                   # BS.1770: Summe der Kanäle (L, R Gewicht 1)
    M = _lu(_gleitend(p, 40))                            # 400 ms
    S = _lu(_gleitend(p, 300))                           # 3 s
    roh = (x[: n * h].astype(np.float64) ** 2).reshape(n, h, 2).mean(axis=1).mean(axis=1)
    pegel_roh = _db(roh)                                 # dBFS (RMS) je 10 ms, ungefiltert

    # integrierte Lautheit selbst gerechnet (zum Abgleich mit ffmpeg; Gating nach BS.1770 auf 400-ms-Blöcken, 75 % Überlappung)
    bl = _gleitend(p, 40)[20::10]
    bl = bl[_lu(bl) > -70]
    if len(bl):
        rel = _lu(bl.mean()) - 10
        bl = bl[_lu(bl) > rel]
    m["lufs_eigen"] = round(float(_lu(bl.mean())), 1) if len(bl) else None

    # ---- Sprechzeiten
    spr, still, quelle = sprechzeiten(x, worte)
    if spr is None:   # Pegel: alles über (Median der lauten Hälfte − 12 dB) zählt als Sprache
        laut = M[M > np.percentile(M, 50)]
        spr = M > (np.median(laut) - 12 if len(laut) else -40)
        still = ~spr
    anpassen = lambda b: b[:n] if len(b) >= n else np.pad(b, (0, n - len(b)))
    spr, still = anpassen(spr), anpassen(still)
    m["sprechzeiten_quelle"] = quelle
    m["sprechanteil"] = round(float(spr.mean()), 3)
    # Pausen: nicht gesprochen, mindestens 40 ms Abstand zur Sprache (Ausklang), im Programm (nicht Anfang/Ende vor/nach aller Sprache)
    rand = int(0.04 / HOP)
    nah = np.convolve(spr.astype(float), np.ones(2 * rand + 1), mode="same") > 0
    idx = np.where(spr)[0]
    im_programm = np.zeros(n, bool)
    if len(idx):
        im_programm[idx[0]:idx[-1] + 1] = True
    pause = still & ~nah & im_programm & (pegel_roh > LOCH_DB)

    def mittel_lu(maske):
        return round(float(_lu(p[maske].mean())), 1) if maske.sum() >= 10 else None

    def median_lu(maske):
        """Median der 10-ms-Lautheit: robust gegen einzelne falsch erkannte Stellen (Atmer, Wortende)"""
        return round(float(np.median(_lu(p[maske]))), 1) if maske.sum() >= 10 else None

    m["stimme_lufs"] = mittel_lu(spr)                    # Lautheit beim Sprechen (ungegatet)
    m["bett_lufs"] = median_lu(pause)                    # Lautheit in den Sprechpausen: Musik, Geräusche, Raum (Median)
    m["bett_mittel_lufs"] = mittel_lu(pause)             # dasselbe als Energiemittel (empfindlich für Ausreißer)
    m["pausen_s"] = round(float(pause.sum() * HOP), 2)
    m["bett_abstand"] = (round(m["stimme_lufs"] - m["bett_lufs"], 1)
                         if m["stimme_lufs"] is not None and m["bett_lufs"] is not None else None)
    # Abstand Sprache/Pause wie technik.md: 50-ms-Fenster, 90. gegen 15. Perzentil (nur im Programm)
    f50 = (p[: n // 5 * 5].reshape(-1, 5).mean(axis=1))
    prog50 = im_programm[: n // 5 * 5].reshape(-1, 5).any(axis=1)
    l50 = _lu(f50[prog50]) if prog50.any() else _lu(f50)
    m["abstand_p90_p15"] = round(float(np.percentile(l50, 90) - np.percentile(l50, 15)), 1) if len(l50) > 20 else None

    # Bett und Stimme je 5-s-Abschnitt (zeigt, wo Musik lauter wird)
    abschnitte = []
    L = int(5 / HOP)
    for a in range(0, n, L):
        z = min(n, a + L)
        if z - a < L / 2:
            break
        st = spr[a:z]; pa = pause[a:z]
        sl = float(_lu(p[a:z][st].mean())) if st.sum() >= 50 else None      # mind. 0,5 s Sprache
        bl_ = float(np.median(_lu(p[a:z][pa]))) if pa.sum() >= 15 else None   # mind. 0,15 s Pause, Median
        abschnitte.append({"von": round(a * HOP, 1), "bis": round(z * HOP, 1),
                           "stimme": None if sl is None else round(sl, 1), "bett": None if bl_ is None else round(bl_, 1),
                           "gesamt": round(float(_lu(p[a:z].mean())), 1)})
    m["abschnitte"] = abschnitte

    # ---- Sprünge: Stimme (Lautheit beim Sprechen) je 3 s gegen die 3 s davor (mind. 1 s Sprache je Seite), Gesamtpegel S
    #      (3 s) 1,5 s nach gegen 1,5 s vor dem Zeitpunkt; Raster 0,1 s. Eichung: abgenommene Videos bis 4,4 dB, 1,5-s-Fenster bis 6,7 dB
    W = int(3.0 / HOP)
    spruenge_st, spruenge_ges = [], []
    cs_p = np.concatenate([[0], np.cumsum(p * spr)])
    cs_n = np.concatenate([[0], np.cumsum(spr)])
    for i in range(150, n - 150, 10):
        a, z = max(0, i - W), min(n, i + W)
        nv, nn = cs_n[i] - cs_n[a], cs_n[z] - cs_n[i]
        if nv >= 100 and nn >= 100:
            lv = _lu((cs_p[i] - cs_p[a]) / nv); ln = _lu((cs_p[z] - cs_p[i]) / nn)
            spruenge_st.append((round(i * HOP, 1), round(float(ln - lv), 1)))
        if i + 150 < n and i - 150 >= 0 and 1.0 <= i * HOP <= dauer - 3.0:
            spruenge_ges.append((round(i * HOP, 1), round(float(S[i + 150] - S[i - 150]), 1)))
    m["sprung_stimme_max"] = max((abs(d) for _, d in spruenge_st), default=None)
    m["sprung_gesamt_max"] = max((abs(d) for _, d in spruenge_ges), default=None)
    m["spruenge_stimme"] = _spitzen(spruenge_st, SPRUNG_STIMME)
    m["spruenge_gesamt"] = _spitzen(spruenge_ges, SPRUNG_GESAMT)

    # ---- Übersteuerung: Abtastwerte am Vollausschlag
    voll = np.abs(x) >= VOLLAUSSCHLAG
    m["vollausschlag_werte"] = int(voll.sum())
    m["vollausschlag_stellen"] = _stellen(np.where(voll.any(axis=1))[0] / RATE)
    m["spitze_abtast_dbfs"] = round(float(_db(np.max(np.abs(x)) ** 2)), 2)

    # ---- Knackser (harte Schnitte): kurze Impulse über 16,5 kHz
    m["knackser"], m["knackser_pruefbar"] = _knackser(x)

    # ---- Löcher: Ton fällt im Programm 20 ms bis 1,5 s ganz weg (unter −60 dBFS), davor und danach Ton.
    # Nur harte Abrisse (in den 20 ms davor noch über −45 dBFS): weich ausklingende Musik vor einem Schnitt (A03/A07 bei
    # 1:07, 60 ms unter −60 nach 200 ms Ausklingen) ist kein Loch.
    loecher = []
    for a, z in _abschnitte_bool((pegel_roh < LOCH_DB) & im_programm, 2):
        if (z - a <= 150 and a > 20 and z < n - 20 and pegel_roh[a - 20:a].max() > -40 and pegel_roh[z:z + 20].max() > -40
                and pegel_roh[a - 2:a].max() > LOCH_DB + 15):
            loecher.append((round(a * HOP, 2), round(z * HOP, 2)))
    m["loecher"] = loecher

    # ---- Gleichanteil (DC) je Kanal und größte Änderung zwischen 0,5-s-Stücken
    m["dc"] = [round(float(v), 4) for v in x.mean(axis=0)]
    hb = RATE // 2
    dcs = x[: len(x) // hb * hb].reshape(-1, hb, 2).mean(axis=1)
    m["dc_sprung_max"] = round(float(np.abs(np.diff(dcs, axis=0)).max()), 4) if len(dcs) > 1 else 0.0

    # ---- Stereo: Korrelation, Mono-Verlust, Kanalunterschied (nur Stellen mit Sprache, sonst alles über −50 dBFS)
    if kanaele >= 2:
        sel = np.repeat(spr, h)[: n * h] if spr.sum() >= 100 else np.repeat(pegel_roh > -50, h)[: n * h]
        xl, xr = x[: n * h, 0][sel].astype(np.float64), x[: n * h, 1][sel].astype(np.float64)
        if len(xl) > RATE // 2:
            el, er = float((xl ** 2).mean()), float((xr ** 2).mean())
            m["korrelation"] = round(float((xl * xr).mean() / np.sqrt(max(el * er, 1e-20))), 3)
            # Mono-Verlust: Pegel von (L+R)/2 gegen den mittleren Kanalpegel. Gleiche Kanäle 0 dB, unkorreliert −3 dB,
            # ein Kanal invertiert: sehr negativ (die Stimme löscht sich auf dem Handy-Lautsprecher aus)
            m["mono_verlust"] = round(float(10 * np.log10(max(((xl + xr) ** 2 / 4).mean(), 1e-20) / max((el + er) / 2, 1e-20))), 1)
            m["kanal_diff"] = round(float(_db(el) - _db(er)), 1)
            # Seitenanteil (L−R): bei Stimme in der Mitte etwa der Stereo-Anteil von Musik und Geräuschen
            m["seite_db"] = round(float(10 * np.log10(max(((xl - xr) ** 2).mean(), 1e-20) / max(((xl + xr) ** 2).mean(), 1e-20))), 1)
        # Korrelation je 1-s-Fenster (Sprache), schlechteste Stelle
        fen = []
        for a in range(0, n - 100, 100):
            if spr[a:a + 100].sum() >= 30:
                l_, r_ = x[a * h:(a + 100) * h, 0].astype(np.float64), x[a * h:(a + 100) * h, 1].astype(np.float64)
                d = np.sqrt((l_ ** 2).sum() * (r_ ** 2).sum())
                if d > 0:
                    fen.append((round(a * HOP, 1), round(float((l_ * r_).sum() / d), 2)))
        m["korrelation_min"] = min(fen, key=lambda f: f[1]) if fen else None

    # ---- Reihen für die Ausgabe (0,1 s): M und S, für Kurven und spätere Fragen
    m["reihe_m"] = [round(float(v), 1) for v in M[::10]]
    m["reihe_s"] = [round(float(v), 1) for v in S[::10]]
    m["max_m"] = round(float(M[im_programm].max()), 1) if im_programm.any() else round(float(M.max()), 1)
    m["max_s"] = round(float(S[im_programm].max()), 1) if im_programm.any() else round(float(S.max()), 1)
    m["_p"], m["_spr"] = p, spr          # Rohreihen für stimme_vergleich(); werden vor dem Speichern entfernt
    return m


def letzter_block(m, pause=0.3, hoechstens=6.0):
    """Beginn des letzten Sprechblocks nach einer Pause ab `pause` s, wenn er höchstens `hoechstens` s dauert (Endkarten-Satz)."""
    spr = m.get("_spr")
    if spr is None:
        return None
    laeufe = _abschnitte_bool(spr)
    if len(laeufe) < 2:
        return None
    bloecke = [list(laeufe[0])]
    for a, z in laeufe[1:]:
        if (a - bloecke[-1][1]) * HOP < pause:
            bloecke[-1][1] = z
        else:
            bloecke.append([a, z])
    if len(bloecke) >= 2 and (bloecke[-1][1] - bloecke[-1][0]) * HOP <= hoechstens:
        return bloecke[-1][0] * HOP
    return None


def stimme_vergleich(m, ab, davor=15.0):
    """Stimme ab Zeitpunkt `ab` (Endkarte) gegen die Stimme in den `davor` Sekunden vorher, je Lautheit beim Sprechen."""
    p, spr = m.get("_p"), m.get("_spr")
    if p is None or ab is None:
        return None
    i = int(ab / HOP)
    end, vor = spr.copy(), spr.copy()
    end[:i] = False
    vor[i:] = False; vor[:max(0, i - int(davor / HOP))] = False
    if end.sum() < 50 or vor.sum() < 100:
        return None
    le, lv = float(_lu(p[end].mean())), float(_lu(p[vor].mean()))
    return {"ab": round(ab, 2), "ende": round(le, 1), "davor": round(lv, 1), "diff": round(le - lv, 1),
            "sprechzeit_ende": round(float(end.sum() * HOP), 2)}


def _spitzen(reihe, schwelle):
    """[(t, d)] -> Stellen mit |d| >= schwelle, je zusammenhängende Gruppe der größte Wert"""
    aus = []
    for t, d in reihe:
        if abs(d) < schwelle:
            continue
        if aus and t - aus[-1][0] <= 1.5:
            if abs(d) > abs(aus[-1][1]):
                aus[-1] = (t, d)
        else:
            aus.append((t, d))
    return aus


def _stellen(zeiten, luecke=0.1):
    """Zeitpunkte -> [(von, bis, anzahl)]"""
    aus = []
    for t in zeiten:
        if aus and t - aus[-1][1] <= luecke:
            aus[-1][1] = t; aus[-1][2] += 1
        else:
            aus.append([t, t, 1])
    return [(round(a, 3), round(b, 3), c) for a, b, c in aus][:50]


def _knackser(x):
    """Harte Schnitte und Knackser: kurze Impulse **über 16,5 kHz**. Die Stimme läuft im Haus durch den ElevenLabs-Isolator, der über
    16 kHz nichts liefert; Plosive (p, t, k) bleiben deshalb unter der Grenze, ein Sprung in der Wellenform ist breitbandig und reicht
    darüber. Gemessen: Energie in ±1 ms um die lauteste Stelle gegen die Umgebung (3–25 ms davor und danach).
    Gibt (stellen, pruefbar): ohne Inhalt über 16,5 kHz (Abtastrate < 44,1 kHz, starke Kompression) ist die Messung nicht möglich."""
    from scipy.signal import butter, sosfilt
    m = x.mean(axis=1).astype(np.float64)
    hf = sosfilt(butter(8, KNACKS_HZ, "hp", fs=RATE, output="sos"), m)
    w = RATE // 1000
    nn = len(hf) // w
    e = _db((hf[: nn * w] ** 2).reshape(nn, w).mean(axis=1))
    pruefbar = bool(np.percentile(e, 99.5) > -100)
    kand = np.where(e >= KNACKS_PEGEL - 3)[0]
    aus = []
    for i in kand:
        if aus and i / 1000 - aus[-1][0] < 0.03:
            continue
        a, z = max(0, i * w - w), min(len(hf), i * w + 2 * w)
        j = a + int(np.argmax(np.abs(hf[a:z])))
        if j < 26 * w or j > len(hf) - 26 * w:
            continue
        stoss = float(_db((hf[j - w:j + w] ** 2).mean()))
        umg = max(float(_db((hf[j - 25 * w:j - 3 * w] ** 2).mean())), float(_db((hf[j + 3 * w:j + 25 * w] ** 2).mean())))
        if stoss >= KNACKS_PEGEL and stoss - umg >= KNACKS_ABSTAND:
            aus.append((round(j / RATE, 3), round(stoss, 1), round(stoss - umg, 1)))
    return aus[:50], pruefbar


def bewerten(m, e128, art, endkarte=None):
    """Messwerte -> (fehler, hinweise, info). `art`: ad, short, youtube, ton. `endkarte`: Vergleich aus stimme_vergleich() oder None.
    Fehler nur mit Stilbuch-Grenzwert (TON-03 Lautheit/Spitze, SF-10 Endkarten-Stimme ±1 LU); alles andere Hinweis mit Messwert."""
    fehler, hinweise, info = [], [], []
    if e128["lufs"] is None or abs(e128["lufs"] - LUFS) > LUFS_TOL:
        fehler.append({"art": "lautheit", "wert": e128["lufs"], "ziel": f"{LUFS} ± {LUFS_TOL} LUFS", "regel": "TON-03"})
    if e128["spitze"] is not None and e128["spitze"] > SPITZE:
        fehler.append({"art": "spitze", "wert": e128["spitze"], "ziel": f"unter {SPITZE} dBTP", "regel": "TON-03"})
    if m.get("vollausschlag_werte"):
        fehler.append({"art": "uebersteuert", "wert": m["vollausschlag_werte"], "stellen": m["vollausschlag_stellen"][:8],
                       "regel": "TON-03"})
    for a, z in e128["stille"]:
        hinweise.append({"art": "stille", "von": round(a, 2), "bis": round(z, 2)})
    if m.get("zu_kurz"):
        return fehler, hinweise, info
    # Stereo
    if m.get("mono_verlust") is not None and m["mono_verlust"] <= MONO_VERLUST:
        hinweise.append({"art": "phase", "wert": m["mono_verlust"], "korrelation": m.get("korrelation")})
    elif m.get("korrelation") is not None and m["korrelation"] < KORR_HINWEIS and abs(m.get("kanal_diff") or 0) < 20:
        hinweise.append({"art": "phase", "wert": m["mono_verlust"], "korrelation": m["korrelation"]})
    if m.get("kanal_diff") is not None and abs(m["kanal_diff"]) > KANAL_DIFF:
        hinweise.append({"art": "kanal_ungleich", "wert": m["kanal_diff"]})
    # Stimme gegen Musik/Bett
    grenze = BETT_ABSTAND_MIN.get(art, 12.0)
    if m.get("bett_abstand") is not None and m["bett_abstand"] < grenze:
        laut = [a for a in m["abschnitte"] if a["stimme"] is not None and a["bett"] is not None
                and a["stimme"] - a["bett"] < grenze]
        hinweise.append({"art": "musik_laut", "wert": m["bett_abstand"], "stimme": m["stimme_lufs"], "bett": m["bett_lufs"],
                         "grenze": grenze, "geeicht": BETT_GEEICHT.get(art, ""), "regel": "TON-04",
                         "stellen": [(a["von"], a["bis"]) for a in laut][:6]})
    # Sprünge und Schwankungen
    for t, d in m.get("spruenge_stimme", []):
        hinweise.append({"art": "sprung", "bei": t, "wert": d, "was": "Stimme"})
    for t, d in m.get("spruenge_gesamt", []):
        if not any(abs(t - x["bei"]) < 2 for x in hinweise if x["art"] == "sprung"):
            hinweise.append({"art": "sprung", "bei": t, "wert": d, "was": "Gesamtpegel"})
    st = [a["stimme"] for a in m.get("abschnitte", []) if a["stimme"] is not None]
    if len(st) >= 3:
        med = float(np.median(st))
        ab = [(a["von"], a["bis"], round(a["stimme"] - med, 1)) for a in m["abschnitte"]
              if a["stimme"] is not None and abs(a["stimme"] - med) > ABSCHNITT_ABWEICHUNG]
        if ab:
            hinweise.append({"art": "stimme_schwankt", "median": round(med, 1), "stellen": ab})
    if endkarte and art == "short":
        if abs(endkarte["diff"]) > ENDE_TOL:
            fehler.append({"art": "stimme_ende", "regel": "SF-10", **endkarte, "ziel": f"± {ENDE_TOL} LU"})
        else:
            info.append({"art": "stimme_ende_ok", **endkarte})
    # Schnitte
    if m.get("knackser"):
        hinweise.append({"art": "knackser", "stellen": m["knackser"][:10]})
    if m.get("loecher"):
        hinweise.append({"art": "loch", "stellen": m["loecher"][:10]})
    if max(abs(v) for v in m.get("dc", [0])) > DC_HINWEIS:
        hinweise.append({"art": "dc", "wert": m["dc"]})
    info.append({"art": "ton_werte", "lufs": e128["lufs"], "spitze": e128["spitze"], "lra": e128.get("lra"),
                 "stimme": m.get("stimme_lufs"), "bett": m.get("bett_lufs"), "abstand": m.get("bett_abstand"),
                 "p90_p15": m.get("abstand_p90_p15"), "mono": m.get("mono_verlust"), "korrelation": m.get("korrelation"),
                 "quelle": m.get("sprechzeiten_quelle"), "knackser_pruefbar": m.get("knackser_pruefbar")})
    return fehler, hinweise, info
