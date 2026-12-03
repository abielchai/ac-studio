# -*- coding: utf-8 -*-
"""Stimme enthallen ("Studio-Sound", Abiel 30.11.2026): Die Stimm-Datei der fertigen Timeline geht durch den ElevenLabs Voice Isolator
und kommt mit gleicher Länge, gleicher Lage und gleicher Lautheit zurück. An der Timeline ändert dieses Skript nichts.
   python stimme_studio.py rechne A03 [A04 ...]   -> audio/<A0x v24 Stimme Studio>.wav + Messwerte
   python stimme_studio.py probe A03 20 12        -> Hörprobe vorher/nachher ab Sekunde 20, je 12 s (mp3)
   python stimme_studio.py setze A03              -> tauscht in Resolve die Quelle des Stimm-Clips (ReplaceClip); alte Datei bleibt liegen
   python stimme_studio.py zurueck A03            -> wieder die alte Datei
Schlüssel: ELEVENLABS_API_KEY aus ~/.config/agentur-consulting/keys.env, sonst aus ~/Downloads/keys.env (Abiel 30.11.). Kostet Credits.
Quelle ist die schon durch die Ton-Kette gelaufene Datei (nicht der Rohton wie bei A01): so bleibt jeder Schnitt exakt an seiner Stelle."""
import os, re, subprocess, sys, uuid, urllib.request, urllib.error
from pathlib import Path
import numpy as np
from scipy.io import wavfile
from scipy.signal import fftconvolve

HIER = Path(__file__).resolve().parent
AUDIO = HIER.parent / "audio"
SR = 48000
FF = "/opt/homebrew/bin/ffmpeg" if os.path.exists("/opt/homebrew/bin/ffmpeg") else "ffmpeg"
ALT = {"A02": "A02 v3 Stimme enthallt.wav"}          # A02 hat keine eigene v24-Datei (nichts gestrichen)


def alt(kurz):
    return AUDIO / ALT.get(kurz, f"{kurz} v24 Stimme enthallt.wav")


def neu(kurz):
    return AUDIO / f"{kurz} v24 Stimme Studio.wav"


def schluessel():
    for pf in ("~/.config/agentur-consulting/keys.env", "~/Downloads/keys.env"):
        pf = os.path.expanduser(pf)
        if os.path.exists(pf):
            for z in open(pf, encoding="utf-8"):
                if z.strip().startswith("ELEVENLABS_API_KEY="):
                    w = z.split("=", 1)[1].strip().strip('"').strip("'")
                    if w:
                        return w
    raise SystemExit("kein ELEVENLABS_API_KEY gefunden")


def lies(p):
    return np.frombuffer(subprocess.run([FF, "-v", "error", "-i", str(p), "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"], capture_output=True, check=True).stdout,
                         np.float32).astype(np.float64)


def lufs(p):
    r = subprocess.run([FF, "-hide_banner", "-nostats", "-i", str(p), "-af", "ebur128=peak=true", "-f", "null", "-"], capture_output=True, text=True).stderr
    return float(re.findall(r"I:\s+(-?[\d.]+) LUFS", r)[-1]), float(re.findall(r"Peak:\s+(-?[\d.]+) dBFS", r)[-1])


def pausen_pegel(x):
    """Abstand zwischen Sprache und den leisesten Stellen (dB): grobes Maß für Raum/Hall zwischen den Wörtern."""
    w = int(0.05 * SR)
    e = np.array([np.sqrt(np.mean(x[i:i + w] ** 2) + 1e-12) for i in range(0, len(x) - w, w)])
    db = 20 * np.log10(e)
    return float(np.percentile(db, 90) - np.percentile(db, 15))


def rechne(kurz):
    q, iso, ziel = alt(kurz), AUDIO / f"{kurz} v24 Stimme isoliert.mp3", neu(kurz)
    ein = AUDIO / f"{kurz} v24 Stimme ein.wav"
    subprocess.run([FF, "-v", "error", "-y", "-i", str(q), "-ac", "1", "-ar", str(SR), "-c:a", "pcm_s16le", str(ein)], check=True)
    if not iso.exists():
        b = uuid.uuid4().hex
        body = (f"--{b}\r\nContent-Disposition: form-data; name=\"audio\"; filename=\"voice.wav\"\r\nContent-Type: audio/wav\r\n\r\n".encode()
                + open(ein, "rb").read() + f"\r\n--{b}--\r\n".encode())
        req = urllib.request.Request("https://api.elevenlabs.io/v1/audio-isolation", data=body, method="POST",
                                     headers={"xi-api-key": schluessel(), "Content-Type": f"multipart/form-data; boundary={b}"})
        try:
            with urllib.request.urlopen(req, timeout=900) as r:
                open(iso, "wb").write(r.read())
        except urllib.error.HTTPError as e:
            raise SystemExit(f"ElevenLabs HTTP {e.code}: {e.read()[:300]}")
    x, y = lies(ein), lies(iso)
    n = min(len(x), len(y), SR * 40)
    vers = int(np.argmax(fftconvolve(y[:n], x[:n][::-1], mode="full"))) - (n - 1)      # y ist um vers Samples später
    y = y[vers:] if vers >= 0 else np.concatenate([np.zeros(-vers), y])
    y = np.concatenate([y, np.zeros(max(0, len(x) - len(y)))])[:len(x)]
    hk = lambda a: np.sqrt((a[:len(a) // 480 * 480].reshape(-1, 480) ** 2).mean(1))          # Hüllkurve in 10-ms-Schritten
    kor = float(np.corrcoef(hk(x), hk(y))[0, 1])
    roh = AUDIO / f"{kurz} v24 Stimme Studio roh.wav"
    wavfile.write(roh, SR, (y / max(1e-9, np.abs(y).max()) * 0.5 * 32767).astype(np.int16))
    i_alt, p_alt = lufs(q)
    i_roh, _ = lufs(roh)
    subprocess.run([FF, "-v", "error", "-y", "-i", str(roh), "-af", f"volume={i_alt - i_roh - 3.01:.2f}dB,alimiter=limit=-1.5dB:attack=3:release=60:level=false,pan=stereo|c0=c0|c1=c0",
                    "-ar", str(SR), "-c:a", "pcm_s16le", str(ziel)], check=True)
    i_neu, p_neu = lufs(ziel)
    sa, sn = wavfile.read(str(q))[1], wavfile.read(str(ziel))[1]
    print(f"{kurz}: Versatz {vers / SR * 1000:.0f} ms, Hüllkurve gleich {kor:.2f} | Länge alt {len(sa)} neu {len(sn)} Samples | "
          f"alt {i_alt:.1f} LUFS / {p_alt:.1f} dBFS, neu {i_neu:.1f} LUFS / {p_neu:.1f} dBFS | "
          f"Abstand Sprache zu Pausen: alt {pausen_pegel(lies(q)):.1f} dB, neu {pausen_pegel(lies(ziel)):.1f} dB", flush=True)
    os.remove(ein); os.remove(roh)


def probe(kurz, ab, dauer):
    ziel = os.path.expanduser(f"~/Agentur Consulting/Studio/Ads v25 Proben/{kurz} Stimme vorher-nachher.mp3")
    os.makedirs(os.path.dirname(ziel), exist_ok=True)
    subprocess.run([FF, "-v", "error", "-y", "-ss", str(ab), "-t", str(dauer), "-i", str(alt(kurz)), "-ss", str(ab), "-t", str(dauer), "-i", str(neu(kurz)),
                    "-filter_complex", "[0:a]apad=pad_dur=0.8[a];[a][1:a]concat=n=2:v=0:a=1", "-b:a", "192k", ziel], check=True)
    print(ziel)


def setze(kurz, zurueck=False):
    from resolve_verbinden import resolve
    p = resolve().GetProjectManager().GetCurrentProject()
    tl = next(p.GetTimelineByIndex(i) for i in range(1, p.GetTimelineCount() + 1) if p.GetTimelineByIndex(i).GetName() == f"{kurz} v24")
    ziel = alt(kurz) if zurueck else neu(kurz)
    assert ziel.exists(), ziel
    pool = {}
    for it in tl.GetItemListInTrack("audio", 1) or []:
        m = it.GetMediaPoolItem()
        pool[m.GetClipProperty("File Path")] = m
    for pf, m in pool.items():
        print(f"{kurz}: {os.path.basename(pf)} -> {ziel.name}: {m.ReplaceClip(str(ziel))}")
    resolve().GetProjectManager().SaveProject()


if __name__ == "__main__":
    was = sys.argv[1]
    if was == "rechne":
        for k in sys.argv[2:]: rechne(k)
    elif was == "probe":
        probe(sys.argv[2], float(sys.argv[3]), float(sys.argv[4]))
    elif was in ("setze", "zurueck"):
        for k in sys.argv[2:]: setze(k, was == "zurueck")
