"""日舟、分支独立性、纸莎草旅记。含谜底。"""

import json
from itertools import product
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase

from cristallizing import egypt
from cristallizing.__main__ import parser, render, run, validate
from cristallizing.shop import act, new_game


class NileTest(TestCase):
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

    def tell(self, event, choice):
        return self.do(f"resolve {event} --choice {choice}")

    def sail(self):
        self.do("dispatch egypt")
        state = self.do("advance --days 20")
        self.assertEqual(state["pending"], "barque")
        self.assertEqual(state["camera"], "店内")
        return state

    def test_all_initial_tilts_and_all_placements(self):
        # Both directions, all 13 possible gaps, all 27 placements.
        seen = set()
        for start in [n for n in range(-13, 14) if n]:
            balanced = 0
            for moves in product("ABC", repeat=3):
                g = new_game("weigh", "shop")
                act(g, "dispatch", "egypt")
                act(g, "advance", days=6)
                act(g, "resolve", "barque", choice="B")
                g["scale"].update(start=start, delta=start)
                expected = start
                for event, c, weight in zip(egypt.SCALES, moves, (9, 3, 1)):
                    act(g, "resolve", event, choice=c)
                    expected += weight * {"A": 1, "B": -1, "C": 0}[c]
                    self.assertEqual(g["scale"]["delta"], expected)
                balanced += expected == 0
                self.assertEqual(g["pending"], "rewind" if expected else "sunrise")
                act(g, "resolve", g["pending"], choice="B")
                self.assertIsNone(g["pending"])
                self.assertEqual((g["day"], g["cash"]), (7, 1700))
                self.assertEqual(g["stones"]["E1"]["state"], "kept")
                validate(g)
                seen.add(g["stones"]["E1"]["grade"])
            self.assertEqual(balanced, 1)
        self.assertEqual(len(seen), 4)  # One of the two balanced rewards was chosen.

    def test_retry_receipt_and_sale(self):
        self.do("new --scenario shop --seed nile --plain")
        start = self.sail()
        self.reject("resolve barque --choice B --unlock")
        self.tell("barque", "B")
        self.reject("advance")
        self.reject("resolve turquoise --choice C")
        for stage in egypt.SCALES:
            self.tell(stage, "C")
        result = self.tell("rewind", "A")
        self.assertEqual(result, self.do("status"))
        self.reject("resolve rewind --choice A")
        state = json.loads(self.save.read_text(encoding="utf-8"))
        n = state["scale"]["start"]
        for stage, w in zip(egypt.SCALES, (9, 3, 1)):
            step = min((-1, 0, 1), key=lambda s: abs(n + s*w))
            self.tell(stage, {-1: "B", 0: "C", 1: "A"}[step])
            n += step*w
        cmd = "resolve sunrise --choice A --request-id sunrise"
        end = self.do(cmd)
        self.assertEqual(end, self.do(cmd))
        self.assertEqual(end["stock"][0], start["stock"][0])
        self.assertEqual(end["day"], start["day"])
        self.assertEqual(end["cash"], start["cash"])
        self.reject("dispatch egypt")
        self.reject("sell E1")
        self.do("release E1 --unlock")
        self.do("sell E1")
        self.assertIn("地平线的金缝", render(self.do("card E1")))
        before = self.save.read_bytes()
        lines = render(self.do("papyrus"))
        self.assertIn("已随客人远行", lines)
        self.assertIn("再称时两盘齐平", lines)
        for title in ("北境", "伊塔卡", "倒雨谷", "南山古道"):
            self.assertNotIn(title, lines)
        self.assertEqual(before, self.save.read_bytes())

    def test_day_28_second_miss_still_gets_relic(self):
        self.do("new --scenario shop --seed late")
        self.do("advance --days 21")
        self.assertEqual(self.sail()["day"], 28)
        self.tell("barque", "B")
        for attempt in range(2):
            for stage in egypt.SCALES:
                result = self.tell(stage, "C")
            if not attempt:
                self.tell("rewind", "A")
        self.assertIsNone(result["pending"])
        self.do("advance")
        self.do("close")
        self.assertIn("幻想标本", render(self.do("card E1")))
        self.assertIn("季末", render(self.do("papyrus")))
        self.assertEqual(sum(r[2] == "周租" for r in self.do("ledger")["ledger"]), 4)

    def test_decline_preserves_ordinary_return(self):
        self.do("new --scenario shop")
        start = self.sail()
        end = self.tell("barque", "A")
        self.assertEqual(end["stock"], start["stock"])
        self.assertEqual(end["cash"], start["cash"])
        self.assertIn("dispatch north", end["actions"])
        self.reject("card E1")

    def test_order_does_not_change_results(self):
        def trip(site):
            self.do("dispatch " + site)
            self.do("advance --days 28")
            if site == "north":
                self.tell("snow", "B")
                self.tell("well", "C")
            else:
                self.tell("barque", "B")
                for stage in egypt.SCALES:
                    self.tell(stage, "C")
                self.tell("rewind", "B")

        outcomes = []
        for order in (("north", "egypt"), ("egypt", "north")):
            self.save.unlink(missing_ok=True)
            self.do("new --scenario shop --seed daily")
            for site in order:
                trip(site)
            outcomes.append([self.do(f"card {key}") for key in ("N1", "E1")])
            story = render(self.do("papyrus"))
            self.assertIn("尼罗河", story)
            self.assertIn("白鸦峡湾", story)
        self.assertEqual(*outcomes)

    def test_other_stories_can_stand_alone(self):
        for site, events, key, title in (
            ("north", ["snow B", "well C"], "N1", "白鸦峡湾"),
            ("andes", ["stairs B", "water1 A", "water2 A", "harvest A"], "U1", "倒雨谷"),
            (None, ["wake B", "eye A", "reef B", "loom C"], "M1", "伊塔卡"),
        ):
            self.save.unlink(missing_ok=True)
            self.do("new --scenario shop --seed solo")
            if site is None:
                for step in ("buy G1", "open G1", "keep G1", "dispatch", "advance", "resolve tide --choice B"):
                    self.do(step)
            else:
                self.do("dispatch " + site)
            self.do("advance --days 28")
            for event in events:
                self.tell(*event.split())
            self.assertIn("幻想标本", render(self.do("card " + key)))
            text = render(self.do("papyrus"))
            self.assertIn(title, text)
            self.assertNotIn("尼罗河", text)
