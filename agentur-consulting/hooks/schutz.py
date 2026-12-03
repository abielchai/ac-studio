#!/usr/bin/env python3
"""Vor Bash/Write/Edit: installierte Plugin-Kopie und Original-B-Rolls schützen."""
import json, re
import gemeinsam as G

d = G.eingabe()
ti = d.get("tool_input") or {}
grund = None
pfad = str(ti.get("file_path", ""))
cmd = str(ti.get("command", ""))
if "/.claude/plugins/cache/" in pfad and "agentur-consulting" in pfad:
    grund = "Das ist die installierte Kopie des Plugins. Nur die Quelle ändern: ~/Agentur Consulting/Plugin/agentur-consulting."
elif re.search(r"(^|[;&|]\s*)(sudo\s+)?rm\s", cmd) and re.search(r"X10 PRO/B-Roll|04\. B-Roll|B-Roll Grade", cmd):
    grund = "Original-B-Rolls und Grade-Ordner werden nie gelöscht (ARB-03, ARB-10). Abiel fragen."
elif "DeleteClips" in cmd:
    grund = "DeleteClips nimmt Abiels Grade mit (ARB-03). Clip ausschalten und auf „abgelegt (aus)“ legen statt löschen."
if grund:
    print(json.dumps({"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "deny", "permissionDecisionReason": grund}}, ensure_ascii=False))
