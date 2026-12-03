# -*- coding: utf-8 -*-
"""Führt Bau-, Standbild-, Caption- und Grenzbild-Schritte nacheinander aus und startet Resolve vorsorglich neu.
Grund: Resolve 21.1 stürzte am 26.11. auf dem PC dreimal etwa 20 Minuten nach dem Start in BackupSDK.dll ab (Projekt-Backup).
Darum: spätestens nach FENSTER Minuten speichern, beenden, neu starten. Jeder Schritt läuft als eigener Prozess.
Läuft auf Windows und macOS (Pfade in pfade.py).
Aufruf: python ablauf.py bau "A03 ..." captions "A01 ..." still "A05 ..." grenzen "A01 ..."  (Art gilt für alle folgenden Namen)"""
import os, re, subprocess, sys, time
import plan, pfade

HIER = os.path.dirname(os.path.abspath(__file__))
FENSTER = 13 * 60
DAUER = {"bau": 90, "still": 100, "captions": 300, "grenzen": 200}     # grobe Dauer je Schritt in Sekunden


def _pid():
    """Prozess-ID des laufenden Resolve (mit echtem Speicher) oder None.
    Windows behält nach einem Absturz leere Resolve.exe-Reste (wenige KB) – die zählen nicht."""
    if pfade.MAC:
        out = subprocess.run(["pgrep", "-x", pfade.PROZESS], capture_output=True, text=True).stdout.split()
        return int(out[0]) if out else None
    out = subprocess.run(["tasklist", "/FI", f"IMAGENAME eq {pfade.PROZESS}", "/FO", "CSV", "/NH"], capture_output=True).stdout or b""
    for line in out.decode("cp850", "replace").splitlines():
        parts = [x.strip('"') for x in line.split('","')]
        if len(parts) >= 5 and parts[0].strip('"').lower() == pfade.PROZESS.lower():
            if int("".join(ch for ch in parts[4] if ch.isdigit()) or 0) > 50000:
                return int(parts[1])
    return None


def laeuft():
    return _pid() is not None


def startzeit():
    """Startzeit des laufenden Resolve (Epoch) oder None."""
    pid = _pid()
    if pid is None:
        return None
    if pfade.MAC:
        et = subprocess.run(["ps", "-o", "etime=", "-p", str(pid)], capture_output=True, text=True).stdout.strip()
        m = re.match(r"(?:(\d+)-)?(?:(\d+):)?(\d+):(\d+)$", et)          # [[tt-]hh:]mm:ss
        if not m:
            return None
        t, h, mi, s = (int(x or 0) for x in m.groups())
        return time.time() - (((t * 24 + h) * 60 + mi) * 60 + s)
    ps = (f"$p = Get-Process -Id {pid} -ErrorAction SilentlyContinue; "
          "if ($p) { [int64](($p.StartTime.ToUniversalTime() - [datetime]'1970-01-01').TotalSeconds) }")
    out = subprocess.run(["powershell", "-NoProfile", "-Command", ps], capture_output=True, text=True).stdout.strip()
    return float(out) if out.isdigit() else None


def beenden():
    if laeuft():
        subprocess.run([sys.executable, "-c", "from resolve_verbinden import resolve\nr=resolve()\n"
                        "r and r.GetProjectManager().SaveProject()\nr and r.Quit()"], cwd=HIER, timeout=120)
        for _ in range(90):
            if not laeuft():
                break
            time.sleep(2)
    time.sleep(5)


def _verbinden_und_laden():
    """Läuft als eigener Prozess: wartet auf die Skript-Schnittstelle, lädt das Projekt (legt es beim ersten Mal an)."""
    code = f"""
import time
from resolve_verbinden import resolve
r = None
for i in range(60):
    try:
        r = resolve()
    except Exception:
        r = None
    if r and r.GetProjectManager():
        break
    r = None
    time.sleep(5)
if not r:
    raise SystemExit("Resolve läuft, aber die Skript-Schnittstelle antwortet nicht (Einstellungen > System > General > External scripting: Local?)")
pm = r.GetProjectManager(); p = pm.GetCurrentProject()
if not p or p.GetName() != {plan.PROJEKT!r}:
    if not pm.LoadProject({plan.PROJEKT!r}):
        p = pm.CreateProject({plan.PROJEKT!r})
        for k, v in dict(timelineResolutionWidth="1080", timelineResolutionHeight="1920", timelineFrameRate="29.97").items():
            p.SetSetting(k, v)
        pm.SaveProject()
        print("Projekt neu angelegt:", {plan.PROJEKT!r})
p = pm.GetCurrentProject()
print("Projekt:", p and p.GetName(), "| Resolve", r.GetVersionString())
"""
    return subprocess.run([sys.executable, "-X", "utf8", "-c", code], cwd=HIER, timeout=420)


def starten():
    if not laeuft():
        if pfade.MAC:
            subprocess.Popen(["open", "-a", pfade.RESOLVE_APP])
        else:
            subprocess.Popen([pfade.RESOLVE_APP], cwd=os.path.dirname(pfade.RESOLVE_APP), creationflags=0x00000008 | 0x00000200)
        time.sleep(50)         # nicht während des Hochfahrens verbinden: das kann den Skript-Server am Start hindern
    try:
        _verbinden_und_laden()
    except subprocess.TimeoutExpired:
        print("   Projekt laden hing – meist wartet in Resolve ein Hinweisfenster (z. B. Cache-Ordner nicht erreichbar)", flush=True)
    for _ in range(30):                       # erst weiter, wenn die Oberfläche bereit ist (Seite bekannt)
        r = subprocess.run([sys.executable, "-c", "from resolve_verbinden import resolve; r=resolve(); print(r and r.GetCurrentPage())"],
                           cwd=HIER, capture_output=True, text=True, timeout=60)
        if r.stdout.strip() not in ("", "None"):
            break
        time.sleep(4)
    return startzeit() or time.time()


def main(args):
    jobs, art = [], None
    for a in args:
        if a in DAUER:
            art = a
        else:
            jobs.append((art, a))
    t0 = startzeit()
    if t0 is None:
        t0 = starten()
    for art, ad in jobs:
        if time.time() - t0 + DAUER[art] > FENSTER or not laeuft():
            print("   Resolve wird neu gestartet", flush=True)
            beenden(); t0 = starten()
        py = [sys.executable, "-X", "utf8", "-u"]
        cmd = {"bau": py + ["bau.py", ad], "still": py + ["bau.py", "--nur-still", "tests", ad],
               "captions": py + ["captions.py", ad], "grenzen": py + ["grenzbilder.py", ad]}[art]
        r = subprocess.run(cmd, cwd=HIER, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=900)
        if r.returncode != 0 and art == "bau" and not laeuft():      # Absturz (meist beim Medienimport): neu starten, einmal wiederholen
            print(f"   {ad}: Resolve abgestürzt, neuer Versuch", flush=True)
            beenden(); t0 = starten()
            r = subprocess.run(cmd, cwd=HIER, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=900)
        zeilen = [z for z in (r.stdout + r.stderr).splitlines() if any(k in z for k in ("Clips", "Ende", "Captions", "Error", "WARNUNG", "Fertig"))]
        print(f"{art:8s} {ad}: rc={r.returncode}", *zeilen[-4:], sep="\n   ", flush=True)
        if r.returncode != 0 and art == "bau" and "GetStartFrame" in r.stdout + r.stderr:
            print("   ABBRUCH: Resolve legt keine Timeline an – vermutlich wartet ein Hinweisfenster. Erst in Resolve nachsehen.", flush=True)
            break
        if art == "still":
            subprocess.run([sys.executable, "sheet.py", os.path.join("tests", ad[:3])], cwd=HIER, capture_output=True)
    print("ALLES FERTIG", flush=True)


if __name__ == "__main__":
    main(sys.argv[1:])
