#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""MCP-Server „ac-studio“: Claude bedient die AC-Studio-App (Abiel 06.12.: „dass du die App selber bedienen und einfach Sachen für mich
öffnen kannst … fast agent-native … die Abnahmen immer in der App machen“).

Weg: Befehle gehen an den Steuerkanal des Studio-Servers (studio/steuerung.py, /api/steuer); die offene Seite in der Mac-App holt sie ab
und führt sie aus. Läuft die App nicht, startet sie ein acstudio://-Link (open). Nur Standardbibliothek, spricht MCP über stdin/stdout.

Zum Ausprobieren ohne Claude:  python3 server.py probe <werkzeug> '<json-argumente>'
"""
import base64, json, os, subprocess, sys, time, urllib.parse, urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
try:
    import einstellungen as E
    PORT = int(E.wert("studio_port"))
except Exception:
    PORT = 8800
BASIS = f"http://localhost:{PORT}"
VERSION = "1.0.0"
SEITEN = ["start", "abnahme", "broll", "werkbank", "belege", "kunden", "schleife", "eingang", "projekte", "feedback", "stil", "wissen", "plugin"]


class Fehler(Exception):
    pass


def http(pfad, daten=None, timeout=10):
    req = urllib.request.Request(BASIS + pfad, data=None if daten is None else json.dumps(daten).encode(),
                                 headers={"Content-Type": "application/json"}, method="GET" if daten is None else "POST")
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return json.loads(r.read() or b"null")
    except OSError as e:
        raise Fehler(f"AC Studio antwortet nicht auf {BASIS} ({e}). Starten: launchctl kickstart -k gui/$(id -u)/de.agentur-consulting.studio")


def stand():
    return http("/api/steuer/stand")


def app_da():
    """App offen und ihre Seite hat sich frisch gemeldet (meldet sich alle 10 s, Long-Poll alle 25 s)."""
    try:
        s = stand()
        return bool(s.get("app")) and (s.get("vor_s") or 99) < 27
    except Fehler:
        return False


def warte_app(sek=20, nicht=None):
    """wartet, bis die App verbunden ist; nicht = Client-Kennung einer alten Seite, die nicht zählt"""
    ende = time.time() + sek
    while time.time() < ende:
        if app_da() and (not nicht or stand().get("client") != nicht):
            return True
        time.sleep(0.5)
    return False


def befehl(d, warte=20, abholen=None):
    """Befehl an die App, wartet auf das Ergebnis. abholen: so viele s darf das Abholen dauern, sonst Fehler (für den Rückweg über den Link)."""
    r = http("/api/steuer", dict(d, nur_app=True))
    if abholen:
        e = http(f"/api/steuer/ergebnis?nr={r['nr']}&warte={abholen}", timeout=abholen + 5)
        if not e.get("abgeholt") and not e.get("fertig"):
            http("/api/steuer/erledigt", {"nr": r["nr"], "ok": False, "ergebnis": {"fehler": "nicht abgeholt"}})
            raise Fehler("nicht abgeholt")
    e = http(f"/api/steuer/ergebnis?nr={r['nr']}&warte={warte}", timeout=warte + 5)
    if not e.get("fertig"):
        raise Fehler("Die App hat den Befehl " + ("abgeholt, aber nicht fertig gemeldet" if e.get("abgeholt") else "nicht abgeholt (ist sie offen?)"))
    if not e.get("ok"):
        raise Fehler((e.get("ergebnis") or {}).get("fehler", "Befehl fehlgeschlagen"))
    return dict(e.get("ergebnis") or {}, pfad=r.get("pfad"))


def oeffnen(seite, unterseite="", t=None, abspielen=False, nach_vorn=True):
    if seite not in SEITEN:
        raise Fehler(f"Unbekannte Seite {seite!r}; möglich: {', '.join(SEITEN)}")
    weg = None
    if app_da():
        try:
            befehl({"befehl": "oeffne", "seite": seite, "unterseite": unterseite, "t": t, "abspielen": abspielen, "nach_vorn": nach_vorn},
                   warte=25, abholen=3)
            weg = "Steuerkanal"
        except Fehler as e:
            if str(e) != "nicht abgeholt" and app_da():    # App weg (z. B. gerade beendet): über den Link neu öffnen
                raise
    if not weg:
        try:
            alt = stand().get("client")
        except Fehler:
            alt = None                                   # App zu oder Seite nicht verbunden: über den Link starten (holt die App nach vorn)
        link = "acstudio://" + seite + ("/" + urllib.parse.quote(unterseite, safe="") if unterseite else "")
        subprocess.run(["open"] + ([] if nach_vorn else ["-g"]) + [link], check=True)
        weg = "acstudio-Link"
        if not warte_app(12, alt):                # Link kam bei einer App an, die sich gerade beendet hat: noch einmal
            subprocess.run(["open"] + ([] if nach_vorn else ["-g"]) + [link], check=True)
        if (t is not None or abspielen):
            if not warte_app(25, alt):
                raise Fehler("App geöffnet, meldet sich aber nicht am Steuerkanal; Zeit nicht gesetzt")
            befehl({"befehl": "oeffne", "seite": seite, "unterseite": unterseite, "t": t, "abspielen": abspielen}, warte=25)
        else:
            warte_app(10, alt)
    time.sleep(0.4)
    return {"geoeffnet": f"{seite}/{unterseite}".rstrip("/"), "weg": weg, "stand": stand()}


def videos(status=None, suche=None, archiv=False):
    alle = http("/api/abnahme")
    aus = []
    for v in alle:
        if bool(v.get("archiviert")) != archiv and archiv != "alle":
            continue
        if status and v.get("status") != status:
            continue
        if suche and suche.lower() not in (v.get("titel", "") + " " + v.get("id", "")).lower():
            continue
        ks = v.get("kommentare") or []
        aus.append({"id": v["id"], "titel": v.get("titel"), "version": v.get("version"), "art": v.get("art"), "status": v.get("status"),
                    "erstellt": v.get("erstellt"), "dauer": v.get("dauer"), "kommentare": len(ks),
                    "offen": len([k for k in ks if not k.get("antwort")])})
    aus.sort(key=lambda x: x.get("erstellt") or "", reverse=True)
    return aus


# ---------------- Werkzeuge ----------------

def w_abnahme_zeigen(a):
    vid = a.get("video_id") or ""
    if vid and not any(v["id"] == vid for v in videos(archiv="alle")):
        aehnlich = [v["id"] for v in videos(suche=vid.rsplit("-", 1)[0], archiv="alle")][:5]
        raise Fehler(f"Kein Video mit id {vid!r} auf der Abnahme." + (f" Ähnlich: {', '.join(aehnlich)}" if aehnlich else ""))
    r = oeffnen("abnahme", vid, a.get("zeit"), bool(a.get("abspielen")), a.get("nach_vorn", True))
    return txt(r)


def w_studio_oeffnen(a):
    return txt(oeffnen(a["seite"], a.get("unterseite") or "", nach_vorn=a.get("nach_vorn", True)))


def w_studio_steuern(a):
    b = a["befehl"]
    if b not in ("zeit", "abspielen", "pause", "neu_laden", "nach_vorn"):
        raise Fehler("befehl: zeit, abspielen, pause, neu_laden oder nach_vorn")
    if b == "zeit" and a.get("zeit") is None:
        raise Fehler("zeit fehlt (Sekunden)")
    if not app_da():
        raise Fehler("Die App ist nicht verbunden: erst abnahme_zeigen oder studio_oeffnen")
    r = befehl({"befehl": b, "t": a.get("zeit")})
    return txt({"ok": True, **{k: v for k, v in r.items() if v is not None}})


def w_studio_stand(a):
    s = stand()
    ab = ((s.get("seite") or {}).get("abnahme") or {})
    if ab.get("video_id"):
        v = next((x for x in videos(archiv="alle") if x["id"] == ab["video_id"]), None)
        if v:
            ab.update(titel=v["titel"], version=v["version"], status=v["status"], kommentare=v["kommentare"], offen=v["offen"])
    return txt(s)


def w_studio_bild(a):
    if not app_da():
        raise Fehler("Die App ist nicht verbunden: erst abnahme_zeigen oder studio_oeffnen")
    r = befehl({"befehl": "bild", "breite": int(a.get("breite") or 1600)})
    p = Path(r["pfad"])
    for _ in range(20):
        if p.exists():
            break
        time.sleep(0.1)
    daten = base64.b64encode(p.read_bytes()).decode()
    return {"content": [{"type": "image", "data": daten, "mimeType": "image/png"},
                        {"type": "text", "text": f"Fensterbild der App ({r.get('breite')}x{r.get('hoehe')}), Datei: {p}"}]}


def w_abnahme_videos(a):
    v = videos(a.get("status"), a.get("suche"), bool(a.get("archiv")))
    return txt({"anzahl": len(v), "videos": v[: int(a.get("max") or 30)]})


def txt(d):
    return {"content": [{"type": "text", "text": json.dumps(d, ensure_ascii=False, indent=1)}]}


WERKZEUGE = {
    "abnahme_zeigen": (w_abnahme_zeigen, "Öffnet ein Video der Abnahme in der AC-Studio-App auf Abiels Mac (startet die App, wenn nötig, und holt sie "
                       "nach vorn); ohne video_id die Übersicht aller Videos. Optional an eine Stelle springen oder abspielen. Abnahmen immer hier "
                       "zeigen, nicht im eingebauten Browser.",
                       {"video_id": {"type": "string", "description": "id aus abnahme.py neu / abnahme_videos (leer = Übersicht)"},
                        "zeit": {"type": "number", "description": "Sekunden, an die der Player springt (pausiert)"},
                        "abspielen": {"type": "boolean"},
                        "nach_vorn": {"type": "boolean", "description": "App in den Vordergrund holen (Standard: ja)"}}, []),
    "studio_oeffnen": (w_studio_oeffnen, "Öffnet eine Seite des AC Studio in der App: " + ", ".join(SEITEN) + ". unterseite z. B. ein Clip "
                       "(broll: c/<clip>), ein Dokument oder ein Kunde.",
                       {"seite": {"type": "string", "enum": SEITEN}, "unterseite": {"type": "string"},
                        "nach_vorn": {"type": "boolean", "description": "App in den Vordergrund holen (Standard: ja)"}}, ["seite"]),
    "studio_steuern": (w_studio_steuern, "Bedient die offene App: im Abnahme-Player an eine Zeit springen, abspielen, pausieren; Seite neu laden; "
                       "Fenster nach vorn holen.",
                       {"befehl": {"type": "string", "enum": ["zeit", "abspielen", "pause", "neu_laden", "nach_vorn"]},
                        "zeit": {"type": "number", "description": "Sekunden (nur bei befehl=zeit)"}}, ["befehl"]),
    "studio_stand": (w_studio_stand, "Was die App gerade zeigt: Seite, offenes Abnahme-Video (Titel, Version, Status, Kommentare), Player-Zeit, "
                     "ob es läuft, ob das Fenster sichtbar ist.", {}, []),
    "studio_bild": (w_studio_bild, "Bild vom Inhalt des App-Fensters (PNG), z. B. um zu sehen, welches Bild der Player gerade zeigt oder was Abiel "
                    "mit dem Stift markiert hat. Geht auch, wenn das Fenster verdeckt ist.",
                    {"breite": {"type": "integer", "description": "Pixel, Standard 1600"}}, []),
    "abnahme_videos": (w_abnahme_videos, "Liste der Videos auf der Abnahme (neueste zuerst) mit id, Titel, Version, Status und offenen Kommentaren; "
                       "archivierte (abgegebene) nur mit archiv=true.",
                       {"status": {"type": "string", "enum": ["neu", "kommentiert", "in-arbeit", "abgenommen"]},
                        "suche": {"type": "string", "description": "Teil von Titel oder id"}, "max": {"type": "integer"},
                        "archiv": {"type": "boolean", "description": "nur das Archiv zeigen"}}, []),
}


def werkzeug_liste():
    return [{"name": n, "description": d, "inputSchema": {"type": "object", "properties": p, "required": r}}
            for n, (_, d, p, r) in WERKZEUGE.items()]


def aufrufen(name, args):
    if name not in WERKZEUGE:
        raise Fehler(f"Unbekanntes Werkzeug {name}")
    return WERKZEUGE[name][0](args or {})


def antwort(id_, result=None, error=None):
    m = {"jsonrpc": "2.0", "id": id_}
    m.update({"error": error} if error else {"result": result})
    sys.stdout.write(json.dumps(m, ensure_ascii=False) + "\n")
    sys.stdout.flush()


def main():
    for zeile in sys.stdin:
        zeile = zeile.strip()
        if not zeile:
            continue
        try:
            m = json.loads(zeile)
        except ValueError:
            continue
        meth, id_ = m.get("method"), m.get("id")
        if id_ is None:                      # Benachrichtigung (initialized, cancelled …)
            continue
        try:
            if meth == "initialize":
                antwort(id_, {"protocolVersion": (m.get("params") or {}).get("protocolVersion", "2025-06-18"),
                              "capabilities": {"tools": {}},
                              "serverInfo": {"name": "ac-studio", "version": VERSION},
                              "instructions": "Bedient die AC-Studio-App auf Abiels Mac. Abnahmen immer mit abnahme_zeigen in der App öffnen "
                                              "(nicht im eingebauten Browser); mit studio_stand und studio_bild sehen, was dort gerade ist."})
            elif meth == "ping":
                antwort(id_, {})
            elif meth == "tools/list":
                antwort(id_, {"tools": werkzeug_liste()})
            elif meth == "tools/call":
                p = m.get("params") or {}
                try:
                    antwort(id_, aufrufen(p.get("name"), p.get("arguments")))
                except Fehler as e:
                    antwort(id_, {"content": [{"type": "text", "text": str(e)}], "isError": True})
            else:
                antwort(id_, error={"code": -32601, "message": f"Methode {meth} gibt es nicht"})
        except Exception as e:               # nie abstürzen
            antwort(id_, {"content": [{"type": "text", "text": f"Fehler: {e!r}"}], "isError": True})


if __name__ == "__main__":
    if len(sys.argv) >= 3 and sys.argv[1] == "probe":
        try:
            r = aufrufen(sys.argv[2], json.loads(sys.argv[3]) if len(sys.argv) > 3 else {})
            for c in r["content"]:
                print(c["text"] if c["type"] == "text" else f"[Bild {len(c['data']) * 3 // 4} Bytes]")
        except Fehler as e:
            print("FEHLER:", e)
            sys.exit(1)
    else:
        main()
