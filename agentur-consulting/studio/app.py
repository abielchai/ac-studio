#!/usr/bin/env python3
"""AC Studio: alles zur Arbeit bei Agentur Consulting an einem Ort.

Start:  <python> app.py   ->  http://localhost:<port>  (Standard 8800)
Nur Standardbibliothek. Daten liegen in <studio>/daten, Vorschau-Videos in <studio>/cache.
Pfade und Port: werkzeug/einstellungen.py (~/.config/agentur-consulting/einstellungen.json);
ohne Einstellungsdatei gelten Abiels Pfade (~/Agentur Consulting/AC Studio, /Volumes/X10 PRO/B-Roll …).
Diese Kopie liegt im Plugin (agentur-consulting/studio). Der Skill `einrichten` startet sie per LaunchAgent.
"""
import json, os, re, subprocess, sys, threading, time, queue, shutil, glob, mimetypes, urllib.parse
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
from pathlib import Path

HIER = Path(__file__).resolve().parent
sys.path.append(str(HIER.parent / "werkzeug"))      # liegt im Plugin: agentur-consulting/studio/app.py
sys.path.insert(0, str(HIER))
import steuerung as ST                               # Steuerkanal für Claude (MCP ac-studio), Abiel 06.12.
try:
    import einstellungen as E
    PORT = E.port()
    HEIM = E.heim()                                  # Standard ~/Agentur Consulting
    DATEN = E.studio_daten()                         # Standard ~/Agentur Consulting/AC Studio/daten
    CACHE = E.studio_cache()
    BROLL = E.broll()                                # Standard /Volumes/X10 PRO/B-Roll
    MATERIAL = E.material()                          # Standard My Passport, X10 PRO
    MEMORY = E.wert("memory")
    PLUGIN = E.plugin_quelle(HIER.parent)            # Arbeitskopie, sonst dieses Plugin
except Exception as e:                               # Einstellungen nicht ladbar: Abiels Pfade
    print("Einstellungen nicht geladen, Standardpfade:", e, flush=True)
    PORT = 8800
    HEIM = Path.home() / "Agentur Consulting"
    DATEN = HEIM / "AC Studio" / "daten"
    CACHE = HEIM / "AC Studio" / "cache"
    BROLL = Path("/Volumes/X10 PRO/B-Roll")
    MATERIAL = [Path("/Volumes/My Passport/Agentur Consulting"), Path("/Volumes/X10 PRO/Agentur Consulting")]
    MEMORY = Path.home() / ".claude/projects/-Users-<nutzer>-Agentur-Consulting/memory"
    PLUGIN = HEIM / "Plugin/agentur-consulting"
SSD = MATERIAL[0] if MATERIAL else HEIM / "_kein_material"      # erste Ablage (Standard My Passport)
X10 = MATERIAL[1] if len(MATERIAL) > 1 else SSD                 # zweite Ablage (Standard X10 PRO)
ALT_DAUMEN = HEIM / "B-Roll-Auswertung/daten/daumen"
try:                                                 # Abnahme-Seite kommt aus dem Plugin (werkzeug/abnahme)
    _ab = HIER.parent / "werkzeug/abnahme"           # zuerst das Plugin, in dem dieses Studio liegt
    sys.path.insert(0, str(_ab if _ab.is_dir() else PLUGIN / "werkzeug/abnahme"))
    import abnahme as AB
except Exception as e:                               # Plugin fehlt: Studio läuft trotzdem
    AB = None
    print("Abnahme nicht geladen:", e, flush=True)
try:                                                 # Schleife (Bauer ↔ Kritiker) kommt aus dem Plugin (werkzeug/schleife)
    _sl = HIER.parent / "werkzeug/schleife"
    sys.path.insert(0, str(_sl if _sl.is_dir() else PLUGIN / "werkzeug/schleife"))
    import schleife as SL
except Exception as e:
    SL = None
    print("Schleife nicht geladen:", e, flush=True)
for _name, _var in (("werkbank", "WB"), ("belege", "BL"), ("kunden", "KD")):   # Werkbank und Beleg-Archiv kommen aus dem Plugin (werkzeug/<name>)
    try:
        _p = HIER.parent / "werkzeug" / _name
        sys.path.insert(0, str(_p if _p.is_dir() else PLUGIN / "werkzeug" / _name))
        globals()[_var] = __import__(_name)
    except Exception as e:
        globals()[_var] = None
        print(f"{_name} nicht geladen:", e, flush=True)
ALT_KI = HEIM / "B-Roll-Auswertung/daten/ergebnisse"
VIDEO_ENDEN = (".mov", ".mp4", ".mxf", ".m4v")
FFMPEG = shutil.which("ffmpeg") or "/opt/homebrew/bin/ffmpeg"
FFPROBE = shutil.which("ffprobe") or "/opt/homebrew/bin/ffprobe"

for d in (DATEN, CACHE / "proxy", CACHE / "daumen", CACHE / "streifen", DATEN / "sicherungen"):
    d.mkdir(parents=True, exist_ok=True)

sperre = threading.RLock()


def lies_json(p, ersatz):
    try:
        return json.loads(Path(p).read_text(encoding="utf-8"))
    except Exception:
        return ersatz


def schreib_json(p, daten):
    p = Path(p)
    tmp = p.with_suffix(p.suffix + ".tmp")
    tmp.write_text(json.dumps(daten, ensure_ascii=False, indent=1), encoding="utf-8")
    os.replace(tmp, p)


def basis(name):
    """'2026-08 AZR_0453.MOV' -> 'azr_0453.mov' (so heißen die alten Auswertungen)."""
    return re.sub(r"^\d{4}-\d{2} ", "", name).lower()


def sicher(name):
    return re.sub(r"[^A-Za-z0-9._-]", "_", name)


# ---------------------------------------------------------------- Clip-Index
INDEX_DATEI = DATEN / "index.json"
index = lies_json(INDEX_DATEI, {})          # name -> {dauer, fps, b, h, codec, groesse}
ki = {}                                     # basis -> felder der KI-Beschreibung


alt_daumen = {}                             # schluessel -> Pfad des alten Vorschaubilds


def stamm(name):
    return re.sub(r"\.\w+$", "", basis(name))


def alt_merken(ziel, datei_name, wert):
    """Alte Auswertung heißt 'Drive 2026__2026-05 DSC_1091.MOV' oder nur 'C2821.mov'."""
    k = datei_name.split("__")[-1].lower()
    ziel[k] = wert
    ziel.setdefault(stamm(k), wert)


def alt_holen(quelle, name):
    return quelle.get(name.lower()) or quelle.get(stamm(name))


def lade_ki():
    for f in glob.glob(str(ALT_KI / "*.json")):
        d = lies_json(f, {})
        if d.get("felder"):
            alt_merken(ki, Path(f).name[:-5], d["felder"])
    for f in glob.glob(str(ALT_DAUMEN / "*.jpg")):
        alt_merken(alt_daumen, Path(f).name[:-4], f)


lage = {"namen": sorted(index), "ssd": False, "ssd2": False, "geprueft": False}


def platte(p):
    """Name, unter dem ein Ordner im Studio angezeigt wird: '/Volumes/X10 PRO/B-Roll' -> 'X10 PRO'."""
    p = Path(p)
    return p.parts[2] if len(p.parts) > 2 and p.parts[1] == "Volumes" else p.name


def clip_namen():
    return lage["namen"]


def lage_pruefen():
    """Fragt die SSDs ab. Läuft nur im Hintergrund: beim ersten Zugriff fragt macOS um Erlaubnis und hält so lange an."""
    try:
        ssd = BROLL.is_dir()
        if ssd:
            lage["namen"] = sorted(n for n in os.listdir(BROLL)
                                   if n.lower().endswith(VIDEO_ENDEN) and not n.startswith("."))
        elif not lage["namen"]:
            lage["namen"] = sorted(index)
        lage["ssd"] = ssd
        lage["ssd2"] = SSD.is_dir()
    except Exception:
        lage["ssd"] = False
    lage["geprueft"] = True


def messen(name):
    try:
        out = subprocess.run(
            [FFPROBE, "-v", "error", "-select_streams", "v:0", "-show_entries",
             "stream=codec_name,width,height,r_frame_rate:format=duration,size", "-of", "json",
             str(BROLL / name)], capture_output=True, text=True, timeout=60).stdout
        j = json.loads(out)
        s = j["streams"][0]
        z, n = s["r_frame_rate"].split("/")
        return {"dauer": round(float(j["format"]["duration"]), 3), "fps": round(float(z) / float(n), 3),
                "b": s["width"], "h": s["height"], "codec": s["codec_name"],
                "groesse": int(j["format"]["size"])}
    except Exception:
        return None


def index_fuellen():
    fehlt = [n for n in clip_namen() if n not in index]
    zaehler = 0
    for n in fehlt:
        m = messen(n)
        if m:
            with sperre:
                index[n] = m
            zaehler += 1
            if zaehler % 25 == 0:
                with sperre:
                    schreib_json(INDEX_DATEI, index)
    if zaehler:
        with sperre:
            schreib_json(INDEX_DATEI, index)


# ---------------------------------------------------------------- Bewertungen
STAND_DATEI = DATEN / "broll.json"
stand = lies_json(STAND_DATEI, None)


def importieren():
    """Einmalig: Abiels Punkte vom 24.11. und die ausführliche Bewertung vom 23.11. übernehmen."""
    s = {"clips": {}, "personen": ["sprecher", "team", "kunden"],
         "importiert": time.strftime("%Y-%m-%d %H:%M")}
    namen = clip_namen()
    nach_basis = {}
    for n in namen:
        nach_basis.setdefault(n.lower(), []).append(n)
        nach_basis.setdefault(stamm(n), []).append(n)
    for k, v in lies_json(HEIM / "B-Roll-Schnell/punkte.json", {}).items():
        n = k.split("__", 1)[-1]
        if v.get("punkte"):
            s["clips"].setdefault(n, {})["punkte"] = v["punkte"]
    for k, v in lies_json(HEIM / "B-Roll-Bewertung/bewertung.json", {}).items():
        kk = k.split("__")[-1].lower()
        for n in nach_basis.get(kk) or nach_basis.get(stamm(kk), []):
            c = s["clips"].setdefault(n, {})
            if v.get("notiz"): c["notiz"] = v["notiz"]
            if v.get("personen"): c["personen"] = v["personen"]
            if v.get("verwenden"): c["verwenden"] = v["verwenden"]
            if v.get("note") and "punkte" not in c: c["punkte"] = v["note"] * 2
    return s


def zeit_text(t):
    return "%d:%04.1f" % (int(t // 60), t % 60)


ARTEN = {"beste": "Beste Stelle", "gut": "Gut", "nein": "Nicht benutzen"}


LISTEN = {"kontext": "kontexte", "personen": "personen", "themen": "themen"}


def auswahl_schreiben():
    """Lesbare Fassung für Claude und für Abiel: alle Clips, zu denen Abiel etwas eingetragen hat."""
    z = ["# B-Roll-Auswahl aus dem AC Studio", "",
         "Stand %s. Automatisch geschrieben bei jedem Speichern. Quelle: `%s/broll.json`." % (time.strftime("%d.%m.%Y %H:%M"), "/".join(DATEN.parts[-2:])),
         "Zeiten in Minuten:Sekunden im Originalclip auf `%s`. Favoriten (★) und hohe Punkte zuerst nehmen. "
         "„Beste Stelle“ zuerst, „Nicht benutzen“ nie. `9:16 x` ist die Lage des Hochformat-Ausschnitts (0 = links, 100 = rechts). "
         "Kontext = Dreh oder Anlass, „Passt zu“ = wozu der Clip inhaltlich passt, Eigenschaften nennen auch Mängel." % BROLL, ""]
    felder = ("fav", "punkte", "marken", "kontext", "themen", "merk", "notiz", "personen")
    eintraege = [(n, c) for n, c in stand["clips"].items() if any(c.get(f) for f in felder)]
    eintraege.sort(key=lambda e: (-int(bool(e[1].get("fav"))), -(e[1].get("punkte") or 0), e[0]))
    for n, c in eintraege:
        kopf = "## %s%s" % ("★ " if c.get("fav") else "", n)
        if c.get("punkte"): kopf += "  (%s Punkte)" % c["punkte"]
        z.append(kopf)
        for titel, f in (("Kontext", "kontext"), ("Zu sehen", "personen"), ("Passt zu", "themen"), ("Eigenschaften", "merk"), ("Benutzt in", "benutzt")):
            if c.get(f): z.append("%s: %s" % (titel, ", ".join(c[f])))
        if c.get("notiz"): z.append("Notiz: " + c["notiz"])
        for m in sorted(c.get("marken") or [], key=lambda m: m["in"]):
            t = "- **%s** %s–%s" % (ARTEN.get(m.get("art"), m.get("art")), zeit_text(m["in"]), zeit_text(m["out"]))
            if m.get("text"): t += " · " + m["text"]
            if m.get("x") is not None: t += " · 9:16 x=%s" % m["x"]
            z.append(t)
        z.append("")
    if not eintraege:
        z.append("Noch nichts bewertet.")
    (DATEN / "B-Roll-Auswahl.md").write_text("\n".join(z), encoding="utf-8")


def stand_speichern():
    tag = DATEN / "sicherungen" / ("broll-%s.json" % time.strftime("%Y-%m-%d"))
    if not tag.exists() and STAND_DATEI.exists():
        shutil.copy2(STAND_DATEI, tag)
    schreib_json(STAND_DATEI, stand)
    auswahl_schreiben()


# ---------------------------------------------------------------- Vorschau-Videos
warteschlange = queue.PriorityQueue()
in_arbeit = set()
fehler = {}
laufend = [0]


def proxy_pfad(n): return CACHE / "proxy" / (sicher(n) + ".mp4")
def daumen_pfad(n): return CACHE / "daumen" / (sicher(n) + ".jpg")
def streifen_pfad(n): return CACHE / "streifen" / (sicher(n) + ".jpg")


def einreihen(name, vorrang=5):
    with sperre:
        if name in in_arbeit or proxy_pfad(name).exists():
            return
        in_arbeit.add(name)
    warteschlange.put((vorrang, time.time(), name))


def proxy_bauen(name):
    quelle = BROLL / name
    if not quelle.exists():
        raise RuntimeError("Original nicht gefunden (SSD X10 PRO angesteckt?)")
    m = index.get(name) or messen(name) or {}
    if m and name not in index:
        with sperre:
            index[name] = m
    fps = m.get("fps") or 25
    ziel_fps = fps / 2 if fps > 40 else fps
    ziel = proxy_pfad(name)
    tmp = ziel.with_suffix(".teil.mp4")
    r = subprocess.run(
        [FFMPEG, "-y", "-v", "error", "-hwaccel", "videotoolbox", "-i", str(quelle), "-map", "0:v:0", "-map", "0:a:0?",
         "-vf", "scale=960:540:flags=fast_bilinear,fps=%s,format=yuv420p" % ziel_fps,
         "-c:v", "h264_videotoolbox", "-b:v", "2200k", "-g", "8", "-c:a", "aac", "-b:a", "64k", "-ac", "1",
         "-movflags", "+faststart", str(tmp)], capture_output=True, text=True)
    if r.returncode != 0 or not tmp.exists():
        raise RuntimeError((r.stderr or "ffmpeg-Fehler")[-300:])
    os.replace(tmp, ziel)
    dauer = m.get("dauer") or 10
    subprocess.run([FFMPEG, "-y", "-v", "error", "-ss", str(dauer * 0.3), "-i", str(ziel), "-frames:v", "1",
                    "-vf", "scale=480:270", "-q:v", "4", str(daumen_pfad(name))], capture_output=True)
    subprocess.run([FFMPEG, "-y", "-v", "error", "-i", str(ziel), "-frames:v", "1",
                    "-vf", "fps=%f,scale=128:72,tile=24x1" % (24.0 / max(dauer, 0.5)), "-q:v", "5",
                    str(streifen_pfad(name))], capture_output=True)


def arbeiter():
    while True:
        _, _, name = warteschlange.get()
        laufend[0] += 1
        try:
            if not proxy_pfad(name).exists():
                proxy_bauen(name)
            fehler.pop(name, None)
        except Exception as e:
            fehler[name] = str(e)
        finally:
            laufend[0] -= 1
            with sperre:
                in_arbeit.discard(name)


def alles_einreihen():
    """Im Hintergrund alle Clips umrechnen, die besten zuerst."""
    for n in clip_namen():
        if not proxy_pfad(n).exists():
            p = (stand["clips"].get(n) or {}).get("punkte") or 0
            einreihen(n, 20 - p)


# ---------------------------------------------------------------- Dokumente
def md_lesen(p):
    try:
        t = Path(p).read_text(encoding="utf-8")
    except Exception:
        return None, {}
    kopf = {}
    m = re.match(r"^---\n(.*?)\n---\n", t, re.S)
    if m:
        for z in m.group(1).splitlines():
            if ":" in z and not z.startswith(" "):
                k, v = z.split(":", 1)
                kopf[k.strip()] = v.strip().strip('"')
            elif z.strip().startswith("type:"):
                kopf["type"] = z.split(":", 1)[1].strip()
        t = t[m.end():]
    return t, kopf


def doc(p, titel=None, gruppe=""):
    t, kopf = md_lesen(p)
    if t is None:
        return None
    p = Path(p)
    if not titel:
        m = re.search(r"^# (.+)$", t, re.M)
        titel = m.group(1) if m else p.stem
    return {"id": str(p), "titel": titel, "gruppe": gruppe, "pfad": str(p), "text": t,
            "info": kopf.get("description", ""), "art": kopf.get("type", ""),
            "geaendert": time.strftime("%d.%m.%Y", time.localtime(p.stat().st_mtime))}


def datum_aus_name(n):
    m = re.search(r"(\d{2})-(\d{2})(-abends)?", n)
    return (int(m.group(2)), int(m.group(1)), 1 if m.group(3) else 0) if m else (0, 0, 0)


STIL_WORTE = ("stil", "layout", "baukasten", "grafik", "proof", "shorts", "vorbild", "farbe", "ads-agentur")
docs_cache = {"zeit": 0, "daten": None}


def docs():
    return docs_cache["daten"] or docs_bauen(False)


def docs_bauen(mit_ssd=True):
    s = PLUGIN / "stilbuch"
    plugin = [doc(s / "LIESMICH.md", "Stilbuch: Einstieg", "Stilbuch"), doc(s / "marke.md", "Marke und Begriffe", "Stilbuch")]
    plugin += [doc(f, None, "Stilbuch: Regeln") for f in sorted((s / "regeln").glob("*.md"))]
    plugin += [doc(s / "technik.md", "Technik", "Stilbuch"), doc(s / "ordner.md", "Ordner und Platten", "Stilbuch"), doc(s / "lernlog.md", "Lernlog", "Stilbuch")]
    plugin += [doc(f, None, "Stilbuch: Maßstäbe") for f in sorted((s / "massstaebe").glob("*.md"))]
    plugin += [doc(f, None, "Stilbuch: Archiv") for f in sorted((s / "archiv").glob("*.md"))]
    plugin += [doc(f / "SKILL.md", "Skill " + f.name, "Skills") for f in sorted((PLUGIN / "skills").iterdir()) if (f / "SKILL.md").exists()]
    plugin = [d for d in plugin if d]
    skripte = sorted(str(p.relative_to(PLUGIN)) for p in (PLUGIN / "werkzeug").rglob("*")
                     if p.is_file() and p.suffix in (".py", ".mjs", ".cube", ".html", ".sh", ".swift"))
    plugin.append({"id": "skripte", "titel": "Werkzeug (%d Dateien)" % len(skripte), "gruppe": "Werkzeug", "pfad": str(PLUGIN / "werkzeug"),
                   "text": "# Werkzeug im Plugin\n\n" + "\n".join("- `%s`" % s for s in skripte), "info": "", "art": "", "geaendert": ""})
    mem = {p.stem: doc(p, None, "") for p in sorted(MEMORY.glob("*.md")) if p.name != "MEMORY.md"}
    for k, d in mem.items():
        if d:
            d["titel"] = k.replace("-", " ").capitalize() if d["titel"] == k else d["titel"]
    stil = [doc(HEIM / "Video-Stil.md", "Video-Stil und Content-Richtung", "Grundlage")]
    yt = lies_json(HEIM / "YouTube-Stil/bewertung.json", {})
    if yt.get("lesbar"):
        stil.append({"id": "yt-stil", "titel": "YouTube-Stil: Abiels Punkte je Variante", "gruppe": "YouTube", "pfad": str(HEIM / "YouTube-Stil/bewertung.json"),
                     "text": "# YouTube-Stil: Bewertung vom 20.11.\n\n" + "\n".join(
                         re.sub(r"^\s*(\d+)\s{2,}(.+)$", r"- **\1** \2", z) for z in
                         (yt["lesbar"] if isinstance(yt["lesbar"], list) else str(yt["lesbar"]).splitlines())),
                     "info": "", "art": "", "geaendert": ""})
    feedback, wissen = [], [doc(HEIM / "Team.md", None, "Team und Firma"), doc(HEIM / "Crashkurs.md", None, "Team und Firma"),
                            doc(HEIM / "LIESMICH.md", "LIESMICH", "Ordner")]
    for k, d in mem.items():
        if not d:
            continue
        if k.startswith("feedback"):
            d["gruppe"] = "Feedback"
            d["_s"] = datum_aus_name(k)
            feedback.append(d)
        elif any(w in k for w in STIL_WORTE):
            d["gruppe"] = "YouTube" if "youtube" in k or "shorts" in k else ("Ads" if "ad" in k.split("-")[0] or "vorbild" in k else "Allgemein")
            stil.append(d)
        else:
            d["gruppe"] = "Notizen von Claude"
            wissen.append(d)
    feedback.sort(key=lambda d: d.pop("_s"), reverse=True)
    projekte = []
    for i, wurzel in enumerate(MATERIAL if mit_ssd else ()):
        for p in sorted(glob.glob(str(wurzel / "*/*/Arbeitsdateien/NOTIZEN.md"))):
            pp = Path(p)
            d = doc(pp, pp.parent.parent.name, pp.parent.parent.parent.name + (" (%s)" % wurzel.parent.name if i else ""))
            if d:
                projekte.append(d)
    d = {"plugin": [x for x in plugin if x], "stil": [x for x in stil if x], "feedback": feedback,
         "wissen": [x for x in wissen if x], "projekte": projekte,
         "plugin_version": lies_json(PLUGIN / ".claude-plugin/plugin.json", {}).get("version", "?")}
    if mit_ssd or not docs_cache["daten"]:
        docs_cache.update(zeit=time.time(), daten=d)
    return d


def fertige_videos():
    aus = []
    for ordner, gruppe in ((HEIM / "Ads", "Ads (alt)"), (HEIM / "YouTube", "YouTube")):
        for p in sorted(ordner.glob("*.mp4")):
            aus.append({"name": p.name, "gruppe": gruppe, "pfad": str(p), "mb": round(p.stat().st_size / 1e6, 1),
                        "zeit": p.stat().st_mtime})
    for p in sorted((HEIM / "Studio").glob("*/*.mp4")):
        aus.append({"name": p.name, "gruppe": "Studio · " + p.parent.name, "pfad": str(p), "mb": round(p.stat().st_size / 1e6, 1),
                    "zeit": p.stat().st_mtime})
    aus.sort(key=lambda v: -v["zeit"])
    return aus


ERLAUBT = [str(HEIM), *map(str, MATERIAL), str(BROLL), str(MEMORY), str(DATEN.parent)]


def erlaubt(p):
    r = os.path.normpath(str(p))
    return os.path.isabs(r) and any(r == w or r.startswith(w + os.sep) for w in ERLAUBT)


EINGANG = DATEN / "eingang.json"


# ---------------------------------------------------------------- HTTP
class H(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def log_message(self, *a):
        pass

    def json(self, daten, code=200):
        b = json.dumps(daten, ensure_ascii=False).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(b)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(b)

    def datei(self, p, cache=False):
        p = Path(p)
        if not p.is_file():
            return self.json({"fehler": "nicht gefunden"}, 404)
        groesse = p.stat().st_size
        typ = mimetypes.guess_type(p.name)[0] or "application/octet-stream"
        if p.suffix == ".html": typ = "text/html; charset=utf-8"
        von, bis = 0, groesse - 1
        r = self.headers.get("Range")
        m = re.match(r"bytes=(\d*)-(\d*)", r or "")
        if m and (m.group(1) or m.group(2)):
            if m.group(1):
                von = int(m.group(1)); bis = int(m.group(2)) if m.group(2) else bis
            else:
                von = max(0, groesse - int(m.group(2)))
            bis = min(bis, groesse - 1)
            self.send_response(206)
            self.send_header("Content-Range", "bytes %d-%d/%d" % (von, bis, groesse))
        else:
            self.send_response(200)
        self.send_header("Content-Type", typ)
        self.send_header("Accept-Ranges", "bytes")
        self.send_header("Content-Length", str(max(0, bis - von + 1)))
        self.send_header("Cache-Control", "max-age=86400" if cache else "no-store")
        self.end_headers()
        try:
            with open(p, "rb") as f:
                f.seek(von)
                rest = bis - von + 1
                while rest > 0:
                    block = f.read(min(262144, rest))
                    if not block: break
                    self.wfile.write(block)
                    rest -= len(block)
        except (BrokenPipeError, ConnectionResetError):
            pass

    def do_GET(self):
        u = urllib.parse.urlparse(self.path)
        pfad = urllib.parse.unquote(u.path)
        q = urllib.parse.parse_qs(u.query)
        if pfad in ("/", "/index.html"):
            return self.datei(HIER / "index.html")
        if pfad == "/api/clips":
            namen = clip_namen()
            aus = []
            for n in namen:
                m = index.get(n, {})
                k = alt_holen(ki, n) or {}
                aus.append({"n": n, "d": m.get("dauer"), "fps": m.get("fps"), "b": m.get("b"), "h": m.get("h"),
                            "codec": m.get("codec"), "mb": round(m.get("groesse", 0) / 1e6), "p": proxy_pfad(n).exists(),
                            "ki": {x: k.get(x) for x in ("kurz", "personen", "handlung", "ort", "themen", "maengel", "beste_stelle",
                                                         "einstellung", "kamerabewegung", "note") if k.get(x)}})
            return self.json({"clips": aus, "stand": stand, "ssd": lage["ssd"], "ssd2": lage["ssd2"]})
        if pfad == "/api/stand":
            return self.json({"stempel": code_stempel()})
        if pfad == "/api/steuer/holen":
            return self.json(ST.holen(int(q.get("seit", ["0"])[0] or 0), q.get("client", ["?"])[0], q.get("app", ["0"])[0] == "1",
                                      min(float(q.get("warte", ["25"])[0]), 25.0)))
        if pfad == "/api/steuer/stand":
            return self.json(ST.stand())
        if pfad == "/api/steuer/ergebnis":
            return self.json(ST.ergebnis(int(q.get("nr", ["0"])[0]), float(q.get("warte", ["10"])[0])))
        if pfad == "/api/steuer/bild":
            n = re.sub(r"\D", "", q.get("nr", [""])[0])
            return self.datei(CACHE / "steuer" / f"bild-{n}.png")
        if pfad == "/api/status":
            fertig = len(list((CACHE / "proxy").glob("*.mp4"))) - len(list((CACHE / "proxy").glob("*.teil.mp4")))
            n = q.get("n", [None])[0]
            return self.json({"fertig": fertig, "gesamt": len(clip_namen()), "wartend": warteschlange.qsize(), "laufend": laufend[0],
                              "gemessen": len(index), "clip": {"p": proxy_pfad(n).exists(), "fehler": fehler.get(n)} if n else None,
                              "ssd": lage["ssd"], "ssd2": lage["ssd2"], "geprueft": lage["geprueft"],
                              "broll_platte": platte(BROLL), "material_platte": platte(SSD)})
        if pfad == "/api/docs":
            return self.json(docs())
        if pfad == "/api/videos":
            return self.json(fertige_videos())
        if pfad == "/api/eingang":
            return self.json(lies_json(EINGANG, []))
        if pfad in ("/abnahme", "/abnahme/") and AB:
            return self.datei(AB.SEITE / "index.html")
        if pfad.startswith("/abnahme/") and AB:
            f = Path(os.path.normpath(str(AB.SEITE / pfad[len("/abnahme/"):])))
            if str(f).startswith(str(AB.SEITE)):
                return self.datei(f)
        if pfad in ("/werkbank", "/werkbank/") and WB:
            return self.datei(WB.SEITE / "index.html")
        if pfad == "/api/werkbank" and WB:
            return self.json(WB.api_liste())
        if pfad.startswith("/werkbank/komp/") and WB:
            gid, _, rest = pfad[len("/werkbank/komp/"):].partition("/")
            try:
                return self.datei(WB.datei_pfad(gid, rest))
            except KeyError:
                return self.json({"fehler": "unbekannt"}, 404)
        if pfad.startswith("/werkbank/unterlage/") and WB:
            try:
                return self.datei(WB.unterlage_pfad(pfad[len("/werkbank/unterlage/"):]))
            except KeyError:
                return self.json({"fehler": "unbekannt"}, 404)
        if pfad in ("/belege", "/belege/") and BL:
            return self.datei(BL.SEITE / "index.html")
        if pfad == "/api/belege" and BL:
            return self.json(BL.api_liste())
        if pfad.startswith("/media/beleg/") and BL:
            try:
                return self.datei(BL.datei_pfad(pfad[len("/media/beleg/"):]), cache=True)
            except KeyError:
                return self.json({"fehler": "unbekannt"}, 404)
        if pfad in ("/kunden", "/kunden/") and KD:
            return self.datei(KD.SEITE / "index.html")
        if pfad == "/api/kunden" and KD:
            return self.json(KD.api_liste())
        if pfad.startswith("/media/kunde/") and KD:
            try:
                return self.datei(KD.bild_pfad(pfad[len("/media/kunde/"):]), cache=True)
            except KeyError:
                return self.json({"fehler": "unbekannt"}, 404)
        if pfad in ("/schleife", "/schleife/") and SL:
            return self.datei(SL.SEITE / "index.html")
        if pfad.startswith("/schleife/") and SL:
            f = Path(os.path.normpath(str(SL.SEITE / pfad[len("/schleife/"):])))
            if str(f).startswith(str(SL.SEITE)):
                return self.datei(f)
        if pfad == "/api/schleifen" and SL:
            return self.json(SL.liste())
        if pfad == "/api/schleife" and SL:
            try:
                return self.json(SL.zeige(q.get("id", [""])[0]))
            except KeyError as e:
                return self.json({"fehler": str(e)}, 404)
        if pfad == "/media/schleife" and SL:
            p = q.get("p", [""])[0]
            if SL.datei_erlaubt(p) and Path(p).suffix.lower() in (".mp4", ".mov", ".m4v", ".jpg", ".png", ".webp"):
                return self.datei(p, cache=Path(p).suffix.lower() == ".jpg")
            return self.json({"fehler": "nicht erlaubt"}, 403)
        if pfad == "/api/abnahme" and AB:
            return self.json(AB.api_liste())
        if pfad.startswith("/media/abnahme/") and AB:
            art, _, vid = pfad[len("/media/abnahme/"):].partition("/")
            try:
                return self.datei(AB.poster_pfad(vid) if art == "poster" else AB.video_pfad(vid), cache=(art == "poster"))
            except KeyError:
                return self.json({"fehler": "unbekannt"}, 404)
        if pfad.startswith("/media/proxy/"):
            n = pfad[len("/media/proxy/"):]
            if proxy_pfad(n).exists():
                return self.datei(proxy_pfad(n), cache=True)
            einreihen(n, 0)
            return self.json({"wartet": True}, 202)
        if pfad.startswith("/media/daumen/"):
            n = pfad[len("/media/daumen/"):]
            if daumen_pfad(n).exists():
                return self.datei(daumen_pfad(n), cache=True)
            alt = alt_holen(alt_daumen, n)
            return self.datei(alt) if alt else self.json({}, 404)
        if pfad.startswith("/media/streifen/"):
            return self.datei(streifen_pfad(pfad[len("/media/streifen/"):]), cache=True)
        if pfad == "/media/datei":
            p = q.get("p", [""])[0]
            if erlaubt(p) and Path(p).suffix.lower() in (".mp4", ".mov", ".jpg", ".png", ".mp3", ".wav", ".webp"):
                return self.datei(p)
            return self.json({"fehler": "nicht erlaubt"}, 403)
        if pfad.startswith("/baukasten/"):
            p = Path(os.path.normpath(str(HEIM / "Studio" / pfad[len("/baukasten/"):])))
            if str(p).startswith(str(HEIM / "Studio")):
                return self.datei(p / "index.html" if p.is_dir() else p)
        return self.json({"fehler": "unbekannt"}, 404)

    def do_POST(self):
        laenge = int(self.headers.get("Content-Length") or 0)
        try:
            d = json.loads(self.rfile.read(laenge) or b"{}")
        except Exception:
            return self.json({"fehler": "kein JSON"}, 400)
        pfad = urllib.parse.urlparse(self.path).path
        if pfad == "/api/steuer":
            if not d.get("befehl"):
                return self.json({"fehler": "befehl fehlt"}, 400)
            if d["befehl"] == "bild":                       # die Mac-App schreibt ihr Fensterbild hierhin
                (CACHE / "steuer").mkdir(parents=True, exist_ok=True)
                d["pfad"] = str(CACHE / "steuer" / f"bild-{int(time.time() * 1000)}.png")
            return self.json(dict(ST.befehl(d), pfad=d.get("pfad")))
        if pfad == "/api/steuer/stand":
            return self.json(ST.stand_setzen(d.get("client", "?"), bool(d.get("app")), d.get("stand") or {}, bool(d.get("weg"))))
        if pfad == "/api/steuer/erledigt":
            return self.json(ST.erledigt(d))
        if pfad == "/api/schleife" and SL:
            try:
                return self.json(SL.api_aktion(d))
            except KeyError as e:
                return self.json({"fehler": str(e)}, 404)
        if pfad == "/api/werkbank" and WB:
            try:
                return self.json(WB.api_aktion(d))
            except (KeyError, ValueError) as e:
                return self.json({"fehler": str(e)}, 400)
        if pfad == "/api/kunden" and KD:
            try:
                return self.json(KD.api_aktion(d))
            except (KeyError, ValueError) as e:
                return self.json({"fehler": str(e)}, 400)
        if pfad == "/api/belege" and BL:
            try:
                return self.json(BL.api_aktion(d))
            except (KeyError, ValueError) as e:
                return self.json({"fehler": str(e)}, 400)
        if pfad == "/api/abnahme" and AB:
            try:
                return self.json(AB.api_aktion(d))
            except (KeyError, ValueError) as e:
                return self.json({"fehler": str(e)}, 400)
        if pfad == "/api/clip":
            n, c = d.get("n"), d.get("c")
            if not n or not isinstance(c, dict):
                return self.json({"fehler": "n und c fehlen"}, 400)
            c = {k: v for k, v in c.items() if v not in (None, "", [], False)}
            c["geaendert"] = time.strftime("%Y-%m-%d %H:%M:%S")
            with sperre:
                stand["clips"][n] = c
                for f, l in LISTEN.items():
                    for p in c.get(f, []):
                        if p not in stand[l]: stand[l].append(p)
                stand_speichern()
            return self.json({"ok": True, "c": c})
        if pfad == "/api/mehrere":          # ein Feld bei vielen Clips auf einmal setzen
            namen, feld, wert = d.get("namen") or [], d.get("feld"), d.get("wert")
            if not namen or not (feld == "fav" or (feld in LISTEN and wert)):
                return self.json({"fehler": "namen, feld, wert fehlen"}, 400)
            with sperre:
                for n in namen:
                    c = stand["clips"].setdefault(n, {})
                    if feld == "fav":
                        if wert: c["fav"] = True
                        else: c.pop("fav", None)
                    elif d.get("weg"):
                        c[feld] = [x for x in c.get(feld, []) if x != wert]
                        if not c[feld]: del c[feld]
                    elif wert not in c.setdefault(feld, []):
                        c[feld].append(wert)
                    c["geaendert"] = time.strftime("%Y-%m-%d %H:%M:%S")
                if feld in LISTEN and wert not in stand[LISTEN[feld]]:
                    stand[LISTEN[feld]].append(wert)
                stand_speichern()
            return self.json({"ok": True})
        if pfad == "/api/liste":            # ein Preset überall entfernen
            liste, weg = d.get("feld"), d.get("weg")
            feld = {v: k for k, v in LISTEN.items()}.get(liste)
            if not feld or not weg:
                return self.json({"fehler": "feld und weg fehlen"}, 400)
            with sperre:
                stand[liste] = [x for x in stand[liste] if x != weg]
                for c in stand["clips"].values():
                    if weg in c.get(feld, []):
                        c[feld] = [x for x in c[feld] if x != weg]
                        if not c[feld]: del c[feld]
                stand_speichern()
            return self.json({"ok": True})
        if pfad == "/api/eingang":
            with sperre:
                liste = lies_json(EINGANG, [])
                if d.get("neu"):
                    liste.insert(0, {"id": "%d" % (time.time() * 1000), "text": d["neu"], "art": d.get("art", "notiz"),
                                     "zeit": time.strftime("%Y-%m-%d %H:%M"), "erledigt": False})
                for e in liste:
                    if e["id"] == d.get("id"):
                        if "erledigt" in d: e["erledigt"] = d["erledigt"]
                        if "text" in d: e["text"] = d["text"]
                if d.get("loeschen"):
                    liste = [e for e in liste if e["id"] != d["loeschen"]]
                schreib_json(EINGANG, liste)
            return self.json(liste)
        if pfad == "/api/finder":
            p = d.get("p") or (str(BROLL / d["n"]) if d.get("n") and "/" not in d["n"] else "")
            if erlaubt(p) and Path(p).exists():
                subprocess.Popen(["open", "-R", p])
                return self.json({"ok": True})
            return self.json({"fehler": "Datei nicht da (SSD angesteckt?)"}, 404)
        if pfad == "/api/vorschauen":
            alles_einreihen()
            return self.json({"ok": True})
        return self.json({"fehler": "unbekannt"}, 404)


# ---- Immer aktuell: Stand-Stempel für die Seite und Neustart bei geänderten Python-Dateien ----
GESTARTET = time.time()
BEOBACHTET = ["abnahme", "schleife", "werkbank", "belege", "kunden"]


def beobachtete_dateien():
    w = HIER.parent / "werkzeug"
    fs = [HIER / "app.py", HIER / "steuerung.py", HIER / "index.html", w / "einstellungen.py"]
    for n in BEOBACHTET:
        d = w / n
        if d.is_dir():
            fs += [f for f in d.rglob("*") if f.suffix in (".py", ".html", ".js", ".css") and f.is_file() and "__pycache__" not in f.parts]
    return fs


def mtimes():
    aus = {}
    for f in beobachtete_dateien():
        try:
            aus[str(f)] = f.stat().st_mtime
        except OSError:
            pass
    return aus


def code_stempel():
    m = mtimes()
    return "%d-%d" % (int(GESTARTET), int(max(m.values()) * 1000) if m else 0)


def code_waechter():
    """Nur unter launchd (KeepAlive): ändert sich eine .py-Datei des Studios und lässt sie sich übersetzen, beendet sich der Server,
    launchd startet ihn mit dem neuen Code neu. Die Seite merkt den neuen Stempel und lädt von selbst neu."""
    start_m = {f: t for f, t in mtimes().items() if f.endswith(".py")}
    while True:
        time.sleep(2)
        jetzt = {f: t for f, t in mtimes().items() if f.endswith(".py")}
        geaendert = [f for f, t in jetzt.items() if start_m.get(f) != t]
        if not geaendert:
            continue
        time.sleep(2)                                 # warten, bis alle Dateien geschrieben sind
        if {f: t for f, t in mtimes().items() if f.endswith(".py")} != jetzt:
            continue
        try:
            for f in geaendert:
                compile(Path(f).read_text(encoding="utf-8"), f, "exec")
        except Exception as e:
            print("Code geändert, aber fehlerhaft – kein Neustart:", e, flush=True)
            start_m = jetzt
            continue
        print("Code geändert (%s) – Neustart" % ", ".join(Path(f).name for f in geaendert), flush=True)
        os._exit(0)


class Server(ThreadingHTTPServer):
    daemon_threads = True
    request_queue_size = 64

    def server_bind(self):          # ohne die langsame Namensabfrage von HTTPServer
        import socketserver
        socketserver.TCPServer.server_bind(self)
        self.server_name, self.server_port = "localhost", PORT


def start():
    global stand
    lade_ki()
    neu = stand is None
    if neu:
        stand = {"clips": {}, "personen": []}
    stand.setdefault("clips", {})
    for l in LISTEN.values():
        stand.setdefault(l, [])
    for _ in range(3):
        threading.Thread(target=arbeiter, daemon=True).start()

    def hintergrund():
        global stand
        erste = True
        while True:
            lage_pruefen()
            try:
                docs_bauen(True)
            except Exception:
                pass
            if erste:
                erste = False
                if False and neu and lage["namen"]:
                    with sperre:
                        alt = stand["clips"]
                        stand = importieren()
                        stand["clips"].update(alt)
                        stand_speichern()
                index_fuellen()
                if "--ohne-vorschauen" not in sys.argv:
                    alles_einreihen()
            time.sleep(30)
    threading.Thread(target=hintergrund, daemon=True).start()

    def index_nachladen():          # vorschauen.py schreibt index.json von außen fort
        while True:
            time.sleep(20)
            neu_index = lies_json(INDEX_DATEI, {})
            with sperre:
                for k, v in neu_index.items():
                    index.setdefault(k, v)
            if not lage["ssd"] and len(index) > len(lage["namen"]):
                lage["namen"] = sorted(index)
    threading.Thread(target=index_nachladen, daemon=True).start()
    if os.environ.get("XPC_SERVICE_NAME") == "de.agentur-consulting.studio":
        threading.Thread(target=code_waechter, daemon=True).start()
    print("AC Studio läuft: http://localhost:%d" % PORT, flush=True)
    Server(("127.0.0.1", PORT), H).serve_forever()


if __name__ == "__main__":
    start()
