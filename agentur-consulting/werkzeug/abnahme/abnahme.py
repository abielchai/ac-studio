#!/usr/bin/env python3
"""Abnahme: fertige Videos eintragen, Kommentare sammeln, auf „Fertig kommentiert“ warten.

Daten:  <studio>/daten/abnahme.json  (Liste von Videos, je Video eine Version; Standard ~/Agentur Consulting/AC Studio/daten)
Seite:  http://localhost:<port>/abnahme  (Standard 8800; das AC Studio bindet dieses Modul ein; die Seite liegt in ./seite)
Pfade und Port: werkzeug/einstellungen.py (~/.config/agentur-consulting/einstellungen.json)

Befehle:
  abnahme.py neu --datei <video> --titel "<Titel>" --art ad|shortform|longform --version v31 [--projekt <ordner>] [--pruefung "<text>"]
  abnahme.py liste                      alle Videos mit Status
  abnahme.py offen                      unbearbeitete Kommentare (JSON)
  abnahme.py warte <id> [--minuten 480] blockiert, bis auf der Seite „Fertig kommentiert“ gedrückt wurde; gibt die Kommentare aus
  abnahme.py antwort <id> <kommentar-id> "<was daraus wurde>"
  abnahme.py status <id> neu|kommentiert|in-arbeit|abgenommen
Nur Standardbibliothek; ffmpeg/ffprobe für Vorschaubild und Abspiel-Fassung.
"""
import argparse, fcntl, json, os, re, secrets, shutil, subprocess, sys, time
from contextlib import contextmanager
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parent.parent))
try:                                     # Pfade aus den Einstellungen; Standard = Abiels Mac
    import einstellungen as _E
    _DATEN, _CACHE, _URL = _E.studio_daten(), _E.studio_cache(), _E.studio_url()
except Exception:                        # Einstellungen nicht ladbar (z. B. ältere Studio-Kopie): wie bisher
    _DATEN = Path.home() / "Agentur Consulting" / "AC Studio" / "daten"
    _CACHE = _DATEN.parent / "cache"
    _URL = "http://localhost:8800"
DATEI = Path(os.environ.get("AC_ABNAHME_DATEI", _DATEN / "abnahme.json"))
CACHE = Path(os.environ.get("AC_ABNAHME_CACHE", _CACHE / "abnahme"))
SEITE = Path(__file__).resolve().parent / "seite"
URL = _URL + "/abnahme"
FFMPEG = shutil.which("ffmpeg") or "/opt/homebrew/bin/ffmpeg"
FFPROBE = shutil.which("ffprobe") or "/opt/homebrew/bin/ffprobe"
STATUS = ("neu", "kommentiert", "in-arbeit", "abgenommen")
ARTEN = ("ad", "shortform", "longform")


def jetzt():
    return time.strftime("%Y-%m-%dT%H:%M:%S")


@contextmanager
def gesperrt():
    """Seite (Server) und Befehle schreiben dieselbe Datei: immer unter Dateisperre lesen und schreiben."""
    DATEI.parent.mkdir(parents=True, exist_ok=True)
    with open(str(DATEI) + ".lock", "w") as l:
        fcntl.flock(l, fcntl.LOCK_EX)
        try:
            yield
        finally:
            fcntl.flock(l, fcntl.LOCK_UN)


def _lies():
    try:
        d = json.loads(DATEI.read_text(encoding="utf-8"))
        return d if isinstance(d, list) else []
    except Exception:
        return []


def _schreib(liste):
    tmp = DATEI.with_suffix(".tmp")
    tmp.write_text(json.dumps(liste, ensure_ascii=False, indent=1), encoding="utf-8")
    os.replace(tmp, DATEI)


def liste():
    with gesperrt():
        return _lies()


def finde(liste_, vid):
    for v in liste_:
        if v.get("id") == vid:
            return v
    raise KeyError("Video nicht gefunden: %s" % vid)


def gruppe_von(titel):
    s = re.sub(r"[^a-z0-9]+", "-", titel.lower().replace("ä", "ae").replace("ö", "oe").replace("ü", "ue").replace("ß", "ss"))
    return s.strip("-") or "video"


# ---------------------------------------------------------------- Medien
def messen(p):
    r = subprocess.run([FFPROBE, "-v", "error", "-select_streams", "v:0", "-show_entries",
                        "stream=codec_name,width,height,r_frame_rate:stream_tags=rotate:format=duration", "-of", "json", str(p)],
                       capture_output=True, text=True)
    try:
        d = json.loads(r.stdout)
        s = d["streams"][0]
        a, b = s.get("r_frame_rate", "30/1").split("/")
        return {"dauer": round(float(d["format"]["duration"]), 3), "breite": s.get("width"), "hoehe": s.get("height"),
                "fps": round(float(a) / float(b or 1), 3), "codec": s.get("codec_name")}
    except Exception:
        return {}


def poster(v):
    ziel = CACHE / ("%s.jpg" % v["id"])
    if not ziel.exists() and Path(v.get("abspielen") or v["datei"]).exists():
        CACHE.mkdir(parents=True, exist_ok=True)
        t = min(1.5, (v.get("dauer") or 3) * 0.2)
        subprocess.run([FFMPEG, "-y", "-v", "error", "-ss", str(t), "-i", v.get("abspielen") or v["datei"], "-frames:v", "1",
                        "-vf", "scale='min(720,iw)':-2", "-q:v", "3", str(ziel)], capture_output=True)
    return ziel


def abspielbar(datei, vid, m):
    """Der Browser spielt H.264/HEVC in MP4/MOV. ProRes & Co. bekommen eine Abspiel-Fassung im Cache."""
    if Path(datei).suffix.lower() in (".mp4", ".m4v", ".mov") and m.get("codec") in ("h264", "hevc"):
        return datei
    CACHE.mkdir(parents=True, exist_ok=True)
    ziel = CACHE / ("%s.mp4" % vid)
    if not ziel.exists():
        tmp = ziel.with_suffix(".teil.mp4")
        r = subprocess.run([FFMPEG, "-y", "-v", "error", "-i", str(datei), "-map", "0:v:0", "-map", "0:a:0?",
                            "-c:v", "h264_videotoolbox", "-b:v", "8M", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k",
                            "-movflags", "+faststart", str(tmp)], capture_output=True, text=True)
        if r.returncode != 0:
            raise RuntimeError("Abspiel-Fassung fehlgeschlagen: " + r.stderr[-300:])
        os.replace(tmp, ziel)
    return str(ziel)


# ---------------------------------------------------------------- Aktionen
def neu(datei, titel, art, version, projekt=None, pruefung=None, gruppe=None):
    datei = str(Path(datei).expanduser().resolve())
    if not Path(datei).is_file():
        raise SystemExit("Datei fehlt: %s" % datei)
    if art not in ARTEN:
        raise SystemExit("art muss %s sein" % "/".join(ARTEN))
    m = messen(datei)
    g = gruppe or gruppe_von(titel)
    vid = "%s-%s-%s" % (g, re.sub(r"[^A-Za-z0-9]+", "", version) or "v", secrets.token_hex(2))
    v = {"id": vid, "gruppe": g, "titel": titel, "art": art, "version": version, "datei": datei,
         "projekt": str(Path(projekt).expanduser()) if projekt else None, "erstellt": jetzt(), "status": "neu",
         "pruefung": pruefung or "", "kommentare": [], "fertig_um": None, **m}
    v["abspielen"] = abspielbar(datei, vid, m)
    with gesperrt():
        l = _lies()
        vorg = [x for x in l if x.get("gruppe") == g]
        v["vorgaenger"] = vorg[-1]["id"] if vorg else None
        l.append(v)
        _schreib(l)
    poster(v)
    return v


def kommentar(vid, von, t, text, bis=None, alle=False):
    k = {"id": secrets.token_hex(3), "von": von or "Abiel", "t": round(float(t), 3), "bis": round(float(bis), 3) if bis not in (None, "") else None,
         "text": text.strip(), "alle": bool(alle), "zeit": jetzt(), "erledigt": None}
    if not k["text"]:
        raise ValueError("leerer Kommentar")
    with gesperrt():
        l = _lies(); v = finde(l, vid)
        v.setdefault("kommentare", []).append(k)
        v["kommentare"].sort(key=lambda x: x["t"])
        _schreib(l)
    return k


def kommentar_weg(vid, kid):
    with gesperrt():
        l = _lies(); v = finde(l, vid)
        v["kommentare"] = [k for k in v.get("kommentare", []) if not (k["id"] == kid and not k.get("erledigt"))]
        _schreib(l)


def antwort(vid, kid, text):
    with gesperrt():
        l = _lies(); v = finde(l, vid)
        for k in v.get("kommentare", []):
            if k["id"] == kid:
                k["erledigt"] = text
                k["erledigt_um"] = jetzt()
        if all(k.get("erledigt") for k in v.get("kommentare", [])) and v.get("status") in ("kommentiert", "in-arbeit"):
            v["status"] = "in-arbeit"
        _schreib(l)


def status(vid, s):
    if s not in STATUS:
        raise ValueError("Status: " + "/".join(STATUS))
    with gesperrt():
        l = _lies(); v = finde(l, vid)
        v["status"] = s
        if s == "kommentiert":
            v["fertig_um"] = jetzt()
        if s == "abgenommen":
            v["abgenommen_um"] = jetzt()
        _schreib(l)
    return v


def offen():
    out = []
    for v in liste():
        ks = [k for k in v.get("kommentare", []) if not k.get("erledigt")]
        if ks:
            out.append({"id": v["id"], "titel": v["titel"], "version": v["version"], "art": v["art"], "status": v["status"],
                        "datei": v["datei"], "projekt": v.get("projekt"), "kommentare": ks})
    return out


def zeit(t):
    return "%d:%05.2f" % (t // 60, t % 60)


def als_text(v):
    z = ["%s %s (%s)" % (v["titel"], v["version"], v["art"])]
    for k in v.get("kommentare", []):
        if k.get("erledigt"):
            continue
        b = "–" + zeit(k["bis"]) if k.get("bis") is not None else ""
        z.append("%s%s  %s%s  [%s, id %s]" % (zeit(k["t"]), b, "[gilt für alle] " if k.get("alle") else "", k["text"], k["von"], k["id"]))
    return "\n".join(z)


def warte(vid, minuten=480):
    """Blockiert, bis „Fertig kommentiert“ (fertig_um neuer als der Start) oder „Abnehmen“ kommt."""
    start = jetzt()
    ende = time.time() + minuten * 60
    while time.time() < ende:
        v = finde(liste(), vid)
        if v.get("status") == "abgenommen":
            print("ABGENOMMEN: %s %s" % (v["titel"], v["version"]))
            return 0
        if v.get("fertig_um") and v["fertig_um"] >= start:
            print("FERTIG KOMMENTIERT\n" + als_text(v))
            return 0
        time.sleep(3)
    print("Zeit abgelaufen, noch nichts kommentiert.")
    return 2


# ---------------------------------------------------------------- für den Server (AC Studio)
def api_liste():
    return liste()


def api_aktion(d):
    a = d.get("aktion")
    if a == "kommentar":
        return kommentar(d["id"], d.get("von"), d.get("t", 0), d.get("text", ""), d.get("bis"), d.get("alle"))
    if a == "kommentar_weg":
        kommentar_weg(d["id"], d["kid"]); return {"ok": True}
    if a == "fertig":
        return status(d["id"], "kommentiert")
    if a == "abnehmen":
        return status(d["id"], "abgenommen")
    if a == "zurueck":
        return status(d["id"], "neu")
    raise ValueError("unbekannte Aktion")


def video_pfad(vid):
    v = finde(liste(), vid)
    return Path(v.get("abspielen") or v["datei"])


def poster_pfad(vid):
    return poster(finde(liste(), vid))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    s = ap.add_subparsers(dest="befehl", required=True)
    n = s.add_parser("neu"); n.add_argument("--datei", required=True); n.add_argument("--titel", required=True)
    n.add_argument("--art", required=True, choices=ARTEN); n.add_argument("--version", required=True)
    n.add_argument("--projekt"); n.add_argument("--pruefung"); n.add_argument("--gruppe")
    s.add_parser("liste"); s.add_parser("offen")
    w = s.add_parser("warte"); w.add_argument("id"); w.add_argument("--minuten", type=float, default=480)
    an = s.add_parser("antwort"); an.add_argument("id"); an.add_argument("kid"); an.add_argument("text")
    st = s.add_parser("status"); st.add_argument("id"); st.add_argument("status", choices=STATUS)
    a = ap.parse_args()
    if a.befehl == "neu":
        v = neu(a.datei, a.titel, a.art, a.version, a.projekt, a.pruefung, a.gruppe)
        print(json.dumps({"id": v["id"], "url": "%s#/v/%s" % (URL, v["id"]), "dauer": v.get("dauer")}, ensure_ascii=False))
    elif a.befehl == "liste":
        for v in liste():
            print("%-34s %-11s %-10s %3d Kommentare  %s %s" % (v["id"], v["status"], v["art"], len(v.get("kommentare", [])), v["titel"], v["version"]))
    elif a.befehl == "offen":
        print(json.dumps(offen(), ensure_ascii=False, indent=1))
    elif a.befehl == "warte":
        sys.exit(warte(a.id, a.minuten))
    elif a.befehl == "antwort":
        antwort(a.id, a.kid, a.text); print("ok")
    elif a.befehl == "status":
        status(a.id, a.status); print("ok")


if __name__ == "__main__":
    main()
