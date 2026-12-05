#!/usr/bin/env python3
"""Schleife: ein Bauer-Agent schneidet, ein Kritiker-Agent bewertet, Runde für Runde. Diese Datei hält fest, was passiert,
und das AC Studio zeigt es unter /schleife (Runde, Änderungen, Kritik, neue Regeln, Lerndatei, Videos).

Ablage: <heim>/Schleifen/<id>/schleife.json  (Standard ~/Agentur Consulting/Schleifen; Arbeitsdaten, nie auf GitHub)
        Videos, Pläne und die Lerndatei dürfen im selben Ordner liegen; eingetragen wird nur der Pfad.

Befehle (für die Agenten der Schleife; alles gibt JSON aus):
  schleife.py neu --titel "<Titel>" --ziel "<Aufgabe>" [--projekt <ordner>] [--runden 5]
                  [--referenz "Titel|Pfad|Warum"]… [--kriterien kriterien.json] [--lerndatei <pfad>]
      kriterien.json: [{"id":"hook","name":"Hook","beschreibung":"…","max":10}, …]
  schleife.py runde <id>                         neue Runde beginnen (Status „bauen“), gibt die Nummer aus
  schleife.py bauer <id> <nr> <bauer.json>       Ergebnis des Bauers eintragen (Video, Plan, Änderungen, Lerndatei)
      {"video":"…mp4","plan":"…md" oder Text,"zusammenfassung":"…","aenderungen":["…"],
       "anders":["was sich für den Zuschauer ändert"],"lerndatei":"<pfad>","regeln":[{"art":"neu|geaendert|verworfen","text":"…","warum":"…"}]}
  schleife.py kritik <id> <nr> <kritik.json>     Bewertung des Kritikers eintragen
      {"punkte":{"hook":7,…},"gesamt":72,"urteil":"ein Satz","staerken":["…"],
       "schwaechen":[{"t":3.2,"bis":4.0,"text":"…","schwere":"hoch|mittel|niedrig"}],"anweisungen":["…"],"feedback":"Markdown",
       "vergleich":"optional, nur für Abiel: Abstand zu einer Musterfassung, die der Bauer nicht kennen darf"}
  schleife.py regel <id> <nr> --art neu|geaendert|verworfen --text "…" [--warum "…"]
  schleife.py ereignis <id> "<Text>"            Zeile im Verlauf (Phase, Fehler, Hinweis)
  schleife.py phase <id> "<Text>"               was gerade passiert („Kritiker schaut Runde 3“)
  schleife.py pruefe <id>                        vor jeder Runde: {"halt":bool,"notizen":[…]} (Abiels Eingriffe von der Seite)
  schleife.py status <id> laeuft|fertig|angehalten
  schleife.py zeige <id> | liste
Nur Standardbibliothek; ffmpeg für Vorschaubilder.
"""
import argparse, fcntl, json, os, re, shutil, subprocess, sys, time
from contextlib import contextmanager
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parent.parent))
try:
    import einstellungen as _E
    HEIM = _E.heim()
except Exception:
    HEIM = Path.home() / "Agentur Consulting"
WURZEL = Path(os.environ.get("AC_SCHLEIFEN", HEIM / "Schleifen"))
SEITE = Path(__file__).resolve().parent / "seite"
FFMPEG = shutil.which("ffmpeg") or "/opt/homebrew/bin/ffmpeg"
FFPROBE = shutil.which("ffprobe") or "/opt/homebrew/bin/ffprobe"
STATUS = ("laeuft", "fertig", "angehalten")


def jetzt():
    return time.strftime("%Y-%m-%dT%H:%M:%S")


def kurz(text):
    s = text.lower()
    for a, b in (("ä", "ae"), ("ö", "oe"), ("ü", "ue"), ("ß", "ss")):
        s = s.replace(a, b)
    return re.sub(r"[^a-z0-9]+", "-", s).strip("-")[:48] or "schleife"


def ordner(sid):
    p = (WURZEL / sid).resolve()
    if p.parent != WURZEL.resolve():
        raise KeyError("ungültige id")
    return p


@contextmanager
def gesperrt(sid):
    d = ordner(sid)
    d.mkdir(parents=True, exist_ok=True)
    with open(d / ".lock", "w") as l:
        fcntl.flock(l, fcntl.LOCK_EX)
        try:
            yield
        finally:
            fcntl.flock(l, fcntl.LOCK_UN)


def _lies(sid):
    f = ordner(sid) / "schleife.json"
    if not f.exists():
        raise KeyError("Schleife nicht gefunden: %s" % sid)
    return json.loads(f.read_text(encoding="utf-8"))


def _schreib(s):
    s["aktualisiert"] = jetzt()
    f = ordner(s["id"]) / "schleife.json"
    tmp = f.with_suffix(".tmp")
    tmp.write_text(json.dumps(s, ensure_ascii=False, indent=1), encoding="utf-8")
    os.replace(tmp, f)


def aendern(sid, fn):
    with gesperrt(sid):
        s = _lies(sid)
        r = fn(s)
        _schreib(s)
        return r


def runde_von(s, nr):
    for r in s["runden"]:
        if r["nr"] == int(nr):
            return r
    raise KeyError("Runde %s gibt es nicht" % nr)


def _ereignis(s, text):
    s.setdefault("verlauf", []).append({"zeit": jetzt(), "text": text})


# ---------------------------------------------------------------- Medien
def messen(p):
    r = subprocess.run([FFPROBE, "-v", "error", "-select_streams", "v:0", "-show_entries",
                        "stream=codec_name,width,height:format=duration", "-of", "json", str(p)], capture_output=True, text=True)
    try:
        d = json.loads(r.stdout)
        st = d["streams"][0]
        return {"dauer": round(float(d["format"]["duration"]), 2), "breite": st.get("width"), "hoehe": st.get("height"),
                "codec": st.get("codec_name")}
    except Exception:
        return {}


def abspielbar(datei, ziel_ohne_endung, m):
    """Browser spielt H.264/HEVC. Alles andere bekommt eine Abspiel-Fassung neben die Schleife."""
    if Path(datei).suffix.lower() in (".mp4", ".m4v", ".mov") and m.get("codec") in ("h264", "hevc"):
        return str(datei)
    ziel = Path(str(ziel_ohne_endung) + ".mp4")
    if not ziel.exists():
        tmp = ziel.with_suffix(".teil.mp4")
        r = subprocess.run([FFMPEG, "-y", "-v", "error", "-i", str(datei), "-map", "0:v:0", "-map", "0:a:0?",
                            "-c:v", "h264_videotoolbox", "-b:v", "8M", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k",
                            "-movflags", "+faststart", str(tmp)], capture_output=True, text=True)
        if r.returncode != 0:
            raise RuntimeError("Abspiel-Fassung fehlgeschlagen: " + r.stderr[-300:])
        os.replace(tmp, ziel)
    return str(ziel)


def poster(datei, ziel, dauer):
    t = min(1.5, (dauer or 3) * 0.2)
    subprocess.run([FFMPEG, "-y", "-v", "error", "-ss", str(t), "-i", str(datei), "-frames:v", "1",
                    "-vf", "scale='min(960,iw)':-2", "-q:v", "3", str(ziel)], capture_output=True)
    return str(ziel) if Path(ziel).exists() else None


def text_oder_datei(w):
    """Plan/Feedback dürfen als Text oder als Pfad zu einer .md-Datei kommen; gespeichert wird beides."""
    if isinstance(w, str) and len(w) < 400 and w.strip().endswith((".md", ".txt")) and Path(w).expanduser().is_file():
        p = Path(w).expanduser()
        return p.read_text(encoding="utf-8"), str(p.resolve())
    return w or "", None


# ---------------------------------------------------------------- Befehle
def neu(titel, ziel, projekt=None, runden=5, referenzen=(), kriterien=None, lerndatei=None):
    sid = time.strftime("%Y-%m-%d-") + kurz(titel)
    i = 2
    while (WURZEL / sid).exists():
        sid = time.strftime("%Y-%m-%d-") + kurz(titel) + "-%d" % i
        i += 1
    refs = []
    for r in referenzen:
        t, _, rest = r.partition("|")
        p, _, warum = rest.partition("|")
        refs.append({"titel": t.strip(), "pfad": p.strip(), "warum": warum.strip()})
    krit = json.loads(Path(kriterien).read_text(encoding="utf-8")) if kriterien else []
    s = {"id": sid, "titel": titel, "ziel": ziel, "projekt": projekt, "runden_geplant": int(runden), "status": "laeuft",
         "phase": "wird vorbereitet", "erstellt": jetzt(), "referenzen": refs, "kriterien": krit,
         "lerndatei": str(Path(lerndatei).expanduser().resolve()) if lerndatei else str(WURZEL / sid / "lerndatei.md"),
         "runden": [], "notizen": [], "halt": False, "verlauf": []}
    _ereignis(s, "Schleife angelegt: %d Runden geplant" % s["runden_geplant"])
    with gesperrt(sid):
        _schreib(s)
    return {"id": sid, "ordner": str(WURZEL / sid), "lerndatei": s["lerndatei"]}


def runde(sid):
    def f(s):
        nr = len(s["runden"]) + 1
        s["runden"].append({"nr": nr, "status": "bauen", "start": jetzt()})
        s["phase"] = "Runde %d: Bauer schneidet" % nr
        s["status"] = "laeuft"
        _ereignis(s, "Runde %d beginnt" % nr)
        return {"runde": nr}
    return aendern(sid, f)


def bauer(sid, nr, datei):
    b = json.loads(Path(datei).read_text(encoding="utf-8"))
    d = ordner(sid)
    video = b.get("video")
    m, spiel, bild = {}, None, None
    if video and Path(video).exists():
        m = messen(video)
        spiel = abspielbar(video, d / ("runde-%s-abspielen" % nr), m)
        bild = poster(spiel, d / ("runde-%s.jpg" % nr), m.get("dauer"))
    plan, plan_pfad = text_oder_datei(b.get("plan"))
    lern = b.get("lerndatei")
    lern_text = Path(lern).read_text(encoding="utf-8") if lern and Path(lern).is_file() else None

    def f(s):
        r = runde_von(s, nr)
        r["bauer"] = {"video": video, "abspielen": spiel, "poster": bild, "dauer": m.get("dauer"),
                      "format": "%sx%s" % (m.get("breite"), m.get("hoehe")) if m else None,
                      "plan": plan, "plan_pfad": plan_pfad, "zusammenfassung": b.get("zusammenfassung", ""),
                      "aenderungen": b.get("aenderungen", []), "anders": b.get("anders", []), "fertig": jetzt()}
        if lern_text is not None:
            r["lerndatei"] = lern_text
            if lern: s["lerndatei"] = str(Path(lern).resolve())
        for g in b.get("regeln", []):
            r.setdefault("regeln", []).append({"art": g.get("art", "neu"), "text": g.get("text", ""), "warum": g.get("warum", ""),
                                               "von": "bauer"})
        r["status"] = "kritik"
        s["phase"] = "Runde %s: Kritiker bewertet" % nr
        _ereignis(s, "Runde %s: Bauer fertig%s" % (nr, " (%s s)" % m["dauer"] if m.get("dauer") else ""))
        return {"runde": int(nr), "abspielen": spiel}
    return aendern(sid, f)


def kritik(sid, nr, datei):
    k = json.loads(Path(datei).read_text(encoding="utf-8"))
    fb, fb_pfad = text_oder_datei(k.get("feedback"))

    def f(s):
        r = runde_von(s, nr)
        punkte = k.get("punkte", {})
        gesamt = k.get("gesamt")
        if gesamt is None and punkte and s.get("kriterien"):
            mx = sum(c.get("max", 10) for c in s["kriterien"])
            gesamt = round(100 * sum(float(v) for v in punkte.values()) / mx) if mx else None
        r["kritik"] = {"punkte": punkte, "gesamt": gesamt, "urteil": k.get("urteil", ""), "staerken": k.get("staerken", []),
                       "schwaechen": k.get("schwaechen", []), "anweisungen": k.get("anweisungen", []),
                       "feedback": fb, "feedback_pfad": fb_pfad, "fertig": jetzt(),
                       "vergleich": text_oder_datei(k.get("vergleich"))[0]}   # nur für Abiel, der Bauer liest das nicht
        for g in k.get("regeln", []):
            r.setdefault("regeln", []).append({"art": g.get("art", "neu"), "text": g.get("text", ""), "warum": g.get("warum", ""),
                                               "von": "kritiker"})
        r["status"] = "fertig"
        r["ende"] = jetzt()
        fertig = len([x for x in s["runden"] if x["status"] == "fertig"])
        s["phase"] = "Runde %s bewertet: %s Punkte" % (nr, gesamt if gesamt is not None else "–")
        if fertig >= s["runden_geplant"]:
            s["status"] = "fertig"
            s["phase"] = "Alle %d Runden fertig" % s["runden_geplant"]
        _ereignis(s, "Runde %s: Kritiker %s Punkte – %s" % (nr, gesamt if gesamt is not None else "–", k.get("urteil", "")))
        return {"runde": int(nr), "gesamt": gesamt}
    return aendern(sid, f)


def regel(sid, nr, art, text, warum=""):
    def f(s):
        runde_von(s, nr).setdefault("regeln", []).append({"art": art, "text": text, "warum": warum, "von": "bauer"})
        return {"ok": True}
    return aendern(sid, f)


def ereignis(sid, text):
    return aendern(sid, lambda s: _ereignis(s, text) or {"ok": True})


def phase(sid, text):
    def f(s):
        s["phase"] = text
        return {"ok": True}
    return aendern(sid, f)


def pruefe(sid):
    def f(s):
        neu_ = [n for n in s.get("notizen", []) if not n.get("gelesen")]
        for n in neu_:
            n["gelesen"] = jetzt()
        if neu_:
            _ereignis(s, "%d Notiz(en) von Abiel an den Bauer übergeben" % len(neu_))
        return {"halt": bool(s.get("halt")), "notizen": [n["text"] for n in neu_]}
    return aendern(sid, f)


def status(sid, st):
    if st not in STATUS:
        raise ValueError("Status: " + ", ".join(STATUS))

    def f(s):
        s["status"] = st
        if st == "angehalten": s["phase"] = "angehalten"
        _ereignis(s, "Status: " + st)
        return {"ok": True}
    return aendern(sid, f)


def zeige(sid):
    with gesperrt(sid):
        return _lies(sid)


def liste():
    aus = []
    if WURZEL.is_dir():
        for f in WURZEL.glob("*/schleife.json"):
            try:
                s = json.loads(f.read_text(encoding="utf-8"))
            except Exception:
                continue
            pk = [r["kritik"]["gesamt"] for r in s["runden"] if r.get("kritik") and r["kritik"].get("gesamt") is not None]
            letzte = next((r for r in reversed(s["runden"]) if r.get("bauer", {}).get("poster")), None)
            aus.append({"id": s["id"], "titel": s["titel"], "status": s["status"], "phase": s.get("phase"),
                        "runde": len(s["runden"]), "runden_geplant": s["runden_geplant"], "punkte": pk,
                        "poster": letzte["bauer"]["poster"] if letzte else None,
                        "erstellt": s["erstellt"], "aktualisiert": s.get("aktualisiert")})
    return sorted(aus, key=lambda x: x.get("aktualisiert") or "", reverse=True)


# ---------------------------------------------------------------- für das Studio
def api_aktion(d):
    sid, art = d.get("id"), d.get("aktion")
    if art == "notiz":
        text = (d.get("text") or "").strip()
        if not text: return {"fehler": "leer"}

        def f(s):
            s.setdefault("notizen", []).append({"zeit": jetzt(), "text": text, "nach_runde": len(s["runden"])})
            _ereignis(s, "Notiz von Abiel: " + text[:80])
            return {"ok": True}
        return aendern(sid, f)
    if art in ("halt", "weiter"):
        def f(s):
            s["halt"] = art == "halt"
            _ereignis(s, "Abiel: anhalten nach dieser Runde" if s["halt"] else "Abiel: weiterlaufen")
            return {"ok": True}
        return aendern(sid, f)
    return {"fehler": "unbekannte Aktion"}


def datei_erlaubt(p):
    """Medien der Schleifen dürfen aus dem Schleifen-Ordner und aus den Pfaden, die eine Schleife selbst eingetragen hat."""
    r = os.path.normpath(str(p))
    if r.startswith(str(WURZEL.resolve()) + os.sep):
        return True
    for f in WURZEL.glob("*/schleife.json") if WURZEL.is_dir() else ():
        try:
            s = json.loads(f.read_text(encoding="utf-8"))
        except Exception:
            continue
        erlaubt = {x.get("pfad") for x in s.get("referenzen", [])}
        for rd in s["runden"]:
            b = rd.get("bauer", {})
            erlaubt |= {b.get("video"), b.get("abspielen"), b.get("poster")}
        if r in {os.path.normpath(x) for x in erlaubt if x}:
            return True
    return False


def main():
    a = argparse.ArgumentParser(description="Schleife Bauer ↔ Kritiker festhalten")
    u = a.add_subparsers(dest="befehl", required=True)
    p = u.add_parser("neu"); p.add_argument("--titel", required=True); p.add_argument("--ziel", required=True)
    p.add_argument("--projekt"); p.add_argument("--runden", type=int, default=5); p.add_argument("--referenz", action="append", default=[])
    p.add_argument("--kriterien"); p.add_argument("--lerndatei")
    p = u.add_parser("runde"); p.add_argument("id")
    for n in ("bauer", "kritik"):
        p = u.add_parser(n); p.add_argument("id"); p.add_argument("nr"); p.add_argument("datei")
    p = u.add_parser("regel"); p.add_argument("id"); p.add_argument("nr"); p.add_argument("--art", default="neu")
    p.add_argument("--text", required=True); p.add_argument("--warum", default="")
    for n in ("ereignis", "phase"):
        p = u.add_parser(n); p.add_argument("id"); p.add_argument("text")
    p = u.add_parser("pruefe"); p.add_argument("id")
    p = u.add_parser("status"); p.add_argument("id"); p.add_argument("status")
    p = u.add_parser("zeige"); p.add_argument("id")
    u.add_parser("liste")
    x = a.parse_args()
    b = x.befehl
    if b == "neu": r = neu(x.titel, x.ziel, x.projekt, x.runden, x.referenz, x.kriterien, x.lerndatei)
    elif b == "runde": r = runde(x.id)
    elif b == "bauer": r = bauer(x.id, x.nr, x.datei)
    elif b == "kritik": r = kritik(x.id, x.nr, x.datei)
    elif b == "regel": r = regel(x.id, x.nr, x.art, x.text, x.warum)
    elif b == "ereignis": r = ereignis(x.id, x.text)
    elif b == "phase": r = phase(x.id, x.text)
    elif b == "pruefe": r = pruefe(x.id)
    elif b == "status": r = status(x.id, x.status)
    elif b == "zeige": r = zeige(x.id)
    else: r = liste()
    print(json.dumps(r, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
