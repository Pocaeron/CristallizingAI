"""Tests for the two land expeditions. Contains spoilers."""
from itertools import product
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase

from cristallizing.__main__ import parser, render, run
from cristallizing.shop import travel


class CrossingTest(TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.save = Path(tmp.name) / "shop.save.json"
        self.cli = parser()

    def do(self, cmd):
        result = run(self.cli.parse_args([*cmd.split(), "--save", str(self.save)]))
        self.assertTrue(render(result))
        return result

    def reject(self, cmd):
        before = self.save.read_bytes()
        with self.assertRaises(ValueError):
            self.do(cmd)
        self.assertEqual(before, self.save.read_bytes())

    def fund(self, amount):
        g = json.loads(self.save.read_text(encoding="utf-8"))
        g["cash"] += amount
        g["ledger"].append([g["day"], amount, "测试拨款"])
        self.save.write_text(json.dumps(g, ensure_ascii=False), encoding="utf-8")

    def start(self, site, late=False):
        self.save.unlink(missing_ok=True)
        opened = self.do("new --scenario shop --seed hi --plain")
        self.first_day = [skin.split(" · ")[0] for _, skin in opened["market"].values()]
        if late:
            self.do(f"advance --days {27 - travel(site)}")
        self.do("dispatch " + site)
        self.reject("dispatch")
        arrival = self.do("advance --days 28")
        self.assertEqual(arrival["day"], 28 if late else 1 + travel(site))
        self.assertEqual(arrival["camera"], "店内")
        self.assertEqual(arrival["stock"][0]["state"], "raw")
        self.reject("advance")
        self.assertEqual(self.do("status"), arrival)
        return arrival

    def north(self, pay=False, wrong=False):
        info = self.do("resolve snow --choice B")
        self.assertNotIn("金褐 /", render(info))
        frost = json.loads(self.save.read_text(encoding="utf-8"))["frost"]
        first = self.first_day
        self.assertEqual(frost["answer"], first[frost["ask"]])
        cmd = "resolve well --choice " + ("B" if pay else "A") + " --request-id fee"
        quiz = self.do(cmd)
        self.assertEqual(self.do(cmd), quiz)
        self.assertEqual(self.do("status"), quiz)
        self.assertEqual(quiz["cash"], info["cash"] - 360 * pay)
        self.assertEqual("包纸摊在井沿上" in render(quiz), pay)
        self.assertIn(f"G{frost['ask'] + 1}", render(quiz))
        options = frost["options"]
        self.assertEqual((len(set(options)), frost["answer"] in options), (3, True))
        pick = options.index(frost["answer"])
        return self.do("resolve rune --choice " + "ABC"[(pick + int(wrong)) % 3])

    def test_quiz(self):
        for pay, wrong in product([False, True], repeat=2):
            self.start("north")
            result = self.north(pay, wrong)
            if wrong:
                self.assertIsNone(result["pending"])
                self.assertIn("鸦羽冰", self.do("card N1")["card"])
            else:
                self.assertEqual(result["pending"], "dawn")
                self.do("resolve dawn --choice A")
                self.assertIn("井底的白昼", self.do("card N1")["card"])

    def test_sight_and_lock(self):
        self.start("north")
        self.north()
        self.do("resolve dawn --choice B")
        self.do("release N1 --unlock")
        self.reject("sight F5")
        self.do("keep N1")
        got = self.do("sight F5")
        self.assertEqual((got["day"], got["sight"]), (5, 2))
        self.reject("sight F5")
        self.reject("inspect F5")
        self.assertEqual(self.do("open F5")["stock"][0]["name"], got["stock"][0]["vision"])
        self.do("buy G1")
        self.do("sight G1")
        self.do("buy G2")
        self.do("sight G2")
        self.do("buy G4")
        self.reject("sight G4")

    def test_decline(self):
        for site, event in [("north", "snow"), ("andes", "stairs")]:
            start = self.start(site)
            self.reject(f"resolve {event} --choice B --unlock")
            end = self.do(f"resolve {event} --choice A")
            for key in ("stock", "cash", "day"):
                self.assertEqual(start[key], end[key])
            self.reject("dispatch " + site)
            self.assertIsNone(end["pending"])

    def test_water(self):
        for x, y, z in product("ABC", "ABC", "AB"):
            with self.subTest(water=x+y, harvest=z):
                start = self.start("andes")
                self.do("resolve stairs --choice B")
                self.do("resolve water1 --choice " + x)
                self.do("resolve water2 --choice " + y)
                got = self.do("resolve harvest --choice " + z)
                self.reject("resolve harvest --choice A")
                if z == "B":
                    self.reject("card U1")
                    self.assertEqual(got["seed_due"], 13)
                    got = self.do("advance --days 28")
                    self.assertEqual(got["day"], 13)
                    self.assertNotIn("seed_due", got)
                self.assertEqual(got["cash"], start["cash"] + (550 if x+y+z == "AAA" else 0))
                self.reject("sell U1")
                self.assertIn("幻想标本", self.do("card U1")["card"])
                self.do("release U1 --unlock")
                self.do("sell U1")

    def test_late_harvest(self):
        self.start("andes", late=True)
        for step in ["stairs B", "water1 C", "water2 B", "harvest B"]:
            self.do("resolve " + step.replace(" ", " --choice "))
        self.assertIn("春天的遗产", self.do("card U1")["card"])
        self.do("advance")
        self.do("close")
        self.assertEqual(self.do("status")["phase"], "end")

    def test_three_journeys_and_old_save(self):
        self.start("andes")
        for step in ["stairs B", "water1 B", "water2 B", "harvest B"]:
            self.do("resolve " + step.replace(" ", " --choice "))
        self.fund(3000)
        self.do("dispatch north")
        self.assertEqual(self.do("advance --days 7")["day"], 13)
        arrival = self.do("advance --days 7")
        self.assertEqual((arrival["day"], arrival["pending"]), (14, "snow"))
        self.assertIn("地下的穗", self.do("card U1")["card"])
        self.do("resolve snow --choice B")
        self.do("resolve well --choice C")
        self.do("dispatch")
        # Old saves from before the update have no site field.
        old = json.loads(self.save.read_text(encoding="utf-8"))
        del old["trip"]["site"]
        self.save.write_text(json.dumps(old), encoding="utf-8")
        self.do("advance")
        self.do("resolve tide --choice B")
        self.assertEqual(self.do("advance")["pending"], "wake")
        for step in ["wake B", "eye A", "reef B", "loom C"]:
            self.do("resolve " + step.replace(" ", " --choice "))
        for key in ["M1", "N1", "U1"]:
            self.assertIn("幻想标本", self.do("card " + key)["card"])
