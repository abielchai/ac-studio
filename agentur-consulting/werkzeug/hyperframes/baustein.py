# -*- coding: utf-8 -*-
"""Bausteine: abgenommene HyperFrames-Grafiken als Vorlagen mit Werten (Texte, Dateien, Regler).

Ein Baustein liegt in <Grafik-Vorlagen>/Bausteine/<name>/:
  baustein.json   Beschreibung, Abnahme, Formate, Regeln, Werte (texte, dateien, regler), Quelle (abgenommenes Original)
  vorlage.html    das Original mit Platzhaltern: {{k}} für Texte, W("k", 40) für Regler-Zahlen im Skript
  assets/         Bilder, Videos, Schriften des Originals (Dateien-Werte ersetzen eine Datei hier)
Der Baustein ist das abgenommene Handwerk; wo und womit er eingesetzt wird, entscheidet die KI im Video (ARB-13).

  baustein.py liste
  baustein.py zeige <name>
  baustein.py bau <name> <ziel-ordner> [--wert k=v …] [--werkbank] [--render datei.mov]
        --werkbank  Regler bleiben live (window.__regler), Ordner dann mit werkbank.py neu eintragen
        --render    nach dem Bauen mit HyperFrames rendern (ProRes 4444 mit Alpha)
  baustein.py pruefe [<name> …]   mit den Standardwerten gebaut == abgenommenes Original (Zeichen für Zeichen)?
"""
import argparse, html, json, os, re, shutil, subprocess, sys
from pathlib import Path

BAUSTEINE = Path(os.environ.get("AC_BAUSTEINE", Path.home() / "Agentur Consulting" / "Grafik-Vorlagen" / "Bausteine"))
HF = ["deno", "run", "-A", "npm:hyperframes@0.10.2"]
W_MUSTER = re.compile(r'W\("([a-z0-9_]+)",\s*(-?[\d.]+)\)')


def lade(name):
    p = BAUSTEINE / name / "baustein.json"
    if not p.is_file():
        raise SystemExit(f"Baustein „{name}“ gibt es nicht ({BAUSTEINE})")
    return json.loads(p.read_text(encoding="utf-8"))


def alle():
    return sorted(p.parent.name for p in BAUSTEINE.glob("*/baustein.json"))


def zahl_txt(v):
    f = float(v)
    return str(int(f)) if f.is_integer() and "." not in str(v) else str(v)


def baue(name, ziel, werte=None, werkbank=False):
    b = lade(name)
    werte = dict(werte or {})
    quelle = BAUSTEINE / name
    ziel = Path(ziel)
    if ziel.exists():
        shutil.rmtree(ziel)
    shutil.copytree(quelle / "assets", ziel / "assets")
    for x in ("hyperframes.json", "package.json", "meta.json"):
        if (quelle / x).is_file():
            shutil.copy2(quelle / x, ziel / x)
    s = (quelle / "vorlage.html").read_text(encoding="utf-8")
    bekannt = {t["k"] for t in b.get("texte", [])} | {d["k"] for d in b.get("dateien", [])} | {r["k"] for r in b.get("regler", [])}
    z = b.get("zaehler")                 # Zähler: Zwischenwerte nach der Kurve des Originals aus Start und Ende rechnen
    if z:
        bekannt |= {"zahl_start", "zahl_ende"}
        if "zahl_start" in werte or "zahl_ende" in werte:
            a0 = float(werte.pop("zahl_start", z["start"])); a1 = float(werte.pop("zahl_ende", z["ende"]))
            fmt = lambda v: f"{int(round(v / z['runden']) * z['runden']):,}".replace(",", ".") + z["einheit"]
            spans = "".join(f'<span id="z{i}">{fmt(a0 + f * (a1 - a0))}</span>' for i, f in enumerate(z["form"]))
        else:
            spans = z["standard"]
        s_z = spans
    fremd = set(werte) - bekannt
    if fremd:
        raise SystemExit(f"unbekannte Werte: {', '.join(sorted(fremd))} (bekannt: {', '.join(sorted(bekannt))})")
    if z:
        s = s.replace("{{" + z["k"] + "}}", s_z)
    for t in b.get("texte", []):
        v = werte.get(t["k"], t["standard"])
        if t["k"] in werte and not t.get("html"):
            v = html.escape(v, quote=False)
        s = s.replace("{{" + t["k"] + "}}", v)
    for d in b.get("dateien", []):
        if d["k"] in werte:
            src = Path(werte[d["k"]]).expanduser()
            if not src.is_file():
                raise SystemExit(f"Datei fehlt: {src}")
            shutil.copy2(src, ziel / d["datei"])
    rest = re.findall(r"\{\{([a-z0-9_]+)\}\}", s)
    if rest:
        raise SystemExit(f"Platzhalter ohne Wert: {rest}")
    regler = {r["k"]: r for r in b.get("regler", [])}
    if werkbank:
        start = {k: float(werte.get(k, r["wert"])) for k, r in regler.items()}
        dekl = [dict(r, wert=start[r["k"]]) for r in b.get("regler", [])]
        helfer = ("<script>window.__regler = " + json.dumps(dekl, ensure_ascii=False) + ";"
                  "window.__werte = Object.assign(" + json.dumps(start) + ", JSON.parse(new URLSearchParams(location.search).get('werte') || '{}'));"
                  "const W = (k, v) => (k in window.__werte ? +window.__werte[k] : v);</script>\n</head>")
        s = s.replace("</head>", helfer, 1)
    else:
        s = W_MUSTER.sub(lambda m: zahl_txt(werte[m.group(1)]) if m.group(1) in werte else m.group(2), s)
    (ziel / "index.html").write_text(s, encoding="utf-8")
    return ziel


def rendere(ordner, datei):
    datei = Path(datei).resolve()
    r = subprocess.run(HF + ["render", "-f", "30000/1001", "--format", "mov", "--prores-profile", "4444", "-o", str(datei), "--quiet"],
                       cwd=ordner, capture_output=True, text=True)
    if r.returncode or not datei.is_file():
        raise SystemExit("Render fehlgeschlagen:\n" + (r.stderr or r.stdout)[-1500:])
    return datei


def pruefe(namen):
    import tempfile
    ok = True
    for n in namen or alle():
        b = lade(n)
        orig = Path(b["quelle"]) / "index.html"
        with tempfile.TemporaryDirectory() as tmp:
            gebaut = (baue(n, Path(tmp) / "x") / "index.html").read_text(encoding="utf-8")
            assets_gleich = all((Path(tmp) / "x" / "assets" / f.relative_to(orig.parent / "assets")).is_file()
                                for f in (orig.parent / "assets").rglob("*") if f.is_file()) if orig.is_file() else False
        if not orig.is_file():
            print(f"{n:<28} Original fehlt ({orig})"); ok = False; continue
        gleich = gebaut == orig.read_text(encoding="utf-8")
        print(f"{n:<28} {'bildgleich' if gleich and assets_gleich else 'ABWEICHUNG'}  (HTML {'gleich' if gleich else 'anders'}, Assets {'vollständig' if assets_gleich else 'fehlen'})")
        ok &= gleich and assets_gleich
    return ok


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    u = ap.add_subparsers(dest="cmd", required=True)
    u.add_parser("liste")
    u.add_parser("zeige").add_argument("name")
    b = u.add_parser("bau"); b.add_argument("name"); b.add_argument("ziel"); b.add_argument("--wert", action="append", default=[])
    b.add_argument("--werkbank", action="store_true"); b.add_argument("--render")
    u.add_parser("pruefe").add_argument("namen", nargs="*")
    a = ap.parse_args()
    if a.cmd == "liste":
        for n in alle():
            x = lade(n)
            print(f"{n:<28} {x.get('titel', '')}  [{', '.join(x.get('formate', []))}]")
    elif a.cmd == "zeige":
        print(json.dumps(lade(a.name), ensure_ascii=False, indent=1))
    elif a.cmd == "bau":
        werte = dict(w.split("=", 1) for w in a.wert)
        z = baue(a.name, a.ziel, werte, a.werkbank)
        print(z)
        if a.render:
            print(rendere(z, a.render))
    elif a.cmd == "pruefe":
        sys.exit(0 if pruefe(a.namen) else 1)


if __name__ == "__main__":
    main()
