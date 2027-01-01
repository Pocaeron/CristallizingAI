from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase

from cristallizing import trade
from cristallizing.__main__ import parser, render, run
from cristallizing.shop import FACES, GLIMPSES, ORDINARY_COUNT, glimpse


class CopyTest(TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.save = Path(tmp.name) / "copy.save.json"
        self.cli = parser()

    def do(self, cmd):
        return run(self.cli.parse_args(["--save", str(self.save), *cmd.split()]))

    def test_shop_name_shows_on_every_page(self):
        self.do("new --seed demo --name 余温矿石铺")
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
        self.do("new --seed demo")
        self.assertIn("奇珍事务所", render(self.do("status")))
        self.assertIn("奇珍事务所", render(self.do("papyrus")))

    def test_opened_stone_reads_the_same_on_its_card(self):
        self.do("new --seed demo")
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
        self.do("new --seed demo")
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
        self.do("new --seed demo")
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

    def test_orders_carry_a_reason_and_keep_it(self):
        self.do("new --seed demo")
        board = self.do("board")
        reasons = {code: o["why"] for code, o in board["offers"].items()}
        self.assertTrue(all(why in trade.REASONS for why in reasons.values()))
        self.assertIn(reasons["W1A"], render(board))
        self.do("accept W1A")
        self.assertEqual(self.do("board")["offers"]["W1A"]["why"], reasons["W1A"])

    def test_closing_scene_depends_on_what_was_kept(self):
        self.do("new --seed 7")
        self.do("buy G1")
        self.do("open G1")
        self.do("keep G1")
        self.do("show G1")
        for _ in range(4):
            last = self.do("batch --days 7")
        self.assertEqual(last["phase"], "end")
        text = render(last)
        self.assertIn("展柜里的「", text)
        self.assertIn("papyrus", text)
        self.save.unlink()
        self.do("new --seed 8")
        for _ in range(4):
            last = self.do("batch --days 7")
        self.assertIn("抽屉是空的", render(last))
