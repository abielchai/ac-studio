# Ton (TON)

### TON-01 Studio-Stimme, ohne Hall
Gilt für: alle · seit 19.11.2026 · Auftraggeber; gewählt 30.11. von Abiel
Regel: Die Stimme klingt wie im Studio: enthallt + Expander (Kette in `technik.md` Ton), Atmer heraus. Bei jeder neuen Stimme eine Hörprobe vorher/nachher geben, bevor sie in die Timeline kommt.
Warum: Abiel hört Hall sofort; Claude hört gar nichts.
Bekräftigt: Abiel 04.12. (VSL v2, nur Hochpass + leichtes Entrauschen): „Das Audio ist schrecklich. Da bitte irgendwie Studio Sound mit reinbekommen, damit das geil klingt.“ Keine Timeline mit rohem Kameraton als Stimme. Abiel 07.12. (Batch Dez 26): „Bei jedem Video bitte bei dem Audio Studio Sound machen, weil es gerade sehr dolle hallt. Bitte auch irgendwie Noise Cancellation … sehr, sehr viel Noise im Hintergrund.“ Darum bei **jedem** Video gleich beim Bau der Timeline: Voice Isolation an der Stimmspur (Resolve, `SetVoiceIsolationState`, technik.md), dazu für alles Gerechnete die Studio-Kette.
Erfüllt, wenn: Abiel die Hörprobe bestätigt hat und die Stimme in der Timeline durch die Studio-Kette gelaufen ist.

### TON-02 Claude kann nicht hören
Gilt für: alle · seit 18.11.2026
Regel: Ton nur messen (LUFS, Spitze, Abstand Sprache/Pause) und das klar sagen. Bei Musik und Geräuschen früh Proben zum Anhören geben.
Warum: Gemessen ist nicht gehört.
Erfüllt, wenn: jede Aussage über Ton sagt, ob gemessen oder gehört.

### TON-03 Lautheit
Gilt für: alle · seit 18.11.2026
Regel: Ziel −14 LUFS, Spitze unter −1 dBFS. Mix vorher nachbauen und messen.
Warum: Plattform-Norm.
Erfüllt, wenn: der Export −14 ± 1 LUFS misst.

### TON-04 Musik
Gilt für: Ad, Shortform · seit 19.11.2026 · Auftraggeber
Regel: Minimaler elektronischer Puls im Produktfilm-Stil, deutlich unter der Stimme: Richtwert um −30 LUFS für die Musik allein (Abiel 07.12. spät nach Hörprobe mit −23 LUFS: „das Volumen deutlich runterschrauben“; ersetzt seinen Wunsch „lauter“ vom selben Abend, als noch gar keine Musik drin war). Leichtes Klavier abgelehnt. **Aus einer echten Musik-Bibliothek, nicht selbst erzeugt** (Abiel 07.12.: „Benutz am besten so eine echte Musiklibrary statt selber was zu generieren.“); ElevenLabs Music nur auf ausdrücklichen Auftrag. YouTube: `regeln/youtube.md`.
Warum: „passt nicht zum Inhalt“.
Ablauf (Abiel 07.12., D01: drei Pixabay-Tracks „alle nicht so gut“; „erstmal verschiedene Richtungen aufzählen … dann machen wir Hörproben einfach hier im Chat“): erst Musikrichtungen kurz aufzählen und eine wählen lassen, dann je Richtung wenige Hörproben direkt im Chat schicken (nicht aufs Board), erst danach ins Video.
Erfüllt, wenn: Abiel die Musik nach Hörprobe gewählt hat.

### TON-05 Geräusche: jeder Wechsel hörbar, leise, trocken, abwechselnd
Gilt für: alle · seit 01.12.2026, geändert 06.12. und 07.12.2026 · Abiel („Magnetic Button 10 ist sehr, sehr gut, wenn B-Roll-Wechsel ist … Granular Button Select 2 … wenn Grafiken einfach so auftauchen oder wenn Text auftaucht … Select Gratonal Gleam 3 … selten benutzen … Select Dropdown Menu 5 … für Zoom-In, Zoom-Outs … die ganzen Whooshes sind auch ziemlich cool“, Hörproben Botanica 07.12.; „können wir für die SFX andere SFX benutzen … die, die wir gerade haben, nicht so geil klingen. Wir haben doch mal zusammen einfach ein SFX-Pack runtergeladen“, 07.12.; „bitte allgemein einfach ein bisschen mehr sfx benutzen … swishes … wenn die kamera sich bewegt … bei diesem schnellen matchcut-wechsel … klicks“; „beim wechsel wäre so ein klick-soundeffekt wirklich sehr sehr geeignet“; „bei diesem highlight auch den soundeffekt benutzen“, Abnahme VSL-Intro v12; „die klicks fühlen sich noch nicht so richtig an … klicks die so übelst übelst geil sind … und die swishes auch“, Abnahme v13)
Regel: **Erste Wahl ist das Pack „SFX Botanica“** (`05. Referenzen/SFX Botanica`; Abiel nennt es „SaaS SFX“, 07.12.: „die sind auch wirklich die besten … werden wir immer benutzen“), mit Abiels Zuordnung (07.12.): B-Roll-Wechsel und Schnitte = „Magnetic, Button (10)“ („sehr, sehr gut“, darf sich wiederholen, dann leicht verstimmt ±3 %); Grafik oder Text taucht auf = „Granular, Button, Select (2)“; selten, für besondere Texte = „Select, Gratonal, Gleam_3“; Zoom-in/-out = „Select, Dropdown, Menu_5“; Kamerafahrten und Übergänge = die Whooshes des Packs („Deep, Mini, Whoosh“, „Slice, Cutt, Whoosh_2“, „Gratonal Trans_4“). Was dort fehlt: „SFX Filmkid“ (`05. Referenzen/SFX Filmkid`; die „Clicks“ sind Folgen, einzelne Knacks herausschneiden), dann vorhandene ElevenLabs-Geräusche. Nie selbst synthetisieren; neu erzeugen nur auf Abiels Auftrag. Trocken und klar (nicht dumpf, nicht „wässrig“, kein „Messer-Swush“), leise unter der Stimme. **Jeder sichtbare Wechsel bekommt ein Geräusch:** Klick bei jedem Schnitt in oder zwischen B-Rolls, bei Szenen- und Formwechseln und bei Match-Cuts; Swish/Luft bei jeder Kamerafahrt; ein Geräusch, wenn ein Whiteboard, eine Oberfläche (UI, Karte, Fenster) oder Schrift erscheint; ein Geräusch zum Textmarker-Strich. Tonaler Morph beim Worttausch. Nie dieselbe Datei zweimal hintereinander (Ausnahme: der Wechsel-Klick „Magnetic, Button (10)“, dann verstimmt), mindestens drei Whoosh-Sorten, leicht verstimmt. Ohne eigenes Geräusch bleiben nur Untertitel und einzelne Wörter im Sprechtakt.
Ersetzt: „sehr leise, eines je sichtbarem Ereignis … Nicht jede Kleinigkeit vertonen“ (01.12., archiv).
Warum: Erste Fassungen waren „viel zu laut“, dann „unter Wasser“, dann monoton; danach zu sparsam, Wechsel wirkten stumm.
Erfüllt, wenn: an jedem Schnitt, jeder Kamerafahrt, jedem Erscheinen einer Grafik und jedem Marker ein Geräusch liegt, der Knack eines Klicks genau auf dem Schnittbild sitzt (gemessen, nicht nach Dateibeginn; siehe technik.md „Geräusche auf den Punkt legen“), Swishes ohne Brummen unter 150 Hz, und keine Geräuschdatei direkt zweimal hintereinander.
