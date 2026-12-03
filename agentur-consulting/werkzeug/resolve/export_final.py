# -*- coding: utf-8 -*-
"""Endexport der neun Ads (Abiel 29.11.2026: „alle exportieren, damit es uploadbereit liegt“). Nur Render, an den Timelines wird nichts geändert.
   python export_final.py [A01 ...]   -> ~/Agentur Consulting/02. Ads/Batch Nov 26/Export/Final 2026-11-29/<Name>.mp4 (H.264, 1080x1920, AAC)"""
import sys, os, time, re, subprocess
from resolve_verbinden import resolve
NAMEN = {"A01": "A01 Terminkalender", "A02": "A02", "A03": "A03 9 Recruiting-Agenturen", "A04": "A04 7 E-Commerce-Agenturen",
         "A05": "A05 7 Lead-Gen-Agenturen", "A06": "A06 Softwareagentur 1 Mio", "A07": "A07 Diese Lead-Gen-Agentur",
         "A08": "A08 Diese E-Commerce-Agentur", "A09": "A09 Diese Software-Agentur"}
ZIEL = os.path.expanduser("~/Agentur Consulting/02. Ads/Batch Nov 26/Export/Final 2026-11-29")
os.makedirs(ZIEL, exist_ok=True)
p = resolve().GetProjectManager().GetCurrentProject()
tls = {p.GetTimelineByIndex(i).GetName(): p.GetTimelineByIndex(i) for i in range(1, p.GetTimelineCount() + 1)}
for kurz in sys.argv[1:] or sorted(NAMEN):
    tl = tls[f"{kurz} v24"]
    p.SetCurrentTimeline(tl)
    soll = tl.GetEndFrame() - tl.GetStartFrame()
    pfad = os.path.join(ZIEL, NAMEN[kurz] + ".mp4")
    if os.path.exists(pfad):
        os.remove(pfad)                                   # nur die eigene Datei dieses Laufs
    p.SetCurrentRenderFormatAndCodec("mp4", "H264")
    p.SetRenderSettings(dict(SelectAllFrames=True, TargetDir=ZIEL, CustomName=NAMEN[kurz], FormatWidth=1080, FormatHeight=1920, ExportVideo=True, ExportAudio=True,
                             AudioCodec="aac", VideoQuality=20000))
    job = p.AddRenderJob(); p.StartRendering([job], False); t0 = time.time()
    while p.IsRenderingInProgress():
        time.sleep(3)
    st = p.GetRenderJobStatus(job).get("JobStatus"); p.DeleteRenderJob(job)
    n = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-count_packets", "-show_entries", "stream=nb_read_packets", "-of", "csv=p=0", pfad], capture_output=True, text=True).stdout.strip()
    r = subprocess.run(["ffmpeg", "-hide_banner", "-i", pfad, "-vf", "blackdetect=d=0.03:pix_th=0.06", "-af", "ebur128=peak=true", "-f", "null", "-"], capture_output=True, text=True).stderr
    print(f"{kurz}: {st} {time.time() - t0:.0f} s | Bilder {n} (Soll {soll}) | Schwarz {re.findall(r'black_start:([0-9.]+)', r) or 'keine'} | "
          f"{re.findall(r'I:\s+(-?[0-9.]+) LUFS', r)[-1]} LUFS, Spitze {re.findall(r'Peak:\s+(-?[0-9.]+) dBFS', r)[-1]} dBFS | {os.path.getsize(pfad) / 1e6:.0f} MB", flush=True)
