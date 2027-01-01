"""柜台和工坊。固定种子覆盖客人反悔、失手、重放和季末边界。"""

from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase

from cristallizing.__main__ import parser, render, run
from cristallizing.shop import act, new_game, view
from cristallizing.themes import TITLES, heading


class CounterTest(TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.save = Path(tmp.name) / "game.json"
        self.cli = parser()

    def do(self, command):
        data = run(self.cli.parse_args([*command.split(), "--save", str(self.save)]))
        self.assertTrue(render(data))
        return data

    def reject(self, *commands):
        before = self.save.read_bytes()
        for command in commands:
            with self.subTest(command=command), self.assertRaises(ValueError):
                self.do(command)
            self.assertEqual(before, self.save.read_bytes())

    def opened(self, seed="demo"):
        self.do("new --scenario shop --seed " + seed)
        self.do("buy G1")
        self.reject("workshop G1", "cut G1 --style wand", "list G1 --price 450")
        return self.do("open G1")

    def test_paid_order_once_and_repeat_receipt(self):
        start = self.opened()
        before = self.save.read_bytes()
        self.assertEqual(self.do("board")["offers"]["W1A"]["matches"]["G1"], 400)
        self.assertEqual(self.save.read_bytes(), before)
        self.do("accept W1A")
        self.reject("accept W1B", "accept W2A")
        after = self.do("deliver G1 --request-id deal")
        self.assertEqual(after["cash"], start["cash"] + 400)
        self.assertEqual(after["stock"], [])
        self.assertEqual(after, self.do("deliver G1 --request-id deal"))
        self.reject("deliver G1", "sell G1", "accept W1B")
        self.assertEqual(self.do("journal")["turnover"], 400)
        self.assertEqual(self.do("journal")["next_percent"], 85)

    def test_breakup_no_sale_or_fine(self):
        self.opened("1")
        self.do("accept W1B")
        self.reject("deliver G1")
        state = self.do("cut G1 --style wand")
        self.assertEqual(state["stock"][0]["offer"], 156)
        result = self.do("deliver G1")
        self.assertEqual(result["stock"], state["stock"])
        self.assertEqual(result["cash"], state["cash"])
        self.assertIn("买家反悔", render(self.do("journal full")))
        self.reject("deliver G1", "accept W1A", "cut G1 --style polish")
        self.do("advance --days 4")
        self.assertEqual(self.do("status")["cash"], state["cash"] - 240)
        self.do("sell G1")
        self.assertIn("权杖", render(self.do("card G1")))

    def test_same_stone_same_cut_varies_by_specimen(self):
        self.opened()
        options = self.do("workshop G1")
        self.assertEqual(options["base"], 220)
        self.assertEqual(set(options["cuts"]), {"polish", "ball", "wand"})
        self.do("accept W1B")
        c = "cut G1 --style wand --request-id workshop"
        state = self.do(c)
        self.assertEqual(self.do(c), state)
        self.assertEqual(state["stock"][0]["offer"], 261)
        self.reject("cut G1 --style polish --request-id workshop", "cut G1 --style ball")
        self.assertEqual(self.do("deliver G1")["cash"], state["cash"] + 726)

    def test_breakage_and_late_fee_once(self):
        self.opened("7")
        self.do("accept W1B")
        state = self.do("cut G1 --style wand")
        self.assertTrue(state["stock"][0]["finish"]["broken"])
        self.reject("deliver G1")
        self.assertEqual(self.do("batch --days 12")["day"], 7)
        self.reject("batch --days 3")
        previous = self.do("status")
        self.assertEqual(self.do("work")["cash"], previous["cash"] + 120 - 240 - 80)
        self.assertIn("W2A", self.do("board")["offers"])
        self.do("advance --days 7")
        self.assertEqual(sum(n == -80 for _, n, _ in self.do("ledger")["ledger"]), 1)

    def test_case_sale_and_reprice(self):
        self.opened()
        self.do("keep G1")
        self.do("show G1")
        self.reject("release G1 --unlock", "list G1 --price 1", "sell G1", "show G1")
        self.do("buy G2")
        self.do("open G2")
        self.do("hire Vivian")
        self.do("list G2 --price 9000")
        self.reject("list G2 --price 0", "sell G2", "keep G2", "cut G2 --style wand")
        self.assertIn("3 人问过", render(self.do("work")))
        self.do("unlist G2")
        self.do("list G2 --price 8000")
        before = self.do("list G2 --price 25")
        after = self.do("batch --days 7")
        self.assertEqual(after["cash"], before["cash"] + 120 + 25)
        self.assertEqual(after["day"], before["day"] + 1)
        self.assertTrue(after["stock"][0]["display"])
        self.assertEqual(self.do("journal")["sales"], 1)
        self.do("hide G1")
        self.do("release G1 --unlock")

    def test_staff_and_budget(self):
        self.do("new --scenario shop --seed demo")
        self.reject("batch --budget 180", "hire Finn", "work --season", "work --price 180")
        self.assertEqual(self.do("hire Iris --season")["cash"], 2730)
        self.reject("hire Iris", "scout G1", "batch --budget -1")
        state = self.do("batch --days 5 --budget 180")
        self.assertEqual((state["cash"], state["day"]), (2730, 1))
        state = self.do("batch --days 5 --budget 240")
        self.assertEqual((state["cash"], state["day"]), (2490, 2))
        self.assertEqual([(s["id"], s["state"]) for s in state["stock"]], [("G2", "raw")])
        self.reject("inspect G2")
        self.do("dispatch")
        self.assertEqual(self.do("batch --days 7")["pending"], "tide")
        self.reject("hire Vivian", "batch", "accept W1A")
        self.do("resolve tide --choice A")
        self.assertEqual(self.do("batch --days 7")["day"], 5)
        self.assertEqual(self.do("batch --days 28")["day"], 8)
        self.reject("hire Vivian --season")
        self.assertEqual(len(self.do("status")["scouts"]), 3)

    def test_single_appraisal_and_expiry(self):
        self.do("new --scenario shop --seed demo")
        self.assertEqual(self.do("scout G1")["cash"], 2960)
        self.reject("scout G1")
        self.do("buy G1")
        self.reject("inspect G1")
        self.do("hire Iris")
        self.assertEqual(self.do("advance --days 15")["day"], 9)
        self.assertEqual(self.do("status")["scouts"], {})

    def test_final_night(self):
        self.opened()
        self.do("advance --days 25")
        self.do("list G1 --price 99999")
        self.do("accept W4A")
        state = self.do("work")
        self.assertEqual(state["phase"], "closing")
        self.assertNotIn("ask", state["stock"][0])
        self.reject("batch", "list G1 --price 55", "hire Vivian", "cut G1 --style ball")
        self.do("sell G1")
        self.do("close")
        self.assertIn("逾期", render(self.do("journal full")))

    def test_themes_only_inside_stories(self):
        for site, key in ((None, "M1"), ("north", "N1"), ("andes", "U1"),
                          ("shanhai", "H1"), ("egypt", "E1")):
            g = new_game("station", "shop")
            if not site:
                for cmd in ("buy", "open", "keep"):
                    act(g, cmd, "G1")
            act(g, "dispatch", site)
            act(g, "advance", days=12 if site else 3)
            if not site:
                act(g, "resolve", "tide", choice="B")
                act(g, "advance")
            self.assertEqual(view(g)["heading"], heading(key))
        self.do("new --scenario shop --seed station")
        self.do("dispatch north")
        self.assertIn(heading("N1"), render(self.do("batch --days 7")))
        self.do("resolve snow --choice B")
        self.do("resolve well --choice C")
        for key in TITLES:
            self.assertEqual(heading(key) in render(self.do("papyrus")), key == "N1")
            self.assertNotIn(heading(key), render(self.do("journal")))
        self.do("release N1 --unlock")
        self.reject("cut N1 --style ball")

    def test_no_side_effects_on_letter(self):
        self.do("new --scenario letter")
        self.do("resolve E18 --choice A")
        self.reject("batch", "board", "hire Iris", "accept W3B", "scout G7")

    def test_work_batch_same_money_and_calendar(self):
        a, b = [new_game("jobs", "shop") for _ in range(2)]
        for _ in range(4):
            act(a, "batch", days=7)
        for _ in range(28):
            act(b, "work")
        self.assertEqual(a["cash"], 5400)
        self.assertEqual(a["ledger"], b["ledger"])
        self.assertEqual(a["phase"], b["phase"])
