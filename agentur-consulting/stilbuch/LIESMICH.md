# Stilbuch Agentur Consulting

Das Stilbuch ist das Gedächtnis des Plugins: was Abiel und der Auftraggeber wollen, wie es technisch geht, wo alles liegt.
**Jeder Skill liest es zuerst. Nur der Skill `feedback` verändert es**, und zwar von selbst, ohne zu fragen.

## Wo es liegt

Gelesen und geschrieben wird immer die **Arbeitskopie** `~/Agentur Consulting/Plugin/agentur-consulting/stilbuch/` (Git-Repo
`~/Agentur Consulting/Plugin`). Dann gilt eine neue Regel sofort, auch in der laufenden Session. Nur wenn es die Arbeitskopie nicht gibt
(anderer Rechner), das `stilbuch/` im installierten Plugin lesen. Der Start-Hook nennt den Pfad am Anfang jeder Session.

| Datei | Inhalt | Lesen |
|---|---|---|
| `marke.md` | Agentur, Zielgruppe, Begriffe, Farben, Personen und ihre Rolle | immer |
| `regeln/arbeitsweise.md` | wie mit Abiel und den Timelines umgehen | immer |
| `regeln/proof-und-inhalt.md` | Belege, Zahlen, Namen, CTA | immer |
| `regeln/schnitt-und-bewegung.md` | Takt, Formen, Nähte, Fahrten, Übergänge | beim Schneiden |
| `regeln/bild-und-kamera.md` | Look, Haut, Weiß, Bildaufbau | sobald Bild angefasst wird |
| `regeln/schrift-und-grafik.md` | Schrift, Einblendungen, Whiteboard, Karten | bei Grafik |
| `regeln/captions.md` | Untertitel | bei Untertiteln |
| `regeln/ton.md` | Stimme, Musik, Geräusche | bei Ton |
| `regeln/b-roll.md` | Auswahl und Einsatz von B-Rolls | bei B-Rolls |
| `regeln/ad.md`, `regeln/shortform.md`, `regeln/youtube.md` | was nur für diese Videoart gilt | je nach Videoart |
| `technik.md` | bewährte Einstellungen mit Messwerten, Resolve-Eigenheiten | sobald Bild, Ton oder Resolve |
| `ordner.md` | SSDs, Projektordner, NOTIZEN.md | immer |
| `massstaebe/` | ausführliche Vorbilder: `ads-v30-a03.md` (A03, Stand 02.12.), `apple.md`, `aslaniedits.md`, `video-stil-anfang.md` | bei Gestaltungsfragen |
| `archiv/` | überholte Regeln und das Lernlog bis 0.4.6 | nur zum Nachschlagen, gilt nicht mehr |

## Rangfolge bei Widerspruch

1. Neueste Aussage von Auftraggeber (Head of Marketing, entscheidet auch gegen Sprecher bei Schnitt und Marketing), dann Abiel, dann Sprecher.
2. Dann `regeln/` (die Videoart-Datei vor den allgemeinen Dateien).
3. Dann `massstaebe/`.
4. Dann eigene Ideen.

## Die fünf Dinge, die nie schiefgehen dürfen

1. **Deutsch, in den Worten des Hauses.** „KI“ statt „AI“ (AI = Agency Incubator), „Kunden“ ≠ „Leads“, nicht „Online-Kurs“, nicht gendern (`marke.md`).
2. **Nichts erfinden.** Zahlen, Namen, Fotos, Belege stammen von der echten Website oder aus dem Material.
3. **Abiels Arbeit ist heilig.** Hat er in einer Timeline gearbeitet: nur an Ort und Stelle ändern, nie neu bauen, gegradete Clips nie
   löschen (`regeln/arbeitsweise.md` ARB-02, ARB-03).
4. **Erst Standbild, dann rendern.** Farbe und Grafik erst als Standbild zeigen, Haut getrennt messen.
5. **Ehrlich sagen, was nicht geprüft ist.** Claude kann nicht hören und Bewegung nur an Bildfolgen beurteilen.

## Der Kreislauf (läuft von selbst)

```
Video-Skill (ad / shortform / longform) → Export → Skill abnahme → Kommentare → Skill feedback
    → neue Regel hier im Stilbuch + Aufgabenliste fürs Video → Video-Skill → neue Version → abnahme …
```

## Format einer Regel

```markdown
### CAP-04 Untertitel einzeilig
Gilt für: alle · seit 28.11.2026 · Auftraggeber: „nie zweizeilig“
Regel: …
Warum: …
Erfüllt, wenn: …
```

- Kürzel je Datei (ARB, PRF, SCH, BLD, GRA, CAP, TON, BRL, AD, SF, YT), Nummern werden nie neu vergeben.
- **Erfüllt, wenn** ist prüfbar (Standbild, Messung). Daraus entsteht die Abnahme-Prüfung vor jedem Export.
- Wird eine Regel ersetzt, wandert sie mit Datum nach `archiv/ersetzt.md`; die neue nennt „Ersetzt: XYZ-nn“.
