"""从现有存档生成经营手记，不另存一套账。"""

from . import trade
from .field import local, stamp, term
from .shop import DEFAULT_NAME, back, glimpse, destination, rent, rent_day, sale_percent

PHASES = {"shop": "营业中", "closing": "最后结账", "end": "已打烊",
          "letter": "雾湾来信", "return": "等船回港", "spring": "等到明春"}


def read(g, full=False):
    # 首行是开店本金或短篇期初结余。现金流水不计未卖藏品的估价。
    first, *rows = g["ledger"]
    sales = [row for row in rows if row[2].startswith(("成交 ", "卖出 "))]
    page = dict(kind="business_journal", name=g.get("name", DEFAULT_NAME), season=g["season"],
                day=local(g["day"]) if g["scenario"] == "shop" else g["day"], phase=g["phase"], revision=g["revision"], pending=g["pending"],
                opening=first[1], cash=g["cash"], change=g["cash"] - first[1],
                income=sum(n for _, n, _ in rows if n > 0),
                expense=-sum(n for _, n, _ in rows if n < 0),
                sales=len(sales), turnover=sum(n for _, n, _ in sales))
    if sales:
        day, price, desc = sales[-1]
        key = desc.split(" ", 1)[1]
        s = g["stones"].get(key)
        name = {"B17.left": "左半", "B17.pair": "整对"}.get(key, "原封")
        if s and s["state"] != "sealed_sale":
            name = glimpse(g, key, s)[0]
        page["last_sale"] = dict(day=day, when=stamp(day, g), id=key, name=name, price=price)
    if "campaign" in g:
        page["campaign"] = True
        if full:
            page["chronicle"] = g["journal"]
    if full:
        page["ledger"] = g["ledger"]
    if g["scenario"] == "letter":
        page["B17"] = g["pair"]
        if g["phase"] in ("letter", "return"):
            page["due"] = [[day, n, label] for day, n, label in
                           [(19, -900, "工资"), (21, 1200, "尾款")] if day > g["day"]]
        return page

    page["trade"] = trade.summary(g)
    if full:
        page["events"] = g.get("shop_events", [])
    page["wages"] = sum(n for _, n, reason in rows if reason == "整理旧标本")
    page["stock"] = {state: sum(s["state"] == state for s in g["stones"].values())
                     for state in ("raw", "open", "kept")}
    page["collection"] = {k: glimpse(g, k, s)[0] for k, s in g["stones"].items()
                          if s["state"] == "kept"}
    if g["phase"] == "shop":
        page.update(rent_day=local(rent_day(g)), rent=rent(g), available=g["cash"] - rent(g))
    if g["phase"] in ("shop", "closing"):
        page["next_percent"] = sale_percent(g)
    page["lease"] = g.get("lease")
    page["words"] = {k: s["words"] for k, s in g["stones"].items() if "words" in s}
    if g["trip"]:
        page["return_day"] = local(back(g))
        page["destination"] = destination(g)
    if "due" in g.get("buried", {}):
        page["seed_due"] = local(g["buried"]["due"])
    return page


def render(p):
    lines = [p.get("name", DEFAULT_NAME) + " · 经营手记",
             f"{p['season']} {p['day']} 日 · {PHASES[p['phase']]} · 现金 {p['cash']}（{p['change']:+}）",
             f"期初 {p['opening']} · 收入 {p['income']}（成交 {p['sales']} 笔共 {p['turnover']}）"
             f" · 支出 {p['expense']}"]
    if p.get("wages"):
        lines.append(f"其中整理旧标本挣了 {p['wages']} 点。")
    if p.get("rent"):
        lines.append(f"{p['rent_day']} 日收租 {p['rent']}，现在预留后余 {p['available']}。")
    if "stock" in p:
        s = p["stock"]
        lines.append(f"原石 {s['raw']} · 柜台 {s['open']} · 私藏 {s['kept']}")
        if "next_percent" in p:
            lines.append(f"下一笔现卖按基价的 {p['next_percent']}% 收购。")
        if p["collection"]:
            lines.append("抽屉里留着 " + "、".join(f"{k}「{v}」" for k, v in p["collection"].items()))
    else:
        lines.append("B17 留存 " + (" / ".join(p["B17"]) or "无"))
        lines.extend(f"{d} 日 · {label} {n:+}" for d, n, label in p.get("due", []))
    if "last_sale" in p:
        t = p["last_sale"]
        lines.append(f"最近一张收据 · {t['when']} 日，{t['id']} {t['name']}，收了 {t['price']} 点。")
    elif "stock" in p and not p["collection"]:
        if p["phase"] == "end":
            lines.append("打烊了。收据簿上连第一张都没撕。")
        elif p["stock"]["open"]:
            lines.append("柜台上已经有了标本。价签还没写，抽屉也还空着。")
        elif p["stock"]["raw"]:
            lines.append("原石还没敲开。我把第一张空收据压在了它下面。")
        else:
            lines.append("第一张收据还空着。会是谁把它带走呢？")
    for k, words in p.get("words", {}).items():
        lines.append(f"{k} 的卡背面 · 「{words}」")
    if p.get("lease"):
        lines.append("铺面 · 已买下" if p["lease"] == "deed" else "春租 · 已签")
    lines.extend(p.get("trade", []))
    if p.get("chronicle"):
        lines.append("历年纪事")
        lines.extend(p["chronicle"])
    if p.get("events"):
        lines.append("店里发生的事")
        lines.extend(p["events"])
    if "return_day" in p:
        lines.append(f"{p['destination']} · 预计 {p['return_day']} 日归队。")
    if "seed_due" in p:
        lines.append(f"种子将在 {p['seed_due']} 日醒来。")
    if p["pending"]:
        lines.append(f"桌上还有一封电报等着回 · {p['pending']}")
    if "ledger" in p:
        lines.append("流水 · 日期 / 收付 / 余额 / 摘要")
        balance = 0
        for d, n, label in p["ledger"]:
            balance += n
            lines.append(f"{stamp(d, p):>5}  {n:+6}  {balance:6}  {label}")
    return "\n".join(lines)
