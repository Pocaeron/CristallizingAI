"""南山经 · 山外有山。地望、物产与异兽取材自古籍，矿样与书中情节为原创。"""

from dataclasses import dataclass

from .themes import heading
from .field import draw, pause, require, stamp

SITE = "中国 · 南山古道"
ORIGIN = "南山经残卷 · 幻想标本"
PAGES = ("leaf1", "leaf2", "leaf3")
TRACES = ("trace1", "trace2", "trace3")
STAGES = ("scroll", *PAGES, *TRACES, "fold")


@dataclass(frozen=True)
class Entry:
    hill: str
    beast: str
    margin: str
    sighting: str
    encounter: str
    mineral: str
    detail: str
    value: int


# 下标写入存档。已有条目不得重排。
BOOK = (
    Entry("招摇山", "狌狌", "桂林临西海，白耳兽出没，西流水中有育沛。",
          "两只白耳朵从桂树后探出来。它四肢着地挪了两步，忽然直起身子，拔腿往海边跑。",
          "狌狌把你的鞋摆在河滩上，鞋尖朝西。鞋里全是湿漉漉的小石子。",
          "育沛 · 西海潮", "蜜色石胆里，一粒小小的浪头反复撞向西壁。", 1650),
    Entry("堂庭山", "白猿", "长臂白猿攀棪木，山中见水玉、黄金。",
          "满树红果晃个不停。一条雪白的长臂垂下来，用透明石片接了半天日光。",
          "白猿把光斑移到 Finn 鼻尖，等他打完喷嚏才肯松手。",
          "堂庭水玉", "晶柱通明，细金丝悬在正中。转过一面，金丝就挂满了果子。", 2080),
    Entry("杻阳山南坡", "鹿蜀", "南坡产赤金。马形兽白头、虎纹、红尾，鸣声似歌。",
          "林中有人唱歌。镜头推近，白脑袋底下是一身斑斓虎纹，身后一条红尾巴扫着马蹄印。",
          "鹿蜀从矿脉上迈过去。它每唱一句，石头里就多出一道红线。",
          "赤金谣", "细密的红纹像一排唱到一半的工尺谱。", 2490),
    Entry("杻阳山北坡", "旋龟", "北坡产白金。山中怪水里有鸟首蛇尾的龟，叫声如劈木。",
          "水里传来劈木声。伸出来的是一颗鸟头，转身时背甲底下拖过一条蛇尾。",
          "旋龟在岸边停下。顺着它叩击的方向望去，背阴处有一截雪亮的矿脉。",
          "判木银", "断口银白，轻轻合拢两边，掌心能感觉一棵树倒下。", 1790),
    Entry("基山", "猼訑", "向阳处有玉。羊形兽有九尾四耳，眼长在背上。",
          "雾里晃着九条尾巴。Hazel 绕到背后，才发觉自己一直被盯着。四只耳朵一齐朝她转了过来。",
          "猼訑低头吃草，背上的眼睛却眨了眨。你这才发现草下还压着一张画反了的脸。",
          "背月璧", "玉璧背面生着一眼新月，只有背对灯火才看得见。", 1330),
    Entry("青丘山南坡", "九尾狐", "南坡多玉。狐有九尾，叫声像婴儿。",
          "山坳里传来婴儿啼哭。石上有九道尾痕。那东西回头时，尖嘴上还沾着一小撮白绒。",
          "九尾狐把九块玉排成一行。你捡起中间那块，其余八块便跟着尾巴一起消失了。",
          "青丘九窍玉", "九个小孔里只有八个通透。最后一个孔里，有谁正往外看。", 2850),
    Entry("青丘山北坡", "灌灌", "北坡多青雘。山里有长得像鸠、鸣声如呵斥的鸟。",
          "一只像鸠的小鸟跟了整整半里。Finn 每往太阳底下走一步，它就很响地呵斥一声。",
          "灌灌终于把你们赶进了山阴。它在一块青石上踩了两脚，把脚印盖在空白纸上。",
          "青雘印", "石粉落水成青。用它画的鸟，第二天总会换一根树枝站。", 990),
    Entry("青丘山英水", "赤鱬", "英水往南流。有人面的鱼，声音像鸳鸯。",
          "水面映着三张脸。岸上只有两个人。第三张脸朝上眨了眨眼，水底传来一对鸳鸯的叫声。",
          "赤鱬把一枚圆石顶出水面。Hazel 在照片背后写道，今天是鱼先发现了我们。",
          "英水照影石", "水线把卵石分成两半。上半映人，下半映鱼。", 1520),
)
RELICS = tuple((e.mineral, e.detail, e.value) for e in BOOK) + (
    ("第十一山", "赭色石皮包着一汪深蓝。天然裂口里，十重山影围着一扇亮灯的小窗。", 11),
)


SKETCHES = (
    "{}的画像干了，眼睛还在转。",
    "墨还没干，{}已经在纸上换了个姿势。",
    "{}低头看了看自己的画像，往旁边让了半步。",
)


def arrive(g):
    g.setdefault("visited", []).append("shanhai")
    g["pending"] = "scroll"
    g["notes"] += [
        "包结核的旧纸一沾水，现出一行小字。自招摇至箕尾，共十山。",
        "Hazel 说她数过了。纸上明明有十一座。最后那座山，竟然挂着咱们的招牌。",
        "A 晾干包纸，保留普通结核就好。B 点亮灯，沿墨迹走进残卷。",
        "队伍已经回店。卷中不走日历，只有一只标本匣和三页画纸。",
    ]


def candidates(g):
    book = g["atlas"]
    pos = len(book["pages"])
    target = book["route"][pos]
    rng = draw(g, "map-options", pos)
    # 让两种九尾兽同场，防止只看尾数就能选中。
    rest = [i for i in range(len(BOOK)) if i != target]
    other = {4: 5, 5: 4}.get(target)
    if other is None:
        other = rng.choice(rest)
    rest.remove(other)
    keys = [target, other, rng.choice(rest)]
    rng.shuffle(keys)
    return keys


def choices(g):
    if g["pending"] in PAGES:
        return "ABC"
    return "AB"


def prompt(g):
    book = g["atlas"]
    pos = len(book["pages"])
    target = BOOK[book["route"][pos]]
    g["pending"] = PAGES[pos]
    g["notes"] += [f"残卷 · 第 {pos + 1} 页　{target.sighting}",
                   "按异兽的形貌和声音，对照旁注找出这一页的采样地。"]
    for letter, i in zip("ABC", candidates(g)):
        e = BOOK[i]
        g["notes"].append(f"{letter} {e.hill}　{e.margin}")


def finish(g, offset, secret=False):
    book = g["atlas"]
    # 仅保留亲历的页，未走过的地点不写进图鉴。
    del book["route"]
    index = len(BOOK) if secret else book["sample"]
    if index is None and all(p["sketch"] for p in book["pages"]):
        visitor = BOOK[book["pages"][-1]["index"]].beast
        result = f"{visitor}落款"
        book["colophon"] = f"山神把笔递给{visitor}。它画下了你，旁边写着「有兽焉，日守空匣，遇奇石而笑」。"
        g["notes"].append(book["colophon"])
    elif index is None:
        result = "空匣归来"
        g["notes"].append("天亮了。匣子里没有石头，纸页上还有未干的爪印。")
    else:
        require("H1" not in g["stones"], "南山标本已经入库。")
        if secret:
            line = "把晶洞凑近耳边，听见有人问「老板，这块怎么卖？」正是你第一天开张时的声音。"
            skin = "箕尾山外 · 原生裂面"
            book["sample"] = None
        else:
            e = BOOK[index]
            line = e.encounter
            skin = f"{e.hill} · {e.beast}引路"
        g["stones"]["H1"] = dict(source="scroll", grade=offset + index, state="kept",
                                  checked=False, skin=skin, inscription=line)
        result = RELICS[index][0]
        g["notes"].append(f"{result} 已锁进私人抽屉。用 card H1 查看。")
    book["result"] = result
    g["journal"].append(f"{stamp(g['day'], g)} · 南山经 · {result}。用 atlas 重读手卷。")
    g["pending"] = None
    pause(g, "story")


def turn(g, offset):
    book = g["atlas"]
    pages = book["pages"]
    if len(pages) < 3:
        prompt(g)
    elif all(p["found"] for p in pages) and sum(p["sketch"] for p in pages) >= 2:
        g["pending"] = "fold"
        g["notes"] += [
            "把三页纸对着灯叠起来。两道墨线接成了屋檐，第三页透出一扇亮灯的小窗。",
            "卷尾的龙首鸟身山神从纸边探出头。「十座山是我们画的。最后这一座，是谁在等你？」",
            "A 把匣子翻过来，若有矿样便归还山中，装走那一扇窗。市价只有 11 点。",
        ]
        if book["sample"] is not None:
            g["notes"].append(f"B 带回{BOOK[book['sample']].mineral}，把灯留给下一位赶路的人。")
        else:
            g["notes"].append("B 合上空匣，把笔借给最后一只异兽。还差一幅画。")
    else:
        finish(g, offset)


def reply(g, c, offset):
    stage = g["pending"]
    require(c in list(choices(g)), "请按当页提示回电。")
    if stage == "scroll":
        if c == "A":
            g["pending"] = None
            g["notes"].append("包纸晾干后，墨迹又淡了下去。")
            return
        rng = draw(g, "south-scroll", g["day"])
        g["atlas"] = {"route": [rng.choice(group) for group in ((0, 1), (2, 3, 4), (5, 6, 7))],
                      "sample": None, "pages": []}
        g["notes"].append("页脚写着，三处路标都要找对。至少画下两只引路的异兽，才看得见归路。")
        prompt(g)
        return
    book = g["atlas"]
    if stage == "fold":
        finish(g, offset, secret=c == "A")
        return
    pos = len(book["pages"])
    index = book["route"][pos]
    e = BOOK[index]
    if stage in PAGES:
        if candidates(g)["ABC".index(c)] != index:
            g["notes"].append(f"岔路尽头只剩半行字。原来是{e.hill}的{e.beast}。没追上。")
            book["pages"].append(dict(index=index, found=False, sketch=False))
            turn(g, offset)
            return
        g["pending"] = TRACES[pos]
        swap = "" if book["sample"] is None else f"原来的{BOOK[book['sample']].mineral}会归还山中。"
        g["notes"] += [e.encounter, f"A 装入{e.mineral}，估价 {e.value} 点。{swap}",
                       f"B 不动这块石头，画下{e.beast}。匣中原物不变。"]
        return
    if c == "A":
        book["sample"] = index
    book["pages"].append(dict(index=index, found=True, sketch=c == "B"))
    g["notes"].append(f"{e.mineral}已入匣。" if c == "A" else SKETCHES[pos].format(e.beast))
    turn(g, offset)


def read(g):
    book = g.get("atlas")
    require(book, "这本手卷还没有记录。")
    lines = [heading("H1"), "南山经 · 旧港店藏手卷"]
    for p in book["pages"]:
        e = BOOK[p["index"]]
        label = "失迹" if not p["found"] else "写生" if p["sketch"] else "采样"
        lines.append(f"〔{label}〕{e.hill} · {e.beast}　{e.margin}")
        if p["found"]:
            lines.append(e.encounter + "　所见矿样 · " + e.mineral)
    if "colophon" in book:
        lines.append(book["colophon"])
    lines.append("卷尾 · " + book.get("result", "待续"))
    return {"atlas": lines}
