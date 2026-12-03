# -*- coding: utf-8 -*-
"""Der EINE Weg zu Resolve für alle v30-Werkzeuge (02.12.2026). Mehrere Agenten bauen parallel Ads; mit Resolve darf immer nur EIN Prozess sprechen.

    import v30_resolve as R
    with R.sitzung("A05 setze") as S:          # wartet auf die Sperre (bis 45 min), stellt Resolve + Projekt sicher
        tl = S.tls()["A05 v26"]                 # S.r, S.pm, S.p, S.mp, S.root, S.tls(), S.clips(), S.ordner("00 Aktuelle Ads", "v30 Grafik")
        ...
    # am Ende: vorherige Timeline + Seite wieder aktiv, Sperre frei (auch bei Fehler)

    R.laufe(arbeit, "A05 setze")               # wie oben, wiederholt `arbeit(S)` bis zu 3-mal, falls Resolve mittendrin abstürzt

Sperre = Verzeichnis `.v30_sperre` in diesem Ordner (os.mkdir ist atomar), darin `wer.json` (pid, Zeit, Zweck). Lange Läufe rufen S.puls() auf
(die Warteschleifen `S.warte_render()` tun das selbst). Eine Sperre gilt als verwaist, wenn ihr Prozess nicht mehr lebt oder ihr letzter Puls
älter als 40 min ist; dann wird sie übernommen.
HÄNGER (02.12. beim Rendern der Platten erlebt): Resolve antwortet plötzlich auf keinen Skript-Aufruf mehr, stürzt aber nicht ab; jeder Aufruf
blockiert dann für immer. Deshalb läuft in jeder Sitzung eine WACHE: kommt 6 Minuten lang kein Lebenszeichen (S.puls(), jeder Schritt der Werkzeuge),
  - und ist der Nachtbetrieb erlaubt (Datei `.v30_neustart_erlaubt` mit Ablaufzeit, `python v30_resolve.py nacht <Stunden>`): Resolve wird beendet,
    neu gestartet, der Schritt wiederholt (das Projekt ist vor jedem langen Schritt gespeichert);
  - sonst (Abiel könnte in Resolve arbeiten, z. B. ein Einstellungsfenster offen haben): Meldung, Datei `.v30_resolve_haengt.txt`, das Werkzeug
    beendet sich und gibt die Sperre frei. Resolve wird NICHT angefasst.
   python v30_resolve.py                 zeigt Sperre, Resolve-Zustand, aktive Timeline
   python v30_resolve.py frei            gibt eine verwaiste Sperre frei (nur wenn ihr Prozess tot ist)
   python v30_resolve.py nacht <Std>     erlaubt für <Std> Stunden, ein hängendes Resolve neu zu starten (nur wenn Abiel nicht daran arbeitet)
   python v30_resolve.py nacht aus       nimmt die Erlaubnis zurück"""
import os, sys, time, json, shutil, subprocess, contextlib, threading
ARB = os.path.dirname(os.path.abspath(__file__))
if ARB not in sys.path: sys.path.insert(0, ARB)
SPERRE = os.path.join(ARB, ".v30_sperre")
PROJEKT = "AC_Ads_Batch_Nov26"
WARTEN, VERWAIST, SCHRITT = 45 * 60, 40 * 60, 4
HAENGT = 6 * 60                                    # so lange ohne Lebenszeichen = Resolve hängt
NACHT = os.path.join(ARB, ".v30_neustart_erlaubt")  # enthält die Ablaufzeit (Sekunden seit 1970)
MELDUNG = os.path.join(ARB, ".v30_resolve_haengt.txt")
ZULETZT = os.path.join(ARB, ".v30_zuletzt.json")    # Timeline + Seite, die vor den Werkzeugen aktiv war (übersteht einen Resolve-Neustart)
RESOLVE_PROZESS = "DaVinci Resolve.app/Contents/MacOS/Resolve"
# Diese Timelines fasst kein v30-Werkzeug an (weder löschen noch ändern): Abiels Arbeit und alle früheren Fassungen.
GESCHUETZT = ("A03 v30", "A03 v30 Basis", "B-Roll Grade-Master v26")


class ResolveWeg(RuntimeError):
    """Resolve antwortet nicht mehr (abgestürzt). `laufe` startet es neu und wiederholt den Schritt."""


# ------------------------------------------------------------------------------------------------------------------ Sperre
def _lebt(pid):
    try: os.kill(int(pid), 0); return True
    except ProcessLookupError: return False
    except PermissionError: return True
    except Exception: return False


def _wer():
    try: return json.load(open(os.path.join(SPERRE, "wer.json"), encoding="utf-8"))
    except Exception: return None


def _schreibe_wer(zweck):
    tmp = os.path.join(SPERRE, f"wer.{os.getpid()}.tmp")
    json.dump(dict(pid=os.getpid(), zeit=time.time(), seit=time.strftime("%H:%M:%S"), zweck=zweck), open(tmp, "w", encoding="utf-8"))
    os.replace(tmp, os.path.join(SPERRE, "wer.json"))


def _verwaist():
    """True, wenn die Sperre keinem lebenden Prozess mehr gehört oder ihr Puls älter als 40 min ist."""
    w = _wer()
    if w is None:                                   # Verzeichnis ohne lesbare Angabe: kurz Zeit lassen (wird gerade angelegt), dann verwaist
        try: return time.time() - os.path.getmtime(SPERRE) > 20
        except FileNotFoundError: return False
    return (not _lebt(w.get("pid", -1))) or (time.time() - float(w.get("zeit", 0)) > VERWAIST)


def _uebernimm():
    """Verwaiste Sperre wegräumen. Umbenennen ist atomar: von mehreren Wartenden gewinnt genau einer, die anderen warten normal weiter."""
    weg = f"{SPERRE}.alt.{os.getpid()}.{int(time.time())}"
    try: os.rename(SPERRE, weg)
    except OSError: return False
    shutil.rmtree(weg, ignore_errors=True); return True


def nimm_sperre(zweck="", warten=WARTEN):
    t0 = time.time(); gemeldet = 0
    while True:
        try:
            os.mkdir(SPERRE); _schreibe_wer(zweck); return
        except FileExistsError:
            pass
        if _verwaist() and _uebernimm():
            print("v30_resolve: verwaiste Sperre übernommen", flush=True); continue
        if time.time() - t0 > warten:
            raise TimeoutError(f"Resolve-Sperre nach {warten // 60} min nicht bekommen; gehalten von {_wer()}")
        if time.time() - gemeldet > 120:
            w = _wer() or {}; gemeldet = time.time()
            print(f"v30_resolve: warte auf Resolve (belegt von pid {w.get('pid')} „{w.get('zweck')}“ seit {w.get('seit')})", flush=True)
        time.sleep(SCHRITT)


def gib_sperre():
    w = _wer()
    if w and w.get("pid") == os.getpid(): shutil.rmtree(SPERRE, ignore_errors=True)


# ------------------------------------------------------------------------------------------------------------------ Wache gegen Hänger
_zuletzt = [time.time()]; _wache_an = [False]; _zweck = [""]


def tick():
    """Lebenszeichen: Resolve hat gerade geantwortet."""
    _zuletzt[0] = time.time()


def neustart_erlaubt():
    if os.environ.get("V30_NEUSTART") == "1": return True
    try: return float(open(NACHT).read().split()[0]) > time.time()
    except Exception: return False


def beende_resolve():
    """Hängendes Resolve beenden: erst freundlich (TERM), nach 12 s hart (KILL)."""
    subprocess.run(["pkill", "-TERM", "-f", RESOLVE_PROZESS]); t = time.time()
    while time.time() - t < 12 and subprocess.run(["pgrep", "-f", RESOLVE_PROZESS], capture_output=True).returncode == 0: time.sleep(1)
    subprocess.run(["pkill", "-KILL", "-f", RESOLVE_PROZESS]); time.sleep(3)


def _wache():
    while True:
        time.sleep(10)
        if not _wache_an[0] or time.time() - _zuletzt[0] < HAENGT: continue
        text = f"{time.strftime('%d.%m.%Y %H:%M:%S')}: Resolve antwortet seit {HAENGT // 60} min nicht (pid {os.getpid()}, „{_zweck[0]}“)."
        if neustart_erlaubt():
            print("v30_resolve: " + text + " Nachtbetrieb erlaubt -> Resolve wird beendet und neu gestartet.", flush=True)
            try: open(MELDUNG, "a", encoding="utf-8").write(text + " Neu gestartet.\n")
            except Exception: pass
            beende_resolve(); tick()                       # der blockierte Aufruf kehrt jetzt zurück -> ResolveWeg -> laufe() wiederholt
        else:
            print("v30_resolve: " + text + " Hängt es an einem Hinweisfenster? Resolve wird NICHT angefasst (kein Nachtbetrieb). Werkzeug bricht ab, Sperre frei.", flush=True)
            try: open(MELDUNG, "a", encoding="utf-8").write(text + " Werkzeug abgebrochen, Resolve nicht angefasst.\n")
            except Exception: pass
            gib_sperre(); os._exit(3)


# ------------------------------------------------------------------------------------------------------------------ Resolve
def _roh():
    try:
        from resolve_verbinden import resolve
        return resolve()
    except Exception:
        return None


def _projekt(r):
    """Projekt-Manager und geladenes Projekt AC_Ads_Batch_Nov26, oder (None, None)."""
    try:
        pm = r.GetProjectManager(); p = pm.GetCurrentProject()
        if not p or p.GetName() != PROJEKT:
            pm.LoadProject(PROJEKT); p = pm.GetCurrentProject()
        return (pm, p) if p and p.GetName() == PROJEKT else (None, None)
    except Exception:
        return None, None


def verbinde(start_warten=300):
    """Resolve erreichbar und Projekt geladen; sonst Resolve starten (`open -a`), warten, Projekt laden."""
    r = _roh(); pm, p = _projekt(r) if r else (None, None)
    if p: return r, pm, p
    print("v30_resolve: Resolve nicht erreichbar oder Projekt nicht geladen -> starte/lade", flush=True)
    subprocess.run(["open", "-a", "DaVinci Resolve"]); t0 = time.time()
    while time.time() - t0 < start_warten:
        time.sleep(5); tick(); r = _roh()
        if not r: continue
        pm, p = _projekt(r)
        if p:
            time.sleep(3); print(f"v30_resolve: Resolve wieder da nach {time.time() - t0:.0f} s", flush=True); return r, pm, p
    raise ResolveWeg("Resolve startet nicht oder Projekt lässt sich nicht laden (hängt es an einem Hinweisfenster?)")


class Sitzung:
    def __init__(self, zweck):
        self.zweck = zweck; self.r, self.pm, self.p = verbinde()
        self.mp = self.p.GetMediaPool(); self.root = self.mp.GetRootFolder()
        tl = self.p.GetCurrentTimeline()
        self.vorher = tl.GetName() if tl else None; self.seite = self.r.GetCurrentPage()
        # Nach einem Absturz/Neustart ist eine Hilfs-Timeline aktiv, nicht mehr die von Abiel: dann die zuletzt gemerkte nehmen
        try:
            if self.vorher and "(Hilfe)" not in self.vorher: json.dump(dict(timeline=self.vorher, seite=self.seite), open(ZULETZT, "w", encoding="utf-8"), ensure_ascii=False)
            else:
                z = json.load(open(ZULETZT, encoding="utf-8")); self.vorher, self.seite = z["timeline"], z.get("seite") or self.seite
        except Exception: pass

    def lebt(self):
        try: return bool(self.r.GetProjectManager().GetCurrentProject().GetName() == PROJEKT)
        except Exception: return False

    def puls(self):
        """Sperre auffrischen (bei langen Läufen regelmäßig rufen) und prüfen, dass Resolve noch antwortet."""
        if os.path.isdir(SPERRE): _schreibe_wer(self.zweck)
        if not self.lebt(): raise ResolveWeg("Resolve antwortet nicht mehr")
        tick()

    def tls(self):
        p = self.p
        return {p.GetTimelineByIndex(i).GetName(): p.GetTimelineByIndex(i) for i in range(1, p.GetTimelineCount() + 1)}

    def clips(self):
        """Dateipfad -> MediaPoolItem über den ganzen Medienpool."""
        c = {}
        def sammle(f):
            for x in f.GetClipList() or []:
                c[x.GetClipProperty("File Path") or ""] = x
            for s in f.GetSubFolderList() or []: sammle(s)
        sammle(self.root); return c

    def ordner(self, *pfad, anlegen=True):
        """Bin über seinen Pfad ab dem Master, z. B. ordner("00 Aktuelle Ads", "v30 Grafik"); fehlende Bins werden angelegt."""
        f = self.root
        for n in pfad:
            u = next((s for s in f.GetSubFolderList() or [] if s.GetName() == n), None)
            if u is None:
                if not anlegen: return None
                u = self.mp.AddSubFolder(f, n)
                if not u: raise ResolveWeg(f"Bin „{n}“ ließ sich nicht anlegen")
            f = u
        return f

    def importiere(self, pfad, *bin_pfad):
        """Datei in den Medienpool holen (oder die schon vorhandene nehmen). Liefert das MediaPoolItem."""
        c = self.clips().get(pfad)
        if c: return c
        self.mp.SetCurrentFolder(self.ordner(*bin_pfad))
        neu = self.mp.ImportMedia([pfad])
        if not neu: raise ResolveWeg(f"ImportMedia lieferte nichts für {pfad} (Resolve abgestürzt oder Datei nicht lesbar)")
        tick(); return neu[0]

    def warte_render(self, job, schritt=2):
        """Wartet auf das Ende des Renderns, frischt die Sperre auf, liefert den Job-Status (z. B. „Complete“)."""
        p = self.p; n = 0
        while True:
            try: laeuft = p.IsRenderingInProgress()
            except Exception: laeuft = None
            if laeuft is None and not self.lebt(): raise ResolveWeg("Resolve während des Renderns abgestürzt")
            if not laeuft: break
            tick(); time.sleep(schritt); n += 1
            if n % 15 == 0: self.puls()
        st = (p.GetRenderJobStatus(job) or {}).get("JobStatus"); p.DeleteRenderJob(job); return st

    def rendere(self, tl, ordner, name, fmt, codec, **einstellungen):
        """Timeline ganz rendern -> <ordner>/<name>.<fmt>. Stellt danach Format/Codec der Deliver-Seite zurück. Liefert den Job-Status."""
        p = self.p; os.makedirs(ordner, exist_ok=True)
        if not p.SetCurrentTimeline(tl): raise ResolveWeg("SetCurrentTimeline vor dem Rendern schlug fehl")
        alt = p.GetCurrentRenderFormatAndCodec() or {}
        e = dict(SelectAllFrames=True, TargetDir=ordner, CustomName=name, FormatWidth=1080, FormatHeight=1920, ExportVideo=True, ExportAudio=False); e.update(einstellungen)
        if fmt == "mp4":                                   # Reihenfolge wie export31.py: erst Format, dann Einstellungen
            p.SetCurrentRenderFormatAndCodec(fmt, codec); p.SetRenderSettings(e)
        else:                                              # wie platten30.py
            p.SetRenderSettings(e); p.SetCurrentRenderFormatAndCodec(fmt, codec)
        job = p.AddRenderJob()
        if not job: raise ResolveWeg("AddRenderJob lieferte nichts")
        p.StartRendering([job], False); time.sleep(1)
        st = self.warte_render(job)
        if alt.get("format") and alt.get("codec"): p.SetCurrentRenderFormatAndCodec(alt["format"], alt["codec"])
        return st

    def zurueck(self):
        """Vorherige Timeline und Seite wieder aktiv machen (falls es sie noch gibt)."""
        try:
            if self.vorher:
                tl = self.tls().get(self.vorher)
                if tl: self.p.SetCurrentTimeline(tl)
            if self.seite: self.r.OpenPage(self.seite)
        except Exception as e:
            print("v30_resolve: Timeline/Seite nicht wiederhergestellt:", e, flush=True)


@contextlib.contextmanager
def sitzung(zweck=""):
    nimm_sperre(zweck or " ".join(sys.argv[:3]))
    S = None; _zweck[0] = zweck; tick(); _wache_an[0] = True
    if not any(t.name == "v30_wache" for t in threading.enumerate()): threading.Thread(target=_wache, name="v30_wache", daemon=True).start()
    try:
        S = Sitzung(zweck or " ".join(os.path.basename(a) for a in sys.argv[:3]))
        yield S
    finally:
        try:
            if S is not None and S.lebt(): S.zurueck()
        finally:
            _wache_an[0] = False; gib_sperre()


def laufe(arbeit, zweck="", versuche=3):
    """arbeit(S) in einer Sitzung ausführen. Stürzt Resolve mittendrin ab, wird es neu gestartet und arbeit(S) von vorn wiederholt
    (die Werkzeuge sind so gebaut, dass ein zweiter Lauf den ersten ersetzt)."""
    for n in range(1, versuche + 1):
        try:
            with sitzung(zweck) as S:
                try:
                    return arbeit(S)
                except ResolveWeg:
                    raise
                except Exception as e:
                    if S.lebt(): raise                                  # echter Fehler im Werkzeug: nicht wiederholen
                    raise ResolveWeg(f"{type(e).__name__}: {e}")
        except ResolveWeg as e:
            print(f"v30_resolve: Resolve weg ({e}); Versuch {n} von {versuche}", flush=True)
            if n == versuche: raise
            time.sleep(5)


if __name__ == "__main__":
    if sys.argv[1:] == ["frei"]:
        w = _wer()
        if w and _lebt(w.get("pid", -1)): print("Sperre gehört einem lebenden Prozess:", w)
        elif os.path.isdir(SPERRE): print("freigegeben:", _uebernimm())
        else: print("keine Sperre")
    elif sys.argv[1:2] == ["nacht"]:
        if sys.argv[2:] == ["aus"]:
            if os.path.exists(NACHT): os.remove(NACHT)
            print("Nachtbetrieb aus: ein hängendes Resolve wird nicht mehr neu gestartet")
        else:
            bis = time.time() + float(sys.argv[2]) * 3600; open(NACHT, "w").write(f"{bis:.0f}  gilt bis {time.strftime('%d.%m.%Y %H:%M', time.localtime(bis))}\n")
            print("Nachtbetrieb: hängendes Resolve darf neu gestartet werden bis", time.strftime("%d.%m.%Y %H:%M", time.localtime(bis)))
    else:
        print("Sperre:", _wer() if os.path.isdir(SPERRE) else "frei", "| Neustart bei Hänger erlaubt:", neustart_erlaubt())
        with sitzung("Zustand zeigen") as S:
            print("Resolve", S.r.GetVersionString(), "| Projekt", S.p.GetName(), "| Seite", S.seite, "| aktive Timeline", S.vorher, "| Timelines", S.p.GetTimelineCount())
