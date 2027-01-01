"""雾湾岛的另一张提货单。仅在返航时检查一次，不推进店内日历。"""

from .field import draw, pause, post, require, stamp

STAGES = ("wake", "eye", "reef", "loom")
FEE = 300
PORT = "伊塔卡旧港 · 幻想标本"
RELICS = (
    ("无名石", "盐白色的负晶。标签上写什么，水汽就慢慢把它擦掉。", 460),
    ("归舟磁石", "两根细针分别指向船长和领航员。两个人靠近，指针就重合。", 1350),
    ("西风晶簇", "四十九片薄晶齐齐倒向西方。每片里都有一面三角帆。", 2400),
    ("风王的印玺", "深红印石。Finn 和 Hazel 两个名字之间，刻着一座长满橄榄树的小岛。", 3900),
    ("佩涅洛佩的经线", "打结的金丝穿过两层透明石英。对着灯，能看见一双手正在拆昨天的结。", 10),
    ("缄默的礁盐", "蜡壳里的一点盐。含着气泡的那一面贴近耳朵，四周就会静下来。", 180),
)


def offer(g, launch, route, anchor, *, invited=False):
    if route != "B" or "voyage" in g:
        return
    if not invited and not anchor and draw(g, "wake", launch).randrange(4):
        return
    g["voyage"] = {"anchor": anchor, "launch": launch}
    g["pending"] = "wake"
    g["notes"] += [
        "码头的钟停在六点零七分。Finn 和 Hazel 已经上岸。电台里，又一个 Finn 喊你开门。",
        "第二张提货单从机器里吐出来。目的港「伊塔卡」。发船日期是今天，收货日期是十年前。",
        "A 撕掉第二张单，照常开店。B 报出呼号，给另一条船领航。",
        "原航次已经结清。钟停着的时候，店里不走日历。",
    ]


def choices(g):
    stage = g["pending"]
    if stage == "eye" and g["cash"] < FEE:
        return "A"
    v = g["voyage"]
    if stage == "loom" and v["anonymous"] and v["listened"] and v["anchor"]:
        return "ABC"
    return "AB"


def favorable(g):
    return draw(g, "winds", g["voyage"]["launch"]).randrange(10) < 6


def keep(g, relic, offset, line):
    # 只给新件编号，不读取或改变旧藏品的所有权。
    g["stones"]["M1"] = dict(source="ithaca", grade=offset + relic, state="kept",
                             checked=False, skin="海雾未干 · 手写提货单", inscription=line)
    return RELICS[relic][0] + " · M1 已锁进私人抽屉，可用 card M1 查看。"


def reply(g, choice, offset):
    stage = g["pending"]
    require(choice in list(choices(g)), "这封电报没有该选项，或盖印费不足。")
    v = g["voyage"]
    notes = g["notes"]
    if stage == "wake":
        if choice == "A":
            g["pending"] = None
            notes.append("碎纸落进篓里。六点零八分。Finn 回过头来问，老板，你刚才叫我？")
            g["journal"].append(f"{stamp(g['day'], g)} · 第二张提货单已撕毁。")
            return
        g["pending"] = "eye"
        notes += [
            "第一夜 · 独眼巨人把灯塔提到眼前，用指甲敲了敲舱单。「谁要过我的海峡？」",
            "A 答「无人」。免税，货物只能按无名散货估价。保管好那张空白舱单。",
            f"B 登记 Finn 和 Hazel 的真名。付 {FEE} 点盖印，有署名的货物报价更高。"
            if g["cash"] >= FEE else f"盖印需要 {FEE} 点，店里不够。海峡还有一条免税航道。",
        ]
    elif stage == "eye":
        v["anonymous"] = choice == "A"
        if not v["anonymous"]:
            post(g, -FEE, "伊塔卡双人舱单盖印")
        g["pending"] = "reef"
        notes += [
            "第三年 · 塞壬礁。风王留下的皮囊在甲板上滚动。歌声里夹着一声很轻的响动，像抽屉被拉开。",
            "A 用蜂蜡封耳。保住蜡里的一粒礁盐，万一丢货也能带它回家。",
            "B 把 Finn 缚在桅杆上，让他听完。他能听出风袋里装的是什么，蜡和盐会被浪卷走。",
        ]
    elif stage == "reef":
        v["listened"] = choice == "B"
        g["pending"] = "loom"
        if v["listened"]:
            if v["anchor"]:
                notes.append(f"歌声喊的是「{v['anchor']}」。那件藏品的编号，你从没告诉过船上的人。")
            else:
                notes.append("Finn 听见了旧港开门的铃铛。他说那是这十年听过最好听的声音。")
            notes.append("Finn 在桅杆上打信号。袋里是顺风，能带回整箱货。" if favorable(g)
                         else "Finn 在桅杆上拼命摇头。袋里是逆风，一解绳结就会丢货。")
        else:
            notes.append("船安静地驶过礁石。蜡里留着一粒盐。没人听见风向。")
        notes += [
            "第十年 · 伊塔卡。佩涅洛佩坐在织机前。桌上放着一只扎紧的风袋。",
            "A 原封交还风袋，凭舱单取走一件稳妥的标本。",
            "B 解开风袋。顺风送来高价货，逆风卷走这条船的货。船员总能回家。",
        ]
        if "C" in choices(g):
            notes.append("C 她把空白舱单翻过来。「你听见家里的声音了。要不要拆掉这十年？」只留一件几乎卖不出钱的纪念品。")
    else:
        if choice == "C":
            relic = 4
            line = f"她拆掉最后一针。你抽屉里的 {v['anchor']} 轻轻碰了一下木板。十年只有这一声。"
        elif choice == "A":
            relic = 0 if v["anonymous"] else 1
            line = ("收货人签了「无人」。门外站着两个笑得直不起腰的人。" if v["anonymous"]
                    else "两个名字都还在。印泥干了十年，沾在手上却还是湿的。")
        elif favorable(g):
            relic = 2 if v["anonymous"] else 3
            line = "绳结自行脱落。漫天白帆把一箱晶体推上你家柜台。"
        else:
            relic = None if v["listened"] else 5
            line = "风把货吹回了昨天。Hazel 摊开手，" + ("掌心空空。" if relic is None else "露出蜂蜡里的一粒盐。")
        result = keep(g, relic, offset, line) if relic is not None else "第二张提货单已作废。"
        notes += [line, result, "六点零八分。码头的钟走了一格。两张船票叠在一起，恰好只有一张的厚度。"]
        g["journal"].append(f"{stamp(g['day'], g)} · 伊塔卡 · {RELICS[relic][0] if relic is not None else '空船归港'}")
        g["pending"] = None
        pause(g, "story")
