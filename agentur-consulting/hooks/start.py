#!/usr/bin/env python3
"""Sessionstart: Stilbuch, Platten, offene Kommentare und Notizen melden."""
from pathlib import Path
import gemeinsam as G

G.eingabe()
z = ["Plugin agentur-consulting: Stilbuch (gilt sofort, nur der Skill `feedback` schreibt hinein): " + str(G.stilbuch())]
vol = Path("/Volumes")
namen = G.E.wert("platten") if G.E else ["X10 PRO", "My Passport"]
platten = []
for name in namen:
    platten.append(f"{name} {'da' if (vol / name).is_dir() else 'FEHLT'}")
if "My Passport" in namen and (vol / "WD Unlocker").exists() and not (vol / "My Passport").is_dir():
    platten.append("My Passport GESPERRT (nur „WD Unlocker“ da): Abiel muss entsperren")
if platten:
    z.append("Platten: " + ", ".join(platten))
if G.E:
    if G.E.fehler():
        z.append("ACHTUNG: Einstellungsdatei nicht lesbar, es gelten die Standardwerte: " + G.E.fehler())
    if not G.E.datei().is_file() and not G.STUDIO.is_dir():
        z.append("Das Plugin ist auf diesem Rechner noch nicht eingerichtet (keine Einstellungsdatei, kein AC Studio). "
                 "Dem Nutzer einmal anbieten: Skill `einrichten` („richte das Plugin ein“).")
    elif G.E.abweichungen():
        namen = {"heim": "Hauptordner (statt ~/Agentur Consulting)", "arbeitskopie": "Arbeitskopie", "studio": "AC Studio",
                 "studio_port": "AC Studio", "broll": "B-Rolls", "material": "Material", "platten": "Platten",
                 "python": "Python", "ac_speicher_platte": "Zwischenspeicher ac (Platte)", "ac_speicher": "Zwischenspeicher ac"}
        teile = {}
        for k in G.E.abweichungen():
            if k not in namen:
                continue
            w = G.URL if k == "studio_port" else G.E.wert(k)
            w = ", ".join(G.kurz(x) for x in w) if isinstance(w, list) else ("" if w is None else G.kurz(w))
            teile.setdefault(namen[k], []).append(w or "keine")
        z.append("Pfade auf diesem Rechner (gehen den Angaben `~/Agentur Consulting/…`, `/Volumes/…` und localhost:8800 in Skills und "
                 "Stilbuch vor): " + "; ".join(f"{n} {' auf '.join(w)}" for n, w in teile.items())
                 + ". Alle Werte: `python3 \"" + str(G.WURZEL / "werkzeug" / "einstellungen.py") + "\"`.")
    if not (G.ARBEITSKOPIE / "stilbuch").is_dir():
        z.append("Keine Arbeitskopie unter " + str(G.ARBEITSKOPIE) + ": neue Regeln können nicht gespeichert werden "
                 "(die installierte Kopie ist geschützt). Skill `einrichten` legt sie an.")
ko = G.offene_kommentare()
if ko:
    z.append(f"Offene Abnahme-Kommentare ({len(ko)}), jetzt mit Skill `feedback` einarbeiten:")
    z += [G.kommentar_zeile(v, k) for v, k in ko[:30]]
no = G.offene_notizen()
if no:
    z.append(f"Offene Notizen im AC-Studio-Eingang ({len(no)}), mit Skill `feedback` einarbeiten (Regeln) bzw. als Aufgabe nennen:")
    z += ["- " + str(n.get("art", "notiz")) + ": " + str(n.get("text", ""))[:200] for n in no[:15]]
z.append("Automatik: Nach jedem Video-Export Skill `abnahme`. Jede Korrektur oder jedes Feedback: Skill `feedback`, ohne zu fragen.")
G.kontext("SessionStart", "\n".join(z))
