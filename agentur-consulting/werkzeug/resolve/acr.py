# -*- coding: utf-8 -*-
"""ac resolve – Handgriffe in einer bestehenden Resolve-Timeline, immer an Ort und Stelle (nie Neubau, ARB-03).

Ersetzt die Projektskripte (grafik_tauschen, luecke_schliessen, whiteboard_legen, v5_legen, export_intro …). Entscheidungen trifft
weiter die KI; dieses Werkzeug führt nur aus, prüft und protokolliert.

  ac resolve zeige    <timeline> [--spur v3] [--von T --bis T]           was liegt wo (Bilder, Name, an/aus)
  ac resolve tauschen <timeline> alt.mov=/pfad/neu.mov [...] [--spur v3]  gleiche Spur, gleiche Lage; alter Clip aus auf „abgelegt (aus)“
  ac resolve legen    <timeline> <datei> --spur v4 --bei T [--laenge N] [--quelle-ab N]
  ac resolve ablegen  <timeline> <clipname> [--spur v3] [--bei T]         ausschalten und auf „abgelegt (aus)“ (statt löschen)
  ac resolve luecke   <timeline> --bei T --laenge N [--probe]             N Bilder ab T schließen (nur wenn dort auf allen Spuren nichts liegt)
  ac resolve stelle   <timeline> --von T --bis T [--rand 2] [--alt alte_fassung.mp4 --aus neue_fassung.mp4] [--4k]
                      rendert nur den Bereich (±rand s) und setzt ihn, mit --alt, in die letzte ganze Fassung ein -> neue ganze Fassung
  ac resolve sicherung <timeline>                                          Kopie „<name> Sicherung <datum> (Claude)“

Allgemein: --projekt NAME lädt ein anderes Projekt (sonst das offene). T = Bild (1234), Sekunden (41.5s) oder m:ss (0:41.5),
gerechnet ab Timeline-Anfang. Vor jeder Änderung: eine Sicherungskopie je Timeline und Tag, Abdruck vorher/nachher (JSON) im Speicher,
am Ende eine Liste, was sich geändert hat. Neue Dateien immer mit neuem Namen (Resolve hält sonst alte Bilder, technik.md).
"""
import argparse, json, os, re, shutil, subprocess, sys, tempfile, time
from pathlib import Path

HIER = Path(__file__).resolve().parent
sys.path.insert(0, str(HIER))
ABLAGE = "abgelegt (aus)"
BIN = "Claude"
SPEICHER = Path(os.environ.get("AC_RESOLVE_SPEICHER", Path.home() / "Agentur Consulting" / ".ac-resolve"))
FFMPEG = shutil.which("ffmpeg") or "/opt/homebrew/bin/ffmpeg"
FFPROBE = shutil.which("ffprobe") or "/opt/homebrew/bin/ffprobe"


class Fehler(Exception):
    pass


# ------------------------------------------------------------------ Verbindung
def verbinde(projekt=None):
    from resolve_verbinden import resolve
    r = resolve()
    if not r:
        raise Fehler("Resolve nicht erreichbar: läuft es, und steht unter Einstellungen > System > General „External scripting using: Local“?")
    pm = r.GetProjectManager()
    p = pm.GetCurrentProject()
    if projekt and (not p or p.GetName() != projekt):
        pm.SaveProject()
        p = pm.LoadProject(projekt)
        if not p:
            raise Fehler(f"Projekt {projekt} nicht gefunden")
    return r, pm, p


def timeline(p, name):
    for i in range(1, p.GetTimelineCount() + 1):
        t = p.GetTimelineByIndex(i)
        if t.GetName() == name:
            p.SetCurrentTimeline(t)
            return t
    raise Fehler(f"Timeline „{name}“ gibt es in {p.GetName()} nicht")


def fps(tl):
    try:
        f = float(tl.GetSetting("timelineFrameRate"))
    except Exception:
        f = 30.0
    return {29.0: 29.97, 23.0: 23.976, 59.0: 59.94}.get(f, f)


def bild(wert, tl):
    """'1234' -> Bild, '41.5s' -> Sekunden, '0:41.5' -> m:ss; jeweils ab Timeline-Anfang."""
    s = str(wert).strip()
    if re.fullmatch(r"-?\d+", s):
        return int(s)
    if s.endswith("s"):
        return round(float(s[:-1]) * fps(tl))
    if ":" in s:
        m, sek = s.split(":", 1)
        return round((int(m) * 60 + float(sek)) * fps(tl))
    return round(float(s) * fps(tl))


def spur_nr(s):
    m = re.fullmatch(r"[vV]?(\d+)", str(s))
    if not m:
        raise Fehler(f"Spur „{s}“: so angeben wie v3")
    return int(m.group(1))


# ------------------------------------------------------------------ Abdruck und Sicherung
def abdruck(tl):
    T0 = tl.GetStartFrame()
    d = {}
    for art in ("video", "audio"):
        for k in range(1, tl.GetTrackCount(art) + 1):
            d[f"{art[0]}{k}"] = {"name": tl.GetTrackName(art, k),
                                 "clips": [dict(a=i.GetStart() - T0, b=i.GetEnd() - T0, links=i.GetLeftOffset(), name=i.GetName(),
                                                an=bool(i.GetClipEnabled()) if art == "video" else True)
                                           for i in (tl.GetItemListInTrack(art, k) or [])]}
    d["marker"] = {str(f): m.get("name", "") for f, m in (tl.GetMarkers() or {}).items()}
    return d


def unterschied(vorher, nachher):
    aus = []
    for spur in sorted(set(vorher) | set(nachher)):
        if spur == "marker":
            if vorher.get(spur) != nachher.get(spur):
                aus.append("Marker geändert")
            continue
        v = [(x["a"], x["b"], x["name"], x["an"]) for x in vorher.get(spur, {}).get("clips", [])]
        n = [(x["a"], x["b"], x["name"], x["an"]) for x in nachher.get(spur, {}).get("clips", [])]
        for x in n:
            if x not in v:
                aus.append(f"{spur} neu/geändert: {x[2]} {x[0]}–{x[1]}{'' if x[3] else ' (aus)'}")
        for x in v:
            if x not in n:
                aus.append(f"{spur} vorher: {x[2]} {x[0]}–{x[1]}{'' if x[3] else ' (aus)'}")
    return aus


def sicherung(p, tl, erzwingen=False):
    name = f"{tl.GetName()} Sicherung {time.strftime('%d.%m.')} (Claude)"
    vorhanden = [p.GetTimelineByIndex(i).GetName() for i in range(1, p.GetTimelineCount() + 1)]
    if name in vorhanden and not erzwingen:
        return name, False
    if name in vorhanden:
        name = f"{tl.GetName()} Sicherung {time.strftime('%d.%m. %H.%M')} (Claude)"
    kopie = tl.DuplicateTimeline(name)
    p.SetCurrentTimeline(tl)
    if not kopie:
        raise Fehler("Sicherungskopie ging nicht – nichts geändert")
    return name, True


class Aenderung:
    """with Aenderung(p, tl, 'tauschen') as a: … – Sicherung, Abdruck vorher/nachher, Liste der Änderungen, Speichern."""

    def __init__(self, pm, p, tl, was, probe=False):
        self.pm, self.p, self.tl, self.was, self.probe = pm, p, tl, was, probe

    def __enter__(self):
        if not self.probe:
            n, neu = sicherung(self.p, self.tl)
            print(f"Sicherung: {n}" + ("" if neu else " (gibt es von heute schon)"))
        self.vorher = abdruck(self.tl)
        return self

    def __exit__(self, typ, wert, tb):
        nachher = abdruck(self.tl)
        u = unterschied(self.vorher, nachher)
        SPEICHER.mkdir(parents=True, exist_ok=True)
        stempel = time.strftime("%Y%m%d-%H%M%S")
        datei = SPEICHER / f"{stempel} {self.p.GetName()} {self.tl.GetName()} {self.was}.json".replace("/", "-")
        datei.write_text(json.dumps({"was": self.was, "vorher": self.vorher, "nachher": nachher, "unterschied": u}, ensure_ascii=False, indent=1), encoding="utf-8")
        print("Geändert:" if u else "Keine Änderung an der Timeline.")
        for z in u:
            print("  " + z)
        print(f"Abdruck: {datei}")
        if not self.probe:
            self.pm.SaveProject()
        return False


# ------------------------------------------------------------------ Hilfen
def ablage_spur(tl, a, b):
    """Erste Ablage-Spur, die zwischen a und b frei ist; legt bei Bedarf eine neue an (aus)."""
    T0 = tl.GetStartFrame()
    for k in range(1, tl.GetTrackCount("video") + 1):
        if tl.GetTrackName("video", k) == ABLAGE:
            if not [x for x in tl.GetItemListInTrack("video", k) or [] if x.GetStart() - T0 < b and a < x.GetEnd() - T0]:
                return k
    tl.AddTrack("video")
    k = tl.GetTrackCount("video")
    tl.SetTrackName("video", k, ABLAGE)
    tl.SetTrackEnable("video", k, False)
    return k


def bin_holen(mp, name=BIN):
    root = mp.GetRootFolder()
    for f in root.GetSubFolderList() or []:
        if f.GetName() == name:
            return f
    return mp.AddSubFolder(root, name)


def medium(mp, pfad):
    """Datei in den Media Pool (Ordner „Claude“) holen oder vorhandenes Element zurückgeben."""
    pfad = str(Path(pfad).resolve())
    if not os.path.isfile(pfad):
        raise Fehler(f"Datei fehlt: {pfad}")

    def suche(ordner):
        for c in ordner.GetClipList() or []:
            if c.GetClipProperty("File Path") == pfad:
                return c
        for s in ordner.GetSubFolderList() or []:
            x = suche(s)
            if x:
                return x
    x = suche(mp.GetRootFolder())
    if x:
        return x
    alt = mp.GetCurrentFolder()
    mp.SetCurrentFolder(bin_holen(mp))
    neu = mp.ImportMedia([pfad])
    mp.SetCurrentFolder(alt)
    if not neu:
        raise Fehler(f"Resolve konnte {pfad} nicht importieren")
    return neu[0]


def finde(tl, name, spur=None, bei=None):
    T0 = tl.GetStartFrame()
    treffer = []
    spuren = [spur] if spur else range(1, tl.GetTrackCount("video") + 1)
    for k in spuren:
        if tl.GetTrackName("video", k) == ABLAGE:
            continue
        for i in tl.GetItemListInTrack("video", k) or []:
            if i.GetName() == name and i.GetClipEnabled() and (bei is None or i.GetStart() - T0 <= bei < i.GetEnd() - T0):
                treffer.append((k, i))
    if len(treffer) != 1:
        orte = ", ".join(f"V{k} {i.GetStart() - T0}–{i.GetEnd() - T0}" for k, i in treffer) or "nirgends"
        raise Fehler(f"„{name}“ nicht eindeutig ({orte}) – mit --spur/--bei genauer sagen")
    return treffer[0]


def ablegen_item(tl, k, i):
    T0 = tl.GetStartFrame()
    a, b = i.GetStart() - T0, i.GetEnd() - T0
    va = ablage_spur(tl, a, b)
    i.SetClipEnabled(False)
    i.SetClipColor("Brown")
    pos = i.GetPosition() if hasattr(i, "GetPosition") else None
    ok = False
    if pos:
        pos["trackIndex"] = va
        ok = i.SetPosition(pos, False)
    return va, ok


# ------------------------------------------------------------------ Befehle
def cmd_zeige(a):
    _, _, p = verbinde(a.projekt)
    tl = timeline(p, a.timeline)
    T0, f = tl.GetStartFrame(), fps(tl)
    von = bild(a.von, tl) if a.von else None
    bis = bild(a.bis, tl) if a.bis else None
    print(f"{p.GetName()} / {tl.GetName()}  {f} B/s  Länge {tl.GetEndFrame() - T0} Bilder ({(tl.GetEndFrame() - T0) / f:.2f} s)")
    for art in ("video", "audio"):
        for k in range(1, tl.GetTrackCount(art) + 1):
            if a.spur and f"{art[0]}{k}" != a.spur.lower():
                continue
            clips = [i for i in tl.GetItemListInTrack(art, k) or [] if (von is None or i.GetEnd() - T0 > von) and (bis is None or i.GetStart() - T0 < bis)]
            an = "" if tl.GetIsTrackEnabled(art, k) else " (Spur aus)"
            print(f"{art[0].upper()}{k} {tl.GetTrackName(art, k)}{an}: {len(clips)} Clips")
            for i in clips:
                aus = "" if art == "audio" or i.GetClipEnabled() else "  [aus]"
                print(f"   {i.GetStart() - T0:>6}–{i.GetEnd() - T0:<6} ({(i.GetStart() - T0) / f:7.2f} s)  {i.GetName()}{aus}")


def cmd_sicherung(a):
    _, pm, p = verbinde(a.projekt)
    tl = timeline(p, a.timeline)
    n, neu = sicherung(p, tl, erzwingen=True)
    pm.SaveProject()
    print(f"Sicherung: {n}")


def cmd_tauschen(a):
    _, pm, p = verbinde(a.projekt)
    tl = timeline(p, a.timeline)
    mp, T0 = p.GetMediaPool(), tl.GetStartFrame()
    paare = []
    for x in a.paare:
        if "=" not in x:
            raise Fehler(f"„{x}“: so angeben: alt.mov=/pfad/neu.mov")
        alt, neu = x.split("=", 1)
        if Path(neu).name == alt:
            raise Fehler(f"{alt}: neue Datei braucht einen neuen Namen (Resolve hält sonst alte Bilder)")
        paare.append((alt, neu))
    spur = spur_nr(a.spur) if a.spur else None
    with Aenderung(pm, p, tl, "tauschen"):
        for alt, neu in paare:
            k, i = finde(tl, alt, spur, bild(a.bei, tl) if a.bei else None)
            sa, sb, links = i.GetStart() - T0, i.GetEnd() - T0, i.GetLeftOffset()
            el = medium(mp, neu)
            va, ok = ablegen_item(tl, k, i)
            n = sb - sa
            start = links if a.quelle_mit else 0
            res = mp.AppendToTimeline([dict(mediaPoolItem=el, startFrame=start, endFrame=start + n, trackIndex=k, recordFrame=T0 + sa, mediaType=1)])
            if not res:
                raise Fehler(f"{alt}: neue Datei ließ sich nicht einsetzen (alter Clip liegt aus auf V{va})")
            print(f"{alt} -> {Path(neu).name}: V{k} {sa}–{sb}; alt aus auf V{va}{'' if ok else ' (Verschieben ging nicht, nur ausgeschaltet)'}")


def cmd_legen(a):
    _, pm, p = verbinde(a.projekt)
    tl = timeline(p, a.timeline)
    mp, T0 = p.GetMediaPool(), tl.GetStartFrame()
    k, bei = spur_nr(a.spur), bild(a.bei, tl)
    while tl.GetTrackCount("video") < k:
        tl.AddTrack("video")
    el = medium(mp, a.datei)
    if a.laenge:
        n = bild(a.laenge, tl)
    else:
        dauer = el.GetClipProperty("Frames")
        n = int(dauer) if str(dauer).isdigit() else None
        if not n:
            raise Fehler("Länge unbekannt: --laenge angeben")
        n -= a.quelle_ab
    besetzt = [x for x in tl.GetItemListInTrack("video", k) or [] if x.GetStart() - T0 < bei + n and bei < x.GetEnd() - T0 and x.GetClipEnabled()]
    if besetzt:
        raise Fehler(f"V{k} ist bei {bei}–{bei + n} belegt: " + ", ".join(f"{x.GetName()} {x.GetStart() - T0}–{x.GetEnd() - T0}" for x in besetzt))
    with Aenderung(pm, p, tl, "legen"):
        res = mp.AppendToTimeline([dict(mediaPoolItem=el, startFrame=a.quelle_ab, endFrame=a.quelle_ab + n, trackIndex=k, recordFrame=T0 + bei, mediaType=1)])
        if not res:
            raise Fehler("Einsetzen ging nicht")
        print(f"{Path(a.datei).name}: V{k} {bei}–{bei + n}")


def cmd_ablegen(a):
    _, pm, p = verbinde(a.projekt)
    tl = timeline(p, a.timeline)
    with Aenderung(pm, p, tl, "ablegen"):
        k, i = finde(tl, a.name, spur_nr(a.spur) if a.spur else None, bild(a.bei, tl) if a.bei else None)
        va, ok = ablegen_item(tl, k, i)
        print(f"{a.name}: von V{k} aus auf V{va}{'' if ok else ' (Verschieben ging nicht, nur ausgeschaltet)'}")


def cmd_luecke(a):
    _, pm, p = verbinde(a.projekt)
    tl = timeline(p, a.timeline)
    T0 = tl.GetStartFrame()
    ab, n = bild(a.bei, tl), bild(a.laenge, tl)
    im_weg, schieben = [], []
    for art in ("video", "audio"):
        for k in range(1, tl.GetTrackCount(art) + 1):
            if art == "video" and tl.GetTrackName("video", k) == ABLAGE:
                continue
            for i in tl.GetItemListInTrack(art, k) or []:
                s, e = i.GetStart() - T0, i.GetEnd() - T0
                if s < ab + n and e > ab:
                    im_weg.append(f"{art[0]}{k} {i.GetName()} {s}–{e}")
                elif s >= ab + n:
                    schieben.append((art, k, i))
    if im_weg:
        raise Fehler("Die Stelle ist nicht auf allen Spuren leer – erst dort kürzen, dann schließen:\n  " + "\n  ".join(im_weg))
    print(f"{len(schieben)} Clips rücken um {n} Bilder nach vorn.")
    if a.probe:
        return
    with Aenderung(pm, p, tl, "luecke"):
        fehl = 0
        for art, k, i in sorted(schieben, key=lambda x: x[2].GetStart()):
            pos = i.GetPosition()                      # {'trackType', 'trackIndex', 'startFrame'} (Resolve 21)
            pos["startFrame"] = i.GetStart() - n
            if not i.SetPosition(pos, False):
                fehl += 1
        mk = tl.GetMarkers() or {}
        for f in sorted(int(x) for x in mk if int(x) >= ab + n):
            m = mk[f]
            tl.DeleteMarkerAtFrame(f)
            tl.AddMarker(f - n, m["color"], m["name"], m.get("note", ""), m.get("duration", 1), m.get("customData", ""))
        if fehl:
            print(f"Achtung: {fehl} Clips ließen sich nicht verschieben – Abdruck prüfen")


def probe_bilder(pfad):
    r = subprocess.run([FFPROBE, "-v", "error", "-select_streams", "v:0", "-count_packets", "-show_entries", "stream=nb_read_packets,r_frame_rate",
                        "-of", "json", str(pfad)], capture_output=True, text=True)
    s = json.loads(r.stdout)["streams"][0]
    z, nn = s["r_frame_rate"].split("/")
    return int(s["nb_read_packets"]), float(z) / float(nn)


def cmd_stelle(a):
    _, pm, p = verbinde(a.projekt)
    tl = timeline(p, a.timeline)
    T0, f = tl.GetStartFrame(), fps(tl)
    laenge = tl.GetEndFrame() - T0
    rand = round(a.rand * f)
    von = max(0, bild(a.von, tl) - rand)
    bis = min(laenge, bild(a.bis, tl) + rand)
    if a.alt:
        n_alt, _ = probe_bilder(a.alt)      # ganze Fassung oder Teil ab Timeline-Anfang (z. B. nur das Intro)
        if n_alt > laenge + 1:
            raise Fehler(f"Die alte Fassung ({n_alt} Bilder) ist länger als die Timeline ({laenge}): Länge geändert, also ganz exportieren")
        if bis > n_alt:
            raise Fehler(f"Die Stelle reicht bis Bild {bis}, die alte Fassung nur bis {n_alt}")
        print(f"Alte Fassung: {n_alt} Bilder ({'ganz' if abs(n_alt - laenge) <= 1 else 'Teil ab Anfang'}). "
              "Nach „luecke“ oder anderen Verschiebungen immer ganz exportieren.")
        laenge = n_alt
    breite, hoehe = (3840, 2160) if a.vierk else (int(tl.GetSetting("timelineResolutionWidth") or 1920), int(tl.GetSetting("timelineResolutionHeight") or 1080))
    tmp = Path(tempfile.mkdtemp(prefix="ac_stelle_"))
    name = f"stelle_{von}_{bis}"
    p.SetCurrentRenderFormatAndCodec("mov", "ProRes422")
    if not p.SetRenderSettings(dict(SelectAllFrames=False, MarkIn=T0 + von, MarkOut=T0 + bis - 1, TargetDir=str(tmp), CustomName=name,
                                    FormatWidth=breite, FormatHeight=hoehe, ExportVideo=True, ExportAudio=True)):
        raise Fehler("Render-Einstellungen nicht übernommen")
    t0 = time.time()
    job = p.AddRenderJob()
    p.StartRendering([job], False)
    while p.IsRenderingInProgress():
        time.sleep(2)
    st = p.GetRenderJobStatus(job)
    p.DeleteRenderJob(job)
    roh = next(iter(tmp.glob("*.mov")), None)
    if not roh:
        raise Fehler(f"kein Render ({st})")
    n_roh, _ = probe_bilder(roh)
    print(f"Stelle {von}–{bis} ({von / f:.2f}–{bis / f:.2f} s) gerendert in {time.time() - t0:.0f} s, {n_roh} Bilder (Soll {bis - von})")
    x264 = ["-c:v", "libx264", "-crf", "15", "-preset", "medium", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "256k", "-movflags", "+faststart"]
    if a.alt:
        aus = Path(a.aus) if a.aus else Path(a.alt).with_name(Path(a.alt).stem + " (Stelle).mp4")
        a_s, b_s = von / f, bis / f
        fc = (f"[0:v]trim=end={a_s:.6f},setpts=PTS-STARTPTS[v0];[0:a]atrim=end={a_s:.6f},asetpts=PTS-STARTPTS[a0];"
              f"[1:v]setpts=PTS-STARTPTS[v1];[1:a]asetpts=PTS-STARTPTS[a1];"
              f"[0:v]trim=start={b_s:.6f},setpts=PTS-STARTPTS[v2];[0:a]atrim=start={b_s:.6f},asetpts=PTS-STARTPTS[a2];"
              f"[v0][a0][v1][a1][v2][a2]concat=n=3:v=1:a=1[v][a]")
        subprocess.run([FFMPEG, "-v", "error", "-y", "-i", str(a.alt), "-i", str(roh), "-filter_complex", fc, "-map", "[v]", "-map", "[a]",
                        "-r", f"{f}", *x264, str(aus)], check=True)
        n_neu, _ = probe_bilder(aus)
        print(f"Neue ganze Fassung: {aus} ({n_neu} Bilder, Soll {laenge})")
        if abs(n_neu - laenge) > 1:
            print("Achtung: Bildzahl weicht ab – vor der Abnahme ansehen")
        print(f"Für die Abnahme: --geaendert \"{int(bild(a.von, tl) / f)}-{int(bild(a.bis, tl) / f) + 1}\"")
    else:
        aus = Path(a.aus) if a.aus else Path.cwd() / f"{tl.GetName()} {name}.mp4"
        subprocess.run([FFMPEG, "-v", "error", "-y", "-i", str(roh), *x264, str(aus)], check=True)
        print(f"Schnipsel: {aus}")
    shutil.rmtree(tmp, ignore_errors=True)
    print(json.dumps({"datei": str(aus), "von_bild": von, "bis_bild": bis, "fps": f}, ensure_ascii=False))


def main(argv=None):
    ap = argparse.ArgumentParser(prog="ac resolve", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--projekt", help="anderes Resolve-Projekt laden")
    u = ap.add_subparsers(dest="cmd", required=True)
    z = u.add_parser("zeige"); z.add_argument("timeline"); z.add_argument("--spur"); z.add_argument("--von"); z.add_argument("--bis")
    s = u.add_parser("sicherung"); s.add_argument("timeline")
    t = u.add_parser("tauschen"); t.add_argument("timeline"); t.add_argument("paare", nargs="+"); t.add_argument("--spur"); t.add_argument("--bei")
    t.add_argument("--quelle-mit", action="store_true", help="Quellpunkt des alten Clips übernehmen (sonst ab Bild 0 der neuen Datei)")
    l = u.add_parser("legen"); l.add_argument("timeline"); l.add_argument("datei"); l.add_argument("--spur", required=True); l.add_argument("--bei", required=True)
    l.add_argument("--laenge"); l.add_argument("--quelle-ab", type=int, default=0)
    b = u.add_parser("ablegen"); b.add_argument("timeline"); b.add_argument("name"); b.add_argument("--spur"); b.add_argument("--bei")
    c = u.add_parser("luecke"); c.add_argument("timeline"); c.add_argument("--bei", required=True); c.add_argument("--laenge", required=True); c.add_argument("--probe", action="store_true")
    e = u.add_parser("stelle"); e.add_argument("timeline"); e.add_argument("--von", required=True); e.add_argument("--bis", required=True)
    e.add_argument("--rand", type=float, default=2.0); e.add_argument("--alt"); e.add_argument("--aus"); e.add_argument("--4k", dest="vierk", action="store_true")
    for x in (z, s, t, l, b, c, e):
        x.add_argument("--projekt", default=argparse.SUPPRESS)
    a = ap.parse_args(argv)
    try:
        globals()["cmd_" + a.cmd](a)
    except Fehler as f:
        print("Fehler:", f, file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
