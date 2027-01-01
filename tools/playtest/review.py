"""独立试玩与数值复核。跑完写一份 Markdown。

用法（在仓库根目录）：
    python3 tools/playtest/review.py                 # 默认规模，约一两分钟
    python3 tools/playtest/review.py --seeds 200     # 加大样本
    python3 tools/playtest/review.py --out docs/playtest/某次复核.md

四个问题各有一节：不出海能否发展、五线独立可达、有没有稳定刷钱、跨季会不会卡档。
全程只走命令行；回电报和拨款时会读写明文存档，报告里标了出来。
"""
from __future__ import annotations

import argparse
import collections
import statistics
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import fuzz  # noqa: E402
from harness import ROOT, Refused, Shop  # noqa: E402
from policies import answer, run_shop  # noqa: E402

LINES = {"mist": "雾湾岛（隐藏航线）", "north": "北境", "egypt": "埃及", "andes": "安第斯", "shanhai": "南山古道"}


def pct(part, whole):
    return f"{round(100 * part / whole)}%" if whole else "–"


def med(values):
    values = list(values)
    return round(statistics.median(values)) if values else 0


def band(values):
    values = sorted(values)
    if not values:
        return "–"
    return f"{values[len(values) // 10]} – {values[len(values) * 9 // 10]}"


def git_head():
    try:
        return subprocess.run(["git", "-C", str(ROOT), "log", "-1", "--format=%h %s"], capture_output=True,
                              text=True, check=True).stdout.strip()
    except Exception:  # noqa: BLE001
        return "未知提交"


# ---------------------------------------------------------------- 经济

def bucket(reason):
    if reason.startswith(("成交", "卖出", "买入", "开石", "赎回")):
        return "石头买卖"
    if reason.startswith("逾期") or "订单" in reason:
        return "委托"
    if "整理" in reason:
        return "整理旧标本"
    if reason in ("周租", "春季租约", "买下铺面"):
        return "房租与铺面"
    if reason.startswith(("Finn", "租艇", "北境", "伊塔卡", "安装", "延期", "倒雨谷")):
        return "远门花费"
    if reason.startswith("Iris") or reason.endswith(("季约", "驻店")) or "工资" in reason:
        return "雇人"
    if "加工" in reason:
        return "工坊"
    if reason == "开店本金":
        return "本金"
    return "其他"


def economy(seeds):
    rows = {}
    for style in ("idle", "homebody", "greedy", "fogfarm"):
        runs = [run_shop(s, style) for s in range(seeds)]
        split = collections.defaultdict(list)
        for r in runs:
            sums = collections.Counter()
            for _, n, reason in r["ledger"]:
                sums[bucket(reason)] += n
            for key in ("石头买卖", "委托", "整理旧标本", "房租与铺面", "远门花费", "雇人", "工坊", "其他"):
                split[key].append(sums[key])
        worth = [r["cash"] + (15000 if r["lease"] == "deed" else 0) for r in runs]
        rows[style] = dict(
            worth=worth, steps=[r["steps"] for r in runs],
            spring=sum(r["season"] == "春" for r in runs), deed=sum(r["lease"] == "deed" for r in runs),
            visited=[len(r["visited"]) for r in runs], split={k: med(v) for k, v in split.items()},
            refused=[r["refused"][0] for r in runs if r["refused"]], n=len(runs),
            first_trip=[r["trips"][0][1] for r in runs if r["trips"]],
            trips=[len(r["trips"]) for r in runs], kept=[r["kept"] for r in runs])
    return rows


# ---------------------------------------------------------------- 五线

def reach_one(line, seed, anchor=True):
    shop = Shop(f"reach/{line}/{seed}")
    out = dict(line=line, started=False, finished=False, stages=[], low=shop.cash, note="")
    try:
        if line == "mist" and anchor:
            # 隐藏航线要店里先有一件舍不得卖的东西。
            key = next(iter(shop.data["market"]))
            for cmd in (f"buy {key}", f"open {key}", f"keep {key}"):
                shop.try_do(cmd)
        start_cash = shop.cash
        cmd = "dispatch" if line == "mist" else f"dispatch {line}"
        if cmd not in shop.actions:
            out["note"] = "开局第一天就派不出去"
            return out
        out["day_out"] = shop.when()
        shop.try_do(cmd)
        for _ in range(60):
            out["low"] = min(out["low"], shop.cash)
            d = shop.data
            if d.get("pending"):
                out["stages"].append(d["pending"])
                if d["pending"] != "tide":
                    out["started"] = True
                answer(shop, deep=True)
                continue
            if d["camera"] == "店内":
                break
            shop.try_do("advance --days 28")
        out["day_back"] = shop.when()
        out["spent"] = start_cash - shop.cash
        # 有的信物不是当场给的（种下去的要等几天）。回店后再过一周看看。
        for _ in range(7):
            if shop.data.get("pending"):
                answer(shop, deep=True)
            elif "work" in shop.actions:
                shop.try_do("work")
        g = shop.raw()
        relics = [k for k, s in g["stones"].items() if s["source"] not in ("market", "fog", "north", "andes", "shanhai", "egypt", "mist")]
        fantasy = [k for k in g["stones"] if k[0] in "MNUHE" and k[1:].isdigit()]
        out["finished"] = out["started"] and bool(fantasy or relics) or (out["started"] and any("·" in j for j in g["journal"][-2:]))
        out["relic"] = fantasy
        out["low"] = min(out["low"], shop.cash)
    except Refused as err:
        out["note"] = str(err)
    finally:
        shop.close()
    return out


def reach(seeds):
    table = {}
    for line in LINES:
        variants = [("有私藏", True), ("没有私藏", False)] if line == "mist" else [("", True)]
        for label, anchor in variants:
            runs = [reach_one(line, s, anchor) for s in range(seeds)]
            table[(line, label)] = dict(
                n=len(runs), started=sum(r["started"] for r in runs), finished=sum(bool(r.get("relic")) for r in runs),
                back=collections.Counter(r.get("day_back", "–") for r in runs).most_common(1)[0][0],
                spent=med(r.get("spent", 0) for r in runs), low=min(r["low"] for r in runs),
                notes=[r["note"] for r in runs if r["note"]][:2],
                stages=collections.Counter(tuple(r["stages"]) for r in runs).most_common(2))
    first = Shop("reach/routes")
    routes = {r[0]: (r[1], r[2], r[3]) for r in first.data.get("routes", [])}
    first.close()
    return table, routes


# ---------------------------------------------------------------- 刷钱

def overask(seeds):
    """同一块石头标高价寄售，看成交率和到手价。"""
    out = {}
    for mult in (1.0, 1.25, 1.5, 2.0, 3.0):
        sold, ratio, nights = 0, [], []
        tried = 0
        for seed in range(seeds):
            shop = Shop(f"ask/{seed}")
            try:
                key = next(iter(shop.data["market"]))
                shop.try_do(f"buy {key}")
                shop.try_do(f"open {key}")
                row = next(r for r in shop.data["stock"] if r["id"] == key)
                value = row.get("offer", 0)
                if value < 200:
                    continue
                tried += 1
                before = shop.cash
                shop.try_do(f"list {key} --price {int(value * mult)}")
                for night in range(1, 15):
                    shop.try_do("work")
                    if not any(r["id"] == key for r in shop.data.get("stock", [])):
                        got = next((n for _, n, why in reversed(shop.ledger()) if why == "成交 " + key), 0)
                        sold += 1
                        ratio.append(got / value)
                        nights.append(night)
                        break
            except (Refused, StopIteration):
                pass
            finally:
                shop.close()
        out[mult] = dict(tried=tried, sold=sold, ratio=round(statistics.mean(ratio), 2) if ratio else 0,
                         nights=round(statistics.mean(nights), 1) if nights else 0)
    return out


def loops(seeds):
    """几条看起来能来回倒腾的路，各跑一遍看净赚多少。"""
    found = {}
    # 卖掉再赎回
    deltas = []
    for seed in range(seeds):
        shop = Shop(f"loop/{seed}")
        try:
            key = next(iter(shop.data["market"]))
            shop.try_do(f"buy {key}")
            shop.try_do(f"open {key}")
            start = shop.cash
            for _ in range(3):
                if f"sell {key}" not in shop.actions:
                    break
                shop.try_do(f"sell {key}")
                if f"redeem {key}" not in shop.actions:
                    break
                shop.try_do(f"redeem {key}")
                if f"release {key} --unlock" in shop.actions:
                    shop.try_do(f"release {key} --unlock")
            deltas.append(shop.cash - start)
        except Refused:
            pass
        finally:
            shop.close()
    found["卖掉再赎回（同一件反复）"] = (max(deltas) if deltas else 0, med(deltas))
    # 只整理
    idle = run_shop(0, "idle")
    weeks = collections.defaultdict(int)
    for day, n, why in idle["ledger"]:
        if "整理" in why or "周租" in why:
            weeks[(day - 1) // 7] += n
    found["只整理旧标本，每周净入"] = (max(weeks.values()), min(weeks.values()))
    return found


def fog_farm(seeds):
    out = {}
    for label, deep in (("按期回船", False), ("每次都追进潮沟", True)):
        runs = [run_shop(s, "fogfarm", deep=deep) for s in range(seeds)]
        home = [run_shop(s, "homebody") for s in range(seeds)]
        out[label] = dict(worth=med(r["cash"] for r in runs), home=med(r["cash"] for r in home),
                          trips=med(len(r["trips"]) for r in runs),
                          better=sum(a["cash"] > b["cash"] for a, b in zip(runs, home)), n=len(runs))
    return out


# ---------------------------------------------------------------- 报告

def report(seeds, fuzz_seeds, fuzz_steps):
    eco = economy(seeds)
    table, routes = reach(max(12, seeds // 4))
    ask = overask(max(20, seeds // 2))
    loop = loops(max(12, seeds // 4))
    fog = fog_farm(max(12, seeds // 4))
    fz = fuzz.run(fuzz_seeds, fuzz_steps)
    names = {"idle": "只整理", "homebody": "不出海", "greedy": "只认钱、五地都去", "fogfarm": "不出远门、反复去雾湾岛"}
    L = []
    add = L.append
    add("# 独立试玩与数值复核\n")
    add(f"- 被测提交：`{git_head()}`")
    add(f"- 样本：每种打法 {seeds} 局；乱按 {fz['games']} 局，每局先随机 {fuzz_steps} 步再收尾")
    add("- 方法：只走命令行。机器人回电报时读了明文存档（所以是上限），拨款测试直接改了存档，其余都是屏幕上看得到的信息")
    add("- 工具：`tools/playtest/`，重跑 `python3 tools/playtest/review.py`\n")

    add("## 先说流程有多短\n")
    add("| 打法 | 打完两季要敲几条命令（中位） | 第一次出远门 | 出门几趟 | 去过几处远地 |")
    add("| --- | ---: | --- | ---: | ---: |")
    for style, row in eco.items():
        first = collections.Counter(row["first_trip"]).most_common(1)
        add(f"| {names[style]} | {med(row['steps'])} | {first[0][0] + ' 日' if first else '–'} | "
            f"{med(row['trips'])} | {med(row['visited'])} |")
    add("")

    add("## 一、不出海能不能发展\n")
    add("| 打法 | 季末身家中位 | 10% – 90% | 开到春天 | 买下铺面 | 留下几件 |")
    add("| --- | ---: | --- | ---: | ---: | ---: |")
    for style, row in eco.items():
        add(f"| {names[style]} | {med(row['worth'])} | {band(row['worth'])} | {pct(row['spring'], row['n'])} | "
            f"{pct(row['deed'], row['n'])} | {med(row['kept'])} |")
    add("\n各项收支的中位数（两季合计，正为收入）：\n")
    keys = ("整理旧标本", "石头买卖", "委托", "工坊", "雇人", "远门花费", "房租与铺面", "其他")
    add("| 打法 | " + " | ".join(keys) + " |")
    add("| --- | " + " | ".join("---:" for _ in keys) + " |")
    for style, row in eco.items():
        add(f"| {names[style]} | " + " | ".join(str(row["split"][k]) for k in keys) + " |")
    add("")

    add("## 二、五条线各自单独走不走得到\n")
    add("每条线都从一个全新的店、只带 3000 本金、只走这一条开始，故事里一路选往深处走的那个。\n")
    add("| 线 | 路程 / 船票 | 进了故事 | 带回信物 | 回店日 | 这一趟总花费 | 途中最低现金 | 经过的电报 |")
    add("| --- | --- | ---: | ---: | --- | ---: | ---: | --- |")
    for (line, label), row in table.items():
        key = "mist" if line == "mist" else line
        days, cost = (routes.get(key, ("", "?", "?"))[1:]) if key in routes else ("?", "?")
        stages = " → ".join(row["stages"][0][0]) if row["stages"] else "–"
        add(f"| {LINES[line]}{'，' + label if label else ''} | {days} 天 / {cost} | {pct(row['started'], row['n'])} | "
            f"{pct(row['finished'], row['n'])} | {row['back']} | {row['spent']} | {row['low']} | {stages} |")
        for note in row["notes"]:
            add(f"|  | 备注 | | | | | | {note[:80]} |")
    far = sorted((v[1], k) for k, v in routes.items() if k != "mist")
    add(f"\n四处远地来回共 {sum(d for d, _ in far)} 天，一季 28 天。"
        f"按天数算，一季最多塞得下：{' + '.join(LINES[k] for d, k in far[:3])}（{sum(d for d, _ in far[:3])} 天）。\n")

    add("## 三、有没有稳定刷钱的路\n")
    add("**寄售标高价**（同一块石头按柜台报价的倍数挂牌，最多等 14 晚）\n")
    add("| 标价倍数 | 试了几块 | 卖掉 | 平均到手 / 报价 | 平均等几晚 |")
    add("| ---: | ---: | ---: | ---: | ---: |")
    for mult, row in ask.items():
        add(f"| {mult} | {row['tried']} | {pct(row['sold'], row['tried'])} | {row['ratio']} | {row['nights']} |")
    add("\n**来回倒腾**\n")
    add("| 路子 | 结果 |")
    add("| --- | --- |")
    best, typical = loop["卖掉再赎回（同一件反复）"]
    add(f"| 卖掉再赎回（同一件反复） | 最好 {best}，中位 {typical}。每件只能赎一次，循环不起来 |")
    hi, lo = loop["只整理旧标本，每周净入"]
    add(f"| 只整理旧标本 | 每周净入 {lo} 到 {hi}，零风险、不限次数 |")
    add("\n**雾湾岛能不能当提款机**（雾湾岛可以反复去）\n")
    add("| 打法 | 身家中位 | 同种子不出门的身家中位 | 出门几趟 | 比不出门强的局 |")
    add("| --- | ---: | ---: | ---: | ---: |")
    for label, row in fog.items():
        add(f"| {label} | {row['worth']} | {row['home']} | {row['trips']} | {pct(row['better'], row['n'])} |")
    add("")

    add("## 四、跨季会不会卡档\n")
    add(f"乱按 {fz['games']} 局（五种偏好：纯随机、偏续租开春、偏出门、偏收藏加工、拨款后偏大额动作）。"
        "每局随机阶段结束后，换一个只会整理、回电报、打烊、开春的收尾店主，必须能走到终局。\n")
    finals = "，".join(f"{season}季{ '终局' if phase == 'end' else phase} {n} 局" for (season, phase), n in fz["finals"].items())
    add(f"- 终点分布：{finals}")
    add("- 用到的命令：" + "，".join(f"{k} {v}" for k, v in fz["used"].most_common()))
    if fz["problems"]:
        for kind, items in fz["problems"].items():
            add(f"- **{kind}**：{len(items)} 次")
            for line in items[:4]:
                add(f"  - `{line[:220]}`")
    else:
        add("- 没有发现：菜单上有却做不了、走不到终局、账不平、挂牌或展柜状态错位。")
    add("")
    return "\n".join(L), dict(eco=eco, reach=table, ask=ask, loop=loop, fog=fog, fuzz=fz)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--seeds", type=int, default=80)
    ap.add_argument("--fuzz-seeds", type=int, default=60)
    ap.add_argument("--fuzz-steps", type=int, default=160)
    ap.add_argument("--out", type=Path)
    args = ap.parse_args()
    text, _ = report(args.seeds, args.fuzz_seeds, args.fuzz_steps)
    if args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(text, encoding="utf-8")
        print(f"已写出 {args.out}")
    else:
        print(text)
