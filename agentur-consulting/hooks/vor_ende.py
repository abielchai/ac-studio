#!/usr/bin/env python3
"""Bevor Claude aufhört: Gibt es Abnahme-Kommentare ohne Antwort? Dann erst einarbeiten (einmal je Antwort)."""
import json
import gemeinsam as G

d = G.eingabe()
if not d.get("stop_hook_active"):
    ko = [(v, k) for v, k in G.offene_kommentare() if v.get("status") in ("kommentiert", "in-arbeit")]
    if ko:
        print(json.dumps({"decision": "block", "reason": f"{len(ko)} Abnahme-Kommentare sind noch nicht eingearbeitet. Mit Skill `feedback` einsortieren, Regeln eintragen, Aufgaben erledigen oder als offen begründen und im Kommentar `erledigt` setzen."}, ensure_ascii=False))
