# Ordner und Platten

## Wo was liegt (Stand 03.12.2026)

Der Ordner `Agentur Consulting` mit derselben Gliederung gibt es an drei Orten. Immer erst in der NOTIZEN.md des Projekts nachsehen, wo es
gerade bearbeitet wird; nie blind von einem Ort über einen anderen kopieren.

| Ort | Was dort liegt |
|---|---|
| `/Volumes/X10 PRO/Agentur Consulting` | Arbeitskopie seit 30.11. (Kopie der Passport, teils neuer), Werkzeuge der Ad-Batch (`02. Ads/Batch Nov 26/Arbeitsdateien`) |
| `/Volumes/X10 PRO/B-Roll` | alle B-Roll-Clips (Namen wie im Drive, z. B. `2026-08 AZR_0453.MOV`), 3840x2160 Log |
| `/Volumes/My Passport/Agentur Consulting` | Original-Ablage. Nichts löschen (Abiel braucht sie noch). |
| `~/Agentur Consulting` (intern) | Ergebnisse, Notizen, Plugin, AC Studio; außerdem die aktuelle Ad-Batch `02. Ads/Batch Nov 26` (Pläne, Regie-Logs, HyperFrames-Stücke) |
| `~/Agentur Consulting/AC Studio` | lokale App (localhost:8800): B-Roll-Bewertung, Abnahme, Eingang |

Fehlt eine Platte: ARB-12.

## Gliederung

| Ordner | Inhalt |
|---|---|
| `00. Infos & Werte` | Zahlen, Werte, Brand, Texte |
| `01. Reels/NN - Titel` | ein Ordner pro Reel oder Short-Reihe |
| `02. Ads/AdNN - Titel` | ein Ordner pro Ad; seit 26.11. Ads als Batch (`Batch Nov 26`) |
| `03. YouTube/NN - Titel` | ein Ordner pro Longform-Video |
| `04. B-Roll` | Katalog, Bewertung (`B-Roll-Bewertung.md`, nur noch grober Hinweis; gültig ist das AC Studio) |
| `05. Referenzen` | Instagram, Website, Reel-Referenzen |

## Ein Projekt

```
NN - Titel/
  A-Roll/            alle Takes, unverändert
  Arbeitsdateien/    Skripte, Zwischenstände, NOTIZEN.md (Arbeitslog, ARB-11)
  Export/            fertige Renders, je Version ein neuer Dateiname
```

- Neues Projekt: Ordner `NN - Titel` im passenden Bereich, darin diese drei Unterordner und eine NOTIZEN.md mit Ziel, Material, Stand.
- Fertige Videos zusätzlich nach `~/Agentur Consulting/<Ads|YouTube|Reels>` kopieren.
- Rohmaterial kommt aus dem geteilten Drive „Marketing“. Bewährt: Abiel lädt Ordner als ZIP nach Downloads, entpackt wird nach `A-Roll`.
  Ein Upload ins Drive ist aus der Session nicht möglich.
- Resolve-Projekte: `AC_Ads_Batch_Nov26` (Ads, eine Timeline je Ad und Fassung), YouTube 01 im eigenen Projekt (siehe dessen NOTIZEN.md).

## Was man über die Platten wissen muss

- `My Passport` ist eine WD-Platte mit Passwort. Nach Ruhezustand oder Kabelwackler ist sie gesperrt: unter `/Volumes` steht dann nur
  `WD Unlocker`. Abiel entsperrt selbst; das Einbinden kann einige Minuten dauern.
- Beide SSDs sind exFAT: keine Hardlinks; kleine Dateien belegen große Blöcke. HyperFrames hinterlässt dort nach Abbrüchen
  `.hyperframes/video-state-lock`: vor dem nächsten Lauf löschen.
- Die X10 PRO kann sich abmelden: dann zeigt Resolve „Media offline“, obwohl die Schnittstelle „Online“ meldet. RelinkClips, Projekt
  speichern, schließen, neu laden (`werkzeug/resolve/v30_neu_verknuepfen.py`).
- Die interne Platte ist knapp: große Dateien auf den SSDs lassen, intern nur Ergebnisse.

## Durchgespielte Beispiele

- Ad: `02. Ads/Batch Nov 26` (A03 v30 als Maßstab), davor Ad 01 (`02. Ads/Ad01 - Terminkalender`, HyperFrames).
- YouTube: `03. YouTube/01 - 26 Agenturen geholfen`, dazu `~/Agentur Consulting/YouTube`.
- Reels und Shorts aus YouTube 01: `~/Agentur Consulting/YouTube/01 - Reels`, `01 - Shorts`.
