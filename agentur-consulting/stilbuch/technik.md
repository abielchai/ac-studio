# Technik: bewährte Einstellungen

Skripte liegen im Plugin unter `werkzeug/` (`resolve/`, `medien/`, `shortform/`, `longform/`, `luts/`). Pfade unten ohne Ordner meinen dort.

Alles hier ist an Ad 01 gemessen und vom Auftraggeber abgenommen. Neue Aufnahmen aus demselben Raum und mit derselben Kamera können damit starten; bei anderem Licht erst messen.

## Werkzeuge

- Seit 26.11.2026 Umzug auf das Firmen-MacBook (mehr Grafikspeicher): macOS, Python in `~/.venvs/ac` (numpy, scipy, OpenCV, PIL,
  faster-whisper), ffmpeg über Homebrew, DaVinci Resolve Studio 21. Vorher Windows 11 (PowerShell, Git Bash, Python 3.11, ffmpeg 8, Node 22).
  Pfade in Skripten nie fest verdrahten: aus der Lage des Skripts ableiten (`werkzeug/resolve/pfade.py`).
- **HyperFrames 0.9.13** fest: `npx --yes hyperframes@0.9.13 <befehl>`. Vorschau: `preview --background --no-open --port 3002`, Render: `render --output <datei> --fps 30 --quality high`, Ausschnitt mit `--start`/`--end`, Standbilder: `snapshot --at "t1,t2" --no-end --output <ordner>`.
- Skill `reel-edit` (`~/.claude/skills/reel-edit`): Scribe-Transkript, A-Roll-Schnitt, Master auf -14 LUFS, Effekt-Bibliothek, Projektvorlage. Vorher `export REEL_ENV_FILE=~/.config/agentur-consulting/keys.env` setzen.
- ffmpeg 8 kennt `-filter_complex_script` und `-vsync` nicht mehr: `-/filter_complex datei.txt` und `-fps_mode vfr`.

## Bildkette (Nikon N-Log, HEVC 10 Bit, Hochformat 2160x3840, 29,97 fps)

Reihenfolge, direkt vom Original in einem ffmpeg-Lauf (Vorlage `werkzeug/medien/graph_w2.txt`):

1. `fps=30`, Schnittbereiche mit `trim`.
2. Entrauschen und Entflackern **vor** der LUT: `atadenoise=0a=0.012:0b=0.024:1a=0.02:1b=0.04:2a=0.02:2b=0.04:s=9,deflicker=s=5:m=am`. Rauschen in der dunklen Decke 1,03 auf 0,40 Stufen, kein Nachziehen an bewegten Händen. Stärkere Werte und `hqdn3d` ziehen nach.
3. `format=gbrp16le`, dann **eine** LUT: `AC_NLog_to_Look_w2.cube` (N-Log direkt auf den abgenommenen Look, mit neutralem und hellerem Weiß).
4. Objektiv: `lenscorrection=k1=-0.07:k2=0` und `perspective` mit den unteren Ecken 100 px einwärts (bei 4K, `sense=source`).
5. Leicht schärfen `unsharp=7:7:0.55:5:5:0`, als `yuvj420p`, voller Bereich, bt709 kodieren (`-crf 14`).

Der Look selbst: `make_lut.py <neutral> <weiss> <suffix>` baut die LUT aus dem alten ersten Grade, Abiels Reglerwerten (`AC_Final.cube`) und zwei Korrekturen. `neutral` nimmt kühlen, schwach gesättigten Tönen die Farbe (helligkeitsneutral, sonst hellt die Decke auf), `weiss` hebt helle farblose Flächen an. Abgenommen: `1.0 0.22`. Haut bleibt, weil sie mit Sättigung um 0,47 außerhalb beider Masken liegt.

**Vor jedem neuen Grade:** Standbilder von zwei Einstellungen bauen, Tisch, Säule und Haut in HSV messen, Varianten nebeneinander zeigen, erst nach Freigabe das ganze A-Roll rechnen (etwa 9 Minuten für 67 s).

### Shorts aus dem Kamera-Rohmaterial statt aus dem Export (03.12., YouTube 01)
- Stellen im ungeschnittenen Kameraclip über den Ton finden: Hüllkurven in 16 Bändern + Einsätze (10 ms), normierte Kreuzkorrelation
  gegen `stimme.wav` des Longforms; Werte um 0,45 sind sicher, unter 0,3 nachprüfen. Wechselt der Versatz innerhalb eines Stücks, war
  dort im Longform ein Schnitt (Versprecher raus): an derselben Stelle schneiden. Werkzeug `03. YouTube/02 …/Arbeitsdateien/roh_abgleich.py` (3,5 min für 30 min Roh).
- Look: 3D-LUT aus Bildpaaren Kamera/Export an Stellen ohne Grafik und B-Roll, Lage je Paar mit ORB/RANSAC (`farbe_roh.py`,
  Prinzip wie `werkzeug/shortform/reels_farbe.py`). Gegenprobe YT01: ohne 29, mit 1–2 von 255 (Haut 2,5–6).
- Ausschnitt: das Longform zoomt die Kamera auf 1,10 bzw. 1,195 um (1970, 1180) im 4K-Bild; für Shorts fest 1,10 (SF-09).
- Ton bleibt `stimme.wav` (bearbeitet), nur das Bild kommt aus dem Rohclip.

### Farbangleich nach Referenzbild (04.12., VSL Danke-Seite)
Abiel 04.12.2026: „Direkt MKL ist am besten“.
- Soll ein Clip wie ein Referenzbild aussehen: **MKL direkt vom N-Log** (Farbverteilung als Ganzes: Mittelwert + Kovarianz in RGB),
  aus **einem** Standbild derselben Einstellung, ohne Grund-LUT davor, **ohne** Helligkeitskurve und **ohne** Haut-Nachzug.
  Werkzeug `~/Agentur Consulting/Farbangleich/farbangleich.py lut --verfahren mkl` → 33er-LUT für Resolve/ffmpeg; Lichter > 0,985
  und Tiefen < 0,01 zählen für die Statistik nicht.
- Verglichen und schlechter: Reinhard (Lab), HM-MKL-HM (färbt den weißen Tisch rosa), Hauslook + Angleich, MKL + Helligkeitskurve
  (+ Haut 50 %): näher an den Messwerten der Referenz (Haut L 58 statt 65, Referenz 49), aber nicht gewählt.
- Eine LUT aus einem Standbild trägt den ganzen Clip (geprüft bei 95, 160, 610 s von DSC_1578).
- **Zwei Kameras**: für den zweiten Winkel eine eigene LUT mit demselben Verfahren auf **dieselbe** Referenz rechnen (Cam B 1579 an Abiels
  Bild), dann passen A und B im Wechsel zusammen (Standbilder VSL v2, 04.12.). LUT je Clip auf Node 1, auch auf abgeschalteten Winkeln.
- `AC_NLog_to_Look_w2.cube` (Hauslook der Ads) passt nicht auf den Dreh vom 30.11. (Cam A, Tageslicht): Fenster ausgefressen, Haut L 95.

## Ton
- **Geräusche auf den Punkt legen (06.12., Abnahme VSL-Intro v13: „die klicks fühlen sich noch nicht so richtig an“):** Viele ElevenLabs-Dateien haben vorn Stille oder Anlauf.
  Gemessen: `klick_a` knackt erst bei 217 ms, `klick_c` bei 183 ms, `fx_tick_a` bei 211 ms, `fx_papier` bei 254 ms; so gelegt kam der Klick bis zu 6 Bilder nach dem Schnitt.
  Darum jede Datei vorn bis 1 ms vor dem Einsatz (erstes Sample über 20 % der Spitze) beschneiden und auf das Schnittbild legen; Swishes so legen, dass die lauteste
  60-ms-Stelle in der Mitte der Bewegung liegt. `whoosh_kurz`, `whoosh_klar`, `luft_rein`, `fx_zoom` liegen zu 74–86 % unter 150 Hz (Brummen): Hochpass 180 Hz.
  Vorlage: `03. YouTube/03 - VSL Danke-Seite E-Mail-Schablone/Arbeitsdateien/klang_v14.py` (Funktionen `einsatz`, `spitze`).
- **SFX Filmkid (07.12.):** einzelne Knacks aus den Folgen in `Clicks/` (gemessen): „Shots in 5“ Kamera-Auslöser bei 0,02 / 0,31 / 0,72 / 1,37 s;
  „Ascending Camera Snap“ Snaps ab 0,46 s etwa alle 0,25 s; „Dwindling Snaps“ 1,09 / 1,47 s; „Ramp Up Short Mid Range“ 0,32 / 0,97 s; „Rising Digital Slice“ Paare ab 0,06 / 0,49 / 0,78 / 1,02 s.
  Kurze Whooshes: Cold AIr Swing (0,9 s), Swoosh Movement Liquidy Pass Short Quick (ab 0,25 s), Rapid Warper, Air Bellow Deep, Simple Swoosh Wind Short (ab 0,35 s). Die Whooshes haben viel Bass:
  nur Hochpass 60 Hz. Die Snaps haben Spitzen über 16,5 kHz (ac pruefen meldet sie als „Knackser“, gewollt). Vorlage `klang_v15.py`.

- Stimme: ElevenLabs Voice Isolator (`el_isolate.py`, kostet, lädt Ton hoch) nimmt den Raumhall. Danach die Kette `highpass=f=70,volume=15dB,acompressor=threshold=-20dB:ratio=3:attack=5:release=120:knee=4:makeup=1,volume=8.5dB,alimiter=limit=-1.5dB`. Der Isolator liefert über 16 kHz nichts.
- **Studio-Stimme (gewählt 30.11.):** den Rohton des Takes isolieren, nach dem Schnitt zusammensetzen, vor der Kette ein Expander
  `agate=threshold=0.012:ratio=2.5:range=0.2:attack=4:release=140:knee=4`, dann auf die Lautheit der bisherigen Stimm-Datei bringen
  (`stimme_roh.py`). Den schon durch die Kette gelaufenen Ton zu isolieren brachte hörbar nichts. Grobes Maß: Abstand zwischen Sprache
  (90. Perzentil) und Pausen (15. Perzentil) in 50-ms-Fenstern: Originalton 12 bis 14 dB, isoliert 15 bis 17, mit Expander 17 bis 20.
  Mono auf zwei Kanäle gelegt misst 3 LU lauter: beim Angleichen abziehen. Ein Take von 2 min kostet rund 1600 Credits; Guthaben vorher prüfen.
- Atmer: Pausen ab 0,3 s zwischen zwei Wörtern auf etwa 0,15 s kürzen (0,07 s nach dem Wort, 0,08 s vor dem nächsten, auf Frames gerundet). Siehe `retime.py`.
- Stimme, Musik und Effekte liegen **einzeln** als `<audio>` in der Komposition. Jedes `<audio>` braucht eine `id` und Effekte ein `data-duration`. Lautstärke-Kurven über `data-automation` (Musik im Hook lauter: 0,233, danach 0,093).
- Musik für YouTube: Bett „Fläche B“ über ElevenLabs Music, Plan in `Documents\Agentur Consulting\YouTube-Stil\hoerprobenlaeche_b_plan.json` (`musik.py` erzeugt, kostet Guthaben). In der Hörprobe, die Abiel bewertet hat, lag die Musik im Hook 14 dB und danach 22 dB unter der Stimme (Musik allein −28 und −36 LUFS, `mischen.py`). Abschnitte der Musik immer am Bett mit der Lautstärke-Kurve messen und per `atrim` schneiden; `-ss` vor dem Eingang setzt die Zeit der Kurve auf null und liefert falsche Werte.
- Ziel -14 LUFS, Spitze unter -1 dBFS. Den Mix vorher mit ffmpeg nachbauen und messen, die Korrektur in den Stimm-Stem einrechnen.
- Effekte sehr leise: weicher Whoosh bei Kamerafahrten (-17 dB), Swipe beim Wechsel auf einen Screen (-23 dB), Mausklick (-12 dB).
- **Geräusche abwechseln (Abiel 02.12.):** nie dieselbe Datei zweimal hintereinander. Whoosh-Sorten im Bestand
  `02. Ads/Batch Nov 26/A03 Intro v3 Aslani/sfx/roh`: `whoosh_klar`, `whoosh_kurz`, `luft_rein`, `luft_tausch`, `luft_raus`, `schimmer`;
  Klicks `klick_a/b/c`, `tupfer_a/b`. Dazu die Tonhöhe leicht verschieben. Der lauteste Punkt des Whooshs liegt auf dem schnellsten Bild der
  Fahrt. `v30_sfx.py` wechselt seit 02.12. reihum (whoosh: `whoosh_klar`, `whoosh_kurz`, `luft_tausch`, `luft_rein`; klick: `klick_b/a/c`). Neue Geräusche nur
  aus dem vorhandenen ElevenLabs-Bestand, neu erzeugen nur auf Abiels Auftrag.

## Kamera

- Handy-B-Rolls nicht stabilisieren: der Stabilisator hält das Handy fest und lässt den Rest schwimmen (Abiel 24.11.). Sonst nur so weit stabilisieren, dass nichts „wie Götterspeise“ morpht (Auftraggeber 24.11.); 4K-Material ist breit gedreht, um hineinzuzoomen.
- LUT `WAHLA VFX/LUTS - WVFX (9).cube` aus Abiels A-Roll-Grade von YouTube 01 fehlt auf dem Mac: Resolve rendert ohne sie. Abiel muss sie vom PC holen.

- Gesicht tracken (`track.py`: Haar-Kaskade, jedes zweite Frame, geglättet mit 0,35 s), Augenpunkt = 39 % der Gesichtsbox von oben.
- In der Komposition steht eine Tabelle `CAM` (Start, Einstellung, Zoom Anfang, Zoom Ende, Fahrt). Die Kamera legt den Augenpunkt auf `EYE_Y = 640` (oberes Drittel von 1920), folgt dem Kopf waagerecht halb und senkrecht ganz, und deckt immer das Bild.
- Zoomstufen: Totale 1,12, halbnah 1,42, nah 1,75 bis 1,83, jeweils mit ganz langsamem Weiterzoomen. Seit 27.11. keine untere Hälfte mehr: Screens liegen als Fenster hinter dem freigestellten Sprecher (siehe „Fenster hinter dem Sprecher“).
- **Fahrt seit 02.12. (Abiel):** überzeichnete S-Kurve: sehr langsam an, kurz schnell, sehr lang aus. In GSAP `expo.inOut` oder
  `CustomEase` bezier(0.85, 0, 0.15, 1). Lange Fahrten dauern mindestens 1,2 s (36 Bilder); Whiteboard-Fahrten in A01 waren „viel zu schnell“. Zoom
  logarithmisch, Position folgt dem Zoom. Ersetzt die frühere Fahrt mit 0,75 bis 1,15 s und Smootherstep.
- **Bewegungsunschärfe bei langen oder starken Fahrten:** In HyperFrames achtfach rendern (`-f 240000/1001`) und je Ausgabebild 4 von 8
  Teilbildern mitteln, also ein 180°-Verschluss:
  `tmix=frames=4,select='eq(mod(n\,8)\,3)',setpts=N/(30000/1001)/TB` mit `-r 30000/1001` (nicht zusammen mit `-fps_mode passthrough`).
  Vorlage: `02. Ads/Batch Nov 26/A02 Regie/M01 Intro/rendere.py`. Sehr schnelle Bewegungen bekommen im schnellsten Teil zusätzlich
  2–4 px CSS-Unschärfe, sonst sieht man einzelne Kopien. Der Sprecher bleibt beim Sprechen nahezu scharf (früher: 7 px wirkten wie ein Effekt).
- Harte Schnitte und Zeiten immer auf Framegrenzen legen (n/30, auf vier Stellen abgerundet).

## Captions

- 60 px Inter Tight 600, Betonung Newsreader kursiv 1,13-fach, Mitte bei y = 1180, in Screen-Szenen auf der Naht bei y = 962.
- Höchstens 780 px breit (72 % der Bildbreite). Breitere Zeilen an einer sinnvollen Stelle teilen und als zwei Captions nacheinander zeigen. Nicht nach Artikel, Präposition oder Konjunktion trennen, betonte Wortgruppen zusammenlassen.
- Wortzeiten kommen aus Scribe. Breiten mit PIL und den echten Schriftdateien messen.

## Screens und Einblendungen

- Echte Seiten mit `record.mjs` aufnehmen (Puppeteer, 1280x800 bei doppelter Dichte, Cookie-Banner wird abgelehnt, Maus bewegt sich wie eine Hand).
- Die Seite `agentur-consulting.de/cases` lädt Karten erst beim Scrollen. Als Scroll-Ziel den Anker `a[href='/cases/<slug>']` nehmen, keine festen Pixelwerte.
- Kunden-Zahlen der Case-Karten: auf `agentur-consulting.de/cases` stehen alle Karten als `<article>` im DOM (eingebauter Browser, `textContent` je Karte: Name, Agentur, „Vorher“/„Aktuell“). Wörtlich übernehmen, Lesedatum notieren.
- Porträts aufs Gesicht zuschneiden (PRF-11): Gesicht mit dem Vision-Programm von `ac` (`grund.vision_programm()`, Aufruf `<prog> gesicht <B> <H>`, Bild als RGBA-Bytes auf stdin), Ausschnitt um die Gesichtsmitte, bei mehreren Personen um alle Gesichter. Muster: `kunden_portraets.py` im VSL-Projekt (`~/Agentur Consulting/YouTube/03 - VSL Danke-Seite`).
- Zoom-Match-Cut (SCH-05) zwischen zwei HyperFrames-Stücken: vor dem Schnitt `power2.in` auf Zielzoom z, danach Fenster von s0 auf 1 mit `power2.out` über gleich viele Bilder, mit z = z_vorher / s0 und Bildgröße im Schnitt = s0 × Fenster; dann passen Lage, Größe und Tempo. Muster: `MATCH_*` in stuecke.py (VSL Danke-Seite).
- Sprecher freistellen: `hyperframes remove-background <clip> -o maske.webm --quality best` auf einem 1080p-Ausschnitt, etwa 1,8 Bilder pro Sekunde auf der CPU.
- Was mit dem Material synchron bleiben muss (A-Roll, Maske, synchrone Seitenaufnahme), nach einem Umschnitt als mehrere `<video>` mit `data-media-start` abspielen. Ein zeitgesteuertes `<video>` nicht in einen zeitgesteuerten Wrapper legen.

## Fenster hinter dem Sprecher (Mac, seit 27.11.)

- Freistellen mit der Personen-Erkennung von macOS (`freistellen.py`: Vision `VNGeneratePersonSegmentationRequest`, Qualität accurate,
  über pyobjc, Init mit `initWithCompletionHandler_(None)`): etwa 0,1 s je Bild, saubere Kanten. N-Log vorher aufhellen.
- Die Erkennung macht zwei Fehler: Sie nimmt Helles hinter einer gehobenen Hand mit (weiße Säule, flackernder Streifen), und sie
  springt in einzelnen Frames. `szenen.matte_sauber` entfernt weiße Flächen **nur am Rand** der Silhouette und schließt Löcher im
  Inneren immer; `szenen.matten_ausreisser` gleicht Ein-Frame-Sprünge über die Nachbarn aus. Eine erste Korrektur ohne die Rand-Bedingung
  stanzte Löcher in die Stirn (v7): **eine Masken-Korrektur darf nie das Innere der Person antasten.**
- **Jedes Frame prüfen, nicht Stichproben**: `tests/matten_pruefen.py "<Ad>"` zählt je Frame Löcher, Flächensprünge und Maske oben im Bild.
  Dazu Standbilder groß um den Kopf ansehen (Ausschnitt, nicht der ganze Kontaktbogen): Fehler an der Stirn sind im kleinen Bogen unsichtbar.
- Nicht den Sprecher ausschneiden, sondern dem Fenster ein Loch in seiner Form geben (`szenen.py`): V1 bleibt die Original-A-Roll,
  das Fenster ist ein ProRes-4444-Clip mit Alpha (ffmpeg `prores_ks`, `yuva444p10le`) auf V2. Resolve liest das Alpha richtig.
- Maske je Frame mit der echten Lage der A-Roll rechnen (Zoom, Pan, Tilt wie im Inspector: `x' = 540 + (x-540)·z + Pan`,
  `y' = 960 + (y-960)·z - Tilt`). Dann darf die A-Roll auch hinter dem Fenster zoomen.
- Fenster 1000 px breit, Ecken 30 px, weicher Schatten, 7 Frames herein; oben bei y 200 bis 262 (unter der oberen Sperrzone von Reels).
  Schrift ohne Kasten als freie Ebene (`szenen.ebene_hinter`).
- CleanShot-Aufnahmen sind VFR (Resolve liest 55 oder 46 fps): beim Vorrechnen mit `fps=30000/1001` lesen.
- Dunkle Oberfläche auf hell: Helligkeit im HLS-Raum umkehren, Farbton behalten (`hook._hell`); farbig markierte Flächen ausnehmen.
- Leichter Zoom auf B-Rolls: Fusion-Transform im Clip mit Ausdruck auf `Size` (`a01v6.py`), Zeiten aus `COMPN_RenderStart/End`.
- Töne selbst erzeugen (`karte.mitteilungs_ton`: zwei abklingende Sinustöne), auf eigene Spur A3, etwa -14 dB; nicht gehört, Abiel prüft.
- Zweizeilige Captions: der Titel AC-Caption-Sequenz kennt „|“ als Umbruch; `captions.py` (`ZWEIZEILIG`) legt getrennte Satzteile zusammen.
- Texterkennung von macOS (`freistellen.ocr`) zum Lesen von Screens und zur Kontrolle, dass kein Name mehr lesbar ist.
- Zoom-Spur statt fester Einstellungen (`a01v4.py`): Liste (ab Frame, Ziel-Zoom, Dauer), 40 bis 60 Frames, smootherstep, Zoom
  logarithmisch, ein Keyframe je Frame der Fahrt.

## DaVinci Resolve (21.1, gemessen am 26.11.)

- A-Roll mit Keyframes kommt als FCP7-XML herein (die Schnittstelle setzt keine Keyframes). **`<duration>` in `clipitem` und `file` ist
  Pflicht**, sonst setzt Resolve still eine Time-Remap mit Geschwindigkeit 0: Der Clip steht als Standbild, zu sehen nur im XML-Export.
  Keyframe-`<when>` zählt ab Quellanfang; scale 100 = Zoom 1; center 0,1 = 108 px quer und -192 px hoch.
- Absturz bei langen Skriptläufen: Es läuft nur noch `Resolve -reportCrash`, im Dock steht das Icon ohne Fenster. Reste beenden,
  neu starten, Projekt laden. Nach jedem Bau speichern, große Läufe einzeln starten.
- Grade übernehmen (21.2, 07.12.): `quelle_item.CopyGrades([ziel_items])` wirkt auch über Timelines hinweg (Ziel-Timeline aktuell setzen);
  kopiert alle Nodes samt LUT, Qualifier, Fenster. Zuordnung über `GetMediaPoolItem().GetClipProperty("File Path")` (Cam A und B haben
  gleiche Dateinamen in anderen Ordnern). Prüfen: `GetNodeGraph().GetNumNodes()` und `GetLUT(n)` wie bei der Quelle. Power Windows wirken
  im Hochformat-Ausschnitt anders als in 16:9: Standbild ansehen (`project.ExportCurrentFrameAsStill(pfad)` nach `timeline.SetCurrentTimecode`).
- `DeleteClips` wirkt nur in der aktuellen Timeline. Clips einzeln ausschalten mit `SetClipEnabled(False)`, stabilisieren mit `Stabilize()`.
- Studio Sound per Skript (07.12., Resolve 21.2): `timeline.SetVoiceIsolationState(spur, {"isEnabled": True, "amount": 70})` je Audiospur (TON-01); `Stabilize()` dauert ~3 s je Clip und lässt die Grade stehen. Deflicker (Resolve FX) ist per Skript nicht setzbar: Platte rendern und je Kamera-Stück mit ffmpeg `deflicker=mode=pm:size=7` (BLD-03).
- Rauschen in dunklen Stellen (07.12., D01 v4, BLD-03): Resolve-Render der Timeline als ProRes, dann je Kamera-Stück `atadenoise=0a=0.04:0b=0.08:1a=0.04:1b=0.08:2a=0.04:2b=0.08:s=15` (gemessen: Schatten-Rauschen auf ~6 %, Gesichtsschärfe 88 %; `hqdn3d` mit starkem Zeitanteil kostet ~45 % Schärfe, `nlmeans` noch mehr). Export H.264 16 Mbit.
- Bildgenau aus einer Platte schneiden: `trim=start_frame=A:end_frame=B,setpts=PTS-STARTPTS` statt `-ss (A-0,5)/fps` – mit `-ss` war Bild 0 = Platten-Bild A-1 (an jedem Kamerawechsel blitzte ein Bild der Vorkamera auf, 07.12. D01).
- Zeigt Resolve nach dem Wiederanstecken einer Platte weiter „Media Offline“: Projekt schließen und neu laden; `RelinkClips` reicht nicht.

- Hochformat-Projekt 1080x1920, 29,97. A-Roll (2160x3840) füllt bei Zoom 1; LUT `AgenturConsulting/AC_NLog_to_Look_w2.cube` als
  Startpunkt am Clip (die LUT muss in Resolves LUT-Ordner liegen, sonst nimmt `SetLUT` sie nicht). Stimme +15 dB, Musikbett -21 dB.
- Querformat-Screens füllen die Breite. Pan in Timeline-Pixeln × (1080 / eingepasste Breite), Tilt × (eingepasste Höhe / 1920),
  CropBottom in eingepassten Pixeln vor dem Zoom. Screen oben im Panel 0–960, Sprecher unten mit Zoom 1,30, Augen bei y = 1340.
- Captions: Abiels Skript „AC Captions setzen“ (OGraf-Titel `AC-Caption-Sequenz`), zwei Spuren: normal posY 62, in Split-Szenen
  posY 53,5 knapp unter der Naht (weiße Captions auf weißen Seiten sind auf der Naht unlesbar). Zeilen höchstens 24 Zeichen.
  Zeilenende am nächsten Szenenwechsel abschneiden und den Wechsel **am Wortanfang** messen: Wörter enden oft knapp hinter dem Schnitt,
  am Wortende gemessen blieb die Zeile 0,45 s über der neuen Szene stehen.
- Karten und große Wörter: Fusion Text+ (Inter Bold) auf einem Video-Träger. **PNG-Clips bekommen per Skript immer 5 s**, egal welche
  Länge verlangt wird, und schieben alles Folgende weiter: Träger und Standbilder deshalb als kurze Videos anlegen.
- `ExportCurrentFrameAsStill` braucht einen absoluten Pfad, sonst entsteht still nichts. Titel brauchen nach dem Springen etwa 4 s, bis
  ihr Text geladen ist; vorher zeigt ein Standbild den Platzhalter („Erste Caption // zweite …“).
- Trimmen und Verschieben geht in Resolve 21 doch: `SetRightOffset()`/`SetLeftOffset()` kürzen, `SetPosition({"trackType","trackIndex",
  "startFrame"})` verschiebt mit Grade und Keyframes. `MoveItems` und `ExportLUT` sind unbrauchbar.
- **Keyframes nachträglich:** Einzelne Clips bekommen über die Schnittstelle keine Keyframes. Weg: Hilfs-Timeline per FCP7-XML mit
  denselben A-Roll-Stücken an derselben Stelle (Keyframes alle 2 Frames, sonst zieht Resolve Geraden), Grade mit `CopyGrades` und Drehung
  vom Clip der Ad übernehmen, dann stückweise als verschachtelten Clip auflegen (`AppendToTimeline` mit dem `GetMediaPoolItem()` der
  Hilfs-Timeline, startFrame = Timeline-Frame). Vorlage `fahrt25.py`.
- **Was die Schnittstelle nicht sieht:** OFX-Effekte (Abiels „Lens Distortion“) und Keyframes. Setzen lässt sich `SetProperty("Distortion")`
  aus dem Inspector; für das Set mit der Säule nimmt Abiel 0,14 (0,25 kippt die Säule über). Wert immer als Standbild-Vergleich zeigen.
- `CopyGrades` geht über Timelines hinweg (Ziel-Timeline vorher aktuell setzen); Nodes mit Power Windows danach bei fremden Clips
  ausschalten. `MediaPoolItem.ReplaceClip(pfad)` tauscht eine Tondatei, alle Schnitte bleiben; es wirkt auf jede Timeline, die den Clip nutzt.
- **Mono-Stimme in Resolve = +3 dB** (VSL v3, 05.12.): eine Mono-WAV auf der Stereo-Ausgabe liegt auf beiden Kanälen und misst im Export 3 LU lauter als die Datei (−13,8 → −10,7 LUFS). Stimme als Stereo (Dual-Mono) anlegen oder um 3 dB absenken; nach jedem Export `ac pruefen`.
- **`ReplaceClip` bei geschnittener Tondatei**: setzt bei allen Clips des Medienelements den Quell-Startpunkt auf 0 – ein Clip, der in der Mitte der Datei beginnt, rutscht dann aus dem Sync. Danach `GetSourceStartFrame()` je Clip prüfen; falsche Clips aus auf „abgelegt (aus)“ und mit `AppendToTimeline` (startFrame = alter Quellpunkt) neu anlegen.
- **Render über die API auf dem Mac**: `H264` liefert eine Datei ohne Bild, `ProRes422HQ` wird nicht übernommen. Sicher: `SetCurrentRenderFormatAndCodec("mov", "ProRes422")`, dann selbst mit ffmpeg kodieren (Vorlage `export_intro.py` im VSL-Projekt).
- **Nur-Ton-Render auf dem Mac (21.2, YT02 07.12.)**: `SetCurrentRenderFormatAndCodec("wav", "LinearPCM")` gibt False (`GetRenderCodecs("wav")` ist leer); Resolve rendert dann trotzdem, aber als MOV mit `pcm_s24le`. Ein Skript, das nach `*.wav` sucht, findet nichts und kostet einen Lauf. Jede Ausgabe nehmen und mit `ffmpeg -vn -c:a pcm_s24le` zu WAV umpacken (Vorlage `resolve_yt02.py isolieren`). Voice Isolation über 35 min Ton rendert so in gut 1 min.
- **Grafik-Datei unter einem Clip überschreiben** (VSL v3, 05.12.): Resolve zeigt danach teils noch alte Bilder (bei uns die letzten Bilder vor dem Clipende), auch nach `ReplaceClip` auf denselben Pfad. Sicher: neue Datei mit neuem Namen (`…_v3h.mov`) an dieselbe Stelle legen, alten Clip aus auf Spur „abgelegt (aus)“; danach mit Standbildern aus Resolve prüfen, nicht nur an der Datei.
- Riskante Änderungen erst an `DuplicateTimeline` proben, die Kopie danach löschen. `ExportCurrentFrameAsStill` liefert nur auf der
  Edit-Seite ein Bild (`OpenPage("edit")`), und es schaltet dem Nutzer Seite und Timeline um.
- **Absturz etwa 20 Minuten nach dem Start** (PC, `BackupSDK.dll`): lange Läufe speichern und Resolve alle 13 Minuten neu starten
  (`ablauf.py`), jeder Schritt als eigener Prozess.
- **Hinweisfenster blockieren die ganze Schnittstelle** („Cache Location Update Required“, „Stills Location Update Required“), wenn ein
  Projekt- oder Media-Storage-Ordner nicht erreichbar ist. Zeichen: `LoadProject` kommt nicht zurück, `CreateEmptyTimeline` liefert None,
  `GetCurrentPage` None. Im Projekt `perfCacheClipsLocation` und `colorGalleryStillsLocation` auf erreichbare Ordner setzen; in den globalen
  Einstellungen keine Ordner auf fremden Laufwerken. Mit `-nogui` gestartet lädt Resolve das Projekt ohne Hinweis, die Schnittstelle kann
  dann aber nur lesen (Projekt-Export als `.drp` geht).

- **Spuren abschalten geht nur auf der Edit-Seite:** Steht Resolve auf Deliver, schlägt `SetTrackEnable` still fehl („alte Spur V2 ließ
  sich nicht abschalten“). Vorher `OpenPage("edit")`; `v30_setze.py` macht das seit 02.12. selbst.
- **Clips mit anderer Bildrate** (50-fps-B-Roll auf 29,97-Timeline, gemessen 04.12.): `AppendToTimeline` rundet die Länge auf der Timeline
  **ab**. Mit `round(n_tl * f / FPS)` Quellbildern fehlte je Clip ein Bild, zwischen zwei B-Rolls blitzte 1 Bild Sprecher auf. Quellbilder
  deshalb mit `ceil(n_tl * f / FPS)` rechnen und danach Ist-Lage und -Länge jeder Spur gegen den Plan vergleichen (`pruefe.py` der VSL).
- **Länge bei `AppendToTimeline` (gleiche Bildrate, gemessen 06.12.):** `endFrame` zählt nicht mit – `endFrame = start + n − 1` ergab n − 1 Bilder
  und damit 1 Bild Lücke vor dem nächsten Clip. `endFrame = start + n` nehmen oder danach `SetRightOffset(ro − 1, False, False)`; Ende immer nachmessen.
- **Querformat-Clips auf einer Hochkant-Timeline** (Batch Dez 26, 07.12.): Bei `useCustomSettings` lässt sich
  `timelineInputResMismatchBehavior` je Timeline per `SetSetting` nicht auf „scaleToFill“ setzen (liest danach weiter „scaleToFit“), der Clip
  liegt eingepasst mit schwarzen Balken. Lösung je Clip: `ZoomX`/`ZoomY` = 1920·w / (1080·h) (3,16 bei 16:9) füllt die Höhe. `Pan` ist in
  Timeline-Pixeln, positiv = Bild nach rechts (gemessen mit Standbild + `ac gesicht`: Pan −300 → Gesicht 300 px nach links). Gesicht mittig:
  Pan = (0,5 − Gesichtsmitte als Anteil der Breite) · w·1920/h, begrenzt auf ±(w·1920/h − 1080)/2. Vorlage `02. Ads/Batch Dez 26/Arbeitsdateien/zehn_ads_bau.py`.
- **Render-Auflösung folgt nicht der Timeline** (07.12.): Eine Hilfs-Timeline mit `useCustomSettings` 1920×1080 kam trotzdem als 1080×1920 mit
  Balken heraus, weil `SetRenderSettings` `FormatWidth`/`FormatHeight` mitgibt (unser `S.rendere` setzt 1080×1920 vor). Bei anderer
  Auflösung beides übergeben und das Ergebnis mit ffprobe auf Breite×Höhe prüfen, nicht nur die Bildzahl.
- **zsh:** `$ab:end_frame` liest `:e` als Modifikator (wird „nd_frame“). In Filtern immer `${ab}` schreiben oder Python nehmen.
- **Markerfarben:** `AddMarker` mit einer Farbe, die Resolve nicht kennt (z. B. „Orange“), schlägt still fehl. Gültig: Blue, Cyan, Green,
  Yellow, Red, Pink, Purple, Fuchsia, Rose, Lavender, Sky, Mint, Lemon, Sand, Cocoa, Cream. Nach dem Bau Markerzahl gegen Plan prüfen.
- `SetCurrentTimecode` vor `ExportCurrentFrameAsStill`: etwa 1 s warten und den Timecode ein zweites Mal setzen, sonst zeigt das Standbild
  teils noch den alten Stand (Zoom fehlte). Timeline 29,97 ohne Drop-Frame: Timecode `HH:MM:SS:FF` mit 30 Bildern je Sekunde rechnen.
- `ExportCurrentFrameAsStill` auf die exFAT-Platte (X10 PRO) liefert ein leeres Ergebnis: erst in einen lokalen Temp-Ordner, dann kopieren
  (Muster `03. YouTube/03 - VSL …/Arbeitsdateien/standbilder.py`, Kontaktbogen mit Beschriftung).
- Neue `.cube`-Datei im LUT-Ordner: vorher `project.RefreshLUTList()`, sonst gibt `SetLUT` still `False` (04.12.: alle Cam-B-Clips ohne LUT).
  Nach dem Setzen `GetNodeGraph().GetLUT(1)` je Clip zählen.
- **Bewegte Aufnahmen weichzeichnen** (Mini-VSL, scrollende Seite): in der Originalaufnahme Bild für Bild die Stellen suchen und weichzeichnen,
  erst danach verkleinern; ein Kreis, der scharf bleiben soll (Sprecher), wird je Bild gefunden und ausgespart. Vorlage
  `02. Ads/Batch Nov 26/Ads v30/A09/anon.py`. Ergebnis immer in voller Auflösung prüfen: im Kontaktbogen wirkt Text unlesbar, der es nicht ist.

## Prüfen

- `capcheck.mjs` lädt die Komposition und prüft alle 0,1 s, ob eine Caption das getrackte Gesicht berührt und wo die Augenlinie liegt.
- Standbilder rund um jeden Schnitt und jede Fahrt ansehen; in Resolve zusätzlich je 4 Frames vor und 3 nach jedem Szenenwechsel
  (`grenzbilder.py`), dort zeigen sich doppelte Captions. Nach dem Render Lautheit, Spitzenpegel und schwarze Frames messen.
- **Nähte messen:** mittlerer Bildunterschied zwischen dem Frame vor und nach einer Naht, verglichen mit den Nachbarbildern davor und
  danach. Ist er mehr als doppelt so groß, das Bild ansehen: Zoomsprung oder echter Take-Schnitt.
- Im Abschluss immer sagen, was nur gemessen und nicht gesehen oder gehört wurde.

## Gesamtexport und Intro-Nachexport (Abiel 07.12., VSL Danke-Seite)

- „Exportiere das ganze Video … falls wir noch Änderungen im Intro machen, exportierst du das Intro und schneidest das so einfach zusammen.“
- Ganzes Video einmal als ProRes-422-Master auf die Platte rendern (Mac hat zu wenig Platz) und den Master liegen lassen; das MP4 kodiert ffmpeg daraus.
- Spätere Änderungen nur im Intro: nur das Intro bis zu einer festen Grenze mitten in einem Sprecher-Take rendern (gleiche Einstellungen) und mit
  dem Rest des alten Masters ab dieser Grenze ohne Neukodierung aneinanderhängen (ffmpeg concat, `inpoint`; ProRes besteht nur aus Einzelbildern,
  darum bildgenau). Danach Bildzahl alt = neu prüfen. Muster: `export_ganz.py`, `intro_einsetzen.py` im VSL-Projekt (Arbeitsdateien).
