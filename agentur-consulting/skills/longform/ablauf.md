# Longform: Einzelheiten zum Ablauf

Alle Werte gemessen an YouTube 01 (A-Roll Nikon `DSC_1385.MOV`, 3840x2160, HEVC 10 Bit, 29,97 fps, N-Log, Abendlicht;
Ton aus einem CleanShot-Screenrecording). Was Abiel und Auftraggeber wollen, steht im Stilbuch, nicht hier.

## Material und Synchronität

- Zeitbasis ist die Kamera: 30000/1001. Ein Stück im Schnitt = ganze Kamerabilder, der Ton wird passend dazu geholt.
- `sync.py`: Hüllkurven mit 200 Werten je Sekunde, Kreuzkorrelation. YouTube 01: Screenrecording 41,055 s vor der Kamera,
  Güte 0,85 bei zweitbestem Wert 0,26. Später feiner gemessen 41,0587 s, Drift −2,4 µs je s (`versatz.json`).
  Ein zweites Screenrecording passte zu keiner Stelle (Güte 0,16): nicht verwenden.
- Lippensynchronität (`pruef_sync.py`): Kameraton gegen eingesetzten Ton, unter 17 ms (halbes Bild) ist gut; YouTube 01 höchstens 11 ms.
- Läuft Bild und Ton gegen Ende auseinander: je Stück messen, bevor etwas geändert wird.

## Rohschnitt (`plan.py`)

- `TAKES`: (erste Wörter, letzte Wörter, frühester Beginn in Screen-Sekunden). Pausen ab 0,65 s werden auf 0,38 s gekürzt.
- Ein Take reicht nie näher als 0,03 s an das Nachbarwort: sonst hört man Wortreste des verworfenen Anlaufs.
- Enge Kanten (Nachbarwort näher als 0,1 s): 26 ms Tonblende statt 10 ms.
- `plan.py ton`: −14,0 LUFS, True Peak −1,5 dB. `plan.py proxy`: Vorschau-A-Roll in 60-s-Stücken, nur Platzhalterfarbe.
- `pruef_ton.py` (faster-whisper `small`, nur CPU): für 22 min etwa 10 min. Meldet Abweichungen an Schnittstellen.

## Inhalte und Grafik

- `folien.py`: je Visual `m` (Modus: split = Folie neben dem Sprecher, betont = großer Text, karte = Kapitel, broll), `von`/`bis` als
  Wörter oder `+Sekunden`, `h` als HTML mit `@[Wörter]` je Element. Anker in Sprechreihenfolge.
- Layout-Regeln in `grafik.py`: Fahrt ist fertig, bevor Text kommt; Text ist weg, bevor ein harter Lagewechsel kommt; Lücken unter
  1,6 s zwischen zwei Visuals werden nicht mit „nur Sprecher“ gefüllt; liegt ein Schnitt bis 1,6 s vor oder 0,7 s nach einem Einsatz,
  fällt der Einsatz auf den Schnitt. Am Ende druckt `grafik.py` eine „Ablaufprüfung“ und eine „Lageprüfung“: beide müssen grün sein.
- B-Rolls decken nahe Schnitte ab: `DECKEN` = 0,4 s vor und nach dem Schnitt (`ordne()`).
- Gestaffelte Zeilen in GSAP: alle Teile vorher auf den Anfangszustand setzen, sonst stehen spätere Zeilen kurz voll im Bild.
- Website-Animationen (Mux-Videos der Startseite) lädt `website_videos.py` aus dem Projekt; Case-Videos von `/cases` liegen als Mux 1080p.

### Grafik-Ebene für Resolve

1. `OVERLAY_ZIEL=<Ordner> python grafik.py` schreibt eine durchsichtige Komposition (nur Grafik).
2. `npx hyperframes@0.9.13 render -c overlay.html --format png-sequence --fps 30000/1001 -o <Ordner>` (22 min: 30 min Aufnahme,
   20 min Schreiben). Bleibt der Prozess danach hängen: Bilder liegen vollständig in `.<name>.hf-transaction-…`; Prozess beenden,
   Ordner von Hand verschieben, Zwischenbilder `hf-render-*` im TEMP löschen.
3. Selbst kodieren: `ffmpeg … -c:v prores_ks -profile:v 4444 -pix_fmt yuva444p10le -q:v 15`. Ergebnis YouTube 01: 21 GB, 39.048 Bilder.
- Nie `--format mov` (fest 232 Mbit/s, 36 GB für 22 min). `--start/--end` bereitet trotzdem das ganze Video vor: für Teil-Render eine
  gekürzte Kopie der `index.html` in eigenem Ordner.
- Ganzer MP4-Render: `HF_DE_STALL_MS=3600000`, sonst bricht der Wächter im Kodier-Nachlauf nach 5 min ab. 4 Worker, TEMP auf der SSD;
  Resolve oder Whisper nebenher bremsen auf ein Viertel.
- Was einen freigestellten Sprecher braucht (Kartenwand hinter Sprecher), ist nicht in der Grafik-Ebene: eigener Alpha-Clip, das Loch in
  Sprecherform schneidet ffmpeg aus der Maske (`WAND_ZIEL`, Ausschnitt = Lage des A-Roll-Clips).

## Ton

- Musik: ein Bett aus Stücken je Kapitel (Hook, Punkt 1 bis 4, Schluss); Wechsel an der Kapitelkarte, altes Stück 4,5 s aus, neues 3 s
  ein. Stücke über 5 min (Grenze je ElevenLabs-Aufruf) mit 10 s Überblendung aus demselben Stück verlängern. Jedes Stück bei 120–250 Hz
  entlasten (Grundton der Stimme) und im Pegel ebnen.
- Pegel im Mix YouTube 01: Musik im Hook −28 LUFS, danach −36 (Puls-Stücke −37), an der Karte −31,5, Schluss −30. Geräusche −35 bis −46 LUFS
  je Stück. Mix gesamt −14,0 LUFS, Spitze unter −1 dBFS (sonst Limiter oder Stimme −0,5 dB). Kein Sprung über etwa 6 dB in 0,5 s.
- Geräusche nach Regeln statt nach Zeiten (`ton_v2.py`): Folien ohne Geräusch; Kapitelkarte ein weicher Akzent; B-Roll nur am Beginn
  einer Gruppe und frühestens 45 s nach dem letzten (im Hook 5 s); Montage-Schnitte nur im Hook ein leiser Tick; Mindestabstand 1,5 s;
  nie einer der letzten zwei Klänge. Ergebnis YouTube 01: 37 statt 86 Geräusche.
- Neue Geräusche messen: Anteil unter 60 Hz. Die ersten Whooshes hatten 97 % ihrer Energie dort (das „Boom“). Aufbereiten mit
  Hochpass 80–250 Hz, weichen Blenden, Spitze −6 dBFS.
- Pegel in Resolve: die API setzt keine Clip-Lautstärke für einzelne Clips beim Bau; Pegel in die WAVs einrechnen. Später geht
  `SetProperty("AudioVolume", dB)` am Clip (Resolve 21.1).

## Resolve-Timeline

- Projekt 1920x1080, 29,97, lokale Datenbank. Timeline beginnt bei Bild 108000.
- Spuren (`resolve_bau.py`): V1 A-Roll (an den Lage-Abschnitten geteilt, Zoom/Lage je Abschnitt, Abiels A-Roll-Grade aus einer `.drx`),
  V2 B-Roll (Originalclips an der gewählten Stelle, ungegradet, ohne Zoom), V3/V4 Sonderspuren (Kartenwand, Sneak Peek), V5 Grafik
  (ProRes 4444), A1 Stimme, A2 Musik, A3+ Geräusche. Marker mit Dauer und Text: blau Folie, gelb Betonung, lila Kapitelkarte.
- 50-fps-Clips: Quellbilder aufrunden, sonst fehlt ein Bild. `GetSourceStartFrame` zeigt manchmal ein Bild zu wenig, `GetLeftOffset` stimmt.
- `resolve_fahrten.py`: Die ganze Fahrt liegt in dem A-Roll-Clip, dessen Bild den Rahmen füllt; ein Fusion-Transform „SprecherFahrt“ mit
  Zeit-Ausdruck, weich an- und abbremsend, Ränder gespiegelt. Dafür werden die betroffenen Clips neu gelegt, Grade vom ersten A-Roll-Clip
  kopiert. Fallen: negative Zahlen im Ausdruck klammern (`--` ist in Lua ein Kommentar); ein relativer Transform in einem Clip, der den
  Rahmen nicht füllt, zeigt einen schwarzen Rand. Fahrten unter B-Rolls werden übersprungen.
- Fusion-Effekte nicht unter `comp.Lock()` bauen: Resolve zeigt sonst den rohen Clip, bis sich im Effekt etwas ändert.
- Prüfung nach dem Bau: alle Clips an Position, Dauer und Quellstelle wie im Plan, A-Roll lückenlos, Ende = Bildzahl des Plans.

## Änderungen an Ort und Stelle

1. Sicherung: `tl.Export(<Arbeitsdateien>/Sicherung <Timeline> vor <Änderung> (<Datum>).drt, r.EXPORT_DRT)`.
2. Abdruck vorher (`abdruck.py`), Änderung, Abdruck nachher; nur die geplanten Unterschiede dürfen auftauchen.
3. Clip tauschen: nur diesen einen mit `DeleteClips([clip], False)` entfernen oder abschalten, neue Teile mit `AppendToTimeline` an die
   Stelle setzen. B-Roll an andere Stelle versetzen: Kopie mit `CopyGrades` und gleichen Lage-Werten, Original bleibt.
4. Projekt nicht per Skript speichern, wenn Abiel offen arbeitet; was geändert wurde, in die NOTIZEN.md.

## Sneak Peek im Intro (`peek_bau.py`, `peek_legen.py`)

- Quelle: ein fertiger Export mit Grafik. 3 bis 6 Momente (YouTube 01: fünf, je 0,7 s = 22 Bilder sichtbar, je 7 Bilder Fleisch).
- Ausschnitt auf 78 % verkleinert (1498x842), Ecken 30 px; Hintergrund = dasselbe Bild vergrößert, unscharf, halb so hell; bläulicher Glow.
  ProRes 422 HQ, 36 Bilder je Moment. Eigene Spur „Sneak Peek“; die B-Rolls darunter bleiben verdeckt liegen.

## B-Roll-Kontrolle (Abiel prüft alle B-Rolls mit seinem Grade)

`python abdruck.py kontrolle_abdruck.json` → `python kontrolle_render.py` (im Ordner mit `jetzt.json`; alte Clips im Zielordner vorher
löschen) → MOV mit ffmpeg nach MP4 (x264 crf 15, aac) → `python kontrolle_daten.py`. Je Stelle 2 s Sprecher davor, 1,5 s danach,
Ton der Timeline. Render als ProRes 422 (H.264 aus der API kommt mit nur 7 Mbit/s).

## Rechner

- Mac: Python `~/.venvs/ac/bin/python`, ffmpeg über Homebrew. Resolve-Skripte brauchen `RESOLVE_SCRIPT_API` und `RESOLVE_SCRIPT_LIB`
  (Mac-Werte stehen im Kopf von `werkzeug/shortform/reels_render.py`).
- Fehlt ein Clip nach dem Umzug (Windows-Pfad), mit `RelinkClips` je Ordner auf die SSD umhängen (Muster `reels_render.py verbinden`).
- Große Zwischendateien auf die SSD, nicht auf die interne Platte.
