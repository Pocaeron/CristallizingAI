"""雾湾岛。先固定自然事件，再接受店主的回复。"""

from datetime import date
import random


SEASONS = ("秋", "春")
SEASON_DAYS = 28


def today():
    """真实日期。只有 new --daily 的存档会用到，隔天才续上。"""
    return date.today().isoformat()


def term(day):
    """第几季。秋季是 0，开春以后是 1。日历在存档里连续计数。"""
    return (day - 1) // SEASON_DAYS


def last_day(day):
    return (term(day) + 1) * SEASON_DAYS


def local(day):
    """季内第几天，只用于显示。"""
    return (day - 1) % SEASON_DAYS + 1


def season_name(day):
    season = term(day)
    return f"第{season // 4 + 1}年{'秋冬春夏'[season % 4]}"


def stamp(day, game=None):
    label = season_name(day) if game and "campaign" in game else SEASONS[term(day)]
    return f"{label} {local(day)}"


PAUSES = {
    "week": "〔歇口气〕这一周的账结了。门外有人在等你。讲一件这周的事，或者不讲，都由你。",
    "story": "〔歇口气〕这一趟带回来的不只是石头。想讲给门外的人听，现在正好。不讲也行。",
    "close": "〔歇口气〕灯关了。这一季怎么过的，门外的人大概想听你亲口说。",
}


def pause(game, kind):
    """提醒店主外面还有人。只是一行字，不拦任何动作。"""
    line = PAUSES[kind]
    if line not in game["notes"]:
        game["notes"].append(line)


def draw(game, stream, key):
    return random.Random(f"v1/{game['seed']}/{stream}/{key}")


def require(ok, message):
    if not ok:
        raise ValueError(message)


def post(game, amount, reason):
    game["cash"] += amount
    game["ledger"].append([game["day"], amount, reason])


def start_letter(game):
    game.update(day=18, revision=42, pending="E18", camera="雾湾岛",
                pair=["left", "right"], phase="letter")
    post(game, 5100, "秋季第 18 天结余")
    game["notes"] = [
        "Hazel 来电 · 灰色岩壁上，一枚蓝壳向上走了两厘米。Finn 说那是水带着空壳在走。",
        "我想看它自己转一次弯。末班船还有二十分钟。老板，我们留吗？",
        "A 原船带相机回来，免费。B 留相机到明春，600。C 再留三天，4,800。",
        "明早发工资 900，第 21 天傍晚收尾款 1,200。今晚不能借款。",
        "选 C 可加 --observe scale 放标尺，或 --observe tide 记录潮位。",
        "客人收 B17 左半 800、整对 2,400。右半在私人抽屉，卖整对须加 --unlock。",
    ]


def letter_reply(g, choice, sale, unlock, observe):
    require(choice in ("A", "B", "C"), "请选择 A、B 或 C。")
    require(sale in (None, "B17.left", "B17.pair"), "买家只收左半或整对。")
    require((sale == "B17.pair") == unlock, "只有出售整对时需明确传入 --unlock。")
    require(choice == "C" or not observe, "只有留岛观察时才可下达观察指令。")
    cost = {"A": 0, "B": 600, "C": 4800}[choice]
    payment = {None: 0, "B17.left": 800, "B17.pair": 2400}[sale]
    balance = g["cash"] + payment - cost - 900
    require(balance >= 0, f"明早发薪还差 {-balance} 点。交易和拨款均未执行。")
    if sale:
        post(g, payment, "卖出 " + sale)
        g["pair"] = ["right"] if sale == "B17.left" else []
    if cost:
        post(g, -cost, "安装固定箱" if choice == "B" else "延期三天含改签")
    g.update(pending=None, phase="return", choice=choice, observe=observe)
    g["notes"].append(f"回电 {choice} 已发出。明早发薪后余 {balance} 点。")


def letter_day(g):
    if g["phase"] == "spring":
        g["notes"].append(
            "第十九夜，四十七枚蓝壳从左向右爬过画面。最后一枚走得很慢。"
            if fair(g) else
            "固定箱还在。前十六张都是气泡，最后一张有一枚空壳贴在玻璃上。")
        g.update(camera="店内", phase="end", season="次年春", day=1)
        return
    g["day"] += 1
    if g["day"] == 19:
        post(g, -900, "全店工资")
        g["notes"].append("工资已付。")
    if g["day"] != 21:
        return
    post(g, 1200, "已交货订单尾款")
    g.update(phase="end", camera="店内")
    if g["choice"] == "B":
        g.update(phase="spring", camera="岛上固定箱")
        g["notes"].append("队伍返航，固定箱已装好。用 epilogue 快进到明春取相机，不计新账。")
    elif g["choice"] == "A":
        g["notes"].append("Finn 在两枚壳之间找到一线银痕。要是镜头再近一点就好了。"
                          if fair(g) else "岩壁被淹了。你手里有本站唯一一张淹水前的岸线远景。")
    elif fair(g):
        g["notes"].append("第二夜，蓝壳绕过一粒石英砂，拐了个很小的弯。Hazel 划掉了「空壳」。")
        if g["observe"] == "scale":
            g["notes"].append("标尺和砂粒始终静止。排除了相机移动造成的错觉。")
        if g["observe"] == "tide":
            g["notes"].append("潮位记录和底片对上了。它在逆着水流走。")
    else:
        g["notes"].append("连下三天雨。没有蓝壳，只有一张淹水时刻图和一沓湿收据。")
        if g["observe"] == "tide":
            g["notes"].append("连续水位记录标出了下次能靠岸的两小时。")


def fair(g):
    return draw(g, "weather", 18).randrange(2) == 0


def check_camp(g):
    team = g["trip"]
    if not team or team.get("site"):
        return
    if g["day"] == team["launch"] + 2:
        g["pending"] = "tide"
        g["notes"].append("Hazel 来电 · 潮沟里响了一声，像两只杯子轻轻碰在一起。")
        g["notes"].append("A 按期回船，带回一枚沙滩结核。B 追加 650，租小艇追进潮沟，可能空手。")


def land(g):
    """回程总在出发后的第三天。返回能否开出的新结核。"""
    team = g["trip"]
    g.update(trip=None, camera="店内")
    if team["route"] == "A":
        g["notes"].append("Finn 带回一枚还沾着海盐的结核。")
        return "shore"
    roll = draw(g, "inlet", team["launch"]).randrange(100)
    if roll < 40:
        g["notes"].append("风雨封住潮沟。船油、旅费和工钱全花了，箱子里只剩湿报纸。")
        return None
    if roll < 80:
        g["notes"].append("Hazel 拍到两排蓝色石壳，带回一枚拇指宽的样本。")
        return "inlet"
    g["notes"].append("涨潮那一刻，整片崖壁响了。成千上万枚空腔在海水里一起鸣唱。")
    label = "复访" if any("雾湾岛「鸣潮壁」" in entry for entry in g["journal"]) else "首次近距离记录"
    g["journal"].append(f"{stamp(g['day'], g)} · 雾湾岛「鸣潮壁」{label}，样本与现场底片各一。")
    return "chorus"
