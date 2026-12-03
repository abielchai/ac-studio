"""Kontrolle des geschnittenen Tons ohne Ohren: lokale Spracherkennung (faster-whisper) über stimme.m4a,
Vergleich mit den Wörtern, die laut Schnittplan zu hören sein müssten. Meldet Abweichungen, vor allem an Schnittstellen.
Aufruf: python pruef_ton.py [modell]   (Standard: small)   Ergebnis: pruef_ton.json + Kurzbericht"""
import difflib
import json
import sys
from pathlib import Path

HIER = Path(__file__).parent
PLAN = json.loads((HIER / "plan.json").read_text(encoding="utf-8"))
FPS = 30000 / 1001
norm = lambda s: "".join(c for c in s.lower() if c.isalnum() or c in "äöüß")

from faster_whisper import WhisperModel
modell = sys.argv[1] if len(sys.argv) > 1 else "small"
try:
    m = WhisperModel(modell, device="cuda", compute_type="int8_float16")
    segs, _ = m.transcribe(str(HIER.parent / "HyperFrames" / "assets" / "stimme.m4a"), language="de", word_timestamps=True, vad_filter=False, beam_size=3)
    segs = list(segs)
    geraet = "GPU"
except Exception as e:                                     # ohne passende GPU-Bibliotheken auf der CPU
    print("GPU nicht nutzbar:", str(e)[:120])
    m = WhisperModel(modell, device="cpu", compute_type="int8", cpu_threads=4)
    segs = list(m.transcribe(str(HIER.parent / "HyperFrames" / "assets" / "stimme.m4a"), language="de", word_timestamps=True, vad_filter=False, beam_size=2)[0])
    geraet = "CPU"
erk = [(norm(w.word), w.start, w.word.strip()) for s in segs for w in s.words if norm(w.word)]
soll = [(norm(w["text"]), w["start"], w["text"]) for w in PLAN["worte"] if norm(w["text"])]
schnitte = sorted({s["bild"] / FPS for s in PLAN["stuecke"]})
takes = sorted({t["bild"] / FPS for t in PLAN["takes"]})
sm = difflib.SequenceMatcher(None, [a for a, _, _ in soll], [a for a, _, _ in erk], autojunk=False)
abw = []
for art, i1, i2, j1, j2 in sm.get_opcodes():
    if art == "equal":
        continue
    t = soll[min(i1, len(soll) - 1)][1]
    naechster = min(schnitte, key=lambda s: abs(s - t))
    abw.append({"t": round(t, 2), "soll": " ".join(x[2] for x in soll[i1:i2]), "ist": " ".join(x[2] for x in erk[j1:j2]),
                "schnitt_abstand": round(t - naechster, 2), "take_schnitt": min(abs(t - x) for x in takes) < 1.2})
(HIER / "pruef_ton.json").write_text(json.dumps(abw, ensure_ascii=False, indent=1), encoding="utf-8")
print(f"{geraet}, Modell {modell}: {len(erk)} Wörter erkannt, {len(soll)} erwartet, Übereinstimmung {sm.ratio():.3f}, {len(abw)} Abweichungen")
print("Abweichungen näher als 1,2 s an einem Schnitt (Soll -> erkannt):")
for a in abw:
    if abs(a["schnitt_abstand"]) < 1.2:
        print(f"  {a['t']:7.1f} s {'TAKE ' if a['take_schnitt'] else 'Pause'}  {a['soll'][:60]!r} -> {a['ist'][:60]!r}")
