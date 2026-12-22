"""Synthetic tests only. Run: python3 -m unittest discover -s tests"""
import json, os, subprocess, sys, tempfile, unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCRIPT = ROOT / "scripts" / "tc.py"


class TcTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.env = {**os.environ, "POE2_ROOT": self.tmp.name}

    def tearDown(self):
        self.tmp.cleanup()

    def run_cli(self, *args, stdin=None):
        p = subprocess.run([sys.executable, str(SCRIPT), *args],
                           capture_output=True, text=True, input=stdin, env=self.env)
        self.assertEqual(p.returncode, 0, p.stderr)
        return json.loads(p.stdout)

    def write(self, name, text):
        p = Path(self.tmp.name) / name
        p.write_text(text)
        return str(p)

    def test_contract_init_and_check(self):
        r = self.run_cli("init", "--name", "Test Char", "--fantasy", "Imba DoT")
        self.assertTrue(r["ok"])
        r = self.run_cli("check", "--character", "Test Char")
        self.assertFalse(r["ok"])
        self.assertIn("rails", r["missing"])
        p = Path(self.tmp.name) / "test-char" / "contract.json"
        c = json.loads(p.read_text())
        c.update({"scaling_axes": ["chaos_damage"], "dead_mod_patterns": ["critical"],
                  "defence": "ES", "rails": ["cap fire"]})
        p.write_text(json.dumps(c))
        r = self.run_cli("check", "--character", "Test Char")
        self.assertTrue(r["ok"])
        self.assertEqual(r["missing"], [])

    def test_item_compare(self):
        self.run_cli("init", "--name", "Testchar")
        p = Path(self.tmp.name) / "testchar" / "contract.json"
        c = json.loads(p.read_text())
        c.update({"scaling_axes": ["fire_res", "spirit"],
                  "dead_mod_patterns": ["critical"], "defence": "ES", "rails": ["x"]})
        p.write_text(json.dumps(c))
        item = self.write("item.txt", """Item Class: Body Armours
Rarity: Rare
Doom Shell
Vaal Regalia
--------
Energy Shield: 320
--------
Item Level: 64
--------
+38 to Spirit
+31% to Fire Resistance
27% increased Critical Hit Chance
""")
        equipped = self.write("eq.txt", "+14 to Spirit\n+20% to Fire Resistance\n")
        r = self.run_cli("item", "--character", "Testchar", "--slot", "Body Armour",
                         "--item-file", item, "--equipped-file", equipped)
        self.assertEqual(r["dead_mods"], ["27% increased Critical Hit Chance"])
        self.assertIn("fire_res", r["useful_categories"])
        self.assertEqual(r["delta"]["spirit"], 24)
        self.assertEqual(r["res_delta"], {"fire_res": 11})

    def test_plain_mod_lines_as_item(self):
        self.run_cli("init", "--name", "T")
        p = Path(self.tmp.name) / "t" / "contract.json"
        c = json.loads(p.read_text())
        c.update({"scaling_axes": ["movement_speed"], "dead_mod_patterns": ["stun"],
                  "defence": "ES", "rails": ["x"]})
        p.write_text(json.dumps(c))
        r = self.run_cli("item", "--character", "T", "--slot", "Boots",
                         stdin="25% increased Movement Speed\n+20 to Stun Threshold\n")
        self.assertIn("movement_speed", r["useful_categories"])
        self.assertEqual(r["dead_mods"], ["+20 to Stun Threshold"])


if __name__ == "__main__":
    unittest.main()
