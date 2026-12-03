# Packs the overview page (Ads\Ad01_Aenderungen\index.html) into ONE file with all media embedded, for showing to the client:
#   Ad01_Aenderungen_Kunde.html     complete stand-alone page (fonts embedded too) - send it, or open it by double click
#   Ad01_Aenderungen_Artefakt.html  the same page in the form the Claude Artifact tool expects (no doctype/head/body, Google
#                                   Fonts link, under 16 MB) - a session that has that tool can publish this file as it is
# Media come from A5\pack (pack_media.py). The local HyperFrames button is replaced by the whole video.
# Run: python -I pack_page.py
import base64
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))
PAGE = r"C:\Users\<nutzer>\Documents\Agentur Consulting\Ads\Ad01_Aenderungen"
PACK = os.path.join(HERE, "pack")
src = open(os.path.join(PAGE, "index.html"), encoding="utf-8").read()
b64 = lambda p: base64.b64encode(open(p, "rb").read()).decode()


def one(s, old, new):
    assert s.count(old) == 1, (old[:70], s.count(old))
    return s.replace(old, new)


style = src[src.index("<style>") + 7:src.index("</style>")]
main = src[src.index("<main>"):src.index("</main>") + 7]
script = src[src.index("<script>") + 8:src.index("</script>")]

# ---- CSS: no reset on :root (the artifact frame pads it), safe side gutters, hero with the whole video
style = re.sub(r'\s*@font-face \{[^\n]*\n', "\n", style)
style = one(style, "* { box-sizing: border-box; margin: 0; padding: 0; }", "*, *::before, *::after { box-sizing: border-box; }\n  body, h1, h2, h3, p, figure { margin: 0; }")
style = one(style, ":root { --bg: #f8f8f9;", ":root { color-scheme: light; --bg: #f8f8f9;")
style = one(style, "main { max-width: 1280px; margin: 0 auto; padding: 44px 32px 72px; }",
            "main { max-width: 1280px; margin: 0 auto; padding-block: 44px 72px; padding-left: max(32px, env(safe-area-inset-left, 0px)); padding-right: max(32px, env(safe-area-inset-right, 0px)); }")
style = one(style, "main { padding: 28px 16px 48px; }", "main { padding-block: 28px 48px; padding-left: max(16px, env(safe-area-inset-left, 0px)); padding-right: max(16px, env(safe-area-inset-right, 0px)); }")
style = one(style, "  header { display: flex; align-items: flex-end; justify-content: space-between; gap: 28px; flex-wrap: wrap; margin-bottom: 30px; }",
            "  header { display: flex; align-items: flex-end; justify-content: space-between; gap: 36px; flex-wrap: wrap; margin-bottom: 34px; }\n"
            "  .intro { margin-top: 16px; max-width: 46ch; color: var(--mute); font-size: 17px; }\n"
            "  .hero { width: min(250px, 62vw); flex: none; }")

# ---- header: the whole video instead of the local preview button
i0, i1 = main.index("    <div>\n      <a class=\"btn\""), main.index("  </header>")
main = main[:i0] + """    <figure class="hero">
      <div class="m"><video src="media/full.mp4" poster="media/full.jpg" controls playsinline preload="none"></video></div>
      <figcaption><b>A</b><span><strong>Ganzes Video</strong> · neuer Stand, kleine Vorschau</span></figcaption>
    </figure>
""" + main[i1:]
main = one(main, "<span>drei Vorschläge zum Testen.</span></h1>", "<span>drei Vorschläge zum Testen.</span></h1>\n      <p class=\"intro\">Links jeweils vorher, rechts nachher. Ein Klick startet oder stoppt das Paar.</p>")
script = one(script, 'document.querySelectorAll(".tri video, audio")', 'document.querySelectorAll(".tri video, .hero video, audio")')

# ---- media: images and posters inline, video and audio through a small loader (blob first, data URI as fallback)
media = {}


def img(m):
    name = m.group(2)
    return f'{m.group(1)}="data:image/jpeg;base64,{b64(os.path.join(PACK, name))}"'


def av(m):
    name = m.group(1)
    media[name] = b64(os.path.join(PACK, name))
    return f'data-m="{name}"'


main = re.sub(r'(poster)="media/([^"]+\.jpg)"', img, main)
main = re.sub(r'(src)="media/([^"]+\.jpg)"', img, main)
main = re.sub(r'src="media/([^"]+\.(?:mp4|m4a))"', av, main)
assert "media/" not in main, re.findall(r'media/[^"]+', main)[:3]
loader = ("  // every clip is stored in this file; it is handed to the player as a blob (a data URI is the fallback)\n  const M = {\n"
          + ",\n".join(f'    "{k}": "{v}"' for k, v in media.items()) + """
  };
  const MIME = { mp4: "video/mp4", m4a: "audio/mp4" };
  document.querySelectorAll("[data-m]").forEach((el) => {
    const type = MIME[el.dataset.m.split(".").pop()], data = M[el.dataset.m], uri = "data:" + type + ";base64," + data;
    try {
      const bin = atob(data), buf = new Uint8Array(bin.length);
      for (let i = 0; i < bin.length; i++) buf[i] = bin.charCodeAt(i);
      el.addEventListener("error", () => { if (el.src !== uri) el.src = uri; }, { once: true });
      el.src = URL.createObjectURL(new Blob([buf], { type }));
    } catch (e) { el.src = uri; }
  });
""")
TITLE = "Ad 01 Änderungen"
FONTS_LINK = '<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Funnel+Display:wght@300..800&family=Inter+Tight:wght@100..900&display=swap">'
FONTS_EMBED = "".join(
    f'  @font-face {{ font-family: "{fam}"; src: url("data:font/ttf;base64,{b64(os.path.join(PAGE, "fonts", f))}") format("truetype"); font-weight: {w}; font-display: swap; }}\n'
    for fam, f, w in (("Funnel Display", "FunnelDisplay_wght.ttf", "300 800"), ("Inter Tight", "InterTight_wght.ttf", "100 900")))
body = f"{main}\n<script>\n{loader}{script}</script>\n"
artifact = f'<title>{TITLE}</title>\n<meta name="claude:viewport-fit-sides" content="cover">\n{FONTS_LINK}\n<style>{style}</style>\n{body}'
alone = (f'<!doctype html>\n<html lang="de">\n<head>\n<meta charset="utf-8">\n<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">\n<title>{TITLE}</title>\n'
         f'<style>\n{FONTS_EMBED}{style}</style>\n</head>\n<body>\n{body}</body>\n</html>\n')
for name, text in (("Ad01_Aenderungen_Artefakt.html", artifact), ("Ad01_Aenderungen_Kunde.html", alone)):
    open(os.path.join(PAGE, name), "w", encoding="utf-8", newline="\n").write(text)
    print("%-32s %.2f MB, %d clips embedded" % (name, len(text.encode("utf-8")) / 1e6, len(media)))
