"""B-Rolls des Videos: Auswahl, Stabilisierung, Vorschau-Clips.

  python brolle.py            schreibt broll_auswahl.json (liest folien.py), misst die Kamerabewegung jedes Ausschnitts
                              (stab\\<name>.json) und rechnet stabilisierte Vorschau-Clips mit Platzhalterfarbe
                              nach HyperFrames\\assets\\broll\\<name>.mp4

Stabilisierung: Bewegung von Bild zu Bild auf einem kleinen Graubild messen (Merkmale + optischer Fluss), den Verlauf
glätten, Abweichung als Korrektur (dx, dy in Anteilen der Bildbreite, Drehung, Größe) speichern. bild.py wendet
dieselbe Korrektur auf das unbearbeitete 10-Bit-Material an.
"""
import json
import subprocess
import sys
from pathlib import Path
import cv2
import numpy as np

HIER = Path(__file__).parent
HF = HIER.parent / "HyperFrames"
# Die SSD hat nicht immer denselben Buchstaben (22.11.: D:, vorher G:) -> den Ordner über das Projekt finden
BR = HIER.parents[2] / "04. B-Roll"
FPS = 30000 / 1001
# Vorschaufarbe der B-Rolls (Abiel 20.11.: nicht gelb, echte N-Log-LUT): offizielle Nikon-LUT, für die Sony-Clips die LUT aus Resolve
NLOG = str(HIER / "luts" / "Nikon_N-Log_BT2020_to_REC709_BT1886_33.cube")
SLOG = r"C:\ProgramData\Blackmagic Design\DaVinci Resolve\Support\LUT\Sony\SLog3SGamut3.CineToLC-709.cube"
RAND = 1.07          # Grundvergrößerung, damit die Stabilisierung keine Ränder zeigt

# Name -> Datei (unter 04. B-Roll), Beginn, Art, Zoom, Zeitlupe (50-fps-Material Bild für Bild)
# 22.11.: Stellen mit bewegung.py nach dem geringsten Wackeln gewählt (kunde1, kunde3, timhenry, team neu; pitch zeigte
# vorher dieselbe Stelle wie event). Neu „buero“ = DSC_1358, gefällt dem Auftraggeber sehr.
WAHL = {
    "kunde1":   dict(datei=r"Drive 2026\2026-10 Team DSC_1261.MOV", ab=21.5, art="nlog", z0=1.00, z1=1.04),
    "buero":    dict(datei=r"Drive 2026\2026-10 DSC_1358.MOV", ab=24.5, art="nlog", z0=1.00, z1=1.04),
    "kunde2":   dict(datei=r"Drive 2026\2026-10 Team DSC_1275.MOV", ab=12.5, art="nlog", z0=1.00, z1=1.05),
    "gruppe":   dict(datei=r"Drive 2026\2026-02 DSC_0658.MOV", ab=2.4, art="nlog", z0=1.00, z1=1.05),
    "event":    dict(datei=r"Drive 2026\2026-08 AZR_0477.MOV", ab=6.0, art="nlog", z0=1.00, z1=1.05),
    "telefon":  dict(datei=r"C3424.MP4", ab=30.5, art="slog3", z0=1.00, z1=1.04, zeitlupe=True),
    "kalender": dict(datei=r"Drive 2026\2026-08 AZR_0445.MOV", ab=1.0, art="nlog", z0=1.00, z1=1.05),
    "timhenry": dict(datei=r"Drive 2026\2026-10 Team DSC_1269.MOV", ab=77.6, art="nlog", z0=1.00, z1=1.04),
    # 20.11. dazu (Abiel: gern mehr B-Rolls)
    "kunde3":   dict(datei=r"Drive 2026\2026-10 Team DSC_1262.MOV", ab=71.1, art="nlog", z0=1.00, z1=1.04),
    "workshop2": dict(datei=r"Drive 2026\2026-02 DSC_0693.MOV", ab=17.0, art="nlog", z0=1.00, z1=1.05),
    "tippen":   dict(datei=r"Drive 2026\2026-05 DSC_1103.MOV", ab=14.0, art="nlog", z0=1.00, z1=1.05),
    "telefon2": dict(datei=r"Drive 2026\2026-03 DSC_0945.MOV", ab=65.0, art="nlog", z0=1.00, z1=1.05),
    "stimmung": dict(datei=r"AZR_0130.MOV", ab=568.0, art="nlog", z0=1.00, z1=1.05),
    "team":     dict(datei=r"Drive 2026\2026-10 Team DSC_1281.MOV", ab=13.5, art="nlog", z0=1.00, z1=1.04),
    "pitch":    dict(datei=r"Drive 2026\2026-08 AZR_0477.MOV", ab=104.3, art="nlog", z0=1.00, z1=1.05),
}


# Abiel 23.11., Version 1: schnelle Jump-Cuts statt einer langen B-Roll. Jede Montage ist ein Visual in folien.py; die
# Teile wechseln hart auf den Wortanfängen. Teil = (Datei, Beginn im Clip, Schnitt im Video in s); der erste Teil
# beginnt mit dem Visual, jeder weitere 0,08 s vor dem angegebenen Wortanfang, der letzte läuft bis zum Ende des Visuals.
D0294, D1358 = r"DSC_0294.mov", r"Drive 2026\2026-10 DSC_1358.MOV"
A0488, A0477 = r"Drive 2026\2026-08 AZR_0488.MOV", r"Drive 2026\2026-08 AZR_0477.MOV"
MONTAGE = {
    # „sechsundzwanzig | Agenturinhabern | geholfen, zu ihren“
    "mont1a": [(D0294, 58.1, 0.0), (D1358, 25.2, 1.53), (A0488, 2.0, 2.17)],
    # „ersten oder | nächsten Millionen | Jahresumsatz zu kommen“
    "mont1b": [(A0477, 41.8, 0.0), (D1358, 18.0, 3.77), (D0294, 61.0, 4.77)],
    # „sieben Jahren mit über | tausend | Agenturen | gearbeitet“: derselbe Mann am Laptop, vier Momente
    # (0477 erst ab 13 s: davor hängt oben rechts ein grünes Schild im Bild)
    "mont2":  [(A0477, 57.4, 0.0), (A0477, 25.2, 45.94), (A0477, 46.2, 46.44), (A0477, 53.3, 46.92)],
}
# Abiel 23.11. abends (Version 2): Hook schneller – direkt nach „… Jahresumsatz zu kommen“ schnelle B-Roll-Jump-Cuts
# („und in den | dreißig | Minuten | zeige ich dir“), dann statt der Website-Aufnahme bei 0:13 Workshop-Jump-Cuts
# („dass sich deine | Chancen | massiv erhöhen, | ähnliche Umsätze | zu erreichen“). Dritte Zahl = Schnitt im Video (s).
_F = "Drive 2026" + chr(92) + "2026-02 "
# Abiel 24.11. nachmittags: B-Rolls schon ab „ersten oder nächsten Millionen“ (hook1); bei 0:06 statt der zwei Personen am Laptop
# (DSC_0294) derselbe Raum mit Sprecher allein (DSC_0300).
_BS = chr(92)
# Abiel 24.11. abends (Markier-Seite): ab „ihren ersten …“ schnelle Jump-Cuts „Reichtum“ (Porsche, Pool, Sonnenuntergang, Skyline, Villa)
MONTAGE["hook1"] = [("C2824.mov", 12.0, 0.0), ("DSC_0370.mov", 5.0, 3.42), ("Drive 2026" + _BS + "2026-01 DSC_0428.MOV", 5.0, 4.11),
                    ("DSC_0181.mov", 10.0, 4.80), ("Drive 2026" + _BS + "2026-01 DSC_0431.MOV", 8.0, 5.49)]
MONTAGE["hook2"] = [(r"DSC_0300.mov", 10.0, 0.0), (A0488, 2.0, 6.67), (D1358, 25.2, 7.01)]
# Abiel 23.11. spät: statt Workshop („die Shots sind alle nicht so gut“) erst das Team, dann Proof-Screens als Jump-Cuts
# (AZR_0443 Dashboard ist sein Lieblings-B-Roll; 0455 Kalender-Popup, 0427 Postfach mit Buchungen, 0502 Handy mit Benachrichtigungen).
_A = "Drive 2026" + chr(92) + "2026-08 "
MONTAGE["chancen"] = [("Drive 2026" + chr(92) + "2026-10 Team DSC_1287.MOV", 48.5, 0.0), (_A + "AZR_0443.MOV", 10.8, 13.57),
                      (_A + "AZR_0455.MOV", 40.3, 14.81), (_A + "AZR_0427.MOV", 14.5, 15.43), (_A + "AZR_0502.MOV", 3.2, 15.93)]
# vorher (Workshop): 0652, 0668, 0681, 0698, 0686 -> brolle_vor_hook.py / Verlauf in NOTIZEN.md
for _n, _t in MONTAGE.items():
    WAHL[_n] = dict(datei=_t[0][0], ab=_t[0][1], art="nlog", z0=1.00, z1=1.02, teile=_t)

# Abiel 23.11. nachmittags: Version 2 ist gesetzt, B-Roll-Optionen zum Abnicken (VARIANTE=3, Ordner „01 - B-Roll-Optionen“).
# Neue Clips als opt<nr>; die bestehenden B-Rolls (kunde3, workshop2 ...) laufen dort unter ihren alten Namen mit.
_D = r"Drive 2026" + "\\"
OPTIONEN = {
    "opt02": dict(datei=r"DSC_0294.mov", ab=38.0),                                  # Sofa, lachen: „eine Million mehr im Jahr“
    "opt09": dict(datei=r"Drive 2025" + "\\" + "2025-12 DSC_0390.MOV", ab=31.0),     # Videocall, gestikuliert: „geil verkaufen“
    "opt11": dict(datei=_D + "2026-03 DSC_0917.MOV", ab=1.0),                       # nachdenklich am Monitor (statt „stimmung“)
    "opt12": dict(datei=_D + "2026-02 DSC_0681.MOV", ab=12.7),                      # Workshop am Flipchart: „man kann lernen“
    "opt16": dict(datei=_D + "2026-08 AZR_0426.MOV", ab=3.5),                       # Gmail voller Calendly-Termine: „Cold Mailing“
    "opt17": dict(datei=_D + "2026-10 Team DSC_1275.MOV", ab=12.8),                 # Kundengespräch: „mehr Kunden upsellen“
}
for _n, _w in OPTIONEN.items():
    WAHL[_n] = dict(_w, art="nlog", z0=1.00, z1=1.05)
_O = {
    # „wenn du so viel zu tun hast | und so viel Arbeit im Rücken hast, | dass du gar nicht anders kannst“
    "opt04": [(_D + "2026-05 DSC_1102.MOV", 3.0, 0.0), (D1358, 16.4, 456.55), (_D + "2026-01 AZR_0208.MOV", 38.0, 457.97)],
    # „Soll ich da Cold Mailing machen, | Cold Calling | oder Ads oder so?“ (Ads: kein Ads-Material, Analytics-Dashboard)
    "opt07": [(_D + "2026-08 AZR_0425.MOV", 8.0, 0.0), (_D + "2026-05 DSC_1099.MOV", 2.0, 617.76), (_D + "2026-08 AZR_0420.MOV", 24.7, 618.66)],
    # „Cold Calling ist an sich ein | sinnvoller Weg … | Angst davor … besprochen haben,“ (endet vor „aber es funktioniert
    # faktisch“: bis dahin hätte die B-Roll genau auf einem A-Roll-Schnitt geendet)
    "opt14": [(_D + "2026-05 DSC_1099.MOV", 6.0, 0.0), (_D + "2026-03 DSC_0939.MOV", 90.6, 1087.22), (r"DSC_0123.mov", 5.5, 1089.44)],
}
for _n, _t in _O.items():
    MONTAGE[_n] = _t
    WAHL[_n] = dict(datei=_t[0][0], ab=_t[0][1], art="nlog", z0=1.00, z1=1.02, teile=_t)


# ---------- Auftraggeber 24.11.: viel mehr B-Rolls; Abiel gradet selbst und wählt Stelle und Ausschnitt im Grading-Pult ----------
# broll_plan_24-11.json (Vorschläge, je Stelle 1 bis 3 Teile) -> Namen p<Fenster>; folien.py hängt sie als Visuals ein.
PLAN_DATEI = HIER / "broll_plan_25-11.json"      # Nacht 25.11.: neuer Plan Satz für Satz (vorher broll_plan_24-11.json); t0/t1 sind dort feste Zielzeiten
PLAN_FEST = PLAN_DATEI.name == "broll_plan_25-11.json"
PLAN_STELLEN = {}
if PLAN_DATEI.exists():
    for _s in json.loads(PLAN_DATEI.read_text(encoding="utf-8")).get("stellen", []):
        _n = f"p{int(_s['fenster']):02d}"
        while _n in PLAN_STELLEN:
            _n += "b"
        _t, _teile = float(_s["t0"]), []
        for _k, _q in enumerate(_s["teile"]):
            _teile.append((_q["datei"], float(_q["ab"]), 0.0 if _k == 0 else round(_t, 3)))
            _t += float(_q.get("dauer", 0))
        PLAN_STELLEN[_n] = _s
        WAHL[_n] = dict(datei=_teile[0][0], ab=_teile[0][1], art="nlog", z0=1.00, z1=1.03, teile=_teile,
                        zooms=[float(_q.get("zoom", 1.0)) for _q in _s["teile"]])
        MONTAGE[_n] = _teile

PULT_DATEI = HIER / "grading" / "pult.json"


def pult(pid):
    """Abiels Eintrag aus dem Grading-Pult: {lut, ab, zoom, x, y, …} oder {}"""
    try:
        return json.loads(PULT_DATEI.read_text(encoding="utf-8")).get("clips", {}).get(pid, {})
    except (OSError, ValueError):
        return {}


def pult_id(name, teil=None):
    import re
    return "b_" + re.sub(r"[^A-Za-z0-9_]+", "_", name) + ("" if teil is None else f"_{teil}")


def montage(name, w, t0, t1):
    """Teile einzeln stabilisieren (wie jede B-Roll) und hart aneinanderhängen -> assets/broll/<name>.mp4"""
    teile = w["teile"]
    grenzen = [t0] + [t for _, _, t in teile[1:]] + [t1]
    namen = []
    for i, (datei, ab, _) in enumerate(teile):
        n = round((grenzen[i + 1] - grenzen[i]) * FPS) + (2 if i == len(teile) - 1 else 0)
        teil = dict(datei=datei, ab=ab, art=art_von(datei), pfad=str(finde(datei)), zoom=(w.get("zooms") or [1.0] * len(teile))[i])
        namen.append(vorschau(f"{name}_{i}", teil, n, pult_id(name, i)))
        print(f"  Teil {i}: {Path(datei).name} ab {ab:.1f} s, {n} Bilder ({grenzen[i]:.2f}-{grenzen[i + 1]:.2f})", flush=True)
    liste = TEILE / f"{name}_liste.txt"
    liste.write_text("".join(f"file '{q.name}'" + chr(10) for q in namen), encoding="utf-8")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", str(liste), "-c", "copy", "-movflags", "+faststart",
                    str(HF / "assets" / "broll" / f"{name}.mp4")], check=True)


_ALLE = {}


def finde(rel):
    p = BR / rel
    if p.exists():
        return p
    if not _ALLE:                                  # einmal einlesen (rglob auf der SSD ist langsam)
        for f in BR.rglob("*"):
            if f.is_file():
                _ALLE.setdefault(f.stem.lower(), f)
    if Path(rel).stem.lower() not in _ALLE:
        raise SystemExit(f"B-Roll fehlt: {rel}")
    return _ALLE[Path(rel).stem.lower()]


def art_von(datei):
    """Sony-Clips (C0000.MP4) sind S-Log3, alles andere N-Log bzw. schon fertig (dann greift die LUT trotzdem: wie bisher)."""
    return "slog3" if Path(datei).stem.upper().startswith("C") and Path(datei).stem[1:5].isdigit() else "nlog"


RAUSCH = "atadenoise=0a=0.02:0b=0.04:1a=0.03:1b=0.06:2a=0.03:2b=0.06:s=7"     # nur zeitlich, kein Weichzeichnen (wie A-Roll, etwas schwächer)


def lese(datei, ab, bilder, breite, hoehe, pix, zeitlupe, lut=None):
    """Bilder als numpy-Array: ein Generator über ffmpeg-Rohdaten."""
    vf = [] if zeitlupe else [f"fps={30000}/{1001}"]
    if lut:
        vf.append(RAUSCH)
    if lut:
        vf.append(f"format=gbrp16le,lut3d=file='{str(lut).replace(chr(92), '/').replace(':', chr(92) + ':')}':interp=tetrahedral")
    vf.append(f"scale={breite}:{hoehe}:flags=bicubic,format={pix}")
    kan = {"gray": 1, "rgb24": 3}[pix]
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-ss", f"{ab:.3f}", "-i", str(datei), "-an", "-vf", ",".join(vf), "-frames:v", str(bilder),
                          "-f", "rawvideo", "-pix_fmt", pix, "-"], stdout=subprocess.PIPE)
    n = breite * hoehe * kan
    while True:
        roh = p.stdout.read(n)
        if len(roh) < n:
            break
        yield np.frombuffer(roh, np.uint8).reshape(hoehe, breite, kan) if kan > 1 else np.frombuffer(roh, np.uint8).reshape(hoehe, breite)
    p.wait()


def messe(name, w, bilder):
    """Korrektur je Bild: [dx, dy (Anteil der Breite), Winkel (rad), Größe]"""
    ziel = HIER / "stab" / f"{name}_{bilder}_ab{w['ab']:.1f}.json"
    if ziel.exists() and json.loads(ziel.read_text()) and len(json.loads(ziel.read_text())[0]) == 4 and ziel.with_suffix(".fest").exists():
        return json.loads(ziel.read_text())
    ziel.parent.mkdir(exist_ok=True)
    for alt in (HIER / "stab").glob(f"{name}_*.json"):        # bild.py nimmt die erste passende Datei: alte Messungen weg
        alt.unlink()
    B, H = 640, 360
    vor, bahn, lage = None, [], np.zeros(3)
    for g in lese(w["pfad"], w["ab"], bilder, B, H, "gray", w.get("zeitlupe")):
        if vor is not None:
            p0 = cv2.goodFeaturesToTrack(vor, 300, 0.01, 12)
            d = np.zeros(3)
            if p0 is not None and len(p0) >= 12:
                p1, st, _ = cv2.calcOpticalFlowPyrLK(vor, g, p0, None)
                gut = st.ravel() == 1
                if gut.sum() >= 10:
                    m, _ = cv2.estimateAffinePartial2D(p0[gut], p1[gut], method=cv2.RANSAC, ransacReprojThreshold=2.0)
                    if m is not None:
                        d = np.array([m[0, 2] / B, m[1, 2] / B, np.arctan2(m[1, 0], m[0, 0])])
            lage = lage + d
        bahn.append(lage.copy())
        vor = g
    bahn = np.array(bahn)
    # 22.11. (Abiel: manche wackeln krass, zu viel Bewegung): nicht mehr nur glätten, sondern auf eine gerade, gleichmäßige
    # Fahrt festsetzen (wie vom Stativ oder Slider). Verschiebung und Drehung folgen einer Geraden durch die gemessene Bahn.
    t = np.arange(len(bahn))
    gerade = np.stack([np.polyval(np.polyfit(t, bahn[:, i], 1), t) for i in range(3)], 1)
    korr = gerade - bahn
    # nötige Vergrößerung, damit keine Ränder sichtbar werden (Ecken des Ausgabebilds müssen im verschobenen Bild liegen)
    groesse = 1.0
    ecken = np.array([[-0.5, -0.5 * 9 / 16], [0.5, -0.5 * 9 / 16], [0.5, 0.5 * 9 / 16], [-0.5, 0.5 * 9 / 16]])
    for dx, dy, w in korr:
        c, s = np.cos(-w), np.sin(-w)
        for s_ in np.arange(1.0, 1.25, 0.002):
            q = ((ecken - [dx, dy]) / s_) @ np.array([[c, s], [-s, c]])
            if np.all(np.abs(q[:, 0]) <= 0.5) and np.all(np.abs(q[:, 1]) <= 0.5 * 9 / 16):
                groesse = max(groesse, s_)
                break
    groesse = max(RAND, round(groesse + 0.004, 3))
    aus = [[float(a), float(b), float(c), groesse] for a, b, c in korr]
    ziel.write_text(json.dumps(aus))
    ziel.with_suffix(".fest").write_text(f"{groesse}")
    roh = np.abs(np.diff(bahn[:, :2], axis=0)).mean() * 1920
    print(f"  {name}: Bewegung je Bild {roh:.2f} px -> gerade Fahrt; Vergrößerung {groesse:.3f}, Drehung bis {np.degrees(np.abs(korr[:, 2]).max()):.2f}°")
    return aus


def matrix(korr, B, H, zoom=1.0):
    """2x3-Matrix für ein Bild der Größe BxH: Korrektur + Vergrößerung um die Bildmitte."""
    dx, dy, w, s = korr
    s *= zoom
    c, si = np.cos(w) * s, np.sin(w) * s
    cx, cy = B / 2, H / 2
    return np.array([[c, -si, cx - c * cx + si * cy + dx * B], [si, c, cy - si * cx - c * cy + dy * B]], np.float64)


STAERKE, SAETTIGUNG = 0.75, 0.88


def abgleich(b):
    """Vorschaufarbe nach der LUT (Abiel 22.11.: Color Grades der B-Rolls anpassen; vorher zu gelb):
    Weißabgleich je Clip auf neutrale Mitteltöne (75 %), Sättigung 0,88, damit sie zum kühlen, ruhigen Sprecher passen.
    Nur Vorschau; die Log-Ebene für Resolve bleibt unbearbeitet."""
    f = b.reshape(-1, 3).astype(np.float32)
    hell = f.mean(1)
    bunt = f.max(1) - f.min(1)
    maske = (hell > 60) & (hell < 210) & (bunt < 45)
    if maske.sum() < 2000:
        maske = (hell > 40) & (hell < 220)
    mittel = f[maske].mean(0)
    gain = (mittel.mean() / mittel) ** STAERKE
    tab = np.clip(np.arange(256)[:, None] * gain[None, :], 0, 255).astype(np.uint8)

    def anwenden(bild):
        x = np.stack([tab[bild[..., k], k] for k in range(3)], -1).astype(np.float32)
        y = x @ np.array([0.2126, 0.7152, 0.0722], np.float32)
        x = y[..., None] + (x - y[..., None]) * SAETTIGUNG
        return np.clip(x + 0.5, 0, 255).astype(np.uint8)
    return anwenden


TEILE = HIER / "broll_teile"
_esc = lambda p: str(p).replace(chr(92), "/").replace(":", chr(92) + ":")


OHNE_STAB = ("AZR_0499", "AZR_0500", "AZR_0502")


def vorschau(name, w, bilder, pid=None):
    """Stabilisierter Clip 1920x1080, ganz in ffmpeg (Abiel 24.11. nachmittags: „wackeln noch ziemlich krass“, Farbflächen springen):
    vidstab in zwei Durchgängen (erkennen, dann glätten über die ganze Clipdauer = fast wie Stativ, Rand per Zoom versteckt),
    Grade aus dem Pult als LUT in 16 Bit, Ausschnitt, Verkleinern mit Dither nach 8 Bit. Keine Rauschminderung mehr auf B-Rolls."""
    TEILE.mkdir(exist_ok=True)
    ziel = TEILE / f"{name}.mp4"
    e = pult(pid or pult_id(name))
    w = dict(w)
    gleich = not e.get("pfad") or Path(e["pfad"]).name.lower() == Path(w["pfad"]).name.lower()
    if not gleich:                                   # anderer Clip unter derselben id: Stelle und Ausschnitt aus dem Pult gelten nicht mehr
        e = {}
    if e.get("ab") is not None:
        w["ab"] = float(e["ab"])
    pult_lut = HIER / "grading" / e["lut"] if e.get("lut") and (HIER / "grading" / e["lut"]).exists() else None
    # Abiel 24.11. nachmittags: viele automatisch übertragene Looks sind „cracky“ (abgesoffen, milchig, zu satt). Vom Agenten bleiben nur
    # Grades mit echter Vorbild-Aufnahme und die Bildschirm-Aufnahmen; alles andere bekommt Kamera-LUT + leichten Kontrast, bis Abiel
    # den Clip im Pult selbst anfasst (dann fehlt die Notiz und sein Grade gilt).
    notiz = ((e.get("grade") or {}).get("notiz") or "").lower()
    standard = bool(notiz) and "gleiche aufnahme" not in notiz and "bildschirm" not in notiz
    if standard:
        pult_lut = None
    lut = pult_lut or {"nlog": NLOG, "slog3": SLOG}.get(w["art"])
    z = max(1.0, float(e.get("zoom") or w.get("zoom") or 1.0))
    frei = max(0.0, (1 - 1 / z) / 2)
    vx, vy = (max(-frei, min(frei, float(e.get(k) or 0.0))) for k in ("x", "y"))
    marke = json.dumps([str(w["pfad"]), round(w["ab"], 3), bilder, bool(w.get("zeitlupe")), str(lut), Path(lut).stat().st_mtime, z, vx, vy, "v7" if any(x in Path(w["pfad"]).name for x in OHNE_STAB) else "v6"])
    if ziel.exists() and ziel.with_suffix(".marke").exists() and ziel.with_suffix(".marke").read_text(encoding="utf-8") == marke:
        return ziel
    trf = TEILE / f"{name}.trf"
    # Abiel 24.11. abends: Handy in der Hand wird durch den Stabilisator wackelig (er hält das Handy fest, der Rest schwimmt) -> ohne
    ohne = any(x in Path(w["pfad"]).name for x in OHNE_STAB)
    takt = [] if w.get("zeitlupe") else ["fps=30000/1001"]
    ein = ["ffmpeg", "-v", "error", "-y", "-ss", f"{w['ab']:.3f}", "-i", str(w["pfad"]), "-an", "-frames:v", str(bilder)]
    kette = takt + ["scale=2560:1440:flags=bicubic" if z <= 1.3 else "scale=3840:2160:flags=bicubic",
                    *([] if ohne else [f"vidstabtransform=input='{_esc(trf)}':smoothing={max(15, bilder)}:optzoom=1:zoomspeed=0:interpol=bicubic:crop=black"]),
                    f"format=gbrp16le,lut3d=file='{_esc(lut)}':interp=tetrahedral",
                    *(["eq=contrast=1.07:saturation=1.10"] if not pult_lut else []),
                    f"crop=iw/{z:.4f}:ih/{z:.4f}:(iw-iw/{z:.4f})/2+{vx:.4f}*iw:(ih-ih/{z:.4f})/2+{vy:.4f}*ih",
                    "scale=1920:1080:flags=lanczos:sws_dither=ed:out_color_matrix=bt709", "format=yuv420p"]
    # vidstab misst auf 1280 px, angewandt wird auf 2560/3840: Verschiebungen skaliert vidstabtransform nicht selbst -> auf derselben Größe messen
    if not ohne:
      subprocess.run(ein + ["-vf", ",".join(takt + [kette[len(takt)], f"vidstabdetect=shakiness=8:accuracy=15:stepsize=6:mincontrast=0.2:result='{_esc(trf)}'"]),
                            "-f", "null", "-"], check=True)
    subprocess.run(ein + ["-vf", ",".join(kette), "-r", "30000/1001", "-c:v", "libx264", "-preset", "fast", "-crf", "14", "-g", "15",
                          "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(ziel)], check=True)
    ziel.with_suffix(".marke").write_text(marke, encoding="utf-8")
    print(f"    {name}: {'Grade aus dem Pult' if pult_lut else 'nur Kamera-LUT'}, Zoom {z:.2f}", flush=True)
    return ziel


if __name__ == "__main__":
    for name, w in WAHL.items():
        w["pfad"] = str(finde(w["datei"]))
    (HIER / "broll_auswahl.json").write_text(json.dumps({n: {**w, "datei": w["pfad"]} for n, w in WAHL.items()}, ensure_ascii=False, indent=1), encoding="utf-8")
    sys.path.insert(0, str(HIER))
    import grafik
    import folien
    import importlib
    importlib.reload(folien)                       # nach dem Schreiben der Auswahl neu laden
    vis = grafik.ordne(grafik.loese(folien.VISUALS))
    for v in vis:
        if v["m"] != "broll" or (len(sys.argv) > 1 and v["name"] not in sys.argv[1:]):
            continue
        bilder = round((v["t1"] - v["t0"]) * FPS) + 2
        print(f"{v['name']}: {v['t0']:.2f}-{v['t1']:.2f} s, {bilder} Bilder")
        if "teile" in WAHL[v["name"]]:
            montage(v["name"], WAHL[v["name"]], v["t0"], v["t1"])
        else:
            import shutil
            shutil.copyfile(vorschau(v["name"], WAHL[v["name"]], bilder, pult_id(v["name"])), HF / "assets" / "broll" / f"{v['name']}.mp4")
