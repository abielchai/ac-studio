"""Schreibt daten.json für die Seite B-Roll-Kontrolle aus dem Abdruck der Timeline (jetzt.json) und den Wortzeiten (plan.json)."""
import json, os, re, sys, time
AD = r"D:\Agentur Consulting\03. YouTube\01 - 26 Agenturen geholfen\Arbeitsdateien"
ZIEL = os.path.join(os.path.expanduser("~"), "Documents", "Agentur Consulting", "YouTube", "01 - B-Roll-Kontrolle", "daten.json")
F = 30000 / 1001; T0 = 108000
A = json.load(open(sys.argv[1] if len(sys.argv) > 1 else "jetzt.json", encoding="utf-8"))
W = json.load(open(os.path.join(AD, "plan.json"), encoding="utf-8"))["worte"]
C = A["spuren"]["video2"]["clips"]; ENDE = A["ende"] - T0
G = []
for c in C:
    s, e = c["start"] - T0, c["ende"] - T0
    if G and s - G[-1][-1][1] <= 105: G[-1].append((s, e, c))
    else: G.append([(s, e, c)])
tc = lambda t: "%d:%02d" % (t // 60, t % 60)
def info(c):
    e, N = c["eig"], c.get("nodes") or []
    werk = [w for n in N for w in (n[2] or [])]
    lut = [os.path.basename(n[1]).rsplit(".", 1)[0] for n in N if n[1]]
    Z = []
    Z.append(("Nodes", "%d" % len(N) + (" – nur ein Node" if len(N) == 1 else ""), len(N) == 1))
    Z.append(("LUT", ", ".join(lut) if lut else "keine LUT im Grade", not lut))
    zaehl = lambda k: sum(1 for w in werk if k in w)
    teile = []
    for k, n in (("Power Windows", "Fenster"), ("HSL Qualifier", "Qualifier"), ("Blur, Sharpen", "Unschärfe/Schärfe"), ("HDR", "HDR-Räder"), ("Custom Curves", "Kurven"), ("Hue vs Sat", "Hue-vs-Sat"), ("Log Grade", "Log-Räder"), ("Parallel Mixer", "Parallel-Mixer")):
        if zaehl(k): teile.append("%d× %s" % (zaehl(k), n))
    Z.append(("Im Grade", ", ".join(teile) if teile else "nur Primärkorrektur", False))
    nr = [w for w in werk if re.search(r"noise|denois|rausch", w, re.I)]
    Z.append(("Rauschminderung", ", ".join(sorted(set(nr))) if nr else "von Resolve in keinem Node gemeldet", False))
    d = e.get("Distortion", 0) or 0
    Z.append(("Objektivkorrektur", "Verzeichnung %.3f" % d if abs(d) > 1e-4 else "keine (Verzeichnung 0)", False))
    zoom, rot = e.get("ZoomX", 1), e.get("RotationAngle", 0)
    lage = "Zoom %.2f" % zoom + (", verschoben %d / %d px" % (round(e.get("Pan", 0)), round(e.get("Tilt", 0))) if abs(e.get("Pan", 0)) + abs(e.get("Tilt", 0)) > 0.5 else "") + (", gedreht %.1f°" % rot if abs(rot) > 0.05 else "")
    Z.append(("Bildlage", lage if zoom != 1 or "," in lage else "unverändert", False))
    Z.append(("Quelle", "ab %.1f s im Clip" % (c["links"] / F), False))
    return [list(z) for z in Z]
D = []
for i, g in enumerate(G):
    a, b = max(0, g[0][0] - 60), min(ENDE, g[-1][1] + 45); t0 = a / F; dauer = (b - a) / F
    clips = [dict(name=c["name"], kurz=re.sub(r"^\d{4}-\d\d (Team )?", "", c["name"]).rsplit(".", 1)[0], tc=tc(s / F), t0=s / F,
                  r0=round((s - a) / F, 3), r1=round((e - a) / F, 3), info=info(c)) for s, e, c in g]
    worte = [dict(x=w["text"], t=round(w["start"] - t0, 3), e=0, b=int(any(w["end"] > k["t0"] and w["start"] < k["t0"] + k["r1"] - k["r0"] for k in clips)))
             for w in W if w["end"] > t0 and w["start"] < t0 + dauer]
    for j, w in enumerate(worte): w["e"] = worte[j + 1]["t"] if j + 1 < len(worte) else round(dauer, 3)
    mp4 = os.path.join(os.path.dirname(AD), "Export", "B-Roll-Kontrolle", "s%02d.mp4" % (i + 1))
    D.append(dict(nr=i + 1, datei="s%02d" % (i + 1), t0=round(t0, 3), dauer=round(dauer, 3), stand=int(os.path.getmtime(mp4)) if os.path.exists(mp4) else 0,
                  satz=" ".join(w["x"] for w in worte if w["b"]), clips=clips, worte=worte))
json.dump(D, open(ZIEL, "w", encoding="utf-8"), ensure_ascii=False)
print(len(D), "Stellen,", sum(len(d["clips"]) for d in D), "Clips,", round(sum(d["dauer"] for d in D)), "s")
for d in D[:3] + D[12:14]: print(d["nr"], tc(d["t0"]), [c["kurz"] for c in d["clips"]], "|", d["satz"]); 
print(D[0]["clips"][0]["info"])
