"""固定站点重复取样，以开石现卖周转。对比换站与高价毛料，不读取隐藏品级。"""
from pathlib import Path
from statistics import median
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from cristallizing import expeditions, shop
from cristallizing.__main__ import validate


def run(seed, site, method="A"):
    g = shop.new_game(str(seed), "long")
    peak, low, count, spring = g["cash"], g["cash"], 0, None
    for _ in range(800):
        low, peak = min(low, g["cash"]), max(peak, g["cash"])
        g["notes"].clear()
        if g["day"] == 84 and g["phase"] == "closing":
            spring = peak
        if g["day"] == 112 and g["phase"] == "closing":
            return validate(g)["cash"], low, peak, count, spring
        if g["phase"] == "closing":
            shop.act(g, "next")
        elif g["pending"]:
            shop.act(g, "resolve", "survey", choice=method)
        elif (stone := next((k for k, s in g["stones"].items() if s["state"] in ("raw", "open")), None)):
            cmd = "open" if g["stones"][stone]["state"] == "raw" and g["cash"] >= 20 else "sell"
            shop.act(g, cmd, stone)
        elif site == "rough":
            opts = [(s["price"], k) for k, s in shop.market(g).items() if s["price"] <= g["cash"]]
            if opts:
                shop.act(g, "buy", max(opts)[1])
                count += 1
            else:
                shop.act(g, "batch", days=7)
        elif site in shop.routes(g) and g["cash"] >= expeditions.fare(g, site) + (240 if method == "C" else 0):
            shop.act(g, "dispatch", site)
            count += 1
        else:
            shop.act(g, "batch", days=7)
    raise AssertionError((seed, site))


if __name__ == "__main__":
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 30
    print("固定路线 | 年末中位数 | 负债 | 春末前达到房款 | 全年达到房款 | 趟数中位数")
    for arg in sys.argv[2:] or list(expeditions.STATIONS) + ["rough"]:
        cash, low, peak, count, spring = zip(*(run(i, *arg.split("/")) for i in range(n)))
        print(arg, median(cash), sum(x < 0 for x in low), sum(x >= 15000 for x in spring),
              sum(x >= 15000 for x in peak), median(count), sep=" | ", flush=True)
