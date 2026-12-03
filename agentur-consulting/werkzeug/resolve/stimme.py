# -*- coding: utf-8 -*-
"""Enthallte Stimme für ein Ad aus der Batch ohne neuen ElevenLabs-Lauf: Ad 01 hat denselben Take (AZR_1300) schon durch den
Voice Isolator geschickt (Ad01 A5/audio/voice_dry.wav, ausgerichtet auf voice_in.wav = Originalton von Ad 01 A).
Je Stück des neuen Schnitts wird die Stelle in voice_in per Kreuzkorrelation gesucht und aus voice_dry übernommen.
Danach die Ton-Kette aus technik.md und eine Messung des Mixes (Stimme + Musikbett mit plan.MUSIK_DB).
Aufruf: python -I stimme.py "A01 Terminkalender"  -> audio/<Ad> Stimme enthallt.wav, gibt die Stimm-Lautstärke für -14 LUFS aus."""
import json, os, re, subprocess, sys
from pathlib import Path
import numpy as np
from scipy.io import wavfile
from scipy.signal import fftconvolve

HIER = Path(__file__).resolve().parent
sys.path.insert(0, str(HIER))
import plan
A5 = Path(plan.MUSIK).parents[1] / "A5" / "audio"
SR = 48000
FPS = 30000 / 1001
KETTE = ("highpass=f=70,volume=15dB,acompressor=threshold=-20dB:ratio=3:attack=5:release=120:knee=4:makeup=1,"
         "volume=8.5dB,alimiter=limit=-1.5dB:attack=3:release=60:level=false")
FF = "/opt/homebrew/bin/ffmpeg" if os.path.exists("/opt/homebrew/bin/ffmpeg") else "ffmpeg"


def lies(pfad, ab=None, dauer=None):
    cmd = [FF, "-v", "error"] + (["-ss", f"{ab:.4f}"] if ab is not None else []) + ["-i", str(pfad)] + \
          (["-t", f"{dauer:.4f}"] if dauer else []) + ["-ac", "1", "-ar", str(SR), "-f", "f32le", "-"]
    return np.frombuffer(subprocess.run(cmd, capture_output=True, check=True).stdout, dtype=np.float32).astype(np.float64)


def lufs(pfad):
    r = subprocess.run([FF, "-hide_banner", "-nostats", "-i", str(pfad), "-af", "ebur128=peak=true", "-f", "null", "-"], capture_output=True, text=True).stderr
    i = float(re.findall(r"I:\s+(-?[\d.]+) LUFS", r)[-1]); p = float(re.findall(r"Peak:\s+(-?[\d.]+) dBFS", r)[-1])
    return i, p


def main(ad):
    S = json.load(open(HIER / "schnitt" / f"{ad}.json", encoding="utf-8"))
    take = os.path.join(plan.AROLL, S["take"] + ".MOV")
    ref, iso = lies(A5 / "voice_in.wav"), lies(A5 / "voice_dry.wav")
    n_out = int(S["ende"] / FPS * SR) + SR
    out = np.zeros(n_out)
    kum = np.concatenate([[0.0], np.cumsum(ref ** 2)])
    for t in S["teile"]:
        q0, q1 = t["q0"] / FPS, t["q1"] / FPS
        seg = lies(take, q0, q1 - q0)
        c = fftconvolve(ref, seg[::-1], mode="valid")
        L = len(seg)
        norm = np.sqrt(np.maximum(kum[L:] - kum[:-L], 0))[:len(c)] * np.linalg.norm(seg) + 1e-12
        k = int(np.argmax(c / norm)); g = float((c / norm)[k])
        dst = int(round(t["t0"] / FPS * SR))
        stueck = iso[k:k + len(seg)]
        f = min(len(stueck), 240)                      # 5 ms Blende gegen Knackser
        rampe = np.ones(len(stueck)); rampe[:f] = np.linspace(0, 1, f); rampe[-f:] = np.linspace(1, 0, f)
        out[dst:dst + len(stueck)] += stueck * rampe
        print(f"  Stück {t['t0']:5d}: in Ad 01 bei {k / SR:6.2f} s, Übereinstimmung {g:.2f}{'  <- PRÜFEN' if g < 0.8 else ''}")
    ziel_dir = HIER / "audio"; ziel_dir.mkdir(exist_ok=True)
    roh = ziel_dir / f"{ad} Stimme enthallt roh.wav"
    wavfile.write(roh, SR, (out[:int(S['ende'] / FPS * SR)] * 32767).clip(-32768, 32767).astype(np.int16))
    ziel = ziel_dir / f"{ad} Stimme enthallt.wav"
    subprocess.run([FF, "-v", "error", "-y", "-i", str(roh), "-af", KETTE + ",pan=stereo|c0=c0|c1=c0", "-ar", str(SR), "-c:a", "pcm_s16le", str(ziel)], check=True)
    # Mix wie in Resolve: Stimme 0 dB + Musik mit MUSIK_DB
    mix = ziel_dir / f"{ad} Mix Messung.wav"
    dauer = S["ende"] / FPS
    subprocess.run([FF, "-v", "error", "-y", "-i", str(ziel), "-i", plan.MUSIK, "-filter_complex",
                    f"[1:a]volume={plan.MUSIK_DB}dB,atrim=0:{dauer:.3f}[m];[0:a][m]amix=inputs=2:normalize=0:duration=first", str(mix)], check=True)
    iv, pv = lufs(ziel); im, pm = lufs(mix)
    print(f"{ad}: Stimme {iv:.1f} LUFS (Spitze {pv:.1f} dBFS), Mix {im:.1f} LUFS (Spitze {pm:.1f}), "
          f"Korrektur für -14 LUFS: {-14 - im:+.1f} dB auf Stimme und Musik")
    return -14 - im


if __name__ == "__main__":
    main(sys.argv[1])
