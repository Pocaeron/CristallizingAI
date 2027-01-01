import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase

from cristallizing.__main__ import parser, run, unpack, validate, writer
from cristallizing.field import fair
from cristallizing.shop import act, new_game, view


class GameTest(TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.save = Path(tmp.name) / "test.save.json"
        self.cli = parser()

    def play(self, cmd):
        args = self.cli.parse_args(["--save", str(self.save), *cmd.split()])
        return run(args)

    def reject(self, cmd):
        before = self.save.read_bytes()
        with self.assertRaises(ValueError):
            self.play(cmd)
        self.assertEqual(before, self.save.read_bytes())

    def test_letter_table_both_weathers(self):
        seeds = {fair(new_game(str(i), "letter")): str(i) for i in range(20)}
        self.assertEqual(len(seeds), 2)
        for weather, seed in seeds.items():
            for choice, balances in zip("ABC", [(4200, 5000, 6600), (3600, 4400, 6000), (None, 200, 1800)]):
                for index, sale in enumerate(["", "--sell B17.left", "--sell B17.pair --unlock"]):
                    with self.subTest(weather=weather, choice=choice, sale=sale):
                        self.save.unlink(missing_ok=True)
                        self.play("new --scenario letter --seed " + seed)
                        cmd = f"resolve E18 --choice {choice} {sale}"
                        balance = balances[index]
                        if balance is None:
                            self.reject(cmd)
                            continue
                        self.play(cmd)
                        self.assertEqual(self.play("advance")["cash"], balance)
                        result = self.play("advance --days 10")
                        self.assertEqual(result["cash"], balance + 1200)
                        self.assertEqual(result["day"], 21)
                        self.assertEqual(len(result["B17"]), 2 - index)
                        if choice == "B":
                            self.reject("advance")
                            self.assertEqual(self.play("epilogue")["camera"], "店内")
                        self.reject("epilogue")

    def test_idempotent_and_atomic(self):
        self.play("new --scenario letter")
        self.reject("resolve E18 --choice C --sell B17.pair")
        cmd = "resolve E18 --choice C --sell B17.left --revision 42 --request-id t1"
        first = self.play(cmd)
        self.play("advance")
        previous = self.save.read_bytes()
        self.assertEqual(first, self.play(cmd))
        self.assertEqual(previous, self.save.read_bytes())
        self.reject("advance --request-id t1")
        self.reject("advance --revision 42")
        self.assertEqual(self.play("status")["cash"], 200)
        backup = self.save.with_name(self.save.name + ".bak")
        self.assertEqual(validate(unpack(backup.read_text(encoding="utf-8")))["cash"], 1100)

    def test_behind_the_counter(self):
        self.play("new --scenario shop --seed abc")
        self.reject("new --scenario shop")
        self.play("buy G1")
        self.reject("buy G1")
        self.reject("card G1")
        self.play("inspect G1")
        self.reject("inspect G1")
        self.play("open G1")
        self.play("keep G1")
        self.reject("sell G1")
        self.reject("release G1")
        self.play("release G1 --unlock")
        card = self.play("card G1")
        self.play("sell G1")
        self.reject("sell G1")
        self.assertEqual(card, self.play("card G1"))

    def test_no_spoilers(self):
        self.play("new --scenario shop --seed hidden-test-seed")
        result = self.play("buy G2")
        for token in ("grade", "hidden-test-seed", "detail"):
            self.assertNotIn(token, json.dumps(result))
        self.play("sell G2")
        self.reject("card G2")
        self.reject("open G2")

    def test_trip_stops_and_returns(self):
        self.play("new --scenario shop")
        self.play("dispatch")
        self.reject("dispatch")
        result = self.play("advance --days 21")
        self.assertEqual((result["pending"], result["day"]), ("tide", 3))
        self.reject("advance")
        self.play("resolve tide --choice A")
        result = self.play("advance --days 21")
        self.assertEqual(result["day"], 4)
        self.assertEqual(result["stock"][0]["state"], "raw")
        self.assertEqual(result["camera"], "店内")

    def test_stream_independence(self):
        a, b = [new_game("seed", "shop") for _ in range(2)]
        for game in (a, b):
            act(game, "buy", "G1")
        act(a, "inspect", "G1")
        act(b, "work")
        for game in (a, b):
            act(game, "open", "G1")
        self.assertEqual(view(a)["stock"], view(b)["stock"])

    def test_batch_and_rent(self):
        a, b = [new_game("rent", "shop") for _ in range(2)]
        act(a, "advance", days=28)
        for _ in range(28):
            act(b, "advance")
        self.assertEqual(a, b)
        self.assertEqual(a["cash"], 3000 - 4 * 240)
        self.assertFalse(view(a)["actions"])

    def test_recovery(self):
        self.play("new --scenario shop --seed blue")
        self.play("dispatch")
        self.play("advance")
        self.play("resolve tide --choice B")
        self.play("advance")
        self.play("dispatch")
        self.play("advance")
        self.reject("resolve tide --choice B")
        self.play("resolve tide --choice A")
        self.play("advance")
        state = self.play("advance --days 7")
        self.assertLess(state["cash"], 0)
        self.assertIn("work", state["actions"])
        self.assertGreaterEqual(self.play("work")["cash"], 0)

    def test_lock(self):
        self.play("new --scenario shop")
        with writer(self.save):
            self.reject("work")
            self.assertEqual(self.play("status")["day"], 1)

    def test_last_day_sale(self):
        self.play("new --scenario shop")
        self.play("buy G1")
        self.play("advance --days 26")
        self.assertEqual(self.play("open G1")["phase"], "closing")
        self.reject("advance")
        self.reject("work")
        self.play("sell G1")
        self.play("close")
        self.assertEqual(len(self.play("ledger")["ledger"]), 8)
        self.reject("close")
