"""长线模式的独立试玩与数值复核。跑完写一份 Markdown。

用法（在仓库根目录；测别的检出就设 CRISTAL_ROOT）：
    CRISTAL_ROOT=/path/to/checkout python3 tools/playtest/long_review.py --out docs/playtest/某次复核.md

六节：流程与神话线露面、纯守店、套利、五线可达与提示、跨季与旧档、长线运营。
每个数字后面都能用报告末尾的种子和命令重跑。
"""
from __future__ import annotations

import argparse
import collections
import statistics
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import fuzz  # noqa: E402
import long_market  # noqa: E402
import long_ops  # noqa: E402
import long_weekly  # noqa: E402
import long_reach  # noqa: E402
from harness import ROOT, Refused, Shop  # noqa: E402
from long_policies import run_long  # noqa: E402

NAMES = {
    "idle": "只整理", "keeper": "纯守店", "curator": "守店加建馆办展开分店", "farmer": "守店加反复取样（A）",
    "deep": "守店加 Oliver 深探（C）", "collector": "守店加反复换样（D）", "tourist": "到处观察（B）",
}


def med(values):
    values = list(values)
    return round(statistics.median(values)) if values else 0


def pct(part, whole):
    return f"{round(100 * part / whole)}%" if whole else "–"


def head(root):
    try:
        return subprocess.run(["git", "-C", str(root), "log", "-1", "--format=%h %s"], capture_output=True,
                              text=True, check=True).stdout.strip()
    except Exception:  # noqa: BLE001
        return "未知提交"


def bucket(reason):
    if "往返" in reason or "深探" in reason or "签约" in reason or "退回" in reason:
        return "出门"
    if reason.startswith("展览"):
        return "办展"
    if reason.startswith("港口分店"):
        return "分店"
    if reason.startswith("扩建") or reason == "买下铺面":
        return "扩建买铺"
    if reason == "周租":
        return "房租"
    if "整理" in reason:
        return "整理"
    if reason.startswith(("成交", "卖出", "买入", "开石", "赎回", "送拍")):
        return "买卖"
    if reason == "开店本金":
        return "本金"
    return "其他"


def economy(seeds, seasons):
    out = {}
    for style in NAMES:
        runs = [run_long(s, style, seasons=seasons) for s in range(seeds)]
        full = [r for r in runs if len(r["seasons"]) == seasons]
        curve = [med(r["seasons"][i][1] for r in full) for i in range(seasons)]
        split = collections.defaultdict(list)
        for r in full:
            sums = collections.Counter()
            for _, n, why in r["ledger"]:
                sums[bucket(why)] += n
            for k in ("整理", "买卖", "出门", "办展", "分店", "扩建买铺", "房租", "其他"):
                split[k].append(sums[k])
        deed = [r["deed"] for r in full if r["deed"]]
        low = sum(any(c < 0 for _, c in r["seasons"]) for r in full)
        out[style] = dict(
            n=len(full), curve=curve, steps=med(r["steps"] for r in full), trips=med(r["trips"] for r in full),
            deed=len(deed), deed_when=collections.Counter(deed).most_common(1)[0][0] if deed else "–",
            split={k: med(v) for k, v in split.items()}, shows=med(r["shows"] for r in full),
            built=collections.Counter(b for r in full for b, _ in r["built"]), negative=low,
            myth=[r["myth_at"] for r in full if r["myth_at"]],
            refused=[r["refused"] for r in runs if r["refused"]][:2])
    return out


def auction(seeds):
    """送拍实测：到手价相对柜台报价，流拍率。"""
    ratios, unsold, tried = [], 0, 0
    for seed in range(seeds):
        shop = Shop(f"auction/{seed}")
        try:
            key = next(iter(shop.data["market"]))
            shop.try_do(f"buy {key}")
            shop.try_do(f"open {key}")
            row = next(r for r in shop.data["stock"] if r["id"] == key)
            value = row.get("offer", 0)
            if value < 200 or f"auction {key}" not in shop.actions:
                continue
            tried += 1
            shop.try_do(f"auction {key}")
            if any(r["id"] == key for r in shop.data.get("stock", [])):
                unsold += 1
            else:
                got = next((n for _, n, why in reversed(shop.ledger()) if why == "成交 " + key), 0)
                ratios.append(got / value)
        except (Refused, StopIteration):
            pass
        finally:
            shop.close()
    return dict(tried=tried, unsold=unsold, ratio=round(statistics.mean(ratios), 2) if ratios else 0,
                low=round(min(ratios), 2) if ratios else 0, high=round(max(ratios), 2) if ratios else 0)


def market(seeds):
    rows = long_market.sample(seeds)
    verdict = collections.defaultdict(list)
    fakes = collections.Counter()
    for r in rows:
        if "offer" not in r:
            continue
        word = "值得一开" if "值得一开" in r.get("scout", "") else "压低出价" if "压低出价" in r.get("scout", "") else "拿不准"
        verdict[word].append(r["offer"] - r["price"] - 20)
        fake = "不实" in r.get("assay", "")
        fakes[(fake, word)] += 1
    return long_market.summary(rows), verdict, fakes, len(rows)


def report(seeds, seasons, fuzz_seeds, fuzz_steps, old_saves, prev_saves=None):
    L = []
    add = L.append
    eco = economy(seeds, seasons)
    reach = long_reach.table(max(8, seeds // 3))
    fz = fuzz.run(fuzz_seeds, fuzz_steps)
    classic = fuzz.run(max(6, fuzz_seeds // 3), 160, "shop")
    old = fuzz.resume(old_saves) if old_saves else None
    auc = auction(max(30, seeds))
    prev = fuzz.resume(prev_saves) if prev_saves else None
    mk, verdict, fakes, mk_n = market(max(60, seeds * 2))
    wk = long_weekly.run()
    ops = [long_ops.probe(seed, 24)[0] for seed in range(3)]

    add("# 长线模式 · 独立试玩与数值复核\n")
    add(f"- 被测提交：`{head(ROOT)}`")
    add(f"- 样本：每种打法 {seeds} 局 × {seasons} 季；乱按 {fz['games']} 局；五线各 {max(8, seeds // 3)} 局 × 2 种走法；"
        f"长线运营 3 局 × 24 季" + (f"；旧档 {old['files']} 份" if old else ""))
    add("- 方法：只走命令行，机器人看的是屏幕上有的东西，长线一律 `new --solo`（每周等回信另测）。"
        "故事电报由读明文存档的脚本代答。分母（/15、/45、/110）是复核人从 PR 说明里抄的，游戏里不显示。")
    add("- 重跑：见文末。\n")

    add("## 〇、结论先行\n")
    add("（这一节由复核人手写，见报告正文上方的摘要。）\n")

    add("## 一、流程有多长，神话线多久露面\n")
    add(f"| 打法 | {seasons} 季敲了几条命令 | 每季 | 出门几趟 | 头一回收到神话来电 |")
    add("| --- | ---: | ---: | ---: | --- |")
    for style, row in eco.items():
        myth = sorted(row["myth"], key=lambda m: m[2])
        first = f"{pct(len(myth), row['n'])} 的局遇到，最早 {myth[0][0]} {myth[0][1]} 日（第 {myth[0][2]} 条命令）" if myth else "没有"
        add(f"| {NAMES[style]} | {row['steps']} | {round(row['steps'] / seasons)} | {row['trips']} | {first} |")
    rnd = sorted(fz["myths"], key=lambda m: m[3])
    add(f"\n乱按的 {fz['games']} 局里，{len(rnd)} 局在随机阶段撞见了神话来电"
        + (f"，最早 {rnd[0][1]} {rnd[0][2]} 日（第 {rnd[0][3]} 条命令）。" if rnd else "。"))
    add("只盯着一带走的店主多久能触发，见第四节。\n")

    add("## 二、纯守店能不能发展\n")
    add("季末现金的中位数（未扣已花掉的扩建和买铺款）：\n")
    add("| 打法 | " + " | ".join(f"第{i + 1}季" for i in range(seasons)) + " | 买下铺面 | 最常见的买铺季 | 出现过负余额 |")
    add("| --- | " + " | ".join("---:" for _ in range(seasons)) + " | ---: | --- | ---: |")
    for style, row in eco.items():
        add(f"| {NAMES[style]} | " + " | ".join(str(c) for c in row["curve"]) +
            f" | {pct(row['deed'], row['n'])} | {row['deed_when']} | {pct(row['negative'], row['n'])} |")
    add(f"\n各项收支的中位数（{seasons} 季合计）：\n")
    keys = ("整理", "买卖", "出门", "办展", "分店", "扩建买铺", "房租")
    add("| 打法 | " + " | ".join(keys) + " |")
    add("| --- | " + " | ".join("---:" for _ in keys) + " |")
    for style, row in eco.items():
        add(f"| {NAMES[style]} | " + " | ".join(str(row["split"][k]) for k in keys) + " |")
    cur = eco["curator"]
    add(f"\n建馆办展开分店的店主：{dict(cur['built'])}，{seasons} 季里办展中位 {cur['shows']} 次。\n")

    add("## 三、有没有稳定套利\n")
    add(f"**旧港集市**（{mk_n} 块，每块各开一家新店：验货、买下、敲开、看柜台报价。净值 = 报价 − 标价 − 开石 20）\n")
    add("| | 块数 | 平均标价 | 平均报价 | 平均净值 | 净值中位 | 亏的占比 | 最惨 | 最好 |")
    add("| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |")
    for kind, m in mk.items():
        add(f"| {kind} | {m['n']} | {m['price']} | {m['offer']} | {m['net']} | {m['median']} | {pct(m['lose'], m['n'])} | {m['worst']} | {m['best']} |")
    add("\nIris 初筛的话和敲开以后的净值：\n")
    add("| 她说 | 块数 | 平均净值 | 净值中位 | 其中验货不实 |")
    add("| --- | ---: | ---: | ---: | ---: |")
    for word in ("值得一开", "拿不准", "压低出价"):
        v = verdict.get(word, [])
        if v:
            add(f"| {word} | {len(v)} | {round(statistics.mean(v))} | {round(statistics.median(v))} | {fakes[(True, word)]} |")
    add("")
    add("**送拍实测**\n")
    add(f"- 试了 {auc['tried']} 件：流拍 {pct(auc['unsold'], auc['tried'])}，成交的平均拍到柜台报价的 {auc['ratio']} 倍"
        f"（{auc['low']} – {auc['high']}）。流拍的石头还在，下周能再拍。\n")

    add("## 四、五条线各自单独走不走得到，图鉴的提示够不够\n")
    add("每条线一家新店，只在那一带活动。店主不知道规则：先去最近的两站各一趟（一趟取样、一趟观察），"
        "之后每次回店翻 book，照那一带最后一行字去做，没有字就整理旧标本等着。\n")
    add("| 地带 | 走法 | 等到信 | 店内那件事做成 | 平均几趟 | 路上花费 | 信到的日子（中位） | 不拆照常开店 | 拆后拒绝再来信 | 走完 | 走完后不再来 |")
    add("| --- | --- | ---: | ---: | ---: | ---: | --- | ---: | ---: | ---: | ---: |")
    for (region, label), row in reach.items():
        marked = "–" if row["marked"] is None else pct(row["marked"], row["ok"])
        add(f"| {region} | {label} | {pct(row['ok'], row['n'])} | {marked} | {row['trips']} | {row['spent']} | "
            f"{row['when']} | {pct(row['shelved'], row['ok'])} | {pct(row['again'], row['ok'])} | "
            f"{pct(row['finished'], row['ok'])} | {pct(row['ok'] - row['repeat'], row['ok'])} |")
        for why in row["why"]:
            add(f"|  | 备注 | | | | | {why[:110]} | | | | |")
    listed = sum(row.get("season_end", 0) for row in reach.values())
    if listed:
        add(f"\n有 {listed} 局在季末那一屏的可选动作里仍列着 `unseal 地区`，执行会被拒绝（要先 next）。")
    add("")
    add("**每周等回信**（默认开局）\n")
    add(f"- {wk['games']} 局各开十来周：每周停一次。停着时试了 work、advance、batch、next、dispatch、deed、resolve、buy，"
        f"{'全部被拦下' if not wk['leaked'] else '有漏网：' + '；'.join(wk['leaked'][:3])}；"
        f"翻阅类命令 {wk['reads_ok']} 次都能用；knock 之后{'都能接着开' if not wk['stuck'] else '有卡住：' + '；'.join(wk['stuck'][:3])}。"
        f"`--solo` 开局整季停了 {wk['solo_stops']} 次。")
    add("- 存档无法分辨 knock 是谁敲的。店主自己敲也能继续，这一点手册和 PR 里都写明了。\n")
    add("## 五、跨季存档与旧档\n")
    finals = collections.Counter(season for (season, _), n in fz["finals"].items() for _ in range(n))
    years = sorted(finals, key=lambda s: int(s.split("年")[0][1:]) if "年" in s else 0)
    add(f"- 长线乱按 {fz['games']} 局，随机 {fuzz_steps} 步后由收尾店主连翻三季。走得最远的到了 {years[-1] if years else '–'}。")
    add("- 用到的命令：" + "，".join(f"{k} {v}" for k, v in fz["used"].most_common()))
    for title, result in (("长线", fz), ("经典两季（同一份代码）", classic)) + ((("main 存档接力", old),) if old else ()) + (
            (("上一提交的长线存档接力", prev),) if prev else ()):
        if result["problems"]:
            for kind, items in result["problems"].items():
                add(f"- **{title} · {kind}**：{len(items)} 次")
                for line in items[:3]:
                    add(f"  - `{line[:230]}`")
        else:
            add(f"- {title}：没有发现菜单拒绝、卡档、账不平或状态错位。")
    if old:
        add(f"- 旧档分布：{dict(old['states'])}（away 为考察队在途，call 为电报待回）。")
    add("")

    add("## 六、长线运营：一家什么都做的店开六年\n")
    add("店主轮着去各站（头一趟观察，之后取样，间或换样），留展品、建馆、开分店、买铺，神话线走到底。3 个种子的中位数。\n")
    add("| 季 | 现金 | 站 /15 | 奇观 /15 | 百物 /45 | 矿种 /110 | 故事 /5 | 扩建 | 房契 | 存档 KB | 每条命令 ms |")
    add("| --- | ---: | ---: | ---: | ---: | ---: | ---: | --- | --- | ---: | ---: |")
    for i in range(0, 24, 2):
        rows = [o[i] for o in ops if len(o) > i]
        if not rows:
            break
        built = sorted({b for r in rows for b in r["buildings"]})
        add(f"| {rows[0]['season']} | {med(r['cash'] for r in rows)} | {med(r['sites'] for r in rows)} | "
            f"{med(r['wonders'] for r in rows)} | {med(r['cabinet'] for r in rows)} | {med(r['minerals'] for r in rows)} | "
            f"{med(r['stories'] for r in rows)} | "
            f"{'、'.join(built) or '–'} | {pct(sum(r['deed'] for r in rows), len(rows))} | "
            f"{med(r['bytes'] for r in rows) // 1024} | {statistics.median(r['ms'] for r in rows):.1f} |")
    add("")

    add("## 重跑\n")
    add("```sh")
    add("# 在本分支（fable/long-shop-review）的仓库根目录，被测代码检出在 $X")
    add(f"CRISTAL_ROOT=$X python3 tools/playtest/long_review.py --seeds {seeds} --seasons {seasons}")
    add("# 单局复现：种子就是打法名加序号，例如")
    add("CRISTAL_ROOT=$X python3 -c \"import sys; sys.path.insert(0,'tools/playtest'); "
        "from long_policies import run_long; r=run_long(0,'farmer'); print(r['seasons'], r['deed'])\"")
    add("# 对应的游戏种子是 long/farmer/0，可以直接 new --seed long/farmer/0 手玩对照")
    add("```")
    return "\n".join(L)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--seeds", type=int, default=30)
    ap.add_argument("--seasons", type=int, default=8)
    ap.add_argument("--fuzz-seeds", type=int, default=30)
    ap.add_argument("--fuzz-steps", type=int, default=260)
    ap.add_argument("--old-saves", type=Path, help="别的版本留下的明文存档目录，用 fuzz.py dump 生成")
    ap.add_argument("--prev-saves", type=Path, help="上一个提交留下的长线存档目录")
    ap.add_argument("--out", type=Path)
    args = ap.parse_args()
    text = report(args.seeds, args.seasons, args.fuzz_seeds, args.fuzz_steps, args.old_saves, args.prev_saves)
    if args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(text, encoding="utf-8")
        print(f"已写出 {args.out}")
    else:
        print(text)
