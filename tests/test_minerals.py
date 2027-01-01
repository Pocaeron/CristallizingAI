"""真实动作、跨档与矿物特征兼容性。"""
from collections import Counter
from itertools import product
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from unittest import TestCase

from cristallizing import enterprise, expeditions, inscriptions, minerals as m, shop, trade
from cristallizing.__main__ import pack, parser, read, render, run, unpack, validate


class MineralsTest(TestCase):
    def test_all_traits_and_titles_are_reachable(self):
        self.assertEqual(set(m.POOLS), set(expeditions.STATIONS))
        counts = Counter(x.group for x in m.SPECS.values())
        self.assertEqual(list(counts.values()), [18, 15, 20, 15, 12, 20, 10])
        titles, combinations = set(), 0
        for name, spec in m.SPECS.items():
            self.assertIn(name, m.POOLS[spec.site])
            for form in spec.forms:
                options = m.features(name, form) + (() if spec.inherent else ("",))
                self.assertTrue(options)
                for col, detail, host in product(spec.colors, options, ("", *spec.neighbors)):
                    p = dict(name=name, color=col, form=form, condition="完整", feature=detail, host=host)
                    m.validate(dict(mineral=p, source="shore", fieldsite=spec.site))
                    title, _ = m.epithet(p)
                    if title:
                        titles.add(title)
                    combinations += 1
        self.assertGreater(combinations, 3000)
        self.assertEqual(len(titles), sum(map(len, inscriptions.TITLES.values())))
        self.assertEqual(len(titles), 69)

    def test_illegal_combinations_and_near_miss(self):
        p = dict(name="萤石", form="立方体", color="蓝紫双色", condition="完整", feature="幻影", host="黄铁矿")
        self.assertEqual(m.epithet(p)[0], "午夜藏金")
        self.assertEqual(m.epithet(dict(p, host="石英"))[0], "盒中之盒")
        for change in (dict(form="六方柱"), dict(host="树脂"), dict(color="酒红"),
                       dict(feature="猫眼潜质"), dict(form="贯穿双晶")):
            with self.assertRaises(ValueError):
                m.validate(dict(mineral=dict(p, **change), source="market"))

    def test_site_pools_and_no_market_fakes_abroad(self):
        for site in expeditions.STATIONS:
            got = set()
            for n in range(125):
                s = dict(source="shore", fieldsite=site)
                m.generate({"seed": str(n), "campaign": {}}, "F4", s, site)
                m.validate(s)
                got.add(s["mineral"]["name"])
            self.assertEqual(got, set(m.POOLS[site]))

    def test_starry_geode_survives_sale_redeem_and_gift(self):
        g = shop.new_game("17", "long")
        shop.act(g, "dispatch", "mist")
        shop.act(g, "advance", days=7)
        shop.act(g, "resolve", "survey", choice="A")
        shop.act(g, "advance", days=7)
        self.assertNotIn("九眼星夜", render(shop.view(g)))
        self.assertEqual(m.known(g), set())
        g = validate(unpack(pack(g)))
        shop.act(g, "open", "F4")
        self.assertIn("九眼星夜", render(read(g, "card", "F4")))
        self.assertIn("眼纹玛瑙", render(read(g, "book", None)))
        shop.act(g, "sell", "F4")
        self.assertIn("九眼星夜", render(read(g, "minerals", "mist")))
        shop.act(g, "redeem", "F4")
        shop.act(g, "inscribe", "F4", text="给你的小宇宙")
        shop.act(g, "send", "F4")
        g = validate(unpack(pack(g)))
        self.assertIn("九眼星夜", render(read(g, "papyrus", None)))
        self.assertIn("九眼星夜", render(read(g, "journal", None)))
        self.assertEqual(m.known(g), {"眼纹玛瑙"})

    def test_pair_credit_once_and_price(self):
        g = shop.new_game("7", "long")
        for cmd in ("assay", "buy", "open"):
            shop.act(g, cmd, "G1")
        s = g["stones"]["G1"]
        price = trade.value(s, shop.FACES)
        self.assertEqual(read(g, "workshop", "G1")["base"], price)
        shop.act(g, "keep", "G1")
        shop.act(g, "split", "G1")
        validate(unpack(pack(g)))
        self.assertEqual(len(list(m.revealed(g))), 1)
        self.assertEqual(len(enterprise.pieces(g)), 1)
        self.assertEqual(trade.value(g["stones"]["G1b"], shop.FACES), price // 3)
        self.assertIn("堡垒玛瑙", render(read(g, "card", "G1b")))

    def test_assay_fixed_fee_no_reroll_no_spoilers(self):
        with TemporaryDirectory() as tmp:
            def cli(cmd):
                return run(parser().parse_args(["--save", tmp + "/s", *cmd.split()]))
            cli("new --seed 6")
            self.assertEqual(cli("status")["warnings"], [])
            result = cli("assay G1 --request-id check")
            self.assertEqual(result["assays"], {"G1": "货签不实"})
            self.assertEqual(result["cash"], 3000-m.ASSAY_FEE)
            self.assertEqual(result["day"], 1)
            self.assertEqual(cli("assay G1 --request-id check"), result)
            with self.assertRaises(ValueError):
                cli("assay G1")
            self.assertEqual(cli("status")["cash"], result["cash"])
            raw = cli("buy G1")["stock"][0]
            self.assertNotIn("fake", raw)
            self.assertEqual(raw["assay"], "货签不实")
            self.assertIn("复检不符", render(cli("open G1")))
            self.assertIn("验货簿", render(cli("minerals")))
            self.assertIn("已录 0 种", render(cli("minerals")))

    def test_fake_has_no_shortcut_to_natural_prices(self):
        # 旧拍卖测试的那批问题货。
        g = shop.new_game("onward", "long")
        shop.act(g, "batch", days=7)
        shop.act(g, "buy", "G6")
        self.assertNotIn("fake", shop.item(g, "G6"))
        shop.act(g, "open", "G6")
        s = g["stones"]["G6"]
        self.assertIn(s["fake"], m.FAKES)
        self.assertNotIn("auction G6", shop.actions(g))
        self.assertFalse(trade.fits(s, dict(style="natural")))
        self.assertFalse(any("G6" in c for c in read(g, "board", None)["commands"]))
        for cmd, opts in (("list", {"price": 250}), ("cut", {"method": "ball"}),
                          ("auction", {}), ("deliver", {})):
            with self.assertRaises(ValueError):
                shop.act(g, cmd, "G6", **opts)
        shop.act(g, "keep", "G6")
        self.assertFalse(enterprise.pieces(g))
        for cmd in ("show", "split"):
            with self.assertRaises(ValueError):
                shop.act(g, cmd, "G6")
        shop.act(g, "release", "G6", unlock=True)
        shop.act(g, "sell", "G6")
        self.assertEqual(s["sold_for"], m.FAKES[s["fake"]][1])
        self.assertIn("问题货", render(read(g, "card", "G6")))
        self.assertIn("问题货", render(read(g, "journal", None)))
        validate(g)

    def test_screen_can_miss_and_false_alarm(self):
        results = set()
        for n in range(120):
            g = shop.new_game(str(n), "long")
            shop.act(g, "scout", "G1")
            flag = "G1" in shop.view(g)["warnings"]
            shop.act(g, "assay", "G1")
            shop.act(g, "buy", "G1")
            self.assertEqual(flag, g["stones"]["G1"]["warning"])
            shop.act(g, "open", "G1")
            fake = "fake" in g["stones"]["G1"]
            self.assertEqual(fake, g["campaign"]["assays"]["G1"] == "货签不实")
            results.add((flag, fake))
        self.assertEqual(len(results), 4)

    def test_legacy_lots_and_shop_unchanged(self):
        for mode in ("shop", "long"):
            g = shop.new_game("6", mode)
            g["stones"]["G1"] = shop.market(g)["G1"]
            shop.act(g, "open", "G1")
            self.assertNotIn("fake", g["stones"]["G1"])
            self.assertNotIn("mineral", g["stones"]["G1"])
            validate(g)
            if mode == "shop":
                with self.assertRaises(ValueError):
                    shop.act(g, "assay", "G2")
                with self.assertRaises(ValueError):
                    read(g, "minerals", None)

    def test_blind_entrypoint(self):
        path = Path(__file__).resolve().parents[1] / "blind.py"
        with TemporaryDirectory() as d:
            def cli(cmd):
                return subprocess.check_output([sys.executable, "-I", str(path), *cmd.split()], cwd=d, text=True)
            cli("new --seed 6")
            self.assertIn("货签不实", cli("assay G1"))
            cli("buy G1")
            self.assertIn("问题货", cli("open G1"))
            self.assertIn("验货簿", cli("minerals"))

    def test_exhibit_counts_species_once_and_favors_theme(self):
        g = shop.new_game("7", "long")
        for i, style in enumerate(("wand", "natural", "ball")):
            s = dict(state="kept", fieldsite=str(i), grade=0, mineral=dict(name="萤石"))
            if style != "natural":
                s["finish"] = dict(style=style)
            g["stones"][str(i)] = s
        self.assertEqual(enterprise.pieces(g), {"萤石": "natural"})
        g["campaign"]["buildings"].append("gallery")
        self.assertNotIn("exhibit", enterprise.actions(g))

    def test_catalogue_does_not_tease_unseen_items(self):
        g = shop.new_game("0", "long")
        for screen in ("book", "cabinet", "minerals", "map"):
            self.assertNotRegex(render(read(g, screen, None)), r"[0-9]+/[0-9]+")
        self.assertNotIn("暗语", render(read(g, "minerals", None)))
        shop.act(g, "buy", "G1")
        shop.act(g, "open", "G1")
        page = render(read(g, "minerals", None))
        self.assertIn("祖母绿", page)
        self.assertNotIn("陨石", page)
        self.assertNotRegex(page, r"[0-9]+/[0-9]+")

    def test_specialist_contract_locks_price_and_rotates(self):
        g = shop.new_game("4", "long")
        self.assertNotIn("W1C", trade.offers(g))
        shop.act(g, "buy", "G1")
        shop.act(g, "open", "G1")
        shop.act(g, "batch", days=7)
        o = trade.offers(g)["W2C"]
        s = g["stones"]["G1"]
        price = trade.value(s, shop.FACES)
        self.assertTrue(trade.fits(s, o))
        self.assertEqual(trade.payout(s, o, shop.FACES), 3 * price + 120)
        self.assertFalse(trade.fits(dict(s, half="左"), o))
        self.assertFalse(trade.fits(dict(s, finish={"style": "wand"}), o))
        self.assertIn("日光石", render(read(g, "board", None)))
        shop.act(g, "accept", "W2C")
        self.assertEqual(trade.offers(validate(unpack(pack(g))))["W2C"], o)
        shop.act(g, "deliver", "G1")
        self.assertIn(trade.current(g)["state"], ("已交付", "买家反悔"))
        shop.act(g, "batch", days=7)
        self.assertNotIn("W3C", trade.offers(g))

    def test_rough_price_is_not_a_guarantee(self):
        grades = {k: set() for k in shop.ROUGH}
        for seed in range(350):
            g = shop.new_game(str(seed), "long")
            s = shop.market(g)["G3"]
            self.assertNotIn("空响", s["skin"])
            if not m.fake(g, "G3"):
                grades[s["price"]].add(s["grade"])
        for group in grades.values():
            self.assertTrue({0, 5} <= group)
        g["campaign"].pop("catalog_version")
        self.assertEqual(shop.market(g)["G3"], shop.lot(g, "G3", "market"))

    def test_vein_sets_match_species(self):
        for name, groups in m.ASSOCIATIONS.items():
            self.assertEqual(set(m.SPECS[name].neighbors), set().union(*groups.values()))
