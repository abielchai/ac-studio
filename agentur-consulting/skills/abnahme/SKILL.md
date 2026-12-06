---
name: abnahme
description: Legt jedes fertige Video von Agentur Consulting (Ad, Reel, Short, YouTube, jede neue Version) auf die Abnahme-Seite im AC Studio, öffnet sie in der AC-Studio-App (MCP ac-studio) und wartet, bis Abiel oder Auftraggeber dort „Fertig kommentiert“ drücken; dann gehen die Kommentare an den Skill feedback. Greift von selbst direkt nach jedem Export oder Probe-Export, ohne dass Abiel es sagt, und wenn er fragt, was zur Abnahme bereitliegt.
---

# Abnahme

Abiel sagt nie „zeig mir das“. Nach jedem Export läuft dieser Skill von selbst, ganz ohne Rückfrage.

**Die Seite:** `http://localhost:8800/abnahme` (Teil des AC Studio, dunkel, wie Frame.io): Übersicht aller Videos, Unterseite mit
Player, Kommentare mit Zeit direkt auf der Abspielleiste, Knöpfe „Fertig kommentiert“ und „Abnehmen“. Sie ist fertig gebaut und wird
nie neu programmiert. Code: `werkzeug/abnahme/` (`abnahme.py` = Daten und Befehle, `seite/` = Oberfläche). Daten:
`~/Agentur Consulting/AC Studio/daten/abnahme.json`. Immer über `abnahme.py` schreiben (Sperre), nie die Datei von Hand ändern.
Auf einem anderen Rechner können Studio-Ordner und Port anders sein: dann gilt, was der Start-Hook unter „Pfade auf diesem Rechner“
nennt (Einstellungen: `werkzeug/einstellungen.py`); `abnahme.py neu` gibt die richtige `url` schon aus.

`A="${CLAUDE_PLUGIN_ROOT}/werkzeug/abnahme/abnahme.py"` (Arbeitskopie: `~/Agentur Consulting/Plugin/agentur-consulting/werkzeug/abnahme/abnahme.py`)

## 1. Nach jedem Export: prüfen, eintragen, öffnen, warten

0. **Messen**: `"${CLAUDE_PLUGIN_ROOT}/werkzeug/ac/ac" pruefen "<export>"` (Anleitung `werkzeug/ac/ANLEITUNG.md`). Meldet es ✗
   (Schrift auf dem Gesicht, Lautheit, Spitze, Übersteuerung, Schwarzbild, Format, Short: Gesicht nicht mittig oder Endkarten-Stimme
   ± 1 LU): erst beheben und neu exportieren, dann eintragen. Stimmt die erkannte Videoart in der ersten Zeile nicht, mit `--art`
   neu bewerten. Hinweise (!) ansehen bzw. anhören (`ac bogen <export> --zeiten …`) und selbst entscheiden; was offen bleibt,
   gehört in `--pruefung`. Ton-Werte sind gemessen, nicht gehört (TON-02): so auch weitersagen.
1. **Eintragen**, je fertigem Video eine Zeile:
   ```bash
   python3 "$A" neu --datei "<export.mp4|mov>" --titel "A03 9 Recruiting-Agenturen" --art ad --version v31 \
     --projekt "<projektordner>" --pruefung "<ehrlich: was geprüft, was nur gemessen, was offen>"
   ```
   - `--art`: `ad`, `shortform`, `longform`. Gleicher Titel = gleiche Gruppe: die Seite zeigt Versionen als Pillen (v30, v31 …), die
     Vorgängerversion wird von selbst verknüpft.
   - Hat die Gruppe eine Vorversion, berechnet der Befehl selbst, welche Abschnitte sich im Bild geändert haben (Feld `geaendert`,
     auf der Abspielleiste gelb hervorgehoben, „geändert gegenüber vN“). Nur bei gleicher Länge; sonst oder bei Bedarf von Hand:
     `--geaendert "36-41,0:49-0:57"`. Nachträglich: `python3 "$A" aenderungen <id> [--geaendert …]`.
   - Vorschaubild und, wenn nötig, eine abspielbare H.264-Fassung (ProRes/DNx) legt der Befehl selbst im Cache an; das Original bleibt
     unberührt. Ausgabe: `{"id": …, "url": …}`.
   - Mehrere Videos einer Runde: alle eintragen, dann die Übersicht öffnen statt einer Unterseite.
2. **Öffnen in der Mac-App** (Abiel 06.12.: „die Abnahmen immer in der App machen“): Werkzeug `abnahme_zeigen` des MCP-Servers
   `ac-studio` mit `video_id` (bei mehreren ohne: Übersicht). Es startet die App, wenn nötig, holt sie nach vorn und kann mit `zeit`
   gleich an eine Stelle springen. Gibt es die Werkzeuge in dieser Session nicht (Plugin frisch installiert, Claude nicht neu gestartet):
   `open "acstudio://abnahme/<id>"` (bei mehreren: `open "acstudio://abnahme"`). Fehlt die App (andere Rechner), im eingebauten Browser
   (`mcp__Claude_Browser__navigate`) die `url` aus der Ausgabe öffnen (bei mehreren: `http://localhost:8800/abnahme`). Lädt die Seite nicht, ist das AC Studio aus:
   `launchctl kickstart -k gui/$(id -u)/de.agentur-consulting.studio` (anderes Label in den Einstellungen: `studio_label`;
   gibt es noch keinen LaunchAgent: Skill `einrichten`).
3. **Warten** im Hintergrund (Bash mit `run_in_background`, kein Abfragen in einer Schleife):
   `python3 "$A" warte <id>` (je Video; bis 8 Stunden). Der Befehl endet, sobald auf der Seite „Fertig kommentiert“ oder
   „Abnehmen“ gedrückt wird, und Claude wird damit von selbst geweckt.
4. **Ein Satz an Abiel**: das Video liegt auf der Seite, dazu die ehrliche Prüf-Liste (was nicht geprüft ist). Keine Tabellen,
   keine Kontaktbögen mehr, außer er fragt.

Der Hook `nach_export` erinnert daran nach jedem erkannten Export und nach `abnahme.py neu`.

## 2. „Fertig kommentiert“: einarbeiten

Die Ausgabe von `warte` beginnt mit `FERTIG KOMMENTIERT` und listet je Kommentar Zeit, Text, wer, `id`. Kommt sie in einer neuen
Session an, meldet sie der Hook bei der nächsten Nachricht (`python3 "$A" offen` zeigt dasselbe als JSON).

0. **Zeichnungen ansehen**: Abiel kann mit dem roten Stift ins Bild malen (Kreise, Pfeile). Dann steht unter dem Kommentar
   `Zeichnung (rot, ins Bild gemalt): <pfad>.png` (bei `offen`: Feld `bild`). Das PNG ist das Videobild an der Kommentarzeit mit der
   Zeichnung darüber: **immer mit Read ansehen**, bevor der Kommentar gedeutet wird. Kommentare können auch nur aus einer Zeichnung bestehen.
1. **Skill `feedback`**: jeden Kommentar einsortieren (Regel ins Stilbuch, wenn er über dieses Video hinaus gilt; „Gilt für alle
   Videos“ ist immer eine Regel), Aufgaben ableiten.
2. Mehrere Punkte: ARB-06 (Plan nennen, ein Muster zeigen). Arbeitet Abiel in der Timeline, ARB-02/03 beachten.
3. Je erledigtem Kommentar kurz beantworten, was daraus wurde (die Antwort erscheint auf der Seite grau unter dem Kommentar):
   `python3 "$A" antwort <video-id> <kommentar-id> "Schrift auf 64 px, Regel GRA-11 neu"`
   Nicht Machbares auch beantworten, mit Grund. Solange Kommentare unbeantwortet sind, lässt der Stop-Hook Claude nicht aufhören.
4. Die überarbeitete Fassung ist ein neuer Export: wieder Abschnitt 1 mit gleichem Titel und nächster Version. So entsteht die
   Versionskette auf der Seite. Betreffen die Kommentare nur einzelne Stellen: Grafik-Änderungen zuerst in der Werkbank zeigen,
   dann nur die Stelle exportieren (`ac resolve stelle … --alt <letzte Fassung>`), nicht das ganze Video.

## 3. „Abnehmen“

Endet `warte` mit `ABGENOMMEN`, oder sagt Abiel im Chat „passt“, „abgenommen“, „kann raus“
(dann `python3 "$A" status <id> abgenommen`):

- Erst jetzt darf das Video an Auftraggeber (ARB-09). Fertige Datei nach `~/Agentur Consulting/<Ads|YouTube|Reels>` kopieren.
- Für Auftraggeber bei Bedarf eine einzelne HTML-Datei packen (`werkzeug/medien/pack_media.py`, `pack_page.py`; Vorher/Nachher mit
  `compare_clips.py` und `vorlagen/aenderungen_seite.html`). Schicken tut Abiel.
- Stand in `Arbeitsdateien/NOTIZEN.md` des Projekts eintragen (ARB-11).
- **Board** (Abiel 06.12.): Die Seite heißt in der App „Board“ (intern weiter `abnahme`). Sie zeigt alles, was gerade aktuell ist: Videos zum
  Kommentieren und Videos in Bearbeitung ohne Export (`vorhaben`, z. B. das YouTube-Video, solange es nicht hochgeladen ist). Beginnt die
  Arbeit an einem neuen Video, gleich eine `vorhaben`-Karte anlegen (Titel = späterer Export-Titel). Abiel hakt Videos selbst als
  „Abgegeben“ ab (Knopf auf der Karte, im Video unten, oder je Projekt); das setzt `archiviert`, das Video steht dann unter „Abgegeben“.
- **Ein Video = eine Karte** (Abiel 06.12.: „das alles ist gerade ein Video … in eine Seite reinpacken“): Teil-Exporte eines Videos (Intro,
  Musik-Hörprobe, einzelner Abschnitt) mit `neu … --video <gruppe der vorhaben-Karte> --teil Intro` eintragen; spätere Versionen derselben
  Gruppe erben das von selbst. Die Seite zeigt alle Teile als Pillen („Intro v3 … v12 · Musik A B C“). Reels aus einem YouTube-Video sind
  eigene Videos (eigene Karten), kein Teil.
- **Aufräumen** (Abiel 06.12.: „das ist alles schon vorbei, deswegen brauche ich das nicht mehr“): Ist ein Projekt ganz abgegeben (alle
  Videos raus, Hörproben und Tests entschieden), seine Videos archivieren: `python3 "$A" archiv --projekt "<Teil des Projektpfads>"`.
  Die Übersicht zeigt aktive Videos nach Projekt; Abiel kann selbst je Projekt „Archivieren“ drücken. Nie löschen (`weg`), nur archivieren.

## Die App bedienen (MCP `ac-studio`)

Abiel will die Abnahmen in der App, nicht im eingebauten Browser. Werkzeuge (`werkzeug/studio_mcp/server.py`, über den Steuerkanal
`/api/steuer` des Studios; die offene Seite in der App führt die Befehle aus):

| Werkzeug | Zweck |
|---|---|
| `abnahme_zeigen` | Video (oder Übersicht) öffnen, optional `zeit` und `abspielen`; `nach_vorn: false` lässt Abiel, wo er ist |
| `studio_oeffnen` | andere Seite: start, broll, werkbank, belege, kunden, schleife, eingang, projekte, feedback, stil, wissen, plugin |
| `studio_steuern` | `zeit` (springen), `abspielen`, `pause`, `neu_laden`, `nach_vorn` |
| `studio_stand` | was die App zeigt: Seite, Video mit Titel/Version/Status, Player-Zeit, ob es läuft |
| `studio_bild` | Bild des App-Fensters (mit dem aktuellen Videobild), z. B. um eine Stelle zu besprechen, über die Abiel redet |
| `abnahme_videos` | Videos auf der Abnahme mit id, Version, Status, offenen Kommentaren |

Sagt Abiel „schau mal hier“ oder „bei dieser Stelle“: `studio_stand` (Zeit) und `studio_bild`. Zum Ausprobieren ohne MCP:
`python3 werkzeug/studio_mcp/server.py probe <werkzeug> '<json>'`.

## Kommentare aus dem Chat

Schreibt Abiel Kommentare im Chat statt auf der Seite („0:12 Schrift zu klein“): genauso Skill `feedback`; für die Übersicht kann
Claude sie mit der Schnittstelle der Seite eintragen (`POST /api/abnahme` mit `{"aktion":"kommentar","id":…,"von":"Abiel","t":12,"text":…}`).

## Befehle

| Befehl | Zweck |
|---|---|
| `neu --datei --titel --art --version [--projekt --pruefung --gruppe --geaendert]` | Video eintragen (Änderungen zur Vorversion berechnet es selbst) |
| `aenderungen <id> [--geaendert "36-41,49-57"]` | geänderte Abschnitte neu berechnen oder von Hand setzen |
| `weg <id>` | Eintrag entfernen (nur Tests/Fehleinträge, Video bleibt) |
| `liste` | alle Videos mit Status |
| `offen` | unbeantwortete Kommentare (JSON) |
| `warte <id> [--minuten 480]` | blockiert bis „Fertig kommentiert“ / „Abnehmen“ |
| `antwort <id> <kid> "<text>"` | Claudes Antwort auf einen Kommentar |
| `status <id> neu\|kommentiert\|in-arbeit\|abgenommen` | Status setzen |
| `zuordnen <video> <gruppe…> [--teil Intro]` | Gruppen als Teile eines Videos führen (eine Karte, eine Seite) |
| `vorhaben --titel --art [--projekt --notiz --poster-von <id>]` | Karte „In Bearbeitung“ für ein Video ohne Export; der erste Export mit gleichem Titel ersetzt sie |
| `archiv [ids] [--gruppe G] [--projekt TEIL] [--zurueck]` | abgegebene Videos ins Archiv (bleiben erhalten, eigener Reiter „Archiv“), `--zurueck` holt sie wieder |
