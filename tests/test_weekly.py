"""按公开命令测试连续操作、待回信和当周电报。"""
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase

from cristallizing.__main__ import parser, render, run
from cristallizing import expeditions, shop


class WeeklyTest(TestCase):
    def setUp(self):
        d = TemporaryDirectory()
        self.addCleanup(d.cleanup)
        self.path = Path(d.name, "s")
        self.cli = parser()

    def do(self, cmd):
        return run(self.cli.parse_args(["--save", str(self.path), *cmd.split()]))

    def test_wait_after_each_week_no_carryover_or_skip(self):
        self.assertNotIn("〔等回信〕", render(self.do("new --seed 17")))
        self.do("knock --text 早安")
        for week, cmd in enumerate(["advance", "batch", "advance", "batch"], 1):
            data = self.do(cmd + " --days 28")
            self.assertIn(f"第 {week} 周", data["waiting"])
            self.assertEqual(data["day"], min(28, 7 * week + 1))
            self.assertEqual(data["phase"], "closing" if week == 4 else "shop")
            self.assertIn("〔等回信〕", render(data))
            self.assertNotIn("heading", data)
            self.assertEqual(self.do("board")["commands"], [])
            snapshot = self.path.read_bytes()
            for action in ("work", "next", "close", "dispatch mist", "batch --days 28",
                           "advance --days 28", "unseal mist", "assay G4", "lead Hazel"):
                with self.assertRaisesRegex(ValueError, "等回信"):
                    self.do(action)
            if week > 1:
                self.do("knock --text 继续 --request-id note1")
                self.assertTrue(self.do("status")["waiting"])
            self.do("journal")
            self.do("minerals")
            self.assertEqual(self.path.read_bytes(), snapshot)
            self.do(f"knock --text 继续 --request-id note{week}")
            self.assertFalse(self.do("status")["waiting"])
        self.assertIn("冬", self.do("next")["season"])

    def test_call_on_week_boundary_is_not_lost(self):
        self.do("new")
        self.do("advance --days 5")
        self.do("dispatch mist")
        data = self.do("batch --days 7")
        self.assertTrue(data["waiting"])
        self.assertEqual(data["pending"], "survey")
        self.assertNotIn("resolve survey", render(data))
        with self.assertRaisesRegex(ValueError, "等回信"):
            self.do("resolve survey --choice A")
        self.do("knock --text 好")
        self.assertIn("resolve survey", render(self.do("status")))
        self.do("resolve survey --choice A")
        self.assertEqual(self.do("advance")["day"], 9)

    def test_solo_and_legacy(self):
        for cmd in ["new --scenario letter --solo", "new --scenario shop --solo"]:
            with self.assertRaises(ValueError):
                self.do(cmd)
        self.do("new --solo")
        self.assertEqual(self.do("advance --days 28")["phase"], "closing")
        self.assertNotIn("waiting", self.do("next"))
        with self.assertRaises(ValueError):
            self.do("work --solo")

    def test_each_region_uses_its_own_first_return(self):
        g = shop.new_game("17", "long")
        g["campaign"]["records"] = {"mist": {"first": "第1年秋 4"},
                                     "pine": {"first_day": 12}}
        for day, m, n in [(31, False, False), (32, True, False), (39, True, False), (40, True, True)]:
            g["day"] = day
            self.assertEqual(expeditions.seasoned(g, "mist"), m)
            self.assertEqual(expeditions.seasoned(g, "north"), n)
