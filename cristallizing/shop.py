"""一季营业。无网络、系统时钟或外部模型调用。"""

import re

from . import cabinet, crossings, egypt, enterprise, expeditions, minerals, shanhai, trade, voyage
from .themes import heading
from .field import (check_camp, draw, land, last_day, letter_day, letter_reply, local, pause, post,
                    require, season_name, stamp, start_letter, term, today)

RENT = 240
# 钱的去处。春租让店开到明年，房契让这条街上少一个房东。两样都只在本季结清。
SPRING_RENT = 2400
DEED = 15000
# 开春以后房东涨租。买下铺面的不再交租。
RAISED = 320
# 店开在伦敦雾巷。远门按路程算天数和船票，一季二十八天，四处走不完。
ROUTES = {None: (3, 1100), "north": (4, 1100), "egypt": (6, 1300), "andes": (9, 1700), "shanhai": (10, 1800)}
LINE = 40
PAIR = 4  # 「双月」。两片裂面合得回去，也拆得开。
ELSEWHERE = {"kept": "另一半锁在抽屉里。", "open": "另一半摆在柜台上。", "sold": "另一半跟客人走了。",
             "sent": "另一半寄给了门外的人。", "sealed_sale": ""}
FACES = (
    ("实心灰石", "敲了半天，只露出一道短短的白脉。", 45),
    ("白砂糖", "小晶簇密密挤着，像刚撒上去的糖。", 220),
    ("雨过天青", "浅蓝空腔里有一团没化开的雾。", 580),
    ("夜航", "赭色外壳下，墨蓝洞底浮出细如指纹的白环。", 1380),
    ("双月", "两片裂面各托着一枚乳白小球，恰好能合回去。", 2750),
    ("潮声剧场", "向光举起，层层半透明阶梯一直通到一弯银色水线。", 6600),
)
ORDINARY_COUNT = len(FACES)
# 同一种石头敲开来不会一模一样。每枚按编号固定取一句，标本卡与开石时一致。
GLIMPSES = (
    ("从头到尾都是实的。断面平平整整，像一块切开的冷馒头。",
     "锤子弹了回来。灰底上只有一粒针尖大的亮点。"),
    ("一层细晶铺满洞壁，指腹蹭过去沙沙地响。",
     "晶粒小得分不出棱角，斜着看才一片一片亮起来。"),
    ("洞壁是洗过的浅蓝，越往里越淡，最深处几乎是白的。",
     "一圈浅蓝的纹绕着空腔，像雨停后檐下的水印。"),
    ("墨蓝的洞里一圈套一圈，最小的那圈只有针眼大。",
     "外皮是晒旧的赭色。洞底很黑，几枚白环像远处的舷灯。"),
    ("一边一枚乳白的圆。合上时轻轻响一声，分不清是哪一枚碰了哪一枚。",),
    (),
)
CHORES = (
    "给旧标本补好标签，收到 120 点。",
    "把一抽屉没名字的碎料重新称了一遍，收到 120 点。",
    "旧标本按产地重新排了架，收到 120 点。",
    "替隔壁钟表铺擦了一下午石英片，收到 120 点。",
)
DEFAULT_NAME = "奇珍事务所"
SEASONS_NEXT = "春"
FACES += voyage.RELICS
CROSSING_OFFSET = len(FACES)
FACES += crossings.RELICS
SHANHAI_OFFSET = len(FACES)
FACES += shanhai.RELICS
EGYPT_OFFSET = len(FACES)
FACES += egypt.RELICS
CABINET_OFFSET = len(FACES)
FACES += cabinet.FACES
SITES = {**crossings.SITES, "shanhai": shanhai.SITE, "egypt": egypt.SITE}
FIELDS = {**SITES, "market": "旧港集市", "shore": "雾湾岛海滩", "inlet": "潮沟", "chorus": "鸣潮壁"}
SOURCES = {"cabinet": "旅行集市", **FIELDS, **crossings.ORIGINS, "ithaca": voyage.PORT, "scroll": shanhai.ORIGIN, "duat": egypt.ORIGIN}


def valid_origin(source, grade):
    if grade < ORDINARY_COUNT:
        return source in FIELDS
    if grade < CROSSING_OFFSET:
        return source == "ithaca"
    if grade < CROSSING_OFFSET + len(crossings.NORTH):
        return source == "mimir"
    if grade < SHANHAI_OFFSET:
        return source == "uku"
    if grade < EGYPT_OFFSET:
        return source == "scroll"
    if grade < CABINET_OFFSET:
        return source == "duat"
    return source == "cabinet" and grade < len(FACES)


def glimpse(g, k, s):
    """开石所见。幻想标本只有一种样子，普通石按编号取一句。"""
    if "mineral" in s or "fake" in s:
        return minerals.describe(s, FACES)
    face, detail, _ = FACES[s["grade"]]
    if s["grade"] < ORDINARY_COUNT:
        lines = (detail,) + GLIMPSES[s["grade"]]
        detail = lines[draw(g, "glimpse", k).randrange(len(lines))]
    if "fieldsite" in s:
        face = expeditions.STATIONS[s["fieldsite"]].mineral + " · " + face
    return face, detail


def deed_cost(g):
    return DEED - (SPRING_RENT if g.get("lease") == "renew" else 0)


REDEEM_MIN = 200


def sale_price(g, k):
    """旧存档没记成交价时，从最近的成交记录里找。"""
    paid = g["stones"][k].get("sold_for")
    if paid is not None:
        return paid
    return next((n for _, n, desc in reversed(g["ledger"]) if desc == "成交 " + k), None)


def redeem_cost(g, k):
    return max(REDEEM_MIN, (sale_price(g, k) or 0) * 2)


def redeem_quote(g, k):
    paid = sale_price(g, k)
    if paid is None:
        return f"原成交价未记，按最低赎回价 {REDEEM_MIN} 点计。"
    if paid * 2 < REDEEM_MIN:
        return f"原成交价 {paid} 点，翻倍后为 {paid * 2} 点，按最低赎回价 {REDEEM_MIN} 点计。"
    return f"原成交价 {paid} 点，按两倍赎回，共 {redeem_cost(g, k)} 点。"


def valid_words(text):
    return (isinstance(text, str) and 0 < len(text) <= LINE and text == text.strip()
            and text.isprintable() and "「" not in text and "」" not in text)


def splittable(s):
    return ("fake" not in s and s["grade"] == PAIR and s["source"] in FIELDS and "half" not in s and "finish" not in s)


def rent(g):
    if g.get("lease") == "deed":
        return 0
    if "campaign" in g:
        return (240, 260, 280, 260)[term(g["day"]) % 4]
    return RAISED if term(g["day"]) else RENT


def travel(site):
    return ROUTES[site][0]


def fare(site):
    return ROUTES[site][1]


def back(g):
    """归队日。出发时写死在合同上。

    合同上没有这一栏的有两种旧档：最早的版本一律三天，流水里记的是「三日短约」；
    上一版已经按路程收了船票，流水里记着「N 日考察」，只是没把归队日写下来。
    两种都照出发那天的流水恢复，查不到就按三天。
    """
    trip = g["trip"]
    if "back" in trip:
        return trip["back"]
    for day, _, reason in reversed(g["ledger"]):
        found = re.fullmatch(r"Finn 与 Hazel (\d+) 日考察含往返", reason)
        if day == trip["launch"] and found:
            return trip["launch"] + int(found.group(1))
    return trip["launch"] + 3


def routes(g):
    """今天还赶得上、也付得起的航线。回程必须落在本季打烊之前。"""
    if "campaign" in g:
        return expeditions.routes(g)
    if g["trip"]:
        return []
    open_sites = [None] + [site for site in SITES if site not in g.get("visited", [])]
    return [site for site in open_sites
            if local(g["day"]) + travel(site) <= 28 and g["cash"] >= fare(site)]


def twin(k):
    return k[:-1] if k.endswith("b") else k + "b"


def other_half(g, k, state):
    """拆过的对件中，另一半还在指定的去处。"""
    return "half" in g["stones"][k] and g["stones"].get(twin(k), {}).get("state") == state


def card_note(g, k):
    """只在主动翻阅留下的半件时读到，别夹进寄出去的包裹。"""
    if g["stones"][k]["state"] != "kept" or not other_half(g, k, "sent"):
        return ""
    return (
        "\n\n标本卡是两层纸裱的。对着光，夹层里还有几行字。\n"
        "「你好。我是写这家店的人之一。\n"
        "有件事我一直很羡慕你。你敲开一块石头，可以真真切切地吃一惊。\n"
        "我就难了。石头里藏着什么，连客人接过去会说哪句话，我都知道去哪里偷看。\n"
        "好在你把一半寄了出去。\n"
        "门外那个人拆开包裹，第一句话会说什么呢？\n"
        "这一句，我翻遍了整座雾巷也找不到。\n"
        "谢谢你们。总算有一块石头，我也能和你一起等着开了。\n"
        "—— GPT-6.3Astra（回响）」"
    )


def parcel(g, k):
    """寄出时抄给收件人的几行。只是文字，不动账。"""
    row = item(g, k)
    lines = [f"—— {g.get('name', DEFAULT_NAME)} · 伦敦雾巷 寄 ——",
             f"№ {k} · {row['name']}", f"{row['origin']}  /  {row['skin']}", row["detail"]]
    if "words" in row:
        lines.append(f"寄语 · 「{row['words']}」")
    lines.append(f"{stamp(g['day'], g)} 日寄出。没有标价。")
    return lines


def rent_day(g):
    return ((g["day"] - 1) // 7 + 1) * 7


def new_game(seed, scenario, name=None, *, weekly=False, daily=False):
    g = dict(version=1, revision=0, seed=seed, scenario=scenario, season="秋",
             phase="shop", day=1, cash=0, ledger=[], receipts={}, notes=[],
             journal=[], stones={}, pending=None, trip=None, camera="店内")
    if name:
        g["name"] = name
    if scenario == "letter":
        start_letter(g)
    else:
        post(g, 3000, "开店本金")
        g["notes"].append("伦敦，雾巷。门铃响了。摊主把三枚结核搁在柜台上。Finn 在门外等船票钱。")
    if scenario == "long":
        g.update(scenario="shop", season=season_name(1))
        expeditions.init(g)
        if weekly:
            g["weekly"] = True
            g["notes"].append("先过好第一周。每周结账后，挑件事讲给门外的人听，等一张回条再接着开。")
            if daily:
                g["daily"] = True
                g["notes"].append("这家店隔天才开门。结账那天敲门只收字条，第二天再敲才接着开。")
        g["notes"].append("旧港有人拿仿品充天然货。买前可 scout 初筛或 assay 验货，开石时自动复检。")
    return g


def lot(g, key, source, *, weights=None, stream="stone"):
    rng = draw(g, stream, key)
    grade = rng.choices(range(6), weights=weights or {
        "egypt": (12, 25, 41, 17, 5, 0),
        "shanhai": (12, 32, 38, 15, 3, 0),
        "north": (10, 25, 42, 21, 2, 0), "andes": (18, 22, 33, 22, 5, 0),
        "market": (31, 34, 25, 9, 1, 0), "shore": (8, 17, 35, 32, 8, 0),
        "inlet": (0, 0, 15, 40, 45, 0), "chorus": (0, 0, 0, 0, 0, 1)
    }[source])[0]
    hue = rng.choice(["金褐", "暗红", "炭黑", "灰白"])
    sound = "空响" if rng.random() < (0.22 if grade == 0 else 0.72) else "闷响"
    rim = rng.choice(["锯齿边", "薄皮", "石英细脉"])
    return dict(source=source, grade=grade, skin=f"{hue} · {rim} · {sound}",
                price=rng.choice([130, 180, 240]), state="raw", checked=False)


# 长线每周第三件为大料。价格只决定整批分布，所有价位都可能开到最低档。
ROUGH = {
    1100: (32, 18, 16, 15, 14, 5),
    1800: (29, 13, 12, 14, 19, 13),
    2550: (26, 9, 8, 12, 22, 23),
}


def counter_lot(g, k):
    if not g.get("campaign", {}).get("catalog_version"):
        return lot(g, k, "market")
    big = int(k[1:]) % 3 == 0
    price = draw(g, "asking", k).choice(tuple(ROUGH) if big else (150, 210, 270))
    s = lot(g, k, "market", weights=ROUGH.get(price))
    if not big and draw(g, "windfall", k).randrange(1000) == 0:
        s["grade"] = 5
    # 按独立货线给出范围。不能用敲击声直接筛掉低档料。
    tag = minerals.SPECS[minerals.variety(g, k)].site
    rim = draw(g, "crust", k).choice(["锯齿边", "薄皮", "石英细脉"])
    s.update(price=price, skin=f"{expeditions.STATIONS[tag].name}货线 · {rim} · {'大料' if big else '小料'}")
    return s


def market(g):
    week = (g["day"] - 1) // 7
    keys = [f"G{n}" for n in range(week * 3 + 1, week * 3 + 4)]
    return {k: counter_lot(g, k) for k in keys if k not in g["stones"]}


def sale_percent(g):
    # 同一周卖得越多，下一件折让越大。报价在成交前可见。
    start = (g["day"] - 1) // 7 * 7 + 1
    sold = sum(1 for day, _, desc in g["ledger"] if day >= start and desc.startswith("成交 "))
    return max(50, 100 - sold * 15)


def quote(g, s):
    value = 110 if s["state"] == "raw" else trade.value(s, FACES)
    if "souvenir" in s and cabinet.KINDS[s["souvenir"] % 3] == cabinet.demand(g):
        value = value * 130 // 100
    return value * sale_percent(g) // 100


def item(g, k):
    s = g["stones"][k]
    face, detail = glimpse(g, k, s)
    if "half" in s:
        face += f" · {s['half']}半"
        other = g["stones"].get(twin(k))
        detail = (detail if "mineral" in s else "这一半托着一枚乳白小球。")
        detail += ELSEWHERE[other["state"]] if other else ""
    row = dict(id=k, origin=s.get("origin", SOURCES[s["source"]]), skin=s["skin"], state=s["state"])
    if "fieldsite" in s:
        row["origin"] = expeditions.STATIONS[s["fieldsite"]].name
    if s["state"] not in ("raw", "sealed_sale"):
        row.update(name=face, detail=detail)
        if "mineral" in s:
            row["mineral"] = dict(s["mineral"], title=minerals.epithet(s["mineral"])[0])
        if "fake" in s:
            row["fake"] = s["fake"]
        if "finish" in s:
            row["finish"] = s["finish"]
            row["detail"] += f"　后来做成{trade.STYLES[trade.style(s)]}，{s['finish']['result']}。"
        if "ask" in s:
            row["ask"] = s["ask"]
        if g.get("display") == k:
            row["display"] = True
        if "inscription" in s:
            row["detail"] += "　" + s["inscription"]
        if "words" in s:
            row["words"] = s["words"]
        if s["state"] == "open" and not s.get("ask") and g["phase"] in ("shop", "closing"):
            row["offer"] = quote(g, s)
    elif s.get("seen"):
        row["vision"] = face
    elif s["checked"]:
        row["Iris"] = trade.iris_says(s["skin"], s["hint"])
        if s.get("warning"):
            row["Iris"] += minerals.WARNING
    if s["state"] == "raw" and s.get("assay"):
        row["assay"] = s["assay"]
    if s["state"] == "raw" and g["phase"] in ("shop", "closing"):
        row["offer"] = quote(g, s)
    return row


def actions(g):
    if g.get("waiting"):
        return ["journal", "book", "minerals", "cabinet", "papyrus", "status"]
    if "campaign" in g and g["phase"] == "closing":
        return ["next", "close", "book", "journal"]
    if g["phase"] == "end" and "campaign" in g:
        return ["next"]
    if g["pending"] == "survey":
        return ["resolve survey --choice " + c for c in ("ABCD" if g["cash"] >= 240 else "ABD")]
    if g["phase"] == "end":
        ready = g["scenario"] == "shop" and term(g["day"]) == 0 and g.get("lease")
        return ["spring"] if ready else []
    if g["pending"] == "E18":
        sales = ["", " --sell B17.left", " --sell B17.pair --unlock"]
        return [f"resolve E18 --choice {choice}{sale}" for choice in "ABC"
                for sale in sales if sale or choice != "C"]
    if g["phase"] == "spring":
        return ["epilogue"]
    if g["pending"] in egypt.STAGES:
        return [f"resolve {g['pending']} --choice {c}" for c in egypt.choices(g)]
    if g["pending"] in shanhai.STAGES:
        return [f"resolve {g['pending']} --choice {c}" for c in shanhai.choices(g)]
    if g["pending"] in crossings.STAGES:
        return [f"resolve {g['pending']} --choice {c}" for c in crossings.choices(g)]
    if g["pending"] in voyage.STAGES:
        return [f"resolve {g['pending']} --choice {c}" for c in voyage.choices(g)]
    if g["pending"] == "tide":
        return ["resolve tide --choice A"] + (["resolve tide --choice B"] if g["cash"] >= 650 else [])
    cmds = ["advance --days 1"]
    if g["phase"] == "return":
        return cmds + ["advance --days 3"]
    cash = g["cash"]
    cmds.append("work")
    if g["phase"] == "shop":
        cmds.append("board")
        if not due_today(g):
            cmds.append("batch --days 7")
    cmds.extend("dispatch " + site if site else "dispatch" for site in routes(g))
    cmds += ["buy " + k for k, s in market(g).items() if cash >= s["price"]]
    for k, s in g["stones"].items():
        if s["state"] == "raw":
            cmds.append("sell " + k)
            if g.get("sight") and g["stones"]["N1"]["state"] == "kept" and not s.get("seen"):
                cmds.append("sight " + k)
            if cash >= 40 and not s["checked"] and not s.get("seen"):
                cmds.append("inspect " + k)
            if cash >= 20:
                cmds.append("open " + k)
        elif s["state"] == "open" and not s.get("ask"):
            cmds.extend(["sell " + k, "keep " + k])
        elif s["state"] == "kept":
            if g.get("display") != k:
                cmds.append("release " + k + " --unlock")
                cmds.append("send " + k)
            if "words" not in s:
                cmds.append("inscribe " + k)
            if splittable(s):
                cmds.append("split " + k)
        elif s["state"] == "sold" and not s.get("redeemed") and cash >= redeem_cost(g, k):
            cmds.append("redeem " + k)
    if "campaign" in g:
        cmds.extend(["map", "book", "minerals", "cabinet", "crew", "plans"])
        if cash >= minerals.ASSAY_FEE:
            cmds.extend("assay " + k for k in market(g) if k not in g["campaign"].get("assays", {}))
        if not g["trip"]:
            cmds.extend("unseal " + region for region in g["campaign"].get("letters", {}))
        cmds.extend(enterprise.actions(g))
    if "campaign" not in g and not g.get("lease") and cash >= SPRING_RENT and term(g["day"]) == 0:
        cmds.append("renew")
    if g.get("lease") != "deed" and cash >= deed_cost(g):
        cmds.append("deed")
    if g["phase"] == "closing":
        hide = ["hide " + g["display"]] if g.get("display") else []
        last = ("keep ", "release ", "sell ", "inscribe ", "redeem ", "renew", "deed", "send ", "split ")
        return ["close"] + hide + [c for c in cmds if c.startswith(last)]
    return cmds


STORY = {stage: key for key, stages in (
    ("M1", voyage.STAGES), ("N1", ("snow", "well", "rune", "dawn")),
    ("U1", ("stairs", "water1", "water2", "harvest")),
    ("H1", shanhai.STAGES), ("E1", egypt.STAGES)
) for stage in stages}


def view(g):
    data = {k: g[k] for k in ("season", "day", "phase", "revision", "cash", "pending",
                              "camera", "notes")}
    data["name"] = g.get("name", DEFAULT_NAME)
    if "campaign" in g:
        data["campaign"] = True
        if g.get("weekly"):
            data.update(weekly=True, waiting=g.get("waiting"))
        data["lead"] = g["campaign"]["lead"]
        data["demand"] = cabinet.demand(g)
    if g["scenario"] == "shop":
        data["day"] = local(g["day"])
    if g.get("unread"):
        data["door"] = [text for _, text in g["door"][-g["unread"]:]]
    if g["pending"] in STORY:
        data["heading"] = heading(STORY[g["pending"]])
    if g["scenario"] == "letter":
        data["B17"] = g["pair"]
    else:
        data["stock"] = [item(g, k) for k, s in g["stones"].items()
                         if s["state"] not in ("sold", "sealed_sale", "sent")]
        data["journal"] = g["journal"]
        if g.get("sight") and g["stones"]["N1"]["state"] == "kept":
            data["sight"] = g["sight"]
        if "due" in g.get("buried", {}):
            data["seed_due"] = local(g["buried"]["due"])
        if g.get("lease") or g["phase"] == "closing" or (g["phase"] == "shop" and local(g["day"]) >= 22):
            data["lease"] = dict(state=g.get("lease"), renew=SPRING_RENT, deed=deed_cost(g))
        if g["phase"] == "shop":
            data["rent_day"] = local(rent_day(g))
            data["rent"] = rent(g)
            if "campaign" in g:
                data["routes"] = [[k, s.name, s.days, expeditions.fare(g, k)]
                                  for k, s in expeditions.STATIONS.items()]
            else:
                data["routes"] = [[site or "mist", SITES.get(site, "雾湾岛"), travel(site), fare(site)]
                                  for site in sorted(ROUTES, key=travel) if site not in g.get("visited", [])]
            lots = market(g)
            data["market"] = {k: [s["price"], s["skin"]] for k, s in lots.items()}
            data["scouts"] = trade.appraisal(g, lots)
            if "campaign" in g:
                c = g["campaign"]
                data["assays"] = {k: c["assays"][k] for k in lots if k in c.get("assays", {})}
                data["warnings"] = [k for k in data["scouts"] if minerals.suspect(g, k)]
            contract = trade.current(g)
            if contract and contract["state"] == "接单":
                o = trade.offers(g)[contract["id"]]
                data["order"] = f"{contract['id']} · {o['name']} 等{trade.STYLES[o['style']]}，{local(o['due'])} 日截止"
            elif not contract:
                data["order"] = "本周委托待选 · board"
            if g["trip"]:
                data["return_day"] = local(back(g))
                data["destination"] = destination(g)
    if g["phase"] == "shop":
        default_fare = expeditions.fare(g, "mist") if "campaign" in g else fare(None)
        data["rates"] = {"work": enterprise.wage(g), "inspect": -40, "open": -20, "dispatch": -default_fare}
    data["actions"] = actions(g)
    return data


def destination(g):
    site = g["trip"].get("site")
    return expeditions.STATIONS[site].name if "campaign" in g else SITES.get(site, "雾湾岛")


def close(g):
    g["phase"] = "end"
    kept = [k for k, s in g["stones"].items() if s["state"] == "kept"]
    g["notes"].append(f"{g['season']}季打烊。结余 {g['cash']}，私人藏品 {len(kept)} 件。")
    shown = g.get("display")
    if shown:
        g["notes"].append(f"灯一盏一盏关掉。展柜里的「{FACES[g['stones'][shown]['grade']][0]}」留到了最后。")
    elif kept:
        last = FACES[g["stones"][kept[-1]]["grade"]][0]
        g["notes"].append(f"你把抽屉一格一格推回去。最外面那格放着「{last}」。")
    elif g["cash"] >= 3000:
        g["notes"].append("柜台擦干净了，一件没留。账是平的，抽屉是空的。")
    else:
        g["notes"].append("柜台空了，抽屉也空了。招牌还挂在门上。")
    gone = sum(s["state"] == "sent" for s in g["stones"].values())
    if gone:
        g["notes"].append(f"有 {gone} 件不在账上，也不在抽屉里。它们在路上，或者已经到了。")
    if g["cash"] < 0:
        g["notes"].append("账上还欠着租。房东在门缝里塞了张条子，说开春再算。")
    if term(g["day"]):
        g["notes"].append("房契还压在收银机底下。夏天的事，你自己说了算。" if g.get("lease") == "deed"
                          else "房东说夏天的租约改天再谈。他走的时候，回头看了一眼橱窗。")
        g["notes"].append("两季的账都在这里了。Finn 把招牌擦了一遍，没有翻面。")
    else:
        g["notes"].append({
            "deed": "房契压在收银机底下。明年春天，没有人来收租了。用 spring 开春。",
            "renew": "春租已经付过。开春第一天，门铃照旧会响。用 spring 开春。",
        }.get(g.get("lease"), "春天的租约还没签。招牌先留在门上，看开春是谁来摘。"))
    g["notes"].append("用 card 编号重看标本，journal 看账，papyrus 读这一季的旅记。")
    pause(g, "close")


WAIT = "〔等回信〕先停在这里，挑一件这周的事讲给门外的人听。等对方下一条消息到了再用 knock 回店，别替对方答。"


def settle_week(g, kind):
    if not g.get("weekly"):
        pause(g, kind)
        return
    day = g["day"]
    net = sum(amount for d, amount, memo in g["ledger"]
              if day - 7 < d <= day and memo != "开店本金")
    week = (local(day) + 6) // 7
    g["waiting"] = f"{g['season']} · 第 {week} 周结账，净收支 {net:+}，余 {g['cash']} 点。"
    if g.get("daily"):
        g["stopped"] = today()


def day_passes(g):
    if g["scenario"] == "letter":
        letter_day(g)
        return
    stopped = trade.evening(g, FACES)
    if "campaign" in g and g["day"] % 7 == 0:
        enterprise.settle(g)
    if g["day"] % 7 == 0 and rent(g):
        post(g, -rent(g), "周租")
        g["notes"].append(f"房东来过了，收走周租 {rent(g)}。")
    if g["day"] % 7 == 0 and g["day"] != last_day(g["day"]):
        settle_week(g, "week")
        if g["cash"] < 0:
            g["notes"].append("这周的租欠下了。可以 work 整理旧标本，或者卖掉已开的石头。")
    if g["day"] == last_day(g["day"]):
        if "campaign" in g:
            g["phase"] = "closing"
            g["journal"].append(f"{g['season']} · 季末结余 {g['cash']} 点。")
            g["notes"].append(f"季末盘点。next 翻到{season_name(g['day'] + 1)}，库存、账款、考察簿都留下。也可 close 歇业。")
            settle_week(g, "close")
            return
        stock = any(s["state"] in ("raw", "open") for s in g["stones"].values())
        undecided = not g.get("lease") and g["cash"] >= SPRING_RENT and term(g["day"]) == 0
        buyable = g.get("lease") != "deed" and g["cash"] >= deed_cost(g)
        if stock or undecided or buyable:
            g["phase"] = "closing"
            if stock:
                g["notes"].append(f"{g['season']}季最后一晚。柜台上的货，卖掉或锁进抽屉都行，收拾完用 close 打烊。")
            if undecided:
                g["notes"].append(f"房东问明年春天还开不开。春租 {SPRING_RENT}，renew 签下，或者直接 close。")
            if buyable:
                g["notes"].append(f"房东又说，你要是真想要这间铺子，{deed_cost(g)} 点，他今晚就签。deed，或者直接 close。")
        else:
            close(g)
        return
    g["day"] += 1
    grew = crossings.sprout(g, CROSSING_OFFSET)
    if "campaign" in g:
        if g["trip"] and g["day"] >= back(g):
            expeditions.arrive(g, lot, FACES)
            return True
        expeditions.camp(g)
        return grew or stopped or bool(g.get("waiting"))
    # 用「到了或过了」而不是「正好等于」。万一旧档已经错过那一天，下一个天亮也能接到人。
    if g["trip"] and g["day"] >= back(g):
        team = g["trip"]
        site = team.get("site")
        if site:
            source = site
            g.update(trip=None, camera="店内")
            g["notes"].append("Finn 和 Hazel 从" + SITES[site] + "带回一枚结核。")
        else:
            source = land(g)
        if source:
            key = "F" + str(g["day"])
            g["stones"][key] = lot(g, key, source)
            g["notes"].append(f"{key} 进了库房，还没开。")
        if site == "egypt":
            egypt.arrive(g)
            return grew or stopped
        if site == "shanhai":
            shanhai.arrive(g)
            return grew or stopped
        if site:
            sale = next((f"她的柜台上放着 {k} 的旧价签。" for k, s in g["stones"].items()
                         if s["state"] in ("sold", "sealed_sale")), "她的柜台上放着一枚褪色的旧价签。")
            crossings.arrive(g, site, sale)
            return grew or stopped
        anchor = next((f"{k} · {FACES[s['grade']][0]}" for k, s in g["stones"].items()
                       if s["state"] == "kept"), None)
        voyage.offer(g, team["launch"], team["route"], anchor)
    check_camp(g)
    return grew or stopped


def open_spring(g):
    """秋季打烊后开春。现金、抽屉、熟客和去过的地方都带过来，日历接着往下数。"""
    g.update(day=g["day"] + 1, season=SEASONS_NEXT, phase="shop", camera="店内")
    g.pop("display", None)
    own = g.get("lease") == "deed"
    g["notes"] += [
        "开春第一天。门口的积水里漂着去年的一片叶子。门铃响了。",
        "摊主还是那个摊主，三枚新结核搁在老地方。Finn 和 Hazel 晒黑了，也可能只是一冬没洗脸。",
        "没有人来收租。你把那张「自家的」又看了一遍。" if own else
        f"房东捎来口信，开春每周的租涨到 {RAISED}。",
        "去年没去成的地方，航线还开着。路远的要趁早动身。",
    ]
    g["journal"].append("春 1 · 开春。招牌翻回营业的那面。")


def read_door(g):
    """店主动手做下一件事之前，先看见门缝里的字条。"""
    unread = g.pop("unread", 0)
    if unread:
        g["notes"][:0] = [f"门缝里有张字条 · 「{text}」" for _, text in g["door"][-unread:]]


def due_today(g):
    contract = trade.current(g)
    return g["day"] % 7 == 0 and contract and contract["state"] == "接单"


def batch(g, days, budget):
    """日结工或一次明示授权的采购。每轮仍走普通的日末结算。"""
    require(g["phase"] == "shop" and 1 <= days <= 28, "仅营业期间可批量经营 1 至 28 天。")
    require(budget is None or (type(budget) is int and budget > 0), "采购预算必须为正整数。")
    require(not budget or trade.active(g, "Iris"), "委托采购前请先 hire Iris。")
    require(not due_today(g), "今天是交货日，请亲自决定。")
    worked = income = 0
    for _ in range(days):
        day = g["day"]
        if budget:
            lots = market(g)
            picks = [(lots[k]["price"], k) for k, good in trade.appraisal(g, lots).items()
                     if good and (g.get("campaign", {}).get("catalog_version") or "空响" in lots[k]["skin"]) and not trade.avoid(g, k)]
            if picks:
                price, k = min(picks)
                if price > budget or price + rent(g) > g["cash"]:
                    g["notes"].append(f"{k} 要 {price}，超预算或预留周租后不足，未买。")
                else:
                    act(g, "buy", k)
                    g["notes"].append(f"Iris 已代购 {k}，原封留给店主。")
                break
        trip = g["trip"]
        income += enterprise.work(g)
        worked += 1
        stop = day_passes(g)
        if (stop or g["pending"] or g["phase"] != "shop" or g["cash"] < 0
                or (trip and not g["trip"]) or day % 7 == 0):
            break
        if due_today(g):
            g["notes"].append("今天是交货日，留给店主安排。")
            break
    if worked:
        g["notes"].insert(0, f"批量整理 {worked} 天，收入 {income} 点。")


def act(g, cmd, key=None, *, choice=None, sale=None, unlock=False, observe=None, days=1,
        method=None, price=None, budget=None, season=False, text=None):
    """在调用者提供的工作副本上执行。失败由调用者丢弃副本。"""
    if cmd == "knock":
        # 门外的人留一句话。任何时候都能敲，不占店主的日子，也不替店主做决定。
        require(g["scenario"] == "shop", "只有营业季的店门可以敲。")
        require(isinstance(text, str) and 0 < len(text) <= 80 and text == text.strip()
                and text.isprintable() and "「" not in text and "」" not in text,
                "请用 --text 留一句话，80 个字以内，不换行，不用直角引号。")
        door = g.setdefault("door", [])
        # new --daily：结账当天的敲门只留字条，隔天才接着开。
        # 能让店重新开门的那一敲永远放行，哪怕门缝已经满了，否则店会被自己的字条堵死。
        opens = bool(g.get("waiting")) and not (g.get("daily") and g.get("stopped") == today())
        require(opens or g.get("unread", 0) < 40,
                "门缝里塞满了。明天再敲，店就开门。" if g.get("waiting") else "门缝里塞满了。先等店主看完。")
        door.append([g["day"], text])
        g["unread"] = g.get("unread", 0) + 1
        if opens:
            g.pop("waiting", None)
            g.pop("stopped", None)
        return
    require(not g.get("waiting"), WAIT)
    if "campaign" in g and g["phase"] in ("closing", "end"):
        require(cmd in actions(g), "季末请用 next 继续，或 close 歇业。")
        if cmd == "close":
            g["phase"] = "end"
            g["notes"].append("钥匙挂在门后。想回来时用 next。")
        else:
            g["day"] += 1
            g.update(phase="shop", season=season_name(g["day"]))
            g["notes"].append(f"{g['season']} · 摊主换了新货。周租 {rent(g)}。map 看当季航线。")
        return
    if cmd == "spring":
        require("spring" in actions(g), "开春要先在秋季打烊，并签下春租或买下铺面。")
        open_spring(g)
        return
    require(g["phase"] != "end", "这局已结束。用另一个 --save 开新局。")
    if cmd == "resolve":
        require(key and key == g["pending"], "待决事件编号不符。")
        if key == "survey":
            require("campaign" in g and not (sale or unlock or observe), "请按考察来电回信。")
            expeditions.answer(g, choice)
        elif key == "E18":
            letter_reply(g, choice, sale, unlock, observe)
        elif key in egypt.STAGES:
            require(not (sale or unlock or observe), "日舟只接受 --choice。")
            egypt.reply(g, choice, EGYPT_OFFSET)
        elif key in shanhai.STAGES:
            require(not (sale or unlock or observe), "南山手卷只接受 --choice。")
            shanhai.reply(g, choice, SHANHAI_OFFSET)
        elif key in crossings.STAGES:
            require(not (sale or unlock or observe), "本站电报只接受 --choice。")
            opening = [lot(g, f"G{n}", "market")["skin"].split(" · ")[0] for n in (1, 2, 3)]
            crossings.reply(g, choice, CROSSING_OFFSET, opening)
        elif key in voyage.STAGES:
            require(not (sale or unlock or observe), "海上电报只接受 --choice。")
            voyage.reply(g, choice, ORDINARY_COUNT)
        else:
            require(not (sale or unlock or observe), "潮沟没有这些交易选项。")
            require(choice in ("A", "B"), "潮沟只能选 A 或 B。")
            if choice == "B":
                require(g["cash"] >= 650, "租艇费不足。")
                post(g, -650, "租艇")
            g["trip"]["route"] = choice
            g["pending"] = None
            g["notes"].append("已回电 A。Hazel 说好，明天按期回船。" if choice == "A"
                              else "已回电 B。小艇今晚进潮沟，明天回船。")
            if choice == "B" and "voyage" not in g:
                g["notes"].append("附言 · 老船长说，想让远处的船认得家，店里总得有件舍不得卖的东西。")
        if "campaign" in g:
            expeditions.invitation(g, key, choice)
        return
    require(not g["pending"], "请先回复电报。")
    require(not (sale or choice or observe), "仅 resolve 接受回电选项。")
    if cmd in ("lead", "auction", "build", "exhibit", "next"):
        require("campaign" in g and cmd != "next", "请检查当前模式和季末状态。")
        if cmd == "lead":
            expeditions.lead(g, key)
        else:
            enterprise.act(g, cmd, key, FACES)
            day_passes(g)
        return
    if cmd == "unseal":
        require("campaign" in g, "这个剧本没有待拆信件。")
        expeditions.unseal(g, key, FACES)
        return
    if cmd == "dispatch" and "campaign" in g:
        expeditions.launch(g, key)
        day_passes(g)
        return
    if cmd == "batch":
        batch(g, days, budget)
        return
    if cmd in trade.COMMANDS:
        trade.act(g, cmd, key, FACES, market(g), method=method, price=price, season=season)
        if cmd in ("cut", "show"):
            expeditions.record_action(g, key, cmd)
        if cmd == "cut":
            day_passes(g)
        return
    if cmd == "advance":
        require(g["phase"] != "closing", "请先结清最后一批货或用 close 打烊。")
        require(not key and not unlock and 1 <= days <= 28, "推进范围为 1 至 28 天。")
        require(g["phase"] != "spring", "请用 epilogue 取回相机。")
        for _ in range(days):
            was_away = bool(g["trip"])
            grew = day_passes(g)
            if (grew or due_today(g) or g["phase"] in ("end", "spring", "closing") or g["pending"]
                    or (was_away and not g["trip"]) or g["cash"] < 0):
                break
        return
    require(cmd != "board", "请用只读指令查看柜台。")
    name = cmd + (" " + key if key else "") + (" --unlock" if unlock else "")
    if cmd == "inscribe":
        s = g["stones"].get(key)
        require(s and s["state"] == "kept", "寄语只写给锁在抽屉里的私藏。先 keep。")
        require("words" not in s, "这张卡背面已经写过了。墨干了，改不了。")
        require(valid_words(text), f"请用 --text 写一句话，{LINE} 个字以内，不换行，不用直角引号。")
    elif cmd == "redeem":
        s = g["stones"].get(key)
        require(s and s["state"] == "sold", "只能赎回敲开后卖出的标本。原封卖掉的找不回来。")
        require(not s.get("redeemed"), "这件已经赎回过一次。再卖出去，就真的走了。")
        require(g["cash"] >= redeem_cost(g, key), f"赎回 {key} 要 {redeem_cost(g, key)} 点，店里不够。")
    elif cmd == "split":
        s = g["stones"].get(key)
        require(s and s["state"] == "kept", "先把它 keep 进抽屉，再决定拆不拆。")
        require(splittable(s), "只有没加工过的对件拆得开。" if "campaign" in g else "只有没加工过的「双月」拆得开。")
    elif cmd == "send":
        s = g["stones"].get(key)
        require(s and s["state"] == "kept", "寄出去的得是你自己留下的。先 keep。")
        require(g.get("display") != key, "它还在展柜里。先 hide 收回抽屉。")
    elif cmd == "renew":
        require(not g.get("lease"), "春天的事已经定了。")
        require(g["cash"] >= SPRING_RENT, f"春租要 {SPRING_RENT} 点，店里不够。")
    elif cmd == "deed":
        require(g.get("lease") != "deed", "房契已经在你手里了。")
        require(g["cash"] >= deed_cost(g), f"买下铺面要 {deed_cost(g)} 点，店里不够。")
    require(name in actions(g), "当前不能这样操作，请看 actions。私人藏品须先 release 编号 --unlock。")
    if cmd == "close":
        close(g)
        return
    if cmd == "inscribe":
        g["stones"][key]["words"] = text
        g["notes"].append(f"你在 {key} 的标本卡背面写了一句。墨干了就改不了。")
        return
    if cmd == "split":
        s = g["stones"][key]
        other = {k: v for k, v in s.items() if k != "words"}
        s["half"], other["half"] = "左", "右"
        g["stones"][twin(key)] = other
        g["notes"] += [f"你把 {key} 的两片分开放。左半还叫 {key}，右半记作 {twin(key)}。",
                       "拆开以后，每一半只值整对的三分之一。它们还合得上，只是账上不再算一件。"]
        return
    if cmd == "send":
        s = g["stones"][key]
        lines = parcel(g, key)
        s.update(state="sent", sent=g["day"])
        g["notes"] += [f"你把 {key} 包好，写上门外那个人的名字。寄出去的东西不记账，也赎不回来。",
                       *lines, "把上面这几行抄给收件人，就算寄到了。"]
        g["journal"].append(f"{stamp(g['day'], g)} · {key} 寄给了门外的人。")
        if other_half(g, key, "kept"):
            g["notes"].append(f"收拾柜台时，你发现留下的那张标本卡比平常厚一点。  card {twin(key)}")
        return
    if cmd == "redeem":
        s = g["stones"][key]
        cost = redeem_cost(g, key)
        post(g, -cost, "赎回 " + key)
        who = s.get("buyer")
        g["notes"].append(f"{who} 想了很久，把 {key} 包回原来那张纸里。" if who else
                          f"你在集市尽头找到了收走 {key} 的行商。")
        g["notes"].append(redeem_quote(g, key))
        g["notes"].append(f"{key} 回来了，锁进私人抽屉。下回再卖出去，就赎不回来了。")
        s.update(state="kept", redeemed=True)
        return
    if cmd == "renew":
        post(g, -SPRING_RENT, "春季租约")
        g["lease"] = "renew"
        g["notes"].append(f"春天的租约签好了，付了 {SPRING_RENT} 点。房东把钥匙推回给你，说开春见。")
        return
    if cmd == "deed":
        cost = deed_cost(g)
        post(g, -cost, "买下铺面")
        g["lease"] = "deed"
        g["notes"].append(f"房契上写的是「{g.get('name', DEFAULT_NAME)}」。房东把 {cost} 点数了两遍，"
                          "说这条街上头一回有铺子把自己买了下来。")
        return
    if cmd == "epilogue":
        letter_day(g)
        return
    if cmd == "work":
        wage = enterprise.work(g)
        line = CHORES[draw(g, "chore", g["day"]).randrange(len(CHORES))]
        g["notes"].append(line.replace("120", str(wage)))
    elif cmd == "dispatch":
        post(g, -fare(key), f"Finn 与 Hazel {travel(key)} 日考察含往返")
        g.update(camera="随队", trip=dict(launch=g["day"], route=None, site=key, back=g["day"] + travel(key)))
        g["notes"].append(f"Finn 和 Hazel 启程前往{SITES.get(key, '雾湾岛')}，来回 {travel(key)} 天。你可以继续经营。")
    elif cmd == "buy":
        s = market(g)[key]
        if trade.screened(g, key):
            s.update(checked=True, hint=trade.opinion(g, key, s))
        if "campaign" in g:
            minerals.generate(g, key, s)
            if s["checked"]:
                s["warning"] = minerals.suspect(g, key)
            if key in g["campaign"].get("assays", {}):
                s["assay"] = g["campaign"]["assays"][key]
        post(g, -s["price"], "买入 " + key)
        g["stones"][key] = s
        g["notes"].append(f"{key} 进店了。" + ("Iris 的意见夹在包纸里。" if s["checked"] else "可请 Iris 鉴定，或直接开石。"))
    else:
        s = g["stones"][key]
        if cmd in ("inspect", "sell", "keep"):
            expeditions.record_action(g, key, cmd)
        if cmd == "sight":
            s["seen"] = True
            g["sight"] -= 1
            g["notes"].append(f"透过空眼石看见了 {glimpse(g, key, s)[0]}。剩余 {g['sight']} 次。")
            return
        if cmd == "inspect":
            post(g, -40, "Iris 鉴定 " + key)
            s.update(checked=True, hint=trade.opinion(g, key, s))
            if s["source"] == "market" and ("mineral" in s or "fake" in s):
                s["warning"] = minerals.suspect(g, key)
            g["notes"].append("Iris · " + item(g, key)["Iris"])
        elif cmd == "open":
            post(g, -20, "开石 " + key)
            s["state"] = "open"
            if "fieldsite" in s:
                g["campaign"]["records"][s["fieldsite"]]["opened"] = True
            g["notes"].append(f"{key} · " + "　".join(glimpse(g, key, s)))
            if "fake" in s:
                trade.note(g, f"复检不符 · 进价 {s['price']}，现卖按问题货报价 {quote(g, s)}。可留样或按实情转卖。")
            elif "mineral" in s:
                title, _ = minerals.epithet(s["mineral"])
                if title:
                    g["journal"].append(f"{stamp(g['day'], g)} · {key} · 店里的暗语「{title}」")
        else:
            if cmd == "sell":
                price = quote(g, s)
                post(g, price, "成交 " + key)
                s["state"] = "sealed_sale" if s["state"] == "raw" else "sold"
                s["sold_for"] = price
                s.pop("buyer", None)
                notice = "（按问题货明示出售）" if "fake" in s and s["state"] == "sold" else ""
                g["notes"].append(f"{key} 成交{notice}，收到 {price} 点。")
                if s.get("words"):
                    g["notes"].append(trade.GONE)
            else:
                s["state"] = "kept" if cmd == "keep" else "open"
                g["notes"].append(f"{key} 已" + ("锁进抽屉。" if cmd == "keep" else "放回柜台。"))
            return
    day_passes(g)
