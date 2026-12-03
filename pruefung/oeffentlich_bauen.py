#!/usr/bin/env python3
"""Baut die öffentliche Fassung für GitHub (abielchai/ac-studio): Plugin + AC Studio, ohne Kundendaten.

Das lokale Repo `~/Agentur Consulting/Plugin` bleibt vollständig und wird nie selbst gepusht. Dieses Skript
1. kopiert die freigegebenen Dateien in den Klon `~/Agentur Consulting/Plugin-oeffentlich`,
2. ersetzt Kunden-, Team- und Auftraggebernamen, Beträge und persönliche Pfade (Liste: oeffentlich_ersetzen.json, bleibt lokal),
3. prüft das Ergebnis mit geheimnis_scan.py --oeffentlich und sucht jeden Namen aus der Liste,
4. mit --push: committet und pusht, nur wenn die Prüfung sauber ist.

Aufruf:  python3 pruefung/oeffentlich_bauen.py            (bauen und prüfen, nichts pushen)
         python3 pruefung/oeffentlich_bauen.py --push     (danach committen und pushen)
         python3 pruefung/oeffentlich_bauen.py --push -m "Nachricht"
"""
import json, re, shutil, subprocess, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
HEIM = Path.home() / "Agentur Consulting"
STUDIO = HEIM / "AC Studio"
ZIEL = HEIM / "Plugin-oeffentlich"
REMOTE = "https://github.com/abielchai/ac-studio.git"
LISTE = json.loads((ROOT / "pruefung" / "oeffentlich_ersetzen.json").read_text(encoding="utf-8"))

# Was nie öffentlich wird
AUSLASSEN = (
    "PLUGIN-STRUKTUR.md",                          # interne Planung mit Namen und Zitaten
    "README.md",                                   # ersetzt durch pruefung/README-oeffentlich.md
    "pruefung/oeffentlich_ersetzen.json",          # enthält die echten Namen
    "pruefung/README-oeffentlich.md",
    "agentur-consulting/stilbuch/archiv/",         # alte Regeln, wörtliches Feedback
    "agentur-consulting/stilbuch/lernlog.md",      # laufendes Lernlog mit Zitaten (Platzhalter unten)
    "agentur-consulting/werkzeug/archiv/",         # alte Projekt-Skripte
    "agentur-consulting/werkzeug/luts/",           # Farblooks der Agentur
    # Kundenbezug ganz raus (Abiel 03.12.): Projekt-Skripte und Analysen mit Kunden-Cases
    "agentur-consulting/stilbuch/massstaebe/ads-v30-a03.md",
    "agentur-consulting/werkzeug/resolve/ads20.py", "agentur-consulting/werkzeug/resolve/ads21.py",
    "agentur-consulting/werkzeug/resolve/ads22.py", "agentur-consulting/werkzeug/resolve/plan.py",
    "agentur-consulting/werkzeug/resolve/hook.py", "agentur-consulting/werkzeug/resolve/v25.py",
    "agentur-consulting/werkzeug/longform/folien.py", "agentur-consulting/werkzeug/longform/variante2.py",
    "agentur-consulting/werkzeug/longform/resolve_bau.py",
)
STUDIO_DATEIEN = ("app.py", "index.html", "logo.svg", "vorschauen.py")   # ohne daten/ und cache/
TEXT = {".md", ".py", ".json", ".html", ".js", ".mjs", ".sh", ".swift", ".svg", ".txt", ".css", ".gitignore", ".plist", ".toml", ".yml", ".yaml"}

PLATZHALTER = {
    "agentur-consulting/stilbuch/lernlog.md":
        "# Lernlog\n\nDas Lernlog (was wann aus welchem Feedback gelernt wurde) wird nur lokal geführt, weil es wörtliches Feedback enthält.\n"
        "Der Skill `feedback` schreibt hier hinein; die öffentliche Fassung zeigt nur diesen Platzhalter.\n",
}


def ersetzen(text):
    geschuetzt = LISTE.get("schuetzen", [])           # öffentliche Namen, die eine Regel sonst träfe (z. B. „Alex Hormozi“)
    for i, w in enumerate(geschuetzt):
        text = text.replace(w, "\x00%d\x00" % i)
    for muster, ersatz in LISTE["ersetzen"]:
        if ersatz.startswith("="):
            text = re.sub(muster, lambda m, e=ersatz[1:]: e, text)
        else:
            text = re.sub(muster, lambda m, e=ersatz: e, text, flags=re.IGNORECASE)
    for i, w in enumerate(geschuetzt):
        text = text.replace("\x00%d\x00" % i, w)
    return text


def plugin_dateien():
    out = subprocess.run(["git", "ls-files", "-co", "--exclude-standard"], cwd=ROOT, capture_output=True, text=True, check=True).stdout
    for p in out.splitlines():
        if any(p == a or (a.endswith("/") and p.startswith(a)) for a in AUSLASSEN):
            continue
        if (ROOT / p).is_file():
            yield p, ROOT / p


def git(*a, pruefen=True):
    return subprocess.run(["git", *a], cwd=ZIEL, capture_output=True, text=True, check=pruefen)


def bauen():
    if not (ZIEL / ".git").is_dir():
        subprocess.run(["git", "clone", "-q", REMOTE, str(ZIEL)], check=True)
    git("pull", "-q", "--ff-only", pruefen=False)
    for f in ZIEL.iterdir():                               # alles außer .git leeren, dann neu schreiben
        if f.name == ".git":
            continue
        shutil.rmtree(f) if f.is_dir() else f.unlink()

    paare = list(plugin_dateien())
    paare += [("studio/" + n, STUDIO / n) for n in STUDIO_DATEIEN if (STUDIO / n).is_file()]
    paare.append(("README.md", ROOT / "pruefung" / "README-oeffentlich.md"))
    for ziel, quelle in paare:
        z = ZIEL / ziel
        z.parent.mkdir(parents=True, exist_ok=True)
        if quelle.suffix.lower() in TEXT or quelle.name.startswith("."):
            z.write_text(ersetzen(quelle.read_text(encoding="utf-8", errors="ignore")), encoding="utf-8")
        else:
            shutil.copy2(quelle, z)
    for ziel, text in PLATZHALTER.items():
        (ZIEL / ziel).parent.mkdir(parents=True, exist_ok=True)
        (ZIEL / ziel).write_text(text, encoding="utf-8")
    return len(paare)


def pruefen():
    """Sauber = kein STOPP, kein HINWEIS, kein Name aus der Liste."""
    fehler = []
    r = subprocess.run([sys.executable, str(ROOT / "pruefung" / "geheimnis_scan.py"), "--oeffentlich", "--pfad", str(ZIEL)],
                       capture_output=True, text=True)
    if r.returncode:
        fehler.append(r.stdout.strip())
    rest = re.compile(r"\bKunde [A-K]\b|\[Betrag\]", re.IGNORECASE)        # kein Platzhalter darf übrig bleiben
    for f in ZIEL.rglob("*"):
        if ".git" in f.parts or not f.is_file() or f.suffix.lower() not in TEXT or f.name == "README.md":
            continue
        for nr, z in enumerate(f.read_text(encoding="utf-8", errors="ignore").splitlines(), 1):
            if rest.search(z):
                fehler.append(f"KUNDE   {f.relative_to(ZIEL)}:{nr}  {z.strip()[:80]}")
    namen = re.compile(r"\b(" + "|".join(map(re.escape, LISTE["namen"])) + r")\b", re.IGNORECASE)
    for f in ZIEL.rglob("*"):
        if ".git" in f.parts or not f.is_file() or f.suffix.lower() not in TEXT:
            continue
        for nr, z in enumerate(f.read_text(encoding="utf-8", errors="ignore").splitlines(), 1):
            m = namen.search(z)
            if m:
                fehler.append(f"NAME    {f.relative_to(ZIEL)}:{nr}  {m.group(0)}")
    return fehler


def main():
    n = bauen()
    fehler = pruefen()
    print(f"{n} Dateien nach {ZIEL}")
    if fehler:
        print("\n".join(fehler))
        print("Ergebnis: NICHT öffentlich machen")
        return 1
    print("Prüfung: sauber (keine Schlüssel, keine Kundendaten, keine Namen aus der Liste)")
    if "--push" in sys.argv:
        git("add", "-A")
        if not git("status", "--porcelain").stdout.strip():
            print("Nichts Neues zu pushen.")
            return 0
        msg = sys.argv[sys.argv.index("-m") + 1] if "-m" in sys.argv else "Stand aus dem lokalen Plugin-Repo"
        git("commit", "-q", "-m", msg + "\n\nCo-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>")
        r = git("push", "-q", "origin", "HEAD:main", pruefen=False)
        print("Gepusht." if r.returncode == 0 else "Push fehlgeschlagen:\n" + r.stderr)
        return r.returncode
    return 0


if __name__ == "__main__":
    sys.exit(main())
