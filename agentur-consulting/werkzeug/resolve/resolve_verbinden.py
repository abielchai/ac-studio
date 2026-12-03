import os, sys
import pfade
os.environ.setdefault("RESOLVE_SCRIPT_API", pfade.RESOLVE_API)
os.environ.setdefault("RESOLVE_SCRIPT_LIB", pfade.RESOLVE_LIB)
sys.path.append(os.path.join(os.environ["RESOLVE_SCRIPT_API"], "Modules"))
import DaVinciResolveScript as dvr
def resolve():
    return dvr.scriptapp("Resolve")
