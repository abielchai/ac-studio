# Bild und Kamera (BLD)

### BLD-01 Haut nicht anfassen
Gilt für: alle · seit 19.11.2026 · Auftraggeber („fast perfekt“)
Regel: Jede Farbänderung lässt die Haut messbar gleich. Der Sprecher wirkt nie gelb oder orange; cinematisch und professionell.
Warum: Die Haut ist abgenommen.
Erfüllt, wenn: die Haut in HSV vor und nach der Änderung gleich misst (`technik.md` Bildkette).

### BLD-02 Weiß ist weiß
Gilt für: alle · seit 19.11.2026 · Auftraggeber
Regel: Tisch, Wand, Säule ohne Grün- oder Blaustich und nicht grau. Fenster bleiben blau.
Warum: Der Raum soll clean wirken.
Erfüllt, wenn: Tisch und Säule im Standbild neutral messen.

### BLD-03 Sauberes Bild
Gilt für: alle · seit 19.11.2026, erweitert 07.12.2026, berichtigt 07.12.2026 abends · Auftraggeber; Auftraggeber 24.11. (A-Roll rauscht); Abiel 07.12. (Batch Dez 26): „Das Bild flackert so noch ein bisschen. Da bitte auch überall einfach in die Neuen reinpacken. Bitte auch für die A-Rolls Stabilizer einbauen.“ Abiel 07.12. abends (D01 v3): „Es ist nicht wirklich ein Flackern, … sondern es ist einfach Noise bei Stellen, die eher schwarz sind.“
Regel: Kein Rauschen in dunklen Flächen, kein Filmkorn. Was wie Flackern aussieht, ist meist Rauschen in den Schatten: jede neue Fassung bekommt eine zeitliche Rauschunterdrückung auf der A-Roll (Resolve-NR lässt sich per Skript nicht setzen: auf der gerechneten Platte, technik.md), kein Deflicker als Ersatz. Jede A-Roll bekommt den Stabilizer (`Stabilize()` an jedem Sprecher-Clip in Resolve). Export mit genug Bitrate, damit Reste nicht zu Block-Gekrabbel werden. Gerade Linien bleiben gerade (kein Fisheye). Nur den Raum hinter dem Sprecher abdunkeln, Laptop und Tisch hell lassen.
Warum: Rauschen und Biegung wirken billig.
Erfüllt, wenn: die dunklen Flächen hinter dem Sprecher von Bild zu Bild ruhig sind (gemessenes Rauschen in Schattenflächen deutlich unter dem Rohmaterial), die Säule gerade steht und jeder Sprecher-Clip stabilisiert ist.

### BLD-04 Farbe macht Abiel
Gilt für: alle · seit 23.11.2026, erweitert 07.12.2026 · Abiel; 07.12. zu D01 v2 (Kamera-LUT als Startpunkt): „Color Grade ist komplett scheiße. Ich habe das eigentlich schon mal in diesem einen Ordner, wo alle Clips drin sind, gecolorgraded. Bitte den Color Grade einfach von da übernehmen.“
Regel: Abiel gradet selbst in Resolve. Vor dem ersten Schnitt nachsehen, ob er das Material schon gegradet hat (meist die Sync- bzw. Sammel-Timeline mit allen Clips eines Drehs): dann seinen Grade je Quellclip auf jede neue Timeline übernehmen (gleiche Datei = gleicher Grade, `CopyGrades`, technik.md) und alles, was gerechnet wird (Platten, Grafik-Stücke, Exporte), aus Resolve mit diesem Grade holen. Nie eine eigene LUT-Annäherung als Grade zeigen. Gibt es noch keinen Grade: ungegradet zeigen und das sagen. Vorschläge zur Farbe nur als Standbild-Vergleich, nie still einbauen.
Warum: Farbe ist seine Entscheidung; eine nachgebaute LUT trifft seinen Grade nicht (Nodes mit Qualifier, Fenster, Schärfe).
Erfüllt, wenn: jeder Sprecher-Clip in neuen Timelines dieselben Nodes trägt wie derselbe Quellclip in Abiels gegradeter Timeline, und keine Farbänderung ohne gezeigten Vergleich.

### BLD-05 Augen auf dem oberen Drittel
Gilt für: alle · seit 19.11.2026 · Auftraggeber
Regel: Im Vollbild liegen die Augen auf dem oberen Drittel, in jeder Zoomstufe auf gleicher Höhe; nie den Kopf in die Bildmitte. Steht Schrift neben ihm, bleibt sein Gesicht im mittleren Drittel (nicht zu weit links).
Warum: Ruhiger Bildaufbau.
Erfüllt, wenn: die Augenlinie in allen Standbildern gleich hoch liegt.

### BLD-06 Split: Beleg oben, Sprecher unten
Gilt für: Ad, Shortform · seit 28.11.2026 · Auftraggeber (Vorbild-Ad); 30.11. „Blau im Split weg“; 01.12. „Kopf höher“; Abiel 07.12. (D01 v5): „Dadurch, dass wir Split Screen sind, können wir da vielleicht ein bisschen weiter weg vom Gesicht bleiben … Am besten genauso klein wie im Fullscreen.“
Regel: Oben das ganze Fenster auf heller Fläche (nicht blau), unten der Sprecher. Kopf nicht anschneiden: ~90 px Luft über dem Haar, Augen bei etwa 69 % der Bildhöhe; unten verdeckt die Instagram-Leiste. Leerraum zusammenschieben. Ein Handy (z. B. Sprecher scrollt durch Termine) steht im Split immer oben, ganz im Rahmen, Sprecher unten.
Ersetzt: Fenster hinter dem freigestellten Sprecher als Grundform (27.11.); Freistellung mit hellem Rand ist schlechter als ein Split (Auftraggeber 01.12.).
Warum: Der Split zeigt Beleg und Mensch zugleich.
Abstand: Im Split ist der Sprecher nicht näher als im Vollbild – das Gesicht ist relativ zur Sprecher-Fläche etwa so groß wie im Vollbild zum ganzen Bild (Schultern und etwas Raum sichtbar). Dafür den Split aus der 16:9-Quelle (breite Platte) schneiden, nicht aus der Hochkant-Platte. Vollbild so weit draußen wie die Quelle erlaubt (Höhe gefüllt, Zoom ≈ 1,0), Zooms gehen von dort aus nur leicht hinein.
Erfüllt, wenn: in jedem Split-Standbild Luft über dem Haar bleibt das Fenster ganz im Bild ist und das Gesicht im Split nicht breiter ist als ~25 % der Bildbreite.

### BLD-07 Instagram-Sperrzonen
Gilt für: Ad, Shortform · seit 27.11.2026
Regel: Keine Schrift in den obersten ~250 px (Kopfleiste); unten verdeckt die Leiste mit Text und Knöpfen. Kamerafahrten so begrenzen, dass Schlüsselwörter darunter bleiben.
Warum: Dort ist im Feed nichts zu lesen.
Erfüllt, wenn: kein Schlüsselwort über y ≈ 250 steht.

### BLD-08 Schwaches Material nie bildfüllend
Gilt für: alle · seit 27.11.2026 · Abiel
Regel: Handyvideos in 480p und ähnliches nicht bildfüllend „hinklatschen“: als kleineres Fenster im Split zeigen.
Warum: Unschärfe im Vollbild wirkt wie ein Fehler.
Erfüllt, wenn: kein Clip unter 1080 px Höhe bildfüllend steht.

### BLD-09 Freistellen muss perfekt sitzen
Gilt für: alle · seit 07.12.2026 · Abiel: „wie Claude rotoscoped … das müssen wir wirklich sehr, sehr intensiv entwickeln, damit das jedes Mal perfekt passt“
Regel: Freistellungen (Sprecher vor Schrift oder Kanalseite) an Haaren, Schultern und Händen in Bewegung prüfen; kein Rand, kein Flimmern, keine abgeschnittenen Haare. Sitzt sie nicht perfekt, lieber eine andere Form (Split, Schrift neben dem Kopf) als eine sichtbar schlechte Maske.
Warum: Schlechtes Rotoscoping verrät sofort KI-Schnitt.
Erfüllt, wenn: Bildfolge über die schnellste Bewegung (Standbilder vergrößert an der Kante) keinen Rand oder Sprung der Maske zeigt.

### BLD-10 Cam A bevorzugen (Dreh 30.11.)
Gilt für: Ads und Reels aus dem Dreh 30.11.2026 (Batch Dez 26) · seit 07.12.2026 · Abiel: „Benutz lieber öfter Cam A als Cam B, einfach weil Cam A viel, viel geiler aussieht.“
Regel: Cam A ist die Hauptkamera; Cam B nur für Abwechslung an einzelnen Schnitten (kurze Stücke). Abiels Schnittpunkte bleiben, nur die Kamera wird getauscht: synchron über die Sync-Timeline (D01: Quelle A = Quelle B − 80 Bilder), Grade von seinem Cam-A-Clip kopieren, Stabilizer neu, Ausschnitt auf das Gesicht.
Warum: Cam A sieht nach Abiels Grade deutlich besser aus.
Erfüllt, wenn: Cam A mindestens etwa drei Viertel der Ad-Länge steht.
