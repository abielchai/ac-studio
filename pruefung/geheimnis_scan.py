#!/usr/bin/env python3
"""Sucht im Plugin-Repo nach Dingen, die nicht auf GitHub gehören.

STOPP   = Schlüssel, Token, Zugangsadressen: dürfen nie ins Repo (auch nicht privat).
HINWEIS = Kundennamen, Umsätze, Mails: im privaten Repo okay, öffentlich nicht.

Aufruf:  python3 pruefung/geheimnis_scan.py            (alles, was Git kennt)
         python3 pruefung/geheimnis_scan.py --oeffentlich   (HINWEIS zählt auch als Fehler)
         python3 pruefung/geheimnis_scan.py --pfad <ordner>  (einen Ordner statt des Repos prüfen)
         python3 pruefung/geheimnis_scan.py --historie      (zusätzlich jede Datei in jedem Commit, vor dem ersten Push)
Exit 1, wenn etwas gefunden wurde, das den Push stoppen muss.
"""
import json, os, re, subprocess, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
STOPP = [
    ("API-Schlüssel", re.compile(r"\b(sk-[A-Za-z0-9_-]{20,}|sk_[A-Za-z0-9]{20,}|xi-[A-Za-z0-9]{20,}|AIza[0-9A-Za-z_-]{30,}|ghp_[A-Za-z0-9]{30,}|hf_[A-Za-z0-9]{30,})")),
    ("Zuweisung Schlüssel", re.compile(r"(?i)\b[A-Z0-9_]*(API_KEY|SECRET|TOKEN|PASSWORD|PASSWORT)\s*=\s*['\"]?[A-Za-z0-9_\-]{16,}")),
    ("Kurswissen-Adresse mit Token", re.compile(r"mcp-knowledge/[A-Za-z0-9]{16,}")),
    ("Privater Schlüssel", re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----")),
]
HINWEIS = [
    ("Mailadresse", re.compile(r"\b[\w.+-]+@[\w-]+(\.[\w-]+)*\.[A-Za-z]{2,}\b")),
    ("Umsatz/Betrag", re.compile(r"\b\d{1,3}([.,]\d{3})*\s?(k|K|Tsd\.?)?\s?€|€\s?\d")),
]
# Kundennamen stehen nur lokal in oeffentlich_ersetzen.json (wird nie veröffentlicht)
try:
    _namen = json.loads((Path(__file__).resolve().parent / "oeffentlich_ersetzen.json").read_text(encoding="utf-8"))["namen"]
    HINWEIS.append(("Name", re.compile(r"(?i)\b(" + "|".join(map(re.escape, _namen)) + r")\b")))
except Exception:
    pass
ERLAUBT_MAIL = re.compile(r"noreply@anthropic\.com|@agentur-consulting\.local")

def dateien():
    if "--pfad" in sys.argv:                       # beliebiger Ordner (z. B. die öffentliche Fassung)
        basis = Path(sys.argv[sys.argv.index("--pfad") + 1])
        for d, ordner, namen in os.walk(basis):
            ordner[:] = [o for o in ordner if o != ".git"]
            for n in namen:
                f = Path(d) / n
                if f.suffix.lower() != ".cube" and f.stat().st_size <= 2_000_000:
                    yield str(f.relative_to(basis)), f
        return
    out = subprocess.run(["git", "ls-files", "-co", "--exclude-standard"], cwd=ROOT, capture_output=True, text=True).stdout
    for p in out.splitlines():
        f = ROOT / p
        if f.suffix.lower() in {".cube"} or not f.is_file() or f.stat().st_size > 2_000_000:
            continue
        yield p, f

def historie():
    """Jede Datei-Fassung aus allen Commits (auch gelöschte), als (Name, Text)."""
    objs = subprocess.run(["git", "rev-list", "--all", "--objects"], cwd=ROOT, capture_output=True, text=True).stdout
    gesehen = set()
    for z in objs.splitlines():
        sha, _, name = z.partition(" ")
        if not name or sha in gesehen or name.endswith(".cube"):
            continue
        gesehen.add(sha)
        typ = subprocess.run(["git", "cat-file", "-t", sha], cwd=ROOT, capture_output=True, text=True).stdout.strip()
        if typ != "blob":
            continue
        roh = subprocess.run(["git", "cat-file", "-p", sha], cwd=ROOT, capture_output=True).stdout
        if len(roh) <= 2_000_000:
            yield "historie:" + name + "@" + sha[:7], roh.decode("utf-8", "ignore")


def texte():
    for p, f in dateien():
        try:
            yield p, f.read_text(encoding="utf-8", errors="ignore")
        except Exception:
            continue
    if "--historie" in sys.argv:
        yield from historie()


def main():
    oeffentlich = "--oeffentlich" in sys.argv
    stopp, hinweis = [], []
    for p, text in texte():
        for nr, zeile in enumerate(text.splitlines(), 1):
            for name, rx in STOPP:
                if rx.search(zeile):
                    stopp.append(f"{p}:{nr}  {name}")
            for name, rx in HINWEIS:
                m = rx.search(zeile)
                if m and not (name == "Mailadresse" and ERLAUBT_MAIL.search(m.group(0))):
                    hinweis.append(f"{p}:{nr}  {name}: {m.group(0)[:40]}")
    for s in stopp:
        print("STOPP   ", s)
    if hinweis:
        print(f"HINWEIS  {len(hinweis)} Stellen mit Kundendaten (privat okay, öffentlich nicht)")
        if oeffentlich or "-v" in sys.argv:
            for h in hinweis:
                print("HINWEIS ", h)
    fehler = bool(stopp) or (oeffentlich and bool(hinweis))
    print("Ergebnis:", "NICHT pushen" if fehler else "sauber")
    sys.exit(1 if fehler else 0)

if __name__ == "__main__":
    main()
