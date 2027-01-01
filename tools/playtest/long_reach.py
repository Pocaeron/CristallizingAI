"""长线里五条隐线各自单独走不走得到，图鉴上的提示够不够。

每条线从一家全新的店开始，只在那一带活动。店主不知道规则，只做两件事：
先去这一带最近的两站各一趟（一趟取样、一趟观察），然后每次回店翻 book，
照那一带最后一行字去做。没有字就整理旧标本等着。

两种走法：
  mark     图鉴叫做店里那件事就去做
  observe  从不做店里那件事，改给最后一站补底片
另测：信到了不拆，店能不能照常开；拆开后拒绝，信会不会再来；走完后不再重复。
"""
from __future__ import annotations

import re

from harness import Refused, Shop
from policies import answer

NAMES = {"mist": "雾湾群岛", "north": "北境", "andes": "安第斯", "shanhai": "南山", "egypt": "河谷"}
ENTRY = {"mist": "wake", "north": "snow", "andes": "stairs", "shanhai": "scroll", "egypt": "barque"}
DONE = "那一页写完了"


def atlas(shop):
    found = {}
    for line in shop.do("map")["map"]:
        m = re.search(r"(\w+) · (\S+) / (\S+) (\d+)天 (\d+)点", line)
        if m:
            found.setdefault(m.group(2), []).append((int(m.group(4)), m.group(1), m.group(3)))
    return {region: sorted(sites) for region, sites in found.items()}


def idle(shop, log):
    if "next" in shop.actions:
        shop.try_do("next")
        log["next"] += 1
    else:
        shop.try_do("work" if "work" in shop.actions else "advance --days 1")


def trip(shop, site, choice, log):
    for _ in range(60):
        if site in shop.sailing():
            break
        idle(shop, log)
    else:
        raise Refused(f"等了六十步也派不出 {site}：{shop.actions[:8]}")
    before = shop.cash
    shop.try_do(f"dispatch {site}")
    log["trips"] += 1
    log["visited"].setdefault(site, []).append(choice)
    for _ in range(40):
        d = shop.data
        if d.get("pending") == "survey":
            pick = choice if f"resolve survey --choice {choice}" in shop.actions else "A"
            shop.try_do(f"resolve survey --choice {pick}")
            continue
        if d.get("pending"):
            raise Refused(f"路上来了别的电报：{d['pending']}")
        if d["camera"] == "店内":
            log["spent"] += before - shop.cash
            return
        shop.try_do("work" if "work" in shop.actions else "advance --days 1")
    raise Refused("这一趟四十步还没回来")


def last_line(shop, region):
    """图鉴里这一带的最后一行。"""
    lines = shop.do("book")["book"]
    start = next((i for i, l in enumerate(lines) if l.startswith(f"【{NAMES[region]}】")), None)
    if start is None:
        return ""
    block = []
    for l in lines[start + 1:]:
        if l.startswith("【"):
            break
        block.append(l)
    return block[-1] if block else ""


def raw_from(shop, sites):
    """店里一块来自这一带、还没敲开的原石。靠考察队带回时的编号认。"""
    rows = [r for r in shop.data.get("stock", []) if r["id"].startswith("F") and r["state"] == "raw"]
    return rows[-1]["id"] if rows else None


def do_mark(shop, region):
    key = raw_from(shop, None)
    if not key:
        return "没有原石"
    steps = {
        "mist": [f"open {key}", f"keep {key}"], "north": [f"inspect {key}"], "andes": [f"sell {key}"],
        "shanhai": [f"open {key}", f"keep {key}", f"show {key}"], "egypt": [f"open {key}", f"cut {key} --style polish"],
    }[region]
    for cmd in steps:
        menu = shop.actions + shop.do("board").get("commands", [])
        if cmd.split()[0] != "cut" and not any(a == cmd for a in menu):
            return f"菜单里没有 {cmd}"     # 比如开出来是问题货，只能留样
        try:
            shop.try_do(cmd)
        except Refused as err:
            return str(err)
    return ""


def follow(shop, region, sites, log, way):
    """照图鉴最后一行做一步。返回这一步读到的那行字。"""
    a, b, c = (s[1] for s in sites[:3])
    line = last_line(shop, region)
    log["lines"].append(line[:18])
    seen = log["visited"]
    photos = [s for s in (a, b, c) if "B" in seen.get(s, [])]
    if "空着一块" in line:
        trip(shop, next(s for s in (a, b, c) if s not in seen), "A", log)
    elif "底片放在一起" in line:
        trip(shop, next(s for s in (a, b, c) if s not in photos), "B", log)
    elif "补张底片" in line:
        if way == "observe":
            trip(shop, next(s for s in (a, b, c) if s not in photos), "B", log)
        else:
            if not raw_from(shop, None):
                trip(shop, a, "A", log)
            note = do_mark(shop, region)
            log["mark"].append(note)
            if note and len(log["mark"]) > 3:          # 试了三回都没做成，改补底片
                trip(shop, next(s for s in (a, b, c) if s not in photos), "B", log)
    elif "值得再访" in line or "带一枚原石回来" in line:
        trip(shop, a, "A", log)
    else:
        idle(shop, log)
    return line


def reach(region, seed, way="mark"):
    shop = Shop(f"longreach/{region}/{way}/{seed}")
    log = dict(trips=0, spent=0, next=0, visited={}, lines=[], mark=[])
    out = dict(region=region, ok=False, why="", way=way)
    letter = f"unseal {region}"
    try:
        sites = atlas(shop)[NAMES[region]]
        trip(shop, sites[0][1], "A", log)
        trip(shop, sites[1][1], "B", log)
        for _ in range(400):
            if letter in shop.actions:
                break
            follow(shop, region, sites, log, way)
        else:
            out["why"] = "四百步没等到信。图鉴最后说的是：" + " / ".join(dict.fromkeys(log["lines"][-6:]))
            return out
        out.update(ok=True, when=shop.when(), trips=log["trips"], spent=log["spent"], steps=shop.steps,
                   marked=bool(log["mark"]) and not log["mark"][-1], seen=list(dict.fromkeys(log["lines"])))
        # 信不拆，店照开一周
        for _ in range(8):
            idle(shop, log)
        if shop.data["phase"] != "shop":
            out["season_end_listed"] = letter in shop.actions     # 季末菜单上还列着拆信吗
            idle(shop, log)
        out["shelved"] = letter in shop.actions and not shop.data.get("pending")
        # 拆开，拒绝，看信会不会再来
        shop.try_do(letter)
        out["entry"] = shop.data.get("pending")
        if out["entry"] != ENTRY[region]:
            out["why"] = f"拆信后等着的电报是 {out['entry']}"
            return out
        shop.try_do(f"resolve {out['entry']} --choice A")
        for _ in range(6):
            if letter in shop.actions:
                break
            trip(shop, sites[0][1], "A", log)
        out["again"] = letter in shop.actions
        if out["again"]:
            if shop.data["phase"] != "shop":
                idle(shop, log)
            shop.try_do(letter)
            guard = 0
            while shop.data.get("pending") and guard < 40:
                answer(shop, deep=True)
                guard += 1
            out["finished"] = DONE in "".join(shop.do("book")["book"])
            for _ in range(4):
                trip(shop, sites[0][1], "A", log)
            out["repeat"] = letter in shop.actions
    except (Refused, StopIteration) as err:
        out["why"] = f"{type(err).__name__} {err}"
    finally:
        shop.close()
    return out


def table(seeds):
    rows = {}
    for region in NAMES:
        for label, way in (("照图鉴提示做", "mark"), ("不做店内那件事，只补底片", "observe")):
            runs = [reach(region, s, way) for s in range(seeds)]
            ok = [r for r in runs if r["ok"]]
            rows[(NAMES[region], label)] = dict(
                n=len(runs), ok=len(ok),
                marked=sum(bool(r.get("marked")) for r in ok) if way == "mark" else None,
                trips=round(sum(r["trips"] for r in ok) / len(ok), 1) if ok else 0,
                spent=round(sum(r["spent"] for r in ok) / len(ok)) if ok else 0,
                when=sorted(r["when"] for r in ok)[len(ok) // 2] if ok else "–",
                shelved=sum(bool(r.get("shelved")) for r in ok),
                season_end=sum(bool(r.get("season_end_listed")) for r in ok),
                again=sum(bool(r.get("again")) for r in ok), repeat=sum(bool(r.get("repeat")) for r in ok),
                finished=sum(bool(r.get("finished")) for r in ok),
                why=[r["why"] for r in runs if r["why"]][:2])
    return rows


if __name__ == "__main__":
    for key, row in table(6).items():
        print(key, row)
