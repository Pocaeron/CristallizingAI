"""尼罗河夜航。石码、秤法和店主的故事均为游戏虚构。"""

from .field import draw, pause, require, stamp, term
from .themes import heading
from .minerals import label

SITE = "埃及 · 尼罗河西岸"
ORIGIN = "日舟上的天平 · 幻想标本"
WEIGHTS = (("青金石", 9), ("红玉髓", 3), ("绿松石", 1))
PANS = {"A": ("左盘", 1), "B": ("右盘", -1), "C": ("留在桌上", 0)}
SCALES = ("lapis", "carnelian", "turquoise")
STAGES = ("barque", *SCALES, "rewind", "sunrise")
RELICS = (
    ("地平线的金缝", "一线天然金把深蓝的石面分成两半。贴近看，细小的桨还在划。", 2600),
    ("第一声门铃", "透绿的石甲虫，翅下有一枚能转动的小小门轴。", 12),
    ("落日红玉髓", "绯红的日轮还留着余温。西边有一排往回走的脚印。", 970),
    ("逆流青金石", "金色星屑在深蓝的石面上缓缓逆流。", 970),
    ("一刻之差", "绿松石的脉络间，悬着一根刚刚离开秤盘的羽毛。", 1400),
)


def arrive(g):
    g.setdefault("visited", []).append("egypt")
    g["pending"] = "barque"
    g["notes"] += [
        "考察队已回店。Hazel 从包石头的亚麻布里抖出一张船票。票上写着「限店主一位」。",
        "入夜，尼罗河从柜台底下漫出来。一艘细长的船在收银机边停好。",
        "A 把船票夹进账本，留在岸上。B 熄灯，带着账本登船。",
        "原石已入库。夜航不收船费，不走店里的日历。",
    ]


def choices(g):
    return "ABC" if g["pending"] in SCALES else "AB"


def tilt(n):
    if n == 0:
        return "两盘齐平"
    return f"{'左' if n > 0 else '右'}盘重 {abs(n)} 格"


def prompt(g):
    scale = g["scale"]
    index = len(scale["moves"])
    name, weight = WEIGHTS[index]
    g["pending"] = SCALES[index]
    remaining = "、".join(f"{label} {w} 格" for label, w in WEIGHTS[index:])
    g["notes"] += [
        f"秤况 · {tilt(scale['delta'])}。余下石码依次为{remaining}。目标是两盘齐平。",
        f"这枚{name}重 {weight} 格。A 加在左盘　B 加在右盘　C 留在桌上。用过的石码本轮不能再动。",
    ]


def award(g, offset, index, line):
    require("E1" not in g["stones"], "日舟已经靠岸。")
    g["stones"]["E1"] = dict(source="duat", grade=offset + index, state="kept",
                             skin="纸莎草封签 · 日舟", checked=False, inscription=line)
    g["notes"] += [
        line,
        "第十二时。圣甲虫推着太阳越过船头。店外，Finn 正踮着脚把招牌翻到营业的那面。",
        f"{RELICS[index][0]} 已锁进私人抽屉。用 card E1 看标本，papyrus 读旅记。",
    ]
    g["journal"].append(f"{stamp(g['day'], g)} · 尼罗河夜航 · {RELICS[index][0]} · E1")
    g["night_log"] = dict(day=g["day"], ending=line, readings=g["scale"]["readings"])
    del g["scale"]
    g["pending"] = None
    pause(g, "story")


def drift(g, offset):
    n = g["scale"]["delta"]
    if abs(n) == 1:
        award(g, offset, 4, "只差一格。阿努比斯打了个喷嚏。羽毛离盘的一刹那，托特飞快地画下了它。")
    elif n > 0:
        award(g, offset, 2, "账本那边低了下去。一轮落日沿着秤梁滚进装零钱的小匣子。")
    else:
        award(g, offset, 3, "羽毛那边低了下去。河水倒流，捎来了明天清早才会落下的一颗星。")


def reply(g, c, offset):
    require(c in list(choices(g)), "请按日舟上这一刻的提示选择。")
    stage = g["pending"]
    lines = g["notes"]
    if stage == "barque":
        if c == "A":
            g["pending"] = None
            lines.append("水退了。船票在账本上留下一个月牙形的印子。")
            return
        # 独立随机流。库存、往期选择与抵达日都不改变题目。
        rng = draw(g, "duat", "balance")
        n = rng.choice((-1, 1)) * rng.randint(1, 13)
        g["scale"] = dict(start=n, delta=n, moves="", readings=[])
        lines += [
            "第六时。阿努比斯把玛阿特的羽毛放上右盘，伸手向你要一颗心。",
            "你摸了摸口袋，掏出一本账。",
            "托特蘸了蘸墨。「这行怎么填？」你说，「我有权重。能称吗？」",
            "阿努比斯把账本放上左盘。「做买卖的。来帮我校一校秤。」",
            "三枚石码由日舟提供。校秤只看刻度，和你赚过多少钱无关。",
        ]
        prompt(g)
        return
    scale = g["scale"]
    if stage == "rewind":
        if c == "A":
            scale.update(delta=scale["start"], moves="")
            lines.append("托特用笔尾把水面上的倒影抹平。三枚石码回到桌上。最后一次了。")
            prompt(g)
        else:
            drift(g, offset)
        return
    if stage == "sunrise":
        if c == "A":
            award(g, offset, 0, "你把第一缕太阳夹进两片青金石里。等光凉下来，金匠才敢伸手去接。")
        else:
            award(g, offset, 1, "托特把耳朵贴在账本上。叮。你开店第一天，有人推门进来了。")
        return

    name, weight = WEIGHTS[SCALES.index(stage)]
    placement, sign = PANS[c]
    scale["moves"] += c
    scale["delta"] += weight * sign
    lines.append(f"{name} · {placement}。")
    if len(scale["moves"]) < len(WEIGHTS):
        prompt(g)
        return
    n = scale["delta"]
    scale["readings"].append(tilt(n))
    lines.append(f"第十一时。{tilt(n)}。")
    if n == 0:
        g["pending"] = "sunrise"
        lines += [
            "秤梁遮住了地平线。托特说，天亮之前，你可以请他封存一样东西。",
            "A 封存日出。金匠开价约 2,600 点。B 封存账本里最早的一声响。估价 12 点。",
        ]
    elif len(scale["readings"]) == 1:
        g["pending"] = "rewind"
        lines.append("A 把这一个时辰倒回去，照原刻度再称一次。B 让船靠岸，带走这一刻的偏差。")
    else:
        drift(g, offset)


def papyrus(g, faces):
    """只为有记录的旅程落笔。既不计算进度，也不要求持有奖品。"""
    require(g["scenario"] == "shop", "纸莎草旅记只记录营业季。")
    lines = [g.get("name", "奇珍事务所") + " · 纸莎草旅记", "开店第一天，摊主把三枚没敲开的石头搁在柜台上。"]
    stones = g["stones"]

    def specimen(key):
        stone = stones[key]
        where = {"kept": "仍在抽屉里", "open": "摆在柜台上", "sold": "已随客人远行", "sent": "已经寄给门外的人"}
        return f"「{label(stone, faces)}」{where[stone['state']]}。"

    if "M1" in stones:
        lines.append(heading("M1"))
        lines.append("伊塔卡 · 港口的钟只走了一分钟。" + specimen("M1"))
    elif "listened" in g.get("voyage", {}) and g["pending"] != "loom":
        lines.append(heading("M1"))
        lines.append("伊塔卡 · 空船回港，两张薄薄的船票叠在一起。")
    if "N1" in stones:
        lines.append(heading("N1"))
        lines.append("白鸦峡湾 · 倒着落的雪停在相纸上。" + specimen("N1"))
    if "U1" in stones:
        lines.append(heading("U1"))
        lines.append("倒雨谷 · 地底的店还亮着灯。" + specimen("U1"))
    elif "due" in g.get("buried", {}):
        lines.append(heading("U1"))
        lines.append("倒雨谷 · 柜台上有一粒还没睡醒的种子。")
    atlas = g.get("atlas", {})
    if "result" in atlas:
        memory = specimen("H1") if "H1" in stones else atlas.get("colophon", atlas["result"])
        lines.append(heading("H1"))
        lines.append("南山古道 · " + memory)
    if "night_log" in g:
        log = g["night_log"]
        lines.append(heading("E1"))
        lines += [f"尼罗河 · {stamp(log['day'], g)} 日。秤上记着{'，再称时'.join(log['readings'])}。",
                  log["ending"] + specimen("E1")]
    for key, stone in stones.items():
        if "words" in stone:
            where = {"kept": "抽屉里", "open": "柜台上", "sold": "客人手里", "sent": "收件人手里"}[stone["state"]]
            lines.append(f"店主的字 · 「{stone['words']}」写在 {key}「{label(stone, faces)}」的卡背面，如今在{where}。")
    for key, stone in stones.items():
        if stone["state"] == "sent":
            lines.append(f"寄出 · {stamp(stone['sent'], g)} 日，{key}「{label(stone, faces)}」"
                         f"{'的' + stone['half'] + '半' if 'half' in stone else ''}离开了雾巷。没有收据。")
    for day, text in g.get("door", []):
        lines.append(f"门外 · {stamp(day, g)} 日，有人留了张字条。「{text}」")
    if g["phase"] == "end":
        lines.append("季末。关灯前，Hazel 在页脚补画了一扇朝街开的门。")
        if g.get("lease") == "deed":
            lines.append("门楣上多了一行小字，是 Finn 的笔迹。「自家的」。")
        elif g.get("lease") == "renew" and not term(g["day"]):
            lines.append("门上贴着房东的条子。「开春见」。")
        if term(g["day"]) and "campaign" not in g:
            lines.append("第二个季末。Hazel 在那扇门旁边添了一把椅子，椅子上搁着一块没标价的石头。")
    return {"papyrus": lines}
