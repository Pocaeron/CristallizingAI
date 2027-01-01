"""长线模式的几种店主。只看屏幕，按季记账。

idle     只整理、只翻季。
keeper   纯守店：集市、委托、寄售、送拍，不出门，不扩建。
curator  守店，另外留几件私藏，建馆办展，够钱就开分店、买铺。
farmer   守店加反复去最便宜的站，来电一律取样（A）。
deep     守店加反复出门，签 Oliver，来电一律深探（C）。
tourist  一有机会就出门，挑没去过的，来电一律观察（B）。用来看神话线多久露面。
mogul    什么都做：轮着去各站（头一趟观察，之后取样，间或换样），留展品、建馆、开分店、买铺，
         神话线一路走到底。用来看一家店开上好几年以后还剩什么可做。
collector 一有机会就出门，挑去得少的，来电一律换样（D），带回的藏品照样卖。
"""
from __future__ import annotations

import collections

from harness import Refused, Shop
from policies import answer, base_value

ENTRY = ("wake", "snow", "stairs", "scroll", "barque")
CHEAP = ("pine", "mist", "dune", "terrace", "creek", "cape")


def season_key(data):
    return data["season"]


def step(shop, style, info, myth):
    d = shop.data
    acts = shop.actions
    if d["phase"] in ("closing", "end"):
        for a in acts:
            if a.startswith("sell ") and style not in ("curator", "mogul"):
                return shop.try_do(a)
        info["seasons"].append((d["season"], d["cash"]))
        return shop.try_do("next")
    pending = d.get("pending")
    if pending == "survey":
        want = {"farmer": "A", "deep": "C", "tourist": "B", "collector": "D"}.get(style, "A")
        if style == "mogul":
            want = {1: "B", 3: "D", 6: "D", 9: "D"}.get(info["visits"][info.get("last_site")], "A")
        pick = want if f"resolve survey --choice {want}" in acts else "A"
        return shop.try_do(f"resolve survey --choice {pick}")
    if pending:
        if pending in ENTRY and not info["myth_at"]:
            info["myth_at"] = (d["season"], d["day"], shop.steps)
        if pending in ENTRY:
            info["myths"].append(pending)
            if myth == "decline":
                return shop.try_do(f"resolve {pending} --choice A")
        return answer(shop, deep=(myth == "deep"))
    letter = next((x for x in acts if x.startswith("unseal ")), None)
    if letter:
        if not info["myth_at"]:
            info["myth_at"] = (d["season"], d["day"], shop.steps)
        if style in ("tourist", "mogul") and letter not in info.setdefault("left", set()):
            if myth == "decline":
                info["left"].add(letter)      # 留着不拆，看能不能照常开店
            else:
                return shop.try_do(letter)
    if style == "idle":
        return shop.try_do("batch --days 7" if "batch --days 7" in acts else "work")

    board = shop.do("board")
    cmds = board.get("commands", [])
    percent = shop.do("journal").get("next_percent", 100)
    day, cash = d["day"], d["cash"]
    stock = d.get("stock", [])

    if style == "deep" and d.get("lead") != "Oliver" and cash >= 1200 + 900 and "lead Oliver" in _crew(shop):
        return shop.try_do("lead Oliver")
    if "hire Iris --season" in cmds and cash >= 270 + 300:
        return shop.try_do("hire Iris --season")
    week_a = next((c for c in cmds if c.startswith("accept ") and c.endswith("A")), None)
    if week_a:
        return shop.try_do(week_a)
    if "deed" in acts and cash >= 15000 + 800:
        info["deed"] = info["deed"] or d["season"]
        return shop.try_do("deed")
    if style in ("curator", "mogul"):
        for b, reserve in (("gallery", 800), ("branch", 1000)):
            if f"build {b}" in acts and cash >= {"gallery": 4200, "branch": 8500}[b] + reserve:
                info["built"].append((b, d["season"]))
                return shop.try_do(f"build {b}")
        if "exhibit" in acts:
            info["shows"] += 1
            return shop.try_do("exhibit")
    loose = next((a for a in acts if a.startswith("release ")), None)
    if loose and style not in ("curator", "mogul"):
        return shop.try_do(loose)
    deliver = next((c for c in cmds if c.startswith("deliver ")), None)
    if deliver:
        return shop.try_do(deliver)
    opened = [r for r in stock if r["state"] == "open"]
    if style in ("curator", "mogul"):
        kept_names = {r["name"] for r in stock if r["state"] == "kept"}
        fresh = next((r for r in opened if r["name"] not in kept_names and "ask" not in r
                      and (base_value(r, percent) >= 200 or len(kept_names) < 3) and len(kept_names) < 6
                      and f"keep {r['id']}" in acts), None)
        if fresh:
            return shop.try_do(f"keep {fresh['id']}")
    listed = [r for r in opened if "ask" in r]
    free = [r for r in opened if "ask" not in r]
    can_list = {c.split()[1] for c in cmds if c.startswith("list ")}
    auctions = {a.split()[1] for a in acts if a.startswith("auction ")}
    if free and auctions:
        best = max(free, key=lambda r: base_value(r, percent))
        if best["id"] in auctions and base_value(best, percent) >= 500:
            return shop.try_do(f"auction {best['id']}")
    if free and not listed:
        best = max(free, key=lambda r: base_value(r, percent))
        if best["id"] in can_list:
            return shop.try_do(f"list {best['id']} --price {max(1, base_value(best, percent))}")
    dump = next((r for r in free if f"sell {r['id']}" in acts
                 and (day >= 27 or (percent == 100 and base_value(r, percent) <= 600))), None)
    if dump:
        return shop.try_do(f"sell {dump['id']}")
    raw = next((a for a in acts if a.startswith("open ")), None)
    if raw:
        return shop.try_do(raw)
    if style in ("farmer", "deep", "tourist", "collector", "mogul"):
        can = shop.sailing()
        if style in ("tourist", "collector", "mogul"):
            seen = info["visits"]
            can.sort(key=lambda k: (seen[k], k))
            go = can[0] if can else None
        else:
            go = next((k for k in CHEAP if k in can), can[0] if can else None)
        if go and cash >= 700:
            info["visits"][go] += 1
            info["last_site"] = go
            info["trips"] += 1
            return shop.try_do(f"dispatch {go}")
    scouts = d.get("scouts", {})
    pick = next((k for k, (price, skin) in d.get("market", {}).items()
                 if scouts.get(k) is True and ("空响" in skin or "料" in skin)
                 and cash >= price + (1200 if "大料" in skin else 300)
                 and f"buy {k}" in acts and day <= 26), None)
    if pick:
        return shop.try_do(f"buy {pick}")
    return shop.try_do("work" if "work" in acts else "advance --days 1")


def _crew(shop):
    try:
        return " ".join(shop.do("crew").get("commands", [])) + " lead Oliver"
    except ValueError:
        return ""


def run_long(seed, style, seasons=8, myth="decline", limit=40000, each_season=None):
    shop = Shop(f"long/{style}/{seed}")
    info = dict(style=style, seed=seed, seasons=[], myth_at=None, myths=[], deed=None, built=[], shows=0,
                visits=collections.Counter(), trips=0, refused=None)
    if not shop.long:
        shop.close()
        raise RuntimeError("这一版的 new 不是长线模式。")
    try:
        seen = 0
        while len(info["seasons"]) < seasons and shop.steps < limit:
            step(shop, style, info, myth)
            if each_season and len(info["seasons"]) > seen:
                seen = len(info["seasons"])
                each_season(shop, info)
    except Refused as err:
        info["refused"] = f"{shop.when()}: {err}"
    g = shop.raw()
    info.update(steps=shop.steps, cash=shop.data["cash"], stories=g["campaign"]["stories"],
                buildings=g["campaign"]["buildings"], lease=g.get("lease"),
                kept=sum(s["state"] == "kept" for s in g["stones"].values()), ledger=shop.ledger())
    shop.close()
    return info
