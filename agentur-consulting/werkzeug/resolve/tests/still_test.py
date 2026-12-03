import os, sys, time
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from resolve_verbinden import resolve
from bau import tc
r = resolve(); p = r.GetProjectManager().GetCurrentProject(); tl = p.GetCurrentTimeline()
print(tl.GetName()); r.OpenPage("edit")
T0 = tl.GetStartFrame(); out = os.path.abspath(sys.argv[1]); os.makedirs(out, exist_ok=True)
for f in [int(x) for x in sys.argv[2:]]:
    z = tc(T0 + f); tl.SetCurrentTimecode(z); time.sleep(float(os.environ.get("WARTE", "2.5")))
    d = os.path.join(out, f"f{f:04d}.png"); p.ExportCurrentFrameAsStill(d); print(f, os.path.exists(d))
