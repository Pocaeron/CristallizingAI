"""长线开店。用公开动作走日历和入口，只有扩建单测额外拨款。"""
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from unittest import TestCase

from cristallizing import expeditions, journal, trade
from cristallizing.__main__ import load, pack, parser, read, render, run, unpack, validate
from cristallizing.field import post
from cristallizing.shop import FACES, act, actions, new_game, view


class LongTest(TestCase):
    def setUp(self):
        self.g = new_game("onward", "long")

    def play(self, cmd, target=None, **opts):
        g = self.g
        g["notes"] = []
        act(g, cmd, target, **opts)
        validate(g)
        return g["pending"]

    def voyage(self, site, how="A"):
        self.play("dispatch", site)
        for _ in range(9):
            if self.play("advance", days=28):
                break
        self.assertEqual(self.g["pending"], "survey")
        self.play("resolve", "survey", choice=how)
        for _ in range(9):
            if not self.g["trip"]:
                break
            self.play("advance", days=28)
        self.assertFalse(self.g["trip"])
        return "F" + str(self.g["day"])

    def test_opening_keeps_the_map_optional(self):
        screen = render(view(self.g))
        self.assertNotIn("dispatch ", screen)
        self.assertIn("map", screen)
        self.assertIn("dispatch north", render(read(self.g, "actions", None)))
        self.assertIn("north", render(read(self.g, "map", None)))
        self.assertNotIn("heading", view(self.g))

    def test_default_and_legacy(self):
        with TemporaryDirectory() as d:
            def cli(*args):
                return run(parser().parse_args([*args, "--save", d + "/s"]))
            self.assertEqual(len(cli("new")["routes"]), 15)
            self.assertIn("雾湾", render(cli("map")))
            cli("dispatch", "pine", "--request-id", "one")
            old = Path(d, "s").read_bytes()
            cli("dispatch", "pine", "--request-id", "one")
            self.assertEqual(Path(d, "s").read_bytes(), old)
            cli("advance", "--days", "7")
            for cmd in (("work",), ("next",), ("dispatch", "north"), ("lead", "Evelyn")):
                with self.assertRaises(ValueError):
                    cli(*cmd)
            self.assertEqual(load(Path(d, "s"))["pending"], "survey")
            self.assertIn("survey", render(cli("status")))
            self.assertIn("针叶谷", render(cli("journal")))
            cli("resolve", "survey", "--choice", "A")
            self.assertIsNone(cli("advance")["pending"])
            self.assertIn("针叶谷", render(cli("book")))
        g = new_game("old", "shop")
        self.assertNotIn("campaign", validate(unpack(pack(g))))
        self.assertNotIn("next", actions(g))

    def test_each_site_is_repeatable_and_first_visit_is_ordinary(self):
        for site in expeditions.STATIONS:
            with self.subTest(site=site):
                self.g = new_game("ordinary", "long")
                for _ in range(2):
                    k = self.voyage(site)
                    self.assertIsNone(self.g["pending"])
                    self.assertEqual(self.g["stones"][k]["fieldsite"], site)
                    self.assertNotIn("heading", view(self.g))

    def test_five_separate_local_paths_decline_retry_and_no_farm(self):
        for entry, region in expeditions.ENTRIES.items():
            with self.subTest(region=region):
                self.g = g = new_game("letters", "long")
                sites = sorted((k for k, v in expeditions.STATIONS.items() if v.region == region),
                               key=lambda k: expeditions.STATIONS[k].days)
                a, b = sites[:2]
                k = self.voyage(a)
                if region == "north":
                    self.play("inspect", k)
                elif region == "andes":
                    self.play("sell", k)
                else:
                    self.play("open", k)
                    if region == "egypt":
                        self.play("cut", k, method="wand")
                    else:
                        self.play("keep", k)
                        if region == "shanhai":
                            self.play("show", k)
                self.assertEqual(g["campaign"]["marks"], [region])
                self.voyage(b, "B")
                self.assertIsNone(g["pending"])
                self.voyage(sites[2], "B")
                self.assertIsNone(g["pending"])
                self.assertNotIn("unseal " + region, actions(g))
                while g["phase"] == "shop":
                    self.play("batch", days=7)
                self.play("next")
                self.voyage(a)
                self.assertIsNone(g["pending"])
                self.assertNotIn("heading", view(g))
                self.assertIn("unseal " + region, actions(g))
                self.play("work")
                self.play("unseal", region)
                self.assertEqual(g["pending"], entry)
                self.assertIn("heading", view(g))
                self.play("resolve", entry, choice="A")
                self.assertFalse(g["campaign"]["stories"])
                self.voyage(a)
                self.play("unseal", region)
                self.assertEqual(g["pending"], entry)
                self.play("resolve", entry, choice="B")
                for _ in range(16):
                    if not g["pending"]:
                        break
                    self.play("resolve", g["pending"], choice=actions(g)[0][-1])
                self.assertIsNone(g["pending"])
                self.assertEqual(g["campaign"]["stories"], [region])
                while g["phase"] == "shop":
                    self.play("batch", days=7)
                self.play("next")
                while g["cash"] < 650:
                    self.play("batch", days=7)
                self.voyage(a)
                self.assertIsNone(g["pending"])
                self.assertEqual(len(g["campaign"]["stories"]), 1)
                self.assertNotIn("unseal " + region, actions(g))

    def test_observation_only_and_repeated_site_limit(self):
        self.voyage("mist", "B")
        self.voyage("mist", "B")
        self.voyage("mist")
        self.assertIsNone(self.g["pending"])
        self.voyage("cape", "B")
        self.assertIsNone(self.g["pending"])
        self.voyage("lagoon", "B")
        self.assertFalse(self.g["campaign"].get("letters"))
        self.assertNotIn("老船长", render(read(self.g, "book", None)))
        while self.g["phase"] == "shop":
            self.play("batch", days=7)
        self.play("next")
        self.play("batch", days=7)
        self.voyage("mist")
        self.assertIn("unseal mist", actions(self.g))
        self.assertIsNone(self.g["pending"])
        while self.g["phase"] == "shop":
            self.play("batch", days=7)
        self.play("close")
        self.g = validate(unpack(pack(self.g)))
        self.play("next")
        self.play("unseal", "mist")
        self.assertEqual(self.g["pending"], "wake")
        self.assertFalse(self.g["campaign"]["marks"])

    def test_years_roll_over_once_and_all_views_survive(self):
        g = self.g
        self.play("buy", "G1")
        self.play("open", "G1")
        self.play("keep", "G1")
        self.play("inscribe", "G1", text="给十年后的你")
        self.play("knock", text="开门")
        for season in range(12):
            while g["phase"] == "shop":
                self.play("batch", days=7)
            self.assertEqual(g["day"], 28 * (season + 1))
            self.assertEqual(sum(x[2] == "周租" for x in g["ledger"]), 4*(season+1))
            cash = g["cash"]
            self.play("close")
            self.play("next")
            self.assertEqual(g["cash"], cash)
            self.assertEqual(g["day"], 28*(season+1)+1)
            self.assertIn("G"+str(12*(season+1)+1), view(g)["market"])
        self.assertEqual(g["season"], "第4年秋")
        self.play("send", "G1")
        self.assertIn("第4年秋", render(read(g, "papyrus", None)))
        self.assertIn("第3年夏", render(journal.read(g, True)))
        self.assertIn("第3年夏", render(read(g, "ledger", None)))
        self.assertEqual(g, validate(unpack(pack(g))))

    def test_staff_and_special_projects(self):
        g = self.g
        post(g, 30000, "测试拨款")
        self.play("lead", "Evelyn")
        self.voyage("pine", "C")
        self.assertTrue(g["campaign"]["records"]["pine"]["observed"])
        self.assertEqual(g["campaign"]["crew"]["Evelyn"], 1)
        self.play("build", "bench")
        self.assertEqual(trade.prospects(g, "G1", "wand")["fee"], 35)
        self.play("build", "branch")
        self.play("build", "gallery")
        with self.assertRaises(ValueError):
            self.play("build", "gallery")
        for i, style in enumerate(("ball", "polish", "wand")):
            k = next(iter(view(g)["market"]))
            self.play("buy", k)
            self.play("open", k)
            self.play("cut", k, method=style)
            self.play("keep", k)
        self.play("exhibit")
        with self.assertRaises(ValueError):
            self.play("exhibit")
        # 这一周有掺假的货。连续验货，选真品送拍。
        for k in view(g)["market"]:
            self.play("assay", k)
            if "相符" in view(g)["assays"][k]:
                break
        else:
            self.fail("本周缺少可拍的真品")
        self.play("buy", k)
        self.play("open", k)
        self.play("auction", k)
        self.assertEqual(sum(r[2].startswith("送拍 ") for r in g["ledger"]), 1)

    def test_blind_works_without_repo(self):
        path = Path(__file__).resolve().parents[1] / "blind.py"
        with TemporaryDirectory() as d:
            for cmd in ("new", "dispatch mist", "batch --days 7", "resolve survey --choice B",
                        "advance", "book"):
                output = subprocess.check_output([sys.executable, "-I", str(path), *cmd.split()],
                                                 cwd=d, text=True)
            self.assertIn("潮线蓝螺", output)
