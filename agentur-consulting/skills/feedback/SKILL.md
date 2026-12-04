---
name: feedback
description: Lernt aus jedem Feedback zu Videos von Agentur Consulting und hält das Stilbuch aktuell – trägt neue Regeln ohne Rückfrage ein, ersetzt überholte, committet und gibt dem Video-Skill die Aufgabenliste. Greift von selbst, sobald Kommentare von der Abnahme-Seite kommen, Abiel etwas korrigiert, ablehnt, lobt oder „merk dir das“ sagt, Feedback von Auftraggeber oder Sprecher eingefügt wird (Text, Transkript, Sprachnachricht, Screenshot), offene Notizen im AC-Studio-Eingang liegen, oder sich beim Arbeiten eine Einstellung bewährt oder eine Stolperfalle Zeit gekostet hat.
---

# Feedback: lernen und das Stilbuch verbessern

Abiel ruft das nie auf. Es passiert von selbst, und **es wird nicht vorher gefragt**, ob etwas eingetragen werden soll. Sicherheitsnetz ist
Git: jede Änderung ist ein eigener Commit und lässt sich zurücknehmen.

Stilbuch (Arbeitskopie, immer diese): `~/Agentur Consulting/Plugin/agentur-consulting/stilbuch/`. Git-Repo: `~/Agentur Consulting/Plugin`.
Auf einem anderen Rechner steht der Pfad in der ersten Zeile des Start-Hooks (Einstellung `arbeitskopie`); fehlt die Arbeitskopie,
zuerst Skill `einrichten`, denn in die installierte Kopie darf nicht geschrieben werden.
Format einer Regel: `stilbuch/LIESMICH.md` „Format einer Regel“.

## 1. Einsammeln

Quellen, alle prüfen:
- dieses Gespräch: Korrekturen, Ablehnungen, Lob mit Grund, „merk dir das“, eingefügtes Feedback (wörtliche Zitate behalten);
- Kommentare der Abnahme-Seite (Ausgabe von `abnahme.py warte`, `abnahme.py offen` oder was der Hook meldet), nur unbeantwortete; „Gilt für alle Videos“ ist immer eine Regel;
- `~/Agentur Consulting/AC Studio/daten/eingang.json`, Einträge ohne `erledigt: true`;
- eigene Erkenntnisse: Messwerte, die sich bewährt haben, Stolperfallen, die Zeit gekostet haben.

## 2. Jeden Punkt einordnen

| Art | Erkennbar an | Wohin |
|---|---|---|
| **Regel** | gilt auch beim nächsten Video („immer“, „nie“, „generell“, Häkchen „gilt für alle Videos“, oder dieselbe Kritik zum zweiten Mal) | Stilbuch |
| **Aufgabe** | betrifft nur dieses Video, mit Zeit oder Stelle („bei 0:23 B-Roll wechseln“) | Aufgabenliste in NOTIZEN.md des Projekts |
| **beides** | Einzelfall, hinter dem ein Prinzip steht („Schrift oben in der Ecke wirkt unprofessionell“) | Aufgabe **und** Regel |
| **Technik** | Wert, Einstellung, Werkzeug-Eigenheit | `stilbuch/technik.md` |
| **Ablauf** | Reihenfolge, Stolperfalle einer Videoart | `skills/<art>/SKILL.md` |

des Auftraggebers Aussagen „nicht zu krass deuten“ (Abiel 02.12.): aus Einzelfällen nur dann eine harte Regel machen, wenn das Prinzip klar ist;
sonst die Regel vorsichtig formulieren („eher …“).

## 3. Ins Stilbuch schreiben

1. Passende Datei in `stilbuch/regeln/` wählen (Videoart-Datei, wenn es nur dort gilt).
2. **Gibt es schon eine Regel dazu?** Dann diese verbessern, keine zweite daneben. Widerspricht das Neue einer Regel: die neuere Aussage
   gewinnt. Alte Fassung mit Datum in `stilbuch/archiv/ersetzt.md`, neue Regel mit „Ersetzt: …“.
3. Neue Regel: nächste freie Nummer des Kürzels, mit Gilt für, Datum, Wer + Zitat, Regel, Warum, **Erfüllt, wenn** (prüfbar).
4. Oben in `stilbuch/lernlog.md` ein Eintrag: Datum, Quelle, welche Regeln neu, geändert, ersetzt.

**Einzige Rückfrage:** Widersprechen sich Abiel und Auftraggeber zur selben Sache in derselben Runde, kurz fragen, wer gilt. Sonst nie fragen.

## 4. Festhalten

```bash
cd ~/"Agentur Consulting/Plugin" && git add -A agentur-consulting/stilbuch && git commit -m "Stilbuch: <Kürzel> neu/ersetzt – <Quelle> <Datum>"
```

- Das lokale Repo wird **nie selbst gepusht** (es enthält Kundendaten). Öffentlich auf GitHub (`abielchai/ac-studio`) geht nur die
  bereinigte Fassung: `python3 pruefung/oeffentlich_bauen.py --push -m "Stilbuch: <Kürzel> …"`. Nur auf Abiels Mac: fehlt
  `pruefung/oeffentlich_ersetzen.json` in der Arbeitskopie (jeder andere Rechner), diesen Schritt weglassen und nur lokal committen. Das Skript ersetzt Kunden-, Team- und
  Auftraggebernamen und Beträge, prüft und pusht nur, wenn alles sauber ist.
- Kommt in einer neuen Regel ein **neuer Name** vor (Kunde, Teammitglied, angeschriebene Agentur, Person im Video), ihn vorher in
  `pruefung/oeffentlich_ersetzen.json` eintragen (`namen` und eine Zeile in `ersetzen`, z. B. „Kunde L“). Die Datei bleibt lokal.
  Meldet das Skript „NICHT öffentlich machen“: nicht pushen, Fundstelle ergänzen, neu bauen; klappt es nicht, Abiel sagen.
- Eingang-Notizen und Abnahme-Kommentare als erledigt markieren (Eingang: `erledigt: true` über das AC Studio; Kommentare:
  `python3 "${CLAUDE_PLUGIN_ROOT}/werkzeug/abnahme/abnahme.py" antwort <video-id> <kommentar-id> "<was daraus wurde>"`, erscheint auf der Seite).
- **Regeln brauchen keine Neuinstallation**: Alle Skills lesen die Arbeitskopie, die neue Regel gilt sofort.
- Nur wenn sich Skills, Hooks oder Werkzeug geändert haben: Version in `agentur-consulting/.claude-plugin/plugin.json` erhöhen (dritte
  Stelle Korrektur, zweite Stelle neuer Skill oder neues Werkzeug), committen, dann installieren:

```bash
C=$(ls -d ~/Library/Application\ Support/Claude/claude-code/*/*/claude.app/Contents/MacOS/claude | tail -1); "$C" plugin validate ~/"Agentur Consulting/Plugin" && "$C" plugin marketplace update agentur-consulting && "$C" plugin update agentur-consulting@agentur-consulting
```

## 5. Melden und weiterarbeiten

- Abiel bekommt **danach** zwei, drei Zeilen: „Eingetragen: SCH-13 neu (…), CAP-02 ersetzt (…). Aufgaben fürs Video: 4.“
- Die Aufgabenliste geht an den Skill der Videoart (ad, shortform, longform), der sie ohne weitere Aufforderung abarbeitet, soweit die
  Regeln der Arbeitsweise das erlauben (ARB-02, ARB-06).
