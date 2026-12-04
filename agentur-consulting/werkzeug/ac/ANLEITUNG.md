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
| `ac pruefen` | Schrift auf dem Gesicht, Format, Stilbuch-Grenzwerte je Videoart, Ton (Lautheit, Musik gegen Stimme, Sprünge, Knackser, Phase) | nach jedem Export, vor der Abnahme | 95 s Ad: 17 s |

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
Export      ──► ac pruefen  (Gesicht frei? Ton? Stilbuch?)   ──► Fehler beheben, dann Abnahme-Seite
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
ac pruefen Export.mp4              # Bericht; Rückgabewert 1, wenn es Fehler gibt
ac pruefen Export.mp4 --art short  # Videoart selbst setzen (ad, short, youtube, ton), sonst erkennt ac sie
ac pruefen Export.mp4 --json       # alles als JSON: Bewertung, Ton-Messwerte (ton_mess), jede Schriftzeile mit Zeit und Ort
ac pruefen Export.mp4 --json --alles   # dazu die Rohdaten (Gesichter und Schrift je Bild, Lautheit alle 0,1 s)
ac pruefen Ton.wav                 # reine Tondatei: nur die Ton-Prüfungen
```

```
Prüfung: KI ist eine Ausrede Split v8.mp4 · 1080×1920 · 29.97 fps · 38.7 s · Art: Short (Ordner/Name; ändern mit --art)
✓ Keine Schrift über dem Gesicht
✓ Keine Schwarzbilder im Video
✓ Ton -13.6 LUFS, Spitze -1.5 dBTP
✗ Stimme der Endkarte -14.8 LUFS, davor -12.9 LUFS: -1.9 LU (Ziel ± 1.0 LU, ab 0:35.0) (SF-10)
· Ton gemessen (nicht gehört): Stimme -13.5 LUFS beim Sprechen, Pausen/Musik -40.2 LUFS (Abstand 26.7 dB; …), LRA 3.9 LU, Mono -0.0 dB, …
· Ausblendung: Schwarz am Ende 0:38.5–0:38.7 (0.2 s)
· Gesicht im Median 0.4 % aus der Mitte (SF-07 < 2 %)
· Hook-Titel bei 0,5 s: „faule Ausrede“
Ergebnis: 1 Fehler, 0 Hinweise
```

**Videoart.** Welche Regeln gelten, hängt an der Art. `ac` erkennt sie so: Querformat → YouTube; Ordner `02. Ads` oder
`Ads`, oder ein Name wie „A03 …“ → Ad; Ordner mit „Short“ oder „Reel“ → Short; sonst Hochformat bis 60 s → Short, länger → Ad.
Die erste Zeile sagt, was erkannt wurde und warum. Passt es nicht: `--art`.

**Fehler, Hinweise, Info.** Ein Fehler (✗) gibt es nur, wo das Stilbuch einen klaren Grenzwert nennt. Alles andere ist ein
Hinweis (!): ansehen oder anhören, dann entscheiden. Die Grenzen für Hinweise ohne Stilbuch-Wert sind an den abgenommenen
Videos geeicht (04.12.2026, siehe unten) und stehen oben in `pruefen.py` und `ton.py`.

| Zeichen | Was | Gilt für | Grenze (Quelle) |
|---|---|---|---|
| ✗ Fehler | Schrift über einem Gesicht in Sprechergröße, ab 2 Bildern (0,4 s) | alle | mehr als 4 % der Gesichtsfläche (GRA-02, CAP-03) |
| ✗ Fehler | Lautheit, Spitze | alle | −14 ± 1 LUFS, Spitze unter −1 dBTP (TON-03) |
| ✗ Fehler | Übersteuert: Abtastwerte am Vollausschlag | alle | ein einziger Wert reicht (TON-03) |
| ✗ Fehler | Schwarzbild mitten im Video | alle | ab 1 Bild (0,03 s) |
| ✗ Fehler | Format | Ad, Short | Ad 9:16 (AD-01), Short 1080×1920 (SF-06) |
| ✗ Fehler | Gesicht nicht mittig | Short | Median über 2 % der Breite aus der Mitte (SF-07); nur wenn Sprecher in ≥ 30 % der Bilder groß zu sehen ist |
| ✗ Fehler | Stimme der Endkarte anders laut als davor | Short | ± 1 LU (SF-10) |
| ! Hinweis | Schrift streift ein Gesicht nur 1 Bild lang | alle | meist Bewegung/Unschärfe – ansehen |
| ! Hinweis | Schrift ragt in Haare oder Kinn (Kopf-Sperrzone) | alle | mehr als 25 % der Gesichtsgröße tief (GRA-02) |
| ! Hinweis | Schrift oben | Ad, Short, YouTube | Ad: oberste 250 px (BLD-07); Short: oberste 110 px (SF-06); YouTube: kleine Zeilen im obersten Siebtel (YT-10) |
| ! Hinweis | Zeile breiter als 72 % des Bilds (Untertitel-Größe, wechselnd) | alle | CAP-01 |
| ! Hinweis | Gesicht verschwindet kurz und kommt an derselben Stelle wieder | alle | bis 1,5 s – verdeckt eine Grafik? |
| ! Hinweis | harter Schnitt am Sprecher, Lage und Größe fast gleich | alle | Jump-Cut? (SCH-09, SF-08) |
| ! Hinweis | Dauer; Sprecher erst spät im Bild | Ad | 30–95 s (AD-01); Sprecher nach höchstens 1 s (AD-02) |
| ! Hinweis | kein CTA in den letzten 10 s gelesen | Ad, Short | Ad „Mail“ (PRF-09), Short „Link“ (SF-10) |
| ! Hinweis | kein großer Titel bei 0,5 s | Short | SF-11 |
| ! Hinweis | Musik/Bett zu laut gegen die Stimme | alle | Short unter 18 dB, sonst unter 12 dB Abstand (TON-04, geeicht) |
| ! Hinweis | Lautstärkesprung | alle | Stimme 3 s gegen 3 s davor ab 6 dB; Gesamtpegel ab 8 dB |
| ! Hinweis | Stimme in einem 5-s-Abschnitt anders laut | alle | ab 4 dB vom Median der Stimme |
| ! Hinweis | Knackser (harter Schnitt im Ton) | alle | Impuls über 16,5 kHz, ≥ −50 dBFS und 25 dB über der Umgebung |
| ! Hinweis | Loch: Ton fällt hart ganz weg | alle | 20 ms – 1,5 s unter −60 dBFS, davor und danach Ton |
| ! Hinweis | Phase: in Mono deutlich leiser | alle | ab 6 dB Verlust oder Korrelation unter 0,2 |
| ! Hinweis | Kanäle ungleich laut; Gleichspannung | alle | über 3 dB; DC über 1 % |
| ! Hinweis | Stille | alle | ab 1,5 s unter −45 dB |
| · Info | Ton-Messwerte, Endkarte, Gesicht-Mitte, Hook-Titel, Ausblendung am Ende (bis 0,5 s Schwarz), Stellen ohne Gesicht, Zahl der harten Schnitte | | |

**Die Ton-Prüfung** (`ton.py`, Regel TON-02: Claude kann nicht hören, also wird gemessen und das gesagt). Alles läuft auf dem
Rechner mit ffmpeg, numpy und scipy, ohne Internet:

- **Lautheit** wie EBU R128: Gesamtlautheit, Spitze (True Peak) und Lautheitsumfang (LRA) von ffmpeg; dazu eigene Kurzzeit-Reihen
  (400 ms und 3 s, alle 0,1 s) mit demselben Filter. Für Instagram und YouTube passt −14 LUFS (TON-03).
- **Wann wird gesprochen?** Aus `ac worte`, wenn es für die Datei schon gemessen ist, sonst mit dem Sprachfilter (Silero-VAD), der
  bei faster-whisper dabei ist. Ist ein Kanal verpolt, hört der Filter nur den lauteren Kanal.
- **Musik gegen Stimme**: Lautheit beim Sprechen gegen den Median der Lautheit in sicheren Sprechpausen (Musik, Geräusche, Raum).
  Der Median, damit ein einzelnes Geräusch in einer Pause nicht alles verschiebt.
- **Sprünge**: Stimme je 3 s gegen die 3 s davor; Gesamtpegel 1,5 s danach gegen 1,5 s davor (Anfang und letzte 3 s ausgenommen).
- **Übersteuerung**: Abtastwerte am Vollausschlag. **Knackser**: kurze Impulse über 16,5 kHz. Die Stimme aus dem ElevenLabs-Isolator
  hat dort nichts, ein harter Schnitt im Ton schon. **Loch**: der Ton bricht hart unter −60 dBFS ab und kommt wieder;
  weich ausklingende Musik vor einem Schnitt zählt nicht.
- **Stereo**: Korrelation links/rechts, wie viel leiser die Stimme in Mono wird (Handy-Lautsprecher), Pegelunterschied der Kanäle.
- **Endkarte (Short)**: Stimme ab dem letzten Satz (Endkarte im Bild ohne Sprecher, sonst letzter kurzer Sprechblock) gegen die 15 s davor.

**So klingt ein abgenommenes Video in Zahlen** (Eichung 04.12.2026 an den abgenommenen Shorts Split v8 und v4 aus YouTube 01,
dazu die neun Ads v30 als Gegenprobe):

| | Abgenommene Shorts (9) | Ads v30 (9) |
|---|---|---|
| Gesamt | −13,5 bis −14,3 LUFS, Spitze −1,5 bis −2,0 dBTP | −13,7 bis −14,7 LUFS, Spitze −0,6 (A09) bis −2,0 dBTP |
| Stimme beim Sprechen | −13,4 bis −14,1 LUFS | −13,5 bis −14,4 LUFS |
| Musik/Pausen (Median) | −35,4 bis −40,2 LUFS | −28,0 bis −36,2 LUFS |
| Abstand Stimme–Bett | 21,6 bis 26,7 dB | 14,2 bis 22,7 dB |
| Lautheitsumfang (LRA) | 2,0 bis 4,0 LU | 1,9 bis 2,9 LU |
| größter Sprung Stimme (3 s) | 2,5 bis 4,4 dB | 2,4 bis 3,9 dB |
| Endkarte gegen davor | −0,8 bis +0,6 LU (KI ist eine Ausrede: −1,9) | – |
| Mono-Verlust, Korrelation | 0 dB, 0,986–1,0 | 0 dB, 0,986–0,989 |
| Knackser, Löcher | keine | keine |

**Das Ton-Experiment** (`tests/ton_experiment.py`): In den Ton eines abgenommenen Shorts werden absichtlich Fehler eingebaut,
dann läuft `ac pruefen` darüber. Jede Fehlerart muss gefunden werden, das unveränderte Original darf keine Ton-Meldung bekommen.

```bash
~/.venvs/ac/bin/python werkzeug/ac/tests/ton_experiment.py [VIDEO] [--ordner DIR]   # Rückgabewert 0 = alles gefunden
```

| Eingebaut | Gefunden als | Messwert (Short „200 Anrufe 2 Termine“) |
|---|---|---|
| nichts (Original) | – | Abstand Stimme–Bett 24,8 dB |
| Musikfläche, Bett etwa +10 dB | Musik zu laut | Abstand 13,8 dB (Grenze Short 18) |
| 6 s lang 8 dB leiser, hart | Lautstärkesprung, Stimme ungleich | |
| +9 dB, hart abgeschnitten | übersteuert, Lautheit, Spitze | −5,8 LUFS |
| rechter Kanal verpolt | Phase | in Mono −32,4 dB |
| rechter Kanal stumm | Kanäle ungleich, Lautheit | |
| 5 harte Schnitte im Ton | Knackser | alle 5 Stellen |
| 3 × 80 ms Stille | Loch | alle 3 Stellen |
| Endkarte 4 dB leiser | Stimme der Endkarte (Fehler) | |
| alles 6 dB leiser | Lautheit (Fehler) | −20,0 LUFS |

Ergebnis: 10 von 10 gefunden, das Original sauber; dasselbe mit dem Short „Branding macht dich nicht 7-stellig“. Die Testdateien
sind nur Ton (AAC 320 kbit/s wie die Exporte) und landen in einem eigenen Ordner mit eigenem Zwischenspeicher.

**Das Bild-Experiment.** In ein abgenommenes Short (0 Fehler) wurden absichtlich zwei Fehler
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
  Lautheit (EBU R128 mit True Peak), Stille, Schwarzbilder und harte Schnitte (`scdet`), und `ton.py` rechnet die Ton-Prüfung.
  Gespeichert werden die Rohdaten; bewertet wird bei jedem Aufruf neu, deshalb kostet `--art` keine neue Messung.
  Die Prüf-Datei trägt eine Versionsnummer im Inhalt und im Namen (jetzt `pruefung-2.json`): Ältere Messungen werden beim nächsten
  Aufruf von selbst neu gemessen, und eine ältere `ac`-Fassung, die noch `pruefung.json` liest, stolpert nicht über das neue Format.

**Worte** erkennt faster-whisper (Modell `medium`, Deutsch). Es läuft auf dem Grafikchip des Mac (MPS), etwa 4,5-mal so schnell wie
auf der CPU. Geht das nicht, läuft es auf der CPU. Ein Sprachfilter (VAD) überspringt lange Stille, damit Whisper dort nichts
erfindet. Whisper zerlegt Bindestrich-Wörter, `ac` setzt sie wieder zusammen. Die Lesezeilen werden aus den Wortzeiten gebildet:
eine neue Zeile nach einem Satzende, nach einer Pause ab 0,45 s oder nach 14 Worten.

**Der Zwischenspeicher** liegt auf der X10 (`/Volumes/X10 PRO/Agentur Consulting/.ac-speicher`), wenn sie angesteckt ist, sonst unter
`~/Library/Caches/agentur-consulting/ac`. Mit der Umgebungsvariable `AC_SPEICHER` lässt sich ein anderer Ort festlegen; auf Dauer
über die Einstellungen `ac_speicher_platte` und `ac_speicher` (`werkzeug/einstellungen.py`). Je Datei gibt
es einen Ordner `<Name>-<Fingerabdruck>`. Der Fingerabdruck hängt nur am Inhalt (Größe und je 1 MB vom Anfang, aus der Mitte und vom
Ende), deshalb findet `ac` eine Messung auch nach Umbenennen oder Verschieben wieder. Ändert sich die Datei (neuer Export), gibt es
einen neuen Fingerabdruck und eine neue Messung.

| Datei im Speicherordner | Inhalt |
|---|---|
| `info.json` | Pfade, unter denen die Datei gesehen wurde |
| `gesicht.json` | Spur alle 0,1 s und Abschnitte |
| `worte-<modell>-<sprache>.json` | Worte und Whisper-Sätze |
| `pruefung-2.json` | Rohdaten (Gesichter und Schrift je Bild, Ton-Messwerte, Lautheit alle 0,1 s) und die letzte Bewertung (`pruefung.json` = Format bis 0.8.0) |
| `bogen_*.jpg` | Kontaktbögen |

**Koordinaten** in den JSON-Dateien gehen von 0 bis 1, mit dem Ursprung oben links, bezogen auf das Bild, wie es abgespielt wird
(Drehung von Handy-Clips schon eingerechnet). Ein Rahmen ist `[x, y, Breite, Höhe]`. Die Textausgabe rechnet in Pixel des Clips um.

---

## Einrichten auf einem anderen Mac

Am einfachsten mit dem Skill `einrichten` („richte das Plugin ein“): er prüft alles Folgende und sagt, was fehlt
(`python3 werkzeug/einrichten/einrichten.py pruefen`). Von Hand:

Voraussetzungen: macOS mit Swift (`xcode-select --install`), ffmpeg (`brew install ffmpeg`), Python 3 mit `numpy`, `pillow` und
`faster-whisper`.

```bash
python3 -m venv ~/.venvs/ac && ~/.venvs/ac/bin/pip install numpy pillow faster-whisper
```

`ac` sucht Python in dieser Reihenfolge: Umgebungsvariable `AC_PYTHON`, Einstellung `python` in
`~/.config/agentur-consulting/einstellungen.json`, `~/.venvs/ac/bin/python`, `python3`. Beim ersten
`ac worte` lädt faster-whisper das Modell einmal herunter (medium etwa 1,5 GB, liegt danach in `~/.cache/huggingface`).

## Einstellen

| Was | Wo |
|---|---|
| Fachwörter für die Spracherkennung | `fachworte.txt` |
| Rand der Kopf-Sperrzone, Messabstand, Lückenbrücke | oben in `gesicht.py` (`KOPF_RAND`, `SCHRITT`, `LUECKE_MAX`) |
| Grenzwerte der Prüfung (obere Sperrzone, Sprechergröße, Kopf-Tiefe, Zeilenbreite, Ad-Dauer) | oben in `pruefen.py` |
| Grenzwerte der Ton-Prüfung (LUFS, Spitze, Musik-Abstand je Art, Sprünge, Knackser) | oben in `ton.py` |
| Speicherort | Umgebungsvariable `AC_SPEICHER` |

Nach einer Änderung, die die Messung betrifft, mit `--neu` neu messen.

## Grenzen

- Nur macOS: Vision gibt es nur dort. `ac worte` läuft auch anderswo.
- `ac pruefen` erkennt **Schrift** auf dem Gesicht sicher. Eine **Grafik ohne Schrift** auf dem Gesicht zeigt sich nur indirekt: Das
  Gesicht verschwindet kurz, das gibt einen Hinweis. Grafik, die das Gesicht nur teilweise bedeckt, bleibt unbemerkt.
- Die Schrifterkennung liest kursive oder sehr kleine Grafiktexte manchmal falsch („Must-have“ als Zeichensalat). Für die Frage
  „liegt da Schrift?“ reicht das; für Rechtschreibung zählt das Transkript.
- Die obere Sperrzone hängt an der Videoart: Ad 250 px (BLD-07), Short 110 px, weil im Split die Grafik oben steht (SF-06).
- Ton wird **gemessen, nicht gehört** (TON-02). Ob die Musik gefällt, ob die Stimme hallt (TON-01), ob ein Geräusch zweimal
  hintereinander kommt (TON-05), sagt die Messung nicht. Knackser findet sie nur, weil die Isolator-Stimme über 16,5 kHz leer ist;
  hat ein Ton dort Inhalt (z. B. Musik mit Becken), steht in der Ton-Zeile „Knackser nicht prüfbar“.
- Die Schrifterkennung liest Belege (Screenshots, Präsentationen) mit. Hinweise „Zeile breiter als 72 %“ oder „Schrift oben“ sind
  bei Ads oft Beleg-Text und kein Untertitel: ansehen.
- Bewegung, Kurven, Takt (SCH-02, SCH-07), Farbe und Geschmack prüft `ac pruefen` nicht.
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
├─ pruefen.py      ac pruefen (Bild, Stilbuch-Grenzwerte, Bewertung)
├─ ton.py          Ton-Messung für ac pruefen
├─ tests/          ton_experiment.py: eingebaute Tonfehler müssen gefunden werden
├─ bilder/         Bilder dieser Seite (Gesichter verpixelt)
└─ ANLEITUNG.md    diese Seite
```
