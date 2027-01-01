"""十日游记 · 一趟不开店的短途。new --scenario journey

每天一处地方：读、答一句、写一句，行囊三格，留下的拿不回来。
默认每天走完停下等回信。new --solo 连着走。new --daily 则停下的当天只收字条，隔天才上路。
没有钱，没有分数，也没有更好的选项。
"""

from .cantos import (AFTER, AFTER_GIST, AFTER_KNOCK, AFTER_TITLE, DAILY, DAYS, ENDINGS, HELD, INSIDES, ITEMS, NUMERALS, OPENING, POCKET, POCKET_EMPTY, ROOM,
                     TOMORROW, WAIT)
from .field import draw, require, today

DEFAULT_NAME = "奇珍事务所"
VERBS = ("keep", "release", "open", "inscribe", "resolve", "knock")
FULL = 40


def new_game(seed, name=None, *, stops=True, clock=False):
    g = dict(version=1, revision=0, seed=seed, scenario="journey", phase="road", day=1,
             receipts={}, notes=[], satchel=[], left={}, log=[], door=[], nodule=None,
             now=fresh(0))
    if name:
        g["name"] = name
    if stops:
        g["stops"] = True
        if clock:
            g["clock"] = True
    g["notes"] = [OPENING, *([DAILY] if g.get("clock") else []), *page(g)]
    return g


def fresh(carried):
    return dict(carried=carried, took=[], left=[], words=None)


def canto(g):
    return DAYS[g["day"] - 1]


def seen(g):
    """看得见的最后一天。等回信时日历已经翻了页，但下一处要等回信到了才露面。
    status、map、card 和游记都按这个数，不各算各的。"""
    return g["day"] - 1 if g.get("waiting") else g["day"]


def nth(day):
    return f"第{NUMERALS[day - 1]}日"


def inside(g):
    roll = draw(g, "journey", "nodule").randrange(100)
    for weight, kind, text in INSIDES:
        if roll < weight:
            return kind, text
        roll -= weight
    raise AssertionError("结核权重须合计 100。")


def label(g, key):
    name = ITEMS[key][0]
    if key == "J1" and g["nodule"] and g["nodule"] != "shut":
        return "敲开的结核"
    return name


def offered(g):
    """今天这里能带走的那一件。拿过或放下过就不再有。"""
    if g["phase"] != "road" or g.get("waiting"):
        return None
    key = canto(g)["offer"]
    if not key or key in g["satchel"] or key in g["left"] or key in g["now"]["took"]:
        return None
    return key


def toll_due(g):
    d = canto(g)
    return bool(d.get("toll")) and g["now"]["carried"] > 0 and not g["now"]["left"]


def pocket(g):
    return POCKET.format(text=g["door"][-1][1]) if g["door"] else POCKET_EMPTY


def page(g):
    """今天这一页：地方、遇见的人、能带走的东西、三个答法。"""
    d = canto(g)
    lines = []
    if d.get("sky"):
        lines.append(pocket(g))
    lines += d["scene"]
    if g["day"] == len(DAYS) and "J1" in g["satchel"] and g["nodule"] == "shut":
        lines.append(HELD)
    lines += d["meet"]
    key = offered(g)
    if key:
        lines.append(d["found"] + f"（{key} · {ITEMS[key][0]}）")
    if toll_due(g):
        lines.append(d["need"])
    lines += [f"{k} {text}" for k, (text, _) in d["choices"].items()]
    return lines


def actions(g):
    cards = ["card " + k for k in g["satchel"]]
    if g["phase"] == "end":
        return ["papyrus", "map", *cards]
    if g.get("waiting"):
        return ["papyrus", "map", "status", *cards]
    d = canto(g)
    cmds = []
    key = offered(g)
    if key and len(g["satchel"]) < ROOM:
        cmds.append("keep " + key)
    cmds += ["release " + k for k in g["satchel"]]
    if "J1" in g["satchel"] and g["nodule"] == "shut":
        cmds.append("open J1")
    cmds.append("inscribe " + d["code"])
    if not toll_due(g):
        cmds += [f"resolve {d['code']} --choice {k}" for k in d["choices"]]
    return cmds + ["papyrus", "map", *cards]


def knock(g, text):
    """门外的人留一句话。停着等回信时，这一敲就是回信。"""
    require(isinstance(text, str) and 0 < len(text) <= 80 and text == text.strip()
            and text.isprintable() and "「" not in text and "」" not in text,
            "请用 --text 留一句话，80 个字以内，不换行，不用直角引号。")
    # 能让人接着走的那一敲永远放行，哪怕口袋已经满了。否则隔天开门的档会被自己的字条堵死。
    opens = bool(g.get("waiting")) and not (g.get("clock") and g.get("stopped") == today())
    require(opens or g.get("unread", 0) < FULL,
            "口袋里塞满了。明天再敲门就能上路。" if g.get("waiting") else "口袋里塞满了。先等赶路的人看完。")
    g["door"].append([g["day"], text])
    g["unread"] = g.get("unread", 0) + 1
    if opens:
        g.pop("waiting")
        g.pop("stopped", None)
    if g["phase"] == "end" and "after" not in g:
        g["after"] = text
        g["opened"] = True


def after_knock(g, waited):
    """回信到了就直接翻到今天这一页，省一次 status。"""
    if g.pop("opened", False):
        g.pop("unread", None)
        data = view(g)
        data.update(day=len(DAYS) + 1, title=AFTER_TITLE, notes=[AFTER_KNOCK.format(text=g["after"]), *AFTER])
        data.pop("door", None)
        return data
    if waited and g.get("waiting"):
        return {"card": TOMORROW}
    if not waited:
        return {"card": "字条塞进了口袋。赶路的人下回抬头就能看见。"}
    data = read(g, "status", None)
    data["notes"] = ["收到回信。", *data["notes"]]
    # 这一屏已经把字条给赶路的人看过了。见光的三天，最新那张就写在正文里，不再重复。
    fresh_notes = data.pop("door", [])
    if canto(g).get("sky"):
        fresh_notes = fresh_notes[:-1]
    if fresh_notes:
        data["door"] = fresh_notes
    g.pop("unread", None)
    return data


def act(g, cmd, key=None, *, choice=None, text=None, **_):
    if cmd == "knock":
        knock(g, text)
        return
    require(cmd in VERBS, "这趟路上没有这个动作。看「可选」。")
    require(g["phase"] == "road", "十天已经走完了。papyrus 重读游记。")
    require(not g.get("waiting"), WAIT)
    d, now = canto(g), g["now"]
    if cmd == "keep":
        require(key == offered(g), "这里能带走的只有眼前这一件，看 status。")
        require(len(g["satchel"]) < ROOM, f"行囊满了，只有 {ROOM} 格。先 release 一件留在这里。")
        g["satchel"].append(key)
        now["took"].append(key)
        if key == "J1":
            g["nodule"] = "shut"
        g["notes"].append(f"{ITEMS[key][0]}放进了行囊。card {key} 看它。")
    elif cmd == "release":
        require(key in g["satchel"], "行囊里没有这一件。")
        name = label(g, key)
        g["satchel"].remove(key)
        g["left"][key] = g["day"]
        now["left"].append(key)
        g["notes"].append(d["river"].format(name=name) if d.get("toll")
                          else f"你把{name}留在了{d['place']}。留下的拿不回来。")
    elif cmd == "open":
        require(key == "J1" and "J1" in g["satchel"] and g["nodule"] == "shut",
                "能敲的只有行囊里那枚没敲开的结核。")
        kind, line = inside(g)
        g["nodule"] = [g["day"], kind]
        g["notes"].append(f"你在{d['place']}把它敲开了。{line}")
    elif cmd == "inscribe":
        require(key == d["code"], f"今天这一页的代码是 {d['code']}。")
        require(isinstance(text, str) and 0 < len(text) <= 60 and text == text.strip()
                and text.isprintable() and "「" not in text and "」" not in text,
                "请用 --text 写一句话，60 个字以内，不换行，不用直角引号。")
        now["words"] = text
        g["notes"].append("记在游记里了。今天结束前还能改。")
    else:
        require(key == d["code"], f"今天这一页的代码是 {d['code']}。")
        require(choice in d["choices"], "请用 --choice A、B 或 C 答话。")
        require(not toll_due(g), d.get("need", ""))
        g["log"].append(dict(day=g["day"], choice=choice, words=now["words"],
                             took=now["took"], left=now["left"]))
        g["notes"] += [d["choices"][choice][1], d["leave"]]
        if g["day"] == len(DAYS):
            g["phase"] = "end"
            g.pop("now")
            g["notes"].append("papyrus 读整篇游记。这一页可以抄给门外的人。")
            return
        g["day"] += 1
        g["now"] = fresh(len(g["satchel"]))
        if g.get("stops"):
            g["waiting"] = f"{nth(g['day'] - 1)}走完了。"
            if g.get("clock"):
                g["stopped"] = today()
        else:
            g["notes"] += ["", *page(g)]


def read_door(g):
    """动手做下一件事之前，先看见门外的人递来的字条。"""
    unread = g.pop("unread", 0)
    if unread:
        g["notes"][:0] = [f"门外的人递来一张字条 · 「{text}」" for _, text in g["door"][-unread:]]


def bag(g):
    return [[k, label(g, k)] for k in g["satchel"]]


def view(g):
    day = seen(g)
    data = dict(kind="journey", name=g.get("name", DEFAULT_NAME), day=day,
                phase=g["phase"], revision=g["revision"], notes=g["notes"], satchel=bag(g),
                room=ROOM, actions=actions(g), title=DAYS[day - 1]["title"])
    if g.get("unread"):
        data["door"] = [text for _, text in g["door"][-g["unread"]:]]
    if g.get("waiting"):
        data["waiting"] = g["waiting"]
    return data


def travelogue(g):
    lines = [f"{g.get('name', DEFAULT_NAME)} · 十日游记"]
    for row in g["log"]:
        d = DAYS[row["day"] - 1]
        lines.append(f"{nth(row['day'])} · {d['title']}")
        lines.append("  " + d["gist"])
        lines.append("  " + d["choices"][row["choice"]][1])
        for k in row["took"]:
            lines.append(f"  带上了{ITEMS[k][0]}。")
        for k in row["left"]:
            lines.append(f"  把{ITEMS[k][0]}留在了这里。")
        if g["nodule"] not in (None, "shut") and g["nodule"][0] == row["day"]:
            lines.append("  在这里敲开了那枚结核。")
        lines.append(f"  你写道：「{row['words']}」" if row["words"] else "  这一天没有写字。")
    if g["phase"] != "end":
        lines.append(f"{nth(seen(g))}走完了，在等门外的人回信。" if g.get("waiting")
                     else f"{nth(g['day'])} · 还在路上。")
        return lines
    lines.append("带出来的 · " + ("、".join(label(g, k) for k in g["satchel"]) or "空着手"))
    gone = [f"{label(g, k)}（{nth(day)}，{DAYS[day - 1]['place']}）" for k, day in g["left"].items()]
    if gone:
        lines.append("留在路上的 · " + "、".join(gone))
    state = g["nodule"]
    if state is None:
        lines.append(ENDINGS["none"])
    elif "J1" in g["left"]:
        day = g["left"]["J1"]
        lines.append(ENDINGS["left"].format(day=NUMERALS[day - 1], place=DAYS[day - 1]["place"],
                                            state="没有敲开" if state == "shut" else "是敲开了的"))
    elif state == "shut":
        lines.append(ENDINGS["shut"])
    else:
        lines.append(ENDINGS["open"].format(day=NUMERALS[state[0] - 1], inside=inside(g)[1]))
    if g["door"]:
        lines.append("门外的人一路上说过 · " + "".join(f"「{text}」" for _, text in g["door"]))
    if "after" in g:
        lines += [f"{nth_after()} · {AFTER_TITLE}", "  " + AFTER_GIST, *("  " + line for line in AFTER[2:])]
    return lines


def nth_after():
    return "第十一日"


def read(g, cmd, key):
    if cmd in ("papyrus", "journal"):
        return {"papyrus": travelogue(g)}
    if cmd == "map":
        return {"map": ["十日的路 · 走过的才有名字。"]
                + [f"{nth(i + 1)} · {d['title']}" + ("" if d["place"] == d["title"] else f" · {d['place']}")
                   if i < seen(g) else f"{nth(i + 1)} · ……"
                   for i, d in enumerate(DAYS)]
                + ([f"{nth_after()} · " + (AFTER_TITLE if "after" in g else "……")] if g["phase"] == "end" else [])}
    if cmd == "card":
        here = offered(g)
        require(key in g["satchel"] or key == here, "行囊里和眼前都没有这一件。")
        text = ITEMS[key][1]
        if key == "J1" and g["nodule"] not in (None, "shut"):
            text = inside(g)[1]
        return {"card": f"{g.get('name', DEFAULT_NAME)}  № {key}  ·  {label(g, key)}\n{text}"}
    if cmd == "actions":
        return {"actions": actions(g)}
    require(cmd == "status", "这趟路上用不着这一页。papyrus 读游记，map 看走过的路。")
    data = view(g)
    if g["phase"] == "road" and not g.get("waiting"):
        data["notes"] = page(g)
    return data


def render(data):
    lines = [f"{data['name']}  /  十日游记 · 第 {data['day']} 日 · {data['title']}  ·  v{data['revision']}"]
    lines += data["notes"]
    lines += [f"门外的人递来一张字条 · 「{text}」" for text in data.get("door", [])]
    if data.get("waiting"):
        return "\n".join(lines + [data["waiting"], WAIT, "可翻阅  " + "  /  ".join(data["actions"])])
    bag_line = "  /  ".join(f"{k} {name}" for k, name in data["satchel"]) or "空"
    lines.append(f"行囊 {len(data['satchel'])}/{data['room']} · {bag_line}")
    if data["phase"] == "end":
        lines.append("已走完。可翻阅  " + "  /  ".join(data["actions"]))
    else:
        lines.append("可选  " + "  /  ".join(data["actions"]))
    return "\n".join(lines)


def validate(g):
    require(g["phase"] in ("road", "end") and type(g["day"]) is int and 1 <= g["day"] <= len(DAYS),
            "游记日期有误。")
    require(isinstance(g["receipts"], dict) and isinstance(g["notes"], list), "存档缺少有效记录。")
    require(len(g["satchel"]) <= ROOM and len(set(g["satchel"])) == len(g["satchel"])
            and set(g["satchel"]) <= ITEMS.keys() and set(g["left"]) <= ITEMS.keys()
            and not set(g["satchel"]) & set(g["left"]), "行囊记录有误。")
    require(len(g["log"]) == (g["day"] if g["phase"] == "end" else g["day"] - 1)
            and all(row["day"] == i + 1 and row["choice"] in "ABC" for i, row in enumerate(g["log"])),
            "游记页数有误。")
    require(("now" in g) == (g["phase"] == "road"), "今天这一页缺失。")
    state = g["nodule"]
    held = "J1" in g["satchel"] or "J1" in g["left"]
    require((state is None) == (not held) and (state in (None, "shut") or (
        isinstance(state, list) and 1 <= state[0] <= g["day"] and state[1] == inside(g)[0])),
            "结核记录有误。")
    require(0 <= g.get("unread", 0) <= len(g["door"]), "口袋里的字条数目不对。")
    if "waiting" in g:
        require(g.get("stops") is True and g["phase"] == "road" and g["day"] > 1, "回信日期有误。")
    require("stopped" not in g or ("waiting" in g and g.get("clock") is True), "停留日期有误。")
    require("opened" not in g and ("after" not in g or (g["phase"] == "end" and isinstance(g["after"], str))),
            "第十一日的记录有误。")
    return g
