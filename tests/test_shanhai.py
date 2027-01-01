"""南山分支，含结局与路线测试。"""
import json
from itertools import product
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase

from cristallizing import shanhai as m
from cristallizing.__main__ import parser, render, run, validate
from cristallizing.shop import act, new_game, view


class ScrollTest(TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name) / "south.save.json"
        self.cli = parser()

    def do(self, cmd):
        result = run(self.cli.parse_args([*cmd.split(), "--save", str(self.path)]))
        self.assertTrue(render(result))
        return result

    def reject(self, cmd):
        before = self.path.read_bytes()
        with self.assertRaises(ValueError):
            self.do(cmd)
        self.assertEqual(before, self.path.read_bytes())

    def arrive(self, late=False):
        self.do("new --scenario shop --seed south --plain")
        if late:
            self.do("advance --days 17")
        self.do("dispatch shanhai")
        result = self.do("advance --days 28")
        self.assertEqual(result["pending"], "scroll")
        self.assertEqual(result["day"], 28 if late else 11)
        self.assertEqual(result["camera"], "店内")
        self.assertNotIn("第十一山", render(result))
        return result

    def follow(self, steps):
        data = self.do("resolve scroll --choice B")
        for n, step in enumerate(steps, 1):
            self.assertEqual(self.do("status"), data)
            # Play solely from the visible descriptions and the matching marginal note.
            page = render(data)
            target = next(e for e in m.BOOK if e.sighting in page)
            letter = next(line[0] for line in data["notes"] if target.margin in line)
            self.do(f"resolve leaf{n} --choice {letter}")
            self.reject(f"resolve leaf{n} --choice {letter}")
            data = self.do(f"resolve trace{n} --choice {step}")
        return data

    def test_decline(self):
        start = self.arrive()
        self.reject("atlas")
        self.reject("resolve scroll --choice C")
        self.reject("resolve scroll --choice B --unlock")
        end = self.do("resolve scroll --choice A")
        self.assertEqual(start["stock"], end["stock"])
        self.reject("dispatch shanhai")
        self.reject("atlas")

    def test_last_day_portrait(self):
        self.arrive(late=True)
        self.assertEqual(self.follow("BBB")["pending"], "fold")
        self.do("resolve fold --choice B")
        self.reject("card H1")
        self.do("advance")
        self.do("close")
        self.assertIn("它画下了你", render(self.do("atlas")))
        self.assertEqual(len([r for r in self.do("ledger")["ledger"] if r[2] == "周租"]), 4)

    def test_exchange_and_replay(self):
        start = self.arrive()
        self.assertEqual(self.follow("BAB")["pending"], "fold")
        self.reject("work")
        cmd = "resolve fold --choice A --request-id window"
        end = self.do(cmd)
        self.assertEqual(end, self.do(cmd))
        self.assertEqual(end["cash"], start["cash"])
        self.assertEqual(end["stock"][0], start["stock"][0])
        self.assertIn("第十一山", self.do("card H1")["card"])
        self.reject("sell H1")
        self.do("release H1 --unlock")
        self.do("sell H1")
        self.assertEqual(self.do("status")["cash"], start["cash"] + 11)
        self.assertIn("第十一山", render(self.do("atlas")))
        self.assertNotIn("route", json.loads(self.path.read_text(encoding="utf-8"))["atlas"])

    def test_ordinary_sample(self):
        self.arrive()
        data = self.follow("AAA")
        self.assertIsNone(data["pending"])
        self.assertEqual(len(data["stock"]), 2)
        self.assertIn(data["stock"][1]["name"], render(self.do("atlas")))
        self.assertEqual(render(self.do("atlas")).count("〔采样〕"), 3)

    def test_routes_and_endings(self):
        seen = set()
        pairs = set()
        for i in range(1000):
            if len(seen) == 18:
                break
            g = new_game(str(i), "shop")
            act(g, "dispatch", "shanhai")
            act(g, "advance", days=10)
            act(g, "resolve", "scroll", choice="B")
            route = g["atlas"]["route"]
            seen.add(tuple(route))
            for t in route:
                picks = m.candidates(g)
                self.assertEqual(len(set(picks)), 3)
                if t in (4, 5):
                    self.assertTrue({4, 5}.issubset(picks))
                c = "ABC"[picks.index(t)]
                act(g, "resolve", g["pending"], choice=c)
                act(g, "resolve", g["pending"], choice="B")
                pairs.add(t)
            self.assertEqual(view(g)["pending"], "fold")
        self.assertEqual(len(pairs), 8)
        self.assertEqual(len(seen), 18)
        for pattern in product("ABX", repeat=3):
            g = new_game("path", "shop")
            act(g, "dispatch", "shanhai")
            act(g, "advance", days=10)
            act(g, "resolve", "scroll", choice="B")
            for n, step in enumerate(pattern):
                t = g["atlas"]["route"][n]
                c = (m.candidates(g).index(t) + (step == "X")) % 3
                act(g, "resolve", g["pending"], choice="ABC"[c])
                if step != "X":
                    act(g, "resolve", g["pending"], choice=step)
            special = "X" not in pattern and pattern.count("B") >= 2
            self.assertEqual(g["pending"] == "fold", special)
            if special:
                act(g, "resolve", "fold", choice="B")
            self.assertIsNone(g["pending"])
            self.assertEqual("H1" in g["stones"], "A" in pattern)
            self.assertEqual(len(g["atlas"]["pages"]), 3)
            validate(g)
