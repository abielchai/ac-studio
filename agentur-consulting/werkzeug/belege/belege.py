#!/usr/bin/env python3
"""Beleg-Archiv: alle Belege (Kunden, Zahlen, Screenshots, Bildschirmaufnahmen, Testimonials) einmal mit Quelle und Datum.

Archiv:  ~/Agentur Consulting/Belege  (belege.json + dateien/ mit Kopien der Bilder und Vorschaubildern der Videos)
Seite:   http://localhost:<port>/belege  (AC Studio)
Videos werden nicht kopiert (Platz), nur verlinkt; Bilder werden kopiert, damit das Archiv bleibt, auch wenn ein Projekt aufgeräumt wird.

  belege.py einsammeln          vorhandene Belege aus VSL, YouTube 01 und Ads einlesen (neu oder geändert -> aktualisiert)
  belege.py suche <wort …>      Treffer in Kunde, Text, Thema, Datei
  belege.py kunde <name>        alles zu einem Kunden (JSON)
  belege.py fehlt               Kunden ohne Zahl oder ohne Porträt
Vermerk YT-15: „umsatz“ = true, wenn eine Umsatzzahl zu sehen ist (bei YouTube offen, sonst nach Absprache).
Nur Standardbibliothek; ffmpeg für Vorschaubilder.
"""
import argparse, fcntl, hashlib, json, os, re, shutil, subprocess, sys, time
from contextlib import contextmanager
from pathlib import Path

HEIM = Path.home() / "Agentur Consulting"
ARCHIV = Path(os.environ.get("AC_BELEGE", HEIM / "Belege"))
DATEI = ARCHIV / "belege.json"
DATEIEN = ARCHIV / "dateien"
# Kundennamen gehören nicht in den Code (öffentliches Repo): eigene Zahlen-Belege und Schreibweisen lokal in <Belege>/eigene.json
try:
    EIGENE = json.loads((ARCHIV / "eigene.json").read_text(encoding="utf-8"))
except (OSError, ValueError):
    EIGENE = {}
def schreibweise(name):
    for a, b in EIGENE.get("schreibweisen", {}).items():
        name = name.replace(a, b)
    return name
SEITE = Path(__file__).resolve().parent / "seite"
X10 = Path("/Volumes/X10 PRO/Agentur Consulting")
FFMPEG = shutil.which("ffmpeg") or "/opt/homebrew/bin/ffmpeg"
BILD = (".png", ".jpg", ".jpeg", ".webp")
VIDEO = (".mp4", ".mov", ".m4v")
THEMEN = [("gkal", "Kalender"), ("kal", "Kalender"), ("crm", "CRM"), ("seo", "SEO-Freebie"), ("vsl", "Mini-VSL"), ("chat", "Chat"),
          ("inst", "Instantly"), ("buch", "Buchung"), ("unibox", "Postfach"), ("inbound", "Inbound-Termine"), ("folie", "Präsentation"),
          ("karte", "Kunden-Karte"), ("foto", "Foto"), ("whatsapp", "WhatsApp"), ("cleanshot", "Bildschirmaufnahme"), ("bildschirmfoto", "Screenshot")]


@contextmanager
def gesperrt():
    ARCHIV.mkdir(parents=True, exist_ok=True)
    with open(str(DATEI) + ".lock", "w") as l:
        fcntl.flock(l, fcntl.LOCK_EX)
        try:
            yield
        finally:
            fcntl.flock(l, fcntl.LOCK_UN)


def lies():
    try:
        return json.loads(DATEI.read_text(encoding="utf-8"))
    except Exception:
        return {"belege": [], "stand": None}


def schreib(d):
    tmp = DATEI.with_suffix(".tmp")
    tmp.write_text(json.dumps(d, ensure_ascii=False, indent=1), encoding="utf-8")
    os.replace(tmp, DATEI)


def kennung(pfad):
    return hashlib.md5(str(pfad).encode()).hexdigest()[:10]


def datum(p):
    return time.strftime("%Y-%m-%d", time.localtime(Path(p).stat().st_mtime))


def thema(name):
    n = name.lower()
    for k, t in THEMEN:
        if k in n:
            return t
    return ""


def ablegen(quelle):
    """Bild kopieren bzw. Vorschaubild eines Videos erzeugen; gibt den Dateinamen im Archiv zurück."""
    DATEIEN.mkdir(parents=True, exist_ok=True)
    q = Path(quelle)
    k = kennung(q)
    if q.suffix.lower() in BILD:
        ziel = DATEIEN / f"{k}{q.suffix.lower()}"
        if not ziel.exists() or ziel.stat().st_size != q.stat().st_size:
            shutil.copy2(q, ziel)
        return ziel.name
    ziel = DATEIEN / f"{k}_vorschau.jpg"
    if not ziel.exists():
        subprocess.run([FFMPEG, "-v", "error", "-y", "-ss", "1", "-i", str(q), "-frames:v", "1", "-vf", "scale=640:-2", "-update", "1", str(ziel)])
    return ziel.name if ziel.exists() else ""


def eintrag(quelle, **kw):
    q = Path(quelle)
    e = {"id": kennung(q), "quelle": str(q), "datei": ablegen(q) if q.exists() else "", "video": q.suffix.lower() in VIDEO,
         "datum": datum(q) if q.exists() else "", "kunde": "", "art": "", "thema": thema(q.name), "text": "", "herkunft": "",
         "umsatz": None, "verwendet": [], "notiz": ""}
    e.update({k: v for k, v in kw.items() if v not in (None, "")})
    return e


def einsammeln():
    neu = []
    yt = X10 / "03. YouTube/01 - 26 Agenturen geholfen"
    vsl = HEIM / "YouTube/03 - VSL Danke-Seite"
    # 1) Kunden von der Case-Seite (YouTube 01): Porträts mit Quelle
    kj = yt / "HyperFrames/assets/kunden/kunden.json"
    if kj.is_file():
        d = json.loads(kj.read_text(encoding="utf-8"))
        for k in d["kunden"]:
            for f, art in ((k.get("datei"), "Porträt"), (k.get("zuschnitt"), "Porträt (zugeschnitten)")):
                if f and (kj.parent / f).is_file():
                    neu.append(eintrag(kj.parent / f, kunde=k["name"], art=art, text=k.get("typ", ""), herkunft=k.get("quelle", ""),
                                       verwendet=["YouTube 01"], umsatz=False))
    # 2) Zahlen der Case-Karten (VSL, wörtlich von der Website)
    kk = vsl / "belege/kunden/kunden_karten.json"
    if kk.is_file():
        d = json.loads(kk.read_text(encoding="utf-8"))
        for k in d.get("karten", []):
            bild = vsl / "belege/kunden" / f"{k.get('bild', '')}.jpg"
            zahl = " → ".join(x for x in (k.get("vorher") and f"vorher {k['vorher']}", k.get("aktuell") and f"aktuell {k['aktuell']}") if x)
            e = eintrag(bild if bild.is_file() else kk, kunde=k["name"], art="Zahl (Website)", text=f"{k.get('typ', '')}: {zahl}",
                        herkunft="https://agentur-consulting.de/cases", umsatz=True, verwendet=["VSL Danke-Seite"], thema="Monatsumsatz")
            e["id"] = kennung(f"{kk}#{k['name']}")
            e["datum"] = "2026-12-05"
            neu.append(e)
    # 3) Testimonial-Videos mit Transkript (YouTube 01)
    for mp4 in sorted((yt / "Cases").glob("*.mp4")):
        txt = mp4.with_suffix(".txt")
        auszug = re.sub(r"\s+", " ", txt.read_text(encoding="utf-8", errors="ignore"))[:400] if txt.is_file() else ""
        neu.append(eintrag(mp4, kunde=schreibweise(mp4.stem), art="Testimonial-Video", text=auszug, verwendet=["YouTube 01"]))
    # 3b) Zahlen aus abgenommenen VSL-Grafiken (Website-Werte, PRF-03)
    for z in EIGENE.get("zahlen", []):                       # lokal in <Belege>/eigene.json (Kundennamen nicht im Code)
        q, kunde, text = vsl / z["datei"], z["kunde"], z["text"]
        if q.is_file():
            e = eintrag(q, kunde=kunde, art="Zahl (Website)", text=text, herkunft="https://agentur-consulting.de/cases", umsatz=True,
                        verwendet=["VSL Danke-Seite"], thema="Monatsumsatz")
            e["id"] = kennung(f"{q}#zahl")
            neu.append(e)
    # 4) Screenshots und Aufnahmen aus VSL und Ads
    einzeln = [(vsl / "belege/crm_219_betrag_unkenntlich.png", dict(art="Screenshot", thema="CRM", umsatz=False, text="Betrag unkenntlich", verwendet=["VSL Danke-Seite"])),
               (vsl / "belege/vsl_vorname_frei.mp4", dict(art="Bildschirmaufnahme", thema="Mini-VSL", verwendet=["VSL Danke-Seite"])),
               (vsl / "hf/p09_inbounds/assets/beleg.png", dict(art="Screenshot (Website)", thema="Inbound-Termine", text="20 Inbound-Termine am Tag",
                                                              herkunft="agentur-consulting.de", verwendet=["VSL Danke-Seite"], umsatz=False))]
    for q, kw in einzeln:
        if q.is_file():
            neu.append(eintrag(q, **kw))
    for ad in sorted((HEIM / "02. Ads/Batch Nov 26/Ads v30").glob("A0*/belege")):
        for q in sorted(ad.iterdir()):
            n = q.name.lower()
            if q.suffix.lower() not in BILD + VIDEO or n.startswith(("cta", "pts_")) or n.endswith(("_g.mp4", "_b.png")):
                continue
            neu.append(eintrag(q, art="Screenshot" if q.suffix.lower() in BILD else "Bildschirmaufnahme", verwendet=[f"Ad {ad.parent.name} (v30)"],
                               umsatz=False if "anon" in n or "unkenntlich" in n else None))
    screens = X10 / "02. Ads/_Material/Screens Sprecher 2026-11-26"
    if screens.is_dir():
        for q in sorted(screens.rglob("*")):
            if q.is_file() and q.suffix.lower() in BILD + VIDEO and not q.name.startswith("._"):
                neu.append(eintrag(q, art="Bildschirmaufnahme von Sprecher" if q.suffix.lower() in VIDEO else "Screenshot von Sprecher",
                                   text="anonymisiert" if "anonym" in str(q).lower() else "", herkunft="Sprecher, 26.11.2026"))
    namen = {e["kunde"] for e in neu if e["kunde"]}
    for e in neu:                                    # „A und B“ (Case-Video) = „A & B“ (Website)
        if e["kunde"] and " und " in e["kunde"] and e["kunde"].replace(" und ", " & ") in namen:
            e["kunde"] = e["kunde"].replace(" und ", " & ")
    with gesperrt():
        d = lies()
        alt = {e["id"]: e for e in d["belege"]}
        zahl_neu = 0
        for e in neu:
            if e["id"] in alt:                       # Abiels Notiz und Vermerk bleiben
                for k in ("notiz", "umsatz_geprueft"):
                    if alt[e["id"]].get(k):
                        e[k] = alt[e["id"]][k]
                if alt[e["id"]].get("umsatz_geprueft"):
                    e["umsatz"] = alt[e["id"]]["umsatz"]
            else:
                zahl_neu += 1
            alt[e["id"]] = e
        d["belege"] = sorted(alt.values(), key=lambda e: (e["kunde"] or "~", e["art"], e["quelle"]))
        d["stand"] = time.strftime("%Y-%m-%d %H:%M")
        schreib(d)
    return len(neu), zahl_neu


def suche(worte):
    w = [x.lower() for x in worte]
    return [e for e in lies()["belege"] if all(x in " ".join(str(e.get(k, "")) for k in ("kunde", "text", "thema", "art", "quelle", "notiz")).lower() for x in w)]


def fehlt():
    d = lies()["belege"]
    kunden = sorted({e["kunde"] for e in d if e["kunde"]})
    aus = []
    for k in kunden:
        arten = {e["art"] for e in d if e["kunde"] == k}
        luecken = [x for x, ok in (("Zahl", any(a.startswith("Zahl") for a in arten)), ("Porträt", any(a.startswith("Porträt") for a in arten))) if not ok]
        if luecken:
            aus.append((k, luecken))
    return aus


def api_liste():
    return lies()


def datei_pfad(name):
    p = Path(os.path.normpath(str(DATEIEN / name)))
    if not str(p).startswith(str(DATEIEN)) or not p.is_file():
        raise KeyError(name)
    return p


def api_aktion(a):
    with gesperrt():
        d = lies()
        e = next((x for x in d["belege"] if x["id"] == a.get("id")), None)
        if not e:
            raise KeyError("unbekannter Beleg")
        if "notiz" in a:
            e["notiz"] = str(a["notiz"])[:2000]
        if "umsatz" in a:
            e["umsatz"] = a["umsatz"] if a["umsatz"] in (True, False) else None
            e["umsatz_geprueft"] = True
        schreib(d)
    return e


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    u = ap.add_subparsers(dest="cmd", required=True)
    u.add_parser("einsammeln")
    u.add_parser("suche").add_argument("worte", nargs="+")
    u.add_parser("kunde").add_argument("name")
    u.add_parser("fehlt")
    a = ap.parse_args()
    if a.cmd == "einsammeln":
        n, z = einsammeln()
        d = lies()["belege"]
        print(f"{n} Belege gelesen, {z} neu, im Archiv {len(d)} ({len({e['kunde'] for e in d if e['kunde']})} Kunden) -> {DATEI}")
    elif a.cmd == "suche":
        for e in suche(a.worte):
            print(f"{e['kunde'] or '–':<22} {e['art']:<26} {e['thema']:<16} {e['text'][:60]}  {e['quelle']}")
    elif a.cmd == "kunde":
        print(json.dumps([e for e in lies()["belege"] if a.name.lower() in e["kunde"].lower()], ensure_ascii=False, indent=1))
    elif a.cmd == "fehlt":
        for k, l in fehlt():
            print(f"{k:<26} fehlt: {', '.join(l)}")


if __name__ == "__main__":
    main()
