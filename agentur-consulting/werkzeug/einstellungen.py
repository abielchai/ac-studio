# -*- coding: utf-8 -*-
"""Einstellungen des Plugins agentur-consulting: alle Pfade an einer Stelle (nur Standardbibliothek).

Woher ein Wert kommt (das Erste, was gesetzt ist, gilt):
  1. Umgebungsvariable, z. B. AC_HEIM, AC_STUDIO, AC_STUDIO_PORT (Liste unten in UMGEBUNG)
  2. Einstellungsdatei ~/.config/agentur-consulting/einstellungen.json (anderer Ort: Umgebungsvariable AC_EINSTELLUNGEN)
  3. Standardwerte = die Pfade auf Abiels Firmen-Mac. Ohne Datei ändert sich dort also nichts.

In Texten darf „{heim}“ stehen, z. B. "{heim}/AC Studio"; das wird durch den Wert von `heim` ersetzt. „~“ wird zum Benutzerordner.

Anzeigen:  python3 einstellungen.py            (alle Werte und woher sie kommen)
           python3 einstellungen.py wert studio (nur ein Wert, für Skripte)
"""
import json
import os
import re
import sys
from pathlib import Path

DATEI_STANDARD = "~/.config/agentur-consulting/einstellungen.json"

STANDARD = {
    "heim": "~/Agentur Consulting",                              # Ergebnisse, Notizen, fertige Videos
    "arbeitskopie": "{heim}/Plugin",                             # Git-Repo des Plugins; das Stilbuch wird hier gelesen und geschrieben
    "studio": "{heim}/AC Studio",                                # AC Studio: daten/ (abnahme.json, broll.json, eingang.json) und cache/
    "studio_port": 8800,                                         # http://localhost:<port>
    "studio_label": "de.agentur-consulting.studio",              # Name des LaunchAgent (startet das Studio beim Anmelden)
    "python": "~/.venvs/ac/bin/python",                          # Python mit numpy, opencv, pillow, scipy, faster-whisper
    "platten": ["X10 PRO", "My Passport"],                       # SSD-Namen unter /Volumes, die der Start-Hook meldet
    "material": ["/Volumes/My Passport/Agentur Consulting",      # Arbeitsmaterial (Reels, Ads, YouTube, B-Roll, Referenzen)
                 "/Volumes/X10 PRO/Agentur Consulting"],
    "broll": "/Volumes/X10 PRO/B-Roll",                          # alle B-Roll-Clips
    "ac_speicher_platte": "/Volumes/X10 PRO/Agentur Consulting/.ac-speicher",  # Messungen von `ac`, wenn diese Platte da ist
    "ac_speicher": "~/Library/Caches/agentur-consulting/ac",     # sonst hier (und das übersetzte Vision-Programm)
    "memory": "",                                                # Claude-Memory für die Wissensseite im Studio; leer = aus `heim` ableiten
}

ERKLAERUNG = {
    "heim": "Hauptordner: Ergebnisse, Notizen, fertige Videos",
    "arbeitskopie": "Git-Arbeitskopie des Plugins; hier liest und schreibt der Skill feedback das Stilbuch",
    "studio": "Ordner des AC Studio (darin daten/ und cache/)",
    "studio_port": "Port des AC Studio (http://localhost:<port>)",
    "studio_label": "Name des LaunchAgent, der das AC Studio beim Anmelden startet",
    "python": "Python mit den Paketen für ac und die Skripte",
    "platten": "SSD-Namen unter /Volumes, die beim Sessionstart gemeldet werden (leer = keine)",
    "material": "Ordner mit Arbeitsmaterial (der erste vorhandene gilt)",
    "broll": "Ordner mit allen B-Roll-Clips",
    "ac_speicher_platte": "Zwischenspeicher der Messwerkzeuge auf einer Platte (nur wenn deren Ordner da ist; leer = nie)",
    "ac_speicher": "Zwischenspeicher der Messwerkzeuge auf dem Rechner",
    "memory": "Claude-Memory-Ordner, den das AC Studio als Wissen anzeigt (leer = aus heim ableiten)",
}

UMGEBUNG = {k: "AC_" + k.upper() for k in STANDARD}
UMGEBUNG["ac_speicher"] = "AC_SPEICHER_LOKAL"     # AC_SPEICHER bleibt wie bisher: erzwingt einen Ort, siehe ac/grund.py

_cache = {}


def datei() -> Path:
    return Path(os.path.expanduser(os.environ.get("AC_EINSTELLUNGEN") or DATEI_STANDARD))


def _aus_datei():
    p = datei()
    if not p.is_file():
        return {}, None
    try:
        d = json.loads(p.read_text(encoding="utf-8"))
        if not isinstance(d, dict):
            raise ValueError("kein JSON-Objekt")
        return {k: v for k, v in d.items() if k in STANDARD}, None
    except Exception as e:                       # kaputte Datei: Standardwerte nehmen und es sagen, nie abstürzen
        return {}, f"{p}: {e}"


def _umgebung(k):
    v = os.environ.get(UMGEBUNG[k])
    if v is None or v == "":
        return None
    if isinstance(STANDARD[k], list):
        return [t for t in v.split(":") if t]
    if isinstance(STANDARD[k], int):
        try:
            return int(v)
        except ValueError:
            return None
    return v


def roh(neu_laden=False):
    """Alle Werte (noch mit {heim}) und woher sie kommen: {schluessel: (wert, quelle)}."""
    if _cache and not neu_laden:
        return _cache["werte"]
    aus_datei, fehler = _aus_datei()
    werte = {}
    for k, std in STANDARD.items():
        v = _umgebung(k)
        if v is not None:
            werte[k] = (v, "Umgebung " + UMGEBUNG[k])
        elif k in aus_datei:
            werte[k] = (aus_datei[k], "Datei")
        else:
            werte[k] = (std, "Standard")
    _cache.update(werte=werte, fehler=fehler)
    return werte


def fehler():
    roh()
    return _cache.get("fehler")


def _pfad(text, heim):
    text = str(text).replace("{heim}", str(heim))
    return Path(os.path.expanduser(text))


def heim() -> Path:
    return Path(os.path.expanduser(str(roh()["heim"][0])))


def wert(k):
    """Ein Wert; Pfade als Path (mit {heim} und ~ aufgelöst), Listen von Pfaden als Liste von Path."""
    v = roh()[k][0]
    if k == "studio_port":
        try:
            return int(v)
        except (TypeError, ValueError):
            return STANDARD["studio_port"]
    if k in ("studio_label",):
        return str(v)
    if k == "platten":
        return [str(x) for x in (v or [])]
    if isinstance(v, list):
        return [_pfad(x, heim()) for x in v if x]
    if k == "memory" and not v:
        return Path.home() / ".claude" / "projects" / re.sub(r"[^A-Za-z0-9]", "-", str(heim())) / "memory"
    if k == "ac_speicher_platte" and not v:
        return None
    return _pfad(v, heim())


# Bequeme Namen für die Skripte
def arbeitskopie() -> Path: return wert("arbeitskopie")
def studio() -> Path: return wert("studio")
def studio_daten() -> Path: return wert("studio") / "daten"
def studio_cache() -> Path: return wert("studio") / "cache"
def port() -> int: return wert("studio_port")
def studio_url() -> str: return "http://localhost:%d" % port()
def broll() -> Path: return wert("broll")
def material(): return wert("material")


def plugin_quelle(wurzel=None) -> Path:
    """Wo das Plugin liegt, aus dem gelesen wird: die Arbeitskopie, wenn es sie gibt, sonst das installierte Plugin."""
    a = arbeitskopie() / "agentur-consulting"
    if (a / "stilbuch").is_dir():
        return a
    if wurzel:
        return Path(wurzel)
    if os.environ.get("CLAUDE_PLUGIN_ROOT"):
        return Path(os.environ["CLAUDE_PLUGIN_ROOT"])
    return Path(__file__).resolve().parent.parent


def ist_standard(k) -> bool:
    return roh()[k][1] == "Standard" or roh()[k][0] == STANDARD[k]


def abweichungen():
    """Werte, die vom Standard (Abiels Mac) abweichen: {schluessel: (standard_aufgeloest, jetzt)}."""
    out = {}
    for k in STANDARD:
        if not ist_standard(k):
            out[k] = roh()[k][0]
    return out


def anzeigen():
    z = ["Einstellungsdatei: %s (%s)" % (datei(), "vorhanden" if datei().is_file() else "fehlt, es gelten die Standardwerte")]
    if fehler():
        z.append("ACHTUNG, Datei nicht lesbar, Standardwerte genommen: " + fehler())
    for k in STANDARD:
        v, q = roh()[k]
        w = wert(k)
        w = [str(x) for x in w] if isinstance(w, list) else str(w)
        z.append("%-19s %s   [%s]" % (k, json.dumps(w, ensure_ascii=False) if isinstance(w, list) else w, q))
    return "\n".join(z)


if __name__ == "__main__":
    if len(sys.argv) >= 3 and sys.argv[1] == "wert":
        w = wert(sys.argv[2])
        print("\n".join(map(str, w)) if isinstance(w, list) else w)
    else:
        print(anzeigen())
