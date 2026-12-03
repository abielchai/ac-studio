"""Mix aus index.html (Version 2) mit ffmpeg nachbauen und messen – nur Ton, kein Bild.

  python mix_probe.py            -> ganze Länge: Stems (Stimme, Musik mit Kurve, Geräusche) + Mix nach musik/mix_probe/,
                                    Messwerte (gesamt, je Kapitel, Musik je Abschnitt, Geräusche, Sprünge an den Kapitelkarten)
                                    und die Hörprobe musik/hoerprobe_24-11.mp3 (Hook, Kapitelwechsel, B-Roll-Montage)
  python mix_probe.py 60         -> nur die ersten 60 s (schnell, ohne Hörprobe)
Ziel: gesamt -14 LUFS, Spitze unter -1 dBFS; Musik im Hook etwa -28, danach etwa -36 LUFS; kein Sprung über etwa 6 dB in 0,5 s.
Der Ordner musik/mix_probe darf jederzeit gelöscht werden. Fassung vom 23.11.: schrieb nur hoerprobe_v2_<N>s.mp3.
"""
import array
import json
import math
import re
import subprocess
import sys
from pathlib import Path

HIER = Path(__file__).parent
V2 = Path(r"C:\Users\<nutzer>\Documents\Agentur Consulting\YouTube\01 - Version 2 (Effekte)")
AUS = HIER / "musik" / "mix_probe"
KAPITEL = [("Hook", 0.0), ("Punkt 1", 58.3), ("Punkt 2", 422.6), ("Punkt 3", 593.0), ("Punkt 4", 1018.8), ("Schluss", 1284.0)]


def lies_tags():
    html = (V2 / "index.html").read_text(encoding="utf-8")
    tags = []
    for t in re.findall(r"<audio ([^>]*)>", html):
        a = dict(re.findall(r'([\w-]+)="([^"]*)"', t))
        au = re.search(r"data-automation='([^']*)'", t)
        tags.append({"id": a.get("id", ""), "src": a["src"], "start": float(a["data-start"]), "dauer": float(a["data-duration"]),
                     "vol": float(a.get("data-volume", 1)), "kurve": json.loads(au.group(1))["lanes"][0]["points"] if au else None})
    return tags


def baue(tags, ziel, n):
    """Mischt die Spuren `tags` (wie HyperFrames: Start, Dauer, Lautstärke bzw. Kurve) in eine Datei der Länge n."""
    eing, fc, labels = [], [], []
    for t in tags:
        if t["start"] >= n:
            continue
        i = len(eing) // 2
        eing += ["-i", str(V2 / t["src"])]
        f = (f"[{i}:a]aresample=48000,aformat=sample_fmts=fltp:channel_layouts=stereo,"
             f"atrim=0:{min(t['dauer'], n - t['start']):.3f},asetpts=PTS-STARTPTS")
        if t["kurve"]:
            pts = t["kurve"]
            expr = f"{pts[-1]['v']}"
            for p0, p1 in reversed(list(zip(pts, pts[1:]))):
                expr = f"if(lt(t,{p1['t']}),{p0['v']}+({p1['v']}-{p0['v']})*(t-{p0['t']})/{max(p1['t'] - p0['t'], 1e-3)},{expr})"
            f += f",volume='if(lt(t,{pts[0]['t']}),{pts[0]['v']},{expr})':eval=frame"
        else:
            f += f",volume={t['vol']}"
        ms = int(round(t["start"] * 1000))
        fc.append(f + f",adelay={ms}|{ms}[s{i}]")
        labels.append(f"[s{i}]")
    if len(labels) == 1:
        fc.append(f"{labels[0]}apad,atrim=0:{n:.3f}[m]")
    else:
        fc.append("".join(labels) + f"amix=inputs={len(labels)}:normalize=0:duration=longest,apad,atrim=0:{n:.3f}[m]")
    skript = AUS / "filter.txt"
    skript.write_text(";\n".join(fc), encoding="utf-8")
    subprocess.run(["ffmpeg", "-v", "error", "-y", *eing, "-/filter_complex", str(skript), "-map", "[m]", "-c:a", "flac",
                    "-sample_fmt", "s16", str(ziel)], check=True)
    return len(labels)


def lufs(datei, a=None, b=None):
    """(integrierte Lautheit, True Peak, lautestes 400-ms-Fenster) der Datei oder eines Ausschnitts (per atrim, nicht -ss)."""
    filt = (f"atrim={a:.3f}:{b:.3f},asetpts=PTS-STARTPTS," if a is not None else "") + "ebur128=peak=true"
    m = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", str(datei), "-af", filt, "-f", "null", "-"], capture_output=True,
                       text=True, encoding="utf-8", errors="replace").stderr
    i = [z for z in m.splitlines() if z.strip().startswith("I:")]
    p = [z for z in m.splitlines() if "Peak:" in z]
    mom = [float(z.split(" M:")[1].split()[0]) for z in m.splitlines() if " M:" in z and " S:" in z]
    return (float(i[-1].split()[1]) if i else -99.0, float(p[-1].split()[1]) if p else -99.0, max(mom) if mom else -99.0)


def rms(datei, a, b, fenster=0.5, schritt=0.25):
    roh = subprocess.run(["ffmpeg", "-v", "error", "-i", str(datei), "-af", f"atrim={a:.3f}:{b:.3f},asetpts=PTS-STARTPTS",
                          "-ac", "1", "-ar", "8000", "-f", "s16le", "-"], capture_output=True).stdout
    x = array.array("h", roh)
    n, s = int(fenster * 8000), int(schritt * 8000)
    return [10 * math.log10(sum(v * v for v in x[i:i + n]) / n / 32768 ** 2 + 1e-12) for i in range(0, len(x) - n, s)]


def sprung(datei, a, b):
    w = rms(datei, a, b)
    return max(abs(q - p) for p, q in zip(w, w[2:])), min(w), max(w)


def hoerprobe(mix, tags, n):
    """Etwa 90 s: Hook, ein Kapitelwechsel (Punkt 2), eine B-Roll-Montage nach dem Hook (aus layout_v2.json + brolle.MONTAGE)."""
    teile = [(0.0, 32.0, "Hook"), (411.0, 437.0, "Kapitelwechsel zu Punkt 2")]
    try:
        sys.path.insert(0, str(HIER))
        from brolle import MONTAGE
        brolls = json.loads((HIER / "layout_v2.json").read_text(encoding="utf-8"))["brolls"]
        fx = [t["start"] for t in tags if t["id"].startswith("fx")]
        kand = [b for b in brolls if b["t0"] > 80 and len(MONTAGE.get(b["name"], [])) >= 3 and not any(abs(b["t0"] - k) < 30 for _, k in KAPITEL)]
        mit = [b for b in kand if any(abs(b["t0"] - f) < 0.6 for f in fx)] or kand
        b = mit[0]
        teile.append((b["t0"] - 12, b["t0"] + 20, f"B-Roll-Montage „{b['name']}“ ab {b['t0']:.1f} s"))
    except Exception as e:                                      # noqa
        teile.append((690.0, 722.0, f"Mitte (keine Montage gefunden: {e})"))
    teile = [(max(0, a), min(n, b), w) for a, b, w in teile if a < n]
    fc, lab = [], []
    for k, (a, b, _) in enumerate(teile):
        fc.append(f"[0:a]atrim={a:.3f}:{b:.3f},asetpts=PTS-STARTPTS,afade=t=in:d=0.4,afade=t=out:st={b - a - 0.6:.3f}:d=0.6,apad=pad_dur=0.7[h{k}]")
        lab.append(f"[h{k}]")
    fc.append("".join(lab) + f"concat=n={len(lab)}:v=0:a=1[o]")
    ziel = HIER / "musik" / "hoerprobe_24-11.mp3"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(mix), "-filter_complex", ";".join(fc), "-map", "[o]", "-c:a", "libmp3lame",
                    "-b:a", "192k", str(ziel)], check=True)
    pos = 0.0
    print(f"Hörprobe: {ziel}")
    for a, b, w in teile:
        print(f"   ab {int(pos // 60)}:{pos % 60:04.1f}  {w} (Video {a:.0f}–{b:.0f} s)")
        pos += b - a + 0.7


if __name__ == "__main__":
    tags = lies_tags()
    gesamt = max(t["start"] + t["dauer"] for t in tags if t["id"] in ("stimme", "musik"))
    N = min(float(sys.argv[1]), gesamt) if len(sys.argv) > 1 else gesamt
    AUS.mkdir(parents=True, exist_ok=True)
    stimme = [t for t in tags if t["id"] == "stimme"]
    musik = [t for t in tags if t["id"] == "musik"]
    fx = [t for t in tags if t["id"].startswith("fx")]
    rest = [t for t in tags if t not in stimme + musik + fx]
    print(f"{len(tags)} Spuren: Stimme {len(stimme)}, Musik {len(musik)}, Geräusche {len(fx)}, sonst {len(rest)} | Länge {N:.1f} s")
    S, M, F, X = AUS / "stimme.flac", AUS / "musik.flac", AUS / "fx.flac", AUS / "mix.flac"
    baue(stimme + rest, S, N)
    baue(musik, M, N)
    baue(fx, F, N)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(S), "-i", str(M), "-i", str(F), "-filter_complex",
                    "[0:a][1:a][2:a]amix=inputs=3:normalize=0:duration=longest[m]", "-map", "[m]", "-c:a", "flac", "-sample_fmt", "s16", str(X)], check=True)
    for name, d in (("Mix", X), ("Stimme", S), ("Musik (mit Kurve)", M), ("Geräusche", F)):
        i, p, mo = lufs(d)
        print(f"  {name:18s} {i:6.1f} LUFS, Spitze {p:6.1f} dBFS, lautestes 400-ms-Fenster {mo:6.1f} LUFS")
    print("Je Kapitel (Mix | Stimme | Musik):")
    grenzen = [k for k in KAPITEL if k[1] < N] + [("Ende", N)]
    for (name, a), (_, b) in zip(grenzen, grenzen[1:]):
        print(f"  {name:8s} {a:7.1f}–{b:7.1f} s: {lufs(X, a, b)[0]:6.1f} | {lufs(S, a, b)[0]:6.1f} | {lufs(M, a, b)[0]:6.1f} LUFS")
    print("Musik im Mix je Abschnitt:")
    print(f"  Hook 0–16,9 s: {lufs(M, 0, min(16.9, N))[0]:.1f} LUFS" + (f" | 20–56 s: {lufs(M, 20, 56)[0]:.1f}" if N > 56 else ""))
    for (name, a), (_, b) in zip(grenzen[1:], grenzen[2:]):
        if name == "Schluss":
            print(f"  {name}: {lufs(M, a + 2, b - 6)[0]:.1f} LUFS")
        else:
            print(f"  {name}: an der Karte ({a + 1:.0f}–{a + 3.2:.0f} s) {lufs(M, a + 1, a + 3.2)[0]:.1f} LUFS, danach {lufs(M, a + 8, b - 4)[0]:.1f} LUFS")
    print("Übergänge an den Kapitelkarten (RMS-Fenster 0,5 s, T-8 … T+8; größter Unterschied zweier Fenster im Abstand 0,5 s):")
    for name, a in grenzen[1:-1]:
        sm, lo, hi = sprung(M, a - 8, a + 8)
        sx = sprung(X, a - 8, a + 8)[0]
        print(f"  {name:8s} {a:7.1f} s: Musik {sm:.1f} dB (Pegel {lo:.1f} … {hi:.1f} dBFS) | Mix mit Stimme {sx:.1f} dB")
    if N > 420:
        w = rms(M, 70, 410)
        d = sorted(abs(q - p) for p, q in zip(w, w[2:]))
        print(f"  zum Vergleich innerhalb von Punkt 1 (70–410 s, die Musik atmet von selbst): Mittel {sum(d) / len(d):.1f} dB, "
              f"95 % unter {d[int(len(d) * 0.95)]:.1f} dB, größter {d[-1]:.1f} dB")
    print("Geräusche einzeln (Spitze im Mix = Spitze der Datei × Faktor):")
    arten = {}
    for t in fx:
        arten.setdefault(Path(t["src"]).name, []).append(t)
    for datei, liste in sorted(arten.items()):
        i, p, mo = lufs(V2 / liste[0]["src"])
        g = 20 * math.log10(max(1e-6, liste[0]["vol"]))
        print(f"  {datei:16s} {len(liste):2d}×  Faktor {liste[0]['vol']:.3f} ({g:+.1f} dB) -> {i + g:6.1f} LUFS, Spitze {p + g:6.1f} dBFS")
    if N >= gesamt - 1:
        hoerprobe(X, tags, N)
