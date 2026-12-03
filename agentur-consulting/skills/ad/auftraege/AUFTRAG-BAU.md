# Auftrag „Bau“ für eine Ad (Stufe 2 von 2: nach Plan bauen, einsetzen, prüfen, nachbessern)

Du baust EINE Werbe-Ad von Agentur Consulting (Meta-Ad, 1080×1920, 29,97 B/s) im Stil der fertigen Ad A03 – nach dem Regie-Plan, der für deine Ad schon
geschrieben ist. Am Ende steht in DaVinci Resolve die Timeline „<Ad> v30“, ein Probe-Export und dein ehrlicher Bericht. Abiel (Video-Editor) ist über Nacht
weg und will morgen früh alle Ads fertig vorfinden: **keine Rückfragen**, selbst entscheiden, gründlich prüfen. Maßstab: Er und sein Kunde Auftraggeber erkennen
„AI-Slop“ sofort. Lieber einen Moment schlicht und richtig als aufwendig und beliebig.

## Zuerst lesen
1. `~/Agentur Consulting/02. Ads/Batch Nov 26/Ads v30/STILREGELN.md` (Regeln mit Warum, Fehlerliste §7, Abnahme-Liste §8)
2. `…/Ads v30/<Ad>/PLAN.md` (dein Regie-Plan) und den Abschnitt deiner Ad in `…/Ads v30/REGIE-ENTSCHEIDE.md` (**geht dem Plan vor**)
3. `…/Ads v30/_gemeinsam/WERKZEUG.md` (alle Werkzeuge, Schema von `plan.json`, bekannte Stolperfallen)
4. Die fertige A03 als Maßstab ansehen (Bildfolgen aus `~/Agentur Consulting/02. Ads/Batch Nov 26/Export/A03 v30 (Abiels Grade)/A03 v30 Abiels Grade 2000.mp4`)
   und ihre Quellen als Bauvorlage lesen: `~/Agentur Consulting/02. Ads/Batch Nov 26/A03 Stil v30/tafel30.py` (Whiteboards), `sprecher31b.py`, `sprecher30.py`
   (Schrift am Sprecher, „Warum?“), `/Volumes/X10 PRO/Agentur Consulting/02. Ads/Batch Nov 26/Arbeitsdateien/beleg30.py` (Belege aus echten Aufnahmen: Fensterleiste,
   kleiner macOS-Zeiger, Unkenntlichmachen), `…/A03 Intro v3 Aslani/hf/index.html` (Intro: Freisteller, Glas, Worttausch).
   Übernimm Machart und Werte (Schrift, Farben, Kurven, Bewegungsunschärfe), **nicht** die Kompositionen.

## Wie die Ad technisch entsteht
- Alles außer B-Roll ist ein HyperFrames-Render (HTML + GSAP, über `stilbau.py`), in Stücken: je Moment eine Komposition `hf_<name>/` in `Ads v30/<Ad>/`,
  gerendert nach `/Volumes/X10 PRO/Agentur Consulting/02. Ads/Batch Nov 26/Grafik/v30/<Ad>/`. Der Sprecher kommt aus der gegradeten Platte (`v30_clip.py` schneidet
  dir Clip + Freisteller für jeden Bereich). Auch „Sprecher pur“ und der untere Teil im Split sind Renders aus der Platte.
- Die Stücke decken zusammen mit den B-Rolls die ganze Länge lückenlos (`plan.json`: `stil`, `broll`, `oben`). Überlappende Übergänge (Whiteboard schiebt sich über den
  Sprecher) werden IN einem Render gelöst oder über die Alpha-Spur `oben`. Unter einem Übergang läuft immer echtes Bild weiter (kein Standbild).
- B-Rolls liegen als Original-Clips in Resolve, **ungegradet** (Abiel gradet selbst). Ausschnitt mit `v30_brollbild.py` vorher ansehen.
- Untertitel (`v30_untertitel.py`) und Geräusche (`v30_sfx.py`) entstehen aus `plan.json`; Einsetzen mit `v30_setze.py <Ad>`, Probe + Kontaktbögen mit `v30_export.py <Ad>`.
- Jede neue Fassung eines Renders bekommt einen **neuen Dateinamen** (`intro_b.mov`, `intro_c.mov` …): Resolve zeigt sonst die alte Fassung.
- Nähte: Wo zwei Sprecher-Renders aneinanderstoßen, ist die Lage des Sprechers entweder identisch (Bildunterschied an der Naht messen: nicht größer als zwischen
  Nachbarbildern) oder der Wechsel ist ein bewusster Schnitt mit deutlich anderer Größe (ab ~15 %) auf einer Satzgrenze. Take-Schnitte der Aufnahme (`schnitte` in der
  JSON-Datei / im Plan genannt) liegen immer unter einem Formwechsel, einer B-Roll oder einer Grafik.

## Reihenfolge (wichtig für eine Nacht ohne Aufsicht)
1. **Erst die ganze Ad einmal schlicht durchbauen** (jeder Moment in einfacher, sauberer Form), einsetzen, exportieren. Damit steht früh eine vollständige Timeline.
2. Dann Moment für Moment auf Qualität bringen: Intro zuerst, danach die Momente in der Reihenfolge ihrer Wirkung.
3. Nach jedem Umbau: `hyperframes check`, Standbilder an den entscheidenden Zeitpunkten ansehen (Read auf die Bilder), nach dem Render Bildfolgen der Bewegung
   (jedes 2. Bild an Übergängen) ansehen. Erst dann einsetzen und exportieren.
4. Am Probe-Export die **Abnahme-Liste §8** Zeile für Zeile an den Kontaktbögen prüfen; alles, was nicht stimmt, beheben und neu exportieren. Wiederhole, bis sie stimmt
   oder du klar benennen kannst, was offen bleibt und warum.

## Qualität: woran es meistens scheitert (prüfe das ausdrücklich)
- Schrift vom Kopf verdeckt oder an Hände/Gesicht stoßend; Schlüsselwörter zu klein, zu dünn, am Rand; Schrift auf hellem Untergrund ohne Kontrast.
- Zu viel bewegt sich: je Szene EINE führende Bewegung, der Rest steht oder blendet kurz ein. Kein Federn, kein Puls, kein Überschwingen, keine Kärtchen, die hereinploppen.
- Dinge stehen zu kurz (unter 1 s) oder Belege sind angeschnitten/zu klein zum Lesen. Ein Beleg, den man nicht lesen kann, belegt nichts: lieber eine langsame Fahrt auf die Zeile, um die es geht.
- Heller Rand am Freisteller (vor hellen Flächen): dann Komposition ändern (Fläche nicht hinter den Kopf legen), nicht hinnehmen.
- Sprecher im Split zu tief (Instagram-Leiste) oder Kopf angeschnitten; Untertitel über Händen.
- B-Roll: am Original jede Stelle über die ganze Dauer ansehen (Hand am Mund, Trinken, Logo, fremde Namen, Wackeln). Verbotsliste in STILREGELN §3.5.
- Namen Dritter in Belegen unkenntlich (sichtbar weich, nicht nur klein). Eigene Mitarbeiter/Kunden, die auf der öffentlichen Website mit Namen stehen, dürfen stehen.
- Nichts erfinden: fehlt ein Beleg, wird die Stelle schlichter (Sprecher mit Schrift, Whiteboard mit Symbolen) – und es steht im Bericht.

## Grenzen
- Resolve NUR über die `v30_*`-Werkzeuge (sie halten eine Sperre; andere Agenten bauen parallel andere Ads). Nie die Oberfläche fernsteuern. Nie eine andere Timeline als
  „<Ad> v30“ anfassen; insbesondere nichts mit „A03“. Keine vorhandenen Dateien anderer Ads ändern. Gemeinsame Werkzeuge nicht umschreiben: fehlt dir etwas, lege ein eigenes
  Hilfsskript in deinen Ad-Ordner; einen echten Fehler im Werkzeug behebst du minimal und schreibst ihn in `…/_gemeinsam/WERKZEUG-AENDERUNGEN.md` (Datum, Ad, was, warum).
- Rechner wird geteilt (bis zu drei Bau-Agenten gleichzeitig): immer nur EINEN Render gleichzeitig starten, große Renders nicht mehrfach wiederholen, erst an Standbildern prüfen.
- Keine bezahlten Dienste (kein Higgsfield, kein ElevenLabs, keine Bild-/Video-KI). Geräusche nur aus den vorhandenen Dateien über `v30_sfx.py`.
  Die öffentliche Website der Agentur darfst du lesen und mit dem vorhandenen Aufnahme-Skript als Beleg aufnehmen (nur lesen, nichts absenden, keine Formulare).
- Nichts hochladen, nichts verschicken, nichts löschen außer eigenen Zwischendateien (in Python, nicht per `rm` mit Variablen).
- `BROLL-VERGABE.md`: Änderungen an deiner B-Roll-Wahl dort nachtragen (anhängen).

## Abgabe
- Timeline „<Ad> v30“ in Resolve (gebaut mit `v30_setze.py`), letzter Probe-Export und Kontaktbögen an den Orten aus WERKZEUG.md.
- `Ads v30/<Ad>/BERICHT.md`: Formfolge mit Bildbereichen wie gebaut · Abweichungen vom Plan und warum · Abnahme-Liste §8 Zeile für Zeile mit Ergebnis ·
  Messwerte des Exports (Bildzahl, Schwarzbilder, LUFS) · Liste der B-Rolls (Clip, Stelle, Motiv) · **Offen/unsicher** (ehrlich: Platzhalter, fehlende Belege,
  Stellen, die du nur an Standbildern beurteilt hast; Ton hast du nicht gehört) · was Abiel/Auftraggeber entscheiden müssen.
- Schlussantwort an mich (höchstens ~300 Wörter): Stand (fertig / mit welchen Lücken), Pfad von Export und Bericht, die drei schwächsten Stellen der Ad mit Bildnummern,
  Änderungen an gemeinsamen Werkzeugen.

## Nachträge aus dem Werkzeug-Test (02.12., gelten verbindlich)
- **Wortzeiten immer über `v30_basis.woerter(ad)` oder `Ads v30/<Ad>/woerter.txt`** (jedes Wort mit Timeline-Bild), nicht direkt aus `schnitt/<Ad> v24.json`
  (bei A07 weicht die JSON-Datei ab Bild 2011 um 27 Bilder ab; A01 nimmt `A01 v19.json`). Nennt der PLAN.md andere Bildnummern als `woerter.txt`, gilt `woerter.txt`.
- **B-Rolls ohne Stabilisierung einsetzen: in `plan.json` je B-Roll `"stabil": false`.** (`Stabilize()` schneidet 18–19 % enger und verschiebt den Ausschnitt; Abiel
  stabilisiert und gradet selbst.) Deshalb nur Stellen wählen, die ruhig genug sind; der Ausschnitt entspricht dann genau `v30_brollbild.py`.
- **HyperFrames rendert je Benutzer nur EINEN Render gleichzeitig**, und bis zu vier Agenten teilen sich den Rechner. Ist die Render-Sperre belegt: warten und erneut
  versuchen (bis zu 30 min), **nie** die Sperre eines anderen laufenden Renders löschen. Renders klein halten (je Moment ein Stück), erst an Standbildern prüfen, dann rendern.
- **Platz:** auf der X10 PRO sind rund 69 GB frei. Überholte eigene Fassungen sofort löschen (`v30_basis.loesche_eigene`), je Ad nie mehr als etwa 6 GB liegen lassen.
- **Dunkle Untertitel** erst beginnen lassen, wenn die helle Fläche dort wirklich steht. Nach jeder Planänderung `v30_untertitel.py` und `v30_sfx.py` neu, dann `v30_setze.py`.
- **Resolve-Nachtbetrieb ist an:** hängt Resolve, beendet und startet es die Wache in `v30_resolve.sitzung()` selbst und wiederholt den Schritt. Du startest/beendest Resolve nicht von Hand.
- Zeiten zum Planen: Clip mit Freisteller ~0,4 s je Bild, HyperFrames 6–8 Bilder/s, Untertitel ~2 min, Setzen 15 s, Export mit Prüfung 1–2 min.
