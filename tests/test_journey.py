"""十日游记：按公开命令走完十天，查行囊、过河、结核、等回信和隔天开门。"""
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase, mock

from cristallizing import cantos, field, journey
from cristallizing.__main__ import load, parser, render, run


class JourneyTest(TestCase):
    def setUp(self):
        d = TemporaryDirectory()
        self.addCleanup(d.cleanup)
        self.path = Path(d.name, "s")
        self.cli = parser()

    def do(self, cmd, *extra):
        return run(self.cli.parse_args(["--save", str(self.path), *cmd.split(), *extra]))

    def walk(self, days, choice="A"):
        for d in cantos.DAYS[:days]:
            self.do(f"resolve {d['code']} --choice {choice}")

    def test_copy_is_complete(self):
        self.assertEqual(len(cantos.DAYS), 10)
        self.assertEqual(sum(w for w, _, _ in cantos.INSIDES), 100)
        codes = [d["code"] for d in cantos.DAYS]
        self.assertEqual(len(set(codes)), 10)
        for d in cantos.DAYS:
            self.assertEqual(set(d["choices"]), set("ABC"))
            self.assertTrue(d["scene"] and d["meet"] and d["gist"] and d["leave"])
            self.assertEqual(bool(d["offer"]), bool(d["found"]))
        offers = [d["offer"] for d in cantos.DAYS if d["offer"]]
        self.assertEqual(sorted(offers), sorted(cantos.ITEMS))
        self.assertEqual([d.get("sky", False) for d in cantos.DAYS], [False] * 7 + [True] * 3)

    def test_ten_days_with_replies(self):
        first = self.do("new --scenario journey --seed 17 --name 余温")
        self.assertIn("地窖里多了一扇门", render(first))
        self.assertNotIn("〔等回信〕", render(first))
        for n, d in enumerate(cantos.DAYS, 1):
            self.do(f"inscribe {d['code']}", "--text", f"第{n}句")
            data = self.do(f"resolve {d['code']} --choice B")
            if n == 10:
                break
            self.assertEqual(data["waiting"], f"第{cantos.NUMERALS[n - 1]}日走完了。")
            self.assertEqual(data["day"], n)
            self.assertIn("〔等回信〕", render(data))
            snapshot = self.path.read_bytes()
            nxt = cantos.DAYS[n]["code"]
            for blocked in (f"resolve {nxt} --choice A", "keep J2", "release J1", "open J1"):
                with self.assertRaisesRegex(ValueError, "等回信"):
                    self.do(blocked)
            with self.assertRaisesRegex(ValueError, "等回信"):
                self.do(f"inscribe {nxt}", "--text", "抢跑")
            self.assertEqual(self.path.read_bytes(), snapshot)
            self.do("papyrus")
            self.do("map")
            page = self.do("knock", "--text", f"回信{n}")
            self.assertEqual(page["day"], n + 1)
            self.assertIn(cantos.DAYS[n]["scene"][0], render(page))
            self.assertNotIn("waiting", page)
        self.assertEqual(data["phase"], "end")
        self.assertIn("已走完", render(data))
        text = "\n".join(self.do("papyrus")["papyrus"])
        for n in range(1, 11):
            self.assertIn(f"「第{n}句」", text)
        self.assertIn("空着手", text)
        self.assertIn(cantos.ENDINGS["none"], text)
        self.assertIn("「回信9」", text)
        with self.assertRaisesRegex(ValueError, "已经走完"):
            self.do("resolve roof --choice A")
        load(self.path)

    def test_sky_days_quote_the_latest_note(self):
        self.do("new --scenario journey --seed 3 --solo")
        self.walk(7)
        self.assertIn(cantos.POCKET_EMPTY, self.do("status")["notes"])
        self.do("knock", "--text", "慢点也到")
        page = render(self.do("status"))
        self.assertIn("门外的人写的：「慢点也到」", page)

    def test_satchel_holds_three_and_left_things_stay_left(self):
        self.do("new --scenario journey --seed 5 --solo")
        for key, d in zip(("J1", "J2", "J3"), cantos.DAYS):
            self.do("keep " + key)
            self.do(f"resolve {d['code']} --choice A")
        with self.assertRaisesRegex(ValueError, "行囊满了"):
            self.do("keep J4")
        self.assertNotIn("keep J4", self.do("status")["actions"])
        self.do("release J2")
        self.do("keep J4")
        with self.assertRaisesRegex(ValueError, "行囊里没有"):
            self.do("release J2")
        with self.assertRaisesRegex(ValueError, "眼前这一件"):
            self.do("keep J2")
        self.do("release J4")
        with self.assertRaisesRegex(ValueError, "眼前这一件"):
            self.do("keep J4")
        with self.assertRaisesRegex(ValueError, "眼前这一件"):
            self.do("keep J9")
        self.assertEqual([k for k, _ in self.do("status")["satchel"]], ["J1", "J3"])

    def test_river_asks_one_thing_back_unless_empty_handed(self):
        self.do("new --scenario journey --seed 8 --solo")
        self.do("keep J1")
        self.walk(6)
        page = self.do("status")
        self.assertNotIn("resolve river --choice A", page["actions"])
        self.assertIn(cantos.DAYS[6]["need"], page["notes"])
        with self.assertRaisesRegex(ValueError, "河边的规矩"):
            self.do("resolve river --choice A")
        data = self.do("release J1")
        self.assertIn("放进水里", "".join(data["notes"]))
        self.do("resolve river --choice A")
        for d in cantos.DAYS[7:]:
            self.do(f"resolve {d['code']} --choice A")
        self.assertIn("那枚结核留在了第七日的还石河，没有敲开。", self.do("papyrus")["papyrus"])

    def test_empty_hands_cross_and_may_take_the_lodestone(self):
        self.do("new --scenario journey --seed 8 --solo")
        self.walk(6)
        self.do("keep J7")
        self.do("resolve river --choice C")
        self.assertEqual([k for k, _ in self.do("status")["satchel"]], ["J7"])

    def test_nodule_is_fixed_by_seed_and_opens_once(self):
        kinds = set()
        for seed in range(60):
            path = self.path.with_name(f"n{seed}")
            args = ["--save", str(path)]
            run(self.cli.parse_args([*args, "new", "--scenario", "journey", "--seed", str(seed), "--solo"]))
            run(self.cli.parse_args([*args, "keep", "J1"]))
            data = run(self.cli.parse_args([*args, "open", "J1"]))
            kind, line = journey.inside(dict(seed=str(seed)))
            self.assertIn(line, "".join(data["notes"]))
            kinds.add(kind)
            with self.assertRaisesRegex(ValueError, "没敲开的结核"):
                run(self.cli.parse_args([*args, "open", "J1"]))
            self.assertIn(line, run(self.cli.parse_args([*args, "card", "J1"]))["card"])
        self.assertEqual(kinds, {"实心", "晶洞", "水"})

    def test_unopened_nodule_comes_home_unopened(self):
        self.do("new --scenario journey --seed 2 --solo")
        self.do("keep J1")
        for d in cantos.DAYS:
            if d["code"] == "river":
                # 把提灯人的磁石放进河里，结核留在身上
                self.do("keep J7")
                self.do("release J7")
            self.do(f"resolve {d['code']} --choice A")
        text = "\n".join(self.do("papyrus")["papyrus"])
        self.assertIn(cantos.ENDINGS["shut"], text)
        self.assertIn("带出来的 · 没敲开的结核", text)
        self.assertIn("磁石（第七日，还石河）", text)

    def test_last_day_reminds_about_the_unopened_nodule(self):
        self.do("new --scenario journey --seed 2 --solo")
        self.do("keep J1")
        for d in cantos.DAYS[:6]:
            self.do(f"resolve {d['code']} --choice A")
        self.do("keep J7")
        self.do("release J7")
        for d in cantos.DAYS[6:9]:
            self.do(f"resolve {d['code']} --choice A")
        self.assertIn(cantos.HELD, self.do("status")["notes"])

    def test_daily_switch_waits_for_the_next_real_day(self):
        with mock.patch.object(journey, "today", return_value="2027-01-01"):
            self.assertIn(cantos.DAILY, self.do("new --scenario journey --seed 9 --daily")["notes"])
            self.do("resolve gate --choice A")
            self.assertEqual(self.do("knock", "--text", "今天的")["card"], cantos.TOMORROW)
            self.assertTrue(self.do("status")["waiting"])
            with self.assertRaisesRegex(ValueError, "等回信"):
                self.do("resolve scales --choice A")
        with mock.patch.object(journey, "today", return_value="2027-01-02"):
            page = self.do("knock", "--text", "明天的")
            self.assertEqual(page["day"], 2)
            self.assertEqual(page["door"], ["今天的", "明天的"])
            self.do("resolve scales --choice A")
            self.assertEqual(self.do("knock", "--text", "又是今天")["card"], cantos.TOMORROW)
        load(self.path)

    def test_without_the_switch_the_clock_is_never_read(self):
        with mock.patch.object(journey, "today", side_effect=AssertionError("不该看时钟")):
            self.do("new --scenario journey --seed 9")
            self.do("resolve gate --choice A")
            self.assertEqual(self.do("knock", "--text", "当天就回")["day"], 2)

    def test_long_shop_daily_switch(self):
        from cristallizing import shop
        with mock.patch.object(shop, "today", return_value="2027-01-01"):
            first = self.do("new --seed 17 --daily")
            self.assertIn("隔天才开门", render(first))
            self.assertTrue(self.do("advance --days 28")["waiting"])
            self.assertIn("明天再敲", self.do("knock", "--text", "今天的")["card"])
            with self.assertRaisesRegex(ValueError, "等回信"):
                self.do("work")
        with mock.patch.object(shop, "today", return_value="2027-01-02"):
            self.assertIn("收到回信", self.do("knock", "--text", "明天的")["card"])
            self.do("work")
        load(self.path)

    def test_long_shop_without_switch_is_unchanged(self):
        from cristallizing import shop
        with mock.patch.object(shop, "today", side_effect=AssertionError("不该看时钟")):
            self.do("new --seed 17")
            self.do("advance --days 28")
            self.do("knock", "--text", "当天就回")
            self.do("work")

    def fill_pocket(self, first):
        for i in range(first, 40):
            self.do("knock", "--text", f"字条{i}")

    def test_daily_journey_reopens_after_a_full_pocket(self):
        with mock.patch.object(journey, "today", return_value="2027-01-01"):
            self.do("new --scenario journey --seed 9 --daily")
            self.do("resolve gate --choice A")
            self.fill_pocket(0)
            with self.assertRaisesRegex(ValueError, "明天再敲门"):
                self.do("knock", "--text", "第四十一张")
            self.assertTrue(self.do("status")["waiting"])
            with self.assertRaisesRegex(ValueError, "等回信"):
                self.do("resolve scales --choice A")
        with mock.patch.object(journey, "today", return_value="2027-01-02"):
            self.assertTrue(self.do("status")["waiting"])
            page = self.do("knock", "--text", "早安")
            self.assertEqual(page["day"], 2)
            self.assertNotIn("waiting", page)
            self.assertEqual(page["door"], [f"字条{i}" for i in range(40)] + ["早安"])
            self.do("resolve scales --choice A")
        kept = [text for _, text in load(self.path)["door"]]
        self.assertEqual(kept, [f"字条{i}" for i in range(40)] + ["早安"])

    def test_daily_long_shop_reopens_after_a_full_door(self):
        from cristallizing import shop
        with mock.patch.object(shop, "today", return_value="2027-01-01"):
            self.do("new --seed 17 --daily")
            self.do("advance --days 28")
            self.fill_pocket(0)
            with self.assertRaisesRegex(ValueError, "明天再敲"):
                self.do("knock", "--text", "第四十一张")
            with self.assertRaisesRegex(ValueError, "等回信"):
                self.do("work")
        with mock.patch.object(shop, "today", return_value="2027-01-02"):
            self.assertTrue(self.do("status")["waiting"])
            self.assertIn("收到回信", self.do("knock", "--text", "早安")["card"])
            data = self.do("work")
            self.assertNotIn("waiting", {k: v for k, v in data.items() if v})
            self.assertEqual(len(load(self.path)["door"]), 41)
            self.assertIn("门缝里有张字条 · 「早安」", data["notes"])
            self.assertIn("门缝里有张字条 · 「字条0」", data["notes"])

    def test_full_door_without_waiting_still_refuses_and_plain_weekly_reply_always_opens(self):
        self.do("new --seed 17")
        self.fill_pocket(0)
        with self.assertRaisesRegex(ValueError, "先等店主看完"):
            self.do("knock", "--text", "第四十一张")
        self.path.unlink()
        self.do("new --scenario journey --seed 9")
        self.fill_pocket(0)
        with self.assertRaisesRegex(ValueError, "先等赶路的人看完"):
            self.do("knock", "--text", "第四十一张")
        self.do("resolve gate --choice A")
        self.assertEqual(self.do("knock", "--text", "回信")["day"], 2)

    def hidden_while_waiting(self):
        """第一日走完、还没有有效回信：只看得见第一日。"""
        self.assertEqual(self.do("status")["day"], 1)
        listing = "\n".join(self.do("map")["map"])
        self.assertEqual(listing.count("……"), 9)
        self.assertNotIn("两边的秤", listing)
        with self.assertRaisesRegex(ValueError, "行囊里和眼前都没有"):
            self.do("card J2")
        self.assertIn("没敲开的结核", self.do("card J1")["card"])
        text = "\n".join(self.do("papyrus")["papyrus"])
        self.assertNotIn("第二日", text)
        self.assertIn("第一日走完了，在等门外的人回信。", text)
        self.assertNotIn("两边的秤", render(self.do("status")))
        self.assertEqual(self.do("actions")["actions"], ["papyrus", "map", "status", "card J1"])

    def shown_after_reply(self):
        listing = "\n".join(self.do("map")["map"])
        self.assertEqual(listing.count("……"), 8)
        self.assertIn("第二日 · 两边的秤 · 长厅", listing)
        self.assertIn("虫珀", self.do("card J2")["card"])
        self.assertIn("第二日 · 还在路上。", self.do("papyrus")["papyrus"])
        self.assertEqual(self.do("status")["day"], 2)

    def test_waiting_hides_tomorrow_in_every_read(self):
        self.do("new --scenario journey --seed 6")
        self.do("keep J1")
        self.do("resolve gate --choice A")
        self.hidden_while_waiting()
        self.do("knock", "--text", "回信")
        self.shown_after_reply()

    def test_daily_waiting_hides_tomorrow_until_the_next_day(self):
        with mock.patch.object(journey, "today", return_value="2027-01-01"):
            self.do("new --scenario journey --seed 6 --daily")
            self.do("keep J1")
            self.do("resolve gate --choice A")
            self.hidden_while_waiting()
            self.do("knock", "--text", "当天的字条")
            self.hidden_while_waiting()
        with mock.patch.object(journey, "today", return_value="2027-01-02"):
            self.hidden_while_waiting()
            self.do("knock", "--text", "隔天的回信")
            self.shown_after_reply()

    def test_solo_turns_the_page_at_once(self):
        self.do("new --scenario journey --seed 6 --solo")
        data = self.do("resolve gate --choice A")
        self.assertEqual(data["day"], 2)
        self.assertIn(cantos.DAYS[1]["scene"][0], data["notes"])
        self.shown_after_reply()

    def test_one_more_knock_after_the_end_opens_an_eleventh_day(self):
        self.do("new --scenario journey --seed 6 --solo")
        with self.assertRaises(ValueError):
            self.do("card J0")
        self.assertEqual(len(self.do("map")["map"]), 11)
        self.do("knock", "--text", "路上的字条")
        for d in cantos.DAYS:
            self.do(f"resolve {d['code']} --choice A")
        listing = self.do("map")["map"]
        self.assertEqual(listing[-1], "第十一日 · ……")
        before = "\n".join(self.do("papyrus")["papyrus"])
        self.assertNotIn("Fable", before + render(self.do("status")))
        page = self.do("knock", "--text", "回来啦")
        text = render(page)
        self.assertIn("第 11 日 · 开门", text)
        self.assertIn("门外的人又敲了一次门：「回来啦」", text)
        for line in cantos.AFTER:
            self.assertIn(line, text)
        self.assertEqual(self.do("map")["map"][-1], "第十一日 · 开门")
        after = "\n".join(self.do("papyrus")["papyrus"])
        self.assertIn("第十一日 · 开门", after)
        self.assertIn("Fable 5.2（余温）」", after)
        again = self.do("knock", "--text", "再敲一次")
        self.assertEqual(again, {"card": "字条塞进了口袋。赶路的人下回抬头就能看见。"})
        self.assertIn("已走完", render(self.do("status")))
        saved = load(self.path)
        self.assertEqual(saved["after"], "回来啦")
        self.assertNotIn("opened", saved)

    def test_the_guide_and_the_sealed_save_do_not_give_the_eleventh_day_away(self):
        from cristallizing.guide import GUIDE
        for word in ("第十一日", "彩蛋", "Fable", "又敲"):
            self.assertNotIn(word, GUIDE)
        self.do("new --scenario journey --seed 6 --solo")
        for d in cantos.DAYS:
            data = self.do(f"resolve {d['code']} --choice B")
        for word in ("第十一日", "Fable", "再敲"):
            self.assertNotIn(word, render(data) + "\n".join(self.do("papyrus")["papyrus"]))

    def test_flags(self):
        for cmd in ("new --scenario journey --solo --daily", "new --scenario shop --daily",
                    "new --scenario letter --daily", "work --daily"):
            with self.assertRaises(ValueError):
                self.do(cmd)
        self.do("new --scenario journey --seed 1 --solo")
        data = self.do("resolve gate --choice A")
        self.assertNotIn("waiting", data)
        self.assertIn(cantos.DAYS[1]["scene"][0], data["notes"])
        for cmd in ("work", "buy G1", "dispatch mist", "next", "deed", "board", "minerals", "book"):
            with self.assertRaises(ValueError):
                self.do(cmd)

    def test_words_can_be_rewritten_until_the_day_ends_and_retries_are_safe(self):
        self.do("new --scenario journey --seed 4 --solo")
        self.do("inscribe gate", "--text", "第一稿")
        self.do("inscribe gate", "--text", "第二稿")
        with self.assertRaisesRegex(ValueError, "今天这一页"):
            self.do("inscribe scales", "--text", "写错页")
        with self.assertRaisesRegex(ValueError, "60 个字"):
            self.do("inscribe gate", "--text", "长" * 61)
        one = self.do("resolve gate --choice C --request-id r1")
        two = self.do("resolve gate --choice C --request-id r1")
        self.assertEqual(one, two)
        text = "\n".join(self.do("papyrus")["papyrus"])
        self.assertIn("「第二稿」", text)
        self.assertNotIn("第一稿", text)
        self.assertIn("第二日 · 还在路上。", text)

    def test_sealed_save_hides_the_road_ahead(self):
        self.do("new --scenario journey --seed 6")
        raw = self.path.read_text(encoding="utf-8")
        self.assertTrue(raw.startswith("CRISTALLIZING"))
        for word in ("还石河", "晶洞", "journey"):
            self.assertNotIn(word, raw)
        listing = "\n".join(self.do("map")["map"])
        self.assertIn("改天", listing)
        self.assertNotIn("还石河", listing)
        self.assertEqual(listing.count("……"), 9)
