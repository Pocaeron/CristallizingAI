"""经营手记只从已知信息生成，不推进游戏。"""

from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase

from cristallizing.__main__ import parser, render, run
from cristallizing.themes import TITLES
from cristallizing.shop import FACES


class JournalTest(TestCase):
    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.save = Path(folder.name) / "autumn.json"
        self.cli = parser()

    def do(self, cmd):
        return run(self.cli.parse_args([*cmd.split(), "--save", str(self.save)]))

    def test_opening_pending_read_and_resume(self):
        self.do("new --scenario shop --seed paper")
        p = self.do("journal")
        self.assertEqual((p["opening"], p["income"], p["expense"], p["available"]), (3000, 0, 0, 2760))
        self.assertNotIn("ledger", p)
        self.do("dispatch")
        state = self.do("advance --days 7")
        files = {f: f.read_bytes() for f in self.save.parent.iterdir()}
        for cmd in ("journal", "journal full --json"):
            p = self.do(cmd)
            self.assertEqual((p["pending"], p["return_day"], p["change"]), ("tide", 4, -1100))
            self.assertNotIn("themes", p)
            for title in TITLES.values():
                self.assertNotIn(title, render(p))
        with self.assertRaises(ValueError):
            self.do("journal G1")
        self.assertEqual(files, {f: f.read_bytes() for f in self.save.parent.iterdir()})
        self.assertEqual(state, self.do("status"))
        self.do("resolve tide --choice A")

    def test_sealed_sale_week_and_ledger(self):
        self.do("new --scenario shop --seed paper")
        self.do("buy G1")
        self.assertEqual(self.do("journal")["stock"]["raw"], 1)
        self.do("sell G1")
        p = self.do("journal full")
        for name, _, _ in FACES:
            self.assertNotIn(name, str(p))
        self.assertEqual(p["last_sale"]["name"], "原封")
        self.assertEqual((p["next_percent"], p["turnover"]), (85, 110))
        self.do("work")
        self.do("advance --days 5")
        p = self.do("journal full")
        self.assertEqual((p["next_percent"], p["rent_day"], p["wages"]), (100, 14, 120))
        self.assertEqual(p["income"] - p["expense"], p["change"])
        self.assertEqual(p["cash"], sum(n for d, n, label in p["ledger"]))
        self.assertIn(str(p["cash"]), render(p).splitlines()[-1])

    def test_collection_closing_and_end(self):
        self.do("new --scenario shop --seed paper")
        self.do("buy G1")
        state = self.do("open G1")
        self.do("keep G1")
        self.do("buy G2")
        self.do("advance --days 28")
        p = self.do("journal")
        self.assertEqual(p["collection"], {"G1": state["stock"][0]["name"]})
        self.assertEqual((p["phase"], p["income"], p["next_percent"]), ("closing", 0, 100))
        self.assertNotIn("rent_day", p)
        self.do("sell G2")
        self.do("close")
        p = self.do("journal full")
        self.assertEqual((p["phase"], p["turnover"]), ("end", 110))
        self.assertNotIn("next_percent", p)
        self.assertIn("G1", render(p))
        self.assertEqual(sum(n for _, n, r in p["ledger"] if r == "周租"), -960)

    def test_letter_and_epilogue(self):
        self.do("new --scenario letter --seed paper")
        self.assertEqual(len(self.do("journal")["due"]), 2)
        self.do("resolve E18 --choice B --sell B17.left")
        self.do("advance")
        p = self.do("journal")
        self.assertEqual((p["B17"], p["turnover"], p["due"]), (["right"], 800, [[21, 1200, "尾款"]]))
        self.do("advance --days 3")
        self.do("epilogue")
        p = self.do("journal full")
        self.assertEqual((p["season"], p["change"], p["cash"]), ("次年春", 500, 5600))
        self.assertNotIn("due", p)
        self.assertNotIn("租", render(p))
