"""一家什么都做的店连开好几年。看的是长线运营：

钱会不会越滚越多没处花、内容多久见底、存档和每条命令会不会越来越慢。
"""
from __future__ import annotations

import re
import statistics
import time

from long_policies import run_long


def probe(seed=0, seasons=24, style="mogul"):
    rows = []
    clock = {"t": time.time(), "steps": 0}

    def each(shop, info):
        now = time.time()
        steps = shop.steps - clock["steps"]
        g = shop.raw()
        c = g["campaign"]

        def shown(cmd):
            try:
                m = re.search(r"已录 (\d+) 种", shop.do(cmd)[cmd][0])
                return int(m.group(1)) if m else 0
            except (ValueError, KeyError):
                return 0
        t0 = time.time()
        for _ in range(5):
            shop.do("status")
        read_ms = (time.time() - t0) / 5 * 1000
        named = sum("「" in str(s.get("mineral", {}).get("title", "")) or bool(s.get("mineral", {}).get("secret"))
                    for s in g["stones"].values())
        rows.append(dict(
            season=info["seasons"][-1][0], cash=info["seasons"][-1][1], steps=steps,
            ms=round((now - clock["t"]) / max(1, steps) * 1000, 1), read_ms=round(read_ms, 1),
            bytes=shop.save.stat().st_size, ledger=len(g["ledger"]), stones=len(g["stones"]),
            journal=len(g["journal"]), sites=len(c["records"]),
            wonders=sum(bool(r.get("wonder")) for r in c["records"].values()),
            cabinet=shown("cabinet"), minerals=shown("minerals"), named=named,
            stories=len(c["stories"]), buildings=list(c["buildings"]),
            deed=g.get("lease") == "deed", kept=sum(s["state"] == "kept" for s in g["stones"].values())))
        clock.update(t=time.time(), steps=shop.steps)

    info = run_long(seed, style, seasons=seasons, myth="deep", each_season=each)
    return rows, info


if __name__ == "__main__":
    rows, info = probe()
    for r in rows:
        print(r["season"], "现金", r["cash"], "| 每步", r["ms"], "ms | 存档", r["bytes"] // 1024, "KB | 流水", r["ledger"],
              "石头", r["stones"], "| 站", r["sites"], "奇观", r["wonders"], "百物", r["cabinet"], "矿种", r["minerals"],
              "故事", r["stories"], "| 扩建", "".join(b[0] for b in r["buildings"]), "房契" if r["deed"] else "")
    print("拒绝", info["refused"])
