#!/usr/bin/env python3
"""Kunden-Datenbank: jeder Kunde von Agentur Consulting einmal mit allem, was wir über ihn wissen.

Daten:  ~/Agentur Consulting/Kunden  (kunden.json + bilder/)   – bleibt lokal, nie auf GitHub
Seite:  http://localhost:<port>/kunden  (AC Studio)

Quellen beim Einsammeln:
  1. agentur-consulting.de/cases und jede Case-Seite: Branche, Zitat, Zahlen (Vorher/Aktuell), Herausforderung, Ziel, Ergebnis, Website, Video
  2. die Website jedes Kunden: Titel, Beschreibung, Social-Links, Firma aus dem Impressum
  3. das Beleg-Archiv (~/Agentur Consulting/Belege): Porträts, Zahlen, Testimonials, in welchen Videos benutzt
  4. Transkripte (YouTube, Drehs, Ads, Onboarding, Case-Videos): wo der Kunde erwähnt wird, mit Textstelle
Eigene Recherche (Websites, die die Case-Seite nicht nennt): Kunden/recherche.json.\nAbiels Notiz, Schlagworte und eigene Felder bleiben beim erneuten Einsammeln erhalten.

  kunden.py einsammeln [--ohne-web]   alles neu lesen (Case-Seiten, Websites, Belege, Transkripte)
  kunden.py liste                     alle Kunden kurz
  kunden.py zeige <name>              alles zu einem Kunden (JSON)
  kunden.py suche <wort …>            Treffer in allen Feldern
Nur Standardbibliothek.
"""
import argparse, concurrent.futures as cf, fcntl, html, json, os, re, ssl, sys, time, unicodedata, urllib.request
from contextlib import contextmanager
from pathlib import Path

HEIM = Path.home() / "Agentur Consulting"
ARCHIV = Path(os.environ.get("AC_KUNDEN", HEIM / "Kunden"))
DATEI = ARCHIV / "kunden.json"
BILDER = ARCHIV / "bilder"
SEITE = Path(__file__).resolve().parent / "seite"
BELEGE = Path(os.environ.get("AC_BELEGE", HEIM / "Belege")) / "belege.json"
X10 = Path("/Volumes/X10 PRO/Agentur Consulting")
BASIS = "https://agentur-consulting.de"
UA = {"User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 14_0) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Safari/605.1.15"}
EIGEN = ("notiz", "schlagworte", "felder", "angepinnt")          # gehört Abiel, wird nie überschrieben
LABEL = {"Vorher", "Aktuell", "Ergebnis", "Nach der Zusammenarbeit", "Beim Agenturstart", "Monatsumsatz", "Davor", "Jetzt"}
TRANSKRIPTE = [
    (X10 / "03. YouTube/01 - 26 Agenturen geholfen/Cases", "Case-Video (YouTube 01)"),
    (HEIM / "03. YouTube/01 - 26 Agenturen geholfen/Arbeitsdateien", "YouTube 01"),
    (X10 / "03. YouTube/02 - Warum deine Agentur bei 30k feststeckt/Arbeitsdateien", "YouTube 02"),
    (X10 / "03. YouTube/03 - VSL Danke-Seite E-Mail-Schablone/Arbeitsdateien", "VSL Danke-Seite"),
    (X10 / "06. Drehs/2026-11-30_Dreh/Transkripte", "Dreh 30.11."),
    (HEIM / "02. Ads/Ad01 - Terminkalender/Arbeitsdateien/source", "Ad01"),
    (HEIM / "Onboarding/Transkripte", "Onboarding"),
]


@contextmanager
def gesperrt():
    ARCHIV.mkdir(parents=True, exist_ok=True)
    with open(str(DATEI) + ".lock", "w") as l:
        fcntl.flock(l, fcntl.LOCK_EX)
        try:
            yield
        finally:
            fcntl.flock(l, fcntl.LOCK_UN)


def lies():
    try:
        return json.loads(DATEI.read_text(encoding="utf-8"))
    except Exception:
        return {"kunden": [], "stand": None}


def schreib(d):
    tmp = DATEI.with_suffix(".tmp")
    tmp.write_text(json.dumps(d, ensure_ascii=False, indent=1), encoding="utf-8")
    os.replace(tmp, DATEI)


def holen(url, roh=False, zeit=12):
    ctx = ssl.create_default_context()
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=zeit, context=ctx) as r:
            b = r.read(3_000_000)
            return b if roh else b.decode(r.headers.get_content_charset() or "utf-8", errors="ignore"), r.geturl()
    except Exception:
        if url.startswith("https://") and not roh:          # manche kleine Seiten haben kaputte Zertifikate
            try:
                with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=zeit, context=ssl._create_unverified_context()) as r:
                    return r.read(3_000_000).decode("utf-8", errors="ignore"), r.geturl()
            except Exception:
                pass
        return None, url


def zeilen(s):
    t = re.sub(r"<script.*?</script>|<style.*?</style>|<noscript.*?</noscript>", "", s, flags=re.S | re.I)
    t = html.unescape(re.sub(r"<[^>]+>", "\n", t))
    return [re.sub(r"\s+", " ", l).strip() for l in t.split("\n") if l.strip()]


def schluessel(name):
    n = unicodedata.normalize("NFKD", name.lower()).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", " ", n.replace("&", " und ")).strip()


def meta(s, name):
    m = re.search(r'<meta[^>]+(?:name|property)=["\']%s["\'][^>]*content=["\']([^"\']*)' % re.escape(name), s, re.I) or \
        re.search(r'<meta[^>]+content=["\']([^"\']*)["\'][^>]*(?:name|property)=["\']%s["\']' % re.escape(name), s, re.I)
    return html.unescape(m.group(1)).strip() if m else ""


# ---------- 1. Case-Seiten ----------

def case_seite(slug):
    s, _ = holen(f"{BASIS}/cases/{slug}")
    if not s:
        return None
    a = s.find("Zurück zu Referenzen")
    b = s.find("Weitere Cases", a)
    L = [l for l in zeilen(s[a:b if b > 0 else len(s)])[1:] if l not in ("Strategie-Call buchen", "Schau dir noch diese weiteren Deep Dives an")]
    if len(L) < 2:
        return None
    k = {"slug": slug, "typ": L[0].replace("‒", "-"), "name": L[1], "zitat": "", "zahlen": [], "herausforderung": [], "ziel": [],
         "ergebnis": "", "website": "", "ueberschrift": "", "stand_zahl": ""}
    rest = L[2:]
    j = 0
    while j < len(rest):                                   # Zitat, Überschrift (Deep-Dive-Seiten), Zahlenpaare bis zur ersten Rubrik
        l = rest[j]
        if l in ("Herausforderung", "Ziel") or (l == "Ergebnis" and k["zahlen"]):
            break
        if re.fullmatch(r"(https?://)?(www\.)?[\w.-]+\.[a-z]{2,}(/\S*)?", l):
            k["website"] = l
        elif l[:1] in "“\"„…" or l.startswith("..."):
            k["zitat"] = k["zitat"] or l.strip("“”\"„ ")
        elif j + 1 < len(rest) and rest[j + 1] in LABEL:
            k["zahlen"].append({"wert": l, "art": rest[j + 1]})
            j += 1
        elif l == "Stand" and j + 1 < len(rest):
            k["stand_zahl"] = rest[j + 1]
            j += 1
        elif not k["ueberschrift"] and len(l) > 25:
            k["ueberschrift"] = l
        elif not k.get("unterzeile") and len(l) > 25:
            k["unterzeile"] = l
        j += 1
    sek = None
    for l in rest[j:]:
        if l in ("Herausforderung", "Ziel", "Ergebnis"):
            sek = l
            continue
        if re.fullmatch(r"(https?://)?(www\.)?[\w.-]+\.[a-z]{2,}(/\S*)?", l):
            k["website"] = l
            continue
        if sek == "Herausforderung":
            k["herausforderung"].append(l)
        elif sek == "Ziel":
            k["ziel"].append(l)
        elif sek == "Ergebnis":
            k["ergebnis"] = (k["ergebnis"] + " " + l).strip()
    m = re.search(r'videoId\\?":\\?"(\d+)', s)
    k["video"] = f"https://vimeo.com/{m.group(1)}" if m else ""
    k["bild_url"] = meta(s, "og:image")
    k["case_url"] = f"{BASIS}/cases/{slug}"
    if not k["zitat"]:
        k["zitat"] = meta(s, "description")
    return k


def cases():
    s, _ = holen(f"{BASIS}/cases")
    if not s:
        raise SystemExit("agentur-consulting.de/cases nicht erreichbar")
    slugs = list(dict.fromkeys(re.findall(r'href="/cases/([a-z0-9-]+)"', s)))
    with cf.ThreadPoolExecutor(8) as ex:
        return [k for k in ex.map(case_seite, slugs) if k]


# ---------- 2. Website des Kunden ----------

SOCIAL = {"instagram": r"instagram\.com/(?!p/|reel/|explore/|accounts/)[\w.]+", "linkedin": r"linkedin\.com/(?:in|company)/[\w%-]+",
          "youtube": r"youtube\.com/(?:@[\w.-]+|c/[\w-]+|channel/[\w-]+)", "facebook": r"facebook\.com/(?!sharer|tr\b|plugins)[\w.-]+",
          "tiktok": r"tiktok\.com/@[\w.]+", "x": r"(?:twitter|x)\.com/(?!intent|share)\w+"}
RECHTSFORM = re.compile(r"\b[\wÄÖÜäöüß&.,' -]{2,60}?\s(?:GmbH(?: & Co\. KG)?|UG(?: \(haftungsbeschränkt\))?|e\.\s?K\.|AG|KG|OHG|GbR|e\.U\.|Ltd\.?|LLC|S\.L\.)(?=\W|$)")


def website(adresse):
    if not adresse or "linkedin.com" in adresse:
        return {}
    url = adresse if adresse.startswith("http") else "https://" + adresse.strip("/")
    s, end = holen(url)
    if not s:
        return {"erreichbar": False, "url": url, "gelesen": time.strftime("%Y-%m-%d")}
    w = {"erreichbar": True, "url": end, "titel": html.unescape(re.sub(r"\s+", " ", (re.search(r"<title[^>]*>(.*?)</title>", s, re.S | re.I) or [None, ""])[1])).strip()[:160],
         "beschreibung": (meta(s, "description") or meta(s, "og:description"))[:400], "social": {}, "gelesen": time.strftime("%Y-%m-%d")}
    if re.search(r"(?i)domain (details|for sale|kaufen|zu verkaufen|steht zum verkauf)|domain is for sale|parked domain|sedo", w["titel"]):
        w["hinweis"] = "Domain scheint geparkt oder verkauft"
    elif re.search(r"\bi\.\s?L\.", w["titel"]):
        w["hinweis"] = "Firma in Liquidation (i. L.)"
    for k, rx in SOCIAL.items():
        m = re.search(r"https?://(?:www\.|de\.|[a-z]{2}\.)?" + rx, s, re.I)
        if m:
            w["social"][k] = m.group(0).rstrip("/")
    imp = next((h for h in re.findall(r'href=["\']([^"\']+)["\']', s) if "impressum" in h.lower() or "imprint" in h.lower()), None)
    if imp:
        iu = urllib.request.urljoin(end, html.unescape(imp))
        t, _ = holen(iu)
        if t:
            w["impressum"] = iu
            text = "\n".join(zeilen(t))
            firmen = [re.sub(r"(?i)^(impressum|imprint|anbieter|betreiber|angaben gemäß.*?)[\s:–-]*", "", f.strip(" ,.-")) for f in RECHTSFORM.findall(text)]
            firmen = [re.sub(r"^(©|\(c\)|copyright|\d{4})[\s©\d–-]*", "", f, flags=re.I).strip() for f in firmen]
            firmen = [f for f in firmen if not re.search(r"(?i)\b(dieser|diese|website|rechte|inhalte|alle|sind|wird|unser|durch)\b", f)]
            firmen = [f for f in firmen if len(f) > 6 and not re.fullmatch(r"(?i)[\s&.,co-]*", re.split(r" (?:GmbH|UG|AG|KG|OHG|GbR|e\.\s?K\.|Ltd|LLC)", f)[0])]
            firmen = [f for f in dict.fromkeys(firmen) if not re.search(r"(?i)google|meta|facebook|amazon|hubspot|wordpress|ionos|strato|cookie|vimeo|youtube|wix|shopify|elementor|hetzner|squarespace|bitte|haftung|insurance|versicherung|hiscox|allianz|ihk|finanzamt|handelsregister|amtsgericht|linkedin|apple|microsoft|stripe|paypal|klarna|calendly|mailchimp|cloudflare|automattic|sendinblue|brevo|usercentrics|borlabs|matomo|hotjar", f)]
            if firmen:
                w["firma"] = firmen[0][-80:].strip()
            for k, rx in SOCIAL.items():
                if k not in w["social"]:
                    m = re.search(r"https?://(?:www\.)?" + rx, t, re.I)
                    if m:
                        w["social"][k] = m.group(0).rstrip("/")
    return w


# ---------- 3. Belege, 4. Transkripte ----------

def belege_je_kunde(kunden):
    try:
        b = json.loads(BELEGE.read_text(encoding="utf-8"))["belege"]
    except Exception:
        return {}
    aus = {}
    for e in b:
        if not e.get("kunde"):
            continue
        ke = schluessel(e["kunde"])
        for k in kunden:
            namen = [schluessel(k["name"])] + [schluessel(x) for x in k.get("alias", [])]
            if any(ke == n or n.startswith(ke + " ") or ke.startswith(n + " ") for n in namen):
                aus.setdefault(k["id"], []).append(e["id"])
                break
    return aus


def suchnamen(k):
    """Namen, nach denen in Transkripten gesucht wird; Vornamen allein nur, wenn sie selten sind."""
    n = {k["name"]} | set(k.get("alias", []))
    voll = [x for x in n if len(x.split()) >= 2 and not x.endswith("GmbH")]
    allein = [x for x in n if len(x.split()) == 1 and len(x) >= 5 and x.lower() not in ("marco", "patrick", "philipp", "maximilian", "christopher", "jürgen")]
    fn = [x.replace(" GmbH", "") for x in n if x.endswith("GmbH")]
    return [x for x in voll + allein + fn if x]


def transkripte():
    texte = []
    for ordner, quelle in TRANSKRIPTE:
        if not ordner.is_dir():
            continue
        for f in sorted(ordner.rglob("*")):
            if f.name.startswith("._") or f.suffix.lower() not in (".txt", ".md", ".srt") or not f.is_file() or f.stat().st_size > 3_000_000:
                continue
            try:
                texte.append((quelle, f, f.read_text(encoding="utf-8", errors="ignore")))
            except Exception:
                pass
    return texte


def erwaehnungen(k, texte):
    aus = []
    for name in suchnamen(k):
        rx = re.compile(r"\b" + re.escape(name).replace(r"\ ", r"\s+").replace("\\&", r"(?:&|und)") + r"\b", re.I)
        for quelle, f, t in texte:
            for m in rx.finditer(t):
                a, b = max(0, m.start() - 160), min(len(t), m.end() + 220)
                stelle = re.sub(r"\s+", " ", t[a:b]).strip()
                zeit = ""
                vor = "" if f.suffix.lower() == ".md" else t[max(0, m.start() - 400):m.start()]
                z = re.findall(r"\[?(\d{1,2}:\d{2}(?::\d{2})?)(?:[.,]\d+)?\]?", vor)
                if z:
                    zeit = z[-1]
                aus.append({"quelle": quelle, "datei": str(f), "zeit": zeit, "stelle": ("… " if a else "") + stelle + (" …" if b < len(t) else "")})
    seen, eind = set(), []
    for e in aus:
        key = (e["datei"], e["stelle"][:80])
        if key not in seen:
            seen.add(key)
            eind.append(e)
    return eind[:40]


def bild_laden(k):
    u = k.get("bild_url")
    if not u:
        return ""
    BILDER.mkdir(parents=True, exist_ok=True)
    ziel = BILDER / (k["id"] + Path(u.split("?")[0]).suffix.lower())
    if not ziel.exists():
        b, _ = holen(u, roh=True)
        if b:
            ziel.write_bytes(b)
    return ziel.name if ziel.exists() else ""


# Weitere Namen je Case (Agentur, Partner, Schreibweisen) für die Suche. Kundennamen gehören nicht in den Code (öffentliches Repo):
# sie liegen lokal in <Kunden-Archiv>/alias.json ({"<slug>": ["Name", …]}).
ALIAS_DATEI = ARCHIV / "alias.json"
def alias_lesen():
    try:
        return json.loads(ALIAS_DATEI.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def einsammeln(ohne_web=False, melde=print):
    melde("Case-Seiten lesen …")
    ks = cases()
    ALIAS = alias_lesen()
    for k in ks:
        k["id"] = k["slug"]
        k["alias"] = ALIAS.get(k["slug"], [])
    alt = {k["id"]: k for k in lies()["kunden"]}
    try:                                                    # eigene Recherche (Website gefunden, obwohl die Case-Seite keine nennt)
        rech = json.loads((ARCHIV / "recherche.json").read_text(encoding="utf-8"))
    except Exception:
        rech = {}
    for k in ks:
        r = rech.get(k["id"]) or {}
        if r.get("website") and not k["website"]:
            k["website"], k["website_herkunft"] = r["website"], r.get("herkunft", "Recherche")
        if r.get("notiz"):
            k["recherche"] = r["notiz"]
    if not ohne_web:
        melde(f"{len(ks)} Kunden, Websites lesen …")
        with cf.ThreadPoolExecutor(10) as ex:
            for k, w in zip(ks, ex.map(lambda k: website(k["website"]), ks)):
                k["web"] = w
    melde("Bilder, Belege, Transkripte …")
    with cf.ThreadPoolExecutor(8) as ex:
        for k, b in zip(ks, ex.map(bild_laden, ks)):
            k["bild"] = b
    bj = belege_je_kunde(ks)
    texte = transkripte()
    for k in ks:
        k["belege"] = bj.get(k["id"], [])
        k["erwaehnungen"] = erwaehnungen(k, texte)
        k["quellen"] = [x for x in (k["case_url"], k.get("video"), (k.get("web") or {}).get("url"), (k.get("web") or {}).get("impressum")) if x]
        a = alt.get(k["id"], {})
        if ohne_web and "web" in a:
            k["web"] = a["web"]
        for f in EIGEN:
            if a.get(f):
                k[f] = a[f]
        k["gelesen"] = time.strftime("%Y-%m-%d")
    for i, a in alt.items():                                # Kunden, die es auf der Website nicht mehr gibt, bleiben (markiert)
        if i not in {k["id"] for k in ks}:
            a["nicht_mehr_online"] = True
            ks.append(a)
    with gesperrt():
        d = lies()
        eigen = {k["id"]: k for k in d["kunden"]}
        for k in ks:                                        # Änderungen, die während des Einsammelns gespeichert wurden
            for f in EIGEN:
                if eigen.get(k["id"], {}).get(f):
                    k[f] = eigen[k["id"]][f]
        d["kunden"] = sorted(ks, key=sortier)
        d["stand"] = time.strftime("%Y-%m-%d %H:%M")
        d["quelle"] = f"{BASIS}/cases"
        schreib(d)
    return d


def zahl(k):
    """höchster Euro-Wert der Case-Karte (zum Sortieren)"""
    best = 0
    for z in k.get("zahlen", []):
        w = z["wert"].replace(" ", "").replace(".", "").replace(" ", "")
        m = re.match(r"(\d+)€", w)
        if m:
            best = max(best, int(m.group(1)))
        elif "6-stellig" in w.lower() or "6stellig" in w.lower():
            best = max(best, 100000)
    return best


def sortier(k):
    return (-zahl(k), -len(k.get("belege", [])), k["name"].lower())


# ---------- Studio ----------

def api_liste():
    d = lies()
    try:
        b = {e["id"]: e for e in json.loads(BELEGE.read_text(encoding="utf-8"))["belege"]}
    except Exception:
        b = {}
    for k in d["kunden"]:
        k["belege_daten"] = [b[i] for i in k.get("belege", []) if i in b]
        k["videos"] = sorted({v for e in k["belege_daten"] for v in e.get("verwendet", [])})
        k["portraet"] = next((e["datei"] for e in k["belege_daten"] if e.get("art") == "Porträt (zugeschnitten)" and e.get("datei")), "")
    return d


def bild_pfad(name):
    p = Path(os.path.normpath(str(BILDER / name)))
    if not str(p).startswith(str(BILDER)) or not p.is_file():
        raise KeyError(name)
    return p


def api_aktion(a):
    with gesperrt():
        d = lies()
        k = next((x for x in d["kunden"] if x["id"] == a.get("id")), None)
        if not k:
            raise KeyError("unbekannter Kunde")
        if "notiz" in a:
            k["notiz"] = str(a["notiz"])[:5000]
        if "schlagworte" in a:
            k["schlagworte"] = [str(x).strip()[:40] for x in a["schlagworte"] if str(x).strip()][:20]
        if "feld" in a:                                     # eigenes Feld setzen oder (leerer Wert) löschen
            f = dict(k.get("felder") or {})
            n, v = str(a["feld"]).strip()[:60], str(a.get("wert", "")).strip()[:1000]
            if n:
                if v:
                    f[n] = v
                else:
                    f.pop(n, None)
            k["felder"] = f
        if "angepinnt" in a:
            k["angepinnt"] = bool(a["angepinnt"])
        schreib(d)
    return k


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    u = ap.add_subparsers(dest="cmd", required=True)
    u.add_parser("einsammeln").add_argument("--ohne-web", action="store_true")
    u.add_parser("liste")
    u.add_parser("zeige").add_argument("name")
    u.add_parser("suche").add_argument("worte", nargs="+")
    a = ap.parse_args()
    if a.cmd == "einsammeln":
        d = einsammeln(a.ohne_web)
        ks = d["kunden"]
        print(f"{len(ks)} Kunden -> {DATEI}; mit Website gelesen: {sum(1 for k in ks if (k.get('web') or {}).get('erreichbar'))}, "
              f"mit Belegen: {sum(1 for k in ks if k.get('belege'))}, in Transkripten erwähnt: {sum(1 for k in ks if k.get('erwaehnungen'))}")
    elif a.cmd == "liste":
        for k in lies()["kunden"]:
            z = " → ".join(f"{x['wert']}" for x in k.get("zahlen", []))
            print(f"{k['name'][:34]:<35} {k['typ'][:30]:<31} {z[:34]:<35} {len(k.get('belege', []))} Belege  {len(k.get('erwaehnungen', []))} Erw.")
    elif a.cmd == "zeige":
        n = schluessel(a.name)
        print(json.dumps([k for k in api_liste()["kunden"] if n in schluessel(k["name"]) or any(n in schluessel(x) for x in k.get("alias", []))],
                         ensure_ascii=False, indent=1))
    elif a.cmd == "suche":
        w = [x.lower() for x in a.worte]
        for k in lies()["kunden"]:
            t = json.dumps(k, ensure_ascii=False).lower()
            if all(x in t for x in w):
                print(f"{k['name']:<35} {k['typ']}")


if __name__ == "__main__":
    main()
