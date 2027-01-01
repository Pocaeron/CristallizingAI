"""旧港集市：小料、大料、问题货、初筛和验货，各值多少。

每个种子开一家新店，把第一周集市上的三块都记下来：标价、货线、是不是问题货、
Iris 初筛怎么说、商会验货怎么说、敲开以后柜台报多少。每块石头各用一家新店，互不影响。
"""
from __future__ import annotations

import collections
import statistics

from harness import Refused, Shop


def sample(seeds):
    rows = []
    for seed in range(seeds):
        probe = Shop(f"market/{seed}")
        keys = list(probe.data["market"])
        probe.close()
        for key in keys:
            shop = Shop(f"market/{seed}")
            try:
                price, skin = shop.data["market"][key]
                row = dict(seed=seed, key=key, price=price, big="大料" in skin)
                if f"scout {key}" in shop.do("board").get("commands", []):
                    shop.try_do(f"scout {key}")
                    row["scout"] = next((n for n in shop.data["notes"] if key in n), "")
                shop.try_do(f"assay {key}")
                row["assay"] = next((n for n in shop.data["notes"] if key in n), "")
                shop.try_do(f"buy {key}")
                shop.try_do(f"open {key}")
                row["opened"] = " ".join(shop.data["notes"])[:160]
                stock = next((r for r in shop.data.get("stock", []) if r["id"] == key), None)
                row["offer"] = stock.get("offer", 0) if stock else 0
                row["sellable"] = f"sell {key}" in shop.actions
                row["state"] = stock["state"] if stock else "gone"
            except Refused as err:
                row["error"] = str(err)
            finally:
                shop.close()
            rows.append(row)
    return rows


def summary(rows):
    out = {}
    for big in (False, True):
        part = [r for r in rows if r["big"] == big and "offer" in r]
        if not part:
            continue
        net = [r["offer"] - r["price"] - 20 for r in part]
        out["大料" if big else "小料"] = dict(
            n=len(part), price=round(statistics.mean(r["price"] for r in part)),
            offer=round(statistics.mean(r["offer"] for r in part)), net=round(statistics.mean(net)),
            lose=sum(n < 0 for n in net), worst=min(net), best=max(net),
            median=round(statistics.median(net)))
    return out


if __name__ == "__main__":
    rows = sample(60)
    for r in rows[:9]:
        print(r)
    print(summary(rows))
    print(collections.Counter(r.get("assay", "")[-14:] for r in rows).most_common(6))
    print(collections.Counter(r.get("scout", "")[-16:] for r in rows).most_common(8))
