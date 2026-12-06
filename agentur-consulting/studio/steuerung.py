# -*- coding: utf-8 -*-
"""Steuerkanal des AC Studio (Abiel 06.12.: „dass du die App selber bedienen und Sachen für mich öffnen kannst … fast agent-native“).

Claude (über den MCP-Server werkzeug/studio_mcp) legt Befehle ab, die offene Studio-Seite holt sie per Long-Poll ab, führt sie aus und meldet
Ergebnis und Stand zurück. Läuft die Mac-App, bekommt nur sie die Befehle (nicht ein zusätzlich offener Browser-Tab); Befehle mit "nur_app": true
bekommt nie ein Browser-Tab (der MCP-Server setzt das immer: Abnahmen laufen in der App).
Alles nur im Speicher: startet der Server neu, sind offene Befehle weg (die Seite verbindet sich von selbst wieder).

  POST /api/steuer                {"befehl": "oeffne"|"zeit"|"abspielen"|"pause"|"neu_laden"|"nach_vorn"|"bild", …}  -> {"nr": n}
  GET  /api/steuer/holen?seit=&client=&app=   Long-Poll der Seite (bis 25 s) -> {"befehle": […]}
  POST /api/steuer/stand          Stand der Seite (Seite, Video, Zeit …)
  GET  /api/steuer/stand          letzter Stand + ob eine Seite verbunden ist
  POST /api/steuer/erledigt       {"nr", "ok", "ergebnis"}
  GET  /api/steuer/ergebnis?nr=&warte=   wartet bis zu `warte` s auf das Ergebnis
"""
import threading, time, itertools

_lock = threading.Condition()
_nr = itertools.count(1)
_befehle = []            # {"nr", "befehl", …, "zeit", "an": client|None}
_ergebnisse = {}         # nr -> {"ok", "ergebnis", "zeit"}
_clients = {}            # client -> {"app": bool, "gesehen": t, "start": t, "stand": {...}}
_weg = set()             # abgemeldete Seiten: ihr noch offener Long-Poll darf nichts mehr abholen
VERBUNDEN_S = 30         # so lange gilt eine Seite nach ihrer letzten Meldung als verbunden (Long-Poll 25 s)


def _app_verbunden(jetzt):
    return any(c["app"] and jetzt - c["gesehen"] < VERBUNDEN_S for c in _clients.values())


def befehl(d):
    with _lock:
        b = dict(d, nr=next(_nr), zeit=time.time(), an=None)
        _befehle.append(b)
        del _befehle[:-50]
        _lock.notify_all()
        return {"nr": b["nr"], "verbunden": bool(verbunden())}


def holen(seit, client, app, warte=25.0):
    ende = time.time() + warte
    with _lock:
        while True:
            jetzt = time.time()
            if client in _weg:
                return {"befehle": [], "letzte": 0}
            c = _clients.setdefault(client, {"app": app, "gesehen": jetzt, "start": jetzt, "stand": {}})
            c["app"], c["gesehen"] = app, jetzt
            neueste = max((c2.get("start", 0) for c2 in _clients.values() if c2["app"] and jetzt - c2["gesehen"] < VERBUNDEN_S), default=0)
            darf = (app and c.get("start", 0) >= neueste) or (not app and not _app_verbunden(jetzt))   # nur die neueste App-Seite
            neu = [b for b in _befehle if b["nr"] > seit and b["an"] in (None, client) and jetzt - b["zeit"] < 60
                   and (app or not b.get("nur_app"))] if darf else []
            for b in neu:
                b["an"] = client
            if neu or jetzt >= ende:
                return {"befehle": [{k: v for k, v in b.items() if k != "an"} for b in neu],
                        "letzte": max([b["nr"] for b in _befehle] or [0])}
            _lock.wait(min(5.0, ende - jetzt))


def stand_setzen(client, app, stand, weg=False):
    with _lock:
        if weg:                                          # Seite wird geschlossen/neu geladen
            _clients.pop(client, None)
            _weg.add(client)
            for b in _befehle:                           # angefangen, aber nicht fertig: die nächste Seite übernimmt
                if b["an"] == client and b["nr"] not in _ergebnisse:
                    b["an"] = None
            _lock.notify_all()
            return {"ok": True}
        if client in _weg:
            return {"ok": True}
        c = _clients.setdefault(client, {"app": app, "gesehen": time.time(), "start": time.time(), "stand": {}})
        c.update(app=app, gesehen=time.time(), stand=stand)
        return {"ok": True}


def verbunden():
    jetzt = time.time()
    lebend = {k: c for k, c in _clients.items() if jetzt - c["gesehen"] < VERBUNDEN_S}
    if not lebend:
        return None
    k, c = max(lebend.items(), key=lambda kc: (kc[1]["app"], kc[1].get("start", 0)))
    return {"client": k, "app": c["app"], "vor_s": round(jetzt - c["gesehen"], 1), "stand": c["stand"]}


def stand():
    with _lock:
        v = verbunden()
        return {"verbunden": bool(v), "app": bool(v and v["app"]), "seite": v and v["stand"], "vor_s": v and v["vor_s"], "client": v and v["client"],
                "clients": len([1 for c in _clients.values() if time.time() - c["gesehen"] < VERBUNDEN_S])}


def erledigt(d):
    with _lock:
        _ergebnisse[int(d["nr"])] = {"ok": bool(d.get("ok", True)), "ergebnis": d.get("ergebnis"), "zeit": time.time()}
        for b in _befehle:                               # erledigt = nicht mehr abholbar (auch abgebrochene)
            if b["nr"] == int(d["nr"]) and not b["an"]:
                b["an"] = "-"
        for k in [k for k, e in _ergebnisse.items() if time.time() - e["zeit"] > 600]:
            del _ergebnisse[k]
        _lock.notify_all()
        return {"ok": True}


def ergebnis(nr, warte=10.0):
    ende = time.time() + min(warte, 60)
    with _lock:
        while nr not in _ergebnisse and time.time() < ende:
            _lock.wait(min(2.0, ende - time.time()))
        e = _ergebnisse.get(nr)
        b = next((x for x in _befehle if x["nr"] == nr), None)
        return {"nr": nr, "fertig": e is not None, "abgeholt": bool(b and b["an"]), **(e or {})}
