#!/usr/bin/env python3
"""Rechnet alle B-Rolls in kleine Vorschau-Videos um (beste zuerst). Kann jederzeit abgebrochen und neu gestartet werden.
Start: <python> vorschauen.py (im selben Ordner wie app.py)
"""
import time, sys
from concurrent.futures import ThreadPoolExecutor
import app

app.lage_pruefen()
if not app.lage["ssd"]:
    sys.exit("B-Roll-Ordner nicht da (SSD angesteckt?): %s" % app.BROLL)
app.index_fuellen()
stand = app.stand or {"clips": {}}
namen = [n for n in app.clip_namen() if not app.proxy_pfad(n).exists()]
namen.sort(key=lambda n: -((stand["clips"].get(n) or {}).get("punkte") or 0))
print("%d Clips umzurechnen" % len(namen), flush=True)
start = time.time()
fertig = [0]


def einer(n):
    try:
        app.proxy_bauen(n)
    except Exception as e:
        print("FEHLER", n, str(e)[:200], flush=True)
    fertig[0] += 1
    if fertig[0] % 10 == 0:
        print("%d/%d  %.0f min" % (fertig[0], len(namen), (time.time() - start) / 60), flush=True)


with ThreadPoolExecutor(3) as p:
    list(p.map(einer, namen))
app.schreib_json(app.INDEX_DATEI, app.index)
print("fertig nach %.0f min" % ((time.time() - start) / 60), flush=True)
