#!/usr/bin/env python3
"""Nach einem Bash-Aufruf: Export erkannt -> Video in die Abnahme; Video eingetragen -> Seite öffnen und warten."""
import json, re
import gemeinsam as G

d = G.eingabe()
cmd = (d.get("tool_input") or {}).get("command", "")
antwort = d.get("tool_response")
antwort = antwort if isinstance(antwort, str) else json.dumps(antwort or "", ensure_ascii=False)

m = re.search(r'"id":\s*"([^"]+)",\s*"url":\s*"http://localhost:\d+/abnahme', antwort.replace('\\"', '"'))
if m and re.search(r"abnahme\.py[\"']?\s+neu\b", cmd):
    vid = m.group(1)
    werkzeug = G.WURZEL / "werkzeug" / "abnahme" / "abnahme.py"
    G.kontext("PostToolUse",
              f"Video ist in der Abnahme. Jetzt ohne Rückfrage: 1) in der Mac-App öffnen: Werkzeug abnahme_zeigen (MCP ac-studio) mit video_id {vid}, ohne die Werkzeuge Bash `open \"acstudio://abnahme/{vid}\"` "
              f"(fehlt die App: {G.URL}/abnahme#/v/{vid} im eingebauten Browser). 2) Im Hintergrund warten: Bash run_in_background `python3 \"{werkzeug}\" warte {vid}`. "
              "3) Abiel in einem Satz sagen, dass das Video auf der Seite liegt (mit der ehrlichen Prüf-Liste). Details: Skill `abnahme`.")
elif re.search(r"(python\S*|deno|npx)\s[^|;&]*?(v30_export|v30_final|export_final|_render\.py|shorts_render|reels_render|kontrolle_render|hyperframes(@[\d.]+)?\s+render)", cmd):
    G.kontext("PostToolUse",
              "Export erkannt. Ist dabei ein Video oder eine neue Version fertig geworden: jetzt ohne Aufforderung Skill `abnahme` "
              f"(zuerst `\"{G.WURZEL / 'werkzeug' / 'ac' / 'ac'}\" pruefen <export>`, dann mit `abnahme.py neu` eintragen, "
              "Seite öffnen, auf „Fertig kommentiert“ warten).")
