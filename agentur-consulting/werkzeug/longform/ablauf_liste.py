"""Liste „was wann warum“ für Abiel (Auftraggeber 24.11.: „Du musst wissen, was an welcher Sekunde eingeblendet wird und warum“).

  VARIANTE=2 python ablauf_liste.py   -> Documents\Agentur Consulting\YouTube\01 - Ablauf (was wann warum).md
"""
import os
import re
from pathlib import Path

os.environ.setdefault("VARIANTE", "2")
import brolle
import folien
import grafik
import variante2 as V

W = grafik.W
ZIEL = Path(r"C:\Users\<nutzer>\Documents\Agentur Consulting\YouTube\01 - Ablauf (was wann warum).md")
mmss = lambda t: f"{int(t // 60)}:{t % 60:04.1f}".replace(".", ",")
satz = lambda a, b: " ".join(w["text"] for w in W if a - 0.2 <= w["start"] < b)
rein = lambda h: re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", h)).strip()

vis = grafik.ordne(grafik.loese(folien.VISUALS))
z = [("0:00,0", "0:01,0", "Sprecher, schneller Zoom auf ihn", satz(0, V.T26), "Bewegung in den ersten Momenten (Abiel 23.11.)"),
     (mmss(V.T26), mmss(V.T_ENDE1), "26 Kundenkarten erscheinen nacheinander hinter Sprecher (echte Kunden von der Website)", satz(V.T26, V.T_ENDE1),
      "Beweis für „26 Agenturinhabern geholfen“; Karten kommen über den ganzen Satz verteilt, damit nichts steht")]
extra = [(V.T_MIT, V.T_ENDE2, "1.000 Kacheln füllen die Wand hinter ihm, Zahl zählt auf 1.000+", "Größenordnung „über tausend Agenturen“ sichtbar machen")]
for v in vis:
    while extra and extra[0][0] < v["t0"]:
        a, b, was, warum = extra.pop(0)
        z.append((mmss(a), mmss(b), was, satz(a, b), warum))
    t0, t1 = v["t0"], v["t1"]
    if v["m"] == "broll":
        st = brolle.PLAN_STELLEN.get(v["name"])
        w = brolle.WAHL[v["name"]]
        teile = w.get("teile") or [(w["datei"], w["ab"], 0)]
        clips = " → ".join(f"{Path(d).stem} (ab {ab:.0f} s)" for d, ab, _ in teile)
        sieht = "; ".join(q.get("sieht", "") for q in st["teile"]) if st else ""
        was = f"B-Roll{' (schnelle Schnitte)' if len(teile) > 1 else ''}: {clips}" + (f" – {sieht}" if sieht else "")
        warum = st.get("warum", "") if st else "aus der bisherigen Auswahl"
    elif v["m"] == "split":
        was, warum = "Folie links neben dem Sprecher: " + rein(v["h"])[:160], "fasst zusammen, was er gerade aufzählt"
    elif v["m"] == "betont":
        was, warum = "Wörter links und rechts neben dem Kopf: " + rein(v["h"]), "Kernaussage des Satzes"
    else:
        was, warum = "Kapitelkarte: " + rein(v["h"])[:80], "neuer Punkt beginnt"
    z.append((mmss(t0), mmss(t1), was, satz(t0, t1)[:220], warum))
kopf = ["# YouTube 01 – Ablauf: was wann warum", "",
        f"Stand: automatisch aus dem Projekt erzeugt (`ablauf_liste.py`). {sum(1 for v in vis if v['m'] == 'broll')} B-Roll-Stellen, "
        f"{sum(1 for v in vis if v['m'] == 'split')} Folien, {sum(1 for v in vis if v['m'] == 'betont')} Betonungen, {sum(1 for v in vis if v['m'] == 'karte')} Kapitelkarten.",
        "Zwischen den Einträgen ist nur der Sprecher zu sehen.", "",
        "| von | bis | Was im Bild | Dabei sagt Sprecher | Warum |", "|---|---|---|---|---|"]
ZIEL.write_text("\n".join(kopf + [f"| {a} | {b} | {c.replace('|', '/')} | {d.replace('|', '/')} | {e.replace('|', '/')} |" for a, b, c, d, e in z]) + "\n", encoding="utf-8")
print(len(z), "Zeilen ->", ZIEL)
