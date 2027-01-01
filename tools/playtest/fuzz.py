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
    acts = [a for a in shop.actions if a not in ("board", "map", "book", "crew", "plans", "journal", "cabinet")]
    if not any(a.startswith("dispatch") for a in acts):
        acts += ["dispatch " + k for k in shop.sailing()]
    if shop.long and shop.data["phase"] == "shop" and not shop.data.get("pending") and not shop.data.get("return_day"):
        acts += ["lead " + n for n in ("Hazel", "Oliver") if n != shop.data.get("lead")][:1]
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


def finish(shop, problems, where, turns=3):
    """只做最省事的事，看能不能把这一局走完。长线没有终局，改看能不能连翻 turns 季。"""
    turned = 0
    for _ in range(FINISH_LIMIT):
        if shop.over or turned >= turns:
            return True
        acts = shop.actions
        d = shop.data
        if "next" in acts:
            line = "next"
            turned += 1
        elif d["phase"] == "end":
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


ENTRY = ("wake", "snow", "stairs", "scroll", "barque")


def walk(seed, steps, lean=None, scenario=None):
    """lean 给某类动作加权：'spring' 偏向续租开春，'trips' 偏向出门。"""
    rng = rng_for(seed, f"fuzz/{lean}")
    shop = Shop(f"fuzz/{lean}/{seed}", scenario=scenario)
    myth = None
    if lean == "rich":
        fund(shop, 40000)
    problems = collections.defaultdict(list)
    used = collections.Counter()
    where = f"种子 fuzz/{lean}/{seed}"
    try:
        for _ in range(steps):
            if shop.over:
                break
            if myth is None and shop.data.get("pending") in ENTRY:
                myth = (shop.data["season"], shop.data["day"], shop.steps)
            acts = menu(shop)
            if not acts:
                problems["卡住：菜单是空的"].append(f"{where} @ {shop.when()} phase={shop.data['phase']}")
                break
            prefer = []
            if lean == "spring":
                prefer = [a for a in acts if a in ("renew", "spring", "next", "close", "batch --days 7")]
            elif lean == "trips":
                prefer = [a for a in acts if a.startswith(("dispatch", "resolve", "advance"))]
            elif lean == "rich":
                prefer = [a for a in acts if a.startswith(("deed", "renew", "spring", "redeem", "dispatch", "resolve",
                                                           "close", "batch", "hire", "cut", "deliver", "build",
                                                           "exhibit", "auction", "next", "lead"))]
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
                if action.startswith(("cut ", "lead ")):
                    continue  # cut 和 lead 是这里替玩家补的，不在菜单上，被拒不算毛病
                problems["菜单上有却被拒绝"].append(f"{where} @ {shop.when()}: {line} → {err}")
            except Exception as err:  # noqa: BLE001 复核要的就是把意外抓出来
                problems[f"崩溃 {type(err).__name__}"].append(f"{where} @ {shop.when()}: {line} → {err}")
                break
            check_books(shop, problems, where)
        reached = (shop.data["season"], shop.data["phase"])
        done = finish(shop, problems, where)
        check_books(shop, problems, where)
        return dict(problems=problems, used=used, reached=reached, done=done, myth=myth,
                    final=(shop.data["season"], shop.data["phase"]), steps=shop.steps)
    finally:
        shop.close()


def run(seeds=60, steps=160, scenario=None):
    total = collections.defaultdict(list)
    used = collections.Counter()
    finals = collections.Counter()
    myths = []
    games = 0
    for lean in (None, "spring", "trips", "keep", "rich"):
        for seed in range(seeds):
            out = walk(seed, steps, lean, scenario)
            games += 1
            if out["myth"]:
                myths.append((lean, *out["myth"]))
            used.update(out["used"])
            finals[out["final"]] += 1
            for kind, items in out["problems"].items():
                total[kind] += items
    return dict(games=games, problems=total, used=used, finals=finals, myths=myths)


def dump(folder, count, steps=220):
    """用当前这份代码随机玩到半路，把存档留在 folder 里，给另一版代码接着玩。"""
    import shutil
    folder.mkdir(parents=True, exist_ok=True)
    made = 0
    for seed in range(count):
        rng = rng_for(seed, "dump")
        shop = Shop(f"dump/{seed}")
        stop = rng.randrange(5, steps)
        try:
            for _ in range(stop):
                if shop.over:
                    break
                acts = menu(shop)
                prefer = [a for a in acts if a.startswith(("dispatch", "renew", "spring", "resolve", "keep", "hire", "list"))]
                action = rng.choice(prefer if prefer and rng.random() < 0.5 else acts)
                line, extra = complete(action, shop, rng)
                try:
                    shop.do(line, *extra)
                except ValueError:
                    pass
            g = shop.raw()
            tag = f"{seed:03d}-{shop.data['season']}{shop.data['day']:02d}-{shop.data['phase']}" \
                  f"{'-away' if g.get('trip') else ''}{'-call' if g.get('pending') else ''}"
            shutil.copy(shop.save, folder / f"{tag}.json")
            made += 1
        finally:
            shop.close()
    return made


def resume(folder):
    """接着 folder 里别的版本留下的存档玩：先乱按一阵，再收尾。"""
    problems = collections.defaultdict(list)
    states = collections.Counter()
    files = sorted(folder.glob("*.json"))
    for path in files:
        where = f"旧档 {path.name}"
        try:
            shop = Shop.resume(path)
        except Exception as err:  # noqa: BLE001
            problems[f"旧档读不进来 {type(err).__name__}"].append(f"{where}: {err}")
            continue
        try:
            states["-".join(path.stem.split("-")[2:])] += 1
            rng = rng_for(path.name, "resume")
            before = shop.raw()
            for _ in range(40):
                if shop.over:
                    break
                acts = menu(shop)
                if not acts:
                    problems["卡住：菜单是空的"].append(f"{where} @ {shop.when()}")
                    break
                action = rng.choice(acts)
                line, extra = complete(action, shop, rng)
                try:
                    shop.do(line, *extra)
                except ValueError as err:
                    if not action.startswith(("cut ", "lead ")):
                        problems["菜单上有却被拒绝"].append(f"{where} @ {shop.when()}: {line} → {err}")
                except Exception as err:  # noqa: BLE001
                    problems[f"崩溃 {type(err).__name__}"].append(f"{where} @ {shop.when()}: {line} → {err}")
                    break
                check_books(shop, problems, where)
            if before.get("trip") and shop.raw().get("trip") and shop.over:
                problems["旧档的考察队到终局还没回来"].append(where)
            finish(shop, problems, where)
            if shop.raw().get("trip") and shop.over:
                problems["旧档的考察队到终局还没回来"].append(where)
        finally:
            shop.close()
    return dict(files=len(files), problems=problems, states=states)


if __name__ == "__main__":
    import sys
    from pathlib import Path
    if len(sys.argv) >= 3 and sys.argv[1] == "dump":
        print("留下存档", dump(Path(sys.argv[2]), int(sys.argv[3]) if len(sys.argv) > 3 else 60))
        raise SystemExit
    if len(sys.argv) >= 3 and sys.argv[1] == "resume":
        out = resume(Path(sys.argv[2]))
        print("旧档", out["files"], dict(out["states"]))
        for kind, items in out["problems"].items():
            print(f"\n【{kind}】{len(items)} 次")
            for line in items[:6]:
                print("  ", line[:260])
        if not out["problems"]:
            print("没有发现问题。")
        raise SystemExit
    out = run(int(sys.argv[1]) if len(sys.argv) > 1 else 60, int(sys.argv[2]) if len(sys.argv) > 2 else 160,
              sys.argv[3] if len(sys.argv) > 3 else None)
    print("局数", out["games"], "终点", dict(out["finals"]))
    print("用到的命令", dict(out["used"].most_common()))
    for kind, items in out["problems"].items():
        print(f"\n【{kind}】{len(items)} 次")
        for line in items[:5]:
            print("  ", line[:240])
    if not out["problems"]:
        print("没有发现问题。")
