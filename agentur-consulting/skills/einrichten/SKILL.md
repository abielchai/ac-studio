---
name: einrichten
description: Richtet das Plugin agentur-consulting auf einem Mac ein – prüft Python-Umgebung, ffmpeg, Swift, git und DaVinci Resolve (Skripte von außen), legt Einstellungsdatei, Arbeitsordner, leere AC-Studio-Daten, Zwischenspeicher und die Git-Arbeitskopie des Stilbuchs an und startet das AC Studio per LaunchAgent beim Anmelden. Verwenden, wenn jemand „richte das Plugin ein“, „Plugin einrichten“, „Setup“, „installieren“ oder „/agentur-consulting:einrichten“ sagt, wenn der Start-Hook meldet, dass das Plugin noch nicht eingerichtet ist oder die Arbeitskopie fehlt, oder wenn Pfade, Port oder SSD-Namen geändert werden sollen.
---

# Plugin einrichten

Ziel: Nach diesem Skill läuft alles auf diesem Mac lokal – Skills, Hooks, Messwerkzeuge `ac`, Abnahme-Seite und AC Studio.
Werkzeug: `E="${CLAUDE_PLUGIN_ROOT}/werkzeug/einrichten/einrichten.py"` (nur Standardbibliothek, läuft mit `python3`).

**Grundsätze:** Nichts wird überschrieben oder gelöscht; Vorhandenes bleibt. An DaVinci Resolve wird nichts verstellt (nur prüfen und
erklären). Installationen (Homebrew, ffmpeg, Python-Pakete) laden Dateien aus dem Internet: Befehl nennen und **vor dem Ausführen
fragen**, oder den Nutzer selbst ausführen lassen. Schlüssel (keys.env) legt der Nutzer selbst an; Werte nie zeigen.

## 1. Prüfen

```bash
python3 "$E" pruefen
```

Zeigt je Punkt ✓ / ✗ / – und bei Fehlendem den Befehl zum Installieren. Dem Nutzer in einfachen Worten sagen, was fehlt:

| Punkt | Wofür | Wenn es fehlt |
|---|---|---|
| Python-Umgebung (`~/.venvs/ac`) | `ac worte`, Bildmessung, Skripte | `python3 -m venv ~/.venvs/ac && ~/.venvs/ac/bin/python -m pip install numpy opencv-python pillow scipy faster-whisper` (1–2 GB) |
| ffmpeg | alles mit Video und Ton | `brew install ffmpeg` (Homebrew: https://brew.sh) |
| Swift (xcode-select) | `ac gesicht` (Apple Vision) | `xcode-select --install` |
| git | Arbeitskopie, Skill `feedback` | `xcode-select --install` |
| DaVinci Resolve Studio | Schnitt per Skript | Installieren; in Resolve **Einstellungen > System > General > „External scripting using“ = Local**, Resolve neu starten. Das stellt der Nutzer selbst um. |
| HyperFrames (deno/npx) | Grafik-Stücke | optional, `brew install deno` |

Resolve wird nur geprüft, wenn es läuft (dann per Skriptschnittstelle verbunden, nichts verändert). Läuft es nicht: sagen, dass der
Schalter erst bei laufendem Resolve prüfbar ist.

## 2. Fragen, dann einrichten

Kurz fragen (eine Nachricht, mit Vorschlägen), nur was nicht klar ist:

1. **Hauptordner** für Ergebnisse und Notizen (Vorschlag `~/Agentur Consulting`).
2. **SSDs**: Gibt es Platten unter `/Volumes`, auf denen Material und B-Rolls liegen? Wenn nein: Material und B-Rolls im Hauptordner.
3. **Port** des AC Studio (Vorschlag 8800; nur ändern, wenn schon etwas darauf läuft).

Erst als Trockenlauf zeigen, dann wirklich:

```bash
python3 "$E" einrichten --trocken [Optionen]
python3 "$E" einrichten [Optionen] --laden
```

Typische Optionen auf einem fremden Mac **ohne SSDs**:

```bash
--heim "~/Agentur Consulting" --platten "" --material "{heim}/Material" --broll "{heim}/B-Roll" --speicher-platte ""
```

Mit SSDs: `--platten "Name1,Name2" --material "/Volumes/Name1/Agentur Consulting" --broll "/Volumes/Name1/B-Roll"`.
Weitere: `--studio`, `--port`, `--arbeitskopie`, `--python`, `--label`, `--ohne-launchagent` (Hilfe: `python3 "$E" einrichten -h`).

Was der Befehl anlegt (nur, was fehlt):
- `~/.config/agentur-consulting/einstellungen.json` mit den genannten Werten (alles andere = Standard);
- Hauptordner (bei neuem Hauptordner auch `Ads`, `YouTube`, `Reels`), Material-Ordner mit der Gliederung `00.`–`05.` (nie unter `/Volumes`);
- AC Studio: `daten/` mit leerer `abnahme.json`, `broll.json`, `eingang.json`, `index.json`, `cache/`;
- Zwischenspeicher für `ac`;
- **Arbeitskopie** (Git) des Plugins: daraus liest und schreibt der Skill `feedback` das Stilbuch; neue Regeln gelten sofort;
- **LaunchAgent** `~/Library/LaunchAgents/<label>.plist`: startet `studio/app.py` aus der Arbeitskopie beim Anmelden. `--laden` startet
  ihn sofort, aber nur, wenn der Port frei ist.

## 3. Nachsehen

- `python3 "$E" zeige`: alle Einstellungen und woher sie kommen (Umgebung, Datei, Standard).
- AC Studio im eingebauten Browser öffnen: `http://localhost:<port>` und `/abnahme`. Lädt es nicht: Log `<studio>/cache/server.log`.
- Dem Nutzer zum Schluss in drei, vier Zeilen sagen: was da ist, was noch fehlt (aus Schritt 1), wo das Studio läuft.

## Später ändern

Pfade, Port oder Platten ändern: dasselbe `einrichten` mit den neuen Optionen (ändert nur die genannten Werte). Einen schon
geschriebenen LaunchAgent fasst es nicht an; bei neuem Port oder Ort den Nutzer fragen, ob die alte `.plist` weg darf
(`launchctl bootout gui/$(id -u)/<label>`, Datei in den Papierkorb), dann neu einrichten.

## Auf Abiels Firmen-Mac

Dort gelten die Standardwerte (keine Einstellungsdatei nötig); Studio, LaunchAgent und Arbeitskopie gibt es schon und bleiben, wie sie
sind. `einrichten --trocken` zeigt das.
