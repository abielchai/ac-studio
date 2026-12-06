#!/usr/bin/env python3
"""Abnahme: fertige Videos eintragen, Kommentare sammeln, auf „Fertig kommentiert“ warten.

Daten:  <studio>/daten/abnahme.json  (Liste von Videos, je Video eine Version; Standard ~/Agentur Consulting/AC Studio/daten)
Seite:  http://localhost:<port>/abnahme  (Standard 8800; das AC Studio bindet dieses Modul ein; die Seite liegt in ./seite)
Pfade und Port: werkzeug/einstellungen.py (~/.config/agentur-consulting/einstellungen.json)

Befehle:
  abnahme.py neu --datei <video> --titel "<Titel>" --art ad|shortform|longform --version v31 [--projekt <ordner>] [--pruefung "<text>"]
                 [--geaendert "36-41,49-57"]   ohne: Änderungen gegenüber der Vorversion werden aus dem Bild berechnet
  abnahme.py aenderungen <id> [--geaendert "36-41,49-57"]   geänderte Abschnitte (neu) berechnen oder von Hand setzen
  abnahme.py weg <id>                   Eintrag entfernen (nur für Tests/Fehleinträge; das Video selbst bleibt)
  abnahme.py liste                      alle Videos mit Status
  abnahme.py offen                      unbearbeitete Kommentare (JSON)
  abnahme.py warte <id> [--minuten 480] blockiert, bis auf der Seite „Fertig kommentiert“ gedrückt wurde; gibt die Kommentare aus
  abnahme.py antwort <id> <kommentar-id> "<was daraus wurde>"
  abnahme.py status <id> neu|kommentiert|in-arbeit|abgenommen
Nur Standardbibliothek; ffmpeg/ffprobe für Vorschaubild und Abspiel-Fassung.
"""
import argparse, base64, fcntl, json, os, re, secrets, shutil, subprocess, sys, time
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
    if v.get("vorhaben"):                       # noch kein Export: Bild eines anderen Videos (poster_von) oder keins
        try:
            return poster(finde(_lies(), v["poster_von"])) if v.get("poster_von") else CACHE / "-kein-bild-"
        except KeyError:
            return CACHE / "-kein-bild-"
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


# ---------------------------------------------------------------- geänderte Abschnitte gegenüber der Vorversion
def _graubilder(pfad, fps, w=96, h=54):
    r = subprocess.run([FFMPEG, "-v", "error", "-i", str(pfad), "-an", "-vf", "fps=%g,scale=%d:%d:flags=area,format=gray" % (fps, w, h),
                        "-f", "rawvideo", "-"], capture_output=True)
    n = w * h
    return [r.stdout[i:i + n] for i in range(0, len(r.stdout) - n + 1, n)]


def berechne_aenderungen(neu_pfad, alt_pfad, dauer=None):
    """Abschnitte [[t0, t1], …] in s, in denen sich das Bild gegenüber der Vorversion sichtbar unterscheidet.
    Beide Videos klein und grau, je Bild Anteil der Pixel mit deutlichem Unterschied; kurze Lücken (< 0,6 s) werden geschlossen,
    Funken unter 0,2 s verworfen. Gleiche Länge vorausgesetzt (sonst None: verschobener Schnitt lässt alles danach „geändert“ aussehen)."""
    ma, mb = messen(neu_pfad), messen(alt_pfad)
    if not ma or not mb or abs(ma["dauer"] - mb["dauer"]) > 0.25:
        return None
    fps = 10 if ma["dauer"] <= 300 else 4
    a, b = _graubilder(neu_pfad, fps), _graubilder(alt_pfad, fps)
    n = min(len(a), len(b))
    if not n:
        return None
    an = []
    for i in range(n):
        x, y = a[i], b[i]
        d = sum(1 for p, q in zip(x, y) if abs(p - q) > 18)
        an.append(d / len(x) > 0.004)
    stuecke, start = [], None
    for i, j in enumerate(an + [False]):
        if j and start is None: start = i
        if not j and start is not None: stuecke.append([start / fps, i / fps]); start = None
    zus = []
    for t0, t1 in stuecke:
        if zus and t0 - zus[-1][1] < 0.6: zus[-1][1] = t1
        else: zus.append([t0, t1])
    ende = dauer or ma["dauer"]
    return [[round(max(0, t0 - 0.5 / fps), 2), round(min(ende, t1 + 0.5 / fps), 2)] for t0, t1 in zus if t1 - t0 >= 0.2]


def lies_abschnitte(text):
    out = []
    for teil in re.split(r"[,;\s]+", text.strip()):
        if not teil: continue
        a, _, b = teil.partition("-")
        zu_s = lambda z: sum(float(x) * 60 ** i for i, x in enumerate(reversed(z.split(":"))))
        out.append([round(zu_s(a), 2), round(zu_s(b or a), 2)])
    return out


def aenderungen(vid, geaendert=None):
    """Feld „geaendert“ setzen: von Hand (Text „36-41,0:49-0:57“) oder aus dem Bildvergleich mit dem Vorgänger."""
    l = liste(); v = finde(l, vid)
    vorg = next((x for x in l if x.get("id") == v.get("vorgaenger")), None)
    if geaendert:
        ab, wie = lies_abschnitte(geaendert), "von Hand"
    elif vorg:
        ab, wie = berechne_aenderungen(v.get("abspielen") or v["datei"], vorg.get("abspielen") or vorg["datei"], v.get("dauer")), "Bildvergleich"
    else:
        ab, wie = None, "keine Vorversion"
    with gesperrt():
        l = _lies(); v = finde(l, vid)
        v["geaendert"] = ab
        v["geaendert_gegen"] = vorg["version"] if vorg else None
        v["geaendert_wie"] = wie if ab is not None else ("Länge anders, nicht verglichen" if vorg else wie)
        _schreib(l)
    return v


# ---------------------------------------------------------------- Zeichnung zu einem Kommentar
def zeichnung_bild(v, kid, t, png_b64):
    """Rote Striche (PNG mit Alpha aus der Seite) über das Videobild an der Kommentarzeit legen -> Pfad zum Ansehen (für Claude)."""
    ordner = CACHE / "zeichnung"; ordner.mkdir(parents=True, exist_ok=True)
    strich = ordner / ("%s-%s-strich.png" % (v["id"], kid)); ziel = ordner / ("%s-%s.png" % (v["id"], kid))
    roh = png_b64.split(",", 1)[-1]
    strich.write_bytes(base64.b64decode(roh))
    r = subprocess.run([FFMPEG, "-y", "-v", "error", "-ss", "%.3f" % max(0, t), "-i", v.get("abspielen") or v["datei"], "-i", str(strich),
                        "-filter_complex", "[0:v]scale='min(1600,iw)':-2[b];[1:v][b]scale2ref[s][b2];[b2][s]overlay=format=auto",
                        "-frames:v", "1", str(ziel)], capture_output=True, text=True)
    return str(ziel) if r.returncode == 0 and ziel.exists() else str(strich)


# ---------------------------------------------------------------- Aktionen
def neu(datei, titel, art, version, projekt=None, pruefung=None, gruppe=None, geaendert=None, video=None, teil=None):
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
        vorg = [x for x in l if x.get("gruppe") == g and not x.get("vorhaben")]
        v["vorgaenger"] = vorg[-1]["id"] if vorg else None
        # Teil eines größeren Videos (Abiel 06.12.: „das alles ist gerade ein Video … in eine Seite“): erbt video/teil der Gruppe
        alt = next((x for x in reversed(l) if x.get("gruppe") == g and x.get("video")), None)
        v["video"] = video or (alt or {}).get("video")
        v["teil"] = teil or (alt or {}).get("teil")
        l = [x for x in l if not (x.get("vorhaben") and x.get("gruppe") == g)]   # erster Export ersetzt die Karte „in Bearbeitung“
        l.append(v)
        _schreib(l)
    poster(v)
    if v["vorgaenger"] or geaendert:
        v = aenderungen(vid, geaendert)
    return v


def vorhaben(titel, art, projekt=None, notiz=None, poster_von=None, gruppe=None):
    """Karte für ein Video in Bearbeitung, das noch keinen Export hat (Abiel 06.12.: „da müsste ich eine Karte sehen, … das YouTube-Video
    gerade, weil das noch nicht geuploaded worden ist“). Der erste Export mit gleichem Titel (abnahme.py neu) ersetzt sie."""
    if art not in ARTEN:
        raise SystemExit("art muss %s sein" % "/".join(ARTEN))
    g = gruppe or gruppe_von(titel)
    with gesperrt():
        l = _lies()
        alt = next((x for x in l if x.get("vorhaben") and x.get("gruppe") == g), None)
        v = alt or {"id": "%s-plan-%s" % (g, secrets.token_hex(2)), "gruppe": g, "vorhaben": True, "erstellt": jetzt(),
                    "status": "in-bearbeitung", "version": "", "datei": None, "kommentare": [], "dauer": None, "breite": 16, "hoehe": 9}
        v.update(titel=titel, art=art, notiz=notiz or v.get("notiz") or "", poster_von=poster_von or v.get("poster_von"),
                 projekt=str(Path(projekt).expanduser()) if projekt else v.get("projekt"), video=g)
        if art == "shortform":
            v.update(breite=9, hoehe=16)
        if not alt:
            l.append(v)
        _schreib(l)
    return v


def zuordnen(video, gruppen, teil=None):
    """Gruppen (z. B. Intro, Musik-Hörprobe) als Teile eines Videos führen: das Board zeigt dann eine Karte und eine Seite für alles."""
    with gesperrt():
        l = _lies(); n = 0
        for v in l:
            if v.get("gruppe") in gruppen:
                v["video"] = video; n += 1
                if teil:
                    v["teil"] = teil
        _schreib(l)
    return n


def weg(vid):
    with gesperrt():
        l = _lies(); finde(l, vid)
        _schreib([x for x in l if x.get("id") != vid])
    for f in [CACHE / ("%s.jpg" % vid), CACHE / ("%s.mp4" % vid)] + list((CACHE / "zeichnung").glob("%s-*.png" % vid)):
        if f.exists(): f.unlink()


def kommentar(vid, von, t, text, bis=None, alle=False, zeichnung=None, zeichnung_png=None):
    k = {"id": secrets.token_hex(3), "von": von or "Abiel", "t": round(float(t), 3), "bis": round(float(bis), 3) if bis not in (None, "") else None,
         "text": (text or "").strip(), "alle": bool(alle), "zeit": jetzt(), "erledigt": None}
    if zeichnung:      # Striche normiert 0–1 auf das Videobild: [[[x, y], …], …]
        k["zeichnung"] = [[[round(float(x), 4), round(float(y), 4)] for x, y in s][:2000] for s in zeichnung if s][:200]
    if not k["text"] and not k.get("zeichnung"):
        raise ValueError("leerer Kommentar")
    if k.get("zeichnung") and zeichnung_png:
        k["bild"] = zeichnung_bild(finde(liste(), vid), k["id"], k["t"], zeichnung_png)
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


def archiv(ids=(), gruppe=None, projekt=None, zurueck=False):
    """Archivieren (Abiel 06.12.: „schon abgegeben … brauche ich nicht mehr“): Video bleibt mit allen Kommentaren erhalten, erscheint aber
    nur noch unter „Archiv“. Wahl über ids, ganze Gruppe (alle Versionen) oder Teil des Projektpfads. zurueck=True holt es wieder."""
    with gesperrt():
        l = _lies(); n = 0
        for v in l:
            if v.get("id") in ids or (gruppe and v.get("gruppe") == gruppe) or (projekt and projekt in (v.get("projekt") or "")):
                if zurueck:
                    n += v.pop("archiviert", None) is not None
                elif not v.get("archiviert"):
                    v["archiviert"] = jetzt(); n += 1
        _schreib(l)
    return n


def offen():
    out = []
    for v in liste():
        if v.get("archiviert"):
            continue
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
        z.append("%s%s  %s%s  [%s, id %s]" % (zeit(k["t"]), b, "[gilt für alle] " if k.get("alle") else "", k["text"] or "(nur Zeichnung)", k["von"], k["id"]))
        if k.get("bild"):
            z.append("          Zeichnung (rot, ins Bild gemalt): %s" % k["bild"])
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
        return kommentar(d["id"], d.get("von"), d.get("t", 0), d.get("text", ""), d.get("bis"), d.get("alle"), d.get("zeichnung"), d.get("zeichnung_png"))
    if a == "kommentar_weg":
        kommentar_weg(d["id"], d["kid"]); return {"ok": True}
    if a == "fertig":
        return status(d["id"], "kommentiert")
    if a == "abnehmen":
        return status(d["id"], "abgenommen")
    if a == "zurueck":
        return status(d["id"], "neu")
    if a in ("archiv", "aus_archiv"):          # ganze Gruppe(n) oder ein Projekt
        n = sum(archiv(gruppe=g, zurueck=a == "aus_archiv") for g in d.get("gruppen") or [])
        if d.get("projekt"):
            n += archiv(projekt=d["projekt"], zurueck=a == "aus_archiv")
        return {"ok": True, "anzahl": n}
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
    n.add_argument("--projekt"); n.add_argument("--pruefung"); n.add_argument("--gruppe"); n.add_argument("--geaendert")
    n.add_argument("--video", help="Teil dieses Videos (Gruppe der vorhaben-Karte), z. B. vsl-danke-seite"); n.add_argument("--teil", help="z. B. Intro")
    zu = s.add_parser("zuordnen", help="Gruppen als Teile eines Videos führen"); zu.add_argument("video"); zu.add_argument("gruppen", nargs="+")
    zu.add_argument("--teil")
    ae = s.add_parser("aenderungen"); ae.add_argument("id"); ae.add_argument("--geaendert")
    wg = s.add_parser("weg"); wg.add_argument("id")
    s.add_parser("liste"); s.add_parser("offen")
    w = s.add_parser("warte"); w.add_argument("id"); w.add_argument("--minuten", type=float, default=480)
    an = s.add_parser("antwort"); an.add_argument("id"); an.add_argument("kid"); an.add_argument("text")
    st = s.add_parser("status"); st.add_argument("id"); st.add_argument("status", choices=STATUS)
    vh = s.add_parser("vorhaben", help="Karte für ein Video in Bearbeitung ohne Export")
    vh.add_argument("--titel", required=True); vh.add_argument("--art", required=True, choices=ARTEN)
    vh.add_argument("--projekt"); vh.add_argument("--notiz"); vh.add_argument("--poster-von"); vh.add_argument("--gruppe")
    ar = s.add_parser("archiv", help="ins Archiv (bleibt erhalten), --zurueck holt zurück")
    ar.add_argument("ids", nargs="*"); ar.add_argument("--gruppe", action="append", default=[]); ar.add_argument("--projekt")
    ar.add_argument("--zurueck", action="store_true")
    a = ap.parse_args()
    if a.befehl == "neu":
        v = neu(a.datei, a.titel, a.art, a.version, a.projekt, a.pruefung, a.gruppe, a.geaendert, a.video, a.teil)
        print(json.dumps({"id": v["id"], "url": "%s#/v/%s" % (URL, v["id"]), "dauer": v.get("dauer"), "geaendert": v.get("geaendert")}, ensure_ascii=False))
    elif a.befehl == "aenderungen":
        v = aenderungen(a.id, a.geaendert)
        print(json.dumps({"id": v["id"], "geaendert": v.get("geaendert"), "gegen": v.get("geaendert_gegen"), "wie": v.get("geaendert_wie")}, ensure_ascii=False))
    elif a.befehl == "weg":
        weg(a.id); print("ok")
    elif a.befehl == "liste":
        for v in liste():
            print("%-34s %-11s %-10s %3d Kommentare  %s %s%s" % (v["id"], v["status"], v["art"], len(v.get("kommentare", [])), v["titel"], v["version"],
                                                               "  (Archiv)" if v.get("archiviert") else ""))
    elif a.befehl == "offen":
        print(json.dumps(offen(), ensure_ascii=False, indent=1))
    elif a.befehl == "warte":
        sys.exit(warte(a.id, a.minuten))
    elif a.befehl == "antwort":
        antwort(a.id, a.kid, a.text); print("ok")
    elif a.befehl == "status":
        status(a.id, a.status); print("ok")
    elif a.befehl == "zuordnen":
        print("%d Einträge zu %s" % (zuordnen(a.video, a.gruppen, a.teil), a.video))
    elif a.befehl == "vorhaben":
        v = vorhaben(a.titel, a.art, a.projekt, a.notiz, a.poster_von, a.gruppe)
        print(json.dumps({"id": v["id"], "gruppe": v["gruppe"]}, ensure_ascii=False))
    elif a.befehl == "archiv":
        n = archiv(a.ids, None, a.projekt, a.zurueck) if (a.ids or a.projekt) else 0
        n += sum(archiv(gruppe=g, zurueck=a.zurueck) for g in a.gruppe)
        print("%d Videos %s" % (n, "zurückgeholt" if a.zurueck else "archiviert"))


if __name__ == "__main__":
    main()
