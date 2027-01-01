"""Integration tests. Contains story spoilers."""

import json
from itertools import product
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase

from cristallizing.__main__ import parser, run
from cristallizing.field import draw


class VoyageTest(TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.save = Path(tmp.name) / "voyage.save.json"
        self.cli = parser()

    def do(self, cmd):
        return run(self.cli.parse_args([*cmd.split(), "--save", str(self.save)]))

    def reject(self, cmd):
        previous = self.save.read_bytes()
        with self.assertRaises(ValueError):
            self.do(cmd)
        self.assertEqual(previous, self.save.read_bytes())

    def arrive(self, seed="blue", late=False):
        self.save.unlink(missing_ok=True)
        self.do("new --scenario shop --seed " + seed)
        self.do("buy G1")
        self.do("open G1")
        self.do("keep G1")
        self.do("advance --days 22" if late else "work")
        self.do("dispatch")
        self.do("advance")
        self.do("resolve tide --choice B")
        arrival = self.do("advance --days 14")
        self.assertEqual(arrival["pending"], "wake")
        self.assertEqual(arrival["day"], 28 if late else 7)
        return arrival

    def test_endings(self):
        # First voyage launches on day 4. Exercise both wind directions.
        seeds = {draw({"seed": str(i)}, "winds", 4).randrange(10) < 6: str(i)
                 for i in range(20)}
        self.assertEqual(len(seeds), 2)
        finds = set()
        for wind, seed in seeds.items():
            for name, sound, last in product("AB", "AB", "ABC"):
                with self.subTest(wind=wind, name=name, sound=sound, last=last):
                    start = self.arrive(seed)
                    self.do("resolve wake --choice B")
                    self.do("resolve eye --choice " + name)
                    loom = self.do("resolve reef --choice " + sound)
                    self.assertEqual(loom, self.do("status"))
                    if last == "C" and (name, sound) != ("A", "B"):
                        self.reject("resolve loom --choice C")
                        continue
                    end = self.do("resolve loom --choice " + last)
                    self.assertIsNone(end["pending"])
                    self.assertEqual(start["day"], end["day"])
                    self.assertEqual(end["cash"], start["cash"] - (300 if name == "B" else 0))
                    original = [s for s in end["stock"] if s["id"] != "M1"]
                    self.assertEqual(start["stock"], original)
                    self.assertEqual(end["camera"], "店内")
                    self.reject("resolve loom --choice A")
                    if last == "B" and not wind and sound == "B":
                        self.reject("card M1")
                        continue
                    relic = end["stock"][-1]
                    self.assertEqual((relic["id"], relic["state"]), ("M1", "kept"))
                    finds.add(relic["name"])
                    self.reject("sell M1")
                    self.do("release M1 --unlock")
                    self.do("sell M1")
                    self.assertIn(relic["name"], self.do("card M1")["card"])
        self.assertEqual(len(finds), 6)

    def test_departure_and_replay(self):
        start = self.arrive()
        self.reject("work")
        self.reject("advance")
        self.reject("resolve wake --choice B --unlock")
        self.do("resolve wake --choice B")
        cmd = "resolve eye --choice B --request-id stamp"
        paid = self.do(cmd)
        self.assertEqual(paid, self.do(cmd))
        self.assertEqual(paid["cash"], start["cash"] - 300)
        self.reject("resolve eye --choice B")
        self.do("resolve reef --choice B")
        self.do("resolve loom --choice A")
        for _ in range(16):
            self.do("work")
        self.do("dispatch")
        self.do("advance")
        self.do("resolve tide --choice B")
        self.assertIsNone(self.do("advance")["pending"])

    def test_no_money_on_last_day(self):
        start = self.arrive(late=True)
        self.assertLess(start["cash"], 300)
        eye = self.do("resolve wake --choice B")
        self.assertEqual(eye["actions"], ["resolve eye --choice A"])
        self.reject("resolve eye --choice B")
        self.do("resolve eye --choice A")
        self.do("resolve reef --choice B")
        self.do("resolve loom --choice C")
        self.assertIn("G1", self.do("card M1")["card"])
        state = self.do("advance")
        if state["phase"] == "closing":
            state = self.do("close")
        self.assertEqual(state["phase"], "end")
        self.assertEqual(len([r for r in self.do("ledger")["ledger"] if r[2] == "周租"]), 4)

    def test_no_anchor_and_decline(self):
        for hit in [True, False]:
            seed = next(str(i) for i in range(60)
                        if (draw({"seed": str(i)}, "wake", 1).randrange(4) == 0) == hit)
            self.save.unlink(missing_ok=True)
            start = self.do("new --scenario shop --seed " + seed)
            self.assertNotIn("伊塔卡", json.dumps(start, ensure_ascii=False))
            self.do("dispatch")
            self.do("advance")
            self.do("resolve tide --choice B")
            state = self.do("advance")
            if not hit:
                self.assertIsNone(state["pending"])
                continue
            self.assertEqual(state["pending"], "wake")
            end = self.do("resolve wake --choice A")
            for key in ("stock", "day", "cash", "camera", "market"):
                self.assertEqual(end[key], state[key])
            self.assertIsNone(end["pending"])
