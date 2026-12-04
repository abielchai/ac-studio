---
name: b-roll
description: Findet passende B-Rolls für Videos von Agentur Consulting zu einem gesprochenen Satz oder einer Stelle – aus Abiels Bewertungen im AC Studio und den Clips auf der X10 PRO – und trägt ein, wo ein Clip benutzt wurde. Greift von selbst, sobald in einem Ad, Reel, Short oder YouTube-Video eine Stelle eine B-Roll braucht (Take-Schnitt verdecken, Aufzählung, Team, Kunden, Tätigkeit), wenn eine B-Roll getauscht werden soll oder Abiel fragt, welche B-Roll passt.
---

# B-Roll finden

Regeln für die Auswahl: `stilbuch/regeln/b-roll.md` (BRL-01 bis BRL-06) und ARB-03/ARB-04. Hier steht nur, **wie** man sucht.

## Quellen, in dieser Reihenfolge

1. **AC Studio** (`~/Agentur Consulting/AC Studio/daten/broll.json`, lesbar als `B-Roll-Auswahl.md`). Je Clip: `fav`, `punkte` 1–10,
   `personen`, `themen` („passt zu“), `kontext` (Dreh), `merk` (Hook, dynamisch, ruhig, 9:16 passt, Platz für Text; Mängel: wackelt,
   unscharf, wabert, zu dunkel, Namen lesbar), `marken` (`in`/`out` in s, `art` beste/gut/nein, `x` = Lage des 9:16-Ausschnitts 0–100),
   `benutzt`. **„Nicht benutzen“ und `art: nein` nie nehmen.** Favoriten und hohe Punkte zuerst, „beste Stelle“ zuerst.
2. Abiel bewertet seit 01.12. neu; viele Clips haben noch keine Punkte. Dann als grober Hinweis
   `/Volumes/My Passport/Agentur Consulting/04. B-Roll/B-Roll-Bewertung.md` (alte Punkte, „ziemlich grob“).
3. Ungeprüfte Clips selbst ansehen: Kontaktbogen aus 6–8 Bildern (`ffmpeg`), für Ads mit `werkzeug/resolve/v30_brollbild.py`
   (zeigt den 9:16-Ausschnitt).
4. In einer laufenden Batch: `BROLL-VERGABE.md` der Batch, damit kein Clip in zwei Videos liegt.

Alle Clips: `/Volumes/X10 PRO/B-Roll` (3840x2160 Log; ins Hochformat passt ein Drittel der Breite).

## Ablauf je Stelle

1. Den **Teilsatz** notieren, um den es geht, und was er zeigen soll (Tätigkeit, Person, Ort). Zählt Sprecher auf: je Wort eine Stelle (BRL-01).
2. Drei Kandidaten suchen: Themen und Personen passen, kein Clip aus der Verbotsliste (BRL-04), keine Person und kein Motiv wie direkt
   davor oder danach (BRL-02), noch nicht in diesem Video.
3. Je Kandidat: Clip, Stelle (in/out), 9:16-Lage, ein Satz, warum er passt. Den besten nehmen, die anderen als Ersatz in NOTIZEN.md.
4. Länge nach Videoart (Ad/Shortform 1,3–2,5 s, BRL-03; YouTube ganze Fahrt), deckt sie einen Take-Schnitt: SCH-10.
5. Einsetzen **ungegradet** und das sagen (ARB-04). Beim Tauschen bleibt der alte Clip ausgeschaltet liegen (ARB-03).
6. **`benutzt` eintragen** (z. B. „A03 v30“): über die Schnittstelle des Studios (`POST /api/clip` mit dem ganzen Clip-Eintrag, Feld
   `benutzt` ergänzt). `curl` aus der Shell erreicht localhost nicht: über den eingebauten Browser per `fetch` oder, wenn der Server
   gestoppt ist (`launchctl bootout gui/$(id -u)/de.agentur-consulting.studio`), direkt in `broll.json` schreiben und danach wieder
   starten (`launchctl bootstrap gui/$(id -u) ~/Library/LaunchAgents/de.agentur-consulting.studio.plist`). Nie in die Datei schreiben,
   während der Server läuft: er hält sie im Speicher und überschreibt sie. Auf einem anderen Rechner: Studio-Ordner, B-Roll-Ordner
   und Label nennt der Start-Hook bzw. `werkzeug/einstellungen.py`.

## Wenn nichts passt

Lieber der Sprecher, ein Whiteboard oder ein echter Beleg als eine B-Roll, die nicht zum Satz passt (PRF-02). Die Stelle in NOTIZEN.md
als „B-Roll fehlt: <Teilsatz>“ vermerken; Abiel wählt B-Rolls am Ende selbst (ARB-08).
