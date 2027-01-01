"""长线经济对照。每局一年，不读未开标本的品级，不授予资金。"""

import argparse
from collections import Counter
from pathlib import Path
from statistics import median
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from cristallizing import expeditions, shop, trade
from cristallizing.__main__ import validate


def play(seed, strategy):
    g = shop.new_game(str(seed), "long")
    counts = Counter()
    low = g["cash"]

    def do(cmd, key=None, **opts):
        nonlocal low
        counts[cmd] += 1
        g["notes"].clear()
        shop.act(g, cmd, key, **opts)
        low = min(low, g["cash"])

    while g["day"] <= 112:
        if sum(counts.values()) > 800:
            raise AssertionError((strategy, seed, g["day"]))
        if g["pending"]:
            choice = "A"
            if g["pending"] == "survey":
                choice = strategy if strategy in "ABCD" else "A"
                if choice == "C" and g["cash"] < 240:
                    choice = "A"
            do("resolve", g["pending"], choice=choice)
            continue
        if g["phase"] == "closing":
            if g["day"] == 112:
                break
            do("next")
            continue
        if strategy == "work":
            do("batch", days=7)
            continue
        stock = [(k, s) for k, s in g["stones"].items() if s["state"] in ("raw", "open")]
        if stock:
            k, s = stock[0]
            if s["state"] == "raw" and g["cash"] >= 20:
                do("open", k)
            elif (strategy == "shop" and not trade.current(g)
                  and trade.fits(s, next(iter(trade.offers(g).values())))
                  and shop.quote(g, s) < 1450):
                do("accept", next(iter(trade.offers(g))))
                do("deliver", k)
            else:
                do("sell", k)
            continue
        if strategy == "shop":
            lots = shop.market(g)
            options = [(s["price"], k) for k, s in lots.items()
                       if "空响" in s["skin"] and g["cash"] >= s["price"] + 20 + shop.rent(g)]
            if options:
                do("buy", min(options)[1])
            else:
                do("batch", days=7)
        elif g["trip"]:
            do("batch", days=7)
        else:
            site = list(expeditions.STATIONS)[counts["dispatch"] % len(expeditions.STATIONS)]
            reserve = 240 if strategy == "C" else 0
            if site in shop.routes(g) and g["cash"] >= expeditions.fare(g, site) + reserve:
                do("dispatch", site)
            else:
                do("batch", days=7)
    validate(g)
    return g["cash"], low, counts["dispatch"], sum(counts.values())


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--seeds", type=int, default=100)
    args = p.parse_args()
    if args.seeds < 1:
        p.error("至少一个种子")
    print("策略 | 年末现金中位数 | 曾负债局数 | 年末现金至少15000局数 | 出航中位数 | 动作中位数", flush=True)
    for strategy in ("work", "shop", "A", "B", "C", "D"):
        cash, lows, trips, calls = zip(*(play(i, strategy) for i in range(args.seeds)))
        print(strategy, median(cash), sum(x < 0 for x in lows), sum(x >= 15000 for x in cash),
              median(trips), median(calls), sep=" | ", flush=True)


if __name__ == "__main__":
    main()
