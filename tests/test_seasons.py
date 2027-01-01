"""第二季、路程、拆半与寄出、门外的字条、封存存档、盲玩单文件。含少量剧透。"""
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from unittest import TestCase

from cristallizing import trade
from cristallizing.__main__ import SEAL, parser, render, run, unpack
from cristallizing.field import PAUSES
from cristallizing.guide import GUIDE
from cristallizing.shop import DEED, PAIR, RAISED, ROUTES, SITES, SPRING_RENT, act, new_game, routes

ROOT = Path(__file__).resolve().parent.parent


class SeasonTest(TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.dir = Path(tmp.name)
        self.save = self.dir / "season.save.json"
        self.cli = parser()

    def do(self, cmd, *rest):
        return run(self.cli.parse_args(["--save", str(self.save), *cmd.split(), *rest]))

    def reject(self, cmd, *rest):
        before = self.save.read_bytes()
        with self.assertRaises(ValueError) as caught:
            self.do(cmd, *rest)
        self.assertEqual(before, self.save.read_bytes())
        return str(caught.exception)

    def edit(self, change):
        g = json.loads(self.save.read_text(encoding="utf-8"))
        change(g)
        self.save.write_text(json.dumps(g, ensure_ascii=False), encoding="utf-8")

    def fund(self, amount):
        def change(g):
            g["cash"] += amount
            g["ledger"].append([g["day"], amount, "测试拨款"])
        self.edit(change)

    def autumn(self, lease="renew"):
        self.do("new --scenario shop --seed 8 --name 余温 --plain")
        if lease == "deed":
            self.fund(DEED)
        if lease:
            self.do(lease)
        for _ in range(4):
            last = self.do("batch --days 7")
        if last["phase"] == "closing":
            last = self.do("close")
        return last

    # ---- 第二季 ----

    def test_no_lease_no_spring(self):
        end = self.autumn(lease=None)
        self.assertEqual(end["actions"], [])
        self.assertIn("先在秋季打烊", self.reject("spring"))

    def test_spring_carries_the_shop_over(self):
        self.do("new --scenario shop --seed 8 --plain")
        self.do("buy G1")
        self.do("open G1")
        self.do("keep G1")
        self.do("inscribe G1 --text", "带到春天去。")
        self.do("renew")
        self.assertIn("先在秋季打烊", self.reject("spring"))
        last = self.do("batch --days 7")
        while last["phase"] == "shop":
            last = self.do("batch --days 7")
        end = self.do("close") if last["phase"] == "closing" else last
        self.assertEqual(end["actions"], ["spring"])
        cash = end["cash"]
        spring = self.do("spring")
        self.assertEqual((spring["season"], spring["day"], spring["phase"], spring["cash"]), ("春", 1, "shop", cash))
        self.assertEqual(spring["rent"], RAISED)
        self.assertEqual(list(spring["market"]), ["G13", "G14", "G15"])
        self.assertEqual(spring["stock"][0]["words"], "带到春天去。")
        self.assertNotIn("renew", spring["actions"])
        self.assertIn("春 1 日", render(spring))
        self.assertIn("W5A", self.do("board")["offers"])
        self.assertIn("hire Iris --season", self.do("board")["commands"])
        week = self.do("batch --days 7")
        self.assertEqual((week["day"], week["cash"]), (8, cash + 7 * 120 - RAISED))
        self.assertIn("春 7 日    -320  周租", render(self.do("ledger")))
        self.assertEqual(self.do("journal")["day"], 8)
        last = week
        while last["phase"] == "shop":
            last = self.do("batch --days 7")
        end = self.do("close") if last["phase"] == "closing" else last
        self.assertEqual((end["phase"], end["day"], end["actions"]), ("end", 28, []))
        self.assertIn("春季打烊", render(end))
        self.assertIn("两季的账", render(end))
        self.assertIn("第二个季末", render(self.do("papyrus")))
        self.reject("spring")
        rents = [n for _, n, why in self.do("ledger")["ledger"] if why == "周租"]
        self.assertEqual(rents, [-240] * 4 + [-RAISED] * 4)

    def test_owner_pays_no_rent(self):
        end = self.autumn(lease="deed")
        self.assertEqual([n for _, n, why in self.do("ledger")["ledger"] if why == "周租"], [])
        spring = self.do("spring")
        self.assertEqual(spring["rent"], 0)
        self.assertIn("不收租", render(spring))
        self.assertIn("自家的", render(spring))
        self.assertEqual(self.do("batch --days 7")["cash"], end["cash"] + 840)

    def test_spring_last_night_offers_the_deed(self):
        self.autumn()
        self.do("spring")
        self.fund(DEED)
        last = self.do("batch --days 7")
        while last["phase"] == "shop":
            last = self.do("batch --days 7")
        self.assertEqual((last["phase"], last["actions"]), ("closing", ["close", "deed"]))
        bought = self.do("deed")
        self.assertEqual(last["cash"] - bought["cash"], DEED - SPRING_RENT)
        self.assertIn("夏天的事，你自己说了算", render(self.do("close")))

    # ---- 路程 ----

    def test_farther_places_take_longer_and_cost_more(self):
        far = sorted(SITES, key=lambda site: ROUTES[site])
        self.assertEqual(far, ["north", "egypt", "andes", "shanhai"])
        self.assertGreater(sum(ROUTES[site][0] for site in SITES), 28)
        for site in SITES:
            with self.subTest(site=site):
                self.save.unlink(missing_ok=True)
                days, cost = ROUTES[site]
                start = self.do("new --scenario shop --seed far")
                self.assertIn([site, SITES[site], days, cost], start["routes"])
                gone = self.do("dispatch " + site)
                self.assertEqual((gone["cash"], gone["return_day"]), (3000 - cost, 1 + days))
                self.assertIn(f"来回 {days} 天", render(gone))
                back = self.do("advance --days 28")
                self.assertEqual(back["day"], 1 + days)

    def test_must_be_home_before_closing(self):
        g = new_game("late", "shop")
        for day in range(1, 29):
            g["day"] = day
            open_now = routes(g)
            for site, (days, _) in ROUTES.items():
                self.assertEqual(site in open_now, day + days <= 28, (day, site))
        g["day"] = 29
        g["cash"] = 10 ** 6
        self.assertEqual(set(routes(g)), set(ROUTES))

    # ---- 拆半与寄出 ----

    def pair(self):
        self.do("new --scenario shop --seed 8 --name 余温 --plain")
        self.do("buy G1")

        def change(g):
            g["stones"]["G1"]["grade"] = PAIR
        self.edit(change)
        self.do("open G1")

    def test_split_needs_a_kept_pair(self):
        self.pair()
        self.assertIn("先把它 keep", self.reject("split G1"))
        self.do("keep G1")
        self.do("inscribe G1 --text", "左边这半是我的。")
        halves = self.do("split G1")
        rows = {row["id"]: row for row in halves["stock"]}
        self.assertEqual((rows["G1"]["name"], rows["G1b"]["name"]), ("双月 · 左半", "双月 · 右半"))
        self.assertEqual(rows["G1"]["words"], "左边这半是我的。")
        self.assertNotIn("words", rows["G1b"])
        self.assertIn("另一半锁在抽屉里", self.do("card G1b")["card"])
        self.reject("split G1")
        self.reject("split G1b")
        whole = 2750
        self.do("release G1b --unlock")
        self.assertEqual(self.do("status")["stock"][1]["offer"], whole // 3)
        self.reject("workshop G1b")
        self.do("sell G1b")
        self.assertIn("另一半跟客人走了", self.do("card G1")["card"])

    def test_other_stones_do_not_split(self):
        self.do("new --scenario shop --seed demo")
        self.do("buy G1")
        self.do("open G1")
        self.do("keep G1")
        self.assertNotIn("split G1", self.do("actions")["actions"])
        self.assertIn("双月", self.reject("split G1"))

    def test_send_is_off_the_books(self):
        self.pair()
        self.do("keep G1")
        self.do("split G1")
        self.do("inscribe G1b --text", "合得上的那一半在我这儿。")
        self.do("show G1b")
        self.assertIn("展柜", self.reject("send G1b"))
        self.do("hide G1b")
        before = self.do("status")
        sent = self.do("send G1b")
        text = render(sent)
        for piece in ("余温 · 伦敦雾巷 寄", "№ G1b · 双月 · 右半", "合得上的那一半在我这儿。", "没有标价", "抄给收件人"):
            self.assertIn(piece, text)
        self.assertEqual((sent["cash"], sent["day"]), (before["cash"], before["day"]))
        self.assertEqual([row["id"] for row in sent["stock"]], ["G1"])
        self.assertIn("另一半寄给了门外的人", self.do("card G1")["card"])
        self.assertIn("寄出", render(self.do("papyrus")))
        for cmd in ("send G1b", "redeem G1b", "release G1b --unlock", "sell G1b"):
            self.reject(cmd)
        self.assertEqual(self.do("journal")["collection"], {"G1": "双月"})

    def test_note_inside_the_half_that_stayed(self):
        for mode, kept, sent in (("long", "G1", "G1b"), ("shop", "G1b", "G1")):
            with self.subTest(mode=mode):
                self.save.unlink(missing_ok=True)
                self.do(f"new --scenario {mode} --seed 7")
                for cmd in ("buy", "open", "keep", "split"):
                    self.do(cmd + " G1")
                self.do("inscribe " + kept + " --text", "我的这一半。")
                self.assertNotIn("GPT-6", render(self.do("card " + kept)))
                parcel = render(self.do("send " + sent))
                self.assertIn("card " + kept, parcel)
                self.assertNotIn("GPT-6", parcel + render(self.do("card " + sent)) + GUIDE)
                before = self.save.read_bytes()
                card = self.do("card " + kept)
                self.assertIn("我的这一半。", render(card))
                self.assertIn("—— GPT-6.3Astra（回响）」", render(card))
                self.assertEqual(card, self.do("card " + kept))
                self.assertEqual(before, self.save.read_bytes())
                self.assertNotIn("GPT-6", render(self.do("send " + kept)))
                self.assertNotIn("GPT-6", render(self.do("card " + kept)))

    # ---- 门外 ----

    def test_knock_waits_for_the_keeper_and_does_not_touch_the_desk(self):
        self.do("new --scenario shop --seed far")
        self.do("dispatch north")
        call = self.do("advance --days 28")
        self.assertEqual(call["pending"], "snow")
        out = self.do("knock --text", "今天卖了什么？")
        self.assertEqual(render(out), "字条塞进了门缝。店主下回抬头就能看见。")
        seen = self.do("status")
        self.assertEqual((seen["notes"], seen["revision"], seen["pending"]),
                         (call["notes"], call["revision"], "snow"))
        self.assertEqual(seen["door"], ["今天卖了什么？"])
        self.assertIn("门缝里有张字条 · 「今天卖了什么？」", render(seen))
        after = self.do("resolve snow --choice A")
        self.assertEqual(after["notes"][0], "门缝里有张字条 · 「今天卖了什么？」")
        self.assertNotIn("door", after)
        self.assertNotIn("字条", render(self.do("work")))
        self.assertIn("今天卖了什么？", render(self.do("papyrus")))
        for bad in ("", "字" * 81, "带「引号」"):
            self.reject("knock --text", bad)
        self.reject("knock")

    def test_knock_reaches_a_closed_shop(self):
        self.autumn(lease=None)
        self.do("knock --text", "辛苦了。")
        self.assertEqual(self.do("status")["door"], ["辛苦了。"])

    def test_pauses_are_one_line_and_never_block(self):
        self.do("new --scenario shop --seed 8")
        week = self.do("batch --days 7")
        self.assertEqual(week["notes"][-1], PAUSES["week"])
        self.assertIn("batch --days 7", week["actions"])
        self.assertNotIn(PAUSES["week"], self.do("work")["notes"])
        for _ in range(3):
            last = self.do("batch --days 7")
        self.assertNotIn(PAUSES["week"], last["notes"])
        end = self.do("close")
        self.assertEqual(end["notes"][-1], PAUSES["close"])
        g = new_game("far", "shop")
        act(g, "dispatch", "north")
        act(g, "advance", days=28)
        act(g, "resolve", "snow", choice="B")
        g["notes"] = []
        act(g, "resolve", "well", choice="C")
        self.assertEqual(g["notes"][-1], PAUSES["story"])
        self.assertTrue(all("由你" in line or "不讲" in line or "大概" in line for line in PAUSES.values()))

    # ---- Iris ----

    def test_iris_is_sometimes_unsure(self):
        g = new_game("demo", "shop")
        calls = [trade.opinion(g, f"G{n}", {"grade": 2}) for n in range(400)]
        unsure = calls.count(None) / len(calls)
        self.assertTrue(0.15 < unsure < 0.35, unsure)
        self.assertTrue(trade.iris_says("炭黑 · 薄皮 · 空响", None).endswith("拿不准。"))
        self.do("new --scenario shop --seed demo")
        self.do("hire Iris")
        text = render(self.do("status"))
        self.assertTrue(any(word in text for word in ("Iris 看好", "Iris 存疑", "Iris 拿不准")))

    # ---- 防剧透 ----

    def test_saves_are_sealed_by_default(self):
        self.do("new --scenario shop --seed demo")
        raw = self.save.read_text(encoding="utf-8")
        self.assertTrue(raw.startswith(SEAL))
        for spoiler in ('"grade"', "seed", "demo", "stones"):
            self.assertNotIn(spoiler, raw)
        self.assertEqual(unpack(raw)["seed"], "demo")
        self.do("buy G1")
        self.assertTrue(self.save.read_text(encoding="utf-8").startswith(SEAL))
        backup = self.save.with_name(self.save.name + ".bak")
        self.assertTrue(backup.read_text(encoding="utf-8").startswith(SEAL))
        self.save.write_text(SEAL + "\n不是封条\n", encoding="utf-8")
        with self.assertRaises(ValueError) as caught:
            self.do("status")
        self.assertIn("封条损坏", str(caught.exception))

    def test_plain_saves_and_old_saves_still_load(self):
        self.do("new --scenario shop --seed demo --plain")
        self.do("buy G1")
        g = json.loads(self.save.read_text(encoding="utf-8"))
        self.assertTrue(g["plain"])
        del g["plain"]
        self.save.write_text(json.dumps(g, ensure_ascii=False), encoding="utf-8")
        self.do("work")
        self.assertTrue(self.save.read_text(encoding="utf-8").startswith(SEAL))
        self.reject("work --plain")

    def test_guide_has_no_story_in_it(self):
        text = render(run(self.cli.parse_args(["--save", str(self.dir / "none.json"), "guide"])))
        self.assertEqual(text, GUIDE.rstrip())
        for word in ("knock", "inscribe", "spring", "guide", "歇口气", str(DEED), str(SPRING_RENT)):
            self.assertIn(word, text)
        for spoiler in ("密米尔", "伊塔卡", "渡鸦", "天平", "赤鱬", "雨过天青", "双月 ·", "种子", "塞壬"):
            self.assertNotIn(spoiler, text)

    def test_blind_file_is_current_sealed_and_playable(self):
        check = subprocess.run([sys.executable, str(ROOT / "tools" / "build_blind.py"), "--check"],
                               capture_output=True, text=True)
        self.assertEqual(check.returncode, 0, check.stdout)
        blind = (ROOT / "blind.py").read_text(encoding="utf-8")
        for spoiler in ("密米尔", "雨过天青", "伊塔卡", "FACES", "def lot"):
            self.assertNotIn(spoiler, blind)

        def play(*args):
            done = subprocess.run([sys.executable, "-I", str(ROOT / "blind.py"), *args, "--save", "shop.json"],
                                  capture_output=True, text=True, cwd=self.dir)
            self.assertEqual(done.returncode, 0, done.stderr)
            return done.stdout

        self.assertIn("店主随身手册", play("guide"))
        self.assertIn("伦敦，雾巷", play("new", "--name", "盲玩"))
        self.assertIn("进店了", play("buy", "G1"))
        self.assertTrue((self.dir / "shop.json").read_text(encoding="utf-8").startswith(SEAL))
