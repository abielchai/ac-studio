# -*- coding: utf-8 -*-
"""Zweiter Versuch Studio-Stimme (30.11.2026, Abiel hörte beim ersten keinen Unterschied): wie bei A01 den ROHTON des Takes durch den
ElevenLabs Voice Isolator schicken, dann erst die Ton-Kette. Zusammengesetzt nach schnitt/<A0x v24>.json (teile), gleiche Länge wie die
Stimm-Datei der Timeline. Varianten: B = isoliert + Kette, C = zusätzlich Expander (drückt den Raum zwischen den Wörtern).
   python stimme_roh.py A03   -> audio/<A0x> v24 Stimme Studio B.wav / C.wav + Messwerte. Ändert nichts an der Timeline."""
import json, os, subprocess, sys, uuid, urllib.request, urllib.error
import numpy as np
from scipy.io import wavfile
import stimme_studio as SS
from stimme import KETTE
SR, FPS, FF, AUDIO = SS.SR, 30000 / 1001, SS.FF, SS.AUDIO
AROLL = "/Volumes/X10 PRO/Agentur Consulting/02. Ads/Ad01 - Terminkalender/A-Roll"
GATE = "agate=threshold=0.012:ratio=2.5:range=0.2:attack=4:release=140:knee=4,"


def rechne(kurz):
    S = json.load(open(SS.HIER / "schnitt" / f"{kurz} v24.json", encoding="utf-8"))
    take = f"{AROLL}/{S['take']}_entrauscht.MOV"
    ein, iso = AUDIO / f"{S['take']}_roh_mono.wav", AUDIO / f"{S['take']}_roh_isoliert.mp3"
    if not ein.exists():
        subprocess.run([FF, "-v", "error", "-y", "-i", take, "-vn", "-ac", "1", "-ar", str(SR), "-c:a", "pcm_s16le", str(ein)], check=True)
    if not iso.exists():
        b = uuid.uuid4().hex
        body = (f"--{b}\r\nContent-Disposition: form-data; name=\"audio\"; filename=\"voice.wav\"\r\nContent-Type: audio/wav\r\n\r\n".encode()
                + open(ein, "rb").read() + f"\r\n--{b}--\r\n".encode())
        req = urllib.request.Request("https://api.elevenlabs.io/v1/audio-isolation", data=body, method="POST",
                                     headers={"xi-api-key": SS.schluessel(), "Content-Type": f"multipart/form-data; boundary={b}"})
        try:
            with urllib.request.urlopen(req, timeout=900) as r:
                open(iso, "wb").write(r.read())
        except urllib.error.HTTPError as e:
            raise SystemExit(f"ElevenLabs HTTP {e.code}: {e.read()[:300]}")
    y = SS.lies(iso)
    alt = SS.alt(kurz); n_alt = len(wavfile.read(str(alt))[1])
    out = np.zeros(n_alt + SR)
    for t in S["teile"]:
        q, L, d = int(round(t["q0"] / FPS * SR)), int(round((t["q1"] - t["q0"]) / FPS * SR)), int(round(t["t0"] / FPS * SR))
        st = y[q:q + L]; f = 240
        r = np.ones(len(st)); r[:f] = np.linspace(0, 1, f); r[-f:] = np.linspace(1, 0, f)
        out[d:d + len(st)] += st * r
    out = out[:n_alt]
    roh = AUDIO / f"{kurz} v24 Stimme Studio roh.wav"
    wavfile.write(roh, SR, (out / max(1e-9, np.abs(out).max()) * 0.5 * 32767).astype(np.int16))
    i0, _ = SS.lufs(roh); i_alt, p_alt = SS.lufs(alt)
    x_alt = SS.lies(alt)
    hk = lambda a: np.sqrt((a[:len(a) // 480 * 480].reshape(-1, 480) ** 2).mean(1))
    print(f"{kurz}: alt {i_alt:.1f} LUFS, Abstand Sprache/Pausen {SS.pausen_pegel(x_alt):.1f} dB")
    for var, vor in (("B", ""), ("C", GATE)):
        tmp, ziel = AUDIO / f"{kurz} tmp.wav", AUDIO / f"{kurz} v24 Stimme Studio {var}.wav"
        kette = f"volume={-31 - i0:.2f}dB," + vor + KETTE + ",pan=stereo|c0=c0|c1=c0"
        subprocess.run([FF, "-v", "error", "-y", "-i", str(roh), "-af", kette, "-ar", str(SR), "-c:a", "pcm_s16le", str(tmp)], check=True)
        i1, _ = SS.lufs(tmp)
        subprocess.run([FF, "-v", "error", "-y", "-i", str(tmp), "-af", f"volume={i_alt - i1:.2f}dB,alimiter=limit=-1.5dB:attack=3:release=60:level=false", "-ar", str(SR), "-c:a", "pcm_s16le", str(ziel)], check=True)
        os.remove(tmp)
        z = SS.lies(ziel); i2, p2 = SS.lufs(ziel)
        print(f"  {var}: {i2:.1f} LUFS / {p2:.1f} dBFS, Länge gleich {len(wavfile.read(str(ziel))[1]) == n_alt}, Hüllkurve gleich {np.corrcoef(hk(x_alt), hk(z))[0, 1]:.2f}, "
              f"Abstand Sprache/Pausen {SS.pausen_pegel(z):.1f} dB", flush=True)
    os.remove(roh)


if __name__ == "__main__":
    for k in sys.argv[1:]: rechne(k)
