# el_isolate.py <in.wav> <out.mp3>
# COSTS ElevenLabs credits and uploads the audio to ElevenLabs. Voice Isolator (POST /v1/audio-isolation): returns the voice
# without room, noise and background. The key is read through the reel-edit skill's envkey (never printed). Skips when out exists.
import os
import sys
import urllib.error
import urllib.request
import uuid

sys.path.insert(0, r"C:\Users\<nutzer>\.claude\skills\reel-edit\scripts")
from envkey import key

src, out = sys.argv[1], sys.argv[2]
if os.path.exists(out):
    print("exists", out)
    sys.exit(0)
b = uuid.uuid4().hex
body = (f"--{b}\r\nContent-Disposition: form-data; name=\"audio\"; filename=\"voice.wav\"\r\nContent-Type: audio/wav\r\n\r\n".encode()
        + open(src, "rb").read() + f"\r\n--{b}--\r\n".encode())
req = urllib.request.Request("https://api.elevenlabs.io/v1/audio-isolation", data=body, method="POST",
                             headers={"xi-api-key": key("ELEVENLABS_API_KEY"), "Content-Type": f"multipart/form-data; boundary={b}"})
try:
    with urllib.request.urlopen(req, timeout=600) as r:
        data = r.read()
        ctype = r.headers.get("Content-Type")
except urllib.error.HTTPError as e:
    print("HTTP", e.code, e.read()[:400])
    sys.exit(1)
open(out, "wb").write(data)
print("ok", out, len(data), "bytes", ctype)
