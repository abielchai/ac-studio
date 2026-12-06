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
4. **Messwerkzeug `ac`** (`${CLAUDE_PLUGIN_ROOT}/werkzeug/ac/ac`, Anleitung `werkzeug/ac/ANLEITUNG.md`): für jede A-Roll zuerst
   `ac worte <clip>` (Transkript mit Wortzeiten) und `ac gesicht <clip>` (Kopf-Sperrzone, freie Ränder). Erst danach Text, Grafik,
   Ausschnitt setzen, nie über die Sperrzone. Wird doch ein Bild gebraucht: `ac bogen <clip> --gesicht` statt einzelner Standbilder.
   Die Programme messen nur; Schnitte, Pausen, Untertitel, Zooms und Platzierung entscheidest du (ARB-13).

Durchgespieltes Beispiel: die Reels aus YouTube 01. Projekt `03. YouTube/01 - 26 Agenturen geholfen` (NOTIZEN.md, Abschnitte
„25.11. spät“ und „30.11.“), Ergebnisse in `~/Agentur Consulting/YouTube/01 - Reels` und `01 - Shorts`.

## Ablauf A: Reels aus einem YouTube-Video (Standard SF-12)

„Mach aus diesem YouTube-Video fünf Reels“ heißt: genau die Split-Bauart der abgenommenen YT02-Shorts v8 (Werte: `formate.md`,
„Standard seit 03.12. nachts“), ohne Rückfrage zur Bauart. Muster zum Ansehen: `~/Agentur Consulting/YouTube/02 - Shorts/Fertig Split`.

1. **Stellen finden.** Transkript mit Wortzeiten (faster-whisper medium über die Stimme des Longforms, oder `plan.json`). Stellen für
   die Zielgruppe (SF-05): ein Gedanke, ohne Rest verständlich, Hook-Satz. Abiel Vorschläge geben (Titel, von–bis, Hook, warum),
   **er wählt** (SF-04). Hook-Titel je Reel gleich mitvorschlagen (SF-11), keine erfundenen Zahlen.
2. **Schnittliste** je Reel: Stücke `(Quelle, erstes Wort ab, letztes Wort ab[, fester Start])` in Videosekunden, Hook-Satz vorn,
   Nebensätze raus (Muster `V` in `split/shorts02_bau.py`). Verhörer in die Korrekturliste `FIX` (`split/shorts_split_bau.py`).
3. **Aus Resolve holen, direkt aus der Timeline des YouTube-Videos** (statt nachbauen). Projekt nur mit Abiels Ja wechseln;
   seine Timeline nie anfassen, immer Kopien:
   - **Sprecher:** Timeline-Kopie **ohne Grafikspuren** (aber mit B-Roll-Spur, wenn dort B-Rolls liegen), Bereiche der Stücke mit 1 s Rand,
     4K ProRes 422 HQ (`reels_render.py` als Muster). Abiels Grade ist damit drin. Vorher LUT-Pfade prüfen (Stolperfallen).
   - **Grafik-Alpha:** Kopie nur mit den Grafikspuren, ProRes 4444 mit Alpha, ganze Länge oder dieselben Bereiche.
   - **Export mit Grafik:** der fertige Export des Videos (oder Render der Original-Timeline).
   Sind Rohdateien da, aber keine Timeline: wie YT02 (Ton-Abgleich `roh_abgleich.py`, Grade-Timeline für Abiel, Render).
4. **Gesichtsspur** der Sprecher-Quelle: `gesicht_mac.sh <Sprecher.mov> gesicht_<name>.json`.
5. **Endkarten-Stimme** einmal je Satz erzeugen: ElevenLabs, Stimme „Sprecher (Agentur Consulting)“ (Schlüssel und Stimme: Memory
   „ElevenLabs“), Stille schneiden, auf den Pegel der Stimme bringen → `arbeit/cta_stimme2.wav`. Steht schon eine da: wiederverwenden.
6. **Bauen:** Skripte aus `werkzeug/shortform/split/` in die `Arbeitsdateien` kopieren, Pfade/Quellen oben anpassen (bei Timeline-
   Quellen: `lese_roh`/`gesicht` aus `shorts_split_bau.py` statt der Rohmaterial-Variante in `shorts_split2_bau.py`).
   Erst `--bild t1,t2,…` (Hook, Split, Vollbild, Wechsel, Halten), Standbilder ansehen, dann ganz rechnen.
7. **Prüfen** (Liste unten), Ausgabe `<Titel> Split vN.mp4`, fertige in einen Ordner „Fertig“.
8. **Abnahme**: Skill `abnahme`; Videos auf Wunsch auch per Datei in den Chat. Feedback über Skill `feedback`.

Das Intro-Short (Hook + Vorstellung des Videos als Trailer) bleibt 16:9 mit Titel und CTA (`split/shorts169_bau.py intro`).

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
| `split/shorts_split2_bau.py` | **Standard (SF-12)**: Split/Vollbild, oberes Feld aus Grafik-Alpha mit Halten, Hook, Untertitel, Endkarte mit Stimme, Ton; Sprecher aus Rohmaterial-Render | Pfade YT02 (`roh_gegradet_4k.mov`, `roh_teile.json`), `cta_stimme2.wav` |
| `split/shorts_split_bau.py` | Grundlage dazu (Maße, Modus, Gesicht, Untertitel, Karte); Sprecher aus der Timeline-Kopie ohne Grafik (`roh_<name>.mov` + LUT) | Pfade YT01/YT02, `FIX`-Liste |
| `split/shorts02_bau.py`, `split/shorts169_bau.py` | Schnittliste `V`, Wortgrenzen, Fonts/Titel; 16:9-Bauart fürs Intro-Short | Pfade YT01, Transkript, Titel |
| `split/roh_abgleich.py` | Stellen des Longforms im ungeschnittenen Rohmaterial über den Ton finden (nur ohne Timeline nötig) | Pfade YT01/YT02 |
| `reels_render.py` | Bereiche aus Resolve als 4K-ProRes holen (`pruefen`, `verbinden`, `render`); Mac | Projekt `AC_YT01…`, Timeline-Name, `STELLEN`, Ziel `~/Agentur Consulting/YouTube/01 - Reels/arbeit` |
| `reels_bau.py` | Reel bauen: Schnitt, Ausschnitt folgt Sprecher, Zoom, Untertitel, Ton, MP4; Mac (Stand 30.11.) | SSD-Pfad YouTube 01, `stimme.wav`, Musikbett, Fonts, `plan.json`, Ziel `~/Agentur Consulting/YouTube/01 - Reels` |
| `gesicht_mac.sh`, `gesicht_mac.swift` | Gesichtsspur mit dem Vision-Framework (ersetzt `gesicht.py`, OpenCV 5 hat keine Haar-Kaskade) | übersetztes Programm landet in `~/Agentur Consulting/YouTube/01 - Reels/arbeit/gesicht_mac` |
| `reels_farbe.py` | Notbehelf: 3D-LUT, die einen Mac-Render ohne fehlende LUT auf den PC-Look bringt | Pfade zu PC- und Mac-Renders |
| `shorts_render.py` | Bereiche aus Resolve rendern; Windows-Fassung (25.11.) | `D:\…`, Timeline „YT01 Schnitt v9“ |
| `shorts_bau.py` | Fassungen `V1` (Basis für Worte hinter dem Kopf), `V2` (gecroppt + Textzeile), `A`/`B` (alt); Windows | `D:\…`, `C:\Users\<nutzer>\Documents\…\01 - Shorts` |
| `shorts_v1.py` | Fassung 1: große Worte hinter dem Kopf (Matte), kleine Captions; Windows | `D:\…`, `C:\Users\<nutzer>\Documents\…` |

Die `shorts_*`-Skripte stammen vom PC: Pfade vor dem Lauf auf den Mac umstellen (Muster: Kopf von `reels_bau.py`).

## Schneller arbeiten (seit 06.12.2026)

- **Belege zuerst im Archiv**: `python3 "${CLAUDE_PLUGIN_ROOT}/werkzeug/belege/belege.py" suche <kunde oder thema>` (Seite `/belege`). Neue Belege nach dem Holen mit `einsammeln` aufnehmen.
- **Kundendaten nie neu sammeln**: `python3 "${CLAUDE_PLUGIN_ROOT}/werkzeug/kunden/kunden.py" zeige <name>` (Seite `/kunden`): Branche, Firma, Zahlen und Zitat von der Case-Seite, Website, Belege, wo der Kunde schon erwähnt wurde, Abiels Notizen. Zahlen nur so zeigen, wie sie auf der Case-Seite stehen. Fehlt etwas oder ist es veraltet: `kunden.py einsammeln`.
- **Bausteine statt neu bauen**: `python3 "${CLAUDE_PLUGIN_ROOT}/werkzeug/hyperframes/baustein.py" liste` – abgenommene Grafiken (YouTube-Kachel, Zähler-Glaskarte,
  Screenshot-Zoom mit Marker, schwebende Karten) mit eigenen Texten, Dateien, Reglern. Wo und womit, entscheidest du (ARB-13).
- **Grafik erst in der Werkbank zeigen, dann rendern**: `baustein.py bau … --werkbank` bzw. jeden HyperFrames-Ordner mit
  `python3 "${CLAUDE_PLUGIN_ROOT}/werkzeug/werkbank/werkbank.py" neu <ordner> --projekt "<Video>" [--unterlage <proxy> --ab <s>]` eintragen, Link zeigen, `werkbank.py warte <id>`.
  Bei „Passt“ mit den Reglerwerten aus `werkbank.py zeige <id>` rendern und einsetzen.
- **Handgriffe in Resolve mit `ac resolve`** statt neuer Projektskripte: `zeige`, `tauschen alt.mov=neu.mov`, `legen`, `ablegen`, `luecke`,
  `sicherung` (immer an Ort und Stelle, Sicherung + Abdruck vorher/nachher). Fehlt ein Handgriff, `acr.py` erweitern statt ein Projektskript zu schreiben.
- **Nur die geänderte Stelle exportieren**: `ac resolve stelle "<Timeline>" --von T --bis T --alt <letzte Fassung.mp4> --aus <neue Fassung.mp4>`
  ergibt eine neue ganze Fassung für die Abnahme (mit `--geaendert`, das der Befehl ausgibt). Nach `luecke` oder Verschiebungen und für die
  Endfassung immer ganz exportieren.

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
