# -*- coding: utf-8 -*-
"""Gemeinsame Pfade und kleine Helfer der v30-Werkzeuge (02.12.2026). Kein Resolve hier (das läuft nur über v30_resolve.sitzung).

Begriffe:
  Ad       = Kürzel A01, A02, A04 … A09. Quelle ist immer die Timeline „<Ad> v26“ und die Platte Grafik/v30/<Ad>/platte_<Ad>.mov.
  Projekt  = Name des Arbeitsordners unter „Ads v30“ (Standard = Ad). Mit `--projekt _test` arbeitet ein Werkzeug mit der Platte/den Wortzeiten
             der Ad, aber in eigenen Ordnern (Ads v30/_test, Grafik/v30/_test, Proben/_test): so stört ein Test die echte Ad nicht.
  Bild     = Timeline-Bild ab 0 (29,97 B/s). `bis` ist immer ausschließend: ab 100, bis 160 = 60 Bilder (100 … 159)."""
import os, sys, json, re, time, subprocess
ARB = os.path.dirname(os.path.abspath(__file__))
BATCH = os.path.expanduser("~/Agentur Consulting/02. Ads/Batch Nov 26")
ADS_ORDNER = os.path.join(BATCH, "Ads v30")
GEMEINSAM = os.path.join(ADS_ORDNER, "_gemeinsam")
GRAFIK = os.path.join(os.path.dirname(ARB), "Grafik", "v30")
EXPORT = os.path.join(BATCH, "Export", "Probe v30")
PROBEN = os.path.expanduser("~/Agentur Consulting/Studio/Ads v30 Proben")
FREISTELLER = os.path.join(BATCH, "A03 Intro v3 Aslani", "matte", "freisteller")
SFX_ROH = os.path.join(BATCH, "A03 Intro v3 Aslani", "sfx", "roh")
FF, FFPROBE = "/opt/homebrew/bin/ffmpeg", "/opt/homebrew/bin/ffprobe"
FPS = 30000 / 1001; B = 1001 / 30000; W, H = 1080, 1920
ADS = ["A01", "A02", "A04", "A05", "A06", "A07", "A08", "A09"]
# Wortzeiten je Ad (schnitt/…): A01 hat kein „v24.json“; „A01 v19.json“ passt zur Timeline „A01 v26“ (Länge 1967, gegen die A-Roll-Stücke geprüft).
WORT_DATEI = {a: f"{a} v24.json" for a in ADS}; WORT_DATEI["A01"] = "A01 v19.json"
# A07: in „A07 v26“ fehlen gegenüber v24.json 27 Bilder ab Bild 2011 (Versprecher entfernt): Wörter danach 27 Bilder früher, Wörter im Loch entfallen.
WORT_LOCH = {"A07": (2011, 27)}


class Projekt:
    def __init__(self, ad, name=None):
        assert ad in ADS, f"unbekannte Ad {ad!r}; erlaubt: {' '.join(ADS)} (A03 ist fertig und wird nicht angefasst)"
        self.ad, self.name = ad, (name or ad)
        self.ordner = os.path.join(ADS_ORDNER, self.name)                 # plan.json, clips/, hf_<name>/
        self.clips = os.path.join(self.ordner, "clips")
        self.grafik = os.path.join(GRAFIK, self.name)                     # Renders für Resolve
        self.proben = os.path.join(PROBEN, self.name)                     # Kontaktbögen, pruefung.json
        self.platte = os.path.join(GRAFIK, ad, f"platte_{ad}.mov")
        self.platte_info = os.path.join(GRAFIK, ad, "platte_info.json")
        self.plan_datei = os.path.join(self.ordner, "plan.json")
        self.stand_datei = os.path.join(self.ordner, "stand.json")
        self.sperr_datei = os.path.join(self.ordner, "GESPERRT.txt")
        self.quelle_tl = f"{ad} v26"
    def anlegen(self):
        for d in (self.ordner, self.clips, self.grafik): os.makedirs(d, exist_ok=True)
        return self
    def laenge(self):
        """Bildzahl der Ad (= Länge von „<Ad> v26“) aus platte_info.json."""
        return int(json.load(open(self.platte_info, encoding="utf-8"))["bilder"])
    def plan(self):
        assert os.path.exists(self.plan_datei), f"plan.json fehlt: {self.plan_datei}"
        return json.load(open(self.plan_datei, encoding="utf-8"))
    def stand(self):
        try: return json.load(open(self.stand_datei, encoding="utf-8"))
        except Exception: return {}
    def merke(self, **kw):
        """Felder in stand.json setzen (Nebendatei des Werkzeugs; plan.json gehört dem, der die Ad baut)."""
        s = self.stand(); s.update(kw); os.makedirs(self.ordner, exist_ok=True)
        tmp = self.stand_datei + f".{os.getpid()}.tmp"
        json.dump(s, open(tmp, "w", encoding="utf-8"), ensure_ascii=False, indent=1); os.replace(tmp, self.stand_datei)
    def pfad(self, datei):
        """Dateiname aus plan.json -> absoluter Pfad (relativ = im Grafik-Ordner des Projekts)."""
        return datei if os.path.isabs(datei) else os.path.join(self.grafik, datei)


def argumente(argv=None):
    """Zerlegt die Kommandozeile: (freie Argumente, Optionen). Optionen mit Wert: --projekt --name --aus --tilt; Schalter: alles andere mit --."""
    argv = list(sys.argv[1:] if argv is None else argv); frei, opt = [], {}
    while argv:
        a = argv.pop(0)
        if a in ("--projekt", "--name", "--aus", "--tilt", "--rahmen"): opt[a[2:]] = argv.pop(0)
        elif a.startswith("--"): opt[a[2:]] = True
        else: frei.append(a)
    return frei, opt


def hhmm(): return time.strftime("%H%M")


def bildzahl(pfad):
    """Zahl der Videobilder einer Datei (zählt Pakete, verlässt sich nicht auf den Kopf)."""
    r = subprocess.run([FFPROBE, "-v", "error", "-select_streams", "v:0", "-count_packets", "-show_entries", "stream=nb_read_packets", "-of", "csv=p=0", pfad], capture_output=True, text=True).stdout.strip().strip(",")
    return int(r) if r.isdigit() else 0


def video_info(pfad):
    """Breite, Höhe, Bildrate, Dauer in s, Bildzahl laut Kopf (kann 0 sein), Drehung laut Kopf."""
    r = subprocess.run([FFPROBE, "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height,r_frame_rate,nb_frames,duration,pix_fmt,codec_name:stream_side_data=rotation:format=duration", "-of", "json", pfad], capture_output=True, text=True).stdout
    try:
        j = json.loads(r); s = j["streams"][0]; z, n = s["r_frame_rate"].split("/")
        rot = next((int(float(x["rotation"])) for x in s.get("side_data_list", []) if "rotation" in x), 0)
        return dict(w=s["width"], h=s["height"], fps=float(z) / float(n), dauer=float(s.get("duration") or j["format"]["duration"]), bilder=int(s["nb_frames"]) if str(s.get("nb_frames", "")).isdigit() else 0,
                    pix_fmt=s.get("pix_fmt"), codec=s.get("codec_name"), drehung=rot)
    except Exception:
        return None


def woerter(ad):
    """Wortzeiten der Ad als Timeline-Bilder von „<Ad> v26“: Liste dict(w, a, e). Stotter-Wörter („imple-implementierst“) bereinigt wie in captions31."""
    S = json.load(open(os.path.join(ARB, "schnitt", WORT_DATEI[ad]), encoding="utf-8")); out = []
    loch = WORT_LOCH.get(ad)
    for x in S["woerter"]:
        a, e = x["s"] * FPS, x["e"] * FPS
        if loch:
            if a >= loch[0] + loch[1]: a -= loch[1]; e -= loch[1]
            elif a >= loch[0]: continue
        out.append(dict(w=re.sub(r"^(\w+)-(\1\w*)", r"\2", x["w"], flags=re.I), a=int(round(a)), e=int(round(e)), q=x.get("q")))
    return out


def loesche_eigene(pfad):
    """Nur eigene Dateien der v30-Werkzeuge löschen (unter Ads v30, Grafik/v30 außer A03, Probe v30, Proben v30)."""
    p = os.path.abspath(pfad)
    erlaubt = any(p.startswith(os.path.abspath(w) + os.sep) for w in (ADS_ORDNER, GRAFIK, EXPORT, PROBEN)) and not p.startswith(os.path.join(GRAFIK, "A03") + os.sep)
    assert erlaubt, f"lösche nichts außerhalb der v30-Ordner: {p}"
    if os.path.isfile(p): os.remove(p)


def broll_lage(w, h, mitte_x=0.5, zoom=1.0, tilt_px=0.0):
    """Lage eines B-Rolls (Quelle w×h) im Hochformat 1080×1920, eine Formel für Resolve UND für die Vorschau (v30_brollbild.py).
    Abgeleitet aus bau.lage_screen (gemessen in Resolve 21: Resolve passt die Quelle erst ein; Pan zählt × 1080/eingepasste Breite, Tilt × 1920/eingepasste Höhe).
       mitte_x  0–1: waagerechte Mitte des Ausschnitts im Quellbild (0.5 = Bildmitte); wird begrenzt, damit kein schwarzer Rand entsteht
       zoom     1.0 = das Bild füllt 1080×1920 gerade (Querformat: Bildhöhe = 1920); 1.2 = 20 % näher
       tilt_px  Bild um so viele Timeline-Pixel nach OBEN schieben (negativ = nach unten); nur wirksam bei zoom > 1, sonst auf 0 begrenzt
    Liefert dict(resolve={ZoomX, ZoomY, Pan, Tilt}, ausschnitt=(x, y, b, h) in Quell-Pixeln, mitte_x_wirksam, tilt_px_wirksam)."""
    s0 = min(W / w, H / h); fw, fh = w * s0, h * s0             # eingepasste Größe bei Zoom 1 in Resolve
    z = max(W / fw, H / fh) * zoom; k = s0 * z                   # k: Quell-Pixel -> Timeline-Pixel
    lim_x, lim_y = max(0.0, w * k / 2 - W / 2), max(0.0, h * k / 2 - H / 2)
    dx = max(-lim_x, min(lim_x, -(mitte_x * w - w / 2) * k))     # Bild nach rechts (+) / links (−) in Timeline-Pixeln
    dy = max(-lim_y, min(lim_y, float(tilt_px)))                 # Bild nach oben (+)
    cx, cy = w / 2 - dx / k, h / 2 + dy / k                      # Mitte des sichtbaren Fensters im Quellbild
    bw, bh = W / k, H / k
    return dict(resolve=dict(ZoomX=z, ZoomY=z, Pan=dx * (W / fw), Tilt=dy * (H / fh)), ausschnitt=(cx - bw / 2, cy - bh / 2, bw, bh),
                mitte_x_wirksam=round(cx / w, 4), tilt_px_wirksam=round(dy, 1))


def broll_bild(datei, sekunde, ziel, mitte_x=0.5, zoom=1.0, tilt_px=0.0, rahmen=None):
    """JPG (1080×1920) mit genau dem Ausschnitt, den v30_setze.py mit diesen Werten legt (ungegradet, wie die Quelle); gezeigt wird das Quellbild
    round(sekunde × Bildrate), dasselbe, mit dem v30_setze.py den Clip beginnen lässt. rahmen (z. B. 0.85): zeichnet dünn den mittleren Bereich ein,
    der nach Resolves Stabilisierung ungefähr übrig bleibt (im Test schnitt Stabilize() 18 % zu und verschob um bis zu 170 px)."""
    vi = video_info(datei); assert vi, f"nicht lesbar: {datei}"
    w, h = (vi["h"], vi["w"]) if abs(vi["drehung"]) in (90, 270) else (vi["w"], vi["h"])
    L = broll_lage(w, h, mitte_x, zoom, tilt_px); x, y, bw, bh = L["ausschnitt"]
    os.makedirs(os.path.dirname(os.path.abspath(ziel)), exist_ok=True)
    vf = f"format=gbrp,crop={bw:.3f}:{bh:.3f}:{x:.3f}:{y:.3f}:exact=1,scale={W}:{H}:flags=lanczos"   # format=gbrp davor: crop mit exact=1 auf 10-Bit-4:2:0 (Nikon-MOV) gab sonst Falschfarben (Magenta) in der Vorschau
    if rahmen: vf += f",drawbox=x={W * (1 - rahmen) / 2:.0f}:y={H * (1 - rahmen) / 2:.0f}:w={W * rahmen:.0f}:h={H * rahmen:.0f}:color=yellow@0.8:t=3"
    q = round(max(0, sekunde) * vi["fps"])
    subprocess.run([FF, "-v", "error", "-y", "-ss", f"{max(0, q - 0.5) / vi['fps']:.5f}", "-i", datei, "-frames:v", "1", "-vf", vf, "-q:v", "3", ziel], check=True)
    return L
