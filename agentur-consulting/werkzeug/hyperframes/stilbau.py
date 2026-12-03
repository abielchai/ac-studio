# -*- coding: utf-8 -*-
"""stilbau: Bibliothek für HyperFrames-Kompositionen im Stil von „A03 v30“ (aus sprecher30.py / tafel30.py herausgelöst, ohne A03-Inhalte).
Jede Komposition ist eine Seite index.html (1080×1920, 29,97 B/s), die ein Python-Skript schreibt: dort Texte, Bilder und Zeiten ändern,
`schreibe` + `rendere` aufrufen. Zeiten immer in BILDERN mal B (B = 1001/30000 s), nie in runden Sekunden.

    import sys, os; sys.path.insert(0, os.path.expanduser("~/Agentur Consulting/02. Ads/Batch Nov 26/Ads v30/_gemeinsam"))
    import stilbau as SB
    seite = SB.sprecher_seite(120, css="…", html='<div class="wort" id="w1">…</div>', js='tl.fromTo("#welt", …);')
    hf = SB.schreibe("…/Ads v30/A05/hf_k1", seite, clips="k1")        # nimmt …/Ads v30/A05/clips/k1.mp4 + k1_frei.webm
    print(SB.pruefe(hf)); SB.bilder(hf, [0.5, 2.0]); SB.rendere(hf, "…/Grafik/v30/A05/k1_a.mov")

Bausteine: B, SF, NY, VERLAUF, breite(), kopf(dauer), JS_KOPF (bezier, WEICH, FAHRT, tl, L(), schmier()), sprecher_seite(), flaechen_seite(),
schreibe(), rendere(), bilder(), pruefe().
Regeln, die im Stil stecken (siehe WERKZEUG.md): eine weiche Kurve (WEICH) für alles, Kamerafahrten mit FAHRT, Hauptbewegungen 26–36 Bilder,
Bewegungsunschärfe nur während schneller Fahrten (schmier), Schrift nie hinter dem Kopf, nichts Kleines ohne Grund animieren.
Neue Fassung = neuer Dateiname (Resolve zeigt unter altem Namen die alte Fassung weiter)."""
import os, sys, json, glob, shutil, subprocess
from PIL import ImageFont

B = 1001 / 30000                                   # ein Bild in Sekunden
HIER = os.path.dirname(os.path.abspath(__file__))
BATCH = os.path.dirname(os.path.dirname(HIER))     # …/Batch Nov 26
VORLAGE = os.path.join(BATCH, "A03 Intro v3 Aslani", "hf")      # Schriften + hyperframes.json/package.json/meta.json kommen von hier
SF, NY = "/System/Library/Fonts/SFNS.ttf", "/System/Library/Fonts/NewYorkItalic.ttf"
VERLAUF = "linear-gradient(175deg, #FFFFFF 8%, #A9CEFF 40%, #3D8BFF 82%)"       # Verlauf hervorgehobener Wörter (Weiß -> Akzentblau)
HF = ["deno", "run", "-A", "npm:hyperframes@0.10.2"]


def breite(text, px, datei=SF, gewicht=700, sperr=0.0):
    """Breite eines Textes in Pixeln (zum Andocken von Wörtern): Schriftdatei, Gewicht (bei SF variabel), Sperrung in em."""
    f = ImageFont.truetype(datei, 200)
    try:
        ax = f.get_variation_axes(); f.set_variation_by_axes([gewicht if (a.get("minimum") == 1 and a.get("maximum") == 1000) else a["default"] for a in ax])
    except Exception: pass
    return f.getlength(text) * px / 200 + sperr * px * len(text)


def kopf(dauer=None):
    """Seitenanfang bis in den offenen <style>-Block: Schriften, Grundfläche, #welt mit den Videos #hinten (ganze Aufnahme) und #vorn (Freisteller),
    #dunkel (Abdunklung zwischen beiden). Danach eigene CSS-Regeln anhängen und mit </style></head><body>… weitermachen. (`dauer` nur der Lesbarkeit halber.)"""
    return '''<!doctype html>
<html lang="de"><head><meta charset="UTF-8" /><meta name="viewport" content="width=1080, height=1920" />
<script src="https://cdn.jsdelivr.net/npm/gsap@3.15.0/dist/gsap.min.js"></script>
<style>
  @font-face { font-family: "SF Pro AC"; src: url("assets/fonts/SFNS.ttf"); font-weight: 100 900; }
  @font-face { font-family: "New York AC"; src: url("assets/fonts/NewYorkItalic.ttf"); font-weight: 100 900; font-style: italic; }
  :root { --akzent: #3D8BFF; --hell: #F5F5F7; --tinte: #1D1D1F; --blatt: #F2F2F4; }
  * { margin: 0; padding: 0; box-sizing: border-box; }
  html, body { margin: 0; width: 1080px; height: 1920px; overflow: hidden; background: transparent; }
  #root { position: relative; width: 1080px; height: 1920px; overflow: hidden; font-family: "SF Pro AC", sans-serif; }
  #welt { position: absolute; left: 0; top: 0; width: 1080px; height: 1920px; }
  #welt video { position: absolute; left: 0; top: 0; width: 1080px; height: 1920px; object-fit: fill; }
  #hinten { z-index: 1; } #vorn { z-index: 4; }
  #dunkel { position: absolute; left: -900px; top: -900px; width: 2880px; height: 3720px; z-index: 2; opacity: 0; }
'''


JS_KOPF = '''
    const B = 1001 / 30000;
    const bezier = (x1, y1, x2, y2) => (x) => { if (x <= 0) return 0; if (x >= 1) return 1; let a = 0, b = 1, u = x;
      for (let n = 0; n < 40; n++) { u = (a + b) / 2; const xx = 3 * (1 - u) * (1 - u) * u * x1 + 3 * (1 - u) * u * u * x2 + u * u * u; if (xx < x) a = u; else b = u; }
      return 3 * (1 - u) * (1 - u) * u * y1 + 3 * (1 - u) * u * u * y2 + u * u * u; };
    const WEICH = bezier(0.3, 0, 0, 1);            // die eine weiche Kurve: sanft an, sehr lang ausrollen
    const FAHRT = bezier(0.5, 0, 0.15, 1);         // Kamerafahrt zwischen zwei Lagen: deutliches Ease-in und langes Ease-out
    const tl = gsap.timeline({ paused: true });
    // Kameralage: Größe s, und der Punkt fx/fy der Aufnahme (z. B. Gesichtsmitte aus platte_info.json) landet auf dem Bildpunkt tx/ty
    const L = (s, fx, fy, tx, ty, r = 0) => ({ scale: s, x: tx - 540 - s * (fx - 540), y: ty - 960 - s * (fy - 960), rotation: r });
    // Bewegungsunschärfe: Filter fid liegt nur von Bild t bis t+d auf dem Element; Stärke steigt bis zur schnellsten Stelle (Anteil spitze) und fällt auf 0.
    // Braucht im HTML: <filter id="mbw" …><feGaussianBlur stdDeviation="0 0" /></filter> (sprecher_seite bringt #mbw mit)
    const schmier = (sel, fid, t, d, sx, sy, spitze = 0.3) => {
      const o = { v: 0 }, f = document.querySelector("#" + fid + " feGaussianBlur");
      const setze = () => f.setAttribute("stdDeviation", (o.v * sx).toFixed(2) + " " + (o.v * sy).toFixed(2));
      tl.set(sel, { filter: "url(#" + fid + ")" }, (t + 0.5) * B);
      tl.fromTo(o, { v: 0 }, { v: 1, duration: (d * spitze - 0.5) * B, ease: "sine.out", onUpdate: setze }, (t + 0.5) * B);
      tl.fromTo(o, { v: 1 }, { v: 0, duration: d * (1 - spitze) * B, ease: "sine.inOut", onUpdate: setze, immediateRender: false }, (t + d * spitze) * B);
      tl.set(sel, { filter: "none" }, (t + d) * B);
    };
'''

MBW = '<filter id="mbw" x="-6%" y="-6%" width="112%" height="112%" color-interpolation-filters="sRGB"><feGaussianBlur stdDeviation="0 0" /></filter>'


def sprecher_seite(bilder, css="", html="", js="", frei=True, svg="", grund="#000", kommentar=""):
    """Ganze Seite für einen Sprecher-Moment von `bilder` Bildern: #welt (fährt als Kamera) mit Aufnahme #hinten, Abdunklung #dunkel, Freisteller #vorn
    (frei=False: ohne) und der Ebene #schrift (liegt IN der Welt, fährt mit; z-index 5 = vor dem Sprecher, 3 = zwischen Raum und Sprecher).
    css: eigene Regeln · html: Inhalt von #schrift · js: Zeilen nach JS_KOPF (tl, B, WEICH, FAHRT, L, schmier stehen bereit) · svg: weitere Filter."""
    D = f"{bilder * B:.4f}"
    vorn = f'<video id="vorn" class="clip" src="assets/sprecher_frei.webm" muted playsinline data-start="0" data-duration="{D}" data-track-index="2"></video>' if frei else ""
    return kopf(D) + f"""  #root {{ background: {grund}; }}
  #schrift {{ position: absolute; left: 0; top: 0; width: 1080px; height: 1920px; z-index: 5; }}
{css}
</style></head>
<body>
  <!-- {kommentar or "erzeugt mit stilbau.sprecher_seite: Texte und Zeiten im Python-Skript ändern, nicht hier"} -->
  <div id="root" data-composition-id="main" data-start="0" data-duration="{D}" data-width="1080" data-height="1920" data-fps="30000/1001">
    <svg width="0" height="0" style="position:absolute" aria-hidden="true">{MBW}{svg}</svg>
    <div id="welt" data-layout-allow-overflow data-layout-allow-overlap>
      <video id="hinten" class="clip" src="assets/sprecher.mp4" muted playsinline data-start="0" data-duration="{D}" data-track-index="1"></video>
      <div id="dunkel" data-layout-ignore></div>
      {vorn}
      <div id="schrift" data-layout-allow-overflow data-layout-allow-overlap>
{html}
      </div>
    </div>
  </div>
  <script>{JS_KOPF}
{js}
    window.__timelines = window.__timelines || {{}}; window.__timelines["main"] = tl; tl.seek(0);
  </script>
</body></html>
"""


def flaechen_seite(bilder, css="", html="", js="", svg="", kommentar=""):
    """Ganze Seite OHNE Video und mit durchsichtigem Grund (für `rendere(…, alpha=True)`): z. B. helle Fläche/Whiteboard #blatt, das über das Bild der Ad fährt.
    Inhalt liegt in #blatt > #flaeche (die Fläche ist die Kamera-Ebene wie in tafel30.py)."""
    D = f"{bilder * B:.4f}"
    return kopf(D) + f"""  #blatt {{ position: absolute; left: 0; top: 0; width: 1080px; height: 1920px; background: var(--blatt); overflow: hidden; transform-origin: 50% 100%; }}
  #flaeche {{ position: absolute; left: 0; top: 0; width: 1080px; height: 1920px; transform-origin: 0px 0px; color: var(--tinte); }}
{css}
</style></head>
<body>
  <!-- {kommentar or "erzeugt mit stilbau.flaechen_seite: Texte und Zeiten im Python-Skript ändern, nicht hier"} -->
  <div id="root" data-composition-id="main" data-start="0" data-duration="{D}" data-width="1080" data-height="1920" data-fps="30000/1001">
    <svg width="0" height="0" style="position:absolute" aria-hidden="true">{MBW}{svg}</svg>
    <div id="blatt" data-layout-allow-overflow data-layout-allow-overlap>
      <div id="flaeche" data-layout-allow-overflow data-layout-allow-overlap>
{html}
      </div>
    </div>
  </div>
  <script>{JS_KOPF}
{js}
    window.__timelines = window.__timelines || {{}}; window.__timelines["main"] = tl; tl.seek(0);
  </script>
</body></html>
"""


def schreibe(projektordner, seite, clips=None):
    """HyperFrames-Projekt anlegen/auffrischen: Schriften, hyperframes.json/package.json/meta.json (aus „A03 Intro v3 Aslani/hf“), index.html.
    clips: None (kein Video) ·
           "k1"  -> <Ad-Ordner>/clips/k1.mp4 als assets/sprecher.mp4 und k1_frei.webm als assets/sprecher_frei.webm (falls vorhanden) ·
           {"sprecher.mp4": "/pfad/x.mp4", "bild.png": "/pfad/y.png"} -> jede Datei unter dem genannten Namen nach assets/ ·
           ["/pfad/a.mp4", …] -> unter ihrem eigenen Namen nach assets/.
    Liefert den Projektordner."""
    p = os.path.abspath(projektordner); os.makedirs(os.path.join(p, "assets", "fonts"), exist_ok=True)
    for d in ("SFNS.ttf", "NewYorkItalic.ttf"):
        z = os.path.join(p, "assets", "fonts", d)
        if not os.path.exists(z): shutil.copy(os.path.join(VORLAGE, "assets", "fonts", d), z)
    for d in ("hyperframes.json", "package.json", "meta.json"): shutil.copy(os.path.join(VORLAGE, d), os.path.join(p, d))
    name = os.path.basename(p); meta = os.path.join(p, "meta.json")
    try:
        m = json.load(open(meta)); m["id"] = m["name"] = name; json.dump(m, open(meta, "w"), indent=2)
    except Exception: pass
    if isinstance(clips, str):
        q = os.path.join(os.path.dirname(p), "clips", clips)
        assert os.path.exists(q + ".mp4"), f"Clip fehlt: {q}.mp4 (erst v30_clip.py)"
        clips = {"sprecher.mp4": q + ".mp4"}
        if os.path.exists(q + "_frei.webm"): clips["sprecher_frei.webm"] = q + "_frei.webm"
    elif isinstance(clips, (list, tuple)):
        clips = {os.path.basename(c): c for c in clips}
    for ziel, quelle in (clips or {}).items():
        assert os.path.exists(quelle), f"Datei fehlt: {quelle}"
        z = os.path.join(p, "assets", ziel)
        if not (os.path.exists(z) and os.path.getsize(z) == os.path.getsize(quelle) and os.path.getmtime(z) >= os.path.getmtime(quelle)): shutil.copy2(quelle, z)
    open(os.path.join(p, "index.html"), "w", encoding="utf-8").write(seite)
    return p


def _bildzahl(pfad):
    r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-count_packets", "-show_entries", "stream=nb_read_packets", "-of", "csv=p=0", pfad], capture_output=True, text=True).stdout.strip().strip(",")
    return int(r) if r.isdigit() else 0


def rendere(projektordner, ziel, alpha=False, leise=True):
    """Rendert das Projekt nach `ziel` (.mov): ProRes 422 HQ (deckend) oder ProRes 4444 mit Alpha (alpha=True), 30000/1001 B/s.
    Eine vorhandene Zieldatei wird ersetzt: für eine NEUE Fassung, die schon in Resolve liegt, einen neuen Namen nehmen. Liefert die Bildzahl.
    HyperFrames lässt je Benutzerkonto nur einen Render zugleich laufen (weitere warten von selbst)."""
    ziel = os.path.abspath(ziel); os.makedirs(os.path.dirname(ziel), exist_ok=True)
    if os.path.exists(ziel): os.remove(ziel)
    r = subprocess.run(HF + ["render", "-f", "30000/1001", "--format", "mov", "--prores-profile", "4444" if alpha else "hq", "-o", ziel] + (["--quiet"] if leise else []),
                       cwd=os.path.abspath(projektordner), capture_output=True, text=True)
    if not os.path.exists(ziel): raise RuntimeError("HyperFrames-Render fehlgeschlagen:\n" + (r.stderr or r.stdout)[-1500:])
    return _bildzahl(ziel)


def bilder(projektordner, sekunden, ziel=None):
    """Standbilder an den genannten Sekunden (hyperframes snapshot) -> Liste der PNG-Pfade. Ziel-Ordner: Standard <Projekt>/snap (wird ersetzt)."""
    p = os.path.abspath(projektordner); ziel = os.path.abspath(ziel or os.path.join(p, "snap")); os.makedirs(ziel, exist_ok=True)
    r = subprocess.run(HF + ["snapshot", "--at", ",".join(f"{s:.4f}".rstrip("0").rstrip(".") for s in sekunden), "--no-end", "-o", ziel], cwd=p, capture_output=True, text=True)
    pngs = sorted(glob.glob(os.path.join(ziel, "*.png")), key=os.path.getmtime)
    if not pngs: raise RuntimeError("snapshot lieferte keine Bilder:\n" + (r.stderr or r.stdout)[-1200:])
    return pngs


def pruefe(projektordner, kontrast=False):
    """hyperframes check -> Liste von Befunden dict(art, stufe, code, zeit, wo, text). Leere Liste = nichts gefunden.
    Der Befehl schreibt seinen Bericht nach .hyperframes/artifacts/checks/*.json; gelesen wird der neueste. Befunde sind Hinweise, kein Urteil:
    „text_occluded“ ist bei absichtlich überlappender Schrift normal (dann data-layout-allow-occlusion setzen oder hinnehmen)."""
    p = os.path.abspath(projektordner); ordner = os.path.join(p, ".hyperframes", "artifacts", "checks")
    vorher = set(glob.glob(os.path.join(ordner, "*.json")))
    r = subprocess.run(HF + ["check", "--no-cache", "--no-craft"] + ([] if kontrast else ["--no-contrast"]), cwd=p, capture_output=True, text=True)
    neu = [f for f in glob.glob(os.path.join(ordner, "*.json")) if f not in vorher] or glob.glob(os.path.join(ordner, "*.json"))
    if not neu: return [dict(art="check", stufe="error", code="kein_bericht", zeit=None, wo="", text=(r.stderr or r.stdout)[-600:])]
    j = json.load(open(max(neu, key=os.path.getmtime), encoding="utf-8")); out = []
    for art, teil in j.items():
        if not isinstance(teil, dict): continue
        for f in teil.get("findings") or []:
            if f.get("severity") in ("error", "warning"):
                out.append(dict(art=art, stufe=f.get("severity"), code=f.get("code"), zeit=f.get("time"), wo=f.get("selector") or "", text=(f.get("message") or "")[:300]))
    return out


if __name__ == "__main__":
    print(__doc__)
