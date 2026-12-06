# -*- coding: utf-8 -*-
"""ac – vier Messwerkzeuge für den Videoschnitt. Sie messen nur; entschieden wird beim Schneiden (Stilbuch ARB-13).

  ac gesicht DATEI [--bei T | --von A --bis B] [--json] [--neu]   wo sind Gesicht, Augen, Kopf (Sperrzone)
  ac worte   DATEI [--pausen S] [--suche WORT] [--json] [--neu]   Transkript mit Wortzeiten und Pausen
  ac bogen   DATEI [--anzahl N] [--von A --bis B] [--gesicht]     ein Bild mit N Standbildern und Zeitstempeln
  ac pruefen EXPORT [--art ad|short|youtube] [--json]            Prüfung nach dem Export (Gesicht frei, Ton, Schwarzbilder, Regeln)
  ac speicher [DATEI]                                             wo die Messungen liegen
  ac resolve …                                                    Handgriffe in Resolve an Ort und Stelle (zeige, tauschen, legen,
                                                                  ablegen, luecke, stelle, sicherung) – siehe ac resolve -h

Ausführliche Anleitung: werkzeug/ac/ANLEITUNG.md
"""
import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import grund  # noqa: E402


def zeitwert(s):
    """'83.5', '1:23.5' oder '1:23' -> Sekunden"""
    if ":" in s:
        m, sek = s.split(":", 1)
        return int(m) * 60 + float(sek)
    return float(s)


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if argv[:1] == ["resolve"]:                       # führt aus, misst nicht – liegt deshalb in werkzeug/resolve/acr.py
        sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "resolve"))
        import acr
        return acr.main(argv[1:])
    p = argparse.ArgumentParser(prog="ac", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    u = p.add_subparsers(dest="befehl", required=True)

    g = u.add_parser("gesicht", help="Gesicht, Augen, Kopf-Sperrzone messen")
    g.add_argument("datei")
    g.add_argument("--bei", type=zeitwert, help="Werte zu einem Zeitpunkt (s oder m:ss)")
    g.add_argument("--von", type=zeitwert)
    g.add_argument("--bis", type=zeitwert)
    g.add_argument("--json", action="store_true", help="ganze Messung als JSON ausgeben")
    g.add_argument("--neu", action="store_true", help="neu messen, Speicher nicht benutzen")

    w = u.add_parser("worte", help="Transkript mit Wortzeiten")
    w.add_argument("datei")
    w.add_argument("--modell", default="medium", help="faster-whisper-Modell (small, medium, large-v3); Standard medium")
    w.add_argument("--sprache", default="de")
    w.add_argument("--pausen", type=float, metavar="S", help="alle Pausen ab S Sekunden auflisten")
    w.add_argument("--suche", help="Zeitpunkte eines Wortes oder einer Wortfolge")
    w.add_argument("--von", type=zeitwert)
    w.add_argument("--bis", type=zeitwert)
    w.add_argument("--json", action="store_true")
    w.add_argument("--neu", action="store_true")

    b = u.add_parser("bogen", help="Kontaktbogen: viele Standbilder in einem Bild")
    b.add_argument("datei")
    b.add_argument("--anzahl", type=int, default=12)
    b.add_argument("--von", type=zeitwert)
    b.add_argument("--bis", type=zeitwert)
    b.add_argument("--zeiten", help="feste Zeitpunkte, durch Komma getrennt (statt --anzahl)")
    b.add_argument("--gesicht", action="store_true", help="Gesicht (grün) und Kopf-Sperrzone (rot) einzeichnen")
    b.add_argument("--breite", type=int, default=1500, help="Breite des Bogens in px (Standard 1500)")
    b.add_argument("--aus", help="Zieldatei (Standard: im Speicherordner)")

    r = u.add_parser("pruefen", help="Export prüfen")
    r.add_argument("datei")
    r.add_argument("--json", action="store_true", help="Messwerte und Bewertung als JSON (ohne Bild-Rohdaten)")
    r.add_argument("--alles", action="store_true", help="mit --json: auch Gesichter und Schrift je Bild")
    r.add_argument("--art", choices=["ad", "short", "youtube", "ton"], help="Videoart festlegen (sonst erkannt an Ordner/Name/Format)")
    r.add_argument("--neu", action="store_true")

    s = u.add_parser("speicher", help="Speicherort anzeigen")
    s.add_argument("datei", nargs="?")

    a = p.parse_args(argv)

    if a.befehl == "gesicht":
        import gesicht
        d, o = gesicht.holen(a.datei, a.neu)
        if a.json:
            print(json.dumps(d, ensure_ascii=False))
        elif a.bei is not None:
            s = min(d["spur"], key=lambda x: abs(x["t"] - a.bei))
            if not s["gesicht"]:
                print(f"{grund.zeit(s['t'])}: kein Gesicht")
            else:
                B, H = d["breite"], d["hoehe"]
                f = gesicht.frei(s["kopf"], B, H)
                print(f"{grund.zeit(s['t'])}: Gesicht {gesicht.px(s['gesicht'], B, H)} · Kopf {gesicht.px(s['kopf'], B, H)}"
                      f" · Augen y {round(s['augenlinie'] * H)} · frei oben {f['oben']}, unten {f['unten']}, links {f['links']}, rechts {f['rechts']}"
                      + (" · geschätzt" if s.get("geschaetzt") else ""))
        elif a.von is not None or a.bis is not None:
            von, bis = a.von or 0, a.bis or d["dauer"]
            x = gesicht.bereich(d, von, bis)
            if not x:
                print(f"{grund.zeit(von)}–{grund.zeit(bis)}: kein Gesicht")
            else:
                B, H = d["breite"], d["hoehe"]
                f = gesicht.frei(x["kopf"], B, H)
                print(f"{grund.zeit(von)}–{grund.zeit(bis)}: Kopf {gesicht.px(x['kopf'], B, H)} · Augen y {round(x['augenlinie'] * H)}"
                      f" · frei oben {f['oben']}, unten {f['unten']}, links {f['links']}, rechts {f['rechts']}"
                      f" · Gesicht in {x['anteil'] * 100:.0f} % der Zeit")
        else:
            print(gesicht.ausgabe_kurz(d, o))

    elif a.befehl == "worte":
        import worte
        worte.befehl(a)

    elif a.befehl == "bogen":
        import bogen
        print(bogen.befehl(a))

    elif a.befehl == "pruefen":
        import pruefen
        sys.exit(pruefen.befehl(a))

    elif a.befehl == "speicher":
        print(grund.ordner(a.datei) if a.datei else grund.speicher_wurzel())


if __name__ == "__main__":
    main()
