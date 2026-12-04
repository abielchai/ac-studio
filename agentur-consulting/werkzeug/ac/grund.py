# -*- coding: utf-8 -*-
"""Gemeinsame Teile von `ac`: Zwischenspeicher, Fingerabdruck, ffprobe/ffmpeg, Vision-Programm.

Zwischenspeicher (erste vorhandene Stelle gewinnt):
  1. Umgebungsvariable AC_SPEICHER
  2. Einstellung `ac_speicher_platte` (Standard /Volumes/X10 PRO/Agentur Consulting/.ac-speicher), wenn deren Ordner da ist
  3. Einstellung `ac_speicher` (Standard ~/Library/Caches/agentur-consulting/ac)
Einstellungen: werkzeug/einstellungen.py (~/.config/agentur-consulting/einstellungen.json).
Je Datei ein Ordner `<Name>-<Fingerabdruck>`. Der Fingerabdruck hängt nur am Inhalt (Größe + Anfang, Mitte, Ende der Datei),
deshalb findet `ac` die Messung auch nach Umbenennen oder Verschieben wieder.
"""
import hashlib
import json
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

HIER = Path(__file__).resolve().parent
sys.path.append(str(HIER.parent))
try:
    import einstellungen as E
    PLATTE = E.wert("ac_speicher_platte")                     # Standard: /Volumes/X10 PRO/Agentur Consulting/.ac-speicher
    LOKAL = E.wert("ac_speicher")                             # Standard: ~/Library/Caches/agentur-consulting/ac
except Exception:                                             # Einstellungen nicht ladbar: wie bisher
    PLATTE = Path("/Volumes/X10 PRO/Agentur Consulting/.ac-speicher")
    LOKAL = Path.home() / "Library/Caches/agentur-consulting/ac"


def speicher_wurzel() -> Path:
    if os.environ.get("AC_SPEICHER"):
        p = Path(os.environ["AC_SPEICHER"]).expanduser()
    elif PLATTE and PLATTE.parent.is_dir():
        p = PLATTE
    else:
        p = LOKAL
    p.mkdir(parents=True, exist_ok=True)
    return p


def fingerabdruck(datei: Path) -> str:
    n = datei.stat().st_size
    h = hashlib.sha1(str(n).encode())
    stueck = 1 << 20
    with open(datei, "rb") as f:
        for pos in (0, max(0, n // 2 - stueck // 2), max(0, n - stueck)):
            f.seek(pos)
            h.update(f.read(stueck))
    return h.hexdigest()[:12]


def ordner(datei: Path) -> Path:
    """Speicherordner einer Datei; legt ihn an und merkt sich, woher die Datei kam."""
    datei = Path(datei).expanduser().resolve()
    if not datei.is_file():
        sys.exit(f"Datei nicht gefunden: {datei}")
    fp = fingerabdruck(datei)
    wurzel = speicher_wurzel()
    treffer = list(wurzel.glob(f"*-{fp}"))
    o = treffer[0] if treffer else wurzel / f"{datei.stem[:40]}-{fp}"
    o.mkdir(exist_ok=True)
    info = o / "info.json"
    alt = json.loads(info.read_text()) if info.exists() else {}
    pfade = alt.get("pfade", [])
    if str(datei) not in pfade:
        pfade.append(str(datei))
    alt.update({"fingerabdruck": fp, "pfade": pfade, "zuletzt": time.strftime("%Y-%m-%d %H:%M")})
    info.write_text(json.dumps(alt, ensure_ascii=False, indent=1))
    return o


def lade(o: Path, name: str):
    p = o / name
    return json.loads(p.read_text()) if p.exists() else None


def sichere(o: Path, name: str, daten) -> Path:
    p = o / name
    tmp = p.with_suffix(".tmp")
    tmp.write_text(json.dumps(daten, ensure_ascii=False, separators=(",", ":")))
    tmp.replace(p)
    return p


def pruefe_programme():
    fehlt = [p for p in ("ffmpeg", "ffprobe") if not shutil.which(p)]
    if fehlt:
        sys.exit("Es fehlt: " + ", ".join(fehlt) + " (brew install ffmpeg)")


def eckdaten(datei: Path) -> dict:
    """Breite/Höhe wie angezeigt (Drehung schon eingerechnet), fps, Dauer, Ton ja/nein."""
    pruefe_programme()
    r = subprocess.run(["ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", str(datei)],
                       capture_output=True, text=True)
    if r.returncode:
        sys.exit(f"ffprobe kann die Datei nicht lesen: {datei}\n{r.stderr[:300]}")
    j = json.loads(r.stdout)
    v = next((s for s in j["streams"] if s.get("codec_type") == "video"), None)
    a = next((s for s in j["streams"] if s.get("codec_type") == "audio"), None)
    dauer = float(j["format"].get("duration") or (v or a or {}).get("duration") or 0)
    e = {"dauer": round(dauer, 3), "ton": a is not None, "video": v is not None}
    if v:
        w, h = int(v["width"]), int(v["height"])
        dreh = 0
        for sd in v.get("side_data_list", []) or []:
            if "rotation" in sd:
                dreh = int(sd["rotation"])
        dreh = int(v.get("tags", {}).get("rotate", dreh))
        if abs(dreh) % 180 == 90:
            w, h = h, w
        z, n = (v.get("avg_frame_rate") or v.get("r_frame_rate") or "0/1").split("/")
        e.update({"breite": w, "hoehe": h, "fps": round(int(z) / int(n), 3) if int(n) else 0,
                  "codec": v.get("codec_name"), "transfer": v.get("color_transfer")})
    return e


def vision_programm() -> Path:
    """Übersetzt vision.swift beim ersten Aufruf (und nach jeder Änderung) nach ~/Library/Caches/…/bin."""
    quelle = HIER / "vision.swift"
    kennung = hashlib.sha1(quelle.read_bytes()).hexdigest()[:10]
    binr = LOKAL / "bin" / f"ac_vision-{kennung}"
    if not binr.exists():
        if not shutil.which("swiftc"):
            sys.exit("swiftc fehlt (xcode-select --install). Das Gesichts- und Schriftmessen braucht macOS mit Swift.")
        binr.parent.mkdir(parents=True, exist_ok=True)
        for alt in binr.parent.glob("ac_vision-*"):
            alt.unlink()
        print("Übersetze das Vision-Programm (einmalig) …", file=sys.stderr)
        r = subprocess.run(["swiftc", "-O", str(quelle), "-o", str(binr)], capture_output=True, text=True)
        if r.returncode:
            sys.exit("swiftc ist fehlgeschlagen:\n" + r.stderr[-1500:])
    return binr


def vision_lauf(datei: Path, art: str, fps: float, lang: int, filter_extra: str = "", fortschritt=None):
    """Lässt ffmpeg Bilder mit `fps` liefern (lange Seite = `lang` px) und Vision auswerten. Gibt (Liste je Bild, Breite, Höhe)."""
    e = eckdaten(datei)
    if not e.get("video"):
        sys.exit("Die Datei hat kein Bild.")
    w, h = e["breite"], e["hoehe"]
    if w >= h:
        bw, bh = lang, round(lang * h / w / 2) * 2
    else:
        bw, bh = round(lang * w / h / 2) * 2, lang
    vf = f"fps={fps},scale={bw}:{bh}:flags=bilinear" + (("," + filter_extra) if filter_extra else "")
    binr = vision_programm()
    for hw in (["-hwaccel", "videotoolbox"], []):
        ff = subprocess.Popen(["ffmpeg", "-v", "error", *hw, "-i", str(datei), "-an", "-vf", vf,
                               "-pix_fmt", "rgb0", "-f", "rawvideo", "-"], stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        vi = subprocess.Popen([str(binr), art, str(bw), str(bh)], stdin=ff.stdout, stdout=subprocess.PIPE, text=True)
        ff.stdout.close()
        bilder = []
        erwartet = max(1, int(e["dauer"] * fps))
        for zeile in vi.stdout:
            bilder.append(json.loads(zeile))
            if fortschritt and len(bilder) % 50 == 0:
                fortschritt(len(bilder), erwartet)
        vi.wait()
        ff.wait()
        if bilder or not hw:
            if ff.returncode and not bilder:
                sys.exit("ffmpeg konnte die Datei nicht dekodieren:\n" + ff.stderr.read().decode(errors="replace")[-800:])
            return bilder, bw, bh
    return [], bw, bh


def fortschritt_zeiger(name: str):
    t0 = time.time()

    def f(n, gesamt):
        print(f"\r{name}: {n}/{gesamt} Bilder, {time.time() - t0:.0f} s", end="", file=sys.stderr, flush=True)
    return f


def zeit(t: float) -> str:
    """Sekunden als m:ss.s"""
    return f"{int(t // 60)}:{t % 60:04.1f}"
