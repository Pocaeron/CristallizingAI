"""乱按。找三种毛病：菜单上有却做不了、卡住走不下去、账对不上。

每一局先随机按若干步，再换成一个只会往前走的「收尾店主」。
收尾店主走不到终局，就算卡档。
"""
from __future__ import annotations

import collections

from harness import Refused, Shop, complete, rng_for

FINISH_LIMIT = 400


def menu(shop):
    """柜台上的可选动作加上委托板上的命令。"""
    acts = [a for a in shop.actions if a not in ("board",)]
    if shop.data["phase"] in ("shop", "closing") and not shop.data.get("pending"):
        try:
            acts += shop.do("board").get("commands", [])
        except ValueError:
            pass
    # 委托板只列 workshop，动刀要玩家自己敲 cut。这里替他补上。
    acts += ["cut " + a.split()[1] for a in acts if a.startswith("workshop ")]
    return list(dict.fromkeys(a for a in acts if not a.startswith("workshop ")))


def check_books(shop, problems, where):
    g = shop.raw()
    total = sum(n for _, n, _ in g["ledger"])
    if g["cash"] != total:
        problems["账不平"].append(f"{where}: 现金 {g['cash']}，流水合计 {total}")
    days = [d for d, _, _ in g["ledger"]]
    if days != sorted(days):
        problems["流水日期倒退"].append(where)
    kept_display = g.get("display")
    if kept_display and g["stones"].get(kept_display, {}).get("state") != "kept":
        problems["展柜里不是私藏"].append(f"{where}: {kept_display}")
    for key, stone in g["stones"].items():
        if stone.get("ask") and stone["state"] != "open":
            problems["挂牌的不在柜台"].append(f"{where}: {key}")


def finish(shop, problems, where):
    """只做最省事的事，看能不能把这一局走完。"""
    for _ in range(FINISH_LIMIT):
        if shop.over:
            return True
        acts = shop.actions
        d = shop.data
        if d["phase"] == "end":
            line = "spring"
        elif d.get("pending"):
            line = next((a for a in acts if a.startswith("resolve ")), None)
        elif "close" in acts:
            line = "renew" if "renew" in acts else "close"
        elif "batch --days 7" in acts:
            line = "batch --days 7"
        elif "work" in acts:
            line = "work"
        elif "advance --days 1" in acts:
            line = "advance --days 1"
        else:
            line = None
        if line is None:
            problems["卡住：没有能往前走的动作"].append(
                f"{where} @ {shop.when()} phase={d['phase']} pending={d.get('pending')} 可选={acts}")
            return False
        try:
            shop.do(line)
        except ValueError as err:
            problems["收尾时被拒绝"].append(f"{where} @ {shop.when()}: {line} → {err}")
            return False
    problems["卡住：四百步走不完"].append(f"{where} @ {shop.when()}")
    return False


def fund(shop, amount):
    """直接往明文存档里拨款，用来走到平常够不着的地方（房契、赎回）。"""
    import json
    g = shop.raw()
    g["cash"] += amount
    g["ledger"].append([g["day"], amount, "复核拨款"])
    shop.save.write_text(json.dumps(g, ensure_ascii=False), encoding="utf-8")
    shop.data = shop.do("status")


def walk(seed, steps, lean=None):
    """lean 给某类动作加权：'spring' 偏向续租开春，'trips' 偏向出门。"""
    rng = rng_for(seed, f"fuzz/{lean}")
    shop = Shop(f"fuzz/{lean}/{seed}")
    if lean == "rich":
        fund(shop, 40000)
    problems = collections.defaultdict(list)
    used = collections.Counter()
    where = f"种子 fuzz/{lean}/{seed}"
    try:
        for _ in range(steps):
            if shop.over:
                break
            acts = menu(shop)
            if not acts:
                problems["卡住：菜单是空的"].append(f"{where} @ {shop.when()} phase={shop.data['phase']}")
                break
            prefer = []
            if lean == "spring":
                prefer = [a for a in acts if a in ("renew", "spring", "close", "batch --days 7")]
            elif lean == "trips":
                prefer = [a for a in acts if a.startswith(("dispatch", "resolve", "advance"))]
            elif lean == "rich":
                prefer = [a for a in acts if a.startswith(("deed", "renew", "spring", "redeem", "dispatch", "resolve",
                                                           "close", "batch", "hire", "cut", "deliver"))]
            elif lean == "keep":
                prefer = [a for a in acts if a.startswith(("keep", "split", "send", "inscribe", "show", "hide",
                                                           "open", "buy", "redeem", "sell", "cut", "list"))]
            pool = prefer if prefer and rng.random() < 0.7 else acts
            action = rng.choice(pool)
            line, extra = complete(action, shop, rng)
            used[action.split()[0]] += 1
            try:
                shop.do(line, *extra)
            except ValueError as err:
                if action.startswith("cut "):
                    continue  # cut 是这里替玩家补的，不在菜单上，被拒不算毛病
                problems["菜单上有却被拒绝"].append(f"{where} @ {shop.when()}: {line} → {err}")
            except Exception as err:  # noqa: BLE001 复核要的就是把意外抓出来
                problems[f"崩溃 {type(err).__name__}"].append(f"{where} @ {shop.when()}: {line} → {err}")
                break
            check_books(shop, problems, where)
        reached = (shop.data["season"], shop.data["phase"])
        done = finish(shop, problems, where)
        check_books(shop, problems, where)
        return dict(problems=problems, used=used, reached=reached, done=done,
                    final=(shop.data["season"], shop.data["phase"]), steps=shop.steps)
    finally:
        shop.close()


def run(seeds=60, steps=160):
    total = collections.defaultdict(list)
    used = collections.Counter()
    finals = collections.Counter()
    games = 0
    for lean in (None, "spring", "trips", "keep", "rich"):
        for seed in range(seeds):
            out = walk(seed, steps, lean)
            games += 1
            used.update(out["used"])
            finals[out["final"]] += 1
            for kind, items in out["problems"].items():
                total[kind] += items
    return dict(games=games, problems=total, used=used, finals=finals)


if __name__ == "__main__":
    out = run()
    print("局数", out["games"], "终点", dict(out["finals"]))
    print("用到的命令", dict(out["used"].most_common()))
    for kind, items in out["problems"].items():
        print(f"\n【{kind}】{len(items)} 次")
        for line in items[:5]:
            print("  ", line[:240])
    if not out["problems"]:
        print("没有发现问题。")
