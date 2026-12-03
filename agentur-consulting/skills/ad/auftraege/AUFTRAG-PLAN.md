# Auftrag „Regie-Plan“ für eine Ad (Stufe 1 von 2: nur planen, nichts bauen)

Du bist Regisseur für EINE Werbe-Ad von Agentur Consulting (Meta-Ad, Hochformat 1080×1920, 29,97 B/s, Talking Head: Sprecher am Tisch mit MacBook).
Die Ad A03 ist im neuen Stil fertig und von Abiel (Video-Editor, Auftraggeber dieser Arbeit) als „fast postbereit“ abgenommen. Die anderen acht
Ads sollen **denselben Stil** bekommen, **aber nicht eins zu eins**: Prinzipien übertragen, eigene Lösungen finden. Du schreibst dafür den
bildgenauen Plan deiner Ad. Ein zweiter Agent baut danach genau nach deinem Plan; was du nicht festlegst, muss er raten. Arbeite ohne Rückfragen.

## Zuerst lesen (in dieser Reihenfolge)
1. `~/Agentur Consulting/02. Ads/Batch Nov 26/Ads v30/STILREGELN.md` (die Regeln und ihr Warum; geht jeder eigenen Idee vor)
2. `…/Ads v30/INTROS.md` (die verbindliche Intro-Leitidee deiner Ad und die der anderen, damit du dich abgrenzt)
3. `…/Ads v30/BROLL-VERGABE.md` (welche B-Rolls schon vergeben sind)
4. Die fertige A03 ansehen: `~/Agentur Consulting/02. Ads/Batch Nov 26/Export/A03 v30 (Abiels Grade)/A03 v30 Abiels Grade 2000.mp4`.
   Zieh dir mit ffmpeg Bildfolgen (z. B. alle 10 Bilder als Kontaktbogen je Abschnitt aus der Tabelle in STILREGELN §2) und sieh sie dir an (Read auf JPG),
   bis du jede Form verstanden hast: Intro, Whiteboard, Schrift am Sprecher, Split mit Beleg, B-Roll, CTA. Achte auf Größen, Lagen, Dauer, Übergänge.
5. Wie A03 gebaut ist (nur überfliegen, damit du weißt, was machbar ist): `~/Agentur Consulting/02. Ads/Batch Nov 26/A03 Stil v30/tafel30.py` (Whiteboards),
   `sprecher31b.py`/`sprecher30.py` (Schrift am Sprecher), `/Volumes/X10 PRO/Agentur Consulting/02. Ads/Batch Nov 26/Arbeitsdateien/beleg30.py` (Belege aus
   echten Bildschirmaufnahmen), `…/A03 Intro v3 Aslani/hf/index.html` (Intro). Alles ist HyperFrames (HTML + GSAP), der Sprecher kommt als gegradeter Clip
   plus Freisteller (Maske) hinein.

## Material deiner Ad
- Text mit Wortzeiten: `/Volumes/X10 PRO/Agentur Consulting/02. Ads/Batch Nov 26/Arbeitsdateien/schnitt/<Ad> v24.json` (`woerter`: w, s, e in Sekunden;
  Bild = Sekunde × 29,97; `ende`/Länge der Ad). Für A01 gibt es kein `A01 v24.json`: nimm die Datei, deren Länge zur Fassung v26 passt
  (Export unten, Dauer prüfen; vermutlich `A01 v19.json`) und sag, welche du genommen hast.
- Bisherige Fassung (v26, abgelehnt, aber Bild und Ton des Sprechers sind dieselben): `~/Agentur Consulting/02. Ads/Batch Nov 26/Export/Final v26/<Ad …>.mp4`.
  Sieh sie in Bildfolgen an: Gesten, Blick, wo der Laptop steht, welche Belege es damals gab.
- Belege (echte Bildschirmaufnahmen): `/Volumes/X10 PRO/Agentur Consulting/02. Ads/_Material/Screens Sprecher 2026-11-26/` (auch `anonymisiert/`),
  `/Volumes/X10 PRO/Agentur Consulting/02. Ads/Ad01 - Terminkalender/Arbeitsdateien/screenrec/` (Kalender, Mail-Landingpage), fertige Beleg-Clips der v26
  in `/Volumes/X10 PRO/Agentur Consulting/02. Ads/Batch Nov 26/Grafik/` (Ordner `<Ad>v25`, `v26/<Ad>`, `v26grau`, `v27/A03`, `v30/A03`),
  Zuordnung Satz → Material in `…/Arbeitsdateien/plan.py` und `studio.py`, Hook-Daten in `Grafik/v26/<Ad>/hook.json`, echte Case-Zahlen in `…/Arbeitsdateien/karte26.py`,
  Kundenfotos z. B. in `…/A03 Intro v3 Aslani/hf/assets/kunden/`. Arbeitslog mit allen Quellen: `…/Arbeitsdateien/NOTIZEN.md` (durchsuchen, nicht ganz lesen).
  Die öffentliche Website der Agentur darfst du zum Nachprüfen von Kunden und Zahlen lesen (nur lesen).
- B-Rolls: alle Clips in `/Volumes/X10 PRO/B-Roll/` (981 Dateien, Querformat, flach/ungegradet). Abiels Marken und Punkte: `~/Agentur Consulting/AC Studio/daten/B-Roll-Auswahl.md`
  (Favoriten, „Beste Stelle“, „Nicht benutzen“, Lage `9:16 x`), `/Volumes/X10 PRO/Agentur Consulting/04. B-Roll/B-Roll-Bewertung.md`, seine frühere Auswahl
  `~/Agentur Consulting/02. Ads/Batch Nov 26/B-Roll-Wahl/wahl.json`, bisherige Verteilung `…/Arbeitsdateien/tests/broll26_plan.md`. Jede Stelle, die du wählst,
  siehst du dir an: Bildfolge über die ganze geplante Dauer im Hochformat-Ausschnitt
  (`ffmpeg -ss <s> -i <clip> -vf "crop=ih*9/16:ih:(iw-ih*9/16)*<mitte_x>:0,scale=270:-1,fps=5,tile=12x1" -frames:v 1 x.jpg`).
  Prüfen: Motiv passt zum Teilsatz, Person(en) erkennbar und gut gerahmt, keine Hand an Mund/Nase, kein Trinken, kein fremdes Logo, keine lesbaren fremden Namen,
  ruhig genug. Dann sofort in `BROLL-VERGABE.md` eintragen.

## Nicht tun
- Kein DaVinci Resolve benutzen (weder Skript noch Oberfläche): dort arbeitet gerade ein anderer Prozess.
- Nichts rendern außer kleinen Prüfbildern (Scratch-Ordner `~/Agentur Consulting/02. Ads/Batch Nov 26/Ads v30/<Ad>/plan_bilder/`).
- Keine bezahlten Dienste, nichts hochladen, nichts löschen, keine bestehenden Dateien ändern (außer Zeilen an `BROLL-VERGABE.md` anhängen).
- Nichts erfinden: jede Zahl, jeder Name, jedes Foto im Plan hat eine Quelle (Datei oder Website-Adresse). Was fehlt, steht unter „Offen“.

## Was du abgibst: `~/Agentur Consulting/02. Ads/Batch Nov 26/Ads v30/<Ad>/PLAN.md`
1. **Die Ad in drei Sätzen** (Aussage, Kernzahl, für wen) und **welche echten Belege es gibt** (Pfad, Stelle in Sekunden, was genau zu sehen ist) – und was es nicht gibt.
2. **Storyboard-Tabelle, lückenlos von Bild 0 bis zum letzten Bild**, eine Zeile je Moment:
   `Bilder ab–bis | Dauer s | gesprochen (wörtlich) | Form (Intro / Whiteboard / Schrift am Sprecher / Split+Beleg / B-Roll / Sprecher pur / CTA) | Inhalt genau | Warum diese Form | Übergang in den nächsten Moment`.
   „Inhalt genau“ heißt: alle Wörter, die im Bild stehen, mit dem Bild (Wortzeit), an dem jedes erscheint; bei Whiteboards die Stationen und Symbole; bei Belegen Datei + Sekunde + worauf die Kamera fährt;
   bei B-Roll Datei + Stelle (s) + `mitte_x` + Motiv; beim Sprecher die Kameralage (nah/halbnah/Lage des Kopfes) und die langsame Fahrt.
   Schnitte und Einsätze liegen auf Wortgrenzen aus der JSON-Datei.
3. **Intro bildgenau** (eigener Abschnitt): Ablauf Bild für Bild der ersten 6–9 s nach der Leitidee aus `INTROS.md`, mit den echten Quellen der Bilder/Zahlen.
4. **Untertitel-Bereiche**: wo Untertitel laufen (hell/dunkel, Höhe y in Pixel) und wo nicht (weil die Grafik den Satz zeigt).
5. **Geräusch-Ereignisse** (sparsam): Bild + Art (klick, klick_hart, pop, schlag, whoosh, morph) je sichtbarem Ereignis.
6. **Selbstprüfung** gegen STILREGELN §8: Formfolge als eine Zeile (z. B. `Intro → Whiteboard → B-Roll×3 → Schrift → …`), längster Abschnitt ohne Bildwechsel,
   kürzestes Sprecher-Stück, Zahl der verschiedenen Formen, Liste der B-Rolls, und wie sich die Ad von A03 unterscheidet (mindestens drei konkrete Unterschiede in der Lösung, nicht im Thema).
7. **Offen / Risiken**: fehlende Belege, unsichere Namen/Zahlen, Stellen, die schwer zu bauen sind, Vorschlag für den Ausweichweg.

Maßstab: Abiel und sein Kunde Auftraggeber sind streng („AI-Slop“ erkennen sie sofort). Ein guter Plan hat an jeder Stelle einen Grund, zeigt echte Dinge,
hält den Takt (alle 3–4 s Neues) und wiederholt keine Form direkt. Lieber einen Moment schlicht und richtig als aufwendig und beliebig.

## Deine Schlussantwort an mich (höchstens ~350 Wörter)
Pfad des Plans · Intro-Idee in zwei Sätzen · Formfolge als eine Zeile mit Bildbereichen · benutzte Belege (Stichworte) · benutzte B-Rolls (Clipnamen) ·
die drei größten Risiken/Lücken · Quelle der Wortzeiten.
