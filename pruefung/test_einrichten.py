#!/usr/bin/env python3
"""Tests für Einstellungen und Einrichtung, in einem leeren Test-Benutzerordner (nur Standardbibliothek).

Aufruf:  python3 pruefung/test_einrichten.py      (läuft etwa 10 s, startet kurz ein AC Studio auf einem freien Port)

Simuliert einen fremden Mac: HOME zeigt auf einen leeren Ordner. Es wird kein LaunchAgent geladen (nur die Datei geschrieben),
nichts in Abiels echtem Benutzerordner verändert. SSDs lassen sich nicht verstecken: was unter /Volumes steckt, bleibt sichtbar.
"""
import json
import os
import socket
import subprocess
import sys
import tempfile
import time
import unittest
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PLUGIN = ROOT / "agentur-consulting"
EINRICHTEN = PLUGIN / "werkzeug" / "einrichten" / "einrichten.py"
EINST = PLUGIN / "werkzeug" / "einstellungen.py"


def freier_port():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


class Umgebung(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix="ac-test-")
        self.home = Path(self.tmp.name)
        self.env = {k: v for k, v in os.environ.items() if not k.startswith(("AC_", "CLAUDE_PLUGIN"))}
        self.env["HOME"] = str(self.home)

    def tearDown(self):
        self.tmp.cleanup()

    def lauf(self, *cmd, env=None, eingabe=None):
        r = subprocess.run([*map(str, cmd)], env=env or self.env, capture_output=True, text=True, input=eingabe, timeout=120)
        return r

    def wert(self, k, env=None):
        return self.lauf(sys.executable, EINST, "wert", k, env=env).stdout.strip()


class Einstellungen(Umgebung):
    def test_standard_ist_abiels_mac(self):
        self.assertEqual(self.wert("heim"), str(self.home / "Agentur Consulting"))
        self.assertEqual(self.wert("studio"), str(self.home / "Agentur Consulting" / "AC Studio"))
        self.assertEqual(self.wert("studio_port"), "8800")
        self.assertEqual(self.wert("broll"), "/Volumes/X10 PRO/B-Roll")
        self.assertEqual(self.wert("platten").splitlines(), ["X10 PRO", "My Passport"])

    def test_reihenfolge_umgebung_datei_standard(self):
        f = self.home / ".config/agentur-consulting/einstellungen.json"
        f.parent.mkdir(parents=True)
        f.write_text(json.dumps({"heim": "~/X", "studio_port": 9001}))
        self.assertEqual(self.wert("heim"), str(self.home / "X"))
        self.assertEqual(self.wert("studio"), str(self.home / "X" / "AC Studio"))       # {heim} folgt der Datei
        env = dict(self.env, AC_STUDIO_PORT="9002", AC_HEIM=str(self.home / "Y"))
        self.assertEqual(self.wert("studio_port", env), "9002")
        self.assertEqual(self.wert("studio", env), str(self.home / "Y" / "AC Studio"))

    def test_kaputte_datei_gibt_standard(self):
        f = self.home / ".config/agentur-consulting/einstellungen.json"
        f.parent.mkdir(parents=True)
        f.write_text("{kaputt")
        self.assertEqual(self.wert("studio_port"), "8800")
        out = self.lauf(sys.executable, EINST).stdout
        self.assertIn("nicht lesbar", out)

    def test_ac_speicher_ohne_platte(self):
        env = dict(self.env, AC_SPEICHER_PLATTE="")
        f = self.home / ".config/agentur-consulting/einstellungen.json"
        f.parent.mkdir(parents=True)
        f.write_text(json.dumps({"ac_speicher_platte": ""}))
        out = self.lauf(PLUGIN / "werkzeug/ac/ac", "speicher", env=env).stdout.strip()
        self.assertEqual(out, str(self.home / "Library/Caches/agentur-consulting/ac"))


class Einrichtung(Umgebung):
    def einrichten(self, *extra):
        return self.lauf(sys.executable, EINRICHTEN, "einrichten", "--platten", "", "--material", "{heim}/Material",
                         "--broll", "{heim}/B-Roll", "--speicher-platte", "", "--label", "de.agentur-consulting.studio.test",
                         *extra)

    def test_trocken_legt_nichts_an(self):
        r = self.einrichten("--trocken")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("TROCKENLAUF", r.stdout)
        self.assertEqual([p.name for p in self.home.iterdir()], [])

    def test_einrichten_und_zweiter_lauf(self):
        port = freier_port()
        r = self.einrichten("--port", str(port))
        self.assertEqual(r.returncode, 0, r.stderr)
        h = self.home / "Agentur Consulting"
        daten = h / "AC Studio" / "daten"
        self.assertEqual(json.loads((daten / "abnahme.json").read_text()), [])
        self.assertEqual(json.loads((daten / "eingang.json").read_text()), [])
        self.assertEqual(json.loads((daten / "broll.json").read_text())["clips"], {})
        self.assertTrue((h / "Material" / "02. Ads").is_dir())
        self.assertTrue((h / "Plugin" / "agentur-consulting" / "stilbuch" / "LIESMICH.md").is_file())
        plist = self.home / "Library/LaunchAgents/de.agentur-consulting.studio.test.plist"
        self.assertTrue(plist.is_file())
        # zweiter Lauf: nichts Neues, nichts überschrieben
        (daten / "abnahme.json").write_text('[{"id": "x"}]')
        r2 = self.einrichten("--port", str(port))
        self.assertNotIn("\n+ ", "\n" + r2.stdout)
        self.assertEqual(json.loads((daten / "abnahme.json").read_text()), [{"id": "x"}])

        # Studio aus der Arbeitskopie starten, wie es der LaunchAgent täte
        (daten / "abnahme.json").write_text("[]")
        app = h / "Plugin" / "agentur-consulting" / "studio" / "app.py"
        p = subprocess.Popen([sys.executable, str(app), "--ohne-vorschauen"], env=self.env, cwd=str(h / "AC Studio"),
                             stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        try:
            for _ in range(50):
                try:
                    st = json.loads(urllib.request.urlopen(f"http://localhost:{port}/api/status", timeout=1).read())
                    break
                except Exception:
                    time.sleep(0.2)
            else:
                self.fail("Studio startet nicht")
            self.assertEqual(st["broll_platte"], "B-Roll")
            self.assertEqual(json.loads(urllib.request.urlopen(f"http://localhost:{port}/api/abnahme", timeout=5).read()), [])
            self.assertEqual(urllib.request.urlopen(f"http://localhost:{port}/abnahme", timeout=5).status, 200)
        finally:
            p.terminate()
            p.wait(5)

        # Hooks sehen die neuen Pfade
        env = dict(self.env, CLAUDE_PLUGIN_ROOT=str(PLUGIN), CLAUDE_PLUGIN_DATA=str(self.home / ".daten"))
        out = self.lauf(sys.executable, PLUGIN / "hooks/start.py", env=env, eingabe="{}").stdout
        text = json.loads(out)["hookSpecificOutput"]["additionalContext"]
        self.assertIn(str(h / "Plugin" / "agentur-consulting" / "stilbuch"), text)
        self.assertIn(f"localhost:{port}", text)
        self.assertNotIn("noch nicht eingerichtet", text)

    def test_hook_vor_einrichtung(self):
        env = dict(self.env, CLAUDE_PLUGIN_ROOT=str(PLUGIN), CLAUDE_PLUGIN_DATA=str(self.home / ".daten"))
        out = self.lauf(sys.executable, PLUGIN / "hooks/start.py", env=env, eingabe="{}").stdout
        self.assertIn("noch nicht eingerichtet", out)


if __name__ == "__main__":
    unittest.main(verbosity=2)
