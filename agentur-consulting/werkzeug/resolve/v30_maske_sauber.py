# -*- coding: utf-8 -*-
"""Freistell-Maske (WebM mit Alpha, 1080x1920) bereinigen – Abiel 02.12. abends: Raumstücke (Säule, Dachfenster) blitzen über der Abdunklung auf.
Je Bild:
  1. nur Teile behalten, die bis zum Körper unten reichen (Unterkante ≥ 90 % der typischen Körper-Unterkante, Fläche > 3000 px);
  2. alles über der Kopf-Oberkante − 22 px weg (Kopf-Oberkante = Median der Nachbarbilder ±6; ein Bild, dessen Oberkante weit darüber liegt,
     hat ein am Kopf hängendes Stück und bekommt den Nachbarwert);
  3. Einzelbild-Blitzer weg: ein Teil bleibt nur, wenn es im Bild davor oder danach (±25 px) auch da ist;
  4. Kanten wie vorher: behaltene Fläche um 4 px erweitert × Original-Alpha.
   python v30_maske_sauber.py <frei.webm> <ziel.webm> [--pruefe]   (Original bleibt unverändert)"""
import sys, subprocess
import numpy as np, cv2
FF = "ffmpeg"

def lies(q):
    pr = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height", "-of", "csv=p=0", q], capture_output=True, text=True).stdout.strip().split(",")
    W, H = int(pr[0]), int(pr[1])
    r = subprocess.run([FF, "-v", "error", "-c:v", "libvpx-vp9", "-i", q, "-pix_fmt", "rgba", "-f", "rawvideo", "-"], capture_output=True, check=True).stdout
    return np.frombuffer(r, np.uint8).reshape(-1, H, W, 4).copy(), W, H

def teile(a):
    m = (a > 40).astype(np.uint8); return cv2.connectedComponentsWithStats(m, connectivity=8)

def main(q, z):
    v, W, H = lies(q); T = len(v); print("Bilder", T, f"{W}x{H}")
    unten = []
    for t in range(0, T, max(1, T // 40)):
        n, lab, st, _ = teile(v[t, :, :, 3])
        if n > 1: k = 1 + int(np.argmax(st[1:, 4])); unten.append(st[k][1] + st[k][3])
    grenze = 0.9 * float(np.median(unten)); print("Körper-Unterkante typisch", int(np.median(unten)), "-> Grenze", int(grenze))
    keeps = []
    for t in range(T):
        n, lab, st, _ = teile(v[t, :, :, 3]); k = np.zeros((H, W), bool)
        for j in range(1, n):
            if st[j][1] + st[j][3] >= grenze and st[j][4] > 3000: k |= lab == j
        if not k.any() and n > 1: k = lab == 1 + int(np.argmax(st[1:, 4]))
        keeps.append(k)
    nah = [cv2.dilate(k.astype(np.uint8), np.ones((51, 51), np.uint8)) > 0 for k in keeps]
    keeps = [keeps[t] & (nah[max(0, t - 1)] | nah[min(T - 1, t + 1)]) if 0 < t < T - 1 else keeps[t] for t in range(T)]
    tops = np.array([int(np.where(k.any(1))[0][0]) if k.any() else H for k in keeps])
    gut = tops < H
    for t in range(T):
        nb = tops[max(0, t - 6):t + 7]; nb = nb[nb < H]; est = float(np.median(nb)) if len(nb) else tops[t]
        cut = int(min(tops[t], est) if tops[t] >= est - 18 else est) - 22
        if tops[t] < est - 18: print("Bild", t, "Stück am Kopf: Oberkante", tops[t], "-> Schnitt bei", cut)
        k = keeps[t].copy(); k[:max(0, cut)] = False
        k = cv2.dilate(k.astype(np.uint8), np.ones((9, 9), np.uint8)) > 0
        v[t, :, :, 3] = (v[t, :, :, 3].astype(np.float32) * k).astype(np.uint8)
    # 5. Ausreißer-Bilder (Fläche > 2,5 % über den Nachbarn, z. B. A04 sp3 Bild 210: Säule neben der Hand): nur, was im Bild davor/danach (±7 px) auch Person ist
    a = v[..., 3] > 40; fl = a.reshape(T, -1).sum(1)
    for t in range(1, T - 1):
        med = np.median(np.r_[fl[max(0, t - 2):t], fl[t + 1:t + 3]])
        if fl[t] > 1.025 * med:
            nb = cv2.dilate((a[t - 1] | a[t + 1]).astype(np.uint8), np.ones((15, 15), np.uint8)) > 0
            v[t, :, :, 3] = (v[t, :, :, 3] * nb).astype(np.uint8); print("Bild", t, "Ausreißer: Fläche", int(fl[t]), "statt ~", int(med))
    p =subprocess.Popen([FF, "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgba", "-s", f"{W}x{H}", "-r", "30000/1001", "-i", "-",
                          "-c:v", "libvpx-vp9", "-pix_fmt", "yuva420p", "-b:v", "0", "-crf", "18", "-row-mt", "1", "-cpu-used", "4", "-deadline", "good",
                          "-auto-alt-ref", "0", z], stdin=subprocess.PIPE)
    p.stdin.write(v.tobytes()); p.stdin.close(); p.wait(); assert p.returncode == 0
    print("->", z)

if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
