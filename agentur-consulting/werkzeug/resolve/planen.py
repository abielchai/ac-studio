# -*- coding: utf-8 -*-
"""Rechnet aus plan.py den Schnitt je Ad: A-Roll-Stücke (Atmer/Versprecher raus), Einstellungen, Einblendungen, Wörter.
Schreibt schnitt/<Ad>.json. Kein Resolve nötig. Aufruf: python planen.py [Ad-Name ...]"""
import json, os, re, sys
from pathlib import Path
import plan
from words import words

FPS = 30000 / 1001
HIER = Path(__file__).parent
AUGEN = json.load(open(HIER / "augen.json"))
PAUSE, VOR, NACH = 0.30, 0.08, 0.07           # Pausen ab 0,3 s auf 0,15 s kürzen
ZOOMS = [1.12, 1.42, 1.12, 1.62, 1.42, 1.12, 1.62]
F = lambda t: int(round(t * FPS))


def norm(w):
    return re.sub(r"[^\wäöüß€-]+", "", w.lower())


def schnitt(ad):
    A = plan.ADS[ad]
    ws = [w for w in words(A["take"]) if any(a - 0.05 <= w["start"] and w["end"] <= b + 0.05 for a, b in A["bereiche"])]
    pruef = [w for w in ws if re.search(r"\w-\w", w["text"]) and w["text"].lower().split("-", 1)[1].startswith(w["text"].lower().split("-")[0])]
    ws = [w for w in ws if not w["text"].rstrip(",.").endswith("-")]          # abgebrochene Wörter („Angeb--“) raus
    # Stücke im Take (Quelle) mit Pausen-Kürzung; an Bereichsgrenzen immer schneiden
    stuecke, cur = [], None
    for i, w in enumerate(ws):
        neu_bereich = i == 0 or not any(a - 0.05 <= ws[i - 1]["start"] and w["end"] <= b + 0.05 for a, b in A["bereiche"])
        if cur and not neu_bereich and w["start"] - ws[i - 1]["end"] < PAUSE:
            cur["e"] = w["end"]; cur["w"].append(w); continue
        if cur:
            stuecke.append(cur)
        cur = dict(s=w["start"], e=w["end"], w=[w])
    stuecke.append(cur)
    # Quelle -> Timeline (Frames)
    teile, pos, wort_tl = [], 0, []
    for k, s in enumerate(stuecke):
        a = s["s"] - (0.12 if k == 0 else VOR)
        b = s["e"] + (0.35 if k == len(stuecke) - 1 else NACH)
        f0, f1 = F(a), F(b)
        teile.append(dict(q0=f0, q1=f1, t0=pos))
        for w in s["w"]:
            wort_tl.append(dict(w=w["text"], s=(F(w["start"]) - f0 + pos) / FPS, e=(F(w["end"]) - f0 + pos) / FPS, q=w["start"]))
        pos += f1 - f0
    schnitte = [t["t0"] for t in teile[1:]]
    return teile, wort_tl, schnitte, pos, [dict(w=w["text"], q=w["start"]) for w in pruef]


def ereignisse(ad, wort_tl, schnitte, ende):
    A = plan.ADS[ad]
    text, idx = "", []
    for i, w in enumerate(wort_tl):
        n = norm(w["w"])
        idx.append(len(text)); text += n + " "
    def wort_bei(c):
        k = max(i for i, x in enumerate(idx) if x <= c)
        return k
    satz_ende = [i for i, w in enumerate(wort_tl) if w["w"].rstrip().rstrip('"“”„').endswith((".", "?", "!"))]
    ev = []
    # Hook: erste Einblendung ab Bild 0, bis zum ersten Schnitt nach 2,4 s (höchstens 3,4 s)
    mat, teil, art = A["hook"]
    h1 = next((c for c in schnitte if 2.4 * FPS <= c <= 3.4 * FPS), F(3.0))
    ev.append(dict(art=art, mat=mat, teil=teil, f0=0, f1=h1, text="Hook"))
    belegt = lambda f0, f1, arten: any(e["art"] in arten and not (f1 <= e["f0"] - F(1.2) or f0 >= e["f1"] + F(1.2)) for e in ev)
    for r in plan.REGELN:
        n = 0
        treffer = list(re.finditer(r["muster"], text))
        if r.get("bis_ende"):
            treffer = treffer[::-1]                   # CTA: der letzte Treffer zählt
        for m in treffer:
            if n >= r.get("max", 1):
                break
            k0, k1 = wort_bei(m.start()), wort_bei(m.end() - 1)
            t0 = wort_tl[k0]["s"] - 0.10
            f0 = F(t0)
            if r["art"] == "wort":
                f0 = F(wort_tl[k0]["s"]); f1 = f0 + F(1.9)
                if belegt(f0, f1, ("split", "voll", "karte", "wort")):
                    continue
                txt = r["text"] if r["text"] != "match" else " ".join(w["w"].strip(",.") for w in wort_tl[k0:k1 + 1])
                txt = txt[:1].upper() + txt[1:]
                ev.append(dict(art="wort", f0=f0, f1=min(f1, ende), text=txt)); n += 1; continue
            if r["art"] == "karte":
                a = max([i + 1 for i in satz_ende if i < k0] + [0])
                b = min([i for i in satz_ende if i >= k1] + [len(wort_tl) - 1])
                if b - a > 14:                       # zu langer Satz: ab Satz- oder Kommagrenze kurz vor dem Treffer
                    komma = [i + 1 for i in range(a, k0) if wort_tl[i]["w"].rstrip().endswith(",")]
                    if k0 - a > 4:
                        a = komma[-1] if komma and k0 - komma[-1] <= 8 else k0 - 1
                    weiter = ("sondern", "aber", "heißt", "dass")       # Gegensatz/Nebensatz gehört noch zur Aussage
                    ende_k = [i for i in range(max(k1, a + 3), b + 1) if wort_tl[i]["w"].rstrip().endswith((".", "?", "!")) or
                              (wort_tl[i]["w"].rstrip().endswith(",") and not (i + 1 < len(wort_tl) and wort_tl[i + 1]["w"].lower().strip(",.") in weiter))]
                    b_neu = min(ende_k[0] if ende_k else b, k1 + 8, b)
                    if not wort_tl[b_neu]["w"].rstrip().endswith((",", ".", "?", "!")):   # Limit mitten im Satz: letztes Komma davor
                        satzz = [i for i in range(max(k1, a + 3), b_neu + 1) if wort_tl[i]["w"].rstrip().endswith((",", ".", "?", "!"))]
                        b_neu = satzz[-1] if satzz else b_neu
                    b = b_neu
                f0, f1 = F(wort_tl[a]["s"] - 0.15), F(wort_tl[b]["e"] + 0.30)
                if belegt(f0, f1, ("split", "voll", "karte")):
                    continue
                ev.append(dict(art="karte", f0=f0, f1=f1, woerter=list(range(a, b + 1)),
                               text=" ".join(w["w"] for w in wort_tl[a:b + 1]))); n += 1; continue
            mat, teil = r["mat"]
            if (mat, teil) in [(e.get("mat"), e.get("teil")) for e in ev] or not os.path.exists(plan.MAT[mat]["pfad"]):
                continue
            dauer = sum(x[1] for x in plan.MAT[mat]["teile"][teil][0])
            f1 = ende if r.get("bis_ende") else f0 + F(min(max(dauer, 2.6), 4.2))
            # Schnitt in der Nähe: Wechsel genau auf den Schnitt legen (verdeckt den Sprung)
            c0 = [c for c in schnitte if f0 - F(1.0) <= c <= f0 + F(0.5)]
            if c0: f0 = c0[-1]
            c1 = [c for c in schnitte if f1 - F(0.5) <= c <= f1 + F(0.8)]
            if c1 and not r.get("bis_ende"): f1 = c1[0]
            f1 = min(f1, ende)
            if not r.get("bis_ende"):                  # vor der nächsten Einblendung enden statt ganz wegzufallen
                nxt = [e["f0"] for e in ev if e["art"] in ("split", "voll", "karte") and e["f0"] > f0]
                if nxt:
                    f1 = min(f1, min(nxt) - F(1.2))
            if f1 - f0 < F(1.5) or belegt(f0, f1, ("split", "voll", "karte")):
                continue
            ev.append(dict(art=r["art"], mat=mat, teil=teil, f0=f0, f1=f1, text=m.group(0)))
            n += 1
            if r.get("wort") and not belegt(f0, f1, ("wort",)):
                ev[-1]["cta_wort"] = r["wort"]
    ev.sort(key=lambda e: e["f0"])
    return ev


def einstellungen(teile, ev, ende):
    """A-Roll-Abschnitte mit Lage: an Schnitten und Ein-/Ausstiegen der Split-Szenen geteilt."""
    grenzen = sorted(set([t["t0"] for t in teile] + [e["f0"] for e in ev if e["art"] == "split"] +
                         [e["f1"] for e in ev if e["art"] == "split"] + [ende]))
    grenzen = [g for g in grenzen if 0 <= g <= ende]
    out, z_i, letzte = [], 0, None
    for g0, g1 in zip(grenzen, grenzen[1:]):
        if g1 <= g0:
            continue
        split = any(e["art"] == "split" and e["f0"] <= g0 < e["f1"] for e in ev)
        if split:
            lage = "split"
        else:
            if letzte is None or letzte == "split" or g0 in [t["t0"] for t in teile]:
                z_i += 1
            lage = ZOOMS[z_i % len(ZOOMS)]
        out.append(dict(f0=g0, f1=g1, lage=lage))
        letzte = lage
    # gleiche Lage hintereinander zusammenfassen, wenn kein Schnitt dazwischen liegt
    return out


def main(namen):
    os.makedirs(HIER / "schnitt", exist_ok=True)
    for ad in namen:
        teile, wt, schnitte, ende, pruef = schnitt(ad)
        ev = ereignisse(ad, wt, schnitte, ende)
        lagen = einstellungen(teile, ev, ende)
        d = dict(ad=ad, take=plan.ADS[ad]["take"], fps=FPS, ende=ende, teile=teile, woerter=wt, schnitte=schnitte,
                 ereignisse=ev, lagen=lagen, pruefen=pruef)
        json.dump(d, open(HIER / "schnitt" / f"{ad}.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        print(f"{ad}: {ende / FPS:6.1f} s, {len(teile)} Stücke, {len(ev)} Einblendungen, prüfen: {[p['w'] for p in pruef]}")
        for e in ev:
            print(f"   {e['f0'] / FPS:6.2f}-{e['f1'] / FPS:6.2f} {e['art']:6s} {e.get('mat', '')}/{e.get('teil', '')}  {e['text'][:60]}")


if __name__ == "__main__":
    main(sys.argv[1:] or list(plan.ADS))
