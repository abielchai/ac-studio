# Split-Shorts (Standard SF-12)

Muster der abgenommenen YT02-Shorts v8 (03.12.2026). Werte und Ablauf: `skills/shortform/formate.md` („Standard seit 03.12. nachts“)
und `skills/shortform/SKILL.md` (Ablauf A).

| Datei | Rolle |
|---|---|
| `shorts_split2_bau.py` | **Bauen** (v7/v8): oberes Feld aus Export · Grafik-Alpha mit Halten, Sprecher aus gegradetem Rohmaterial, Endkarte mit Stimme |
| `shorts_split_bau.py` | Grundlage: Maße (`NAHT`, `OBEN`, `FY_S`, `ZV`, `ZS`), Split/Vollbild-Modus, Gesicht, Untertitel (DP + `FIX`), Hook, Karte, Ton |
| `shorts02_bau.py` | Schnittliste `V` je Reel (Stücke in Videosekunden), Wortgrenzen |
| `shorts169_bau.py` | 16:9-Bauart, nur noch fürs Intro-Short; Fonts und Titel |
| `roh_abgleich.py` | nur ohne Timeline: Stellen des Longforms im ungeschnittenen Rohmaterial über den Ton finden |

Neues Video: Dateien in die `Arbeitsdateien` des Projekts kopieren, Pfade oben in jeder Datei anpassen. Mit Resolve-Timeline
(Normalfall) kommt Sprecher aus einer Timeline-Kopie ohne Grafikspuren, die Zeiten sind dann Longform-Sekunden (kein `roh_teile.json`).
Gesichtsspur: `werkzeug/shortform/gesicht_mac.sh`. Endkarten-Stimme: ElevenLabs (Schlüssel nie ins Plugin).
Erst `--bild t1,t2,…` ansehen, dann ganz rechnen.
