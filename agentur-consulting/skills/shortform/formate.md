# Bauarten für Shortform

Welche davon gebaut werden, sagt das Stilbuch. Hier steht nur, wie jede gebaut wird und mit welchen Werten.
Alle Werte gemessen an YouTube 01 (Quelle 3840x2160, 29,97 fps, Sprecher füllt das Bild). Ziel immer 1080x1920, 30000/1001 fps,
H.264 yuv420p, bt709, AAC, `-movflags +faststart`, Ton −14 LUFS, Spitze unter −1 dBFS.

## Gemeinsame Grundlage

**Ausschnitt.** 4K-Bild auf 3414x1920 verkleinern, daraus 1080 px Breite schneiden. Die Mitte folgt der Gesichtsspur
(`spur()` in `reels_bau.py`): Lücken interpolieren, Median über 9 Werte, in ruhigen Phasen (Sprecher in der Mitte oder rechts)
ein fester Wert, dann geglättet. In B-Rolls ein fester Ausschnitt (Median der Gesichter oder Bildmitte).

**Zoom.** Stücke im Wechsel 1,0 und 1,1, dazu ein sehr langsamer Push von 3 % über jedes Stück (Fassung 1: 3,5 %). Ankerhöhe
37 % der Bildhöhe, damit die Augen beim Zoomen nicht wandern. In B-Rolls kein Zoom.

**Schnittgrenzen** (`grenzen()`): 0,08 s vor dem ersten Wort (höchstens bis zur Mitte der Pause davor), 0,14 s nach dem letzten Wort,
beim letzten Stück 0,38 s; nie näher als 0,03 s an das nächste Wort. Tonblenden 12 ms ein, 20 ms aus. `freeze` hält das letzte Bild,
wenn der Satz vor dem Bild endet.

**Ton.** Stimme aus der geschnittenen Stimme des Longform-Videos (`stimme.wav`, enthallt), an denselben Grenzen geschnitten;
darunter das Musikbett des Videos, −2 dB, 0,3 s ein- und 0,6 s ausgeblendet; dann `loudnorm=I=-14:TP=-1.5:LRA=11`.
Bei Fassung 2 (am Stück) bleibt der Ton aus dem Render.

**Captions** (Reel-Bauart, `male_caption()`): einzeilig, Wort für Wort weiß (jedes Wort steigt in 0,16 s um 14 px), Inter Tight 600
in 74 px, schrumpft bis die Zeile höchstens 900 px breit ist. Ein Block hat höchstens 20 Zeichen oder 4 Wörter; eine Pause über 0,9 s,
ein Satzzeichen oder ein Stückwechsel beginnt einen neuen Block. Grundlinie y 1118, sobald im Block eine B-Roll im Bild ist y 1500
(sonst liegt die Zeile auf Gesichtern). Weicher Schatten: Schrift schwarz, 9 px weichgezeichnet, doppelt aufgelegt; kein Balken.

## Standard seit 03.12. nachts: Split-Bauart (SF-06, SF-07, SF-10, SF-11, SF-12)

Die Bauart für jedes Reel aus einem YouTube-Video. Abgenommenes Muster: YouTube 01, `~/Agentur Consulting/YouTube/02 - Shorts/Fertig Split`
(Split v8). Werkzeug: `werkzeug/shortform/split/` (siehe SKILL.md, Werkzeug).

**Quellen (drei, alle in Videosekunden des Longforms):**
- Sprecher: 4K ohne Grafikspuren, mit Abiels Grade. Künftig eine Timeline-Kopie ohne Grafikspuren aus Resolve (SF-12). Bei YT02 war das
  ungeschnittene Kamera-Material über den Ton gesucht (`roh_teile.json`) und eine eigene Render-Timeline mit Abiels Grade.
- Grafik-Alpha: die Grafikspur allein als ProRes 4444 mit Alpha (YT01: `Export/Resolve/Grafik v7 (Alpha).mov`).
- Export mit Grafik (YT01: `Export/Export_03.mov`) für die Farben im oberen Feld.

**Wann Split.** Alpha > 235 (deckende Schrift/Bilder) im linken Bilddrittel, nichts rechts vom Kopf (Schrift links und rechts vom Kopf
= „Schrift am Sprecher“, bleibt Vollbild). Lücken < 2,0 s bleiben Split, Grafiken < 1,5 s nicht. 0–2,8 s immer Split mit Hook-Titel.

**Maße (1080x1920):**
- Oberes Feld 0–880 (`NAHT`), Grafik ab y 110 (`OBEN`), Naht 48 px weich.
- Sprecher im Split: Gesicht 250 px breit, Mitte bei y 1200.
- Sprecher im Vollbild: Gesicht 400 px breit (mindestens volle Bildhöhe), Mitte bei 41 % der Höhe.
- Größe und Höhe fest je Einstellung, waagrecht Median 0,9 s, dann Gauß 0,5 s (nie Bild für Bild).

**Oberes Feld.** Export · α + Grund (7,7,9) · (1 − α), so erscheint dort nie Sprecher oder der Raum. Je Grafik eine eigene Box
(deckende Pixel + 36 px Rand), Skalierung bis 1,7×, Box mittig im Feld. Wechsel der Box nur, wo das Feld kurz leer ist.
Halten: je Grafik das letzte ruhig stehende Bild mit ≥ 90 % der deckenden Pixel. Danach gehalten bis zur nächsten Grafik
(10 Bilder Überblendung) oder bis zum Wechsel ins Vollbild. Grafik-Stücke unter 15 Bildern = vorige gehalten.

**Wechsel Split ↔ Vollbild.** 20 Bilder S-Kurve (kubisch), 8 Zwischenlagen gemittelt (Bewegungsunschärfe); das Feld rutscht von oben.

**Hook (SF-11).** Titel aus des Sprechers Gedanken, SF Pro Semibold + Schlüsselwort New York kursiv, 1,25 × (78/96 px). Mitte des oberen Felds,
mit Blur in 0,5 s ein, 0,4 s aus bis 2,8 s. Danach blendet die erste Grafik in 10 Bildern ein.

**Untertitel.**
- Einzeilig, SF Pro Semibold 54 px, Zeile grau (150), gesprochenes Wort hell (245), höchstens 72 % Breite.
- Lage: im Split auf der Naht (y 880), im Vollbild bei y 1330, im Wechsel mitlaufend.
- Zeilen: Satzteile (Satzzeichen, Pausen > 0,6 s, Stücknähte) gleichmäßig bis ~28 Zeichen (DP). Nie auf Artikel/Präposition/Konjunktion
  enden, Wortpaare zusammen („Cold Mail“). Einzelwort mit Komma hängt am nächsten Satzteil.
- Text aus dem Transkript mit Korrekturliste (`FIX`).

**Endkarte (SF-10).** Letztes Bild weich und auf 22 % dunkel. „Kommentiere ‚Link‘“ (1,2×) und klein „und du bekommst das ganze Video“,
Text sofort da. des Sprechers ElevenLabs-Stimme „Kommentier ‚Link‘ – und du bekommst das ganze Video.“ setzt 0,1 s nach Kartenbeginn ein
(„Link“ bei 0,66 s), Pegel wie seine Stimme davor. Karte = Stimme + 1,1 s (mind. 3 s), am Ende 9 Bilder in Schwarz.

**Ton.** Stimme des Longforms an den Wortgrenzen (12/20 ms Blenden), Musikbett −2 dB bis zum Kartenende (1,2 s aus), Stimme der Karte,
`loudnorm=I=-14:TP=-1.5:LRA=11`. Nähte im Bild 6 Bilder Blende (SF-08).

**Ausnahme Intro-Short** (Hook + Vorstellung als Trailer fürs ganze Video): bleibt in der 16:9-Bauart unten.

## 16:9 mit Grafik, Titel und CTA (03.12. abends; nur noch für das Intro-Short)


Werkzeug `03. YouTube/02 …/Arbeitsdateien/shorts169_bau.py` (nutzt Schnitt und Ton aus `shorts02_bau.py`).

- **Quelle:** der fertige Export des Longforms mit Grafik (YouTube 01: `Export/Export_03.mov`, 1920x1080, Zeiten = Videosekunden). Kein LUT nötig.
- **Vordergrund** 1080x608 bei y 656, ganzes Bild, kein Zoom, kein Push, nichts verschoben (SF-09).
- **Hintergrund:** dasselbe Bild 1,6× größer als „Höhe füllt 1920“, um die Bildmitte, `sigma 140`, Helligkeit 0,5.
- **Text (SF-10):** Titel oben, Block unten bündig ~60 px über dem Video; CTA unten ~60 px unter dem Video, über der verdeckten Zone. SF Pro (`/System/Library/Fonts/SFNS.ttf`, Achse wght), Schlüsselwort New York kursiv (`NewYorkItalic.ttf`). Breiten mit PIL messen.
- Nähte (SF-08): Bildblende 6 Bilder, Ton hart an der Wortgrenze. Stimme + Musikbett −2 dB, −14 LUFS.

## Reel minimal (Stand 30.11., `reels_bau.py`)

Eine Fassung je Stelle, hochladebereit: Hook vorn, gestrafft, Ausschnitt folgt Sprecher, Zoom und Push wie oben, Captions wie oben,
keine Karten, keine Titelzeile, Stimme + Musikbett. Sieben Reels aus YouTube 01 sind so gebaut (29 bis 49 s).
Aufruf: `python reels_bau.py [name …]` (ohne Namen alle, deren Rohdatei da ist). Schreibt `arbeit/<name>.json` mit Stücken und Captions.

## Die drei Fassungen je Idee (Stand 25.11., ersetzt durch SF-06 am 03.12., nur noch Nachschlag: `shorts_bau.py`, `shorts_v1.py`)

### Fassung 1: geschnitten, Worte hinter dem Kopf

1. `python shorts_bau.py <name> V1` schreibt `roh/<name>_v1_basis.mp4` (Schnitt wie die Reel-Bauart, ohne Grafik, Push 3,5 %)
   und `<name>_v1.json` (Wörter mit Zeit in der Fassung und in der Quelle).
2. Maske: `npx hyperframes@0.9.13 remove-background <name>_v1_basis.mp4 -o <name>_v1_fg.webm --quality fast`.
3. `python shorts_v1.py <name>`: je Moment ein großes Wort hinter dem Kopf (Liste `WORTE`: Quellzeit, Dauer, Text, kursiv ja/nein).
   Grundlinie = Oberkante des Kopfs aus der Maske + 52 px, begrenzt auf y 330 bis 520, damit der Kopf nur den unteren Rand verdeckt.
   Kleine Captions 54 px bei y 1196, Wörter hellen beim Sprechen auf. `--bild t1,t2` rechnet nur Standbilder zur Kontrolle.
4. Prüfen: Wort an jeder Stelle lesbar? Das Stilbuch hat Regeln dazu, ob Schrift vom Kopf verdeckt werden darf: vorher lesen.

### Fassung 2: gecroppt, eine Textzeile

`python shorts_bau.py <name> V2`: die Stelle am Stück, Ton aus dem Render, Ausschnitt folgt Sprecher, kein Zoom-Wechsel.
Eine Textzeile (`TITEL2`, höchstens zwei Zeilen) in Inter Tight 60 px, weiß, Mitte bei y 1240 und 1316, weicher Schatten.
Keine Captions.

### Fassung 3: 16:9 auf Schwarz

Nur ffmpeg aus der Rohdatei, sonst nichts:

```
ffmpeg -i roh_<name>.mov -vf "scale=1080:608:flags=lanczos,pad=1080:1920:0:656:black,format=yuv420p" \
  -af "loudnorm=I=-14:TP=-1.5:LRA=11" -c:v libx264 -crf 16 -c:a aac -b:a 256k -movflags +faststart <name>_3.mp4
```

## Abgelehnt (nicht mehr bauen)

Fassung „A“ vom 25.11. (`shorts_bau.py <name> A`): Glas-Karten mit Listen und Balken unter dem Sprecher, große Captions mit blauen
Wörtern. Der Code ist noch im Skript (`karte_*`, `glas`), nur als Nachschlag für Technik, nicht als Bauart.

## Zeigen

Früher eine eigene Vergleichsseite je Runde (`~/Agentur Consulting/YouTube/01 - Shorts`, `app.py`, `info.json`). Jetzt zeigt der
Skill `abnahme` alle Fassungen auf der festen Abnahme-Seite; keine eigene Seite mehr bauen.
