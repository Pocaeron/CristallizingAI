"""柜台、委托、工坊和雇员。顾客与加工使用独立随机流，读菜单不消耗机会。"""

from .field import draw, post, require

STYLES = {"natural": "天然裂面", "polish": "磨边", "ball": "球体", "wand": "权杖"}
FEES = {"polish": 35, "ball": 95, "wand": 70}
STAFF = {"Iris": 90, "Vivian": 160}
PATRONS = ("June", "Arlo", "Mira", "Leon", "Nina", "Theo")
IRIS = {
    True: {"锯齿边": "锯齿缝里露着一线色带，没断。值得一开。",
           "薄皮": "皮薄，对着灯能透出一圈色带。值得一开。",
           "石英细脉": "细脉一路通到里头，色带是连着的。值得一开。"},
    False: {"锯齿边": "缝里灰扑扑的，没见色带。我会压低出价。",
            "薄皮": "皮是薄，灯下一片死白。我会压低出价。",
            "石英细脉": "细脉走到一半就断了。我会压低出价。"},
}
# 客人各有来意。只在接单前后提一句，不影响报价。
REASONS = ("说要摆在钢琴上", "给女儿的自然课用", "想凑一对书挡", "送给下周出海的朋友",
           "说候诊室的墙太白了", "说是输了一个赌", "要放进新搬的空书房", "替自家铺子的橱窗挑的")
COMMANDS = ("accept", "deliver", "cut", "list", "unlist", "show", "hide", "hire", "scout")


def note(g, text):
    g["notes"].append(text)
    g.setdefault("shop_events", []).append(f"秋 {g['day']} 日 · {text}")


def value(s, faces):
    return s["finish"]["value"] if "finish" in s else faces[s["grade"]][2]


def style(s):
    return s.get("finish", {}).get("style", "natural")


def active(g, name):
    return g["phase"] == "shop" and g.get("staff", {}).get(name, 0) >= g["day"]


def opinion(g, k, s):
    # 同一标本，进货前后只能得到同一判断。
    return (s["grade"] >= 2) == (draw(g, "iris", k).random() < .85)


def iris_says(skin, hint):
    parts = skin.split(" · ")
    lines = IRIS[bool(hint)]
    return lines.get(parts[1] if len(parts) == 3 else "", lines["锯齿边"])


def screened(g, k):
    return active(g, "Iris") or k in g.get("scouted", [])


def appraisal(g, market):
    return {k: opinion(g, k, s) for k, s in market.items() if screened(g, k)}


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
                            why=draw(g, "why", code).choice(REASONS))
    # 接下委托后，即使当晚同一个人又买了别的，原报价仍按签约时算。
    contract = current(g)
    if contract:
        orders[contract["id"]] = contract["terms"]
    return orders


def current(g):
    return g.get("orders", {}).get(str((g["day"] - 1) // 7 + 1))


def fits(s, order):
    return (s["state"] == "open" and not s.get("ask") and "price" in s
            and not s.get("finish", {}).get("broken")
            and style(s) == order["style"] and (style(s) != "natural" or s["grade"] > 0))


def payout(s, order, faces):
    return min(order["cap"], value(s, faces) + order["premium"])


def record_sale(g, k, price, name):
    s = g["stones"][k]
    s.pop("ask", None)
    s["state"] = "sold"
    post(g, price, "成交 " + k)
    buyers = g.setdefault("patrons", {})
    buyers[name] = buyers.get(name, 0) + 1
    note(g, f"{name} 带走了 {k}，付了 {price} 点。")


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
    return dict(fee=FEES[method], grain=("暗裂多", "纹理交错", "纹路顺")[fit],
                risk=risk, low=65 + 10 * fit, high=145 + 15 * fit)


def workshop(g, k, faces):
    s = g["stones"].get(k)
    require(g["scenario"] == "shop" and s and "price" in s and s["state"] == "open"
            and "finish" not in s and not s.get("ask"), "只可试算未挂牌、未加工的普通柜台标本。")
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
    if cmd == "accept":
        require(not current(g) and k in offers(g), "本周只能接一单。请看 board。")
        order = offers(g)[k]
        g.setdefault("orders", {})[str(order["due"] // 7)] = dict(id=k, state="接单", terms=order)
        note(g, f"接下 {order['name']} 的 {k}。{order['due']} 日结束前交货，逾期赔 80。")
    elif cmd == "hire":
        require(k in STAFF and not active(g, k), "请检查雇员姓名或在岗日期。")
        require(not season or g["day"] <= 7, "季约只在首周签订。")
        cost = STAFF[k] * (3 if season else 1)
        require(g["cash"] >= cost, "合约费用不足。")
        last = 28 if season else min(28, g["day"] + 6)
        post(g, -cost, k + (" 季约" if season else " 驻店"))
        g.setdefault("staff", {})[k] = last
        note(g, f"{k} 签了季约，驻店到 28 日。" if season
             else f"{k} 驻店到 {last} 日，到期不自动续约。")
    elif cmd == "scout":
        require(k in market and not screened(g, k) and g["cash"] >= 40,
                "请选尚未看过的集市原石，预留 40 点。")
        post(g, -40, "Iris 看货 " + k)
        g.setdefault("scouted", []).append(k)
        note(g, f"Iris 敲了敲 {k}。" + iris_says(market[k]["skin"], opinion(g, k, market[k])))
    else:
        s = g["stones"].get(k)
        require(s, "店里没有这件标本。")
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
            if day == 28:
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
    staff = [f"{n} 至 {d} 日" for n, d in g.get("staff", {}).items() if active(g, n)]
    if staff:
        lines.append("驻店 · " + " / ".join(staff))
    if g.get("orders"):
        lines.append("委托 · " + " / ".join(f"{o['id']} {o['terms']['name']} {o['state']}"
                                              for o in g["orders"].values()))
    if g.get("patrons"):
        lines.append("来客成交 · " + " / ".join(f"{n} ×{v}" for n, v in g["patrons"].items()))
    return lines


def board(g, faces, market):
    require(g["scenario"] == "shop", "柜台委托仅在营业季开放。")
    panel = dict(board=summary(g), offers={}, commands=[], trading=g["phase"] == "shop" and not g["pending"])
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
            if g["day"] <= 7 and g["cash"] >= fee * 3:
                cmds.append("hire " + name + " --season")
    if g["cash"] >= 40:
        cmds += ["scout " + k for k in market if not screened(g, k)]
    if active(g, "Iris") and not (live and live["state"] == "接单" and g["day"] % 7 == 0):
        panel["board"].append("可用 batch --days 7 --budget 180 授权 Iris 买一块看好的空响料。")
    listed = any(s.get("ask") for s in g["stones"].values())
    for k, s in g["stones"].items():
        if s["state"] == "kept":
            if g.get("display") == k:
                cmds.append("hide " + k)
            elif not g.get("display"):
                cmds.append("show " + k)
        if s["state"] == "open":
            if s.get("ask"):
                cmds.append("unlist " + k)
            elif "price" in s and "finish" not in s:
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
        shape = STYLES[o["style"]] + ("（灰石除外）" if o["style"] == "natural" else "（须完好）")
        why = "，" + o["why"] if o.get("why") else ""
        lines.append(f"{code} · {o['name']} 要{shape}{why} · 基价加 {o['premium']}，最高 {o['cap']} · "
                     f"{o['due']} 日结束前交付 · 反悔率 {o['risk']}%")
        lines += [f"  {k} 可交付 {v} 点" for k, v in o["matches"].items()]
    if panel["trading"]:
        lines += ["雇人 · Iris 看货单件 40，驻店一周 90 · Vivian 驻店一周 160，每晚多带一位客人。预付，最晚到 28 日。首周加 --season 可签到季末，收三周的钱。",
                  "寄售 · 挂牌价随时可改，夜里有人肯出这个价就成交。展柜只摆私藏，每晚多引来一位客人。"]
    if panel["commands"]:
        lines.append("可选  " + "  /  ".join(panel["commands"]))
    return "\n".join(lines)
