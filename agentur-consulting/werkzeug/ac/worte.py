# -*- coding: utf-8 -*-
"""ac worte: Transkript mit Zeit für jedes Wort, lokal mit faster-whisper (kein Guthaben, keine Daten nach außen).

Ergebnis `worte-<modell>.json` im Speicherordner:
  worte:  [{"w": "Hallo", "von": 0.52, "bis": 0.81, "p": 0.97}, ...]   p = Sicherheit 0..1 (niedrig = genau hinhören)
  saetze: [{"von", "bis", "text"}, ...]
Was geschnitten wird (Pausen, Füllwörter, Versprecher, bester Take), entscheidet die KI beim Schneiden – das Werkzeug misst nur.
"""
import os
import re
import subprocess
import sys
import time
from pathlib import Path

import grund

HIER = Path(__file__).resolve().parent
RATE = 16000


def _ton(datei):
    import numpy as np
    r = subprocess.run(["ffmpeg", "-v", "error", "-i", str(datei), "-vn", "-ac", "1", "-ar", str(RATE), "-f", "f32le", "-"],
                       capture_output=True)
    if r.returncode or not r.stdout:
        sys.exit("ffmpeg konnte den Ton nicht lesen:\n" + r.stderr.decode(errors="replace")[-600:])
    return np.frombuffer(r.stdout, dtype=np.float32)


def messen(datei, modell="medium", sprache="de"):
    try:
        from faster_whisper import WhisperModel
    except ImportError:
        sys.exit("faster-whisper fehlt: ~/.venvs/ac/bin/pip install faster-whisper (oder AC_PYTHON auf ein Python damit setzen)")
    t0 = time.time()
    ton = _ton(datei)
    dauer = len(ton) / RATE
    fw = HIER / "fachworte.txt"
    hinweis = ", ".join(z.strip() for z in fw.read_text(encoding="utf-8").splitlines()
                        if z.strip() and not z.startswith("#")) + "." if fw.exists() else None
    geraet = None
    # Apple-Grafikchip (MPS) ist auf dem M3 Pro rund 4,5-mal so schnell wie die CPU; sonst CPU
    for dev, ct, extra in (("mps", "float16", {}), ("cpu", "int8", {"cpu_threads": os.cpu_count() or 4})):
        try:
            m = WhisperModel(modell, device=dev, compute_type=ct, **extra)
            segs, info = m.transcribe(ton, language=sprache, word_timestamps=True, beam_size=5, condition_on_previous_text=False,
                                      initial_prompt=hinweis, vad_filter=True,
                                      vad_parameters={"min_silence_duration_ms": 700, "speech_pad_ms": 200})
            segs = iter(segs)
            erstes = next(segs, None)
            geraet = dev
            break
        except Exception as e:  # MPS nicht verfügbar oder Modell passt nicht
            print(f"{dev} geht nicht ({str(e)[:80]}), weiter mit CPU", file=sys.stderr)
    if geraet is None:
        sys.exit("Whisper ließ sich weder auf MPS noch auf der CPU starten.")
    import itertools
    segs = itertools.chain([erstes] if erstes else [], segs)
    worte, saetze = [], []
    for s in segs:
        print(f"\rWorte: {s.end:.0f}/{dauer:.0f} s Ton, {time.time() - t0:.0f} s", end="", file=sys.stderr, flush=True)
        for w in s.words or []:
            text = w.word.strip()
            if not text:
                continue
            if worte and not w.word.startswith(" ") and text[0] in "-–'’":
                # Whisper teilt Bindestrich-Wörter („Cold -Mail -System“): Teilstück an das vorige Wort hängen
                v = worte[-1]
                v["w"] += text; v["bis"] = round(w.end, 2); v["p"] = round(min(v["p"], w.probability), 2)
                continue
            worte.append({"w": text, "von": round(w.start, 2), "bis": round(w.end, 2), "p": round(w.probability, 2)})
        saetze.append({"von": round(s.start, 2), "bis": round(s.end, 2), "text": s.text.strip()})
    print(file=sys.stderr)
    return {"version": 1, "datei": str(datei), "modell": modell, "sprache": sprache, "dauer": round(dauer, 2),
            "rechenzeit": round(time.time() - t0, 1), "geraet": geraet, "worte": worte, "saetze": saetze}


def holen(datei, modell="medium", sprache="de", neu=False):
    o = grund.ordner(datei)
    name = f"worte-{modell}-{sprache}.json"
    d = None if neu else grund.lade(o, name)
    if d is None:
        d = messen(Path(datei).expanduser().resolve(), modell, sprache)
        grund.sichere(o, name, d)
    return d, o


def zeilen(d, pause=0.45, hoechstens=14):
    """Lesezeilen aus den Worten: neue Zeile nach Satzende, nach einer Pause ab `pause` s oder nach `hoechstens` Worten."""
    aus, akt = [], []
    for i, w in enumerate(d["worte"]):
        akt.append(w)
        naechstes = d["worte"][i + 1] if i + 1 < len(d["worte"]) else None
        ende = w["w"][-1:] in ".?!" or naechstes is None or naechstes["von"] - w["bis"] >= pause or len(akt) >= hoechstens
        if ende:
            aus.append({"von": akt[0]["von"], "bis": akt[-1]["bis"], "text": " ".join(x["w"] for x in akt)})
            akt = []
    return aus


def pausen(d, mindest):
    """Stille zwischen zwei Worten (und vor dem ersten / nach dem letzten) ab `mindest` Sekunden."""
    aus, vorher = [], 0.0
    for w in d["worte"]:
        if w["von"] - vorher >= mindest:
            aus.append((vorher, w["von"]))
        vorher = w["bis"]
    if d["dauer"] - vorher >= mindest:
        aus.append((vorher, d["dauer"]))
    return aus


def _norm(s):
    return re.sub(r"[^\wäöüß]", "", s.lower())


def suche(d, text):
    ziel = [_norm(x) for x in text.split() if _norm(x)]
    ws = [_norm(w["w"]) for w in d["worte"]]
    treffer = []
    for i in range(len(ws) - len(ziel) + 1):
        if all(ws[i + k].startswith(ziel[k]) if k == len(ziel) - 1 else ws[i + k] == ziel[k] for k in range(len(ziel))):
            treffer.append((d["worte"][i]["von"], d["worte"][i + len(ziel) - 1]["bis"]))
    return treffer


def befehl(a):
    import json
    d, o = holen(a.datei, a.modell, a.sprache, a.neu)
    von, bis = a.von or 0, a.bis or d["dauer"] + 1
    if a.json:
        print(json.dumps(d, ensure_ascii=False))
        return
    if a.suche:
        t = suche(d, a.suche)
        print(f"„{a.suche}“: " + (", ".join(f"{grund.zeit(x)}–{grund.zeit(y)}" for x, y in t) if t else "nicht gefunden"))
        return
    if a.pausen is not None:
        ps = [(x, y) for x, y in pausen(d, a.pausen) if x >= von and y <= bis]
        print(f"{len(ps)} Pausen ab {a.pausen} s:")
        for x, y in ps:
            print(f"  {grund.zeit(x)}–{grund.zeit(y)}  ({y - x:.2f} s)")
        return
    unsicher = sum(1 for w in d["worte"] if w["p"] < 0.5)
    print(f"{Path(d['datei']).name} · {d['dauer']:.1f} s · {len(d['worte'])} Worte · Modell {d['modell']} · "
          f"{unsicher} unsichere Worte (p < 0,5) · Speicher: {o}")
    for s in zeilen(d):
        if s["bis"] > von and s["von"] < bis:
            print(f"[{grund.zeit(s['von'])}–{grund.zeit(s['bis'])}] {s['text']}")
