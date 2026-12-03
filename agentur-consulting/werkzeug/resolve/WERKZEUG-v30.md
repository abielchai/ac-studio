# Werkzeuge v30: Ads im Stil von „A03 v30“ bauen

Stand 02.12.2026. Die Werkzeuge bauen keine Ad von allein: sie nehmen einem Agenten (oder Abiel) die Handgriffe ab, die bei jeder Ad gleich sind.
Was in die Ad kommt, steht in **einer Datei je Ad: `plan.json`**.

- Skripte: `/Volumes/X10 PRO/Agentur Consulting/02. Ads/Batch Nov 26/Arbeitsdateien/v30_*.py` (im Folgenden ARB). Aufruf immer mit `~/.venvs/ac/bin/python`, im Ordner ARB.
- Bibliothek für HyperFrames: `~/Agentur Consulting/02. Ads/Batch Nov 26/Ads v30/_gemeinsam/stilbau.py`
- Je Ad: Projektordner `~/Agentur Consulting/02. Ads/Batch Nov 26/Ads v30/<Ad>/` (`plan.json`, `stand.json`, `clips/`, `hf_<name>/`),
  Renders für Resolve in `/Volumes/X10 PRO/Agentur Consulting/02. Ads/Batch Nov 26/Grafik/v30/<Ad>/`,
  Probe-Exporte in `~/Agentur Consulting/02. Ads/Batch Nov 26/Export/Probe v30/`, Kontaktbögen in `~/Agentur Consulting/Studio/Ads v30 Proben/<Ad>/`.
- Ads: A01, A02, A04, A05, A06, A07, A08, A09. **A03 ist fertig und wird von keinem Werkzeug angefasst.**
- Fertiges Beispiel zum Abschauen: `Ads v30/_test/baue_test.py` + `Ads v30/_test/plan.json` (Werkzeugtest mit A02, Timeline „ZZ Werkzeugtest v30 (kann weg)“, Probe `Export/Probe v30/_test v30 2117.mp4`, Bögen `Studio/Ads v30 Proben/_test/`).
- Je Ad liegt bereit: `Ads v30/<Ad>/plan.json` (leeres Gerüst), `woerter.txt` (jedes Wort mit Timeline-Bild und Sekunde), `clips/`.

## Begriffe

- **Bild** = Timeline-Bild von „<Ad> v26“, ab 0, 29,97 B/s (`B = 1001/30000` s). **`bis` ist immer ausschließend**: `ab 100, bis 160` = 60 Bilder (100 … 159).
- **Platte** = die ganze gegradete Sprecher-Aufnahme der Ad als eine Datei, `Grafik/v30/<Ad>/platte_<Ad>.mov`. Bild n der Platte = Timeline-Bild n.
  Vollbild (Zoom 1,06), Abiels Grade, Drehung und Distortion von V1 sind eingerechnet; die Lage der v26 (Zoom 1,39 usw.) NICHT: die Kamera macht die Komposition.
  `platte_info.json` daneben: Bildzahl, Gesichtsmitte, Kopf-Oberkante, Kopfbreite (Median aus 5 Bildern; der Sprecher bewegt sich, für eine Szene selbst nachmessen), A-Roll-Stücke, Wortzeit-Datei.
- **Projekt** = Name des Arbeitsordners (Standard = Ad). Mit `--projekt <Name>` arbeitet jedes Werkzeug in `Ads v30/<Name>` und `Grafik/v30/<Name>`, nimmt aber Platte und Wortzeiten der Ad. So ist der Test gebaut (`--projekt _test`).
- **Wortzeiten**: `ARB/schnitt/<Ad> v24.json`, Feld `woerter` (w, s, e in Sekunden). Für **A01 gilt `A01 v19.json`** (ein „A01 v24.json“ gibt es nicht). **A07**: die Timeline ist ab Bild 2011 um 27 Bilder kürzer als die Datei. Beides steckt in `v30_basis.woerter(ad)` -> Liste `{w, a, e}` in Timeline-Bildern; **immer diese Funktion nehmen**, nicht die JSON-Datei selbst.

## Ablauf für eine Ad

```text
1. Platte ist fertig (für alle acht Ads gerendert).               Grafik/v30/<Ad>/platte_<Ad>.mov + platte_info.json
2. Szenen planen: Wörter lesen (v30_basis.woerter), B-Rolls ansehen (v30_brollbild.py).
3. Je Sprecher-Szene:  v30_clip.py <Ad> <name> <ab> <bis>           -> Ads v30/<Ad>/clips/<name>.mp4 (+ _frei.webm)
4. Komposition mit stilbau schreiben, prüfen, rendern               -> Grafik/v30/<Ad>/<name>_a.mov
5. plan.json schreiben (stil, broll, oben, untertitel, sfx)
6. v30_untertitel.py <Ad>     v30_sfx.py <Ad>                        -> untertitel_<Ad>_<HHMM>.mov, sfx_<Ad>_<HHMM>.wav (Namen landen in stand.json)
7. v30_setze.py <Ad> pruefe   dann   v30_setze.py <Ad>               -> Timeline „<Ad> v30“
8. v30_export.py <Ad>                                                -> Probe, Kontaktbögen, pruefung.json. Bögen ANSEHEN.
9. Ändern: Komposition unter NEUEM Dateinamen rendern (…_b.mov), plan.json anpassen, 6–8 wiederholen.
10. Wenn Abiel in der Timeline arbeitet:  v30_setze.py <Ad> sperre "<Grund>"
```

## Die Werkzeuge

| Werkzeug | Aufruf | Resolve? |
|---|---|---|
| Sperre + Verbindung | `import v30_resolve as R` · `with R.sitzung("Zweck") as S:` oder `R.laufe(arbeit, "Zweck")` · Zustand: `python v30_resolve.py` | ja |
| Platte | `python v30_platte.py <Ad> [<Ad> …]` · nur Messung neu: `python v30_platte.py <Ad> info` | ja |
| Clip aus der Platte | `python v30_clip.py <Ad> <name> <ab> <bis> [--ohne-frei] [--projekt P]` | nein |
| B-Roll-Vorschau | `python v30_brollbild.py <datei> <sekunde[,sekunde…]> [mitte_x] [zoom] [--tilt px] [--rahmen 0.85] [--aus ziel.jpg] [--projekt P]` | nein |
| Untertitel | `python v30_untertitel.py <Ad> [--nur-plan] [--projekt P]` | nein |
| Geräusche | `python v30_sfx.py <Ad> [--projekt P]` | nein |
| Timeline bauen | `python v30_setze.py <Ad> [--name "<Timeline>"] [--projekt P]` · nur prüfen: `… <Ad> pruefe` · sperren: `… <Ad> sperre "<Grund>"` | ja (pruefe/sperre: nein) |
| Export + Prüfung | `python v30_export.py <Ad> [--name …] [--projekt P]` · enger Bogen: `… <Ad> bilder <a> <b> [schritt]` · Prüfung wiederholen: `… <Ad> pruefe` | ja (bilder/pruefe: nein) |
| HyperFrames-Bibliothek | `import stilbau as SB` (siehe unten) | nein |

Gemeinsame Helfer: `v30_basis.py` (`Projekt`, `woerter(ad)`, `broll_lage()`, `broll_bild()`, `bildzahl()`, `video_info()`).

### Resolve: immer nur über `v30_resolve`

- **Nie `resolve_verbinden.resolve()` oder `grade26.umgebung()` direkt rufen.** Mehrere Agenten arbeiten parallel; mit Resolve spricht immer nur EIN Prozess.
  `sitzung()` nimmt die Sperre (Verzeichnis `ARB/.v30_sperre`, wartet bis 45 min), stellt sicher, dass Resolve läuft und das Projekt `AC_Ads_Batch_Nov26` geladen ist (sonst `open -a "DaVinci Resolve"` + `LoadProject`), merkt sich aktive Timeline und Seite, stellt beide am Ende wieder her und gibt die Sperre frei.
- `S.r, S.pm, S.p, S.mp, S.root`, `S.tls()` (Name -> Timeline), `S.clips()` (Dateipfad -> MediaPoolItem), `S.ordner("00 Aktuelle Ads", "v30 Grafik", "A05")`, `S.importiere(pfad, *bin)`, `S.rendere(tl, ordner, name, "mov", "ProRes422HQ")`, `S.puls()`.
- `R.laufe(arbeit, "Zweck")` wiederholt `arbeit(S)` bis zu dreimal, wenn Resolve mittendrin abstürzt. Eigene Schritte deshalb so schreiben, dass ein zweiter Lauf den ersten ersetzt.
- **Kurz halten.** Eine Sitzung = ein Schritt (eine Timeline bauen, ein Export). Nichts Langes rechnen, während die Sperre gehalten wird. Bei eigenen langen Schleifen alle paar Minuten `S.puls()`.
- **Hänger** (02.12. erlebt: Resolve antwortet auf nichts mehr, stürzt aber nicht ab; ein Skript-Aufruf blockiert dann für immer): die Wache in `sitzung()` merkt es nach 6 min ohne Lebenszeichen.
  - Nachtbetrieb erlaubt (`python v30_resolve.py nacht <Stunden>`, Datei `ARB/.v30_neustart_erlaubt` mit Ablaufzeit): Resolve wird beendet, neu gestartet, der Schritt wiederholt.
  - sonst: Meldung + `ARB/.v30_resolve_haengt.txt`, das Werkzeug bricht ab, Resolve bleibt unberührt (Abiel könnte ein Fenster offen haben).
  - **`python v30_resolve.py nacht aus`, sobald Abiel wieder an Resolve sitzt.**
- Geschützt (kein Werkzeug löscht oder ändert sie): „A03 v30“, „A03 v30 Basis“, „B-Roll Grade-Master v26“, alle „A0x v2x…“. `v30_setze.py` löscht nur Timelines, die es selbst für dieses Projekt gebaut hat (Liste `timelines` in `stand.json`).

### `v30_platte.py`

Hilfs-Timeline „<Ad> Platte v30 (Hilfe)“ im Bin `00 Aktuelle Ads/v30 Hilfe (Platten)`: je V1-Stück von „<Ad> v26“ derselbe Quellbereich an derselben Stelle, ZoomX/ZoomY 1,06, RotationAngle und Distortion vom V1-Stück, Grade per `CopyGrades`. Ein Render ProRes 422 HQ ohne Ton. Prüft: V1 deckt lückenlos (eine Lücke würde mit dem weiterlaufenden Stück davor gefüllt und in `platte_info.json` unter `luecken` gemeldet; bei den acht Ads gab es keine), Bildzahl = Timeline-Länge. Dauer: 2–7 min je Ad (frisch gestartetes Resolve 2 min, nach einer Stunde Laufzeit 5–6 min). Gesichtslage misst das kleine Programm `ARB/v30_gesicht` (Apple Vision, Quelle `v30_gesicht.swift`), Kopf-Oberkante und -breite kommen aus der Freisteller-Maske.
**Ändert Abiel den Grade der A-Roll in „<Ad> v26“, muss die Platte neu gerendert werden** (und alles, was daraus gerendert ist).

### `v30_clip.py`

Schneidet `ab … bis` aus der Platte: `clips/<name>.mp4` (h264 crf 14, yuv420p, bt709) und `clips/<name>_frei.webm` (VP9 mit Alpha; Personenmaske von Apple Vision je Bild, Programm `A03 Intro v3 Aslani/matte/freisteller`). Die Farbe des Freistellers kommt aus dem mp4 selbst (gemessen: Abweichung 0). Bild 0 des Clips = Timeline-Bild `ab`.
Zeit: ohne Freisteller 13–40 s je 800 Bilder; mit Freisteller ca. 0,4 s je Bild (gemessen: 120 Bilder = 47 s, davon Masken 22 s, VP9 12 s; 900 Bilder ≈ 6 min; langsamer, wenn Resolve gleichzeitig rendert). Freisteller nur für Szenen schneiden, die ihn brauchen. Daneben liegt `<name>.json` (ab, bis).
Die Maske erkennt Personen: Hände und Arme gehören dazu, Laptop und Tisch nicht.

### `v30_brollbild.py` und die Lage der B-Rolls

`mitte_x` (0–1) = waagerechte Mitte des Hochformat-Ausschnitts im Querformat-Bild. `zoom` 1.0 = Bildhöhe füllt 1920 (bei 3840×2160 sieht man dann 1215 von 3840 Pixeln Breite, also 31,6 %); 1.2 = 20 % näher. `tilt_px` schiebt das Bild um so viele Timeline-Pixel nach OBEN (negativ: nach unten) und wirkt nur bei zoom > 1. Werte, die einen schwarzen Rand gäben, werden begrenzt (wird gemeldet).
Eine Formel für beides: `v30_basis.broll_lage(w, h, mitte_x, zoom, tilt_px)` liefert die Resolve-Werte (ZoomX/ZoomY/Pan/Tilt, abgeleitet aus `bau.lage_screen`) und den Ausschnitt in Quell-Pixeln. Das JPG von `v30_brollbild.py` zeigt deshalb genau, was `v30_setze.py` legt: im Test gegen den Export gemessen, ohne Stabilisierung Maßstab 1,000 und Versatz unter 0,5 px, gleiches Quellbild.
**Achtung Stabilisierung:** Resolves `Stabilize()` schneidet danach enger und verschiebt. Im Test (Handkamera, Team DSC_1279) war das Bild im Export **18–19 % näher** und die Bildmitte um ca. 50 px versetzt; ein Kopf am Rand war danach angeschnitten. Deshalb: Ausschnitt mit Luft wählen (`--rahmen 0.85` zeichnet in die Vorschau, was ungefähr übrig bleibt), nach dem Export die Zeile „B-Roll …: im Export +x % näher“ lesen und den Bogen ansehen; bei ruhigen Aufnahmen oder knappem Ausschnitt `"stabil": false`. Die Stärke der Stabilisierung lässt sich über die Skript-Schnittstelle nicht einstellen.
B-Rolls liegen unter `/Volumes/X10 PRO/B-Roll/`. Das Material ist flach und ungegradet: **richtig so, Abiel gradet die B-Rolls selbst.** Abiels Bewertung: `04. B-Roll/B-Roll-Bewertung.md`, Marken in `~/Agentur Consulting/AC Studio/daten`. `2026-10 Team DSC_1262.MOV` zeigt bei 20 s das Logo eines Mitbewerbers; DSC_1264–1276 nie nehmen.

### `v30_untertitel.py`

Zeilenbau wie `captions27.py`, Wort-Hervorhebung wie `captions31.py`: SF Pro Semibold 50 px, eine Zeile bis 26 Zeichen, kein Schatten, die Zeile steht und wechselt hart; das gesprochene Wort wird hell. Ein Wort gehört zu dem Bereich, in dem es beginnt; eine Zeile endet spätestens an der Bereichsgrenze. Außerhalb der Bereiche: keine Untertitel (dort trägt die Schrift der Komposition).
`--nur-plan` druckt die Zeilen, ohne zu rendern (Umbrüche prüfen). Ausgabe ProRes 4444 über die ganze Länge, ca. 2 min. Im Test am Export gemessen: 1568 Wort-Proben genau am Wortbeginn (Bild davor grau, ab dem Bild hell), kein Fehler. Jeder Lauf bekommt einen neuen Dateinamen (`untertitel_<Ad>_<HHMM>.mov`), der Name steht danach in `stand.json`.
Höhe `y` = Mitte der Zeile. Bewährt in A03: am Sprecher 1040 (auf dem Shirt; 980/920, wenn Hände dahinter liegen), über B-Roll bis 1240, auf heller Fläche „dunkel“. Kontrast wird NICHT gemessen: am Kontaktbogen ansehen. Einen „dunkel“-Bereich erst beginnen lassen, wenn die helle Fläche an der Stelle wirklich steht (im Test fuhr die Fläche 6 Bilder später über die Zeile: so lange war die Zeile auf dem dunklen Bild kaum lesbar). Nach jeder Änderung der Bereiche neu laufen lassen: `v30_setze.py` merkt, wenn Datei und Plan nicht mehr zusammenpassen, und bricht ab.

### `v30_sfx.py`

Legt nur vorhandene ElevenLabs-Dateien (`A03 Intro v3 Aslani/sfx/roh/`), erzeugt nichts. Arten und Pegel wie `alles30b.py`:

| art | Datei | Spitze | wofür |
|---|---|---|---|
| `klick` | klick_b | −22 dB | Wort/kleines Teil erscheint; Hochpass 300 Hz |
| `klick_hart` | klick_hart_c | −22 dB | harter Tick (Strich, Haken) |
| `pop` | pop_trocken | −19 dB | Karte, Etikett, Symbol |
| `schlag` | schlag_punch + klick_hart_c | −13 dB | großes Schlüsselwort setzt sich |
| `whoosh` | whoosh_klar | −21 dB | Kamerafahrt, Fläche fährt; beginnt 0,07 s vor dem Bild |
| `morph` | morph2_c | −21 dB | Wort/Form verwandelt sich |
| `morph_gross` | morph2_a | −22 dB | große Fläche kommt oder geht (Whiteboard) |

`pegel` (optional) = Spitze in dBFS statt des Standards. Tonhöhe und Seite kommen fest aus der Bildnummer (kein Zufall). Gesamtlautstärke 0,4 ist eingerechnet (Abiel: „viel, viel leiser“); A03 liegt bei etwa −38 LUFS. Gedruckt werden Spitze, LUFS, Frequenzbänder. **Gehört hat es niemand.**

### `v30_setze.py`

Prüft zuerst den Plan (ohne Resolve) und bricht bei Fehlern mit einer Liste ab:
- `stil` + `broll` zusammen decken 0 … Länge lückenlos (B-Roll liegt über Stil und darf überlappen; eine Lücke ohne beides ist ein Fehler, dort käme die alte Lage der v26 durch)
- keine Überlappung innerhalb einer Spur · jede Datei existiert, ist 1080×1920 mit 29,97 B/s und lang genug · B-Roll-Quelle lang genug
- Untertitel-/Geräusch-Datei vorhanden, wenn der Plan welche verlangt, und aus genau den Bereichen/Ereignissen gerechnet, die jetzt im Plan stehen (sonst: Werkzeug neu laufen lassen)
- eine Datei, die schon einmal eingesetzt war und danach NEU gerendert wurde, ist ein Fehler: Resolve zeigt unter dem alten Namen die alte Fassung -> neuer Name

Dann: Duplikat von „<Ad> v26“ im Bin `00 Aktuelle Ads`; alte Spuren V2 … (B-Roll, Belege, AC Captions, abgelegt) aus (Spur aus und Clips aus, nichts gelöscht), V1 bleibt an; Tonspur „Klicks“ aus, Stimme und Musik bleiben. Neue Spuren von unten: „v30 Stil“, „v30 B-Roll (ungegradet)“, „v30 Oben (Alpha)“, „v30 Untertitel“, Ton „v30 Geräusche (ElevenLabs)“. Grafik landet im Bin `00 Aktuelle Ads/v30 Grafik/<Projekt>`.
B-Rolls: Original aus dem Medienpool (wird nach „06 B-Roll“ importiert, falls es fehlt), ohne Grade (kommt einer mit, wird er zurückgesetzt und gemeldet), Lage nach `broll_lage`, danach `Stabilize()` (Fehler werden nur gemeldet; `"stabil": false` im Plan lässt es weg).
Wiederholbar: Eine vorhandene „<Ad> v30“ wird gelöscht und neu gebaut, **solange es `Ads v30/<Ad>/GESPERRT.txt` nicht gibt**. Alles, was jemand von Hand in der Timeline geändert hat, ist nach einem neuen Lauf weg: deshalb sperren, sobald Abiel darin arbeitet.
Am Ende `SaveProject()` und eine Zusammenfassung (Spuren, Clips mit ab/bis); dieselbe Liste steht in `stand.json` unter `spuren`. Dauer: 10–15 s (plus Wartezeit auf die Sperre).

### `v30_export.py`

Export H.264 12000 kbit/s + AAC nach `Export/Probe v30/<Projekt> v30 <HHMM>.mp4` (alte Proben bleiben liegen). Danach:
- Messung: Bildzahl = Soll, Schwarzbilder (blackdetect), LUFS und Spitze
- Kontaktbögen: alle 15 Bilder ein Bild, 12 je Bogen, mit Bildnummer und Sekunde: `Studio/Ads v30 Proben/<Projekt>/bogen_<von>-<bis>.jpg` (alte Bögen werden ersetzt)
- Nahtprüfung wie `naht27.py` -> `pruefung.json`: Shots von 1–3 Bildern („Blitzer“), Schnitte ohne Clipgrenze laut plan.json, Sprünge im Bild ohne Schnitt (Zoom-/Lage-Sprung), Standbild-Strecken; dazu je Clipgrenze der Nahtwert „Unterschied an der Naht / daneben“ (160×284 Grau, 0–255): nahtlos, wenn beide etwa gleich sind (im Test 1,5/1,6 bei durchlaufender Kamera, 30–73 an harten Schnitten), „S“ = harter Schnitt
- B-Roll-Prüfung: je B-Roll das mittlere Bild im Export gegen den vorhergesagten Ausschnitt (ECC): „Ausschnitt wie in der Vorschau“ oder „im Export +x % näher, Bildmitte um … px verschoben“
- `bilder <a> <b> [schritt]`: enger Bogen eines Bereichs aus dem letzten Export (`bereich_<a>-<b>.jpg`), z. B. um einen Übergang Bild für Bild anzusehen

Dauer: Export 15–40 s, Prüfung und Bögen ca. 1 min.

Schneidet ein Stil-Render in sich (z. B. Whiteboard im selben Render), meldet die Prüfung „Schnitt ohne Clipgrenze“. Solche gewollten Schnitte in plan.json unter `"schnitte_innen": [bild, …]` eintragen.
**Die Prüfung sieht nur Einzelbilder. Bewegung und Ton hat damit niemand beurteilt: das in der Abgabe sagen.**

## plan.json

```json
{
  "ad": "A05",
  "stil": [
    {"datei": "intro_a.mov", "ab": 0,    "bis": 240},
    {"datei": "k1_b.mov",    "ab": 240,  "bis": 655},
    {"datei": "s2_a.mov",    "ab": 655,  "bis": 2755, "ab_datei": 0}
  ],
  "broll": [
    {"datei": "/Volumes/X10 PRO/B-Roll/2026-10 Team DSC_1288.MOV", "quelle_ab_s": 8.6,
     "ab": 700, "bis": 770, "mitte_x": 0.62, "zoom": 1.0, "tilt_px": 0, "stabil": true}
  ],
  "oben": [
    {"datei": "t1_a.mov", "ab": 980, "bis": 1240}
  ],
  "untertitel": [
    {"ab": 240,  "bis": 980,  "art": "hell",   "y": 1040},
    {"ab": 1240, "bis": 2755, "art": "hell",   "y": 1040}
  ],
  "sfx": [
    {"bild": 12,  "art": "whoosh"},
    {"bild": 31,  "art": "schlag", "pegel": -15},
    {"bild": 982, "art": "morph_gross"}
  ],
  "schnitte_innen": [120]
}
```

| Feld | Bedeutung |
|---|---|
| `stil` | deckende Renders (ProRes 422 HQ), Spur „v30 Stil“. `datei` relativ zu `Grafik/v30/<Projekt>/` (absolut geht auch). `ab_datei` (optional, Standard 0): erstes benutztes Bild in der Datei |
| `broll` | Original-B-Roll (absoluter Pfad), Spur „v30 B-Roll (ungegradet)“ ÜBER Stil. `quelle_ab_s` = Stelle im Original in Sekunden. `mitte_x` (0.5), `zoom` (1.0), `tilt_px` (0), `stabil` (true) optional |
| `oben` | ProRes 4444 mit Alpha (Whiteboard, Flächen, Schrift über B-Roll), Spur „v30 Oben (Alpha)“ über B-Roll |
| `untertitel` | Bereiche `{ab, bis, art: "hell"\|"dunkel", y}`; nur dort gibt es Untertitel |
| `sfx` | Ereignisse `{bild, art, pegel?}` |
| `schnitte_innen` | optional: gewollte Schnitte innerhalb eines Stil-Renders (nur für die Nahtprüfung) |
| `untertitel_datei`, `sfx_datei` | optional: bestimmte Datei erzwingen. Sonst gilt, was `v30_untertitel.py`/`v30_sfx.py` zuletzt in `stand.json` geschrieben haben |

`stand.json` schreibt nur das Werkzeug (Untertitel-/Geräusch-Datei, Zeilen, gebaute Timelines, Spuren, importierte Dateien, letzter Export). `plan.json` gehört dem, der die Ad baut.

Reihenfolge der Ebenen im Bild, von hinten nach vorn: A-Roll V1 (nie sichtbar, weil Stil + B-Roll alles decken) · Stil · B-Roll · Oben · Untertitel.

## stilbau.py

```python
import sys, os, json
sys.path.insert(0, os.path.expanduser("~/Agentur Consulting/02. Ads/Batch Nov 26/Ads v30/_gemeinsam"))
sys.path.insert(0, "/Volumes/X10 PRO/Agentur Consulting/02. Ads/Batch Nov 26/Arbeitsdateien")
import stilbau as SB, v30_basis as G
P = G.Projekt("A05").anlegen(); INFO = json.load(open(P.platte_info)); FX, FY = INFO["gesicht_mitte"]

N = 120                                    # Bilder
js = f'''    tl.fromTo("#welt", {{ ...L(1.20, {FX}, {FY}, 540, 760), transformOrigin: "540px 960px" }}, {{ ...L(1.42, {FX}, {FY}, 540, 900), duration: {N} * B, ease: WEICH }}, 0);'''
hf = SB.schreibe(os.path.join(P.ordner, "hf_k1"), SB.sprecher_seite(N, css="…", html="…", js=js), clips="k1")   # clips/k1.mp4 + k1_frei.webm
print(SB.pruefe(hf))                       # Liste von Befunden (leer = nichts)
SB.bilder(hf, [0.5, 2.0, 3.9])             # Standbilder nach hf_k1/snap/
SB.rendere(hf, os.path.join(P.grafik, "k1_a.mov"))                # deckend, ProRes 422 HQ
SB.rendere(hf2, os.path.join(P.grafik, "t1_a.mov"), alpha=True)   # ProRes 4444 mit Alpha
```

- `B` (ein Bild in s), `SF`, `NY` (Schriftdateien), `VERLAUF`, `breite(text, px, datei, gewicht, sperr)` (Textbreite zum Andocken)
- `kopf(dauer)`: Seitenanfang bis in den offenen `<style>` (Schriften „SF Pro AC“/„New York AC“, Farben `--akzent #3D8BFF`, `--hell`, `--tinte`, `--blatt`, `#welt`, `#hinten`, `#vorn`, `#dunkel`)
- `JS_KOPF`: `B`, `bezier()`, **`WEICH`** = cubic-bezier(0.3, 0, 0, 1), **`FAHRT`** = cubic-bezier(0.5, 0, 0.15, 1), `tl` (pausierte GSAP-Timeline), **`L(s, fx, fy, tx, ty, r)`** = Kameralage: Größe s, der Punkt fx/fy der Aufnahme landet auf dem Bildpunkt tx/ty, **`schmier(sel, "mbw", t, d, sx, sy, spitze)`** = Bewegungsunschärfe nur während einer schnellen Fahrt
- `sprecher_seite(bilder, css, html, js, frei=True, svg, grund)`: fertige Seite mit `#welt` (Kamera) > `#hinten` (Aufnahme), `#dunkel`, `#vorn` (Freisteller), `#schrift` (liegt in der Welt, fährt mit)
- `flaechen_seite(bilder, css, html, js)`: Seite ohne Video mit durchsichtigem Grund, `#blatt` > `#flaeche` (für `alpha=True`)
- `schreibe(projektordner, seite, clips=…)`: legt Schriften, hyperframes.json, package.json, meta.json (aus `A03 Intro v3 Aslani/hf`) und index.html an. `clips="k1"` nimmt `../clips/k1.mp4` (+ `_frei.webm`) als `assets/sprecher.mp4` / `assets/sprecher_frei.webm`; `clips={"name.mp4": "/pfad"}` oder eine Liste kopiert beliebige Dateien nach `assets/`
- `rendere(projektordner, ziel.mov, alpha=False)` -> Bildzahl · `bilder(projektordner, [sekunden])` -> PNG-Pfade · `pruefe(projektordner)` -> Liste `{art, stufe, code, zeit, wo, text}`

Eigene Seiten (ohne `sprecher_seite`) gehen genauso: `kopf()` + eigenes CSS/HTML + `JS_KOPF`, am Ende `window.__timelines["main"] = tl; tl.seek(0);`. Vorlagen mit vollem Inhalt: `A03 Stil v30/sprecher31b.py` (Sprecher-Moment), `A03 Stil v30/tafel30.py` (Whiteboard mit Kamerafahrten und nachträglicher Bewegungsunschärfe). Nur lesen, nicht ändern.

Zeiten: HyperFrames rendert 6–8 Bilder je Sekunde (gemessen: 120 Bilder ≈ 19 s, 2487 Bilder in drei Stücken ≈ 5 min) und lässt je Benutzerkonto nur EINEN Render zugleich laufen; weitere warten von selbst. Bei acht parallelen Agenten ist das der Engpass: lange Sprecher-Strecken ohne Schrift in wenige große Stücke legen, nicht in viele kleine. `pruefe` ≈ 15 s, `bilder` ≈ 10 s.
Gemessen im Test: ein Sprecher-Stück aus `sprecher_seite` liegt im Export bildgenau und unverzerrt auf der Platte (Maßstab 1,000, Versatz 0,1 px, Farbabweichung 1,3 von 255).

## Stolperfallen

- **Resolve hängt manchmal** (siehe oben, Wache). Wer ein Werkzeug „hängen“ sieht: `python v30_resolve.py` zeigt, wer die Sperre hält und seit wann; in `ARB/.v30_resolve_haengt.txt` steht, was die Wache getan hat. Nie selbst ein zweites Skript an Resolve schicken.
- **Platz auf der SSD:** X10 PRO hatte nach Platten und Test noch 69 GB frei (01.12., 21:25). Ein deckender Render kostet etwa 0,7 MB je Bild (ganze Ad ≈ 2 GB), Untertitel 0,2 GB je Fassung. Weil jede Fassung einen neuen Namen bekommt, überholte eigene Fassungen, die in keiner Timeline mehr liegen, in Python löschen (`v30_basis.loesche_eigene(pfad)`); vor großen Renders `df -h "/Volumes/X10 PRO"`.
- **Neue Fassung = neuer Dateiname.** Resolve zeigt eine neu gerenderte Datei unter altem Namen weiter in der alten Fassung. `v30_setze.py` bricht deshalb ab, wenn eine schon eingesetzte Datei verändert wurde.
- `AppendToTimeline` legt in die AKTIVE Timeline und liefert auf belegter Stelle ein Objekt, legt aber nichts: die Werkzeuge prüfen Start und Ende jedes Clips.
- `GetIsTrackEnabled` stimmt nur für die aktive Timeline. `SetClipEnabled(False)` hält manchmal erst beim zweiten Aufruf (das Werkzeug ruft zweimal und prüft).
- `rm` mit Shell-Variablen wird vom System blockiert: in Python löschen (`os.remove`), nur eigene Dateien (`v30_basis.loesche_eigene`).
- Die Platte zu durchzählen dauert 40 s (1,5–2 GB auf der SSD): Bildzahl aus `platte_info.json` nehmen (`Projekt.laenge()`).
- HyperFrames' eingebautes `data-motion-blur` erfasst Video nicht (in A03 probiert): `schmier()` nehmen.
- Farbe: mp4 und Freisteller sind bt709 markiert; nie einen Umweg über RGB-Bilder bauen (kostet rund 2 Helligkeitsstufen, der Freisteller wäre dunkler als die Aufnahme).
- Das `check` von HyperFrames meldet Schrift außerhalb der „safe zone“ und überlappende Schrift als Warnung: Hinweise, kein Urteil. Standbilder ansehen.
- Kein Werkzeug ruft bezahlte Dienste. Nichts hochladen.

## Stilregeln in Kürze (voll und maßgeblich: `Ads v30/STILREGELN.md`; dazu Plugin `agentur-consulting`, Skills `grundlagen` und `ad`)

Eine weiche Kurve für alles (WEICH), Hauptbewegungen 26–36 Bilder, Deckkraft getrennt und kürzer · Bewegungsunschärfe nur in schnellen Fahrten · Schrift nie hinter dem Kopf · nicht alles Kleine animieren, nichts ohne Grund · nie zwei gleiche Shots hintereinander, Talking Head nie nur kurz · Einblendung muss zum Satz passen, keine Textfolien · Screenshots ganz und nicht zu perfekt · B-Rolls grade Abiel selbst · Geräusche nur von ElevenLabs, leise.
