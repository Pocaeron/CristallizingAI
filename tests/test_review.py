"""合并前审查提出的回归：旧档在途考察队、寄出加工品、代购预留、留言重试、旧收据、盲玩包比对。"""
import base64
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from unittest import TestCase
import zlib

from cristallizing.__main__ import parser, render, run
from cristallizing.shop import DEED, RAISED, RENT

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import build_blind  # noqa: E402


class ReviewTest(TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.save = Path(tmp.name) / "review.save.json"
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

    # 1 ---- 旧合同按三天回来，只结算一次

    def test_old_trip_in_flight_comes_home_on_its_old_date(self):
        for site in ("shanhai", "andes", "egypt", "north", None):
            with self.subTest(site=site):
                self.save.unlink(missing_ok=True)
                self.do("new --scenario shop --seed trip --plain")
                self.do("advance --days 24")

                def old_contract(g):
                    # 旧版秋 25 日派队：船票 1100，合同上没有归队日。
                    g["cash"] -= 1100
                    g["ledger"].append([25, -1100, "Finn 与 Hazel 三日短约含往返"])
                    g["trip"] = {"launch": 25, "route": None, "site": site} if site else {"launch": 25, "route": None}
                    g["camera"] = "随队"
                    g["day"] = 26
                self.edit(old_contract)
                away = self.do("status")
                self.assertEqual((away["return_day"], away["camera"]), (28, "随队"))
                self.assertEqual(self.do("journal")["return_day"], 28)
                state = self.do("advance --days 28")
                if state["pending"] == "tide":
                    state = self.do("resolve tide --choice A")
                    state = self.do("advance --days 28")
                self.assertEqual((state["day"], state["camera"]), (28, "店内"))
                self.assertEqual(len([row for row in state["stock"] if row["id"] == "F28"]), 1)
                if site:
                    self.assertIsNotNone(state["pending"])
                    state = self.do(f"resolve {state['pending']} --choice A")
                self.assertEqual(len([row for row in state["stock"] if row["id"] == "F28"]), 1)
                self.assertNotIn("return_day", state)

    def test_trip_from_the_previous_build_keeps_its_long_route(self):
        # 上一版已按路程收票，但合同上没写归队日。分别在秋 2 日和秋 5 日升级。
        for upgrade_day in (2, 5):
            with self.subTest(upgrade_day=upgrade_day):
                self.save.unlink(missing_ok=True)
                self.do("new --scenario shop --seed mid --plain")
                self.do("dispatch shanhai")
                if upgrade_day > 2:
                    self.do(f"advance --days {upgrade_day - 2}")

                def previous_build(g):
                    self.assertEqual(g["ledger"][-1][2], "Finn 与 Hazel 10 日考察含往返")
                    del g["trip"]["back"]
                self.edit(previous_build)
                away = self.do("status")
                self.assertEqual((away["day"], away["return_day"], away["camera"]), (upgrade_day, 11, "随队"))
                self.assertEqual(self.do("journal")["return_day"], 11)
                home = self.do("advance --days 28")
                self.assertEqual((home["day"], home["camera"], home["pending"]), (11, "店内", "scroll"))
                self.assertEqual([row["id"] for row in home["stock"]], ["F11"])
                after = self.do("resolve scroll --choice A")
                later = self.do("advance --days 5")
                self.assertEqual([row["id"] for row in later["stock"]], ["F11"])
                self.assertNotIn("return_day", after)

    def test_a_trip_that_already_missed_its_day_still_lands(self):
        self.do("new --scenario shop --seed mid --plain")
        self.do("dispatch north")
        self.do("advance --days 2")

        def overslept(g):
            g["trip"]["back"] = g["day"] - 1
        self.edit(overslept)
        home = self.do("advance")
        self.assertEqual((home["camera"], home["pending"]), ("店内", "snow"))
        self.assertEqual(len(home["stock"]), 1)

    def test_new_trips_write_their_return_day_down(self):
        self.do("new --scenario shop --seed trip --plain")
        gone = self.do("dispatch shanhai")
        trip = json.loads(self.save.read_text(encoding="utf-8"))["trip"]
        self.assertEqual((trip["launch"], trip["back"], gone["return_day"]), (1, 11, 11))

    # 2 ---- 加工过的礼物寄得出去

    def test_a_finished_piece_can_be_sent(self):
        self.do("new --scenario shop --seed demo")
        for cmd in ("buy G1", "open G1", "cut G1 --style wand", "keep G1"):
            self.do(cmd)
        self.do("inscribe G1 --text", "磨了一天，给你的。")
        before = self.do("status")
        self.assertIn("send G1", before["actions"])
        sent = self.do("send G1")
        self.assertEqual((sent["cash"], sent["day"], sent["stock"]), (before["cash"], before["day"], []))
        card = self.do("card G1")["card"]
        for piece in ("权杖", "磨了一天，给你的。"):
            self.assertIn(piece, card)
        self.assertEqual(self.do("status")["stock"], [])
        for cmd in ("send G1", "sell G1", "release G1 --unlock", "redeem G1"):
            self.reject(cmd)
        self.assertIn("寄出", render(self.do("papyrus")))

    # 3 ---- Iris 代购按当季的租预留

    def reserve(self, lease, cash):
        self.save.unlink(missing_ok=True)
        self.do("new --scenario shop --seed 3 --plain")
        if lease == "deed":
            def rich(g):
                g["cash"] += DEED
                g["ledger"].append([1, DEED, "测试拨款"])
            self.edit(rich)
        self.do("batch --days 7")
        self.assertEqual(self.do("advance --days 21")["phase"], "closing")
        self.do(lease)
        self.do("close")
        self.do("spring")

        def set_cash(g):
            g["ledger"].append([g["day"], cash - g["cash"], "测试调账"])
            g["cash"] = cash
        self.edit(set_cash)
        self.do("hire Iris")
        return self.do("batch --budget 180 --days 7")

    def test_iris_leaves_this_seasons_rent_alone(self):
        rented = self.reserve("renew", 480)
        self.assertEqual(rented["rent"], RAISED)
        self.assertIn("未买", render(rented))
        self.assertEqual(rented["cash"], 390)
        week = self.do("advance --days 7")
        self.assertEqual((week["season"], week["day"], week["cash"]), ("春", 8, 390 - RAISED))
        enough = self.reserve("renew", 90 + 130 + RAISED)
        self.assertIn("Iris 已代购 G13", render(enough))
        self.assertEqual(enough["cash"], RAISED)
        owned = self.reserve("deed", 90 + 130)
        self.assertEqual(owned["rent"], 0)
        self.assertIn("Iris 已代购 G13", render(owned))
        self.assertEqual(owned["cash"], 0)
        self.assertNotEqual(RAISED, RENT)

    # 4 ---- 留言也认请求号和版本号

    def test_knock_retries_once_and_checks_revision(self):
        start = self.do("new --scenario shop --seed k")
        self.assertIn("存档已更新", self.reject("knock --text", "hi", "--request-id", "one", "--revision", "42"))
        first = self.do("knock --text", "hi", "--request-id", "one", "--revision", "0")
        saved = self.save.read_bytes()
        self.assertEqual(self.do("knock --text", "hi", "--request-id", "one", "--revision", "0"), first)
        self.assertEqual(saved, self.save.read_bytes())
        self.assertIn("不能换动作", self.reject("knock --text", "别的", "--request-id", "one"))
        seen = self.do("status")
        self.assertEqual((seen["door"], seen["revision"], seen["notes"]), (["hi"], 0, start["notes"]))
        self.do("knock --text", "hi")
        self.assertEqual(self.do("status")["door"], ["hi", "hi"])

    # 5 ---- 读过的字条不占门缝

    def test_read_notes_make_room(self):
        self.do("new --scenario shop --seed k")
        for n in range(40):
            self.do("knock --text", f"第 {n} 张")
        self.assertIn("塞满了", self.reject("knock --text", "第 41 张"))
        read = self.do("work")
        self.assertEqual(len([line for line in read["notes"] if line.startswith("门缝里有张字条")]), 40)
        self.do("knock --text", "第 41 张")
        self.assertEqual(self.do("status")["door"], ["第 41 张"])
        self.assertEqual(render(self.do("papyrus")).count("有人留了张字条"), 41)

    # 6 ---- 旧版收据重放

    def test_old_receipt_replays_without_charging_again(self):
        self.do("new --scenario shop --seed replay --plain")
        fresh = self.do("work --request-id once")

        def age(g):
            # 旧版收据里没有店名、租金和航线这些新栏目。
            signature, result = g["receipts"]["once"]
            for key in ("rent", "routes", "name"):
                result.pop(key, None)
            signature[2] = {k: signature[2][k] for k in ("choice", "sale", "unlock", "observe", "days")}
        self.edit(age)
        ledger = self.do("ledger")
        again = self.do("work --request-id once")
        text = render(again)
        self.assertIn("租金 240 于 7 日收取", text)
        self.assertEqual(again["cash"], fresh["cash"])
        self.assertEqual(self.do("ledger"), ledger)

    # 7 ---- 盲玩包比对看内容，不看压缩字节

    def test_blind_check_ignores_compression_differences(self):
        raw = json.dumps(build_blind.sources(), ensure_ascii=False, sort_keys=True).encode("utf-8")
        body = base64.b64encode(zlib.compress(raw, 1)).decode("ascii")
        other = build_blind.HEAD % "\n".join(body[i:i + 100] for i in range(0, len(body), 100))
        self.assertNotEqual(other, build_blind.build())
        self.assertTrue(build_blind.current(other))
        self.assertTrue(build_blind.current((ROOT / "blind.py").read_text(encoding="utf-8")))
        self.assertFalse(build_blind.current(other.replace('sys.argv[0] = "blind.py"', "pass")))
        stale = dict(build_blind.sources(), **{"cristallizing.guide": "GUIDE = ''"})
        body = base64.b64encode(zlib.compress(json.dumps(stale, ensure_ascii=False).encode("utf-8"))).decode("ascii")
        self.assertFalse(build_blind.current(build_blind.HEAD % body))
        self.assertFalse(build_blind.current("不是盲玩包"))
        done = subprocess.run([sys.executable, str(ROOT / "tools" / "build_blind.py"), "--check"],
                              capture_output=True, text=True)
        self.assertEqual(done.returncode, 0, done.stdout)
