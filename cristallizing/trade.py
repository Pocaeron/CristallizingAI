"""柜台、委托、工坊和雇员。顾客与加工使用独立随机流，读菜单不消耗机会。"""

from . import expeditions, minerals
from .field import draw, last_day, local, post, require, stamp

STYLES = {"natural": "天然裂面", "polish": "磨边", "ball": "球体", "wand": "权杖"}
FEES = {"polish": 35, "ball": 95, "wand": 70}
STAFF = {"Iris": 90, "Vivian": 160}
PATRONS = ("June", "Arlo", "Mira", "Leon", "Nina", "Theo")
GONE = "你写在卡背面的那句话，也跟着走了。"
IRIS = {
    True: {"锯齿边": "锯齿缝里露着一线色带，没断。值得一开。",
           "薄皮": "皮薄，对着灯能透出一圈色带。值得一开。",
           "石英细脉": "细脉一路通到里头，色带是连着的。值得一开。"},
    False: {"锯齿边": "缝里灰扑扑的，没见色带。我会压低出价。",
            "薄皮": "皮是薄，灯下一片死白。我会压低出价。",
            "石英细脉": "细脉走到一半就断了。我会压低出价。"},
    None: {"锯齿边": "缝太窄，灯照不进去。这块我拿不准。",
           "薄皮": "皮上有层水锈，挡着看不清。这块我拿不准。",
           "石英细脉": "细脉拐了个弯就看不见了。这块我拿不准。"},
}
UNSURE = .25
# 前四次成交各有一段故事。往后用旧收据续写来意，不再重复最后一个情节。
PEOPLE = {
    "Leon": dict(
        why=("替自家钟表铺的橱窗挑的", "说橱窗里那块被人问了三回价", "说这回是给自己的", "想给教他修表的师傅挑一份谢礼"),
        visits=("他把石头举到耳边听了听，像在听一只停了的表。",
                "Leon 说上回那块摆进橱窗以后，来修表的人多了，修完都要问一句石头卖不卖。",
                "他这次没还价。临走把你柜台上慢了四分钟的座钟拨准了。",
                "Leon 进门先看钟。还准。他点点头，才去看石头。")),
    "Nina": dict(
        why=("给班上的自然课用", "说上一块被孩子们摸得发亮", "说有个学生想知道石头里面为什么是空的", "要给孩子们的画展配一件实物"),
        visits=("她问能不能开张收据，抬头写「四年二班」。",
                "Nina 带来一沓画。二十几张蜡笔画的都是上回那块石头，颜色没有两张一样。",
                "她说总坐最后一排的那个孩子，这学期头一回举手，问的是晶洞。",
                "Nina 把一张画留在柜台上。画的是这家店，招牌上的字写错了一个。")),
    "Theo": dict(
        why=("说船舱里缺个压海图的", "说上回那块过了赤道都没裂", "替船上的厨子带一块", "想拿去和邻船的水手换枚硬币"),
        visits=("他掂了掂分量，说压海图正好。",
                "Theo 晒黑了一圈。他说上回那块现在压着一张航线图，图上的旧港被咖啡杯盖住了。",
                "他说夜里值班拿手电照它，能照出一小片不晃的海。",
                "Theo 在柜台上留了一枚外国硬币，说不是钱，是压舱的。")),
    "Mira": dict(
        why=("说候诊室的墙太白了", "说候诊的人现在不看手机，看石头", "说治疗椅正上方也得放一块", "想给看完牙的小朋友挑件礼物"),
        visits=("她用两根手指捏着石头看，像在看一张片子。",
                "Mira 说有位老先生每次都坐在石头对面。上礼拜他其实没约诊。",
                "她说孩子们张着嘴的时候只能盯着天花板，总得有点东西可看。",
                "Mira 留下一把新牙刷，说是给看店的。你不太确定她指的是谁。")),
    "Arlo": dict(
        why=("要放进新搬的空书房", "说书房里现在有一块石头和一把椅子", "想凑一对书挡", "说书架上只剩一掌宽的空位了"),
        visits=("他说新家什么都还没有，先买块石头镇一镇。",
                "Arlo 说书架到了。上回那块放在最上层，够不着，每天抬头看一眼。",
                "他这回带了卷尺，量了石头，又量了一本很厚的书。",
                "Arlo 说书房满了。他问你这儿收不收书。")),
    "June": dict(
        why=("说要摆在钢琴上", "说钢琴上那块该有个伴", "说是输了一个赌", "说这回轮到老伴挑了"),
        visits=("她摘了手套才肯碰石头，指甲剪得很短。",
                "June 说弹到低音的时候，钢琴上那块石头会跟着嗡一声。调音师找了一下午，没找出毛病。",
                "她说那个赌是跟老伴打的，赌这家店开不过一季。她很高兴自己输了。",
                "June 在门口站了一会儿，哼完两小节才推门进来。")),
}
COMMANDS = ("assay", "accept", "deliver", "cut", "list", "unlist", "show", "hide", "hire", "scout")


def note(g, text):
    g["notes"].append(text)
    g.setdefault("shop_events", []).append(f"{stamp(g['day'], g)} 日 · {text}")


def value(s, faces):
    if "souvenir" in s:
        return s["appraisal"]
    whole = s["finish"]["value"] if "finish" in s else minerals.price(s, faces[s["grade"]][2])
    # 拆开的一半只值整对的三分之一。合在一起才是那个价。
    return whole // 3 if "half" in s else whole


def style(s):
    return s.get("finish", {}).get("style", "natural")


def active(g, name):
    return g["phase"] == "shop" and g.get("staff", {}).get(name, 0) >= g["day"]


def opinion(g, k, s):
    # 同一标本，进货前后只能得到同一判断。四块里有一块她不肯下结论。
    if draw(g, "iris-unsure", k).random() < UNSURE:
        return None
    return (s["grade"] >= 2) == (draw(g, "iris", k).random() < .85)


def iris_says(skin, hint):
    parts = skin.split(" · ")
    lines = IRIS[hint if hint is None else bool(hint)]
    return lines.get(parts[1] if len(parts) == 3 else "", lines["锯齿边"])


def screened(g, k):
    return active(g, "Iris") or k in g.get("scouted", [])


def avoid(g, k):
    if "campaign" not in g:
        return False
    if k in g["campaign"].get("assays", {}):
        return minerals.fake(g, k)
    return minerals.suspect(g, k)


def appraisal(g, market):
    return {k: opinion(g, k, s) for k, s in market.items() if screened(g, k)}


# 熟客近况只用来叙事，不参与订单定价或验货。
RETURNING = {
    "Leon": ("想给橱窗里的怀表换个搭档", "要送给刚学会拆表的徒弟", "说今天有位客人拿修表钱托他捎一件"),
    "Nina": ("准备让两个班交换标本看", "想让孩子们闭着眼摸一摸再画", "要给毕业班留一件纪念品"),
    "Theo": ("要带去下一站的港口换故事", "说这趟有个第一次出海的孩子", "想给守灯塔的老朋友捎一件"),
    "Mira": ("说候诊室又添了一扇窗", "替隔壁诊室的同事跑一趟", "要给等孩子看牙的家长留点看头"),
    "Arlo": ("说街角的旧书店肯拿书换石头了", "想送给借走他最后一本诗集的人", "说把书捐给了图书馆，空出了一格"),
    "June": ("在替学生挑第一场独奏会的贺礼", "说琴房新装了盏灯，想试试光", "要带给巡演时替她翻谱的人"),
}


def last_purchase(g, name):
    """从后往前查仍在客人手里的货，兼容旧档和赎回再售。"""
    for _, _, entry in reversed(g.get("ledger", [])):
        if not entry.startswith("成交 "):
            continue
        key = entry.removeprefix("成交 ")
        s = g["stones"].get(key)
        if s and s.get("buyer") == name and s["state"] == "sold":
            return key, s
    return None


def visit_reason(g, name, repeat):
    story = PEOPLE[name]["why"]
    if repeat == 1 and not last_purchase(g, name):
        return "带着上回的收据，想重新挑一件"
    if repeat < len(story):
        return story[repeat]
    # 每周独立排好每位熟客的近况。查看、读档不重抽，同周再成交后换一句。
    reasons = RETURNING[name]
    offset = repeat - len(story)
    rng = draw(g, "patron-news", f"{name}/{(g['day'] - 1) // 7}")
    cycle = rng.sample(reasons, len(reasons))
    why = cycle[offset % len(cycle)]
    purchase = last_purchase(g, name)
    if not purchase:
        return why
    key, s = purchase
    label = s.get("mineral", {}).get("name", "")
    receipt = f"{label}（{key}）" if label else f" {key} "
    return f"带着{receipt}的旧收据来，{why}"


def offers(g):
    week = (g["day"] - 1) // 7 + 1
    rng = draw(g, "orders", week)
    names = rng.sample(PATRONS, 2)
    orders = {}
    for tag, name, shape, premium, cap, risk in (
        ("A", names[0], "natural", 180, 1450, 10),
        ("B", names[1], rng.choice(list(FEES)), 465, 1850, 30)
    ):
        repeat = g.get("patrons", {}).get(name, 0)
        code = f"W{week}{tag}"
        orders[code] = dict(name=name, style=shape, due=week * 7,
                            premium=premium + min(2, repeat) * 30, cap=cap,
                            risk=max(5, risk - repeat * 5), previous=repeat,
                            why=visit_reason(g, name, repeat))
    if "campaign" in g:
        want = g["campaign"].get("want")
        if want:
            patron = draw(g, "collector", week).choice([n for n in PATRONS if n not in names])
            orders[f"W{week}C"] = dict(name=patron, style="natural", due=week*7, cap=2600,
                                      premium=0, risk=15, want=want)
    # 接下委托后，即使当晚同一个人又买了别的，原报价仍按签约时算。
    contract = current(g)
    if contract:
        orders[contract["id"]] = contract["terms"]
    return orders


def current(g):
    return g.get("orders", {}).get(str((g["day"] - 1) // 7 + 1))


def rotate_want(g):
    """上周以前见过的样本才会引来点名客。锁定后，卖掉或换样都不会重抽。"""
    c = g["campaign"]
    last = c.pop("want", None)
    if draw(g, "collector-visit", g["day"]).randrange(100) >= 40:
        return
    choices = {}
    for _, p in minerals.revealed(g):
        if last and p["name"] == last["name"]:
            continue
        detail = p["feature"] or p["form"]
        choices[p["name"]] = dict(name=p["name"], color=p["color"], detail=detail)
    if choices:
        c["want"] = draw(g, "wish", g["day"]).choice(list(choices.values()))


def fits(s, order):
    if "want" in order:
        return ("fake" not in s and s["state"] == "open" and not s.get("ask")
                and not s.get("finish") and not s.get("half")
                and s.get("mineral", {}).get("name") == order["want"]["name"])
    return ("fake" not in s and s["state"] == "open" and not s.get("ask") and "price" in s
            and not s.get("finish", {}).get("broken")
            and style(s) == order["style"] and (style(s) != "natural" or s["grade"] > 0))


def payout(s, order, faces):
    if "want" in order:
        p, want = s["mineral"], order["want"]
        bonus = int(p["color"] == want["color"]) + int(want["detail"] in (p["form"], p["feature"]))
        return min(order["cap"], value(s, faces) * (1 + bonus) + 120)
    return min(order["cap"], value(s, faces) + order["premium"])


def record_sale(g, k, price, name):
    s = g["stones"][k]
    expeditions.record_action(g, k, "sell")
    s.pop("ask", None)
    returned = g.get("patrons", {}).get(name) == 1 and not last_purchase(g, name)
    s.update(state="sold", sold_for=price, buyer=name)
    post(g, price, "成交 " + k)
    buyers = g.setdefault("patrons", {})
    buyers[name] = buyers.get(name, 0) + 1
    note(g, f"{name} 带走了 {k}，付了 {price} 点。")
    visits = PEOPLE[name]["visits"]
    if returned:
        note(g, f"{name} 笑着说：「这一件，你可得让我多留几天。」")
    elif buyers[name] <= len(visits):
        note(g, visits[buyers[name] - 1])
    if s.get("words"):
        note(g, GONE)


def deliver(g, k, s, faces):
    contract = current(g)
    require(contract and contract["state"] == "接单", "本周没有待交付的委托。")
    code = contract["id"]
    order = offers(g)[code]
    require(fits(s, order), "标本与委托不符，或仍在挂牌。请看 board。")
    name = order["name"]
    contract["item"] = k
    if draw(g, "cancel", code).randrange(100) < order["risk"]:
        contract["state"] = "买家反悔"
        excuse = draw(g, "excuse", code).choice([
            "家里那位说，再买就得连柜子一起换了。",
            "对不起。我刚量了一下，展示柜还差半厘米。",
            "给朋友买的，结果她昨天自己买了一块。",
            "我以为尾款今天能到。能把盒子先放回去吗？",
        ])
        note(g, f"{name} 把包好的盒子推了回来。「{excuse}」"
                f"{code} 撤单，{k} 留在柜台，不扣违约金。")
    else:
        contract["state"] = "已交付"
        record_sale(g, k, payout(s, order, faces), name)


def prospects(g, k, method):
    # 针对这块料的不同走刀方向各自评估。料况只提示风险，不透露成品。
    fit = draw(g, "grain", f"{k}/{method}").randrange(3)
    risk = (28, 16, 7)[fit] + {"polish": -4, "wand": 0, "ball": 5}[method]
    bench = "bench" in g.get("campaign", {}).get("buildings", [])
    if bench:
        risk = max(0, risk - 5)
    return dict(fee=FEES[method] // (2 if bench else 1), grain=("暗裂多", "纹理交错", "纹路顺")[fit],
                risk=risk, low=65 + 10 * fit, high=145 + 15 * fit)


def workshop(g, k, faces):
    s = g["stones"].get(k)
    require(g["scenario"] == "shop" and s and "price" in s and "fake" not in s and s["state"] == "open"
            and "finish" not in s and not s.get("ask") and "half" not in s,
            "只可试算未挂牌、未加工、没拆开的普通柜台标本。")
    return dict(stone=k, base=value(s, faces), cuts={m: prospects(g, k, m) for m in FEES})


def cut(g, k, method, faces):
    require(method in FEES, "请选择 polish、ball 或 wand。")
    plan = workshop(g, k, faces)
    spec = plan["cuts"][method]
    require(g["cash"] >= spec["fee"], "工费不足。")
    rng = draw(g, "finish", f"{k}/{method}")
    broken = rng.randrange(100) < spec["risk"]
    rate = rng.randint(15, 45) if broken else rng.randint(spec["low"], spec["high"])
    price = max(1, plan["base"] * rate // 100)
    label = "崩了角" if broken else ("纹路亮了起来" if rate > 100 else "磨掉了最亮的一层")
    post(g, -spec["fee"], f"{STYLES[method]}加工 {k}")
    g["stones"][k]["finish"] = dict(style=method, value=price, result=label, broken=broken)
    note(g, f"{k} · {STYLES[method]}，{label}。基价从 {plan['base']} 变为 {price}。")


def act(g, cmd, k, faces, market, *, method=None, price=None, season=False):
    require(g["phase"] == "shop" or (cmd == "hide" and g["phase"] == "closing"),
            "这些操作只在营业期间开放。")
    if cmd == "assay":
        require("campaign" in g and k in market, "请选长线集市尚未买入的原石。")
        c = g["campaign"]
        require(k not in c.get("assays", {}), "这件有报告了。")
        require(g["cash"] >= minerals.ASSAY_FEE, "验货费不足。")
        post(g, -minerals.ASSAY_FEE, "验货 " + k)
        result = minerals.assay_result(g, k)
        c.setdefault("assays", {})[k] = result
        note(g, f"{k} · 商会验货 · {result}。")
    elif cmd == "accept":
        require(not current(g) and k in offers(g), "本周只能接一单。请看 board。")
        order = offers(g)[k]
        g.setdefault("orders", {})[str(order["due"] // 7)] = dict(id=k, state="接单", terms=order)
        note(g, f"接下 {order['name']} 的 {k}。{local(order['due'])} 日结束前交货，逾期赔 80。")
    elif cmd == "hire":
        require(k in STAFF and not active(g, k), "请检查雇员姓名或在岗日期。")
        require(not season or local(g["day"]) <= 7, "季约只在每季首周签订。")
        cost = STAFF[k] * (3 if season else 1)
        require(g["cash"] >= cost, "合约费用不足。")
        end = last_day(g["day"])
        last = end if season else min(end, g["day"] + 6)
        post(g, -cost, k + (" 季约" if season else " 驻店"))
        g.setdefault("staff", {})[k] = last
        note(g, f"{k} 签了季约，驻店到 28 日。" if season
             else f"{k} 驻店到 {local(last)} 日，到期不自动续约。")
    elif cmd == "scout":
        require(k in market and not screened(g, k) and g["cash"] >= 40,
                "请选尚未看过的集市原石，预留 40 点。")
        post(g, -40, "Iris 看货 " + k)
        g.setdefault("scouted", []).append(k)
        note(g, f"Iris 敲了敲 {k}。" + iris_says(market[k]["skin"], opinion(g, k, market[k])))
        if "campaign" in g and minerals.suspect(g, k):
            note(g, minerals.WARNING)
    else:
        s = g["stones"].get(k)
        require(s, "店里没有这件标本。")
        require(s["state"] in ("raw", "sealed_sale") or "fake" not in s
                or cmd not in ("deliver", "cut", "show", "list"),
                "问题货只能按实情现卖、留样或寄送。")
        if cmd == "deliver":
            deliver(g, k, s, faces)
        elif cmd == "cut":
            cut(g, k, method, faces)
        elif cmd == "list":
            require(s["state"] == "open" and type(price) is int and 1 <= price <= 99999,
                    "只可给柜台标本挂牌，价格 1 至 99999。")
            require(not any(x.get("ask") for key, x in g["stones"].items() if key != k),
                    "寄售位已满，请先 unlist 撤牌。")
            s["ask"] = price
            note(g, f"给 {k} 标价 {price}。从今晚起，遇到肯付这个价的客人就成交。")
        elif cmd == "unlist":
            require(s.get("ask"), "这件没有挂牌。")
            del s["ask"]
            note(g, f"{k} 撤牌，回到柜台。")
        elif cmd == "show":
            require(s["state"] == "kept" and not g.get("display"), "展柜只放一件锁定的私藏。")
            g["display"] = k
            note(g, f"{k} 移到展柜，仍为非卖品。")
        elif cmd == "hide":
            require(g.get("display") == k, "展柜里没有这件。")
            del g["display"]
            note(g, f"{k} 回到了私人抽屉。")


def evening(g, faces):
    """每日只结算一次。到期日先看客人，再结约。返回是否要打断批量操作。"""
    stop = False
    day = g["day"]
    for k, s in g["stones"].items():
        if not s.get("ask"):
            continue
        # 额外来客不会重抽第一位客人的预算。每晚只有一件寄售品。
        visitors = 1 + bool(g.get("display")) + active(g, "Vivian")
        if "branch" in g.get("campaign", {}).get("buildings", []):
            visitors += 1
        rng = draw(g, "visitors", day)
        best, visitor = 0, "客人"
        for _ in range(visitors):
            name = rng.choice(PATRONS)
            favorite = draw(g, "taste", name).choice(list(STYLES))
            rate = rng.randint(65, 125) + 40 * (favorite == style(s))
            budget = min(value(s, faces) * rate // 100, rng.randint(600, 5000))
            if budget > best:
                best, visitor = budget, name
            if budget >= s["ask"]:
                record_sale(g, k, s["ask"], name)
                stop = True
                break
        else:
            note(g, f"{visitors} 人问过 {k}，{visitor} 最高愿出 {best}，今晚没卖掉。")
            if day == last_day(day):
                s.pop("ask")
                note(g, f"{k} 季末撤牌。")
        break
    contract = current(g)
    if day % 7 == 0 and contract and contract["state"] == "接单":
        contract["state"] = "逾期"
        post(g, -80, "逾期 " + contract["id"])
        note(g, f"{contract['id']} 逾期，赔了 80 点。")
        stop = True
    for name, last in g.get("staff", {}).items():
        if last == day:
            note(g, f"{name} 的驻店约到期了。")
            stop = True
    return stop


def summary(g):
    lines = []
    if g.get("display"):
        lines.append(f"展柜 {g['display']} · 非卖品")
    for k, s in g["stones"].items():
        if s.get("ask"):
            lines.append(f"挂牌 {k} · {s['ask']} 点")
    staff = [f"{n} 至 {local(d)} 日" for n, d in g.get("staff", {}).items() if active(g, n)]
    if staff:
        lines.append("驻店 · " + " / ".join(staff))
    if g.get("orders"):
        lines.append("委托 · " + " / ".join(f"{o['id']} {o['terms']['name']} {o['state']}"
                                              for o in list(g["orders"].values())[-8:]))
    if g.get("patrons"):
        lines.append("来客成交 · " + " / ".join(f"{n} ×{v}" for n, v in g["patrons"].items()))
    return lines


def board(g, faces, market):
    require(g["scenario"] == "shop", "柜台委托仅在营业季开放。")
    panel = dict(board=summary(g), offers={}, commands=[], trading=g["phase"] == "shop" and not g["pending"])
    if "campaign" in g:
        panel["campaign"] = True
    if g.get("waiting"):
        panel.update(trading=False)
        panel["board"].append("周账已结，等门外的回信。")
        return panel
    if not panel["trading"]:
        if g["phase"] == "closing" and g.get("display"):
            panel["commands"].append("hide " + g["display"])
        panel["board"].append("柜台暂停接单。")
        return panel
    cmds = panel["commands"]
    live = current(g)
    for code, order in offers(g).items():
        if live and (live["id"] != code or live["state"] != "接单"):
            continue
        matches = {k: payout(s, order, faces) for k, s in g["stones"].items() if fits(s, order)}
        panel["offers"][code] = dict(order, matches=matches)
        if live:
            cmds += ["deliver " + k for k in matches]
        else:
            cmds.append("accept " + code)
    for name, fee in STAFF.items():
        if g["cash"] >= fee and not active(g, name):
            cmds.append("hire " + name)
            if local(g["day"]) <= 7 and g["cash"] >= fee * 3:
                cmds.append("hire " + name + " --season")
    if "campaign" in g:
        panel["board"].append("旧港有问题货。scout 初筛可能看错。assay 付 65 点验真，不评品相。开石时自动复检。")
        if g["cash"] >= minerals.ASSAY_FEE:
            cmds += ["assay " + k for k in market if k not in g["campaign"].get("assays", {})]
    if g["cash"] >= 40:
        cmds += ["scout " + k for k in market if not screened(g, k)]
    if active(g, "Iris") and not (live and live["state"] == "接单" and g["day"] % 7 == 0):
        kind = "料" if "campaign" in g else "空响料"
        panel["board"].append(f"可用 batch --days 7 --budget 180 授权 Iris 买一块看好的{kind}。")
    listed = any(s.get("ask") for s in g["stones"].values())
    for k, s in g["stones"].items():
        if "fake" in s:
            continue
        if s["state"] == "kept":
            if g.get("display") == k:
                cmds.append("hide " + k)
            elif not g.get("display"):
                cmds.append("show " + k)
        if s["state"] == "open":
            if s.get("ask"):
                cmds.append("unlist " + k)
            elif "price" in s and "finish" not in s and "half" not in s:
                cmds.append("workshop " + k)
            if not listed or s.get("ask"):
                cmds.append(f"list {k} --price {value(s, faces)}")
    return panel


def render(panel):
    if "cuts" in panel:
        lines = [f"{panel['stone']} · 天然裂面基价 {panel['base']}。加工占一天，无法复原。",
                 "崩角后基价只剩 15% 至 45%，委托不收。以下区间为完好时的基价比例。"]
        for method, c in panel["cuts"].items():
            lines.append(f"{STYLES[method]} · {c['grain']} · 崩角 {c['risk']}% · "
                         f"{c['low']}% 至 {c['high']}% · 工费 {c['fee']} · cut {panel['stone']} --style {method}")
        return "\n".join(lines)
    lines = ["旧港 · 柜台", *panel["board"]]
    if panel["offers"]:
        lines.append("每周限接一单。逾期赔 80，买家反悔则石头退回，双方免赔。只收普通标本。")
    for code, o in panel["offers"].items():
        except_low = "（最低货档除外）" if panel.get("campaign") else "（灰石除外）"
        shape = STYLES[o["style"]] + (except_low if o["style"] == "natural" else "（须完好）")
        why = "，" + o["why"] if o.get("why") else ""
        demand = f"要{shape}{why} · 基价加 {o['premium']}"
        if "want" in o:
            w = o["want"]
            demand = (f"点名要整件未加工的{w['name']} · 偏爱{w['color']}、{w['detail']}。"
                      "每中一项多付一份基价，另加 120")
        lines.append(f"{code} · {o['name']} {demand}，最高 {o['cap']} · "
                     f"{local(o['due'])} 日结束前交付 · 反悔率 {o['risk']}%")
        lines += [f"  {k} 可交付 {v} 点" for k, v in o["matches"].items()]
    if panel["trading"]:
        lines += ["雇人 · Iris 看货单件 40，驻店一周 90 · Vivian 驻店一周 160，每晚多带一位客人。预付，最晚到 28 日。首周加 --season 可签到季末，收三周的钱。",
                  "寄售 · 挂牌价随时可改，夜里有人肯出这个价就成交。展柜只摆私藏，每晚多引来一位客人。"]
    if panel["commands"]:
        lines.append("可选  " + "  /  ".join(panel["commands"]))
    return "\n".join(lines)
