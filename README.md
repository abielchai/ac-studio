# AC Studio

Claude-Code-Plugin und lokale Arbeits-App des Videoteams von Agentur Consulting. Das Plugin schneidet Ads, Reels/Shorts und
YouTube-Videos in DaVinci Resolve nach festen Hausregeln, legt jedes fertige Video auf eine Abnahme-Seite und lernt aus jedem
Kommentar. **Man ruft nichts auf**: Skills und Hooks greifen von selbst.

## Der Kreislauf

```
Video-Skill → Export → abnahme → Kommentare auf der Zeitleiste → feedback → Stilbuch + Aufgaben → neue Version → abnahme …
```

## Aufbau

```
.claude-plugin/marketplace.json
agentur-consulting/            das Plugin
├─ hooks/        Sessionstart, Schutz (B-Rolls, Plugin-Kopie), Export → Abnahme, offene Kommentare vor dem Ende
├─ skills/
│  ├─ ad/          Meta-Ads (Resolve + HyperFrames-Stücke)
│  ├─ shortform/   Reels und Shorts
│  ├─ longform/    YouTube
│  ├─ b-roll/      passende B-Rolls finden
│  ├─ abnahme/     fertige Videos auf die Abnahme-Seite legen, auf Kommentare warten
│  ├─ feedback/    aus Feedback lernen: Stilbuch ohne Rückfrage verbessern
│  └─ einrichten/  Plugin auf einem neuen Mac einrichten (prüfen, Ordner, AC Studio als LaunchAgent)
├─ stilbuch/     das Gedächtnis: Marke, Regeln nach Thema (jede mit „Erfüllt, wenn“), Technik, Maßstäbe
└─ werkzeug/     Skripte: ac/ (Messwerkzeuge), resolve/, medien/, shortform/, longform/, hyperframes/, abnahme/
studio/                        AC Studio: lokale App (Python-Standardbibliothek), localhost:8800
                               (die Fassung, die der Skill einrichten startet, liegt in agentur-consulting/studio/)
pruefung/                      Geheimnis-Scan und Bau dieser öffentlichen Fassung
```

## Abnahme-Seite

Teil des AC Studio unter `http://localhost:8800/abnahme`: Übersicht aller Videos, Unterseite mit Player, Kommentare mit Zeit direkt
auf der Abspielleiste (Taste `C`), Bereiche, „Gilt für alle Videos“, Versionen, Knöpfe „Fertig kommentiert“, „Abnehmen“, „Kopieren“.
Nach jedem Export trägt Claude das Video mit `werkzeug/abnahme/abnahme.py neu` ein, öffnet die Seite und wartet im Hintergrund,
bis „Fertig kommentiert“ gedrückt wird.

## Messwerkzeuge `ac`

Vier Programme, die bei jedem Video mitlaufen und nur messen. Entscheidungen trifft die KI beim Schneiden.

| Befehl | Misst |
|---|---|
| `ac gesicht` | wo Gesicht, Augen und Kopf sind, alle 0,1 s, damit Text und Grafik nie darüber liegen (Apple Vision, lokal) |
| `ac worte` | Transkript mit Zeit für jedes Wort und jede Pause (faster-whisper, lokal) |
| `ac bogen` | ein Bild mit vielen Standbildern und Zeitstempeln, auf Wunsch mit eingezeichneter Gesichtsmessung |
| `ac pruefen` | Export vor der Abnahme: Schrift auf dem Gesicht, Lautheit, Spitze, Schwarzbilder, Stille |

Jeder Clip wird einmal gemessen; jede weitere Frage kommt aus dem Zwischenspeicher.
**Anleitung: [agentur-consulting/werkzeug/ac/ANLEITUNG.md](agentur-consulting/werkzeug/ac/ANLEITUNG.md)**: wofür, wann, wie es
funktioniert, jeder Befehl einzeln, Einrichten, Grenzen.

## Installieren

```bash
claude plugin marketplace add abielchai/ac-studio
claude plugin install agentur-consulting@agentur-consulting
```

Danach in Claude sagen: **„richte das Plugin ein“** (oder `/agentur-consulting:einrichten`). Der Skill prüft die Voraussetzungen
(Python-Umgebung, ffmpeg, Swift, git, DaVinci Resolve Studio mit Skript-Schnittstelle „Local“) und sagt, was fehlt. Dann legt er
eigene Ordner, leere Daten für das AC Studio, eine lokale Git-Arbeitskopie des Plugins und einen LaunchAgent an, der das AC Studio
beim Anmelden startet. Alles bleibt auf dem eigenen Rechner. Pfade und Port stehen danach in
`~/.config/agentur-consulting/einstellungen.json` (Erklärung: `agentur-consulting/werkzeug/einstellungen.py`).

## Diese Fassung

Das Arbeits-Repo liegt lokal. Dieses öffentliche Repo wird daraus mit `pruefung/oeffentlich_bauen.py` erzeugt und enthält keine
Kundendaten: Projekt-Skripte und Analysen mit Kundenbezug fehlen, Team- und Auftraggebernamen sind durch Rollen ersetzt
(„Auftraggeber“, „Sprecher“). Archiv, Lernlog und Farblooks fehlen ebenfalls.
Schlüssel liegen nie im Repo.

## Rechte

Interne Arbeit für Agentur Consulting. Alle Rechte vorbehalten; keine Lizenz zur Weitergabe oder Nutzung.
