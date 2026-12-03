# Messwerkzeuge `ac`

Vier kleine Programme, die einmal gebaut wurden und bei jedem Video mitlaufen. Sie **messen nur**: wo das Gesicht ist, was
wann gesagt wird, wie das Video aussieht, ob der Export sauber ist. **Entschieden wird beim Schneiden**, von der KI und von
Abiel: wohin ein Text kommt, wo geschnitten wird, welche Pause raus muss. Das ist Stilbuch-Regel ARB-13.

Warum das Zeit und Tokens spart: Ohne diese Programme muss Claude sich für jede Frage („wo ist der Kopf bei 0:12?“) Standbilder
ansehen. Ein Bild kostet so viel wie eine Seite Text und muss jedes Mal neu angeschaut werden. Mit `ac` wird jeder Clip
**einmal** gemessen, das Ergebnis liegt im Zwischenspeicher, und jede weitere Frage kostet eine Textzeile.

| Befehl | Misst | Wann | Dauer (M3 Pro) |
|---|---|---|---|
| `ac gesicht` | Gesicht, Augen, Kopf-Sperrzone, alle 0,1 s | bevor Text oder Grafik über eine A-Roll kommt; beim Ausschnitt 16:9 → 9:16 | 102 s 4K: 22 s · 80 s 6K: 46 s |
| `ac worte` | Transkript mit Zeit für jedes Wort, Pausen | zu Beginn jedes Schnitts mit Sprache | 102 s Ton: 18 s |
| `ac bogen` | ein Bild mit 12 Standbildern und Zeitstempel | wenn doch hingeschaut werden muss | 4 s |
| `ac pruefen` | Schrift auf dem Gesicht, Lautheit, Schwarzbilder, Stille | nach jedem Export, vor der Abnahme | 65 s Ad: 6 s |

Ein zweiter Aufruf für denselben Clip kommt aus dem Speicher und dauert unter einer Zehntelsekunde.

![Gesichtsmessung an einer echten A-Roll: Gesicht grün, Kopf-Sperrzone rot, Augenlinie gelb](bilder/gesicht.jpg)

*So misst `ac gesicht` eine hochkant gedrehte 4K-A-Roll (102 s, 22 s Rechenzeit). Gezeichnet mit `ac bogen --gesicht`. Für diese
öffentliche Anleitung ist das Gesicht verpixelt; die Messung selbst sieht das unverpixelte Bild.*

---

## Wann sie benutzt werden

Niemand muss sie von Hand aufrufen. Die Skills benutzen sie von selbst:

```
Rohmaterial ──► ac worte    (was wird wann gesagt?)          ──► Claude plant den Schnitt
            └─► ac gesicht  (wo ist Platz für Text/Grafik?)  ──► Claude setzt Text, Grafik, Ausschnitt
Export      ──► ac pruefen  (Gesicht frei? Ton? Schwarz?)    ──► Fehler beheben, dann Abnahme-Seite
Unsicher?   ──► ac bogen    (ein Bild statt zwanzig)
```

- **ad, shortform, longform**: `ac worte` und `ac gesicht` für jede A-Roll, bevor Untertitel, Titel oder Grafik gesetzt werden.
- **abnahme**: `ac pruefen` auf jeden Export, bevor er auf die Abnahme-Seite kommt. Fehler werden erst behoben, die Hinweise gehen
  in die ehrliche Prüf-Liste.

---

## Einzeln benutzen

Der Befehl liegt im Plugin unter `werkzeug/ac/ac`. Am bequemsten als Kurzname:

```bash
alias ac="$HOME/Agentur Consulting/Plugin/agentur-consulting/werkzeug/ac/ac"
```

Zeiten gehen als Sekunden (`83.5`) oder Minuten:Sekunden (`1:23.5`).

### `ac gesicht` – wo ist das Gesicht?

```bash
ac gesicht A-Roll.mov                  # Übersicht: Sperrzone je Abschnitt
ac gesicht A-Roll.mov --bei 0:12.5     # ein Zeitpunkt
ac gesicht A-Roll.mov --von 3 --bis 7  # ein Zeitraum (z. B. die Dauer eines Titels)
ac gesicht A-Roll.mov --json           # alle Messwerte
```

Beispiel (hochkant gedrehte 4K-A-Roll):

```
AZR_1300.MOV · 2160×3840 · 102.2 s · Gesicht in 100 % der Zeit
Sperrzone Kopf (px), Augenlinie, freie Ränder (px):
  ganzer Clip   x 521–1562, y 838–1966 · Augen y 1357 · frei oben 838, unten 1874, links 521, rechts 598
  0:00.0–0:12.4  x 595–1425, y 909–1966 · Augen y 1369 · frei oben 909, unten 1874, links 595, rechts 735
  0:12.4–0:18.4  x 768–1562, y 838–1743 · Augen y 1286 · frei oben 838, unten 2097, links 768, rechts 598
  …
```

- **Gesicht**: der Rahmen, den Apple Vision findet (Stirn bis Kinn).
- **Kopf / Sperrzone**: Gesicht plus Haare (oben +55 %), Kinn (unten +22 %) und Seiten (+18 %). Diese Fläche nie mit Schrift oder Grafik verdecken.
- **Augenlinie**: Höhe der Pupillen, für Zooms um die Augen und die Drittelregel.
- **Frei**: wie viel Platz oben, unten, links und rechts der Sperrzone bleibt, in Pixeln des Clips.
- **Abschnitte**: Zeiträume, in denen der Kopf ungefähr am selben Fleck bleibt. Grenzen sind Schnitte, Sprünge und Stellen ohne Gesicht.

Alle Werte beziehen sich auf den **Rohclip**. Wird der Clip in der Timeline vergrößert oder verschoben, rechnet Claude die Werte um.

### `ac worte` – was wird wann gesagt?

```bash
ac worte A-Roll.mov                    # Transkript in Lesezeilen mit Zeiten
ac worte A-Roll.mov --pausen 0.6       # alle Pausen ab 0,6 s
ac worte A-Roll.mov --suche "kommentiere"
ac worte A-Roll.mov --von 1:00 --bis 1:30
ac worte A-Roll.mov --modell small     # schneller, ungenauer (Standard: medium)
ac worte A-Roll.mov --json             # jedes Wort mit von, bis, Sicherheit
```

```
AZR_1300.MOV · 102.2 s · 280 Worte · Modell medium · 13 unsichere Worte (p < 0,5)
[0:26.3–0:32.0] Das ist aber lösbar durch ein Cold-Mail-System, was die statt Abmahnungen, Absagen, wirklich positive
[0:32.0–0:33.7] Replies und Inbound-Termine bringt.
[0:33.7–0:35.2] Wie ist das Ganze umgesetzt?
```

- Läuft **lokal** (faster-whisper), kostet kein Guthaben, und nichts verlässt den Rechner.
- **Fachwörter** stehen in `werkzeug/ac/fachworte.txt` und helfen bei der Schreibweise („Inbound-Termine“ statt „Inbauen Termine“).
  Neue Begriffe einfach als Zeile ergänzen, danach mit `--neu` neu messen.
- `p` ist die Sicherheit je Wort. Worte unter 0,5 sind beim Hinhören zu prüfen (Eigennamen, Zahlen).

### `ac bogen` – ein Bild statt zwanzig

```bash
ac bogen Video.mp4                         # 12 Standbilder gleichmäßig verteilt
ac bogen Video.mp4 --anzahl 18 --von 20 --bis 40
ac bogen Video.mp4 --zeiten 3,12.5,1:04    # feste Zeitpunkte
ac bogen Video.mp4 --gesicht               # Gesicht (grün), Augen (gelb), Sperrzone (rot) einzeichnen
ac bogen Video.mp4 --aus ~/Desktop/bogen.jpg
```

Das Bild ist 1500 px breit, mit 4 Spalten bei Querformat und 6 bei Hochformat. Ohne `--aus` liegt es im Speicherordner des Videos,
der Pfad wird ausgegeben. Mit `--gesicht` lässt sich die Messung von `ac gesicht` auf einen Blick prüfen.

### `ac pruefen` – ist der Export sauber?

```bash
ac pruefen Export.mp4          # Bericht; Rückgabewert 1, wenn es Fehler gibt
ac pruefen Export.mp4 --json   # alles, auch jede erkannte Schriftzeile mit Zeit und Ort
```

```
Prüfung: Ad01_Terminkalender_A_v6.mp4 · 1080×1920 · 30.0 fps · 64.8 s
✓ Keine Schrift über dem Gesicht
✓ Ton -13.9 LUFS, Spitze -1.5 dBTP
✓ Keine Schwarzbilder im Video
! Schrift in den obersten 250 px 0:26.6–0:31.0: „Vier Bausteine, die aus einer kalten Mail einen“ (BLD-07; Shorts-Titel erlaubt)
· Ohne Gesicht: 0:00.0–0:01.8, 0:38.4–0:42.6
Ergebnis: 0 Fehler, 1 Hinweise
```

| Zeichen | Bedeutung | Was geprüft wird |
|---|---|---|
| ✗ Fehler | vor der Abnahme beheben | Schrift bedeckt ein Gesicht in Sprechergröße · Lautheit außerhalb −14 ± 1 LUFS · Spitze über −1 dBTP · Schwarzbild mitten im Video |
| ! Hinweis | ansehen und dann entscheiden | Schrift berührt Haare oder Kinn · Gesicht verschwindet bis 1,5 s und kommt an derselben Stelle wieder (verdeckt eine Grafik?) · Untertitel-große Schrift in den obersten 250 px (BLD-07) · Stille ab 1,5 s · Schwarz am Ende |
| · Info | zur Orientierung | Stellen ohne Gesicht (B-Roll, Vollbild-Grafik, Endkarte) |

Die Grenzwerte stammen aus dem Stilbuch (ton.md, bild-und-kamera.md) und stehen oben in `pruefen.py`.

**Das Experiment, mit dem die Prüfung getestet wurde.** In ein abgenommenes Short (0 Fehler) wurden absichtlich zwei Fehler
eingebaut: einmal eine Schriftzeile quer über das Gesicht (Sekunde 2 bis 4), einmal eine blaue Fläche ohne Text auf das Gesicht
(Sekunde 2 bis 3). `ac pruefen` fand beide an genau der richtigen Stelle: die Schrift als Fehler (Rückgabewert 1), die Fläche als
Hinweis, weil das Gesicht kurz verschwindet und danach an derselben Stelle wieder auftaucht. Die Untertitel (unten) zählen nicht,
weil sie neben dem Gesicht liegen.

![Experiment: ohne Fehler, Schrift auf dem Gesicht, Fläche auf dem Gesicht](bilder/pruefen-experiment.jpg)

### `ac speicher`

```bash
ac speicher               # Wurzel des Zwischenspeichers
ac speicher Video.mp4     # Ordner mit den Messungen dieser Datei
```

---

## Wie es funktioniert

**Gesicht und Schrift** misst Apple Vision, die Bilderkennung von macOS. Sie läuft auf dem Rechner und braucht weder KI-Tokens noch
Internet. ffmpeg dekodiert das Video (mit dem Hardware-Dekoder des Mac) und gibt verkleinerte Einzelbilder (lange Seite 960 px) direkt
an ein kleines Swift-Programm (`vision.swift`) weiter. Auf der Platte landen dabei keine Zwischenbilder. Das Programm wird beim
ersten Aufruf übersetzt und nach jeder Änderung an `vision.swift` neu gebaut (`~/Library/Caches/agentur-consulting/ac/bin`).

- `ac gesicht` nimmt 10 Bilder je Sekunde und hebt dafür den Kontrast an (`normalize`), damit flache Log-Aufnahmen sicher erkannt
  werden. Je Bild zählt das größte Gesicht; sind zwei fast gleich groß, das nächste zum vorigen. So springt die Spur nicht zu einer
  Person im Hintergrund. Lücken bis 0,5 s werden überbrückt und als `geschaetzt` markiert. Über 0,3 s wird geglättet, aber nie über
  einen Schnitt hinweg.
- `ac pruefen` nimmt 5 Bilder je Sekunde, sucht Gesichter **und** Schriftzeilen und vergleicht ihre Flächen. Parallel misst ffmpeg die
  Lautheit (EBU R128 mit True Peak), Stille und Schwarzbilder.

**Worte** erkennt faster-whisper (Modell `medium`, Deutsch). Es läuft auf dem Grafikchip des Mac (MPS), etwa 4,5-mal so schnell wie
auf der CPU. Geht das nicht, läuft es auf der CPU. Ein Sprachfilter (VAD) überspringt lange Stille, damit Whisper dort nichts
erfindet. Whisper zerlegt Bindestrich-Wörter, `ac` setzt sie wieder zusammen. Die Lesezeilen werden aus den Wortzeiten gebildet:
eine neue Zeile nach einem Satzende, nach einer Pause ab 0,45 s oder nach 14 Worten.

**Der Zwischenspeicher** liegt auf der X10 (`/Volumes/X10 PRO/Agentur Consulting/.ac-speicher`), wenn sie angesteckt ist, sonst unter
`~/Library/Caches/agentur-consulting/ac`. Mit der Umgebungsvariable `AC_SPEICHER` lässt sich ein anderer Ort festlegen. Je Datei gibt
es einen Ordner `<Name>-<Fingerabdruck>`. Der Fingerabdruck hängt nur am Inhalt (Größe und je 1 MB vom Anfang, aus der Mitte und vom
Ende), deshalb findet `ac` eine Messung auch nach Umbenennen oder Verschieben wieder. Ändert sich die Datei (neuer Export), gibt es
einen neuen Fingerabdruck und eine neue Messung.

| Datei im Speicherordner | Inhalt |
|---|---|
| `info.json` | Pfade, unter denen die Datei gesehen wurde |
| `gesicht.json` | Spur alle 0,1 s und Abschnitte |
| `worte-<modell>-<sprache>.json` | Worte und Whisper-Sätze |
| `pruefung.json` | Bericht und alle erkannten Schriftzeilen |
| `bogen_*.jpg` | Kontaktbögen |

**Koordinaten** in den JSON-Dateien gehen von 0 bis 1, mit dem Ursprung oben links, bezogen auf das Bild, wie es abgespielt wird
(Drehung von Handy-Clips schon eingerechnet). Ein Rahmen ist `[x, y, Breite, Höhe]`. Die Textausgabe rechnet in Pixel des Clips um.

---

## Einrichten auf einem anderen Mac

Voraussetzungen: macOS mit Swift (`xcode-select --install`), ffmpeg (`brew install ffmpeg`), Python 3 mit `numpy`, `pillow` und
`faster-whisper`.

```bash
python3 -m venv ~/.venvs/ac && ~/.venvs/ac/bin/pip install numpy pillow faster-whisper
```

`ac` sucht Python in dieser Reihenfolge: Umgebungsvariable `AC_PYTHON`, `~/.venvs/ac/bin/python`, `python3`. Beim ersten
`ac worte` lädt faster-whisper das Modell einmal herunter (medium etwa 1,5 GB, liegt danach in `~/.cache/huggingface`).

## Einstellen

| Was | Wo |
|---|---|
| Fachwörter für die Spracherkennung | `fachworte.txt` |
| Rand der Kopf-Sperrzone, Messabstand, Lückenbrücke | oben in `gesicht.py` (`KOPF_RAND`, `SCHRITT`, `LUECKE_MAX`) |
| Grenzwerte der Prüfung (LUFS, Spitze, obere Sperrzone, Sprechergröße) | oben in `pruefen.py` |
| Speicherort | Umgebungsvariable `AC_SPEICHER` |

Nach einer Änderung, die die Messung betrifft, mit `--neu` neu messen.

## Grenzen

- Nur macOS: Vision gibt es nur dort. `ac worte` läuft auch anderswo.
- `ac pruefen` erkennt **Schrift** auf dem Gesicht sicher. Eine **Grafik ohne Schrift** auf dem Gesicht zeigt sich nur indirekt: Das
  Gesicht verschwindet kurz, das gibt einen Hinweis. Grafik, die das Gesicht nur teilweise bedeckt, bleibt unbemerkt.
- Die Schrifterkennung liest kursive oder sehr kleine Grafiktexte manchmal falsch („Must-have“ als Zeichensalat). Für die Frage
  „liegt da Schrift?“ reicht das; für Rechtschreibung zählt das Transkript.
- Die Hinweise zur oberen Sperrzone gelten für Feed-Videos. Shorts-Titel dürfen dort stehen (SF-10).
- Die Sperrzone ist eine Schätzung aus dem Gesichtsrahmen. Bei sehr voluminösen Haaren oder Mützen mit `ac bogen --gesicht` nachsehen.

## Dateien

```
werkzeug/ac/
├─ ac              Starter (sucht Python)
├─ ac.py           Befehle
├─ grund.py        Zwischenspeicher, Fingerabdruck, ffprobe, Vision-Aufruf
├─ vision.swift    Apple Vision: Gesichter, Pupillen, Schrift
├─ gesicht.py      ac gesicht
├─ worte.py        ac worte
├─ fachworte.txt   Fachwörter für ac worte
├─ bogen.py        ac bogen
├─ pruefen.py      ac pruefen
├─ bilder/         Bilder dieser Seite (Gesichter verpixelt)
└─ ANLEITUNG.md    diese Seite
```
