# -*- coding: utf-8 -*-
"""Endexport der neun „<Ad> v30“ (Abiel 02.12. ~20:30: „jetzt bitte alle neuen Videos exportieren“).
   python v30_final.py [A01 …]   -> ~/Agentur Consulting/02. Ads/Batch Nov 26/Export/Final 2026-12-02/<Ad> v30.mp4 (H.264 20000 kbit/s, 1080x1920, AAC)
Danach je Datei: Bildzahl = Timeline, Schwarzbilder, LUFS/Spitze. Die Timelines werden nicht verändert; ein vorhandener Export gleichen Namens wird nicht überschrieben."""
import os, sys, re, subprocess
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import v30_resolve as R
ZIEL = os.path.expanduser("~/Agentur Consulting/02. Ads/Batch Nov 26/Export/Final 2026-12-02")
ADS = sys.argv[1:] or [f"A0{i}" for i in range(1, 10)]

def messe(p):
    n = int(subprocess.run(["ffprobe", "-v", "error", "-count_packets", "-select_streams", "v:0", "-show_entries", "stream=nb_read_packets", "-of", "csv=p=0", p], capture_output=True, text=True).stdout.strip())
    e = subprocess.run(["ffmpeg", "-hide_banner", "-i", p, "-vf", "blackdetect=d=0.05:pix_th=0.06", "-af", "ebur128=peak=true", "-f", "null", "-"], capture_output=True, text=True).stderr
    schwarz = re.findall(r"black_start:([0-9.]+) black_end:([0-9.]+)", e)
    return n, float(re.findall(r"I:\s+(-?[0-9.]+) LUFS", e)[-1]), float(re.findall(r"Peak:\s+(-?[0-9.]+) dBFS", e)[-1]), schwarz

def arbeit(S):
    tls = S.tls(); os.makedirs(ZIEL, exist_ok=True); fertig = []
    for ad in ADS:
        tl = tls[f"{ad} v30"]; soll = tl.GetEndFrame() - tl.GetStartFrame(); name = f"{ad} v30"
        assert not os.path.exists(os.path.join(ZIEL, name + ".mp4")), f"{name}.mp4 gibt es schon"
        st = S.rendere(tl, ZIEL, name, "mp4", "H264", ExportAudio=True, AudioCodec="aac", VideoQuality=20000)
        print(ad, "gerendert:", st, flush=True); fertig.append((ad, soll))
    return fertig

fertig = R.laufe(arbeit, "Endexport v30 (Hauptsession)")
for ad, soll in fertig or []:
    p = os.path.join(ZIEL, f"{ad} v30.mp4"); n, lufs, spitze, schwarz = messe(p)
    print(f"{ad}: Bilder {n} (Soll {soll}) {'OK' if n == soll else 'ABWEICHUNG'} | {lufs} LUFS, Spitze {spitze} dBFS | Schwarz: {schwarz or 'keins'}", flush=True)
