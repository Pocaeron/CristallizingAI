"""python -m cristallizing --help"""

import argparse
import base64
from contextlib import contextmanager
import json
import os
from pathlib import Path
import secrets
import sys
import tempfile
import zlib

from . import cabinet, crossings, egypt, enterprise, expeditions, journal, journey, minerals, shanhai, trade, voyage
from . import shop as shopkeeping
from .field import require, season_name, stamp
from .guide import GUIDE
from .shop import (CABINET_OFFSET, DEFAULT_NAME, FACES, RENT, WAIT, act, actions, item, market, new_game, read_door,
                   valid_origin, view)

READS = ("map", "book", "minerals", "cabinet", "plans", "crew", "board", "workshop", "journal", "papyrus", "atlas", "status", "actions", "ledger", "card", "guide")
STATES = {"raw": "原石", "open": "已开", "kept": "私藏"}
WRITES = trade.COMMANDS + ("unseal", "next", "lead", "auction", "build", "exhibit", "batch", "sight", "buy", "open", "inspect", "keep", "release", "sell", "dispatch", "work",
          "advance", "resolve", "epilogue", "close", "inscribe", "redeem", "renew", "deed", "spring",
          "split", "send", "knock")
SEAL = "CRISTALLIZING 封存存档 · 里面有没敲开的石头和没走到的路。盲玩的店主请只读游戏输出，别拆这个文件。"


def parser():
    p = argparse.ArgumentParser(description="奇珍事务所 · 先读 guide，再 new 开张。status 看柜台，journal 翻经营手记。")
    p.add_argument("command", choices=("new",) + READS + WRITES)
    p.add_argument("target", nargs="?", help="journal 可加 full 查看明细，ledger 可加编号查赎回价，其他命令可填标本编号、电报编号或考察站代码（map）")
    p.add_argument("--save", type=Path, default=Path(".cristallizing/shop.save.json"))
    p.add_argument("--json", action="store_true", help="输出机器可读的结果")
    p.add_argument("--seed", help="new 的世界种子，默认随机")
    p.add_argument("--name", help="new 时给店起名，最多 20 个字，默认「奇珍事务所」")
    p.add_argument("--scenario", choices=["long", "shop", "letter", "journey"],
                   help="默认 long 长线。shop 两季试玩，letter 雾湾岛回电，journey 十日游记")
    p.add_argument("--solo", action="store_true", help="新开长线店或十日游记时连续进行，不用等回信")
    p.add_argument("--daily", action="store_true", help="新开长线店或十日游记时可选：停下等回信的当天只收字条，隔天才续上")
    p.add_argument("--days", type=int, help="advance 或 batch 最多推进天数")
    p.add_argument("--season", action="store_true", help="首周 hire 可签至季末")
    p.add_argument("--style", choices=trade.FEES, help="cut 加工方式")
    p.add_argument("--price", type=int, help="list 寄售标价")
    p.add_argument("--text", help="inscribe 写在标本卡背面或游记里的一句话，或 knock 留在门缝里的字条")
    p.add_argument("--plain", action="store_true", help="new 时改用明文 JSON 存档，供调试和主持人使用")
    p.add_argument("--budget", type=int, help="batch 授权驻店 Iris 买一件的上限")
    p.add_argument("--choice", choices=["A", "B", "C", "D"])
    p.add_argument("--sell", choices=["B17.left", "B17.pair"])
    p.add_argument("--unlock", action="store_true")
    p.add_argument("--observe", choices=["scale", "tide"], help="标尺或潮位记录")
    p.add_argument("--revision", type=int, help="仅在版本匹配时执行变更")
    p.add_argument("--request-id", help="重复请求按首次执行的收据返回")
    return p


@contextmanager
def writer(path):
    path.parent.mkdir(parents=True, exist_ok=True)
    lock = path.with_name(path.name + ".lock")
    try:
        lock.mkdir()
    except FileExistsError:
        raise ValueError(f"存档正忙。若进程异常退出，请确认无人写入后清理空锁目录 {lock}。") from None
    try:
        yield
    finally:
        lock.rmdir()


def pack(g):
    """默认封存。不是加密，只是不让人一眼看见石头里面和后面的故事。"""
    if g.get("plain"):
        return json.dumps(g, ensure_ascii=False, indent=2)
    body = base64.b64encode(zlib.compress(json.dumps(g, ensure_ascii=False).encode("utf-8"), 9)).decode("ascii")
    return "\n".join([SEAL, *(body[i:i + 76] for i in range(0, len(body), 76))]) + "\n"


def unpack(text):
    if text.lstrip().startswith("{"):
        return json.loads(text)
    head, _, body = text.partition("\n")
    require(head.startswith("CRISTALLIZING"), "这不是本游戏的存档。")
    try:
        return json.loads(zlib.decompress(base64.b64decode("".join(body.split()))).decode("utf-8"))
    except (ValueError, zlib.error):
        raise ValueError("存档封条损坏。可改用同名 .bak 备份。") from None


def load(path):
    return validate(unpack(path.read_text(encoding="utf-8")))


def atomic(path, text):
    fd, tmp = tempfile.mkstemp(dir=path.parent)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as out:
            out.write(text)
            out.flush()
            os.fsync(out.fileno())
        validate(unpack(Path(tmp).read_text(encoding="utf-8")))
        os.replace(tmp, path)
    finally:
        Path(tmp).unlink(missing_ok=True)


def validate(g):
    require(isinstance(g, dict) and g.get("version") == 1, "未知存档格式。")
    if g.get("scenario") == "journey":
        return journey.validate(g)
    require("stopped" not in g or (g.get("daily") is True and "waiting" in g), "停业日期有误。")
    if "campaign" in g:
        c = g["campaign"]
        if "waiting" in g:
            require(g.get("weekly") is True and isinstance(g["waiting"], str)
                    and ((g["phase"] == "shop" and g["day"] % 7 == 1)
                         or (g["phase"] == "closing" and g["day"] % 28 == 0)), "回信日期有误。")
        require(g["scenario"] == "shop" and type(g["day"]) is int and g["day"] > 0
                and g["season"] == season_name(g["day"]), "长线日历有误。")
        require(c["lead"] in c["crew"] and set(c["crew"]) <= expeditions.LEADS.keys()
                and set(c["records"]) <= expeditions.STATIONS.keys()
                and set(c["buildings"]) <= enterprise.BUILDINGS.keys(), "考察或店铺记录有误。")
        for region, launch in c.get("letters", {}).items():
            require(region in expeditions.REGIONS and region not in c["stories"]
                    and 0 < launch < g["day"], "来信记录有误。")
        for k, result in c.get("assays", {}).items():
            require(k.startswith("G") and k[1:].isdigit() and result == minerals.assay_result(g, k),
                    "验货签记录有误。")
        for index, record in c.get("cabinet", {}).items():
            require(index.isdecimal() and 0 <= int(index) < len(cabinet.FACES)
                    and 0 <= record["best"] < len(cabinet.GRADES) and record["count"] > 0,
                    "百物柜记录无效。")
        if g["trip"]:
            t = g["trip"]
            require(t["site"] in expeditions.STATIONS and t["lead"] in c["crew"]
                    and t["route"] in (None, "A", "B", "C", "D")
                    and t["launch"] < g["day"] < t["back"], "航程记录有误。")
    else:
        require(g["scenario"] in ("shop", "letter") and 1 <= g["day"] <= (56 if g["scenario"] == "shop" else 28),
                "存档日期或剧本错误。")
    require(sum(row[1] for row in g["ledger"]) == g["cash"], "账本与余额不一致。")
    require(isinstance(g["receipts"], dict) and isinstance(g["notes"], list), "存档缺少有效记录。")
    require("name" not in g or valid_name(g["name"]), "店名有误。")
    require(g.get("lease") in (None, "renew", "deed"), "租约记录有误。")
    require(all(s.get("half") in (None, "左", "右") for s in g["stones"].values()), "拆半记录有误。")
    require(0 <= g.get("unread", 0) <= len(g.get("door", [])), "门口的字条数目不对。")
    counts = {}
    for k, s in g["stones"].items():
        require(s["state"] in ("raw", "open", "sold", "sealed_sale", "kept", "sent")
                and 0 <= s["grade"] < len(FACES),
                "标本状态有误。")
        require(valid_origin(s["source"], s["grade"]), "标本产地与编号不符。")
        if "fake" in s or "mineral" in s:
            require("campaign" in g and "price" in s, "原石记录无效。")
            minerals.validate(s)
            if s["source"] == "market":
                original = k.removesuffix("b")
                require(("fake" in s) == minerals.fake(g, original)
                        and s.get("assay") == c.get("assays", {}).get(original), "验货结果不符。")
        if s["source"] == "cabinet" or "souvenir" in s:
            require("campaign" in g and s["source"] == "cabinet"
                    and s["grade"] == CABINET_OFFSET + s["souvenir"]
                    and s["state"] in ("open", "kept", "sold", "sent")
                    and "price" not in s and s["appraisal"] > 0
                    and 0 <= s["quality"] < len(cabinet.GRADES) and s["origin"]
                    and str(s["souvenir"]) in c["cabinet"], "百物柜登记有误。")
            key = str(s["souvenir"])
            n, best = counts.get(key, (0, 0))
            counts[key] = n+1, max(best, s["quality"])
        if "fieldsite" in s:
            require("campaign" in g and s["fieldsite"] in g["campaign"]["records"], "考察来源缺失。")
        if "ask" in s:
            require(s["state"] == "open" and isinstance(s["ask"], int) and 1 <= s["ask"] <= 99999,
                    "挂牌状态有误。")
        if "words" in s:
            require(s["state"] in ("open", "sold", "kept", "sent") and isinstance(s["words"], str)
                    and 0 < len(s["words"]) <= 40, "寄语记录有误。")
        if "finish" in s:
            require(s["state"] in ("open", "sold", "kept", "sent") and "price" in s
                    and s["finish"]["style"] in trade.FEES and s["finish"]["value"] > 0, "加工记录有误。")
    if "campaign" in g:
        require(counts == {i: (v["count"], v["best"]) for i, v in c.get("cabinet", {}).items()},
                "百物柜数量或品相有误。")
    require(sum("ask" in s for s in g["stones"].values()) <= 1, "寄售位冲突。")
    if g.get("display"):
        require(g["stones"][g["display"]]["state"] == "kept", "展柜须为私藏。")
    return g


def rules(g):
    """十日游记有自己的一套动作和页面。别的剧本都走店铺。"""
    return journey if g["scenario"] == "journey" else shopkeeping


def valid_name(name):
    return isinstance(name, str) and 0 < len(name) <= 20 and name == name.strip() and name.isprintable()


def read(g, cmd, key):
    if g["scenario"] == "journey":
        return journey.read(g, cmd, key)
    guides = {"cabinet": cabinet.page, "map": expeditions.chart, "book": expeditions.book, "crew": expeditions.crew,
              "plans": enterprise.plans}
    if cmd == "minerals":
        require("campaign" in g, "矿石图录只在长线模式开放。")
        return {"minerals": minerals.page(g, key)}
    if cmd in guides:
        require("campaign" in g, "这页只在长线模式开放。")
        return {cmd: guides[cmd](g)}
    if cmd == "board":
        return trade.board(g, FACES, market(g))
    if cmd == "workshop":
        return trade.workshop(g, key, FACES)
    if cmd == "journal":
        return journal.read(g, full=key == "full")
    if cmd == "papyrus":
        return egypt.papyrus(g, FACES)
    if cmd == "atlas":
        return shanhai.read(g)
    if cmd == "ledger" and key is not None:
        s = g["stones"].get(key)
        require(s and s["state"] == "sold" and not s.get("redeemed"), "只能查敲开后卖出、尚未赎回的标本。")
        return {"id": key, "redeem_cost": shopkeeping.redeem_cost(g, key),
                "quote": shopkeeping.redeem_quote(g, key)}
    if cmd == "ledger":
        return {"ledger": g["ledger"], "cash": g["cash"], **({"campaign": True} if "campaign" in g else {})}
    if cmd == "actions":
        return {"actions": actions(g)}
    if cmd == "card":
        require(key in g["stones"], "店里没有这件标本。用 status 看编号。")
        state = g["stones"][key]["state"]
        require(state != "raw", "原封的石头还没有标本卡。先 open 敲开它。")
        require(state != "sealed_sale", "这枚是原封卖出的，里面是什么已经查不到了。")
        s = item(g, key)
        shop = g.get("name", DEFAULT_NAME)
        words = f"\n寄语 · 「{s['words']}」" if "words" in s else ""
        return {"card": f"{shop}  № {key}  ·  {s['name']}\n{s['origin']}  /  {s['skin']}\n{s['detail']}{words}{shopkeeping.card_note(g, key)}"}
    return view(g)


def run(args):
    cmd, key, path = args.command, args.target, args.save
    require(args.choice != "D" or (cmd == "resolve" and key == "survey"), "D 只用于长线考察来电。")
    if cmd == "journal":
        require(key in (None, "full"), "请用 journal 看摘要，或 journal full 看明细。")
    elif cmd in ("dispatch", "minerals"):
        require(key is None or key in expeditions.STATIONS, "未知考察站。")
    elif cmd != "ledger":
        require(bool(key) == (cmd in trade.COMMANDS or cmd in ("unseal", "lead", "build", "auction", "workshop", "buy", "open", "inspect", "keep", "release", "sell", "card", "resolve", "sight", "inscribe", "redeem", "split", "send")),
                "请检查命令是否需要标本或事件编号。")
    require(cmd == "new" or (args.seed is None and args.scenario is None and args.name is None),
            "种子、剧本和店名只用于 new。")
    require(args.name is None or valid_name(args.name), "店名请用 1 至 20 个字，不含换行。")
    require(cmd in ("advance", "batch") or args.days is None, "只有 advance 和 batch 接受 --days。")
    require((cmd == "cut") == (args.style is not None), "加工请用 cut 编号 --style polish、ball 或 wand。")
    require((cmd == "list") == (args.price is not None), "挂牌请用 list 编号 --price 标价。")
    require((cmd in ("inscribe", "knock")) == (args.text is not None),
            "寄语请用 inscribe 编号 --text 一句话，门外留言请用 knock --text 一句话。")
    require(not args.solo or (cmd == "new" and args.scenario in (None, "long", "journey")),
            "--solo 只在长线或十日游记 new 时可选。")
    require(not args.daily or (cmd == "new" and args.scenario in (None, "long", "journey") and not args.solo),
            "--daily 只在长线或十日游记 new 时可选，不能和 --solo 同用。")
    require(cmd == "new" or not args.plain, "明文存档只在 new 时选定。")
    require(cmd == "hire" or not args.season, "只有 hire 可签季约。")
    require(cmd == "batch" or args.budget is None, "采购预算仅用于 batch。")
    require(cmd == "resolve" or not (args.choice or args.sell or args.observe), "回电参数仅供 resolve 使用。")
    require(not args.unlock or cmd in ("resolve", "release"), "请检查解锁命令。")
    require(cmd in WRITES or (args.request_id is None and args.revision is None), "只对局内变更使用版本或请求号。")
    if cmd == "guide":
        return {"card": GUIDE.rstrip()}
    if cmd in READS:
        return read(load(path), cmd, key)
    with writer(path):
        if cmd == "new":
            require(not path.exists(), "已有存档。请用 --save 另选新路径。")
            seed = args.seed or secrets.token_hex(8)
            if args.scenario == "journey":
                g = journey.new_game(seed, args.name, stops=not args.solo, clock=args.daily)
            else:
                g = new_game(seed, args.scenario or "long", args.name, weekly=not args.solo, daily=args.daily)
            if args.plain:
                g["plain"] = True
            result = rules(g).view(g)
        elif cmd == "knock":
            # 门外的人留言。不清空店主桌上的电报，也不动版本号。重试和版本检查与别的动作一样。
            previous = path.read_text(encoding="utf-8")
            g = validate(unpack(previous))
            signature = [cmd, None, {"text": args.text}]
            token = args.request_id
            if token is not None:
                require(0 < len(token) <= 128, "请求号长度须为 1 至 128。")
                if token in g["receipts"]:
                    old, result = g["receipts"][token]
                    require(old == signature, "同一请求号不能换动作。")
                    return result
            require(args.revision is None or args.revision == g["revision"], "存档已更新。请读取 status。")
            waiting = g.get("waiting")
            rules(g).act(g, cmd, None, text=args.text)
            if g["scenario"] == "journey":
                result = journey.after_knock(g, waiting)
            elif waiting and g.get("waiting"):
                result = {"card": "字条收下了。这家店隔天才开门，明天再敲。"}
            else:
                result = {"card": ("收到回信。用 status 看柜台和上次停下的地方。" if waiting
                                   else "字条塞进了门缝。店主下回抬头就能看见。")}
            if token:
                g["receipts"][token] = [signature, result]
        else:
            previous = path.read_text(encoding="utf-8")
            g = validate(unpack(previous))
            opts = dict(choice=args.choice, sale=args.sell, unlock=args.unlock,
                        observe=args.observe, days=args.days if args.days is not None else 1)
            # 保持旧命令的收据签名兼容。
            for field, v in (("method", args.style), ("price", args.price), ("budget", args.budget),
                             ("text", args.text)):
                if v is not None:
                    opts[field] = v
            if args.season:
                opts["season"] = True
            signature = [cmd, key, opts]
            token = args.request_id
            if token is not None:
                require(0 < len(token) <= 128, "请求号长度须为 1 至 128。")
                if token in g["receipts"]:
                    old, result = g["receipts"][token]
                    require(old == signature, "同一请求号不能换动作。")
                    return result
            require(args.revision is None or args.revision == g["revision"], "存档已更新。请读取 status。")
            g["notes"] = []
            rules(g).act(g, cmd, key, **opts)
            rules(g).read_door(g)
            g["revision"] += 1
            result = rules(g).view(g)
            if token:
                g["receipts"][token] = [signature, result]
            atomic(path.with_name(path.name + ".bak"), previous)
        atomic(path, pack(g))
        return result


def render(data):
    if data.get("kind") == "journey":
        return journey.render(data)
    for page in ("map", "book", "minerals", "cabinet", "plans", "crew"):
        if page in data:
            return "\n".join(data[page])
    if "board" in data or "cuts" in data:
        return trade.render(data)
    if data.get("kind") == "business_journal":
        return journal.render(data)
    if "papyrus" in data:
        return "\n".join(data["papyrus"])
    if "atlas" in data:
        return "\n".join(data["atlas"])
    if "card" in data:
        return data["card"]
    if "redeem_cost" in data:
        return f"{data['id']} · {data['quote']}"
    if "ledger" in data:
        return "\n".join([f"{stamp(d, data):>5} 日  {n:+6}  {r}" for d, n, r in data["ledger"]]
                         + [f"结余 {data['cash']} 点"])
    lines = []
    if "day" in data:
        lines.append(f"{data.get('name', DEFAULT_NAME)}  /  {data['season']} {data['day']} 日  ·  {data['cash']} 点  ·  v{data['revision']}")
        if "heading" in data:
            lines.append(data["heading"])
        lines += data["notes"]
        lines += [f"门缝里有张字条 · 「{text}」" for text in data.get("door", [])]
        if data.get("waiting"):
            lines += [data["waiting"], WAIT, "可翻阅  " + "  /  ".join(data["actions"])]
            return "\n".join(lines)
        if "B17" in data:
            lines.append("B17 留存  " + ("/".join(data["B17"]) or "无"))
        if data["pending"] == "survey" or data["pending"] in voyage.STAGES + crossings.STAGES + shanhai.STAGES + egypt.STAGES:
            lines.append("回电  " + "  /  ".join(data["actions"]))
            return "\n".join(lines)
        if "market" in data:
            due = data.get("rent", RENT)
            rent = f"租金 {due} 于 {data['rent_day']} 日收取" if due else "铺面自有，不收租"
            lines.append(f"{rent}  ·  相机 / {data['camera']}")
            pay = data.get("rates", {}).get("work", 120)
            lines.append(f"整理 +{pay}  /  鉴定 −40  /  开石 −20")
            if "return_day" in data:
                lines.append(f"{data['destination']} · 预计 {data['return_day']} 日归队")
            elif data.get("campaign"):
                lines.append(f"领队 {data['lead']} · map 看船期，book 看进度，百物柜本季偏爱{data.get('demand', '藏品')}。")
            elif data.get("routes"):
                lines.append("远门 · " + "  /  ".join(f"{label.split(' · ')[-1]} {days} 天 −{cost}"
                                                    for _, label, days, cost in data["routes"]))
            if "order" in data:
                lines.append(data["order"])
            for key, (price, skin) in data["market"].items():
                scouts = data.get("scouts", {})
                opinion = "" if key not in scouts else {True: " · Iris 看好", False: " · Iris 存疑",
                                                        None: " · Iris 拿不准"}[scouts[key]]
                if key in data.get("warnings", []):
                    opinion += " · 货签有疑点"
                if key in data.get("assays", {}):
                    opinion += " · 验货 " + data["assays"][key]
                lines.append(f"集市  {key}  {price} 点  {skin}{opinion}")
        if "sight" in data:
            lines.append(f"透视剩余 {data['sight']} 次")
        if "seed_due" in data:
            lines.append(f"种子将在 {data['seed_due']} 日醒来")
        if "lease" in data:
            lease = data["lease"]
            more = "" if not data["actions"] else f"　买下铺面再付 {lease['deed']} · deed"
            if data.get("campaign"):
                lines.append("铺面 · 已买下" if lease["state"] == "deed" else f"房契 {lease['deed']} 点")
            else:
                lines.append({"deed": "铺面 · 已买下", "renew": "春租 · 已签" + more}.get(
                lease["state"], f"春租 {lease['renew']} · renew　买下铺面 {lease['deed']} · deed"))
        for s in data.get("stock", []):
            label = s.get("name", s["skin"])
            if s["id"].startswith("R") and "name" in s:
                label += " · " + s["skin"]
            extra = "透视 · " + s["vision"] if "vision" in s else s.get("Iris", "")
            if "assay" in s:
                extra += " 验货 " + s["assay"]
            if "finish" in s:
                extra += " " + trade.STYLES[s["finish"]["style"]] + " · " + s["finish"]["result"]
            if "ask" in s:
                extra += f" 挂牌 {s['ask']}"
            if "display" in s:
                extra += " 展柜非卖品"
            if "words" in s:
                extra += " 有寄语"
            if "offer" in s:
                extra += f"  报价 {s['offer']}"
            lines.append(f"店内  {s['id']}  {label}  {STATES.get(s['state'], s['state'])}  {extra}".rstrip())
        history = data.get("journal", [])
        if data.get("campaign") and len(history) > 3:
            lines.append("最近三条纪事 · journal full 可回看全部")
            history = history[-3:]
        lines += history
    menu = data["actions"]
    if data.get("campaign"):
        # 首屏不展开航线，地图和完整动作页仍提供站点代码。
        menu = [cmd for cmd in menu if not cmd.startswith("dispatch ")]
    if data.get("campaign") and len(menu) > 25:
        # 只精简文字摘要，actions 命令和 JSON 输出保留所有可执行的具体指令。
        seen = {}
        short = []
        for command in menu:
            verb = command.split()[0]
            seen[verb] = seen.get(verb, 0) + 1
            if seen[verb] <= 3:
                short.append(command)
        if len(short) < len(menu):
            lines.append("同类动作各列三条 · actions 查全部，map 查全部航线")
            menu = short
    if menu:
        lines.append("可选  " + "  /  ".join(menu))
    else:
        lines.append("已打烊。仍可查看 journal、status、ledger、papyrus 和已开标本的 card。")
    return "\n".join(lines)


def main():
    args = parser().parse_args()
    try:
        data = run(args)
    except (ValueError, OSError, KeyError, IndexError, TypeError) as exc:
        msg = "尚无存档，请先 new 并检查 --save 路径。" if isinstance(exc, FileNotFoundError) else str(exc)
        print(json.dumps({"error": msg}, ensure_ascii=False) if args.json else msg, file=sys.stderr)
        return 2
    print(json.dumps(data, ensure_ascii=False) if args.json else render(data))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
