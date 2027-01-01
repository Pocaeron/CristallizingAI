"""长线的店务。以绝对周和季结算，支出和收入都进同一本账。"""
from . import cabinet, trade
from .field import draw, post, require, stamp, term

BUILDINGS = {
    "bench": (2100, "加一张工作台，工费减半，崩角风险降低 5 个百分点"),
    "gallery": (4200, "标本馆，每季可主办一次主题展，至少三件不同藏品"),
    "branch": (8500, "港口分店，每周成交两件可得 210 点，寄售多一位客人"),
}
SHOWS = (("原初", "natural"), ("圆周", "ball"), ("棱线", "wand"), ("微光", "polish"))


def topic(g):
    return SHOWS[term(g["day"]) % len(SHOWS)]


def wage(g):
    return 45 if "campaign" in g and g["campaign"]["work"] >= 2 else 120


def work(g):
    amount = wage(g)
    post(g, amount, "整理旧标本")
    if "campaign" in g:
        g["campaign"]["work"] += 1
    return amount


def settle(g):
    c = g["campaign"]
    c["work"] = 0
    trade.rotate_want(g)
    if "branch" in c["buildings"]:
        sales = sum(1 for day, _, label in g["ledger"]
                    if day > g["day"] - 7 and label.startswith("成交 "))
        if sales >= 2:
            post(g, 210, "港口分店分成")
            g["notes"].append("港口分店的信封 · 210 点。")


def pieces(g):
    """同种同形只算一次，拆半不能凑两件。"""
    # 同一品种只占一格，选一件切题的代表作。老标本按原图录编号合并。
    result = {}
    for s in g["stones"].values():
        if s["state"] != "kept" or "fake" in s:
            continue
        name = s.get("mineral", {}).get("name", s["grade"])
        if name not in result or trade.style(s) == topic(g)[1]:
            result[name] = trade.style(s)
    return result


def variety(g):
    return {cabinet.KINDS[s["souvenir"] % len(cabinet.KINDS)] for s in g["stones"].values()
            if "souvenir" in s and s["state"] == "kept"}


def plans(g):
    c = g["campaign"]
    lines = ["扩建与展览 · 每次 build、auction 或 exhibit 占一天。"]
    for k, (cost, effect) in BUILDINGS.items():
        price = "已建" if k in c["buildings"] else f"{cost} 点"
        lines.append(f"build {k} · {price} · {effect}")
    lines += ["deed · 15000 点买下铺面，免周租。各项扩建不要求先买铺。",
              "auction 编号 · 交 90 点送拍已鉴藏、未挂牌的标本。按基价 85% 到 185% 竞拍，三成流拍。每周一次。",
              f"本季展题「{topic(g)[0]}」 · {trade.STYLES[topic(g)[1]]}。现有 {len(pieces(g))} 种展品。",
              "exhibit · 同一品种只选一件私藏参展，优先选切题的。收入 300，每种切题展品另加 110，最多算 6 种。",
              f"百物联展 · 私藏香料、贝壳、植物标本各至少一件，办展另收 150。已备 {len(variety(g))} 类。"]
    return lines


def actions(g):
    c = g["campaign"]
    week = (g["day"] - 1) // 7
    cmds = ["build " + k for k, (cost, _) in BUILDINGS.items()
            if k not in c["buildings"] and g["cash"] >= cost]
    if ("gallery" in c["buildings"] and len(pieces(g)) >= 3
            and c.get("show") != term(g["day"])):
        cmds.append("exhibit")
    if g["cash"] >= 90 and c.get("auction") != week:
        cmds.extend("auction " + k for k, s in g["stones"].items()
                    if s["state"] == "open" and "fake" not in s and not s.get("ask"))
    return cmds


def act(g, cmd, k, faces):
    c = g["campaign"]
    command = cmd if k is None else cmd + " " + k
    require(command in actions(g), "本次条件未满足，请看 plans、余额和可选动作。")
    if cmd == "build":
        cost, detail = BUILDINGS[k]
        post(g, -cost, "扩建 " + k)
        c["buildings"].append(k)
        trade.note(g, "木匠撤走了梯子。" + detail + "。")
    elif cmd == "exhibit":
        title, shape = topic(g)
        n = sum(style == shape for style in pieces(g).values())
        bonus = 150 if len(variety(g)) == len(cabinet.KINDS) else 0
        amount = 300 + 110 * min(n, 6) + bonus
        c["show"] = term(g["day"])
        post(g, amount, "展览 " + title)
        line = f"「{title}」展 · {len(pieces(g))} 种展品，{n} 种切题。门票收入 {amount}。"
        if bonus:
            line += "含百物联展 150 点。"
        trade.note(g, line)
        g["journal"].append(f"{stamp(g['day'], g)} · {line}")
    else:
        c["auction"] = (g["day"] - 1) // 7
        post(g, -90, "送拍 " + k)
        rng = draw(g, "auction", c["auction"])
        if rng.randrange(10) < 3:
            trade.note(g, f"没人举牌。{k} 回到柜台，90 点场地费照付。")
        else:
            s = g["stones"][k]
            price = trade.value(s, faces) * rng.randint(85, 185) // 100
            trade.record_sale(g, k, price, rng.choice(trade.PATRONS))
