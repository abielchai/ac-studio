"""Schnitt des ganzen Videos (YouTube 01). Ersetzt schnitt.py (das war nur die Probe).

  python plan.py plan    Takes -> plan.json (Stücke auf Kamerabildern, Wörter in neuer Zeit); druckt eine Kontrolle
  python plan.py ton     Stimme aus dem Screenrecording zusammensetzen -> HyperFrames\\assets\\stimme.wav / .m4a
  python plan.py proxy   Vorschau-A-Roll (Platzhalterfarbe E, 2560x1440) in 60-s-Stücken -> HyperFrames\\assets\\aroll\\

Zeitbasis ist die Kamera: 30000/1001 Bilder pro Sekunde. Ein Stück = ganze Kamerabilder, der Ton wird passend
dazu aus dem Screenrecording geholt (Versatz gemessen, siehe versatz()).
Takes: (erste Wörter, letzte Wörter, frühester Beginn in Screen-Sekunden). Es gilt der letzte vollständige Anlauf.
"""
import json
import subprocess
import sys
from pathlib import Path
import numpy as np

HIER = Path(__file__).parent
PROJEKT = HIER.parent
AROLL = PROJEKT / "A-Roll" / "DSC_1385.MOV"
SCREEN = PROJEKT / "Screenrecordings" / "CleanShot 2026-11-17 at 21.04.46.mp4"
HF = PROJEKT / "HyperFrames"
FPS = 30000 / 1001
SR = 48000
PAUSE_AB, PAUSE_AUF = 0.65, 0.38     # Pausen ab 0,65 s werden auf 0,38 s gekürzt
VOR, NACH = 0.12, 0.22               # Luft vor dem ersten und nach dem letzten Wort eines Takes

# (Kapitel, erste Wörter, letzte Wörter, frühester Beginn)
TAKES = [
    # Abiel 23.11.: Anfang wieder wie vor dem 22.11. – Versprechen mit Proof zuerst, die 95-%-Zahl nicht am Anfang.
    # (Fakten-Hook vom 22.11.: vorab-a „laut Unternehmensregister…“, hook, vorab-b „Was du hier bekommst…“; Stand in plan_v3.json.)
    ("hook", "in den letzten Jahren habe ich sechsundzwanzig Agenturinhabern geholfen, zu ihren ersten", "ähnliche Umsätze zu erreichen.", 59.5),
    ("vorab", "Kurzer Disclaimer vorab", "schon mehrfach gehittet haben.", 92.0),
    ("vorstellung", "Mein Name ist Sprecher und ich habe in den letzten sieben", "zum Marktführern gemacht.", 150.0),
    ("p1", "Punkt Nummer eins, den alle Seven Figure Agenturen ausnahmslos", "beide Punkte im Detail an.", 184.0),
    ("p1", "dein Offer ist, wenn du Seven Figure gehen willst, logischerweise", "Arbeit irgendwem abnimmst.", 228.5),
    ("p1", "Keine Seven Figure Agentur, mit der wir gearbeitet haben, ist einfach nur dafür da", "Bewerber und Mitarbeiter.", 272.0),
    ("p1", "Und was macht ein starkes Angebot", "drei Punkte im Detail an.", 292.0),
    ("p1-garantie", "Eine starke Garantie ist oftmals", "zum Erfolg zwingen, könnte man sagen.", 312.0),
    ("p1-zielgruppe", "Kurz zur Zielgruppe, wem du", "Angebot millionenfähig zu machen.", 402.0),
    ("p1-usp", "Punkt Nummer zwei ist, einen wahren USP", "dass es funktioniert\", sagst du:", 450.0),
    ("p1-usp", "Hey, lieber Kunde, wenn du bei mir kaufst, musst du mir gar nicht", "Bewerberpool oder Anfragenpool.", 506.0),
    ("p1-burggraben", "Der dritte Punkt, den du als Seven-Figure-Agentur beachten solltest", "keine Sales zu machen.", 596.0),
    ("p2", "Punkt Nummer zwei, der siebenstellige Agentureninhabern", "Sales und Marketing priorisierst.", 690.0),
    ("p2", "Denn was dabei wichtig zu wissen ist: KI ist ganz lange ein Shiny Object, bevor es dir", "nämlich Sales und Marketing.", 765.0),
    ("p2", "Denn viele haben Angst, dass ihr Fulfillment", "Das macht überhaupt keinen Sinn.", 824.0),
    ("p2", "das heißt, was ich dir hier mitgeben kann", "Davor auf gar keinen Fall.", 853.0),
    ("p3", "Punkt Nummer drei und vielleicht der wichtigste Punkt vom gesamten Video ist: Sie haben kein Loser Mindset", "kein Loser Mindset,", 927.0),
    ("p3", "Wenn die Strategie, die ich dir hier gesagt habe, wie du ein Offer aufbaust, dass du Sales", "was sie eigentlich schaffen könnten.", 938.0),
    ("p3", "Denn der Markt ist nicht das Problem.", "warum etwas nicht geht,", 995.0),
    ("p3", "sind einfach Dinge, die dein Kopf dir einredet, damit du dich nicht schlecht fühlen musst, wenn", "Absolute Ausrede.", 1112.0),
    ("p3-geld", "und ein Mindset, was alle Gewinneragenturen ausnahmslos haben", "faktisch falsch und whack.", 1130.0),
    ("p3-sales", "Ein zweites Mindset, was ganz viele Leute bremst", "Sales oder Money Mindset hast.", 1167.0),
    ("p3-sales", "denn die Seven-Figure-Agenturen-Haber sind ausnahmslos so", "sondern sie sehen:", 1245.0),
    ("p3-sales", "Okay, ich fühle mich unwohl.\" Wenn es aber jetzt faktisch", "Das ist super, super wichtig.", 1283.0),
    ("p3-coach", "Das dritte Kern-Mindset ist, die Gewinneragenturen-Haber übernehmen", "Art und Weise zu machen?\"", 1301.0),
    ("p3-coach", "das heißt, sich einzureden", "du kannst einfach mehr reißen.", 1380.0),
    ("p4", "Der vierte Punkt, den jede siebenstellige Agentur", "sogar Abmahnungen bekommen.", 1459.0),
    ("p4", "Und was wir gemerkt haben, was der beste Weg ist, um als Agenturinhaber wirklich", "aber es funktioniert faktisch.", 1510.0),
    ("p4", "Das Problem ist nur, du kannst vielleicht zweihundert", "Leute terminieren.", 1550.0),
    ("p4", "bei einer Cold Mail hingegen, gerade wenn", "kleines Freebie mit einbaust", 1569.0),
    ("p4", "und das wird automatisiert und skalierbar", "zu kombinieren und zu bewerben.", 1588.0),
    ("schluss", "Wenn du es wissen willst, wie wir diese Prinzipien", "Dein Sprecher.", 1794.0),
]

W = [w for w in json.loads((HIER / "transkript_screen2.json").read_text(encoding="utf-8"))["words"] if w["type"] == "word"]
norm = lambda s: s.lower().strip(" ,.?!:;\"„“”'-…")


def finde(phrase, ab, ende=False):
    ziel = [norm(x) for x in phrase.split()]
    for i in range(len(W) - len(ziel) + 1):
        if W[i]["start"] >= ab and all(norm(W[i + j]["text"]) == ziel[j] for j in range(len(ziel))):
            return i + len(ziel) - 1 if ende else i
    raise SystemExit(f"nicht gefunden: {phrase!r} ab {ab}")


def ton_roh(datei, rate, kanaele=1):
    r = subprocess.run(["ffmpeg", "-v", "error", "-i", str(datei), "-vn", "-ac", str(kanaele), "-ar", str(rate), "-f", "s16le", "-"],
                       capture_output=True, check=True)
    a = np.frombuffer(r.stdout, dtype=np.int16)
    return a.reshape(-1, kanaele) if kanaele > 1 else a


def versatz_messen():
    """Screenzeit minus Kamerazeit an mehreren Stellen (Hüllkurven-Korrelation). Ergebnis: versatz.json mit a + b*t."""
    rate, grob = 8000, 4                                    # Hüllkurve auf 2 kHz
    k = np.abs(ton_roh(AROLL, rate).astype(np.float32))
    s = np.abs(ton_roh(SCREEN, rate).astype(np.float32))
    huelle = lambda x: x[:len(x) // grob * grob].reshape(-1, grob).mean(1)
    k, s, r2 = huelle(k), huelle(s), rate // grob
    punkte = []
    for mitte in range(120, 1740, 180):                     # Kamerazeit
        fenster = 40 * r2
        a = k[mitte * r2:mitte * r2 + fenster]
        a = a - a.mean()
        beste, werte = None, []
        for lag in range(int(40.75 * r2), int(41.35 * r2)):
            b = s[mitte * r2 + lag:mitte * r2 + lag + fenster]
            b = b - b.mean()
            werte.append(float(a @ b / (np.linalg.norm(a) * np.linalg.norm(b) + 1e-9)))
        i = int(np.argmax(werte))
        fein = 0.0
        if 0 < i < len(werte) - 1:
            y0, y1, y2 = werte[i - 1], werte[i], werte[i + 1]
            fein = 0.5 * (y0 - y2) / (y0 - 2 * y1 + y2)
        punkte.append((mitte + 20, (int(40.75 * r2) + i + fein) / r2, werte[i]))
        print(f"  Kamera {mitte + 20:5d} s: Versatz {punkte[-1][1]:.4f} s, Güte {werte[i]:.2f}")
    gut = [(t, v) for t, v, g in punkte if g > 0.5]
    b, a = np.polyfit([t for t, _ in gut], [v for _, v in gut], 1)
    rest = max(abs(a + b * t - v) for t, v in gut)
    print(f"  Versatz = {a:.4f} + {b * 1e6:.1f} µs pro s; größte Abweichung {rest * 1000:.1f} ms")
    (HIER / "versatz.json").write_text(json.dumps({"a": float(a), "b": float(b)}), encoding="utf-8")


def versatz():
    d = json.loads((HIER / "versatz.json").read_text(encoding="utf-8"))
    return lambda kamera_t: d["a"] + d["b"] * kamera_t


def plane():
    if not (HIER / "versatz.json").exists():
        versatz_messen()
    v = versatz()
    kam = lambda screen_t: (screen_t - v(screen_t - 41.05))            # Screenzeit -> Kamerazeit
    stuecke, worte, takes, bild = [], [], [], 0
    for nr, (kapitel, erste, letzte, ab) in enumerate(TAKES):
        i0 = finde(erste, ab)
        i1 = finde(letzte, W[i0]["start"], ende=True)
        takes.append({"nr": nr, "kapitel": kapitel, "bild": bild, "screen": W[i0]["start"]})
        # Ein Take darf nie in das Nachbarwort des verworfenen Anlaufs hineinreichen (sonst hört man einen Wortrest).
        start = W[i0]["start"] - VOR
        if i0 > 0:
            start = max(start, min(W[i0]["start"] - 0.03, W[i0 - 1]["end"] + 0.03))
        for i in range(i0, i1 + 1):
            ende = None
            if i == i1:
                ende = W[i]["end"] + NACH
                if i + 1 < len(W):
                    ende = max(W[i]["end"] + 0.04, min(ende, W[i + 1]["start"] - 0.03))
            elif W[i + 1]["start"] - W[i]["end"] >= PAUSE_AB:
                ende = W[i]["end"] + PAUSE_AUF * 0.45
            if ende is None:
                continue
            f0 = round(kam(start) * FPS)
            n = max(1, round(kam(ende) * FPS) - f0)
            echt = f0 / FPS + v(f0 / FPS)                                  # Screenzeit des ersten Bildes
            j = len(worte)
            k0 = next(k for k in range(i0, i1 + 1) if W[k]["start"] >= start - 1e-6)
            for k in range(k0, i + 1):
                if W[k]["start"] < start - 1e-6 or any(x["i"] == k for x in worte[-3:]):
                    continue
                worte.append({"i": k, "text": W[k]["text"], "start": round(bild / FPS + W[k]["start"] - echt, 3),
                              "end": round(bild / FPS + W[k]["end"] - echt, 3)})
            # "eng": An dieser Kante liegt das Nachbarwort des verworfenen Anlaufs näher als 0,1 s -> längere Tonblende
            eng_a = bool(not stuecke or stuecke[-1]["take"] != nr) and i0 > 0 and W[i0]["start"] - W[i0 - 1]["end"] < 0.1
            eng_e = i == i1 and i + 1 < len(W) and W[i + 1]["start"] - W[i]["end"] < 0.1
            stuecke.append({"f0": f0, "n": n, "bild": bild, "screen": round(echt, 4), "take": nr, "take_ende": i == i1,
                            "eng_a": eng_a, "eng_e": eng_e})
            bild += n
            if i < i1:
                start = W[i + 1]["start"] - PAUSE_AUF * 0.55
        takes[-1]["bild_ende"] = bild
    # Takes dürfen umgestellt sein (Anfang), aber kein Kamerabild darf zweimal vorkommen
    nach_quelle = sorted(stuecke, key=lambda s: s["f0"])
    for a, b in zip(nach_quelle, nach_quelle[1:]):
        if b["f0"] < a["f0"] + a["n"]:
            raise SystemExit(f"Stücke überlappen in der Quelle: {a} / {b}")
    plan = {"fps": "30000/1001", "bilder": bild, "dauer": bild / FPS, "takes": takes, "stuecke": stuecke,
            "worte": [{k: x[k] for k in ("text", "start", "end")} for x in worte]}
    (HIER / "plan.json").write_text(json.dumps(plan, ensure_ascii=False), encoding="utf-8")
    return plan


def kontrolle(plan):
    wt = plan["worte"]
    for t in plan["takes"]:
        a, e = t["bild"] / FPS, t["bild_ende"] / FPS
        ws = [w["text"] for w in wt if a - 0.01 <= w["start"] < e]
        print(f"{t['nr']:2d} {t['kapitel']:14s} {a:7.1f} s  {e - a:5.1f} s  {' '.join(ws[:5])} … {' '.join(ws[-4:])}")
    print(f"gesamt {plan['dauer'] / 60:.2f} min, {plan['bilder']} Bilder, {len(plan['stuecke'])} Stücke, {len(wt)} Wörter")


def ton(plan):
    roh = ton_roh(SCREEN, SR, 2).astype(np.float32)
    aus = np.zeros((round(plan["bilder"] * SR / FPS), 2), dtype=np.float32)
    blende = np.linspace(0, 1, int(0.010 * SR), dtype=np.float32)[:, None]
    for s in plan["stuecke"]:
        z0, z1 = round(s["bild"] * SR / FPS), round((s["bild"] + s["n"]) * SR / FPS)
        q0 = round(s["screen"] * SR)
        teil = roh[q0:q0 + (z1 - z0)].copy()
        lang = np.linspace(0, 1, int(0.026 * SR), dtype=np.float32)[:, None] ** 1.5      # an engen Kanten: 26 ms, weicher Verlauf
        ba, be = (lang if s.get("eng_a") else blende), (lang if s.get("eng_e") else blende)
        teil[:len(ba)] *= ba
        teil[-len(be):] *= be[::-1]
        aus[z0:z0 + len(teil)] = teil
    tmp = HIER / "stimme_roh.wav"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "s16le", "-ar", str(SR), "-ac", "2", "-i", "-", str(tmp)],
                   input=np.clip(aus, -32768, 32767).astype(np.int16).tobytes(), check=True)
    vor = "highpass=f=70,acompressor=threshold=-20dB:ratio=3:attack=5:release=120:knee=4:makeup=1"
    m = subprocess.run(["ffmpeg", "-hide_banner", "-i", str(tmp), "-af", vor + ",loudnorm=I=-14:TP=-1.5:LRA=9:print_format=json", "-f", "null", "-"],
                       capture_output=True, text=True).stderr
    j = json.loads(m[m.rindex("{"):m.rindex("}") + 1])
    zwei = (f"loudnorm=I=-14:TP=-1.5:LRA=9:measured_I={j['input_i']}:measured_TP={j['input_tp']}:measured_LRA={j['input_lra']}:"
            f"measured_thresh={j['input_thresh']}:offset={j['target_offset']}:linear=true")
    (HF / "assets").mkdir(parents=True, exist_ok=True)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(tmp), "-af", f"{vor},{zwei},alimiter=limit=-1.5dB:level=disabled,aresample={SR}",
                    "-c:a", "pcm_s24le", str(HF / "assets" / "stimme.wav")], check=True)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(HF / "assets" / "stimme.wav"), "-c:a", "aac", "-b:a", "192k",
                    str(HF / "assets" / "stimme.m4a")], check=True)
    m = subprocess.run(["ffmpeg", "-hide_banner", "-i", str(HF / "assets" / "stimme.wav"), "-af", "ebur128=peak=true", "-f", "null", "-"],
                       capture_output=True, text=True).stderr
    print("Stimme vorher:", j["input_i"], "LUFS | nachher:", m[m.rindex("Integrated loudness"):].replace("\n", " ")[:260])


# Abiel 23.11.: Farbe nach seinem Referenzbild (grade_ref.py) statt Platzhalter (AC-Look + yt01_E, Stand: plan_vor_grade.py)
# Runde 2 (abends: „cartoony, flächig“): Variante D aus grade_v2.py, dazu feine Schärfe + Korn und weniger Kompression
FARB_LUT = Path(__file__).parent / "luts" / "yt01_v2_E_65.cube"      # E = D mit etwas tieferen Mitten (Gesicht wie Referenz)
SCHAERFE_KORN = "unsharp=5:5:0.45:5:5:0,unsharp=13:13:0.2:5:5:0"   # feine Schärfe + etwas Klarheit, auf YUV; kein Filmkorn (Auftraggeber)


def proxy(plan, ziel=None):
    esc = lambda p: str(p).replace("\\", "/").replace(":", "\\:")
    lut = esc(FARB_LUT)
    wahl = "+".join(f"between(n,{s['f0']},{s['f0'] + s['n'] - 1})" for s in plan["stuecke"])
    kette = (f"select='{wahl}',setpts=N/({plan['fps']})/TB,format=gbrp16le,lut3d=file='{lut}':interp=tetrahedral,"
             f"scale=2560:1440:flags=bicubic:out_color_matrix=bt709:out_range=pc,format=yuvj420p,{SCHAERFE_KORN}")
    (HIER / "proxy_filter.txt").write_text(kette, encoding="utf-8")
    ziel = Path(ziel) if ziel else HF / "assets" / "aroll"
    ziel.mkdir(parents=True, exist_ok=True)
    subprocess.run(["ffmpeg", "-v", "error", "-stats", "-y", "-i", str(AROLL), "-an", "-/vf", str(HIER / "proxy_filter.txt"),
                    "-r", plan["fps"], "-c:v", "libx264", "-preset", "fast", "-crf", "17", "-g", "30", "-keyint_min", "30",
                    "-sc_threshold", "0", "-color_range", "pc", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709",
                    "-f", "segment", "-segment_time", "60", "-reset_timestamps", "1", "-segment_format", "mp4",
                    "-segment_format_options", "movflags=+faststart", str(ziel / "a%03d.mp4")], check=True)
    print("Proxy fertig:", len(list(ziel.glob("a*.mp4"))), "Stücke")


def proxy_anfang(plan, alt_datei="plan_v2.json"):
    """Nur den neu geordneten Anfang (bis Punkt 1) als eigenes Vorschau-Stück rechnen -> aroll\\anfang.mp4 + anfang.json.
    Ab Punkt 1 sind die Stücke dieselben wie im alten Plan; grafik.py spielt dafür die alten 60-s-Stücke versetzt ab."""
    alt = json.loads((HIER / alt_datei).read_text(encoding="utf-8"))
    p1_alt = next(t["bild"] for t in alt["takes"] if t["kapitel"] == "p1")
    p1_neu = next(t["bild"] for t in plan["takes"] if t["kapitel"] == "p1")
    teile = [s for s in plan["stuecke"] if s["bild"] < p1_neu]
    ss = max(0.0, min(s["f0"] for s in teile) / FPS - 2.0)
    esc = lambda p: str(p).replace("\\", "/").replace(":", "\\:")
    look = esc(r"C:\Users\<nutzer>\Documents\Agentur Consulting\Plugin\agentur-consulting\skills\ad\luts\AC_NLog_to_Look_w2.cube")
    e = esc(HIER / "luts" / "yt01_E.cube")
    n = len(teile)
    fc = f"[0:v]fps={plan['fps']},split={n}" + "".join(f"[s{k}]" for k in range(n)) + ";"
    for k, s in enumerate(teile):
        a, b = (s["f0"] - 0.3) / FPS - ss, (s["f0"] + s["n"] - 0.3) / FPS - ss
        fc += f"[s{k}]trim=start={a:.5f}:end={b:.5f},setpts=PTS-STARTPTS[t{k}];"
    fc += "".join(f"[t{k}]" for k in range(n)) + f"concat=n={n}:v=1:a=0,format=gbrp16le,lut3d=file='{look}':interp=tetrahedral,"
    fc += f"lut3d=file='{e}':interp=tetrahedral,scale=2560:1440:flags=bicubic:out_color_matrix=bt709:out_range=pc,format=yuvj420p[v]"
    (HIER / "proxy_anfang_filter.txt").write_text(fc, encoding="utf-8")
    ziel = HF / "assets" / "aroll" / "anfang.mp4"
    dauer = max(s["f0"] + s["n"] for s in teile) / FPS - ss + 1
    subprocess.run(["ffmpeg", "-v", "error", "-stats", "-y", "-ss", f"{ss:.3f}", "-t", f"{dauer:.3f}", "-i", str(AROLL), "-an",
                    "-/filter_complex", str(HIER / "proxy_anfang_filter.txt"), "-map", "[v]", "-frames:v", str(p1_neu),
                    "-r", plan["fps"], "-c:v", "libx264", "-preset", "veryfast", "-crf", "21", "-g", "30",
                    "-color_range", "pc", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709",
                    "-movflags", "+faststart", str(ziel)], check=True)
    (HF / "assets" / "aroll" / "anfang.json").write_text(json.dumps({"bilder_neu": p1_neu, "bilder_alt": p1_alt}), encoding="utf-8")
    print(f"Anfang: {p1_neu} Bilder (vorher {p1_alt}), {n} Stücke -> {ziel}")


if __name__ == "__main__":
    modus = sys.argv[1] if len(sys.argv) > 1 else "plan"
    if modus == "versatz":
        versatz_messen()
    elif modus == "plan":
        kontrolle(plane())
    else:
        p = json.loads((HIER / "plan.json").read_text(encoding="utf-8"))
        {"ton": ton, "proxy": proxy, "proxy_anfang": proxy_anfang}[modus](p)
