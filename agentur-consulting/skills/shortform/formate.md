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

## Reel minimal (Stand 30.11., `reels_bau.py`)

Eine Fassung je Stelle, hochladebereit: Hook vorn, gestrafft, Ausschnitt folgt Sprecher, Zoom und Push wie oben, Captions wie oben,
keine Karten, keine Titelzeile, Stimme + Musikbett. Sieben Reels aus YouTube 01 sind so gebaut (29 bis 49 s).
Aufruf: `python reels_bau.py [name …]` (ohne Namen alle, deren Rohdatei da ist). Schreibt `arbeit/<name>.json` mit Stücken und Captions.

## Die drei Fassungen je Idee (Stand 25.11., `shorts_bau.py`, `shorts_v1.py`)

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
