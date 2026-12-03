---
name: shortform
description: Schneidet Reels und Shorts (Hochformat 9:16, 1080x1920, etwa 20 bis 60 Sekunden) für Agentur Consulting - Stellen aus einem YouTube-Video finden und als Hochkant-Clip herausschneiden, Ausschnitt dem Sprecher folgen lassen, Untertitel, Ton, mehrere Fassungen je Idee, Export. Verwenden, wenn ein Reel, Short, Instagram-/TikTok-Clip oder Hochformat-Clip geschnitten, überarbeitet oder geplant wird, wenn Momente aus einem Longform-Video für Social Media gesucht werden, wenn Feedback zu einem Reel oder Short kommt, oder wenn ein Ordner unter `01. Reels` oder `YouTube/NN - Reels`/`- Shorts` im Spiel ist. Nicht für Ads (Meta-Werbeanzeigen, `02. Ads`), dafür gibt es den Skill `ad`; nicht für das YouTube-Video selbst (Skill `longform`).
---

# Shortform: Reels und Shorts

Ein Reel ist ein Hochkant-Clip mit dem Sprecher: ein Gedanke, Hook vorn, gestrafft. Meist stammt er aus einem
YouTube-Video, weil kaum Zeit für eigene Drehs bleibt. Selten gibt es eine eigene A-Roll (Beispiel `01. Reels/Reel 01 - Schmerz waehlen`).

## Zuerst

1. **Stilbuch lesen**: `~/Agentur Consulting/Plugin/agentur-consulting/stilbuch/`, zuerst `LIESMICH.md`, dann `regeln/`
   (für Shortform vor allem Schnitt, Captions, Grafik, Ton) und `massstaebe/`. Fehlt die Arbeitskopie: `stilbuch/` im installierten
   Plugin, zwei Ebenen über diesem Skill (`../../stilbuch`). Was Abiel und Auftraggeber wollen, steht nur dort; das Stilbuch geht diesem Skill vor.
2. **Projektstand**: `Arbeitsdateien/NOTIZEN.md` des Projekts zuerst lesen und laufend ergänzen (Entscheidungen, Messwerte, Stand).
   Bei Reels aus einem Longform-Video auch die NOTIZEN.md des Quellprojekts lesen.
3. **Platten**: Arbeitsmaterial auf `/Volumes/My Passport/Agentur Consulting` oder `/Volumes/X10 PRO/Agentur Consulting`.
   Fehlt beides oder steht nur `WD Unlocker` da: sagen, keine Ersatzpfade raten (Ordner siehe `stilbuch/ordner.md`).

Durchgespieltes Beispiel: die Reels aus YouTube 01. Projekt `03. YouTube/01 - 26 Agenturen geholfen` (NOTIZEN.md, Abschnitte
„25.11. spät“ und „30.11.“), Ergebnisse in `~/Agentur Consulting/YouTube/01 - Reels` und `01 - Shorts`.

## Ablauf A: Reel aus einem Longform-Video

1. **Stellen finden.** Transkript des Longform-Videos mit Wortzeiten nehmen (bei YouTube 01: `plan.json`, Feld `worte`, Videozeit).
   Stellen suchen mit Blick auf die Zielgruppe („Agenturinhaber bei 15–20k Monatsumsatz“): ein Gedanke, der ohne Rest des Videos
   verständlich ist, mit Tiefe, mit einem Satz, der als Hook taugt. Abiel 8 bis 10 Vorschläge geben: Titel, Zeit von–bis,
   Hook-Satz, warum. Dazu eine Ersatzbank. **Er wählt**; nichts bauen, was er nicht gewählt hat.
2. **Fassungen festlegen.** Welche Fassungen je Idee gebaut werden, steht im Stilbuch. Die Bauarten mit allen Werten stehen in
   `formate.md` neben dieser Datei.
3. **Rohmaterial aus Resolve holen** (`reels_render.py`): die gewählten Bereiche mit etwas Fleisch als 4K-ProRes mit Ton.
   - Das Projekt des Longform-Videos muss in Resolve offen sein. **Projekt nur wechseln, wenn Abiel Ja sagt** (er hat oft andere
     Projekte mit Render-Aufträgen offen); danach sein Projekt wieder laden.
   - `pruefen` zeigt Offline-Clips, `verbinden` hängt Windows-Pfade (`D:\…`) auf die SSD um.
   - Gerendert wird aus einer **Timeline-Kopie ohne Grafikspuren** (`SetTrackEnable` wirkt im Render nicht). Die Kopie anlegen,
     die Timeline, an der Abiel arbeitet, nie anfassen.
   - Vorher prüfen, ob alle LUTs aus Abiels Grade auf dem Rechner liegen (Stolperfallen).
4. **Gesichtsspur** je Rohdatei: `gesicht_mac.sh roh_<name>.mov gesicht_<name>.json` (Vision-Framework, jedes 3. Bild).
5. **Schnittliste** in `reels_bau.py` (`V`): je Reel Stücke `(Rohdatei, erstes Wort ab, letztes Wort ab, Zoom)` in Videosekunden.
   Hook-Satz nach vorn, Wiederholungen und Nebensätze raus. Grenzen setzt das Skript an Wortgrenzen (nie in ein Nachbarwort).
   Schreibweisen im Untertitel (Zahlen als Ziffern, Verhörer) in `ERSATZ`.
6. **B-Rolls**: Die B-Rolls der Longform-Timeline kommen mit (Spur 2, aus `timeline_v9.json`). Braucht ein Reel eine neue oder andere
   B-Roll: **Skill `b-roll`** benutzen, nicht selbst suchen. B-Rolls ungegradet lassen, wenn Abiel sie noch graden will.
7. **Bauen**: `python reels_bau.py <name>` schreibt Ton (Stimme vom Schnitt + Musikbett), Untertitel, Bild in einem Lauf.
8. **Prüfen** (Liste unten), dann **exportieren**: MP4 1080x1920, Name `Reel N - Titel.mp4`, Ablage nach `stilbuch/ordner.md`
   (YouTube 01: Zwischendateien in `~/Agentur Consulting/YouTube/01 - Reels/arbeit`, Ergebnis eine Ebene darüber).
9. **Abnahme**: nach dem Export Skill `abnahme` (zeigt das Video auf der Abnahme-Seite). Korrekturen und Feedback zu einem Reel gehen
   über den Skill `feedback`; er trägt Regeln ohne Rückfrage ins Stilbuch ein und gibt die Aufgaben zurück.

## Ablauf B: Reel mit eigener A-Roll

Bisher einmal gemacht (Reel 01, mit dem Skill `reel-edit`, vor dem Umzug nach Resolve). Muster für die Planung:
`01. Reels/Reel 01 - Schmerz waehlen/Arbeitsdateien/Schnittplan.md` (Tabelle: A-Roll-Zeit, Text, Bild, Overlay; Alternativ-Shots).

1. Ordner `01. Reels/NN - Titel` mit `A-Roll`, `Arbeitsdateien`, `Export` anlegen, NOTIZEN.md beginnen.
2. Alle Takes transkribieren (Scribe aus `reel-edit` oder faster-whisper), besten Take je Satz wählen, Schnittplan als Tabelle.
3. B-Rolls über den Skill `b-roll`. Log-Material: Nikon (`DSC_*`, `AZR_*`) N-Log, Sony (`C*`) S-Log3; Abiel gradet selbst.
4. Schnitt als Resolve-Timeline 1080x1920 mit Originalclips (Arbeitsweise wie bei Ads, siehe Skill `ad`) oder, wenn Abiel es so will,
   mit `reels_bau.py` aus einem 4K-Render. Dann weiter wie Ablauf A ab Schritt 7.

## Prüfen vor dem Export

- **Kontaktbogen** je Reel (ein Bild je Stück und an jedem B-Roll-Wechsel) ansehen: Gesicht im Bild, Augen auf gleicher Höhe,
  Untertitel nie auf dem Gesicht und nicht in der Instagram-Kopfleiste (oberste ~250 px), links und rechts Rand.
- **Bildzahl**: `reels_bau.py` druckt Ist und Soll; beide müssen gleich sein.
- **Ton**: Lautheit und Spitze messen (`ffmpeg -af ebur128=peak=true`). Schnitte liegen an Wortgrenzen laut Transkript; ob ein Wort
  angeschnitten klingt, kann nur Abiel hören. Zur Kontrolle ohne Ohren faster-whisper über den fertigen Ton laufen lassen und den
  Text mit der Schnittliste vergleichen (Muster `werkzeug/longform/pruef_ton.py`).
- **Text**: Untertitel gegen das Glossar im Stilbuch lesen (KI statt AI, Kunden/Leads, Zahlen als Ziffern).
- Im Abschluss sagen, was nur gemessen und nicht gesehen oder gehört wurde.

## Werkzeug

Liegt in `~/Agentur Consulting/Plugin/agentur-consulting/werkzeug/shortform/` (installiert: `../../werkzeug/shortform/` vom Skill aus).
**Vorlagen aus YouTube 01**: vor der Arbeit in die `Arbeitsdateien` des Projekts kopieren, dann Pfade, Stellen und Timeline-Namen
oben im Skript anpassen. Kein Skript enthält Schlüssel.

| Skript | Wofür | fest eingebaut |
|---|---|---|
| `reels_render.py` | Bereiche aus Resolve als 4K-ProRes holen (`pruefen`, `verbinden`, `render`); Mac | Projekt `AC_YT01…`, Timeline-Name, `STELLEN`, Ziel `~/Agentur Consulting/YouTube/01 - Reels/arbeit` |
| `reels_bau.py` | Reel bauen: Schnitt, Ausschnitt folgt Sprecher, Zoom, Untertitel, Ton, MP4; Mac (Stand 30.11.) | SSD-Pfad YouTube 01, `stimme.wav`, Musikbett, Fonts, `plan.json`, Ziel `~/Agentur Consulting/YouTube/01 - Reels` |
| `gesicht_mac.sh`, `gesicht_mac.swift` | Gesichtsspur mit dem Vision-Framework (ersetzt `gesicht.py`, OpenCV 5 hat keine Haar-Kaskade) | übersetztes Programm landet in `~/Agentur Consulting/YouTube/01 - Reels/arbeit/gesicht_mac` |
| `reels_farbe.py` | Notbehelf: 3D-LUT, die einen Mac-Render ohne fehlende LUT auf den PC-Look bringt | Pfade zu PC- und Mac-Renders |
| `shorts_render.py` | Bereiche aus Resolve rendern; Windows-Fassung (25.11.) | `D:\…`, Timeline „YT01 Schnitt v9“ |
| `shorts_bau.py` | Fassungen `V1` (Basis für Worte hinter dem Kopf), `V2` (gecroppt + Textzeile), `A`/`B` (alt); Windows | `D:\…`, `C:\Users\<nutzer>\Documents\…\01 - Shorts` |
| `shorts_v1.py` | Fassung 1: große Worte hinter dem Kopf (Matte), kleine Captions; Windows | `D:\…`, `C:\Users\<nutzer>\Documents\…` |

Die `shorts_*`-Skripte stammen vom PC: Pfade vor dem Lauf auf den Mac umstellen (Muster: Kopf von `reels_bau.py`).

## Stolperfallen

- **`SetTrackEnable` wirkt im Render nicht**: Grafikspuren rendern trotzdem mit. Immer eine Timeline-Kopie ohne diese Spuren.
- **Fehlende LUT**: Abiels A-Roll-Grade bei YouTube 01 nutzt `WAHLA VFX/LUTS - WVFX (9).cube`, die auf dem Mac und den SSDs fehlt.
  Resolve rendert dann **still ohne** sie. Vor jedem Render Nodes und LUT-Pfade der A-Roll prüfen; fehlt eine: Abiel sagen, er holt sie
  vom PC. `reels_farbe.py` war nur ein Notbehelf für fertige Reels.
- `SetRenderSettings` nimmt in Resolve 21.1 `VideoQuality` nicht an; MP4/H.264 kommt dann mit etwa 7 Mbit/s. Deshalb ProRes rendern
  und selbst kodieren. `AudioCodec` für MOV: `lpcm`.
- Nach dem Render `SetCurrentRenderFormatAndCodec` auf Abiels Format zurückstellen; seine Render-Aufträge in der Liste nicht anfassen.
- Freistellen für Fassung 1 mit `npx hyperframes@0.9.13 remove-background … --quality fast` dauert etwa 10 min je 30 s; TEMP auf die SSD.
- Beginnt ein Reel mit einer B-Roll, wo Sprecher anfangen soll: die B-Roll in der Render-Kopie löschen (`OHNE_BROLL`), nicht im Original.
- Musikbett per `atrim` schneiden, nicht mit `-ss` vor dem Eingang (sonst stimmt die Lautstärke-Kurve nicht).
- Dieselbe Stelle (z. B. ein Zitat) nicht in zwei Reels verwenden; beim Planen mehrerer Reels die Bereiche gegeneinander prüfen.
