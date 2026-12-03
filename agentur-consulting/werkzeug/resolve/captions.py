# -*- coding: utf-8 -*-
"""Setzt die Captions je Ad mit Abiels Skript "AC Captions setzen" (OGraf-Titel), Wortzeiten aus schnitt/<Ad>.json.
Zwei Durchgänge, damit die Höhe zur Szene passt: Sprecher allein -> posY 62 (unter dem Gesicht),
Screen oben / Sprecher unten -> posY 53,5 (knapp unter der Naht, im dunklen Bild: auf weißen Seiten wären weiße Captions unlesbar). Während einer Karte keine Captions (der Satz steht auf der Karte).
Jede Caption endet spätestens am nächsten Szenenwechsel.
Ergebnis: zwei Spuren "AC Captions" oben in der Ad-Timeline. Aufruf: python captions.py "A01 Terminkalender" ..."""
import json, os, re, sys, types
from pathlib import Path
import plan

HIER = Path(__file__).parent
import pfade
SKRIPT = pfade.FUSION_SKRIPTE / "Edit" / "AC Captions setzen.py"
POS = {"normal": 62, "split": 53.5}
ZWEIZEILIG = True       # längere Satzteile als eine Caption mit zwei Zeilen
GRENZE_NACH = lambda s: 10 ** 6
MAX_ZEICHEN = 24        # 32 (Voreinstellung) lief am 26.11. rechts aus dem Bild ("und dann bekommst du das gesamte")
ALT_ENDE = 'b = nxt if nxt - ln[-1]["e"] < 0.9 else ln[-1]["e"] + 0.45'   # Zeile im Caption-Skript


def wortlisten(S):
    fps = S["fps"]
    in_karte = {i for e in S["ereignisse"] if e["art"] == "karte" for i in e["woerter"]}
    def art(t):
        f = t * fps
        L = next((L for L in S["lagen"] if L["f0"] <= f < L["f1"]), S["lagen"][-1])
        return "split" if L["lage"] == "split" else "normal"
    # Grenzen nur dort, wo die Caption-Höhe wechselt (Sprecher <-> Split) oder eine Karte beginnt; Zoomschnitte zählen nicht
    lagen = S["lagen"]
    grenzen = sorted({b["f0"] / fps for a, b in zip(lagen, lagen[1:]) if (a["lage"] == "split") != (b["lage"] == "split")} |
                     {e["f0"] / fps for e in S["ereignisse"] if e["art"] == "karte"})
    out = {"normal": [], "split": []}
    for i, w in enumerate(S["woerter"]):
        if i in in_karte:
            continue
        txt = re.sub(r"^(\w+)-(\1\w*)", r"\2", w["w"], flags=re.I)   # Versprecher imple-implementierst -> implementierst
        x = dict(w=txt, s=round(w["s"], 3), e=round(w["e"], 3))
        out[art(w["s"])].append(x)
    return out, grenzen


def main(ads):
    os.environ["AC_CAPTIONS_NO_DIALOG"] = "1"
    # Das Caption-Skript lässt eine Zeile bis 0,45 s nach dem letzten Wort stehen. An einem Szenenwechsel (Split <-> Sprecher,
    # Karte) läge sie dann kurz in der falschen Höhe über der nächsten Szene. Darum wird das Skript hier im Speicher um eine
    # Grenze ergänzt; die Datei selbst bleibt unverändert.
    quelle = open(SKRIPT, encoding="utf-8").read()
    assert quelle.count(ALT_ENDE) == 1, "Caption-Skript hat sich geändert - Zeilenende-Logik nicht gefunden"
    quelle = quelle.replace(ALT_ENDE, ALT_ENDE + "; b = min(b, GRENZE(ln[-1]['s']))")
    ac = types.ModuleType("ac_captions"); ac.__file__ = str(SKRIPT)
    exec(compile(quelle, str(SKRIPT), "exec"), ac.__dict__)
    if ZWEIZEILIG:
        # Abiel 27.11.: längere Stellen nicht als zwei Zeilen nacheinander, sondern gleichzeitig in zwei Zeilen zeigen.
        # Der Titel kennt "|" als Zeilenumbruch in einer Caption. Zusammengelegt wird nur, was mitten im Satzteil getrennt wurde.
        alt_zeilen = ac.build_lines
        def zeilen2(words, max_chars, max_dur):
            out = []
            for ln in alt_zeilen(words, max_chars, max_dur):
                v = out[-1] if out else None
                if (v is not None and not v[0].get("_zwei") and v[-1]["w"][-1:] not in ".!?…,;:" and ln[0]["s"] - v[-1]["e"] < 0.35
                        and ln[-1]["e"] - v[0]["s"] <= max_dur * 1.5 and ln[-1]["e"] < GRENZE_NACH(v[0]["s"])):
                    kopf = dict(v[0], _zwei=True)
                    out[-1] = [kopf] + v[1:] + [dict(ln[0], w="| " + ln[0]["w"])] + ln[1:]
                else:
                    out.append(ln)
            return out
        ac.build_lines = zeilen2
    os.makedirs(HIER / "captions", exist_ok=True)
    from resolve_verbinden import resolve
    for ad in ads:
        S = json.load(open(HIER / "schnitt" / f"{ad}.json", encoding="utf-8"))
        p = resolve().GetProjectManager().GetCurrentProject()
        namen = [p.GetTimelineByIndex(i).GetName() for i in range(1, p.GetTimelineCount() + 1)]
        if ad not in namen:               # sonst nähme das Caption-Skript die gerade offene Timeline
            raise SystemExit(f"Timeline {ad} fehlt - keine Captions gesetzt")
        if any(n.startswith(ad + " - AC Captions") for n in namen):
            raise SystemExit(f"{ad} hat schon Captions - erst neu bauen")
        listen, grenzen = wortlisten(S)
        ac.GRENZE = lambda e, g=grenzen: next((x - 0.02 for x in g if x > e), 10 ** 6)
        global GRENZE_NACH
        GRENZE_NACH = ac.GRENZE
        for art, ws in listen.items():
            if not ws:
                continue
            datei = HIER / "captions" / f"{ad} {art}.json"
            json.dump({"words": ws}, open(datei, "w", encoding="utf-8"), ensure_ascii=False, indent=0)
            ac.SETTINGS["stil"] = {"posY": POS[art]}
            ac.SETTINGS["max_zeichen"] = MAX_ZEICHEN
            res = ac.main(["--quelle", str(datei), "--timeline", ad, "--projekt", plan.PROJEKT])
            print(f"{ad} [{art}]: {res and res['captions']} Captions in {res and res['titles']} Titeln, Spur V{res and res['track']}, "
                  f"aufgelegt: {res and res['placed']}")


if __name__ == "__main__":
    main(sys.argv[1:])
