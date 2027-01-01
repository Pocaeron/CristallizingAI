from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase

from cristallizing.__main__ import parser, render, run
from cristallizing.shop import DEED, SPRING_RENT, redeem_cost, redeem_quote


class KeepsTest(TestCase):
    """寄语、赎回、春租与房契。"""

    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.save = Path(tmp.name) / "keeps.save.json"
        self.cli = parser()

    def do(self, *words):
        argv = [w for part in words for w in (part.split() if part is words[0] else [part])]
        return run(self.cli.parse_args(["--save", str(self.save), *argv]))

    def reject(self, *words):
        before = self.save.read_bytes()
        with self.assertRaises(ValueError) as caught:
            self.do(*words)
        self.assertEqual(before, self.save.read_bytes())
        return str(caught.exception)

    def opened(self):
        self.do("new --scenario shop --seed demo")
        self.do("buy G1")
        self.do("open G1")

    def test_inscribe_once_on_a_kept_stone(self):
        self.opened()
        self.assertIn("先 keep", self.reject("inscribe G1 --text", "还没锁"))
        self.do("keep G1")
        self.assertIn("inscribe G1", self.do("actions")["actions"])
        for bad in ("", " 前有空格", "字" * 41, "带「引号」"):
            with self.subTest(bad=bad):
                self.reject("inscribe G1 --text", bad)
        self.reject("inscribe G1")
        day = self.do("status")["day"]
        state = self.do("inscribe G1 --text", "右半边先别卖。")
        self.assertEqual((state["day"], state["stock"][0]["words"]), (day, "右半边先别卖。"))
        self.assertIn("寄语 · 「右半边先别卖。」", self.do("card G1")["card"])
        self.assertIn("有寄语", render(self.do("status")))
        self.assertIn("右半边先别卖。", render(self.do("journal")))
        self.assertIn("右半边先别卖。", render(self.do("papyrus")))
        self.assertIn("改不了", self.reject("inscribe G1 --text", "重写"))
        self.assertNotIn("inscribe G1", self.do("actions")["actions"])
        self.reject("work --text", "不相干")

    def test_words_leave_with_the_stone(self):
        self.opened()
        self.do("keep G1")
        self.do("inscribe G1 --text", "给推门进来的第一个人。")
        self.do("release G1 --unlock")
        self.assertIn("也跟着走了", render(self.do("sell G1")))
        self.assertIn("给推门进来的第一个人。", self.do("card G1")["card"])
        self.assertIn("客人手里", render(self.do("papyrus")))

    def test_redeem_costs_double_and_works_once(self):
        self.opened()
        before = self.do("status")["cash"]
        sold = self.do("sell G1")
        price = sold["cash"] - before
        self.assertIn("redeem G1", sold["actions"])
        day = sold["day"]
        back = self.do("redeem G1")
        self.assertEqual((back["cash"], back["day"]), (before - max(200, price * 2) + price, day))
        self.assertEqual(back["stock"][0]["state"], "kept")
        self.assertIn("行商", render(back))
        self.assertEqual(self.do("journal")["last_sale"]["name"], back["stock"][0]["name"])
        self.do("release G1 --unlock")
        again = self.do("sell G1")
        self.assertNotIn("redeem G1", again["actions"])
        self.assertIn("赎回过一次", self.reject("redeem G1"))

    def test_arlo_jade_floor_is_quoted_before_and_after_redemption(self):
        self.do("new --seed 97")
        self.do("buy G1")
        self.do("open G1")
        self.do("list G1 --price 49")
        sale = self.do("work")
        self.assertIn("Arlo 带走了 G1，付了 49 点。", sale["notes"])
        before = self.save.read_bytes()
        card = render(self.do("card G1"))
        quote = self.do("ledger G1")
        self.assertEqual(quote["redeem_cost"], 200)
        self.assertEqual(before, self.save.read_bytes())
        self.assertIn("青玉", card)
        result = self.do("redeem G1")
        self.assertEqual(result["cash"], sale["cash"] - 200)
        for text in (render(quote), render(result)):
            self.assertIn("原成交价 49 点，翻倍后为 98 点，按最低赎回价 200 点计", text)
            self.assertNotIn("是当初的两倍", text)
        self.assertEqual(card, render(self.do("card G1")))
        self.reject("ledger G1")
        self.assertIn("最低 200 点", render(self.do("guide")))

    def test_redemption_boundary_and_old_ledger(self):
        for price, cost in [(49, 200), (99, 200), (100, 200), (101, 202)]:
            g = {"stones": {"G1": {}}, "ledger": [[1, 17, "成交 G1"], [2, price, "成交 G1"], [3, 99, "成交 G10"]]}
            self.assertEqual(redeem_cost(g, "G1"), cost)
            quote = redeem_quote(g, "G1")
            self.assertIn(f"原成交价 {price} 点", quote)
            self.assertIn(f"{cost} 点", quote)
            self.assertEqual("最低赎回价" in quote, price < 100)

    def test_redeem_from_a_named_buyer_and_not_sealed_sales(self):
        self.do("new --scenario shop --seed demo")
        name = self.do("board")["offers"]["W1A"]["name"]
        self.do("accept W1A")
        self.do("buy G1")
        self.do("open G1")
        paid = self.do("deliver G1")
        if paid["stock"]:
            self.skipTest("买家反悔")
        back = self.do("redeem G1")
        self.assertIn(name + " 想了很久", render(back))
        self.do("buy G2")
        self.do("sell G2")
        self.assertIn("原封卖掉的找不回来", self.reject("redeem G2"))
        self.reject("redeem ZZ")

    def test_spring_rent_then_deed(self):
        self.do("new --scenario shop --seed 8")
        self.assertIn("renew", self.do("status")["actions"])
        self.assertNotIn("deed", self.do("status")["actions"])
        self.assertIn("店里不够", self.reject("deed"))
        signed = self.do("renew")
        self.assertEqual(signed["cash"], 3000 - SPRING_RENT)
        self.assertEqual(signed["lease"], {"state": "renew", "renew": SPRING_RENT, "deed": DEED - SPRING_RENT})
        self.assertIn("已经定了", self.reject("renew"))
        for _ in range(4):
            last = self.do("batch --days 7")
        self.assertEqual(last["phase"], "end")
        self.assertIn("春租已经付过", render(last))
        self.assertIn("开春见", render(self.do("papyrus")))
        self.assertIn("春租 · 已签", render(self.do("journal")))

    def test_deed_changes_the_ending(self):
        import json
        self.do("new --scenario shop --seed 8 --name 余温 --plain")
        g = json.loads(self.save.read_text(encoding="utf-8"))
        g["cash"] += DEED
        g["ledger"].append([1, DEED, "测试拨款"])
        self.save.write_text(json.dumps(g, ensure_ascii=False), encoding="utf-8")
        bought = self.do("deed")
        self.assertEqual(bought["cash"], 3000)
        self.assertIn("「余温」", render(bought))
        self.assertNotIn("renew", bought["actions"])
        self.assertIn("已经在你手里", self.reject("deed"))
        for _ in range(4):
            last = self.do("batch --days 7")
        self.assertEqual(last["phase"], "end")
        self.assertIn("没有人来收租", render(last))
        self.assertIn("自家的", render(self.do("papyrus")))

    def test_last_night_asks_about_spring_only_when_affordable(self):
        self.do("new --scenario shop --seed 8")
        self.do("dispatch north")
        for _ in range(4):
            last = self.do("batch --days 7")
            while last["pending"]:
                last = self.do("resolve " + last["pending"] + " --choice A")
        while last["phase"] == "shop":
            last = self.do("batch --days 7")
        if last["cash"] < SPRING_RENT and not any(s["state"] in ("raw", "open") for s in last["stock"]):
            self.assertEqual(last["phase"], "end")
        else:
            self.assertEqual(last["phase"], "closing")
