# -*- coding: utf-8 -*-
"""Pfade für Windows-PC und MacBook an einer Stelle (Umzug auf den Mac, 26.11.2026).

Der SSD-Ordner "Agentur Consulting" wird aus der Lage dieser Datei abgeleitet
(…/Agentur Consulting/02. Ads/Batch Nov 26/Arbeitsdateien), egal ob die SSD als D: oder als /Volumes/My Passport hängt.
In plan.py dürfen Pfade weiter als r"D:\\Agentur Consulting\\…" stehen: wandle() setzt sie für den jeweiligen Rechner um."""
import os, sys
from pathlib import Path

MAC = sys.platform == "darwin"
HIER = Path(__file__).resolve().parent
BASIS = HIER.parents[2]                     # …/Agentur Consulting
ALT = "d:\\agentur consulting"              # so stehen die Pfade in plan.py

if MAC:
    RESOLVE_APP = "/Applications/DaVinci Resolve/DaVinci Resolve.app"
    RESOLVE_API = "/Library/Application Support/Blackmagic Design/DaVinci Resolve/Developer/Scripting"
    RESOLVE_LIB = RESOLVE_APP + "/Contents/Libraries/Fusion/fusionscript.so"
    RESOLVE_USER = Path.home() / "Library/Application Support/Blackmagic Design/DaVinci Resolve"
    LUT_ORDNER = Path("/Library/Application Support/Blackmagic Design/DaVinci Resolve/LUT")
    PROZESS = "Resolve"
else:
    RESOLVE_APP = r"C:\Program Files\Blackmagic Design\DaVinci Resolve\Resolve.exe"
    RESOLVE_API = r"C:\ProgramData\Blackmagic Design\DaVinci Resolve\Support\Developer\Scripting"
    RESOLVE_LIB = r"C:\Program Files\Blackmagic Design\DaVinci Resolve\fusionscript.dll"
    RESOLVE_USER = Path(os.environ.get("APPDATA", "")) / "Blackmagic Design/DaVinci Resolve/Support"
    LUT_ORDNER = Path(r"C:\ProgramData\Blackmagic Design\DaVinci Resolve\Support\LUT")
    PROZESS = "Resolve.exe"

FUSION_SKRIPTE = RESOLVE_USER / "Fusion" / "Scripts"          # dort liegt "Edit/AC Captions setzen.py"
FUSION_VORLAGEN = RESOLVE_USER / "Fusion" / "Templates"       # dort liegen die AC-Titel und -Effekte


def wandle(pfad):
    """r"D:\\Agentur Consulting\\02. Ads\\x.mp4" -> Pfad auf diesem Rechner. Andere Pfade bleiben unverändert."""
    s = str(pfad)
    if s.lower().startswith(ALT):
        rest = [t for t in s[len(ALT):].replace("/", "\\").split("\\") if t]
        return str(BASIS.joinpath(*rest))
    return s


def wandle_lut(lut):
    """LUT-Angabe relativ zu Resolves LUT-Ordner ("AgenturConsulting\\x.cube") mit dem Trenner dieses Rechners."""
    return os.path.join(*[t for t in str(lut).replace("/", "\\").split("\\") if t])


if __name__ == "__main__":
    print("System:", "Mac" if MAC else "Windows")
    print("SSD-Ordner:", BASIS, "| vorhanden:", BASIS.exists())
    for k in ("RESOLVE_APP", "RESOLVE_API", "RESOLVE_LIB", "FUSION_SKRIPTE", "FUSION_VORLAGEN", "LUT_ORDNER"):
        v = globals()[k]
        print(f"{k:16s} {v}  {'ok' if os.path.exists(v) else 'FEHLT'}")
