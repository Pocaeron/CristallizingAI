"""百物柜、重访与不依赖查看顺序的随机事件。"""
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase

from cristallizing import cabinet, expeditions, trade
from cristallizing.__main__ import load, pack, parser, read, render, run, unpack, validate
from cristallizing.field import post
from cristallizing.shop import CABINET_OFFSET, FACES, act, actions, item, new_game, view


def voyage(g, site="pine", way="D"):
    act(g, "dispatch", site)
    act(g, "advance", days=28)
    act(g, "resolve", "survey", choice=way)
    act(g, "advance", days=28)
    validate(g)
    return "R" + str(g["day"])


class CabinetTest(TestCase):
    def test_each_site_and_all_45_labels(self):
        self.assertEqual(set(cabinet.INDEX), set(expeditions.STATIONS))
        self.assertEqual(len({name for name, _, _ in cabinet.FACES}), 45)
        found = set()
        for site, station in expeditions.STATIONS.items():
            for n in range(40):
                g = new_game(str(n), "long")
                k = voyage(g, site)
                self.assertEqual(list(g["stones"]), [k])
                s = g["stones"][k]
                i = s["souvenir"]
                self.assertEqual(i // 3, cabinet.INDEX[site] // 3)
                self.assertEqual(s["grade"], CABINET_OFFSET + i)
                self.assertIn(station.name, read(g, "card", k)["card"])
                self.assertIn(FACES[s["grade"]][0], render(read(g, "cabinet", None)))
                self.assertEqual(cabinet.progress(g, site), 1)
                found.add(i)
        self.assertEqual(found, set(range(45)))

    def test_same_seed_reads_reload_and_weather(self):
        g = new_game("voyager", "long")
        act(g, "dispatch", "pine")
        act(g, "advance", days=7)
        saved = pack(g)
        outcomes = []
        for reopen in (False, True):
            if reopen:
                g = validate(unpack(saved))
                for page in ("book", "map", "cabinet", "journal", "status", "crew", "plans"):
                    render(read(g, page, None))
                self.assertEqual(g, unpack(saved))
            act(g, "resolve", "survey", choice="D")
            g = validate(unpack(pack(g)))
            act(g, "advance", days=7)
            outcomes.append(pack(g))
        self.assertEqual(*outcomes)
        weather = {expeditions.forecast(g, "pine", d) for d in range(1, 200, 7)}
        self.assertEqual(weather, set(expeditions.WEATHER))
        self.assertEqual(expeditions.forecast(g, "pine", 1), expeditions.forecast(g, "pine", 7))

    def test_seasonal_sale_and_quality(self):
        cases, quality = set(), set()
        for n in range(160):
            g = new_game(str(n), "long")
            k = voyage(g)
            s = g["stones"][k]
            quality.add(s["quality"])
            base = cabinet.GRADES[s["quality"]][1]
            self.assertTrue(base*90//100 <= s["appraisal"] <= base*110//100)
            matches = cabinet.KINDS[s["souvenir"] % 3] == cabinet.demand(g)
            cases.add(matches)
            offer = s["appraisal"] * (130 if matches else 100) // 100
            self.assertEqual(item(g, k)["offer"], offer)
            self.assertFalse(trade.fits(s, {"style": "natural"}))
            with self.assertRaises(ValueError):
                act(g, "cut", k, method="ball")
            cash = g["cash"]
            act(g, "sell", k)
            self.assertEqual(g["cash"], cash + offer)
            self.assertIn("在店 无", render(read(g, "cabinet", None)))
            self.assertIn("针叶谷", render(read(g, "cabinet", None)))
            validate(g)
        self.assertEqual(cases, {True, False})
        self.assertEqual(quality, set(range(4)))

    def test_duplicate_samples_exhibition_and_gift(self):
        g = new_game("gallery", "long")
        post(g, 9000, "展馆测试")
        for _ in range(6):
            k = voyage(g)
            act(g, "keep", k)
        records = g["campaign"]["cabinet"]
        self.assertEqual(len(records), 3)
        self.assertEqual(sum(r["count"] for r in records.values()), 6)
        for i, r in records.items():
            best = max(s["quality"] for s in g["stones"].values() if s["souvenir"] == int(i))
            self.assertEqual(r["best"], best)
        self.assertEqual(g["campaign"]["marks"], [])
        self.assertIsNone(g["pending"])
        act(g, "build", "gallery")
        act(g, "exhibit")
        self.assertIn("百物联展 150", render(read(g, "journal", "full")))
        act(g, "inscribe", k, text="给远方的朋友")
        act(g, "send", k)
        with self.assertRaises(ValueError):
            act(g, "send", k)
        self.assertIn("给远方的朋友", render(read(g, "card", k)))
        self.assertEqual(cabinet.progress(g, "pine"), 3)
        self.assertNotIn(k, render(read(g, "cabinet", None)))
        self.assertEqual(g, validate(unpack(pack(g))))
        next(iter(records.values()))["count"] += 1
        with self.assertRaises(ValueError):
            validate(g)

    def test_incidental_finds_and_listing(self):
        results = set()
        for seed in range(50):
            g = new_game(str(seed), "long")
            k = voyage(g, way="A")
            self.assertIn("F4", g["stones"])
            results.add(k in g["stones"])
            if k in g["stones"]:
                act(g, "list", k, price=500)
                self.assertNotIn("auction " + k, actions(g))
                act(g, "unlist", k)
                act(g, "auction", k)
                self.assertIn(g["stones"][k]["state"], ("open", "sold"))
                validate(g)
        self.assertEqual(results, {True, False})

    def test_short_modes_do_not_offer_samples(self):
        with TemporaryDirectory() as tmp:
            for mode in ("letter", "shop"):
                def cli(cmd):
                    return run(parser().parse_args(["--save", tmp + "/" + mode, *cmd.split()]))
                cli("new --scenario " + mode)
                for cmd in ("cabinet", "resolve E18 --choice D", "resolve survey --choice D"):
                    with self.assertRaises(ValueError):
                        cli(cmd)

    def test_single_file_in_isolation(self):
        exe = Path(__file__).resolve().parents[1] / "blind.py"
        with TemporaryDirectory() as tmp:
            def cli(cmd):
                return subprocess.check_output([sys.executable, "-I", str(exe), *cmd.split()],
                                               cwd=tmp, text=True)
            for cmd in ("new --seed test", "dispatch pine", "advance --days 7",
                        "resolve survey --choice D", "advance"):
                cli(cmd)
            self.assertIn("已录 1 种", cli("cabinet"))
            self.assertIn("针叶谷", cli("card R4"))
            self.assertIn("百物 1 种", cli("map"))
            self.assertIn("R4", cli("actions"))
            self.assertIn("R4", render(view(load(Path(tmp, ".cristallizing", "shop.save.json")))))
