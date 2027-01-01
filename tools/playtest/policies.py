"""几种店主。都只看屏幕上有的东西来做决定，回电报时例外（见 oracle）。

idle      只整理旧标本。兜底线，看房租和工钱的关系。
homebody  不出海。集市、委托、寄售、雇人都用，钱不够就整理。
greedy    homebody 加上所有去得了的远门，故事里一律拿值钱的，带回来的全卖。
fogfarm   homebody 加上反复去雾湾岛，看家门口那条线能不能当提款机。
"""
from __future__ import annotations

import itertools

from harness import Refused, Shop

STOP = 900


# ---- 回电报。复核机器人可以偷看明文存档，这样量出来的是上限。 ----

def oracle(shop, deep=False):
    """返回当前电报的选项。deep=False 拿钱，deep=True 把故事走到底。"""
    p = shop.data["pending"]
    g = shop.raw()
    if p == "tide":
        return "B" if deep else "A"
    if p == "wake":
        return "B" if deep else "A"
    if p in ("eye", "reef"):
        return "B" if p == "reef" else "A"
    if p == "loom":
        return "B"
    if p in ("snow", "stairs", "scroll", "barque"):
        return "B"
    if p == "well":
        return "A"
    if p == "rune":
        frost = g["frost"]
        return "ABC"[frost["options"].index(frost["answer"])]
    if p == "dawn":
        return "B" if deep else "A"
    if p in ("water1", "water2"):
        return "B"
    if p == "harvest":
        return "B"
    if p.startswith("leaf"):
        try:
            from cristallizing import shanhai
            book = g["atlas"]
            return "ABC"[shanhai.candidates(g).index(book["route"][len(book["pages"])])]
        except Exception:
            return "A"
    if p.startswith("trace"):
        try:
            from cristallizing import shanhai
            book = g["atlas"]
            values = [shanhai.BOOK[i].value for i in book["route"]]
            return "A" if shanhai.TRACES.index(p) == values.index(max(values)) else "B"
        except Exception:
            return "B"
    if p == "fold":
        return "A" if deep else "B"
    if p in ("lapis", "carnelian", "turquoise"):
        try:
            from cristallizing import egypt
            i = egypt.SCALES.index(p)
            weights = [w for _, w in egypt.WEIGHTS[i:]]
            for combo in itertools.product((1, -1, 0), repeat=len(weights)):
                if g["scale"]["delta"] + sum(a * b for a, b in zip(combo, weights)) == 0:
                    return {1: "A", -1: "B", 0: "C"}[combo[0]]
        except Exception:
            pass
        return "C"
    if p == "rewind":
        return "B"
    if p == "sunrise":
        return "B" if deep else "A"
    return "A"


def answer(shop, deep=False):
    p = shop.data["pending"]
    choice = oracle(shop, deep)
    for pick in (choice, "A", "B", "C"):
        if f"resolve {p} --choice {pick}" in shop.actions:
            return shop.try_do(f"resolve {p} --choice {pick}")
    raise Refused(f"电报 {p} 没有可回的选项：{shop.actions}")


# ---- 店里的日常 ----

def base_value(row, percent):
    return round(row["offer"] * 100 / percent) if "offer" in row else 0


def season_end(shop, keep_all=False):
    """最后一晚：清货，能续就续，能买就买，然后打烊。"""
    acts = shop.actions
    if not keep_all:
        for a in acts:
            if a.startswith("release ") or a.startswith("sell "):
                return shop.try_do(a)
    if "deed" in acts and shop.data["season"] == "春":
        return shop.try_do("deed")
    if "renew" in acts:
        return shop.try_do("renew")
    if "deed" in acts:
        return shop.try_do("deed")
    return shop.try_do("close")


def run_shop(seed, style="homebody", seasons=2, deep=False):
    shop = Shop(f"{style}/{seed}")
    info = dict(style=style, seed=seed, trips=[], refused=[], hired=0)
    while not shop.over and shop.steps < STOP:
        d = shop.data
        acts = shop.actions
        try:
            if d["phase"] == "end":
                if seasons < 2:
                    break
                shop.try_do("spring")
                continue
            if d.get("pending"):
                answer(shop, deep)
                continue
            if d["phase"] == "closing":
                season_end(shop)
                continue
            if style == "idle":
                shop.try_do("batch --days 7" if "batch --days 7" in acts else "work")
                continue
            board = shop.do("board")
            cmds = board.get("commands", [])
            percent = shop.do("journal").get("next_percent", 100)
            day = d["day"]
            if "hire Iris --season" in cmds and d["cash"] >= 270 + 300:
                shop.try_do("hire Iris --season")
                info["hired"] += 1
                continue
            week_a = next((c for c in cmds if c.startswith("accept ") and c.endswith("A")), None)
            if week_a:
                shop.try_do(week_a)
                continue
            # 旅途带回的东西一律放回柜台卖掉
            loose = next((a for a in acts if a.startswith("release ")), None)
            if loose and style in ("greedy", "fogfarm"):
                shop.try_do(loose)
                continue
            deliver = next((c for c in cmds if c.startswith("deliver ")), None)
            if deliver:
                shop.try_do(deliver)
                continue
            stock = d.get("stock", [])
            opened = [r for r in stock if r["state"] == "open"]
            listed = [r for r in opened if "ask" in r]
            free = [r for r in opened if "ask" not in r]
            can_list = {c.split()[1] for c in cmds if c.startswith("list ")}
            if free and not listed:
                best = max(free, key=lambda r: base_value(r, percent))
                if best["id"] in can_list:
                    shop.try_do(f"list {best['id']} --price {max(1, base_value(best, percent))}")
                    continue
            dump = next((r for r in free if f"sell {r['id']}" in acts
                         and (day >= 27 or (percent == 100 and base_value(r, percent) <= 600))), None)
            if dump:
                shop.try_do(f"sell {dump['id']}")
                continue
            raw = next((a for a in acts if a.startswith("open ")), None)
            if raw:
                shop.try_do(raw)
                continue
            if style in ("greedy", "fogfarm"):
                routes = [r for r in d.get("routes", [])]
                if style == "fogfarm":
                    want = ["dispatch"] if "dispatch" in acts else []
                else:
                    far = sorted((r for r in routes if r[0] != "mist"), key=lambda r: r[2])
                    want = [f"dispatch {r[0]}" for r in far if f"dispatch {r[0]}" in acts and d["cash"] >= r[3] + 350]
                if want:
                    shop.try_do(want[0])
                    info["trips"].append((want[0], shop.when()))
                    continue
            scouts = d.get("scouts", {})
            pick = next((k for k, (price, skin) in d.get("market", {}).items()
                         if scouts.get(k) is True and "空响" in skin and d["cash"] >= price + 260
                         and f"buy {k}" in acts and day <= 26), None)
            if pick:
                shop.try_do(f"buy {pick}")
                continue
            shop.try_do("work" if "work" in acts else "advance --days 1")
        except Refused as err:
            info["refused"].append(str(err))
            break
    final = shop.data
    ledger = shop.ledger() if final else []
    g = shop.raw()
    info.update(cash=final["cash"], lease=g.get("lease"), steps=shop.steps, season=final["season"],
                day=final["day"], phase=final["phase"], visited=g.get("visited", []),
                kept=sum(s["state"] == "kept" for s in g["stones"].values()), ledger=ledger, log=shop.log)
    shop.close()
    return info
