---
name: longform
description: Schneidet YouTube-Videos (Longform, Querformat 16:9, etwa 15 bis 30 Minuten, Sprecher spricht mit Präsentation, B-Rolls und Belegen) für Agentur Consulting - Takes und Ton synchronisieren, Rohschnitt ohne Versprecher, Folien und Proof an Wörter hängen, B-Roll-Stellen, Musik und Geräusche, Sneak Peek im Intro, Resolve-Timeline mit Originalclips per Skript bauen, Abiels Handarbeit an Ort und Stelle ändern, Thumbnail-Standbilder. Verwenden, wenn ein YouTube-Video geschnitten, überarbeitet oder geplant wird, wenn Feedback zu einem YouTube-Video kommt, oder wenn ein Ordner unter `03. YouTube` oder ein Resolve-Projekt `AC_YT…` im Spiel ist. Nicht für Ads (`02. Ads`, Skill `ad`) und nicht für Reels oder Shorts, auch wenn sie aus einem YouTube-Video stammen (Skill `shortform`).
---

# Longform: YouTube-Videos

Ein YouTube-Video ist ein Talking Head von Sprecher (20 min und mehr) mit Präsentation neben ihm, Belegen von der Website, B-Rolls und
Kapiteln. Gedreht wird mit der Nikon in N-Log; der Ton kommt oft aus einem parallelen Screenrecording.
Geliefert wird eine **DaVinci-Resolve-Timeline mit Originalclips**: Claude macht Rohschnitt, Folien, B-Roll-Vorschläge und Ton,
Abiel gradet, stabilisiert und feilt selbst. Gerendert wird, wenn er es sagt.

## Zuerst

1. **Stilbuch lesen**: `~/Agentur Consulting/Plugin/agentur-consulting/stilbuch/`, zuerst `LIESMICH.md`, dann `regeln/` und
   `massstaebe/` (dort auch der Stil des YouTube-Kanals). Fehlt die Arbeitskopie: `stilbuch/` im installierten Plugin, zwei Ebenen
   über diesem Skill (`../../stilbuch`). Was Abiel und Auftraggeber wollen, steht nur dort; das Stilbuch geht diesem Skill vor.
2. **Projektstand**: `Arbeitsdateien/NOTIZEN.md` des Projekts zuerst lesen und laufend ergänzen.
3. **Platten**: `/Volumes/My Passport/Agentur Consulting` oder `/Volumes/X10 PRO/Agentur Consulting`. Fehlt beides: sagen, nicht raten.
4. **Messwerkzeug `ac`** (`${CLAUDE_PLUGIN_ROOT}/werkzeug/ac/ac`, Anleitung `werkzeug/ac/ANLEITUNG.md`): für jede A-Roll zuerst
   `ac worte <clip>` (Transkript mit Wortzeiten) und `ac gesicht <clip>` (Kopf-Sperrzone, freie Ränder). Erst danach Text, Grafik,
   Ausschnitt setzen, nie über die Sperrzone. Wird doch ein Bild gebraucht: `ac bogen <clip> --gesicht` statt einzelner Standbilder.
   Die Programme messen nur; Schnitte, Pausen, Untertitel, Zooms und Platzierung entscheidest du (ARB-13).

Durchgespieltes Beispiel: YouTube 01, `03. YouTube/01 - 26 Agenturen geholfen` (NOTIZEN.md mit jeder Runde, Resolve-Projekt
`AC_YT01_26-Agenturen`, Liste „was wann warum“ in `~/Agentur Consulting/YouTube/01 - Ablauf (was wann warum).md`).
Einzelheiten zu jedem Schritt, Spuren und Messwerten: `ablauf.md` neben dieser Datei.

## Ablauf

1. **Projekt anlegen**: `03. YouTube/NN - Titel` mit `A-Roll`, `Screenrecordings`, `Arbeitsdateien`, `Export`. Werkzeug-Vorlagen
   aus `werkzeug/longform/` in die `Arbeitsdateien` kopieren und die Köpfe anpassen (Tabelle unten).
2. **Material sichten**: Länge, Auflösung, fps, Log-Art jeder Datei in die NOTIZEN.md. Gehört ein Screenrecording zum Dreh,
   den Versatz zur Kamera messen (`sync.py`, Kreuzkorrelation der Hüllkurven; Güte und zweitbesten Wert notieren) und die Drift.
3. **Transkript mit Wortzeiten** (Scribe aus `reel-edit` oder faster-whisper). Viele Sätze sind mehrfach eingesprochen: es gilt
   der letzte vollständige Anlauf. Aufbau des Videos (Hook, Kapitel mit Zeit) in die NOTIZEN.md.
4. **Rohschnitt** (`plan.py plan`): Takes als (erste Wörter, letzte Wörter, frühester Beginn), Zwischengespräche und Versprecher raus,
   lange Pausen kürzen. Dann `plan.py ton` (Stimme zusammensetzen, −14 LUFS) und die Prüfungen `pruef_ton.py`, `pruef_sync.py`,
   `pruef_takes.py`. Gesprochene Angaben, die nicht stimmen (z. B. Länge des Videos), als Frage an Abiel notieren, nicht ändern.
5. **Erst den Anfang zeigen**: die ersten Minuten mit Folien und B-Roll-Stellen als Probe, dann erst den Rest (Stilbuch).
6. **Inhalte** (`folien.py`): jede Folie, Betonung, Kapitelkarte und jeder Beleg hängt an Wörtern des Transkripts. Texte nur aus
   dem Gesagten. Proof-Stellen suchen (Kunden, Ergebnisse, Termine) und echte Ausschnitte von agentur-consulting.de nehmen.
   Kundennamen und Zahlen von der Website vor dem Einbau mit der Seite vergleichen; was die Website nicht belegt, als Frage melden.
7. **B-Roll-Stellen**: Stellen und Satz festlegen, die Auswahl macht der **Skill `b-roll`**. Ergebnis als Plan-Datei
   (`broll_plan_*.json`: Stelle, Zeit, Clip, ab, Grund), `brolle.py` hängt ihn ein. Take-Schnitte möglichst unter B-Rolls legen.
8. **Grafik-Ebene**: `grafik.py` baut Layout (Lage des Sprechers je Abschnitt) und eine durchsichtige HyperFrames-Komposition nur mit
   Grafik (`OVERLAY_ZIEL=<Ordner>`). Als PNG-Folge rendern und selbst zu ProRes 4444 mit Alpha kodieren (Werte in `ablauf.md`).
9. **Ton**: Musikbett je Kapitel und wenige Geräusche (`ton_v2.py`), Mix mit `mix_probe.py` nachbauen und messen. Neue Musik oder
   Geräusche kosten ElevenLabs-Guthaben: nur auf Abiels Auftrag, Geräusche aus dem vorhandenen Bestand bevorzugen.
   Hörprobe (60 bis 90 s mit Hook und einem Kapitelwechsel) früh geben; Claude kann nicht hören.
10. **Resolve-Timeline bauen**: `resolve_spec.py` → `resolve_import.py` (Projekt, Medien) → `resolve_bau.py "<Name>"` →
    `resolve_fahrten.py "<Name>"` (weiche Sprecher-Fahrten). Originalclips, ungegradet, nicht stabilisiert, Grafik auf eigener Spur,
    Marker für jede Grafik. Jede Runde eine neue Timeline mit neuem Namen, solange Abiel nicht darin gearbeitet hat.
11. **Prüfen** (Liste unten) und Abiel die Timeline zeigen, dazu die Liste „was wann warum“ (`ablauf_liste.py`): jede Einblendung mit
    Zeit, Satz und Grund. Abiel muss jede Sekunde begründen können.
12. **Ab Abiels erstem Eingriff nur noch an Ort und Stelle**: vorher Sicherung der Timeline als `.drt` und Abdruck aller Spuren
    (`abdruck.py`), nur die genannten Clips ändern, danach Abdruck vergleichen. Ersetzte Clips nicht löschen (Grades), sondern abgeschaltet
    liegen lassen. Muster: `broll_umsetzen.py`, `peek_legen.py`. `resolve_bau.py` und `resolve_fahrten.py` nie mehr auf diese Timeline.
13. **Intro-Sneak-Peek**, wenn gewünscht: `peek_bau.py` schneidet Momente aus einem Export mit Grafik, `peek_legen.py` legt sie auf eine
    eigene Spur (Werte in `ablauf.md`).
14. **Thumbnail**: 2 bis 3 Standbilder von Sprecher aus dem A-Roll (Blick in die Kamera mit Geste, andere Pose, Blick aufs MacBook) als
    Vorschlag in einen Ordner `Thumbnail-Standbilder`.
15. **Export**, wenn Abiel es sagt: aus Resolve (ProRes rendern, selbst kodieren, siehe Stolperfallen), Lautheit, Spitze, Länge und
    schwarze Bilder messen. Datei in `Export`, Name mit Version.
16. **Abnahme**: nach jedem Export Skill `abnahme` (zeigt das Video auf der Abnahme-Seite). Korrekturen und Feedback gehen über den
    Skill `feedback`. Danach Reels aus dem Video: Skill `shortform`.

## Prüfen vor dem Zeigen

- Standbilder aus Resolve an jeder Fahrt, jedem Kapitel und jeder Grafik (`ExportCurrentFrameAsStill`, absoluter Pfad, Edit-Seite).
- `kamera_pruefung.py "<Timeline>"` an der fertigen Timeline (SCH-04): kein Sprecher-Blitzer zwischen zwei Einblendungen, kein Schnitt während einer Ein-/Ausblendung, keine sichtbare Einstellung unter 2,5 s. Misst die Deckung jeder Grafik-Datei am Alpha; Funde beheben, bevor Abiel die Timeline sieht. Meldet auch LÜCKE: eine Einblendung (auch neben dem Sprecher) ist 1–12 Bilder vor der folgenden Deckung schon weg (SCH-05). Vor jedem Export laufen lassen.
- Schnitte zählen: welche liegen unter B-Roll, welche sind sichtbar. Liste der sichtbaren Schnitte mit Zeit in die NOTIZEN.md.
- Keine B-Roll endet kurz vor einem Schnitt; Werte und Regel im Stilbuch.
- `luecken.py`: längste Strecken nur Sprecher mit dem Text dort.
- **Bilderbogen aller B-Rolls in Reihenfolge** (ein Mittelbild je Clip mit Zeit und Stelle) ansehen: gleiche Motive oder dieselbe Person direkt
  hintereinander (BRL-02, z. B. drei Konferenztisch-Runden) und beliebige Motive (BRL-01) findet nur das Auge; eine Messung nach Drehserie meldet
  höchstens Verdacht (VSL Danke-Seite 04.12.: sechs Clips getauscht, einer gestrichen).
- Zwei gleiche Clips im Video, Bildschirm-Clips mit lesbaren Klarnamen, verwackelte Clips: als Liste an Abiel.
- Ton: Gesamtlautheit, Spitze, Musik je Abschnitt, Sprünge an den Kapitelwechseln (`mix_probe.py`).
- Im Abschluss sagen, was nur gemessen und nicht gesehen oder gehört wurde, und Zwischenstände als Zwischenstand kennzeichnen.

## Werkzeug

In `~/Agentur Consulting/Plugin/agentur-consulting/werkzeug/longform/` (installiert `../../werkzeug/longform/`). **Vorlagen aus
YouTube 01** vom PC: Pfade stehen oft als `D:\…` oder `C:\Users\<nutzer>\Documents\…` im Kopf und müssen für den Mac umgestellt werden.
Kein Skript enthält Schlüssel. `musik_yt01.py` (Musik über ElevenLabs) ist bewusst nicht kopiert: es liest einen privaten Schlüsselpfad.

| Skript | Wofür |
|---|---|
| `sync.py` | Versatz Kamera ↔ Screenrecording (Kreuzkorrelation der Hüllkurven) |
| `plan.py` | `plan`: Takes → `plan.json` (Stücke auf Kamerabildern, Wörter in neuer Zeit); `ton`: Stimme; `proxy`: Vorschau-A-Roll |
| `pruef_ton.py`, `pruef_sync.py`, `pruef_takes.py` | Ton gegen Plan (faster-whisper), Lippensynchronität, Luft und Pegel an Take-Kanten |
| `folien.py` | alle Visuals, an Wörter gehängt (Folie, Betonung, Kapitel, B-Roll) |
| `brolle.py` | B-Roll-Plan einhängen, Vorschau-Clips, Bewegung messen |
| `grafik.py`, `variante2.py` | Layout, Vorschau-Komposition, Grafik-Ebene (`OVERLAY_ZIEL`), Kartenwand (`WAND_ZIEL`) |
| `ton_v2.py`, `mix_probe.py` | Musik-Kurve und Geräusche nach Regeln, Mix nachbauen und messen |
| `resolve_verbinden.py` | Verbindung zur Skript-Schnittstelle (Windows-Pfade; auf dem Mac `RESOLVE_SCRIPT_API`/`_LIB` setzen) |
| `resolve_spec.py`, `resolve_import.py`, `resolve_bau.py` | Timeline-Beschreibung, Projekt und Medien, Timeline bauen (ersetzt gleichnamige!) |
| `resolve_fahrten.py` | weiche Sprecher-Fahrten per Fusion-Transform in den A-Roll-Clips |
| `abdruck.py` | Abdruck aller Spuren (Lage, Eigenschaften, Nodes, LUTs, Marker) für Vorher/Nachher |
| `broll_umsetzen.py` | Muster für eine Änderung an Ort und Stelle (Clip kopieren mit `CopyGrades`, Klicks setzen) |
| `peek_bau.py`, `peek_legen.py` | Sneak Peek im Intro bauen und auf eigene Spur legen |
| `ablauf_liste.py` | Liste „was wann warum“ für Abiel |
| `kamera_pruefung.py` | fertige Timeline gegen SCH-04: Blitzer zwischen Einblendungen, Schnitt in Ein-/Ausblendung, kurze Einstellungen (Pfad `GRAFIK` im Kopf anpassen) |
| `luecken.py`, `stichproben.py` | Strecken ohne Grafik; Stichbilder eines Films als Übersicht |
| `kontrolle_render.py`, `kontrolle_daten.py` | B-Roll-Kontrolle: jede B-Roll mit 2 s Sprecher davor als Clip, Daten für eine Prüfseite |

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

Die wichtigsten; alle mit Werten in `ablauf.md`, Resolve allgemein in `stilbuch/technik.md`.
- `resolve_bau.py` und `resolve_timeline.py` **löschen eine Timeline gleichen Namens**: nach Abiels Handarbeit nur mit neuem Namen.
- Offenes Hinweisfenster in Resolve blockiert die Schnittstelle (alles gibt None zurück): Abiel sagen, was dort steht.
- Fahrten lassen sich über die API nicht als Keyframes setzen: `resolve_fahrten.py` (Fusion-Ausdruck) oder Hilfs-Timeline per XML.
- `SetTrackEnable` wirkt im Render nicht; zum Rendern ohne Spur eine Timeline-Kopie.
- Fehlende LUT aus Abiels Grade: Resolve rendert still ohne sie. Vor jedem Render prüfen.
- HyperFrames-Render langer Grafik: nie MOV direkt, `HF_DE_STALL_MS=3600000` setzen, nie `snapshot` während eines Renders.
