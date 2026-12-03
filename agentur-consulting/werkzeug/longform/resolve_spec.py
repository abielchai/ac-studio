"""Schreibt resolve_spec.json: alles, was in die Resolve-Timeline gehört (A-Roll-Stücke, B-Roll-Teile, Ton, Marker für Grafik).
Aufruf: VARIANTE=2 python resolve_spec.py"""
import json, re, sys
from pathlib import Path
HIER = Path(__file__).parent
sys.path.insert(0, str(HIER))
import brolle, grafik, folien
from brolle import FPS, WAHL, finde, pult, pult_id

PLAN = json.loads((HIER / "plan.json").read_text(encoding="utf-8"))
HF = HIER.parent / "HyperFrames"
spec = dict(fps="29.97", bilder=PLAN["bilder"], aroll=str(HIER.parent / "A-Roll" / "DSC_1385.MOV"),
            stuecke=[dict(f0=s["f0"], n=s["n"], bild=s["bild"]) for s in PLAN["stuecke"]], broll=[], marker=[], ton=[])

def ab_von(name, i, pfad, ab):
    e = pult(pult_id(name, i))
    if e.get("pfad") and Path(e["pfad"]).name.lower() == Path(pfad).name.lower() and e.get("ab") is not None:
        return float(e["ab"])
    return ab

vis = grafik.ordne(grafik.loese(folien.VISUALS))
for v in vis:
    if v["m"] == "broll":
        w = WAHL[v["name"]]
        teile = w.get("teile") or [(w["datei"], w["ab"], 0.0)]
        grenzen = [v["t0"]] + [t for _, _, t in teile[1:]] + [v["t1"]]
        for i, (datei, ab, _) in enumerate(teile):
            pfad = str(finde(datei))
            b0, b1 = round(grenzen[i] * FPS), round(grenzen[i + 1] * FPS)
            if i == len(teile) - 1:
                b1 += 2                                   # wie im Film: letzte B-Roll 2 Bilder länger (deckt den Schnitt)
            idn = i if "teile" in w else None
            spec["broll"].append(dict(name=v["name"], teil=i, pfad=pfad, ab=ab_von(v["name"], idn, pfad, ab), bild=b0, n=b1 - b0))
    else:
        text = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", v.get("h", ""))).strip()
        spec["marker"].append(dict(bild=round(v["t0"] * FPS), n=max(1, round((v["t1"] - v["t0"]) * FPS)), art=v["m"], text=text[:200]))

# B-Rolls dürfen sich nicht überlappen (im Film lag die nächste einfach obenauf)
spec["broll"].sort(key=lambda b: b["bild"])
for b, c in zip(spec["broll"], spec["broll"][1:]):
    b["n"] = min(b["n"], c["bild"] - b["bild"])

# Ton: Lautstärken lassen sich in Resolve nicht per Skript setzen -> als fertige WAVs mit eingerechnetem Pegel (in Resolve frei änderbar)
import subprocess
import numpy as np
TON = HIER.parent / "Export" / "Resolve" / "Ton v5"
TON.mkdir(parents=True, exist_ok=True)
html = (Path(r"C:\Users\<nutzer>\Documents\Agentur Consulting\YouTube\01 - Version 2 (Effekte)") / "index.html").read_text(encoding="utf-8")
for m in re.finditer(r'<audio id="([^"]+)"([^>]*)>', html):
    idn, rest = m.groups()
    if re.search(r"fx_(karten|kacheln)", rest):      # Geräusche der Kartenwand/Kacheln: die Grafik dazu fehlt in der Resolve-Fassung
        continue
    g = lambda k: re.search(k + r'="([^"]*)"', rest).group(1)
    src, st, du, vol = HF / g("src").replace("/", chr(92)), float(g("data-start")), float(g("data-duration")), float(g("data-volume"))
    if idn == "stimme":
        ziel = HF / "assets" / "stimme.wav"
    elif idn == "musik":
        ziel = TON / "Musik (Pegel eingerechnet).wav"
        auto = re.search(r"data-automation='([^']*)'", rest)
        roh = subprocess.run(["ffmpeg", "-v", "error", "-i", str(src), "-f", "f32le", "-ac", "2", "-ar", "48000", "-"], capture_output=True, check=True).stdout
        x = np.frombuffer(roh, dtype=np.float32).reshape(-1, 2).copy()
        zeit = np.arange(len(x)) / 48000
        if auto:
            pk = json.loads(auto.group(1))["lanes"][0]["points"]
            hk = np.interp(zeit, [q["t"] for q in pk], [q["v"] for q in pk])
        else:
            hk = np.full(len(x), vol)
        x *= hk[:, None].astype(np.float32)
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "f32le", "-ac", "2", "-ar", "48000", "-i", "-", "-c:a", "pcm_s24le", str(ziel)], input=x.tobytes(), check=True)
    else:
        ziel = TON / f"{idn}_{src.stem}.wav"
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(src), "-af", f"volume={vol}", "-ar", "48000", "-ac", "2", "-c:a", "pcm_s24le", str(ziel)], check=True)
    spec["ton"].append(dict(id=idn, pfad=str(ziel), start=st, dauer=du, vol=vol))
(HIER / "resolve_spec.json").write_text(json.dumps(spec, ensure_ascii=False, indent=1), encoding="utf-8")
print(len(spec["stuecke"]), "A-Roll-Stücke,", len(spec["broll"]), "B-Roll-Teile,", len(spec["marker"]), "Marker,", len(spec["ton"]), "Tonclips")
