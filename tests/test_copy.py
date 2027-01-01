from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase

from cristallizing import trade
from cristallizing.__main__ import parser, render, run
from cristallizing.shop import new_game, FACES, GLIMPSES, ORDINARY_COUNT, glimpse


class CopyTest(TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.save = Path(tmp.name) / "copy.save.json"
        self.cli = parser()

    def do(self, cmd):
        return run(self.cli.parse_args(["--save", str(self.save), *cmd.split()]))

    def test_shop_name_shows_on_every_page(self):
        self.do("new --scenario shop --seed demo --name 余温矿石铺")
        self.do("buy G1")
        self.do("open G1")
        for page in ("status", "journal", "papyrus", "card G1"):
            with self.subTest(page=page):
                self.assertIn("余温矿石铺", render(self.do(page)))
        with self.assertRaises(ValueError):
            self.do("work --name 改名")

    def test_default_name_and_bad_names(self):
        for bad in ("x" * 21, " 前有空格"):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                run(self.cli.parse_args(["--save", str(self.save), "new", "--name", bad]))
        self.assertFalse(self.save.exists())
        self.do("new --scenario shop --seed demo")
        self.assertIn("奇珍事务所", render(self.do("status")))
        self.assertIn("奇珍事务所", render(self.do("papyrus")))

    def test_opened_stone_reads_the_same_on_its_card(self):
        self.do("new --scenario shop --seed demo")
        self.do("buy G1")
        opened = render(self.do("open G1"))
        detail = self.do("card G1")["card"].splitlines()[-1]
        self.assertIn(detail, opened)
        self.assertEqual(detail, self.do("card G1")["card"].splitlines()[-1])

    def test_same_face_can_look_different(self):
        game = {"seed": "demo"}
        for grade in range(ORDINARY_COUNT):
            stone = {"grade": grade}
            seen = {glimpse(game, f"G{n}", stone)[1] for n in range(60)}
            with self.subTest(face=FACES[grade][0]):
                self.assertEqual(seen, {FACES[grade][1], *GLIMPSES[grade]})
        relic = {"grade": ORDINARY_COUNT}
        self.assertEqual(glimpse(game, "M1", relic), FACES[ORDINARY_COUNT][:2])

    def test_card_errors_say_why(self):
        self.do("new --scenario shop --seed demo")
        self.do("buy G1")
        for key, word in (("G1", "open"), ("ZZ", "没有这件")):
            with self.subTest(key=key), self.assertRaises(ValueError) as caught:
                self.do("card " + key)
            self.assertIn(word, str(caught.exception))
        self.do("sell G1")
        with self.assertRaises(ValueError) as caught:
            self.do("card G1")
        self.assertIn("原封卖出", str(caught.exception))

    def test_status_rows_use_chinese_states(self):
        self.do("new --scenario shop --seed demo")
        self.do("buy G1")
        self.assertIn("原石", render(self.do("status")))
        self.do("open G1")
        self.assertIn("已开", render(self.do("status")))
        self.assertEqual(self.do("keep G1")["stock"][0]["state"], "kept")
        self.assertIn("私藏", render(self.do("status")))

    def test_iris_talks_about_the_rim_she_saw(self):
        for hint in (True, False):
            lines = {trade.iris_says(f"炭黑 · {rim} · 空响", hint) for rim in ("锯齿边", "薄皮", "石英细脉")}
            self.assertEqual(len(lines), 3)
            self.assertTrue(all(line.endswith("值得一开。" if hint else "我会压低出价。") for line in lines))
        self.assertEqual(trade.iris_says("海雾未干 · 手写提货单", True), trade.IRIS[True]["锯齿边"])

    def test_orders_carry_the_patrons_own_reason(self):
        self.do("new --scenario shop --seed demo")
        board = self.do("board")
        for code, o in board["offers"].items():
            with self.subTest(code=code):
                self.assertEqual(o["why"], trade.PEOPLE[o["name"]]["why"][0])
                self.assertIn(o["why"], render(board))
        first = board["offers"]["W1A"]
        self.do("accept W1A")
        self.assertEqual(self.do("board")["offers"]["W1A"]["why"], first["why"])

    def test_every_patron_has_a_full_thread(self):
        self.assertEqual(set(trade.PEOPLE), set(trade.PATRONS))
        lines = [line for p in trade.PEOPLE.values() for line in p["why"] + p["visits"]]
        self.assertEqual(len(lines), len(set(lines)))
        for person in trade.PEOPLE.values():
            self.assertEqual((len(person["why"]), len(person["visits"])), (4, 4))

    def test_returning_patrons_use_actual_sales_and_keep_signed_terms(self):
        for name in trade.PATRONS:
            g = new_game("0", "long")
            reasons = []
            for n in range(12):
                why = trade.visit_reason(g, name, n)
                reasons.append(why)
                if n >= 4:
                    self.assertIn(f"青玉（G{n}）", why)
                    self.assertNotIn(why, trade.PEOPLE[name]["why"])
                key = f"G{n + 1}"
                g["stones"][key] = {"state": "open", "mineral": {"name": "青玉"}}
                trade.record_sale(g, key, 49, name)
            self.assertEqual(len(set(reasons)), len(reasons))
            self.assertTrue(all(g["notes"].count(line) == 1 for line in trade.PEOPLE[name]["visits"]))
            if name == "Arlo":
                self.assertEqual(reasons.count("想凑一对书挡"), 1)
                order = trade.offers(g)["W1A"]
                self.assertEqual(order["name"], name)
                self.assertEqual(order, trade.offers(g)["W1A"])
                self.assertIn("G12", order["why"])
                g["stones"]["G12"]["state"] = "kept"
                self.assertIn("G11", trade.offers(g)["W1A"]["why"])
                trade.act(g, "accept", "W1A", FACES, {})
                signed = trade.offers(g)["W1A"].copy()
                trade.record_sale(g, "G12", 100, name)
                self.assertEqual(trade.offers(g)["W1A"], signed)

    def test_redeemed_first_purchase_is_not_on_the_shelf(self):
        g = new_game("0", "long")
        g["stones"] = {"G1": {"state": "open"}, "G2": {"state": "open"}}
        trade.record_sale(g, "G1", 49, "Arlo")
        g["stones"]["G1"]["state"] = "kept"
        self.assertNotIn("一块石头和一把椅子", trade.offers(g)["W1A"]["why"])
        trade.record_sale(g, "G2", 90, "Arlo")
        self.assertNotIn("最上层", g["notes"][-1])

    def test_regular_says_each_line_once(self):
        self.do("new --scenario shop --seed demo")
        name = self.do("board")["offers"]["W1A"]["name"]
        self.do("accept W1A")
        self.do("buy G1")
        self.do("open G1")
        sold = render(self.do("deliver G1"))
        self.assertIn(trade.PEOPLE[name]["visits"][0], sold)
        game = {"day": 1, "cash": 0, "ledger": [], "notes": [], "patrons": {name: 4},
                "stones": {"G9": {"state": "open", "grade": 1}}}
        trade.record_sale(game, "G9", 100, name)
        self.assertEqual(len(game["notes"]), 1)

    def test_closing_scene_depends_on_what_was_kept(self):
        self.do("new --scenario shop --seed 7")
        self.do("buy G1")
        self.do("open G1")
        self.do("keep G1")
        self.do("show G1")
        for _ in range(4):
            last = self.do("batch --days 7")
        if last["phase"] == "closing":
            last = self.do("close")
        text = render(last)
        self.assertIn("展柜里的「", text)
        self.assertIn("春天的租约还没签", text)
        self.assertIn("papyrus", text)
        self.save.unlink()
        self.do("new --scenario shop --seed 8")
        for _ in range(4):
            last = self.do("batch --days 7")
        self.assertEqual((last["phase"], last["cash"]), ("closing", 5400))
        self.assertIn("房东问明年春天还开不开", render(last))
        self.assertEqual(last["actions"], ["close", "renew"])
        self.assertIn("抽屉是空的", render(self.do("close")))
