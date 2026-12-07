# Arbeitsweise (ARB)

### ARB-01 Resolve nur über die Skript-Schnittstelle
Gilt für: alle · seit 26.11.2026 · Abiel
Regel: DaVinci Resolve nie über die Oberfläche fernsteuern. Hängt Resolve an einem Hinweisfenster, Abiel sagen, was darin steht, statt es wegzuklicken. Arbeitet Abiel gerade in Resolve, nichts ausführen, das Seite oder Timeline umschaltet (Standbilder, Export), ohne ihn zu fragen.
Warum: Er arbeitet parallel darin; ein Umschalten zerstört seinen Arbeitsfluss.
Erfüllt, wenn: kein Klick auf Resolve-Fenster, keine Seitenwechsel während seiner Arbeit.

### ARB-02 Bearbeitete Timelines nie neu bauen
Gilt für: alle · seit 28.11.2026 · Abiel
Regel: Hat Abiel in einer Timeline gearbeitet (Grade, Stabilisierung, Crops, Lage), wird sie nie neu gebaut. Nur die genannten Stellen an Ort und Stelle ändern, nur an eigenen Grafik-Clips. Ab dann die Timeline sperren (Sperr-Datei bzw. `sperre`-Befehl des Bau-Skripts). Davor bekommt jede Feedback-Runde eine neue Timeline mit neuem Namen (v2, v3 …), die alte bleibt liegen.
Warum: Jeder Neubau überschreibt seine Handarbeit; die Schnittstelle kann nichts rückgängig machen.
Erfüllt, wenn: nach seinem ersten Eingriff kein Bau-Lauf mehr auf diese Timeline.

### ARB-03 Gegradete Clips nie löschen
Gilt für: alle · seit 28.11.2026 · Abiel („bei den B-Rolls selber nichts mehr abändern“)
Regel: Ein ersetzter Clip wird nicht gelöscht, sondern ausgeschaltet auf die Spur „abgelegt (aus)“ gelegt. Grafik-Clips per ReplaceClip tauschen. Liegen an einer genannten Stelle mehrere Clips, erst aus der Timeline ablesen und benennen, welcher gemeint ist.
Warum: Am 28.11. nahm ein gelöschter B-Roll Abiels Grade und Lage mit.
Erfüllt, wenn: die Zahl der Clips mit Grade vor und nach der Änderung gleich ist.

### ARB-04 B-Rolls gradet und stabilisiert Abiel
Gilt für: alle · seit 01.12.2026 · Abiel
Regel: B-Rolls ungegradet und ohne Stabilisierung einsetzen und das sagen. Kein Grade vom Master kopieren, kein Export mit neuen B-Rolls, bevor er gegradet hat, außer er beauftragt es ausdrücklich (dann CopyGrades von seinem Master).
Warum: Er will Farbe und Bildauswahl in der Hand behalten.
Erfüllt, wenn: neue B-Rolls ohne Node-Änderung in der Timeline liegen und die Meldung „ungegradet“ dabei ist.

### ARB-05 Erst Standbild, dann rendern
Gilt für: alle · seit 18.11.2026 · Abiel
Regel: Farbe, Grafik, neue Einblendungen erst als Standbild oder Kontaktbogen zeigen; lange Renders erst danach. Gerendert und exportiert wird, wenn Abiel es sagt oder der Ablauf der Videoart es vorsieht (Probe-Export für die Abnahme). Neue Render-Fassung immer unter neuem Dateinamen.
Warum: Renders kosten Zeit; Resolve zeigt bei gleichem Namen die alte Fassung.
Erfüllt, wenn: vor jedem langen Render ein freigegebenes Standbild existiert.

### ARB-06 Bei einer Liste mit mehreren Punkten erst der Plan
Gilt für: alle · seit 30.11.2026 · Abiel
Regel: Kommt Feedback mit mehreren Punkten, kurz den Plan nennen, ein Video (oder eine Stelle) als Muster umbauen und zeigen, dann den Rest. Nennt Abiel eine Frist für Rückfragen, danach selbstständig bis zum Ende durcharbeiten.
Warum: Fehlgedeutetes Feedback kostet sonst neun Videos statt eines.
Erfüllt, wenn: das erste umgebaute Video gezeigt wurde, bevor die übrigen angefasst werden.

### ARB-07 Geschmacksfragen als Varianten
Gilt für: alle · seit 20.11.2026, ergänzt 06.12.2026 · Abiel (06.12., Abnahme VSL-Intro v13, dieselbe Kunden-Stelle zum dritten Mal: „das gefällt mir immer noch nicht. probier mal was anderes. mach mal ein paar versionen davon“)
Regel: Was nicht entschieden ist, als Test mit zwei bis drei Varianten zeigen, nicht direkt ins Video bauen. In Resolve auf eigenen, ausgeschalteten Spuren mit Marker. **Wird eine Stelle zum zweiten Mal abgelehnt, nicht die nächste Einzelfassung bauen, sondern drei klar verschiedene Wege** (anderes Prinzip, nicht dieselbe Idee in anderer Farbe), gleich lang und an denselben Zeitpunkten, damit Abiel nur vergleicht und wählt; auf der Abnahme-Seite als Versionen desselben Videos (v14 A/B/C).
**Verlangt Abiel N Varianten, kommen wirklich N, und sie unterscheiden sich krass** (anderes Prinzip, besonders bei Grafik), alle zum Ansehen, nicht nur beschrieben. Lieber eine Variante mehr als eine zu wenig. Abiel nimmt aus jeder das Gute heraus, Claude mischt daraus die nächste Fassung (Abiel 07.12.: „wenn ich sage, mach mal drei Varianten, dann könntest du auch wirklich drei Varianten zeigen … dann wählen wir … und dann kannst du eine gute Version daraus mischen“).
Warum: Abiel entscheidet den Geschmack; Einzelfassungen nacheinander kosten Runden. Varianten finden schneller etwas Gutes und bringen dem Stilbuch schneller bei, was gut ist.
Erfüllt, wenn: jede offene Gestaltungsfrage und jede zweimal abgelehnte Stelle als Varianten vorliegt; bei „mach N Varianten“ liegen N ansehbare, deutlich verschiedene Fassungen vor.

### ARB-08 Abiel ist der Regisseur
Gilt für: alle · seit 24.11.2026 · Auftraggeber, Abiel
Regel: Maßstab ist „objektiv gut im Vergleich zur Welt“, nicht der Aufwand; nichts als fertig zeigen, an dem Abiel selbst noch Fehler sieht. Abiel muss jede Sekunde begründen können: Liste „was wann warum“ mitliefern. Abiel wählt B-Rolls, Grade und Geschmack; Claude schlägt vor, baut, prüft. Einzelne Stücke zeigen (ein Video, ein Intro), nicht ganze Batches auf einmal (Auftraggeber 01.12.).
Warum: Auftraggeber: Abiel muss Regisseur sein.
Erfüllt, wenn: jede Geschmacksentscheidung von Abiel stammt oder als Vorschlag markiert ist.

### ARB-09 Nichts Unfertiges schicken
Gilt für: alle · seit 28.11.2026 · Auftraggeber
Regel: Zwischenstände als Standbild zeigen, nicht als Export an den Auftraggeber. An Auftraggeber geht nur, was Abiel abgenommen hat.
Warum: Halbfertiges prägt das Urteil.
Erfüllt, wenn: nur abgenommene Videos an Auftraggeber gehen.

### ARB-10 Dateien und Schlüssel
Gilt für: alle · seit 19.11.2026 · Abiel
Regel: Dateien von Abiel nie ohne sein Ja löschen. Schlüssel liegen in `~/.config/agentur-consulting/keys.env`, Werte nie ausgeben. Bezahlte Dienste (ElevenLabs, Higgsfield) nur mit Auftrag und vorher Guthaben prüfen. Keine privaten Projekte oder Schlüssel auf dem Firmengerät.
Warum: Firmengerät, Firmenkosten.
Erfüllt, wenn: kein Schlüsselwert im Chat oder Repo steht.

### ARB-11 NOTIZEN.md ist das Arbeitslog
Gilt für: alle · seit 19.11.2026 · Abiel
Regel: Jedes Projekt hat `Arbeitsdateien/NOTIZEN.md`. Zuerst lesen, laufend ergänzen: Entscheidungen, Messwerte, Stand, offene Fragen. Eine neue Session muss damit weitermachen können. Projektstand gehört dorthin, nicht ins Stilbuch.
Warum: Sessions enden, das Projekt nicht.
Erfüllt, wenn: am Ende jeder Arbeit der Stand in NOTIZEN.md steht.

### ARB-12 Platten
Gilt für: alle · seit 27.11.2026
Regel: Fehlt eine SSD oder meldet sich ab (X10 PRO, My Passport), alles anhalten und Abiel sagen; keine Ersatzpfade raten, kein Passwort eingeben (Abiel entsperrt selbst).
Warum: Halbe Läufe auf fehlenden Platten hinterlassen kaputte Timelines („Media offline“).
Erfüllt, wenn: kein Lauf ohne beide Platten gestartet wird, der sie braucht.

### ARB-13 Programme messen, die KI entscheidet
Gilt für: alle · seit 03.12.2026 · Abiel: „was so Entscheidungen angeht, sollte die KI übernehmen“; „viel zu viel, was wir bauen … würde unseren Workflow langsamer machen“
Regel: Feste Programme nur für reine Messung, die sonst Zeit oder Tokens kostet (z. B. wo das Gesicht ist, Wortzeiten, Lautheit). Entscheidungen wie Untertitel, Zooms, Pausen und Füllwörter, Platzierung von Text und Grafik trifft die KI im Moment selbst, auf Grundlage dieser Messdaten, nicht ein Regel-Programm. Wenige Werkzeuge statt vieler; ein neues nur, wenn dieselbe Messung sonst immer wieder von Hand oder per Bild gemacht wird.
Warum: Viele Werkzeuge machen den Ablauf langsamer und starr; Geschmack und Handwerk gehören zur KI (Abiels Geschmack nach ARB-08 bleibt).
Erfüllt, wenn: jedes neue Werkzeug nur Messdaten ausgibt und keine Schnitt-, Text- oder Zoom-Entscheidung fest einprogrammiert.

### ARB-14 Kurz schreiben
Gilt für: alle · seit 07.12.2026 · Abiel: „schreib einfach so, als wärst du ein fauler Mensch … weil ich ein Mensch bin, der nicht gerne liest“
Regel: Antworten an Abiel kurz. Muster nach einer Fassung: „Version X fertig. Gemacht:“ + wenige Stichpunkte mit ein paar Wörtern + falls nötig „schau dir Sekunde Y an“. Auf eine Ja/Nein-Frage („bist du fertig?“) ein Satz. Inhalt nicht weglassen, nur knapp sagen; Details stehen in NOTIZEN.md, nicht im Chat.
Warum: Lange Absätze liest er nicht.
Erfüllt, wenn: eine Statusmeldung höchstens etwa sechs Zeilen hat und kein Absatz über drei Sätze.

### ARB-15 Von Abiels Handarbeit lernen
Gilt für: alle · seit 07.12.2026 · Abiel: „du solltest immer lernen, wie ich Feinschliff mache … sodass ich dir ab irgendeinem Punkt auch Feinschliff übergeben kann“
Regel: Grade und Feinschliff macht vorerst Abiel. Hat er an einer Timeline gearbeitet, vergleichen, was er gegenüber Claudes Fassung geändert hat (Schnittpunkte, Längen, Lage, Zooms, Ton, Grade), und wiederkehrende Änderungen über den Skill feedback als Regel oder Messwert eintragen. Ziel ist, Feinschliff und später den Grade (Grade-Programm verbessern) ganz zu übernehmen: komplett automatisiertes Editing.
Warum: Jede Handkorrektur, die er zweimal macht, ist eine fehlende Regel.
Erfüllt, wenn: nach jeder von Abiel bearbeiteten Timeline ein Vergleich in NOTIZEN.md steht und daraus gelernte Punkte im Lernlog.

### ARB-16 Experimente als Standbilder
Gilt für: alle · seit 07.12.2026 · Abiel: „solche experimentellen Sachen einfach als V5 E1 … Da musst du nicht eine komplette neue Version machen … ich will gar nicht, dass du ein ganzes Video renderst, sondern vielleicht nur ein Frame oder zwei Frames“
Regel: Ein Ausprobieren (anderer Hintergrund, andere Farbe, andere Schrift …) ist keine neue Version, sondern ein Experiment auf der aktuellen Fassung: Name „<Ad> vN E1“, „E2“ …. Nur 1–2 Standbilder der Stellen, an denen man es sieht, in `Export/Experimente/`, im Chat zeigen. Kein Video-Render, keine Resolve-Timeline, die Fassung vN bleibt unberührt (eigene Bau-Ordner, z. B. `hf_<stück>_e1`). Erst wenn Abiel es will, wird es Teil der nächsten Version.
Warum: Ein ganzes Video zu bauen kostet Zeit, und für die Entscheidung reicht ein Bild.
Erfüllt, wenn: zu einem Experiment nur Standbilder mit „vN EN“ im Namen existieren und vN unverändert ist.
