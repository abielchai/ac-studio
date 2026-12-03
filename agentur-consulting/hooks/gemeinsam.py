"""Gemeinsame Helfer der Hooks (nur Standardbibliothek)."""
import json, os, sys
from pathlib import Path

HEIM = Path.home() / "Agentur Consulting"
STUDIO = HEIM / "AC Studio" / "daten"
ARBEITSKOPIE = HEIM / "Plugin" / "agentur-consulting"
WURZEL = Path(os.environ.get("CLAUDE_PLUGIN_ROOT", Path(__file__).resolve().parent.parent))


def eingabe():
    try:
        return json.load(sys.stdin)
    except Exception:
        return {}


def stilbuch():
    s = ARBEITSKOPIE / "stilbuch"
    return s if s.is_dir() else WURZEL / "stilbuch"


def lies_json(p, leer):
    try:
        return json.loads(Path(p).read_text(encoding="utf-8"))
    except Exception:
        return leer


def offene_kommentare(nur_fertig=True):
    """Liste (video, kommentar) aus AC Studio/daten/abnahme.json ohne Antwort.
    nur_fertig: nur Videos, bei denen auf der Seite „Fertig kommentiert“ gedrückt wurde (Entwürfe bleiben liegen)."""
    out = []
    for v in lies_json(STUDIO / "abnahme.json", []):
        if not isinstance(v, dict):
            continue
        if nur_fertig and v.get("status") not in ("kommentiert", "in-arbeit"):
            continue
        for k in v.get("kommentare") or []:
            if isinstance(k, dict) and not k.get("erledigt"):
                out.append((v, k))
    return out


def offene_notizen():
    d = lies_json(STUDIO / "eingang.json", [])
    if isinstance(d, dict):
        d = d.get("eintraege") or d.get("notizen") or list(d.values())
    return [e for e in d if isinstance(e, dict) and not e.get("erledigt")]


def zeit(t):
    try:
        t = float(t)
        return "%d:%05.2f" % (t // 60, t % 60)
    except Exception:
        return "?"


def kommentar_zeile(v, k):
    bis = "–" + zeit(k["bis"]) if k.get("bis") is not None else ""
    alle = " [gilt für alle]" if k.get("alle") else ""
    return f"- {v.get('titel', v.get('id', '?'))} {v.get('version', '')} · {k.get('von', '?')} · {zeit(k.get('t'))}{bis}{alle}: {k.get('text', '')}"


def kontext(ereignis, text):
    print(json.dumps({"hookSpecificOutput": {"hookEventName": ereignis, "additionalContext": text}}, ensure_ascii=False))
