#!/usr/bin/env python3
"""Grafik-Werkbank: eine HyperFrames-Grafik live im Browser prüfen, bevor sie gerendert und in Resolve getauscht wird.

Daten:  <studio>/daten/werkbank.json   Seite: http://localhost:<port>/werkbank  (das AC Studio bindet dieses Modul ein)

Eine Grafik = ein HyperFrames-Ordner (index.html mit window.__timelines["main"]). Die Seite spult die GSAP-Zeitleiste und die
eingebetteten <video>-Clips selbst, deshalb muss nichts gerendert werden. Optional liegt eine Unterlage darunter (Proxy der echten
Stelle, z. B. Cam A/B), damit man die Grafik über dem Bild sieht, über dem sie später liegt.

Regler:
  allgemein (jede Grafik)  versatz (Bilder), tempo, x, y, groesse  -> beim Einsetzen anwenden (Lage/Zeit) bzw. beim Rendern (tempo)
  eigene (je Grafik)       die Komposition setzt window.__regler = [{k, name, min, max, schritt, wert}] und liest ihre Werte aus
                           ?werte={"k": wert, …} (siehe Bausteine). Ändert man sie, lädt die Seite die Grafik mit den neuen Werten.

Befehle:
  werkbank.py neu <hf-ordner> [--name ""] [--projekt ""] [--unterlage <video> --ab <sek>] [--fps 29.97]
  werkbank.py liste                      alle Grafiken mit Status
  werkbank.py zeige <id>                 Kommentare und Reglerwerte (JSON) – das liest Claude vor dem Rendern
  werkbank.py warte <id> [--minuten 480] blockiert bis „Fertig kommentiert“ oder „Passt“
  werkbank.py status <id> offen|kommentiert|passt|gerendert
  werkbank.py weg <id>                   Eintrag entfernen (Dateien bleiben)
Nur Standardbibliothek.
"""
import argparse, fcntl, json, os, re, secrets, sys, time
from contextlib import contextmanager
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parent.parent))
try:
    import einstellungen as _E
    _DATEN, _URL = _E.studio_daten(), _E.studio_url()
except Exception:
    _DATEN = Path.home() / "Agentur Consulting" / "AC Studio" / "daten"
    _URL = "http://localhost:8800"
DATEI = Path(os.environ.get("AC_WERKBANK_DATEI", _DATEN / "werkbank.json"))
EINGANG = DATEI.parent / "eingang.json"
SEITE = Path(__file__).resolve().parent / "seite"
URL = _URL + "/werkbank"
STATUS = ("offen", "kommentiert", "passt", "gerendert")
ALLGEMEIN = [
    {"k": "versatz", "name": "Zeitpunkt (Bilder)", "min": -45, "max": 45, "schritt": 1, "wert": 0},
    {"k": "tempo", "name": "Tempo", "min": 0.5, "max": 1.6, "schritt": 0.05, "wert": 1},
    {"k": "x", "name": "Position x (px)", "min": -400, "max": 400, "schritt": 2, "wert": 0},
    {"k": "y", "name": "Position y (px)", "min": -300, "max": 300, "schritt": 2, "wert": 0},
    {"k": "groesse", "name": "Größe", "min": 0.6, "max": 1.4, "schritt": 0.01, "wert": 1},
]


def jetzt():
    return time.strftime("%Y-%m-%dT%H:%M:%S")


@contextmanager
def gesperrt(datei=None):
    datei = Path(datei or DATEI)
    datei.parent.mkdir(parents=True, exist_ok=True)
    with open(str(datei) + ".lock", "w") as l:
        fcntl.flock(l, fcntl.LOCK_EX)
        try:
            yield
        finally:
            fcntl.flock(l, fcntl.LOCK_UN)


def _lies(datei=None, ersatz=None):
    try:
        return json.loads(Path(datei or DATEI).read_text(encoding="utf-8"))
    except Exception:
        return {"grafiken": []} if ersatz is None else ersatz


def _schreib(d, datei=None):
    p = Path(datei or DATEI)
    tmp = p.with_suffix(p.suffix + ".tmp")
    tmp.write_text(json.dumps(d, ensure_ascii=False, indent=1), encoding="utf-8")
    os.replace(tmp, p)


def _finde(d, gid):
    for g in d["grafiken"]:
        if g["id"] == gid:
            return g
    raise KeyError(f"unbekannte Grafik {gid}")


def dauer_aus_html(index):
    import re
    m = re.search(r'data-composition-id="main"[^>]*data-duration="([\d.]+)"|data-duration="([\d.]+)"[^>]*data-composition-id="main"',
                  Path(index).read_text(encoding="utf-8", errors="ignore"))
    return float(m.group(1) or m.group(2)) if m else None


def neu(ordner, name="", projekt="", unterlage="", ab=0.0, fps=30000 / 1001):
    ordner = Path(ordner).expanduser().resolve()
    if not (ordner / "index.html").is_file():
        raise ValueError(f"{ordner} hat keine index.html")
    if unterlage and not Path(unterlage).is_file():
        raise ValueError(f"Unterlage fehlt: {unterlage}")
    kurz = re.sub(r"[^a-z0-9]+", "-", (name or ordner.name).lower().translate(str.maketrans("äöüß", "aous"))).strip("-")[:40]
    g = {"id": f"{kurz}-{secrets.token_hex(2)}", "name": name or ordner.name,
         "projekt": projekt, "ordner": str(ordner), "unterlage": str(Path(unterlage).resolve()) if unterlage else "",
         "unterlage_ab": float(ab), "fps": float(fps), "dauer": dauer_aus_html(ordner / "index.html"),
         "werte": {}, "kommentare": [], "status": "offen", "erstellt": jetzt(), "fertig_um": None}
    with gesperrt():
        d = _lies()
        d["grafiken"].insert(0, g)
        _schreib(d)
    return g


def datei_pfad(gid, rest):
    """Datei aus dem HyperFrames-Ordner einer Grafik (nur innerhalb des Ordners)."""
    g = _finde(_lies(), gid)
    basis = Path(g["ordner"]).resolve()
    p = Path(os.path.normpath(str(basis / (rest or "index.html"))))
    if not str(p).startswith(str(basis)):
        raise KeyError("außerhalb")
    return p


def unterlage_pfad(gid):
    g = _finde(_lies(), gid)
    if not g.get("unterlage"):
        raise KeyError("keine Unterlage")
    return Path(g["unterlage"])


def api_liste():
    return {"grafiken": _lies()["grafiken"], "allgemein": ALLGEMEIN}


def _eingang(text):
    """Nachricht an Claude über den AC-Studio-Eingang (den liest der Skill feedback)."""
    with gesperrt(EINGANG):
        liste = _lies(EINGANG, [])
        liste.insert(0, {"id": "%d" % (time.time() * 1000), "text": text, "art": "werkbank",
                         "zeit": time.strftime("%Y-%m-%d %H:%M"), "erledigt": False})
        _schreib(liste, EINGANG)


def api_aktion(a):
    art, gid = a.get("aktion"), a.get("id")
    with gesperrt():
        d = _lies()
        g = _finde(d, gid)
        if art == "kommentar":
            text = (a.get("text") or "").strip()
            if not text:
                raise ValueError("leerer Kommentar")
            g["kommentare"].append({"id": secrets.token_hex(3), "t": round(float(a.get("t", 0)), 3),
                                    "bild": int(round(float(a.get("t", 0)) * g["fps"])), "text": text, "zeit": jetzt(), "erledigt": False})
        elif art == "kommentar_weg":
            g["kommentare"] = [k for k in g["kommentare"] if k["id"] != a.get("kid")]
        elif art == "werte":
            w = a.get("werte") or {}
            g["werte"] = {k: v for k, v in w.items() if isinstance(v, (int, float, str))}
        elif art in ("fertig", "passt"):
            g["status"] = "kommentiert" if art == "fertig" else "passt"
            g["fertig_um"] = jetzt()
        else:
            raise ValueError(f"unbekannte Aktion {art}")
        _schreib(d)
    if art in ("fertig", "passt"):
        offen = [k for k in g["kommentare"] if not k.get("erledigt")]
        werte = ", ".join(f"{k}={v}" for k, v in g["werte"].items() if v not in (0, 1, "0", "1")) or "unverändert"
        _eingang(f"Werkbank „{g['name']}“ ({g['id']}): {'Passt – rendern und einsetzen' if art == 'passt' else 'Fertig kommentiert'}. "
                 f"{len(offen)} Kommentar(e), Regler: {werte}. Details: werkbank.py zeige {g['id']}")
    return g


def warte(gid, minuten=480):
    start = jetzt()
    ende = time.time() + minuten * 60
    while time.time() < ende:
        g = _finde(_lies(), gid)
        if g.get("fertig_um") and g["fertig_um"] >= start:
            return g
        time.sleep(3)
    raise TimeoutError("niemand hat kommentiert")


def main():
    ap = argparse.ArgumentParser(description="Grafik-Werkbank")
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("neu"); p.add_argument("ordner"); p.add_argument("--name", default=""); p.add_argument("--projekt", default="")
    p.add_argument("--unterlage", default=""); p.add_argument("--ab", type=float, default=0.0); p.add_argument("--fps", type=float, default=30000 / 1001)
    sub.add_parser("liste")
    for c in ("zeige", "weg"):
        sub.add_parser(c).add_argument("id")
    p = sub.add_parser("warte"); p.add_argument("id"); p.add_argument("--minuten", type=float, default=480)
    p = sub.add_parser("status"); p.add_argument("id"); p.add_argument("status", choices=STATUS)
    a = ap.parse_args()
    if a.cmd == "neu":
        g = neu(a.ordner, a.name, a.projekt, a.unterlage, a.ab, a.fps)
        print(f"{g['id']}\n{URL}#{g['id']}")
    elif a.cmd == "liste":
        for g in _lies()["grafiken"]:
            print(f"{g['id']:<36} {g['status']:<12} {len(g['kommentare'])} Komm.  {g['projekt']}  {g['name']}")
    elif a.cmd == "zeige":
        print(json.dumps(_finde(_lies(), a.id), ensure_ascii=False, indent=1))
    elif a.cmd == "warte":
        print(json.dumps(warte(a.id, a.minuten), ensure_ascii=False, indent=1))
    elif a.cmd == "status":
        with gesperrt():
            d = _lies(); _finde(d, a.id)["status"] = a.status; _schreib(d)
        print("ok")
    elif a.cmd == "weg":
        with gesperrt():
            d = _lies(); d["grafiken"] = [g for g in d["grafiken"] if g["id"] != a.id]; _schreib(d)
        print("entfernt")


if __name__ == "__main__":
    main()
