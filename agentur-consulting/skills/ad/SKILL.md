---
name: ad
description: Schneidet Meta-Ads für Agentur Consulting (Hochformat 9:16, 30–95 s, Sprecher als Talking Head mit echten Belegen, Whiteboard, B-Roll und Mail-CTA) in DaVinci Resolve, mit Grafik-Stücken aus HyperFrames. Greift von selbst, sobald es um ein Ad, eine Werbeanzeige, ein Meta Ad, einen Hook oder Intro einer Ad, eine Ad-Batch oder einen Ordner unter `02. Ads` geht, beim Planen, Bauen, Überarbeiten und Prüfen. Nicht für Reels, Shorts (Skill shortform) oder YouTube (Skill longform).
---

# Ad

Ein Ad ist ein Hochformat-Video von 30 bis 95 Sekunden: Hook, Problem, Lösung, Beweis, CTA. Sprecher spricht, dazu kommen echte Belege,
Whiteboard-Erklärungen, B-Rolls und Schrift am Sprecher. Maßstab ist A03 v30.

## 0. Vor allem anderen

1. **Stilbuch lesen**: `~/Agentur Consulting/Plugin/agentur-consulting/stilbuch/` (fehlt die Arbeitskopie: `stilbuch/` im Plugin).
   Zuerst `LIESMICH.md`, dann `regeln/ad.md` und alle allgemeinen Regeldateien. Für die Machart: `massstaebe/ads-v30-a03.md`.
2. **NOTIZEN.md des Projekts lesen** (bei der Batch: `~/Agentur Consulting/02. Ads/Batch Nov 26/Arbeitsdateien/NOTIZEN.md` und die
   Berichte in `Ads v30/`). Dort steht, was gesperrt ist, was Abiel schon bearbeitet hat und was offen ist.
3. **Ist die Timeline von Abiel bearbeitet?** Dann nur Einzeländerungen (Abschnitt 4), nie neu bauen (ARB-02).
4. **Messwerkzeug `ac`** (`${CLAUDE_PLUGIN_ROOT}/werkzeug/ac/ac`, Anleitung `werkzeug/ac/ANLEITUNG.md`): für jede A-Roll zuerst
   `ac worte <clip>` (Transkript mit Wortzeiten) und `ac gesicht <clip>` (Kopf-Sperrzone, freie Ränder). Erst danach Text, Grafik,
   Ausschnitt setzen, nie über die Sperrzone. Wird doch ein Bild gebraucht: `ac bogen <clip> --gesicht` statt einzelner Standbilder.
   Die Programme messen nur; Schnitte, Pausen, Untertitel, Zooms und Platzierung entscheidest du (ARB-13).

## 1. Planen

1. Takes transkribieren, besten Take wählen (flüssig, vollständig, erstes Ende = E-Mail-Akquise). Wahl und Grund in NOTIZEN.md.
2. Pausen und Atmer raus (SCH-11), dann erst alles andere.
3. **Szenenplan** Satz für Satz: Form (SCH-03), Beleg (Zuordnung PRF-02), Bewegung, Geräusch. Jede Einblendung steht neben ihrem Satz.
   Vorlage für Unter-Agenten: `auftraege/AUFTRAG-PLAN.md`.
4. **Intro** zuerst und einzeln (AD-02, AD-04): eigene Bildidee, als HyperFrames-Probe in einem eigenen Ordner, Muster
   `02. Ads/Batch Nov 26/A02 Regie/M01 Intro/` (`hf/`, `sfx/lege.py`, `rendere.py` achtfach mit Bewegungsunschärfe, Kontaktbogen in `pruefung/`).
5. **B-Rolls**: Skill `b-roll` (von selbst, für jede Stelle, die eine braucht).
6. **Belege klären** (PRF-10): Zahlen gegen die Website, Namen Dritter markieren. Offene Fragen gesammelt an Abiel.
7. Bei mehreren Ads: Plan einer Ad zeigen, dann der Rest (ARB-06); ähnliche Sätze verschieden lösen (AD-03).

## 2. Bauen (Werkzeuge v30)

Beschreibung jedes Werkzeugs: `werkzeug/resolve/WERKZEUG-v30.md` im Plugin. Die Skripte sind Vorlagen der Batch Nov 26; für eine neue
Batch in deren `Arbeitsdateien` kopieren (`pfade.py` findet die Platten selbst). Aufruf mit `~/.venvs/ac/bin/python`.

```
Platte (v30_platte.py) → Sprecher-Clips (v30_clip.py) → Grafik-Stücke mit stilbau (werkzeug/hyperframes/stilbau.py)
→ plan.json → v30_untertitel.py, v30_sfx.py → v30_setze.py <Ad> pruefe → v30_setze.py <Ad> → v30_export.py <Ad>
```

- Resolve nur über `v30_resolve.sitzung()` (Sperre, ein Prozess zur Zeit). Nie die Oberfläche bedienen (ARB-01).
- Neue Render-Fassung immer unter neuem Dateinamen (ARB-05).
- B-Rolls ungegradet einsetzen und das sagen (ARB-04).
- Mit Unter-Agenten: `auftraege/AUFTRAG-BAU.md`, danach eine **unabhängige** Prüfung mit `AUFTRAG-PRUEFUNG.md`, Nachbessern mit
  `AUFTRAG-NACHBESSERN.md`. Höchstens zwei Agenten gleichzeitig, nur ein HyperFrames-Render zur Zeit.

## 3. Prüfen (vor jedem Export, von selbst)

Jede Regel des Stilbuchs hat ein „Erfüllt, wenn“. Die gelten für die Ad, besonders:

- Kontaktbögen und Grenzbilder ansehen (`v30_export.py`), nicht nur messen.
- Nähte messen (SCH-09), Schlüsselwörter ≥ 30 Bilder scharf (SCH-12), kein Sprecher-Stück unter 2 s (SCH-04).
- Untertitel nie auf Gesicht oder Händen, Kontrast (CAP-03); Namen Dritter in voller Auflösung (PRF-05).
- Erste 12 s aller Ads nebeneinander (AD-03).
- Ehrliche Liste: was nicht geprüft ist (Ton nicht gehört, Bewegung nur an Bildfolgen).

## 4. Einzeländerungen an einer bearbeiteten Timeline

Sobald Abiel in einer „<Ad> v30“ arbeitet: `v30_setze.py <Ad> sperre "<Grund>"`. Danach nur noch an Ort und Stelle:

| Aufgabe | Werkzeug |
|---|---|
| Grafik-Clip tauschen (neu gerendert) | `v30_tausche_quelle.py` (ReplaceClip, Grade bleibt) |
| B-Roll tauschen | `tausch.py` (alter Clip bleibt ausgeschaltet liegen, ARB-03) |
| Stück aus der Timeline nehmen | `schnitt_raus.py` |
| Einblendung ersetzen, Vollbild-Fahrten | `v25.py`, dann `fahrt25.py` |
| Grade von Abiels Master verteilen | nur auf seinen Auftrag (`grade24.py` bzw. CopyGrades) |
| Masken säubern | `v30_maske_sauber.py` |
| „Media offline“ nach Platten-Abmeldung | `v30_neu_verknuepfen.py` |
| Studio-Stimme, Hörprobe | `stimme_roh.py`, `stimme_studio.py` (ElevenLabs, kostet) |
| Endexport mit Messung | `v30_final.py` bzw. `export_final.py`, nur auf Abiels Wort |

Liegen an einer genannten Stelle mehrere Clips: erst benennen, welcher gemeint ist.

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

## 5. Abschluss (von selbst)

1. Probe-Export unter neuem Namen in `Export/`.
2. **Skill `abnahme`**: zeigt die Ad auf der Abnahme-Seite. Abiel muss das nicht sagen.
3. NOTIZEN.md ergänzen: Stand, was gebaut, was offen.
4. Kommen Kommentare oder Korrekturen: **Skill `feedback`**. Er trägt Regeln ins Stilbuch ein und gibt die Aufgabenliste zurück; dann
   hier mit Abschnitt 4 weiter.

## Stolperfallen

- Resolve-Eigenheiten (PNG fest 5 s, Standbild-Pfad absolut, Hinweisfenster blockieren die Schnittstelle, Spuren nur auf der Edit-Seite
  schaltbar): `stilbuch/technik.md` „DaVinci Resolve“.
- Wird eine Einblendung entfernt, liegt darunter die A-Roll in Split-Lage: Ersatz einplanen. Verdeckte Take-Schnitte werden sichtbar.
- Grafik nach einer Änderung immer erst neu bauen, dann rendern.
- Die Mail-Landingpage scrollt nach dem Klick an Umsatzkarten vorbei: CTA aus zwei Stücken.
- Ein Upload ins Google Drive geht aus der Session nicht.
- Alte Abläufe (HyperFrames-Ad 01, Batch v20–v25) mit allen Schritten: `werkzeug/archiv/ad-SKILL-bis-0.4.6.md`.
