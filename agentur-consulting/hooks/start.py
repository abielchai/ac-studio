#!/usr/bin/env python3
"""Sessionstart: Stilbuch, Platten, offene Kommentare und Notizen melden."""
from pathlib import Path
import gemeinsam as G

G.eingabe()
z = ["Plugin agentur-consulting: Stilbuch (gilt sofort, nur der Skill `feedback` schreibt hinein): " + str(G.stilbuch())]
vol = Path("/Volumes")
platten = []
for name in ("X10 PRO", "My Passport"):
    platten.append(f"{name} {'da' if (vol / name).is_dir() else 'FEHLT'}")
if (vol / "WD Unlocker").exists() and not (vol / "My Passport").is_dir():
    platten.append("My Passport GESPERRT (nur „WD Unlocker“ da): Abiel muss entsperren")
z.append("Platten: " + ", ".join(platten))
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
