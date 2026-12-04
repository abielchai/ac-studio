#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Einrichtung des Plugins agentur-consulting auf einem Mac (nur Standardbibliothek).

  einrichten.py pruefen [--json] [--ohne-resolve]   Voraussetzungen prüfen; sagt, was fehlt und wie man es installiert
  einrichten.py einrichten [Optionen] [--trocken]   Einstellungen, Ordner, leere Datendateien, Arbeitskopie, LaunchAgent anlegen
  einrichten.py zeige                               alle Einstellungen und woher sie kommen

Optionen für `einrichten` (alle frei; was nicht angegeben ist, bleibt beim Standard = Abiels Pfade):
  --heim PFAD            Hauptordner (Standard ~/Agentur Consulting)
  --studio PFAD          Ordner des AC Studio (Standard {heim}/AC Studio)
  --port ZAHL            Port des AC Studio (Standard 8800)
  --arbeitskopie PFAD    Git-Arbeitskopie des Plugins (Standard {heim}/Plugin)
  --python PFAD          Python mit den Paketen (Standard ~/.venvs/ac/bin/python)
  --platten "A,B"        SSD-Namen unter /Volumes, die beim Start gemeldet werden ("" = keine)
  --material "P1,P2"     Ordner mit Arbeitsmaterial; liegt einer nicht unter /Volumes, wird er mit der Gliederung angelegt
  --broll PFAD           Ordner mit allen B-Roll-Clips
  --label NAME           Name des LaunchAgent (Standard de.agentur-consulting.studio)
  --ohne-launchagent     keinen LaunchAgent schreiben
  --laden                LaunchAgent sofort starten (launchctl), nur wenn der Port frei ist
  --trocken              nur zeigen, was passieren würde

Grundsätze: Es wird nie etwas überschrieben oder gelöscht. Vorhandene Dateien, ein vorhandener LaunchAgent und eine vorhandene
Arbeitskopie bleiben, wie sie sind. An DaVinci Resolve wird nichts verändert; es wird nur geprüft.
"""
import argparse
import importlib.util
import json
import os
import platform
import plistlib
import pwd
import shutil
import socket
import subprocess
import sys
from pathlib import Path

HIER = Path(__file__).resolve().parent
WERKZEUG = HIER.parent
PLUGIN = WERKZEUG.parent                               # agentur-consulting/
sys.path.insert(0, str(WERKZEUG))
import einstellungen as E  # noqa: E402

PAKETE = {"numpy": "numpy", "cv2": "opencv-python", "PIL": "pillow", "scipy": "scipy", "faster_whisper": "faster-whisper"}
GLIEDERUNG = ("00. Infos & Werte", "01. Reels", "02. Ads", "03. YouTube", "04. B-Roll", "05. Referenzen")
ERGEBNISSE = ("Ads", "YouTube", "Reels")
RESOLVE_APP = Path("/Applications/DaVinci Resolve/DaVinci Resolve.app")
RESOLVE_API = Path("/Library/Application Support/Blackmagic Design/DaVinci Resolve/Developer/Scripting")
RESOLVE_LIB = RESOLVE_APP / "Contents/Libraries/Fusion/fusionscript.so"
SUCHPFAD = os.pathsep.join([os.environ.get("PATH", ""), "/opt/homebrew/bin", "/usr/local/bin", "/usr/bin", "/bin"])


def finde(prog):
    return shutil.which(prog, path=SUCHPFAD)


def lauf(cmd, zeit=20):
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=zeit)
        return r.returncode, (r.stdout or "").strip(), (r.stderr or "").strip()
    except Exception as e:
        return 1, "", str(e)


# ---------------------------------------------------------------- Prüfen
def punkt(name, ok, text, abhilfe="", pflicht=True):
    return {"name": name, "ok": bool(ok), "pflicht": pflicht, "text": text, "abhilfe": abhilfe}


def pruefe_python_umgebung():
    py = E.wert("python")
    venv = py.parent.parent
    anlegen = f'python3 -m venv "{venv}" && "{py}" -m pip install ' + " ".join(PAKETE.values())
    if not py.exists():
        return punkt("Python-Umgebung", False, f"{py} fehlt",
                     f"Anlegen (lädt etwa 1–2 GB): {anlegen}\n"
                     f"Oder ein anderes Python mit diesen Paketen nehmen: einrichten.py einrichten --python <pfad>")
    code = "import importlib.util as u, json; print(json.dumps({m: bool(u.find_spec(m)) for m in %r}))" % list(PAKETE)
    rc, out, err = lauf([str(py), "-c", code])
    if rc:
        return punkt("Python-Umgebung", False, f"{py} startet nicht: {err[-200:]}", f"Neu anlegen: {anlegen}")
    da = json.loads(out)
    fehlt = [PAKETE[m] for m, ok in da.items() if not ok]
    rc, ver, _ = lauf([str(py), "-c", "import sys; print('%d.%d' % sys.version_info[:2])"])
    if fehlt:
        return punkt("Python-Umgebung", False, f"{py} (Python {ver}), es fehlen: {', '.join(fehlt)}",
                     f'"{py}" -m pip install ' + " ".join(fehlt))
    return punkt("Python-Umgebung", True, f"{py} (Python {ver}) mit " + ", ".join(PAKETE.values()))


def pruefe_resolve(mit_verbindung=True):
    aus = []
    if not RESOLVE_APP.exists():
        aus.append(punkt("DaVinci Resolve", False, "nicht installiert (/Applications/DaVinci Resolve)",
                         "DaVinci Resolve Studio von blackmagicdesign.com installieren. Die kostenlose Fassung erlaubt keine Skripte von außen."))
        return aus
    info = RESOLVE_APP / "Contents/Info.plist"
    try:
        p = plistlib.loads(info.read_bytes())
    except Exception:
        p = {}
    name, ver = p.get("CFBundleName") or "DaVinci Resolve", p.get("CFBundleShortVersionString", "?")
    aus.append(punkt("DaVinci Resolve", True, f"{name} {ver} (Skripte von außen gehen nur mit der Studio-Fassung; "
                                              "das lässt sich nur über die Verbindung unten erkennen)"))
    aus.append(punkt("Resolve-Skriptschnittstelle", RESOLVE_API.is_dir() and RESOLVE_LIB.exists(),
                     f"{RESOLVE_API} und fusionscript.so " + ("da" if RESOLVE_API.is_dir() and RESOLVE_LIB.exists() else "fehlen"),
                     "Resolve neu installieren (die Skriptschnittstelle gehört zur Installation)."))
    erklaerung = ("In Resolve: DaVinci Resolve > Einstellungen (Preferences) > System > General > „External scripting using“ auf "
                  "„Local“ stellen, dann Resolve neu starten. Das macht der Nutzer selbst; das Plugin ändert an Resolve nichts.")
    laeuft = lauf(["pgrep", "-x", "Resolve"])[0] == 0
    if not mit_verbindung or not laeuft:
        aus.append(punkt("Resolve: Skripte von außen", None,
                         "nicht geprüft (" + ("Resolve läuft nicht" if not laeuft else "übersprungen") + "); geht nur bei laufendem Resolve",
                         erklaerung, pflicht=False))
        return aus
    code = ("import os, sys; sys.path.append(os.path.join(%r, 'Modules')); os.environ['RESOLVE_SCRIPT_API']=%r; "
            "os.environ['RESOLVE_SCRIPT_LIB']=%r; import DaVinciResolveScript as d; r=d.scriptapp('Resolve'); "
            "print(r.GetVersionString() if r else 'KEINE')") % (str(RESOLVE_API), str(RESOLVE_API), str(RESOLVE_LIB))
    rc, out, err = lauf([sys.executable, "-c", code], zeit=25)
    if rc == 0 and out and out != "KEINE":
        aus.append(punkt("Resolve: Skripte von außen", True, f"Verbindung klappt (Resolve {out}), „External scripting“ steht auf Local"))
    else:
        aus.append(punkt("Resolve: Skripte von außen", False,
                         "Resolve läuft, nimmt aber keine Skripte an" + (f" ({err.splitlines()[-1][:120]})" if err else ""),
                         erklaerung + " Hängt Resolve an einem Hinweisfenster, steht dort meist der Grund."))
    return aus


def pruefen(mit_resolve=True):
    pk = []
    mac = sys.platform == "darwin"
    pk.append(punkt("macOS", mac, platform.mac_ver()[0] and "macOS " + platform.mac_ver()[0] or sys.platform,
                    "Das Plugin braucht einen Mac (Vision-Framework, LaunchAgent, Resolve-Pfade)."))
    pk.append(punkt("Python 3", sys.version_info >= (3, 9), "Python %d.%d (%s)" % (*sys.version_info[:2], sys.executable),
                    "xcode-select --install (bringt python3) oder Python von python.org"))
    pk.append(pruefe_python_umgebung())
    ff = [p for p in ("ffmpeg", "ffprobe") if not finde(p)]
    pk.append(punkt("ffmpeg", not ff, "ffmpeg und ffprobe: " + (finde("ffmpeg") or "") if not ff else "es fehlt: " + ", ".join(ff),
                    "brew install ffmpeg   (Homebrew vorher von https://brew.sh)"))
    rc, xp, _ = lauf(["xcode-select", "-p"])
    swift = finde("swiftc")
    pk.append(punkt("Swift (xcode-select)", rc == 0 and swift, f"Entwicklerwerkzeuge {xp}, swiftc {swift}" if rc == 0 and swift else
                    "Entwicklerwerkzeuge fehlen (für ac gesicht: werkzeug/ac/vision.swift)", "xcode-select --install"))
    pk.append(punkt("git", finde("git"), finde("git") or "fehlt (für die Arbeitskopie und den Skill feedback)", "xcode-select --install"))
    pk += pruefe_resolve(mit_resolve)
    hf = finde("deno") or finde("npx")
    pk.append(punkt("HyperFrames (deno oder npx)", hf, hf or "weder deno noch npx gefunden",
                    "brew install deno   (oder Node.js mit npx); nur für Grafik-Stücke nötig", pflicht=False))
    schl = Path("~/.config/agentur-consulting/keys.env").expanduser()
    namen = []
    if schl.is_file():
        for z in schl.read_text(encoding="utf-8", errors="ignore").splitlines():
            z = z.strip()
            if z and not z.startswith("#") and "=" in z and z.split("=", 1)[1].strip():
                namen.append(z.split("=", 1)[0].replace("export ", "").strip())
    pk.append(punkt("Schlüssel (keys.env)", bool(namen), f"{schl}: " + (", ".join(namen) + " gesetzt (Werte nicht gezeigt)" if namen else
                    ("leer" if schl.is_file() else "fehlt")),
                    f"Nur für bezahlte Dienste nötig (z. B. ElevenLabs). Datei {schl} selbst anlegen, eine Zeile je Schlüssel: NAME=wert. "
                    "Nie ins Repo, nie in den Chat.", pflicht=False))
    return pk


def zeige_pruefung(pk):
    z = []
    for p in pk:
        zeichen = "✓" if p["ok"] else ("–" if p["ok"] is None or not p["pflicht"] else "✗")
        z.append(f"{zeichen} {p['name']}: {p['text']}")
        if not p["ok"] and p["abhilfe"]:
            z += ["    So geht's: " + t for t in p["abhilfe"].splitlines()]
    fehlt = [p["name"] for p in pk if p["pflicht"] and p["ok"] is False]
    z.append("")
    z.append("Ergebnis: alles Nötige ist da." if not fehlt else "Ergebnis: es fehlt noch " + ", ".join(fehlt) + ".")
    return "\n".join(z), (1 if fehlt else 0)


# ---------------------------------------------------------------- Einrichten
class Plan:
    def __init__(self, trocken):
        self.trocken = trocken
        self.zeilen = []

    def sag(self, text):
        self.zeilen.append(text)

    def ordner(self, p, wozu):
        p = Path(p)
        if p.is_dir():
            self.sag(f"= {wozu}: {p} (schon da)")
            return
        self.sag(f"+ {wozu}: {p}")
        if not self.trocken:
            p.mkdir(parents=True, exist_ok=True)

    def datei(self, p, inhalt, wozu):
        p = Path(p)
        if p.exists():
            self.sag(f"= {wozu}: {p} (schon da, bleibt)")
            return False
        self.sag(f"+ {wozu}: {p}")
        if not self.trocken:
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(inhalt, encoding="utf-8")
        return True


def einstellungen_schreiben(plan, neu):
    """Nur die angegebenen Werte in die Datei schreiben (vorhandene Werte bleiben, außer sie werden ausdrücklich neu gesetzt)."""
    f = E.datei()
    alt = {}
    if f.is_file():
        try:
            alt = json.loads(f.read_text(encoding="utf-8"))
        except Exception as e:
            plan.sag(f"! Einstellungsdatei {f} ist kaputt ({e}); sie bleibt unverändert. Bitte von Hand reparieren oder umbenennen.")
            return
    d = dict(alt)
    d.update(neu)
    d["_erklaerung"] = {"hinweis": "Nicht genannte Werte = Standard (Abiels Pfade). Anzeigen: python3 werkzeug/einstellungen.py",
                        **{k: v for k, v in E.ERKLAERUNG.items()}}
    if alt == d:
        plan.sag(f"= Einstellungen: {f} (unverändert)")
        return
    geaendert = {k: v for k, v in neu.items() if alt.get(k) != v}
    plan.sag(("~ " if f.is_file() else "+ ") + f"Einstellungen: {f}" + (" – " + ", ".join(f"{k}={json.dumps(v, ensure_ascii=False)}" for k, v in geaendert.items()) if geaendert else ""))
    if not plan.trocken:
        f.parent.mkdir(parents=True, exist_ok=True)
        tmp = f.with_suffix(".tmp")
        tmp.write_text(json.dumps(d, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        os.replace(tmp, f)


def marktplatz_quelle():
    """Ordner, aus dem Claude Code das Plugin installiert hat (Klon von GitHub oder lokaler Ordner)."""
    f = Path.home() / ".claude/plugins/known_marketplaces.json"
    try:
        d = json.loads(f.read_text(encoding="utf-8"))
        for name, m in d.items():
            p = Path(m.get("installLocation", ""))
            if (p / "agentur-consulting" / "stilbuch").is_dir():
                return p
    except Exception:
        pass
    return None


def git_ok():
    return finde("git")


def git(*a, cwd=None):
    name = lauf(["git", "config", "--global", "user.name"])[1]
    extra = [] if name else ["-c", "user.name=Einrichtung", "-c", "user.email=einrichtung@localhost"]
    return subprocess.run(["git", *extra, *a], cwd=cwd, capture_output=True, text=True)


def arbeitskopie_anlegen(plan):
    ak = E.arbeitskopie()
    if (ak / "agentur-consulting" / "stilbuch").is_dir():
        plan.sag(f"= Arbeitskopie: {ak} (schon da; Stilbuch wird dort gelesen und geschrieben)")
        return True
    if ak.exists() and any(ak.iterdir()):
        plan.sag(f"! Arbeitskopie: {ak} gibt es schon, aber ohne agentur-consulting/stilbuch. Bleibt unberührt; "
                 "anderen Ort wählen: einrichten.py einrichten --arbeitskopie <pfad>")
        return False
    if not git_ok():
        plan.sag("! Arbeitskopie: git fehlt (xcode-select --install), deshalb nicht angelegt.")
        return False
    quelle = marktplatz_quelle()
    if quelle and (quelle / ".git").exists():
        plan.sag(f"+ Arbeitskopie: {ak} (git clone aus {quelle}, ohne Internet)")
        if not plan.trocken:
            ak.parent.mkdir(parents=True, exist_ok=True)
            r = git("clone", "-q", str(quelle), str(ak))
            if r.returncode:
                plan.sag("! git clone fehlgeschlagen: " + r.stderr[-300:])
                return False
        return True
    # Kein Git-Klon da: das Plugin hineinkopieren und ein neues Repo daraus machen
    q = quelle / "agentur-consulting" if quelle else PLUGIN
    plan.sag(f"+ Arbeitskopie: {ak} (Kopie von {q}, neues Git-Repo)")
    if not plan.trocken:
        ziel = ak / "agentur-consulting"
        shutil.copytree(q, ziel, ignore=shutil.ignore_patterns("__pycache__", "*.pyc", ".DS_Store"))
        mp = ak / ".claude-plugin" / "marketplace.json"           # damit die Arbeitskopie auch als Marktplatz taugt
        mp.parent.mkdir(parents=True, exist_ok=True)
        if quelle and (quelle / ".claude-plugin" / "marketplace.json").is_file():
            shutil.copy2(quelle / ".claude-plugin" / "marketplace.json", mp)
        else:
            mp.write_text(json.dumps({"name": "agentur-consulting", "owner": {"name": "lokal"},
                                      "plugins": [{"name": "agentur-consulting", "source": "./agentur-consulting"}]},
                                     ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        git("init", "-q", cwd=ak)
        git("add", "-A", cwd=ak)
        r = git("commit", "-q", "-m", "Arbeitskopie angelegt (Einrichtung)", cwd=ak)
        if r.returncode:
            plan.sag("! erster Commit fehlgeschlagen: " + r.stderr[-300:])
    return True


def studio_programm():
    """app.py, das der LaunchAgent startet: aus der Arbeitskopie (bleibt stabil), sonst aus diesem Plugin."""
    a = E.arbeitskopie() / "agentur-consulting" / "studio" / "app.py"
    return a if a.is_file() else PLUGIN / "studio" / "app.py"


def port_belegt(port):
    with socket.socket() as s:
        s.settimeout(0.5)
        return s.connect_ex(("127.0.0.1", port)) == 0


def echter_heimordner():
    return Path(pwd.getpwuid(os.getuid()).pw_dir).resolve() == Path.home().resolve()


def launchagent(plan, label, laden):
    plist = Path.home() / "Library/LaunchAgents" / f"{label}.plist"
    port = E.port()
    if plist.exists():
        try:
            alt = plistlib.loads(plist.read_bytes())
            plan.sag(f"= LaunchAgent: {plist} (schon da, bleibt; startet {' '.join(alt.get('ProgramArguments', []))})")
        except Exception:
            plan.sag(f"= LaunchAgent: {plist} (schon da, bleibt)")
        if echter_heimordner() and lauf(["launchctl", "print", f"gui/{os.getuid()}/{label}"])[0] == 0:
            plan.sag(f"  läuft (http://localhost:{port})")
            return
    else:
        py = E.wert("python")
        py = py if py.exists() else Path(finde("python3") or "/usr/bin/python3")
        app = studio_programm()
        env = {"PATH": "/opt/homebrew/bin:/usr/local/bin:/usr/bin:/bin"}
        if os.environ.get("AC_EINSTELLUNGEN"):
            env["AC_EINSTELLUNGEN"] = str(E.datei())
        d = {"Label": label, "ProgramArguments": [str(py), str(app)], "WorkingDirectory": str(E.studio()),
             "EnvironmentVariables": env, "RunAtLoad": True, "KeepAlive": True, "ThrottleInterval": 10,
             "StandardOutPath": str(E.studio_cache() / "server.log"), "StandardErrorPath": str(E.studio_cache() / "server.log")}
        plan.sag(f"+ LaunchAgent: {plist} (startet beim Anmelden: {py} {app}, http://localhost:{port})")
        if not plan.trocken:
            plist.parent.mkdir(parents=True, exist_ok=True)
            plist.write_bytes(plistlib.dumps(d))
    if not laden:
        plan.sag(f"  Starten ohne Neuanmeldung: launchctl bootstrap gui/$(id -u) \"{plist}\"")
        return
    if not echter_heimordner():
        plan.sag("! LaunchAgent nicht gestartet: HOME ist nicht der echte Benutzerordner (Test?).")
    elif port_belegt(port):
        plan.sag(f"! LaunchAgent nicht gestartet: auf Port {port} läuft schon etwas (vielleicht das AC Studio). "
                 f"Anderen Port: einrichten.py einrichten --port <zahl>, dann den LaunchAgent neu schreiben lassen.")
    elif plan.trocken:
        plan.sag(f"  würde starten: launchctl bootstrap gui/{os.getuid()} {plist}")
    else:
        rc, out, err = lauf(["launchctl", "bootstrap", f"gui/{os.getuid()}", str(plist)])
        plan.sag(f"+ LaunchAgent gestartet: http://localhost:{port}" if rc == 0 else f"! launchctl: {err or out}")


def einrichten(a):
    plan = Plan(a.trocken)
    neu = {}
    if a.heim: neu["heim"] = a.heim
    if a.studio: neu["studio"] = a.studio
    if a.port: neu["studio_port"] = a.port
    if a.arbeitskopie: neu["arbeitskopie"] = a.arbeitskopie
    if a.python: neu["python"] = a.python
    if a.platten is not None: neu["platten"] = [t.strip() for t in a.platten.split(",") if t.strip()]
    if a.material is not None: neu["material"] = [t.strip() for t in a.material.split(",") if t.strip()]
    if a.broll: neu["broll"] = a.broll
    if a.label: neu["studio_label"] = a.label
    if a.speicher_platte is not None: neu["ac_speicher_platte"] = a.speicher_platte

    plan.sag("Einstellungen")
    einstellungen_schreiben(plan, neu)
    if not a.trocken:
        E.roh(neu_laden=True)
    else:                                          # im Trockenlauf die neuen Werte nur für die Anzeige annehmen
        for k, v in neu.items():
            os.environ[E.UMGEBUNG[k]] = ":".join(v) if isinstance(v, list) else str(v)
        E.roh(neu_laden=True)

    plan.sag("Ordner")
    h = E.heim()
    frisch = not h.is_dir()
    plan.ordner(h, "Hauptordner")
    if frisch:                                     # nur bei einem neuen Hauptordner; ein vorhandener bleibt, wie er ist
        for n in ERGEBNISSE:
            plan.ordner(h / n, "fertige Videos")
    for m in E.material():
        if str(m).startswith("/Volumes/"):
            plan.sag(f"{'=' if m.is_dir() else '-'} Material auf Platte: {m} ({'da' if m.is_dir() else 'nicht angesteckt; wird nie angelegt'})")
        else:
            plan.ordner(m, "Material")
            for g in GLIEDERUNG:
                plan.ordner(m / g, "  Bereich")
    b = E.broll()
    if str(b).startswith("/Volumes/"):
        plan.sag(f"{'=' if b.is_dir() else '-'} B-Rolls auf Platte: {b} ({'da' if b.is_dir() else 'nicht angesteckt'})")
    else:
        plan.ordner(b, "B-Rolls")
    plan.ordner(E.wert("ac_speicher"), "Zwischenspeicher der Messwerkzeuge (ac)")

    plan.sag("AC Studio")
    s = E.studio()
    plan.ordner(E.studio_daten(), "Daten")
    for n in ("proxy", "daumen", "streifen", "abnahme"):
        plan.ordner(E.studio_cache() / n, "Zwischenspeicher")
    leer = {"abnahme.json": "[]\n", "eingang.json": "[]\n", "index.json": "{}\n",
            "broll.json": json.dumps({"clips": {}, "personen": [], "kontexte": [], "themen": []}, indent=1) + "\n"}
    for n, inhalt in leer.items():
        plan.datei(E.studio_daten() / n, inhalt, "leere Datendatei")
    plan.ordner(E.studio_daten() / "sicherungen", "Sicherungen")

    plan.sag("Arbeitskopie (Stilbuch, das der Skill feedback beschreibt)")
    ak = arbeitskopie_anlegen(plan)

    if a.ohne_launchagent:
        plan.sag("LaunchAgent: übersprungen (--ohne-launchagent)")
    else:
        plan.sag("LaunchAgent (startet das AC Studio beim Anmelden)")
        if not ak and not a.trocken:
            plan.sag("  Hinweis: ohne Arbeitskopie startet der LaunchAgent das Studio aus diesem Plugin-Ordner; "
                     "nach einem Plugin-Update kann dieser Pfad wegfallen.")
        launchagent(plan, E.wert("studio_label"), a.laden)

    kopf = "TROCKENLAUF – es wurde nichts verändert.\n" if a.trocken else ""
    legende = "\n(+ angelegt, = schon da, ~ geändert, - fehlt, ! Hinweis)"
    print(kopf + "\n".join(plan.zeilen) + legende)
    return 0


def main(argv=None):
    p = argparse.ArgumentParser(prog="einrichten.py", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    u = p.add_subparsers(dest="befehl", required=True)
    pr = u.add_parser("pruefen")
    pr.add_argument("--json", action="store_true")
    pr.add_argument("--ohne-resolve", action="store_true", help="keine Verbindung zu einem laufenden Resolve versuchen")
    e = u.add_parser("einrichten")
    for o in ("heim", "studio", "arbeitskopie", "python", "broll", "label"):
        e.add_argument("--" + o)
    e.add_argument("--port", type=int)
    e.add_argument("--platten")
    e.add_argument("--material")
    e.add_argument("--speicher-platte", dest="speicher_platte", help='Zwischenspeicher von ac auf einer Platte ("" = nie)')
    e.add_argument("--ohne-launchagent", action="store_true")
    e.add_argument("--laden", action="store_true")
    e.add_argument("--trocken", action="store_true")
    u.add_parser("zeige")
    a = p.parse_args(argv)
    if a.befehl == "pruefen":
        pk = pruefen(not a.ohne_resolve)
        if a.json:
            print(json.dumps(pk, ensure_ascii=False, indent=1))
            return 1 if any(x["pflicht"] and x["ok"] is False for x in pk) else 0
        text, rc = zeige_pruefung(pk)
        print(text)
        return rc
    if a.befehl == "einrichten":
        return einrichten(a)
    if a.befehl == "zeige":
        print(E.anzeigen())
        return 0


if __name__ == "__main__":
    sys.exit(main())
