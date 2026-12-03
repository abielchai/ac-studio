# Wie Apple animiert: Analyse von 10 Produktvideos (01.12.2026)

**Material:** `/Volumes/X10 PRO/Agentur Consulting/05. Referenzen/Apple-Animationen/`
- `Videos/` – die 10 Videos (1080p, vom Kanal youtube.com/@Apple, nach Aufrufen ausgewählt, nur Produkt-/Animationsfilme)
- `Analyse/zeit/` – Kontaktbögen mit 1 Bild pro Sekunde (6 Spalten, Zeile 1 = s 0–5)
- `Analyse/frames/` – 24 aufeinanderfolgende Einzelbilder an den Schlüsselstellen
- `Analyse/??.json` – Messwerte je Video (Shots, Bewegung, Helligkeit). Messskript: `analyse.py` hier im Ordner

| # | Video | Länge | fps | Charakter |
|---|---|---|---|---|
| 01 | MacBook Pro PROLED Touch | 117 s | 23,976 | Kamera fliegt durch einen Raum, Text sitzt im 3D-Raum |
| 02 | Mac mini M6 | 43 s | 23,976 | Knetfiguren-3D auf Hellgrau, fast ohne Schnitt |
| 03 | MacBook Pro M6 | 53 s | 23,976 | Filmbilder in Polygon-Masken auf Schwarz, große Condensed-Schrift |
| 04 | iPhone 17e | 73 s | 23,976 | Werbespot: harte Schnitte, Wort-für-Wort-Typo, Cartoons |
| 05 | Apple Watch Series 12 | 100 s | 23,976 | Kinofilm-Look, sehr schneller Schnitt |
| 06 | MacBook Neo | 35 s | 23,976 | Hände reichen Laptops auf Weiß, ohne sichtbaren Schnitt |
| 07 | MacBook Air M5 | 50 s | 23,976 | UI-Fenster lösen sich wie Sticker ab, Typo auf dem Bildschirm |
| 08 | AirPods Pro 3 | 48 s | 30 | Silhouetten-Tänzer auf Weiß, Glas-Ringe, Titel mit RGB-Verzerrung |
| 09 | iPhone 18 Pro | 55 s | 30 | Dunkel, 3D-Produkt, Text mit Lichtwischer |
| 10 | iPhone Duo | 66 s | 30 | Hellgrau, Produkt + eine Textzeile, sehr ruhig |

---

## Die 12 Prinzipien hinter dem „Premium“-Look

### 1. Ein Video, eine Welt
Jedes Video bleibt bei **einem Hintergrund und einer Lichtstimmung**: 06 durchgehend Weiß, 09 durchgehend Schwarz/Anthrazit, 10 durchgehend Hellgrau (#F2F2F4). Gemessen: 08 hat im Mittel eine Sättigung von 11 und 02 von 15 (fast farblos). Farbe kommt **nur vom Produkt oder Bildschirm**. Dadurch wirkt alles wie aus einem Guss, auch wenn die Szenen ganz verschieden sind.
→ Für uns: pro Ad einen festen Grund (z. B. Hellgrau oder Tiefschwarz) und Farbe nur aus dem Proof (Screenshots, Zahlen).

### 2. Der Schnitt versteckt sich im Hintergrund
Mein Schnittdetektor fand in 06 **keinen einzigen Schnitt** und in 02 nur drei. In Wahrheit sind es viele, aber sie fallen auf den gleichen weißen Grund:
- **06 Hand-Übergabe:** Der Laptop wird mit Bewegungsunschärfe nach rechts aus dem Bild gezogen. Dann folgen 2–3 Bilder fast leeres Weiß, und genau dort sitzt der Schnitt. Der nächste Laptop kommt mit derselben Richtung und Geschwindigkeit von links (`frames/06_handwechsel.jpg`).
- **02:** Der Mac mini verwandelt sich (Arme, Räder, Rakete), statt dass geschnitten wird. Die Szene endet in einer Wolke, die das ganze Bild füllt, und aus der Wolke kommt die Endkarte.
→ Regel: Schneiden, wenn das Bild „leer“ ist (Wischbewegung, Hand, Wolke, Schwarzblende) und **die Bewegungsrichtung über den Schnitt mitnehmen**.

### 3. Harte Schnitte – aber auf den Takt
Wo Apple sichtbar schneidet, sind es **harte Schnitte, keine Überblendungen**. Gemessene Median-Shotlängen:
- ruhige Produktfilme: 2,5–4,4 s (08, 09, 10)
- Lifestyle/Kino: 0,4–0,6 s (05: 130 Shots in 100 s, 04: 67 Shots)
- kürzester Shot überall: **3–4 Bilder** (0,13 s) als Akzent
Die einzige „Blende“ ist die **Abblende ins Schwarz**: In 09 wird das Bild in 6 Bildern dunkel (nicht linear, sondern schnell und dann langsam). Danach folgt ein harter Schnitt auf den Text.

### 4. Bewegung: schnell an, lange ausrollen
Ich habe in 189 bewegten Shots den Bewegungsverlauf gemessen:
- **68 schnell rein, weich aus** (Ease-Out), die häufigste Form
- **65 gleichmäßiges Driften** (ganz langsamer Push-in oder Schwenk, der nie stillsteht)
- 36 beschleunigend (meist am Shot-Ende als Übergabe in den Schnitt)
- nur 20 klassisch ease-in-out

Das klassische „Ease-in-out überall“ ist also **nicht** das Apple-Geheimnis. Bei Apple startet eine Bewegung kräftig und kommt lange, weich zur Ruhe. Zwischen den Akzenten **driftet die Kamera immer leicht** (in 01 ist das Bild 88 % der Zeit in Bewegung). Ein Bild steht nie ganz still.
→ Werte zum Nachbauen: Kurve etwa `cubic-bezier(0.16, 1, 0.3, 1)` (Expo-Out). Hauptbewegung 0,4–0,8 s, Drift 2–5 % Zoom über die ganze Shotlänge.

### 5. Text ist ruhig, die Welt darunter bewegt sich
In 09 („Next-generation vapor chamber“) steht die Schrift fest, während die 3D-Kamera darunter weiterfährt. Die Schrift **schrumpft ganz leicht** (ca. 3–5 % über 1 s). Das wirkt teuer, weil zwei Ebenen verschieden schnell sind (Parallaxe).

### 6. Typo: ein Satz, eine Zeile, Mitte
- **Eine Aussage pro Bild**, meist 2–5 Wörter, mittig oder oben mittig (10: „It's an iPhone.“ → „Unlike any iPhone.“). Ein zweiter Satz kommt als neue Zeile darunter dazu („Super spacious.“ → „+ Hugely immersive.“).
- Schrift: SF Pro (Apple-eigen), **mittelgroß, nicht riesig**. In 10 ist der Text nur ca. 3 % der Bildhöhe groß. Die Wirkung kommt vom Weißraum.
- Ausnahme Werbespot (03, 04, 07): riesige, enge Condensed-Schrift, die das Bild füllt, **Wort für Wort im Takt** (04: „A“ → „WHOLE“ → „LESS“, je 4–6 Bilder, harter Schnitt auf Schwarz).

### 7. Die vier Text-Auftritte, die Apple benutzt
Aus den Einzelbildern gemessen:
1. **Lichtwischer** (09, 10): Der Satz steht in Dunkelgrau. Ein heller Streifen läuft über ca. 20 Bilder (≈ 0,7 s) von links nach rechts, die erleuchteten Buchstaben bekommen einen weichen **Glow**. Danach liegt der Satz als Verlauf von hell nach dunkel da („**Engineered** for extreme performance“), das Schlüsselwort bleibt hell. (`frames/09_engineered.jpg`)
2. **Thematischer Blur-in** (10, „Vapor cooled“): Der Text kommt unscharf, mit Dampf-Fransen, und wird in ca. 10 Bildern scharf. Der Effekt **passt zum Inhalt** (Dampf → Dampf). (`frames/10_blurin.jpg`)
3. **Morph mit RGB-Versatz** (08, Titel): Der Schriftzug startet riesig und verzerrt. In 3 Bildern ist er auf Zielgröße, danach „atmen“ die Buchstabenbreiten noch ca. 15 Bilder lang mit Farbsaum (Chromatic Aberration), der abklingt. Gesamt etwa 0,6 s. (`frames/08_titel.jpg`)
4. **Einfach da** (10): Oft steht der Text schon im ersten Bild des neuen Shots, ganz **ohne** Animation. Apple animiert Text nicht immer, und gerade das wirkt ruhig.

### 8. Übergänge, die aus dem Inhalt kommen
- **07 Seiten-Abziehen:** UI-Fenster lösen sich wie Sticker von einer Ecke, rollen sich ein und fliegen raus. Sie sind versetzt gestaffelt (das nächste startet, während das vorige noch läuft), je ca. 6–8 Bilder. (`frames/07_seitenwechsel.jpg`)
- **03 Polygon-Masken:** Das Filmbild sitzt in einer schrägen Form (Dreieck, Trapez) auf Schwarz. Beim Schnitt wechselt die Form **im selben Bild** zur nächsten, und die Kamerafahrt läuft darin weiter. (`frames/03_hexmaske.jpg`)
- **01:** Die Kamera fährt durch den Bildschirm in die nächste Szene (Match-Cut auf den Bildschirminhalt).
- **10:** Das Produkt dreht sich aus dem Bild (Kante zur Kamera), und in genau diesem Moment wird geschnitten.

### 9. Licht macht das Material
Produkte werden fast nie „ausgeleuchtet“, sondern **von einer Kante her angestrahlt** (09: Lichtkegel von oben, Streiflicht an der Seite, Rest schwarz). Wenn der Bildschirm „aufwacht“ (10), steigt seine Helligkeit über ca. 12 Bilder an, während die Kamera näher fährt. Gemessene Durchschnittshelligkeit: dunkle Filme 23–25 von 255, helle 168–222. Mittelwerte vermeidet Apple.

### 10. Weißraum und Größe
Das Produkt nimmt oft nur **20–35 % der Bildbreite** ein (10, 02, 08). Der Rest ist ruhiger Grund. Nahaufnahmen kommen dann als Kontrast mit harten Schnitten (Kamera füllt das Bild: 09, 10).

### 11. Dramaturgie: Hook – Merkmale – Name – Logo
Alle 10 Videos folgen demselben Ablauf:
1. Hook (0–3 s): Produkt-Detail oder Bewegung, noch **ohne** Namen
2. Merkmale: je **ein Merkmal = ein Satz = ein Bild**, 2–5 s
3. Produktname als Endkarte (Schrift + Produkt)
4. Apple-Logo, 2–3 s still, mit Kleingedrucktem darunter

### 12. Ton trägt die Schnitte
Die Wort-für-Wort-Typo in 04 und die schnellen Schnitte in 05 sitzen auf Musik-Akzenten (Schnitt = Schlag). Eigene Messung des Tons habe ich noch nicht gemacht; das wäre der nächste Schritt (Schnittzeiten gegen Beat-Erkennung legen).

---

## Was davon direkt in unsere Ads passt
(abgeglichen mit des Auftraggebers Feedback: Proof zuerst, Takt 3–4 s, Zooms länger mit Ease)

| Apple-Technik | Umsetzung bei uns |
|---|---|
| Ein Grund pro Video | Split-Hintergrund festes Hellgrau oder Schwarz, Farbe nur aus dem Proof |
| Expo-Out statt Ease-in-out | Einblendungen: 0,5 s, schnell rein, lang ausrollen; danach 2–3 % Drift statt Stillstand |
| Lichtwischer-Text | Schlüsselwort hell, Rest grau, Wischer 0,7 s, für Zahlen/Kernaussage |
| Thematischer Text-Auftritt | Effekt passend zum Satz (Kalender → Blätter, Geld → Zähler), wie in Feedback 29.11. gefordert |
| Schnitt im „leeren“ Bild | Hand-/Wischbewegung oder Proof-Fenster, das wegfliegt, als Schnittversteck |
| Sticker-Abziehen (07) | Proof-Screenshots stapeln und abziehen statt einblenden |
| Kein Text-Zappeln | Text darf oft einfach da sein; Bewegung liegt in der Ebene darunter |

## Grenzen dieser Analyse
- Der Schnittdetektor arbeitet über Farbverteilung. Auf gleichem Hintergrund (02, 06, 08, 10) zählt er zu wenig Schnitte. Dort habe ich die Bilder selbst angesehen.
- Bewegungskurven sind aus dem optischen Fluss gemessen (Kamera plus Objekt zusammen), also Richtwerte, keine Keyframes.
- Schriften und Werte (Bezier, Prozente) sind aus den Bildern abgeleitet und nicht offiziell.
