# -*- coding: utf-8 -*-
"""Sprecher-Clip für eine HyperFrames-Komposition aus der Platte schneiden (02.12.2026). Braucht KEIN Resolve, darf parallel laufen.
   python v30_clip.py <Ad> <name> <ab> <bis> [--ohne-frei] [--projekt <Name>]
ab/bis = Timeline-Bilder von „<Ad> v26“ (bis ausschließend). Ergebnis in Ads v30/<Projekt>/clips/:
   <name>.mp4         h264, crf 14, yuv420p, 30000/1001, bt709: Bild 0 des Clips = Timeline-Bild <ab>
   <name>_frei.webm   derselbe Ausschnitt freigestellt (VP9 mit Alpha, yuva420p, crf 18): Apple-Vision-Personenmaske je Bild (Programm `freisteller`)
   <name>.json        ab, bis, Bildzahlen (zum Nachsehen, aus welchem Bereich ein Clip stammt)
Tipp: je 4 Bilder Rand vor und hinter der Szene mitnehmen, wenn die Komposition ein- oder ausblendet."""
import os, sys, json, shutil, subprocess, tempfile, time
import v30_basis as G
FARBE = ["-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-color_range", "tv"]


def schneide(ad, name, ab, bis, frei=True, projekt=None):
    P = G.Projekt(ad, projekt).anlegen(); n = bis - ab
    assert os.path.exists(P.platte), f"Platte fehlt: {P.platte} (erst v30_platte.py {ad})"
    N = P.laenge() if os.path.exists(P.platte_info) else G.bildzahl(P.platte); assert 0 <= ab < bis <= N, f"Bereich {ab}–{bis} liegt nicht in 0–{N}"
    mp4 = os.path.join(P.clips, name + ".mp4"); webm = os.path.join(P.clips, name + "_frei.webm"); ss = f"{max(0, ab - 0.5) / G.FPS:.5f}"; t0 = time.time()
    subprocess.run([G.FF, "-v", "error", "-y", "-ss", ss, "-i", P.platte, "-frames:v", str(n), "-an", "-vf", "scale=in_color_matrix=bt709:out_color_matrix=bt709,format=yuv420p",
                    "-c:v", "libx264", "-crf", "14", "-preset", "medium", "-pix_fmt", "yuv420p", "-r", "30000/1001"] + FARBE + ["-movflags", "+faststart", mp4], check=True)
    n_mp4 = G.bildzahl(mp4); assert n_mp4 == n, f"{mp4}: {n_mp4} Bilder statt {n}"
    erg = dict(ad=ad, name=name, ab=ab, bis=bis, bilder=n, mp4=mp4, frei=None); zeiten = [f"mp4 {time.time() - t0:.0f} s"]
    if frei:
        tmp = tempfile.mkdtemp(prefix=f"v30_clip_{name}_"); b, m = os.path.join(tmp, "bild"), os.path.join(tmp, "maske"); os.makedirs(b); os.makedirs(m)
        try:
            subprocess.run([G.FF, "-v", "error", "-y", "-ss", ss, "-i", P.platte, "-frames:v", str(n), "-vf", "scale=in_color_matrix=bt709:in_range=tv,format=rgb24", "-start_number", "0", os.path.join(b, "%06d.png")], check=True)
            t1 = time.time(); r = subprocess.run([G.FREISTELLER, b, m], capture_output=True, text=True); zeiten.append(f"Masken {time.time() - t1:.0f} s"); t1 = time.time()
            nm = len([f for f in os.listdir(m) if f.endswith(".png")])
            assert nm == n, f"Freisteller: {nm} Masken statt {n}: {(r.stdout + r.stderr)[-300:]}"
            # Farbe kommt aus dem mp4 selbst (YUV bleibt YUV: kein Umweg über RGB, sonst wird der Freisteller ~2 Stufen dunkler als der Clip); die PNGs dienen nur der Maske
            subprocess.run([G.FF, "-v", "error", "-y", "-i", mp4, "-framerate", "30000/1001", "-start_number", "0", "-i", os.path.join(m, "%06d.png"),
                            "-filter_complex", "[1:v]format=gray[m];[0:v][m]alphamerge,format=yuva420p",
                            "-c:v", "libvpx-vp9", "-pix_fmt", "yuva420p", "-auto-alt-ref", "0", "-crf", "18", "-b:v", "0", "-row-mt", "1", "-cpu-used", "3", "-r", "30000/1001"] + FARBE + [webm], check=True)
            zeiten.append(f"VP9 {time.time() - t1:.0f} s")
        finally:
            shutil.rmtree(tmp, ignore_errors=True)
        n_webm = G.bildzahl(webm); assert n_webm == n, f"{webm}: {n_webm} Bilder statt {n}"
        erg["frei"] = webm
    elif os.path.exists(webm):
        os.remove(webm)                                   # alter Freisteller gleichen Namens würde nicht mehr zum Clip passen
    erg["sekunden"] = round(time.time() - t0, 1)
    json.dump(erg, open(os.path.join(P.clips, name + ".json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(f"{name}: Bilder {ab}–{bis} ({n}) -> {mp4}" + (f" + {os.path.basename(webm)}" if frei else " (ohne Freisteller)") + f" | {erg['sekunden']} s ({', '.join(zeiten)})", flush=True)
    return erg


if __name__ == "__main__":
    frei, opt = G.argumente()
    if len(frei) != 4: raise SystemExit(__doc__)
    schneide(frei[0], frei[1], int(frei[2]), int(frei[3]), frei=not opt.get("ohne-frei"), projekt=opt.get("projekt"))
