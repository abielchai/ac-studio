#!/usr/bin/env python3
"""Bei jeder Nachricht: neue Abnahme-Kommentare anhängen (nur solche, die noch nicht gemeldet wurden)."""
import json, os
from pathlib import Path
import gemeinsam as G

G.eingabe()
ko = G.offene_kommentare()
if ko:
    daten = Path(os.environ.get("CLAUDE_PLUGIN_DATA") or Path.home() / ".cache" / "agentur-consulting")
    daten.mkdir(parents=True, exist_ok=True)
    f = daten / "gemeldet.json"
    alt = set(G.lies_json(f, []))
    neu = [(v, k) for v, k in ko if f"{v.get('id')}|{k.get('t')}|{k.get('text')}" not in alt]
    if neu:
        f.write_text(json.dumps(sorted(alt | {f"{v.get('id')}|{k.get('t')}|{k.get('text')}" for v, k in ko})), encoding="utf-8")
        G.kontext("UserPromptSubmit", "Neue Abnahme-Kommentare, mit Skill `feedback` einarbeiten:\n" + "\n".join(G.kommentar_zeile(v, k) for v, k in neu))
