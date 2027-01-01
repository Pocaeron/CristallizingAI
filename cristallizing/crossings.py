"""两处考察站的来信。剧情、人物与标本均为游戏虚构。"""

from .field import draw, last_day, local, pause, post, require, stamp

SITES = {"north": "北境 · 白鸦峡湾", "andes": "安第斯 · 倒雨谷"}
STAGES = ("snow", "well", "rune", "dawn", "stairs", "water1", "water2", "harvest")
ORIGINS = {"mimir": "世界树根下 · 幻想标本", "uku": "大地内侧 · 幻想标本"}
NORTH = (
    ("鸦羽冰", "一根黑羽冻了一半，露在外面的半根还在落雪。", 260),
    ("井底的白昼", "井水在晶体里向上流。一只金色的眼睛慢慢转向天光。", 2350),
    ("空眼石", "石头中间有一个圆孔。透过它看旧货，裂隙深处会先天亮。", 170),
)
VALLEY = (
    ("倒雨银", "银枝从石面向下伸展，末梢有一小片还没落下的雨。", 1450),
    ("回声玉髓", "三层空腔叠着同一声招呼，最后一声离得最近。", 680),
    ("地下的穗", "金色的晶芽长出黑土，每一粒都映着一轮没有升起的太阳。", 2900),
    ("春天的遗产", "剖面里是一扇极小的店门。门里有盏灯，门外挂着两块招牌。", 15),
    ("盲根", "白色石根长成一个问号。最末端还沾着一粒干土。", 120),
)
RELICS = NORTH + VALLEY
MARKS = ("鹿角", "船钉", "羽毛")  # 旧存档里的井沿刻痕，仍按原题作答
HUES = ("金褐", "暗红", "炭黑", "灰白")
BEDS = {"A": "枯井", "B": "种床", "C": "墓前的碗"}


def give(g, offset, site, index, note):
    if site == "north":
        key, origin, skin = "N1", "mimir", "霜白 · 鸦爪压印"
    else:
        key, origin, skin = "U1", "uku", "暗红 · 黑土细纹"
        index += len(NORTH)
    require(key not in g["stones"], "该站已交付标本。")
    g["stones"][key] = dict(source=origin, grade=offset + index, state="kept",
                            checked=False, skin=skin, inscription=note)
    entry = f"{stamp(g['day'], g)} · {SITES[site]} · {RELICS[index][0]} · {key}"
    g["journal"].append(entry)
    g["notes"] += [note, entry + " 已锁进私人抽屉。"]
    pause(g, "story")


def arrive(g, site, sale):
    g.setdefault("visited", []).append(site)
    if site == "north":
        g["pending"] = "snow"
        g["notes"] += [
            "相机里有一张倒着下的雪。把照片翻过来，树根间有两只渡鸦在争一枚镜头盖。",
            "A 把照片装进档案袋，到此为止。B 把镜头盖拧开，听它们争什么。",
        ]
    else:
        g["buried"] = {"sale": sale, "water": ""}
        g["pending"] = "stairs"
        g["notes"] += [
            "洞里传来打烊的铃声。Hazel 数了数地上的脚印，往下两双，往上三双。",
            "最小的那双鞋，鞋底钉着和店门上同样的铜花。",
            "A 封存照片。B 顺着第三双脚印，走下长满根须的台阶。",
        ]
    g["notes"].append("人和石头都已到店。回电之前，日历不走。")


def choices(g):
    stage = g["pending"]
    if stage == "well":
        return "ABC" if g["cash"] >= 360 else "AC"
    if stage in ("rune", "water1", "water2"):
        return "ABC"
    return "AB"


def north(g, stage, c, offset, opening=None):
    lines = g["notes"]
    if stage == "snow":
        # 他要的是店主自己的记忆。开张那天的三枚结核，只在第一天的柜台上出现过。
        rng = draw(g, "well-marks", g["day"])
        ask = rng.randrange(3)
        answer = opening[ask]
        options = [answer] + rng.sample([h for h in HUES if h != answer], 2)
        rng.shuffle(options)
        g["frost"] = {"ask": ask, "answer": answer, "options": options, "opening": list(opening)}
        g["pending"] = "well"
        lines += [
            "一只渡鸦说它负责思想，另一只说它原本负责什么，已经忘了。",
            "树根下，密米尔从井里掬出一捧水。倒影里有只独眼，正从水下看你。",
            "「奥丁留下过一只眼睛。开矿石店的，拿一段记忆就够了。要你自己的。」",
            "A 答应他。他会问一件你开张那天的事，问的时候手边没有东西可翻。",
            "B 付 360 点，请还记事的那只渡鸦飞回雾巷，把开张那天的三张包纸衔来，摊在井沿上再答。"
            if g["cash"] >= 360 else "请渡鸦跑一趟要 360 点，店里不够。",
            "C 把照片带回去，拿一片小小的冰作纪念。",
        ]
        return
    f = g["frost"]
    if stage == "well" and c != "C":
        if c == "B":
            post(g, -360, "北境 · 渡鸦取回包纸")
        g["pending"] = "rune"
        if "answer" not in f:
            lines.append("拓片从左到右  " + "  /  ".join(f["marks"]) if c == "B" else "照片上的井沿一点点褪成了白色。")
            lines += [f"密米尔问，刚才从左数第 {f['ask'] + 1} 处刻的是什么？", "A 鹿角　B 船钉　C 羽毛"]
            return
        lines.append("包纸摊在井沿上，从左到右  " + "  /  ".join(f["opening"]) if c == "B"
                     else "密米尔把那捧水泼回井里。水面合上了，什么也照不见。")
        lines += [f"「开张那天，摊主在你柜台上搁了三枚结核。从左数第 {f['ask'] + 1} 枚，"
                  f"也就是 G{f['ask'] + 1}，皮是什么颜色？」",
                  "　".join(f"{letter} {hue}" for letter, hue in zip("ABC", f["options"]))]
        return
    right = (f["options"]["ABC".index(c)] == f["answer"] if "answer" in f
             else MARKS["ABC".index(c)] == f["marks"][f["ask"]]) if stage == "rune" else False
    if stage == "rune" and right:
        g["pending"] = "dawn"
        lines += [
            "两只渡鸦同时叫出了对方的名字。井底升起一颗通明的石头，旁边浮着一只空空的眼眶。",
            "A 取走井底的白昼。它值得一笔好价钱。",
            "B 取走空眼石。卖不出几个钱，但只要它锁在抽屉里，往后能透过它看穿三枚没开的原石。",
        ]
        return
    if stage == "dawn" and c == "B":
        g["sight"] = 3
        give(g, offset, "north", 2, "闭上一只眼睛，看见的东西反倒多了。")
    elif stage == "dawn":
        give(g, offset, "north", 1, "在这口井里，一天有两次日出。另一次在水下。")
    else:
        give(g, offset, "north", 0, "渡鸦把照片塞回你手里。" if stage == "well" else
             "你答错了。忘事的那只渡鸦替你难过了一会儿，拔下一根羽毛压在井沿上。")
    del g["frost"]
    g["pending"] = None


def water_prompt(g):
    return f"还剩 {2-len(g['buried']['water'])} 瓢。A 枯井　B 种床　C 墓前的碗。可以重复浇。"


def valley(g, stage, c, offset):
    b = g["buried"]
    lines = g["notes"]
    if stage == "stairs":
        g["pending"] = "water1"
        lines += [
            "台阶尽头的矿石店和你的店一模一样。地板上全是星星，头顶悬着黑土和千万条根。",
            "柜台后坐着上一任店主。她已经去世四十年了，还把铅笔别在耳朵上。",
            b["sale"] + "她说，地上卖出去的东西，在这里总会留下一点影子。",
            "她把水桶推过来。「两瓢水。井喝饱了会长银，种子喝饱了会结穗。我的碗只要一瓢，就能说出想托你带回去的话。」",
            water_prompt(g),
        ]
        return
    if stage in ("water1", "water2"):
        b["water"] += c
        lines.append("你浇了" + BEDS[c] + "。" + {
            "A": "井壁渗出一线银光。", "B": "土里有东西顶了顶你的手指。",
            "C": ("水漫过碗沿。她用铅笔写下了自己当年的店名，又轻轻擦掉。"
                  if b["water"] == "CC" else "碗底浮出一行字。「请给我门口那一粒种子留点水。」"),
        }[c])
        if stage == "water1":
            g["pending"] = "water2"
            lines.append(water_prompt(g))
        else:
            g["pending"] = "harvest"
            lines += [
                "天快亮了。门口挂着两只一模一样的背篓，你只能带走一只。",
                ("A 从井里提银，碎银额外卖得 550 点。" if b["water"] == "AA" else
                 "A 取走井边的银枝。" if "A" in b["water"] else "A 井已干，取走压住井盖的回声玉髓。"),
                "B 带走种子。种床得过水才会发芽。两瓢长出金穗，浇过碗的种子藏了一封信。",
                "种子三天后醒，最晚赶在本季打烊前。要是打烊当天才带回，它当晚就醒。",
            ]
        return
    g["pending"] = None
    if c == "A":
        if b["water"] == "AA":
            post(g, 550, "倒雨谷 · 多余碎银当场变卖")
            lines.append("筛出的碎银就地换了 550 点。")
        give(g, offset, "andes", 0 if "A" in b["water"] else 1,
             "她给你盖了店章，年份倒着印在纸背上。")
        del g["buried"]
    else:
        b["due"] = min(last_day(g["day"]), g["day"] + 3)
        lines.append(f"一粒黑色种子躺在柜台上。{stamp(b['due'], g)} 日醒来。")
        sprout(g, offset)


def sprout(g, offset):
    b = g.get("buried")
    if not b or b.get("due") != g["day"]:
        return False
    water = b["water"]
    if water == "BB":
        index, text = 2, "第一粒穗子裂开时，柜台上落了一小片正午。"
    elif set(water) == {"B", "C"}:
        index = 3
        text = "种子裂开，里头卷着一封信，只有一句话。「四十年了，替我把门口那块歇业的牌子翻过来吧。」"
    elif water == "CC":
        index, text = 4, "种子没醒。石根上长出两圈铅笔字，是那家店的名字。第一圈是「明天」，第二圈还是「明天」。"
    elif "B" in water:
        index, text = 0, "根须沿着井水的来路长回去，拔出来时已变成了一枝银。"
    else:
        index, text = 4, "种子没醒。耳朵贴着花盆，能听到有人在楼下轻轻扫地。"
    give(g, offset, "andes", index, text)
    del g["buried"]
    return True


def reply(g, c, offset, opening=None):
    stage = g["pending"]
    require(c in list(choices(g)), "没有这个选项，或余额不足。")
    if stage in ("snow", "stairs") and c == "A":
        g.pop("buried", None)
        g["pending"] = None
        g["notes"].append("相纸渐渐干透。店门口有客人推门进来。")
    elif stage in ("snow", "well", "rune", "dawn"):
        north(g, stage, c, offset, opening)
    else:
        valley(g, stage, c, offset)
