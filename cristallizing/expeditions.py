"""长线自然考察。站点归属、季节、当地线索与神话入口。"""
from typing import NamedTuple

from . import cabinet, crossings, egypt, minerals, shanhai, voyage
from .field import SEASON_DAYS, draw, local, post, require, stamp


class Station(NamedTuple):
    region: str
    name: str
    days: int
    fee: int
    best: str
    mineral: str
    life: str
    report: str
    find: str


# 都是店主世界里的虚构采集点。普通观察与罕见发现分开入册。
STATIONS = {
    "mist": Station("mist", "雾湾岛", 3, 460, "秋", "蓝纹玉髓", "潮线蓝螺",
                    "退潮时，蓝壳把沙子梳出两道辙。", "几千枚空壳嵌在崖上，偏西风一吹，整片石壁开始鸣唱。"),
    "cape": Station("mist", "针锚岬", 4, 540, "冬", "磁铁矿", "风标燕鸥",
                    "鸟群停在背风面，脚环上沾满黑砂。", "黑砂在潮头竖起一片细针，像一座刚冒出海面的松林。"),
    "lagoon": Station("mist", "薄帆礁", 5, 630, "夏", "霰石", "帆鳍虾",
                      "一只虾拖着一小片贝壳逆流而上。", "退去的海水露出一排石帆，每一面都朝着雾巷。"),
    "north": Station("north", "白鸦峡湾", 5, 690, "冬", "冰洲石", "白颈渡鸦",
                     "一只渡鸦埋下了镜头盖。另一只换了个地方，又埋了一遍。", "一整面透明方解石把岸上的人映成两支队伍。"),
    "pine": Station("north", "针叶谷", 3, 440, "秋", "琥珀", "松针象甲",
                    "虫子咬过的痕迹在树脂里隔年仍然看得见。", "树脂里有三代松针。最薄的一层留着翅脉。"),
    "fjord": Station("north", "极昼滩", 6, 740, "夏", "拉长石", "雪线蛾",
                     "白夜里，蛾群只扑向石头上那道蓝光。", "天光斜过去的一刻，整片碎石滩从脚下亮到了对岸。"),
    "andes": Station("andes", "倒雨谷", 7, 830, "春", "自然银", "倒雨蜂鸟",
                     "上升气流把雨滴送回了花里。", "洞壁的银枝和地面上那棵树的根一一相扣。"),
    "salt": Station("andes", "镜盐盆地", 5, 590, "冬", "石盐", "镜羽水鸟",
                    "盐壳上只留下半只脚印，另一半在镜面下。", "数百枚空心盐盒里各装着半滴雨水。"),
    "terrace": Station("andes", "红阶田", 4, 510, "夏", "菱锰矿", "穗尾鼠",
                       "红土里藏着一小把新谷，壳都剥得很干净。", "整层粉红的断面绕着一截炭化的谷穗长了出来。"),
    "shanhai": Station("shanhai", "南山古道", 8, 910, "秋", "青玉", "白额小麂",
                       "足迹在第十块界碑后分成了两行。", "石缝里找到一条被树根托到半空的旧栈道。"),
    "creek": Station("shanhai", "流青溪", 4, 520, "春", "萤石", "青背溪蟹",
                     "翻开一块石头，底下的蟹正抱着一枚小方晶。", "浅滩下的紫色方晶层层套叠，最里头封着一粒水。"),
    "bamboo": Station("shanhai", "苦竹岭", 5, 620, "夏", "石英", "竹影狸",
                      "竹叶擦过细脉时，林子里响起婴儿似的一声叫。", "断层把同一排竹根错开了一尺，裂缝里全是水晶。"),
    "egypt": Station("egypt", "尼罗河西岸", 6, 740, "冬", "红玉髓", "砂舟甲虫",
                     "甲虫推着一枚恰好和自己一样重的石子。", "河床上整片红玉髓都磨成了水滴，尖端朝上游。"),
    "dune": Station("egypt", "风琴沙丘", 4, 490, "秋", "石膏", "耳廓沙狐",
                    "沙狐循着地底的空响，在沙坡上停了三次。", "石膏花在沙丘背面开出一整座倒扣的花园。"),
    "oasis": Station("egypt", "苇影泉", 5, 610, "春", "孔雀石", "绿翅蜻蜓",
                     "蜻蜓在铜绿的浅水里蜕下了一件完整的衣裳。", "泉边一段枯芦苇，内壁已被细密的绿绒盖满。"),
}

REGIONS = {
    "mist": ("雾湾群岛", "钟声隔水响了两遍。老船长问，有没有一件本地的石头，你舍不得卖？"),
    "north": ("北境", "照片缺了一角。给这里的原石做一次鉴定，留一份关于它的记忆。"),
    "andes": ("安第斯", "脚印通到一张旧价签下面。试着让这里的一件标本跟客人走。"),
    "shanhai": ("南山", "包纸上多出一道墨线。把这一带的石头放进展柜，等人来认路。"),
    "egypt": ("河谷", "有人在收支簿两面各画了半架秤。试试亲手加工这里的一件石头。"),
}
ENTRIES = {"wake": "mist", "snow": "north", "stairs": "andes", "scroll": "shanhai", "barque": "egypt"}
LEADS = {
    "Finn": (0, "熟悉航期，船费省 10%"),
    "Hazel": (0, "随身带标尺，罕见发现率 +7 个百分点"),
    "Evelyn": (900, "摄影师，深探也能留下当地观察"),
    "Oliver": (1200, "后勤主管，深探空手时退船费的一半"),
}


def init(g):
    g["campaign"] = dict(lead="Finn", crew={"Finn": 0, "Hazel": 0}, records={}, marks=[],
                         stories=[], buildings=[], work=0, catalog_version=1)
    g["notes"] += ["门后钉着一张旧地图。铅笔圈起十五个地方，圈里什么也没写。",
                   "长线开张 · map 看船期，book 翻图鉴，minerals 查矿样，cabinet 看百物柜，crew 选领队，plans 看扩建。"]


def rush(g, site):
    if not g["campaign"].get("catalog_version"):
        return 0
    last = g["campaign"]["records"].get(site, {}).get("last_day")
    return 140 if last is not None and g["day"] - last < 7 else 0


def fare(g, site):
    c = g["campaign"]
    lead = c["lead"]
    discount = (10 if lead == "Finn" else 0) + min(10, c["crew"][lead])
    return STATIONS[site].fee * (100 - discount) // 100 + rush(g, site)


def routes(g):
    if g["trip"] or g["phase"] != "shop" or g["pending"]:
        return []
    return [k for k, s in STATIONS.items()
            if local(g["day"]) + s.days <= 28 and fare(g, k) <= g["cash"]]


WEATHER = (("逆风", -12), ("平稳", 0), ("晴窗", 12))


def forecast(g, site, day):
    # 同站同周的预报固定，不能退出菜单反复刷新。出发后沿用出发周。
    return draw(g, "weather/" + site, (day - 1) // 7).choices(WEATHER, [2, 5, 3])[0]


def chart(g):
    allowed = routes(g)
    known = minerals.known(g)
    lines = ["考察簿 · ★ 当季  × 本日无法发船。dispatch 站名代码，同行者共用一台相机。"]
    for k, s in STATIONS.items():
        rec = g["campaign"]["records"].get(k, {})
        surcharge = "（含急返 140）" if rush(g, k) else ""
        sym = "★" if g["season"].endswith(s.best) else " "
        lines.append(f"{sym}{' ' if k in allowed else '×'} {k} · {REGIONS[s.region][0]} / {s.name} "
                     f"{s.days}天 {fare(g, k)}点{surcharge} · {s.best}旺季 · {forecast(g, k, g['day'])[0]} · 已访{rec.get('visits', 0)}次 · 百物 {cabinet.progress(g, k)} 种"
                     f" · 矿样 {len(known.intersection(minerals.POOLS[k]))} 种")
    return lines + ["预报按出发周固定。逆风让观察与深探空手率增加 12 个百分点，晴窗降低 12 个百分点。", "临行只付往返费用。中途有一次来电，额外支出由你决定。季末前必须回港。"]


def crew(g):
    c = g["campaign"]
    lines = [f"领队 · {c['lead']}。每次返航，该领队下趟船费再省 1 个百分点，最多 10。"]
    for name, (fee, perk) in LEADS.items():
        status = f"带队 {c['crew'][name]} 次" if name in c["crew"] else f"签约 {fee} 点，长期"
        lines.append(f"lead {name} · {status} · {perk}")
    return lines


def lead(g, name):
    c = g["campaign"]
    require(not g["trip"] and name in LEADS, "先等人回港，再从 crew 选领队。")
    require(name != c["lead"], "已经由这位领队带队了。")
    if name not in c["crew"]:
        fee = LEADS[name][0]
        require(g["cash"] >= fee, "签约费不足。")
        post(g, -fee, name + " 签约")
        c["crew"][name] = 0
    c["lead"] = name
    g["notes"].append(f"{name} 接过了考察簿。")


def launch(g, site):
    site = site or "mist"
    require(site in routes(g), "这趟无法成行。请查 map，确认余额、相机和本季余日。")
    s, fee = STATIONS[site], fare(g, site)
    name = g["campaign"]["lead"]
    post(g, -fee, f"{name} · {s.name} 往返")
    g.update(camera="随队", trip=dict(site=site, launch=g["day"], back=g["day"] + s.days,
                                  route=None, fee=fee, lead=name))
    g["notes"].append(f"{name} 去了{s.name}，{local(g['trip']['back'])} 日回。照常开店，留意电报。")


def camp(g):
    t = g["trip"]
    if not t or t["route"] or g["day"] != (t["launch"] + t["back"] + 1) // 2:
        return
    s = STATIONS[t["site"]]
    weather, shift = forecast(g, t["site"], t["launch"])
    g["pending"] = "survey"
    g["notes"] += [f"{t['lead']} · {s.name}来电。{weather}。{s.report}",
                   f"A 装一枚原石{'（短线多小件）' if s.days == 3 and g['campaign'].get('catalog_version') else ''}。B 留下观察记录，{30-shift}% 带不回原石。",
                   f"C 加付 240 深探，{42-shift}% 空手，有机会带回罕见晶洞。" if g["cash"] >= 240 else "深探费 240，手头不够。",
                   "D 用采集时间去当地换样，保证带回一件香料、贝壳或植物标本，放弃原石。"]


def answer(g, choice):
    require(choice in ("A", "B", "C", "D"), "请按来电选 A、B、C 或 D。")
    if choice == "C":
        require(g["cash"] >= 240, "深探费不足。")
        post(g, -240, "深探补给")
    g["trip"]["route"] = choice
    g["pending"] = None
    g["notes"].append("电报发出。船期不变。")


def record_action(g, key, action):
    s = g["stones"][key]
    if "fieldsite" not in s:
        return
    c = g["campaign"]
    region = STATIONS[s["fieldsite"]].region
    if action == {"mist":"keep", "north":"inspect", "andes":"sell",
                  "shanhai":"show", "egypt":"cut"}[region] and region not in c["marks"]:
        c["marks"].append(region)
        if seasoned(g, region):
            g["notes"].append("那张旧野签终于找到了对应的柜台编号。")


def seasoned(g, region):
    """每个地区从首次返航单独计时。兼容早期长线档的中文首访日期。"""
    c = g["campaign"]
    for site, rec in c["records"].items():
        if STATIONS[site].region != region:
            continue
        if "first_day" in rec:
            first = rec["first_day"]
        else:
            year, rest = rec["first"][1:].split("年")
            season, day = rest.split()
            first = ((int(year)-1)*4 + "秋冬春夏".index(season))*SEASON_DAYS + int(day)
        if g["day"] - first >= SEASON_DAYS:
            return True
    return False


def evidence(g, region):
    c = g["campaign"]
    records = [r for k, r in c["records"].items() if STATIONS[k].region == region]
    photos = sum(bool(r.get("observed")) for r in records)
    visits = sum(r["visits"] for r in records)
    ready = (visits >= 4 and len(records) >= 3 and photos >= 2 and seasoned(g, region)
             and (region in c["marks"] or photos == 3))
    return visits, len(records), photos, bool(ready)


def book(g):
    c = g["campaign"]
    rows = c["records"]
    found = {}
    for stone in g["stones"].values():
        if "fieldsite" in stone and stone["state"] not in ("raw", "sealed_sale"):
            place = stone["fieldsite"]
            name = stone["mineral"]["name"] if "mineral" in stone else STATIONS[place].mineral
            found.setdefault(place, set()).add(name)
    lines = [f"自然图鉴 · 到访 {len(rows)} 站 · "
             f"观察 {sum(bool(r.get('observed')) for r in rows.values())} · "
             f"奇观 {sum(bool(r.get('wonder')) for r in rows.values())}"]
    for region, (name, hint) in REGIONS.items():
        visits, sites, photos, ready = evidence(g, region)
        if not visits:
            continue
        lines.append(f"【{name}】共 {visits} 趟 · {sites} 站 · {photos} 份观察")
        for k, r in rows.items():
            s = STATIONS[k]
            if s.region != region:
                continue
            lines.append(f"{s.name} ×{r['visits']} · 首访 {r['first']} · "
                         + ("、".join(sorted(found[k])) if k in found else "矿样未鉴藏")
                         + (f" · {s.life}。{s.report}" if r.get("observed") else ""))
            if r.get("wonder"):
                lines.append(f"  ★ {r['wonder']} · {s.find}")
        if region in c["stories"]:
            lines.append("那一页写完了。仍可复访，寻找未记录的景象。")
        elif region in c.get("letters", {}):
            lines.append(f"抽屉里有一封没拆的信。队伍在店时可用 unseal {region}，也可以继续做生意。")
        elif ready:
            lines.append("有人想看看这一带的新样本。下趟带一枚原石回来。")
        elif seasoned(g, region) and sites >= 2:
            if sites < 3:
                lines.append("拼接旧地图时，发现还空着一块。")
            elif photos < 2:
                lines.append("Hazel 想把两处不同地点的观察底片放在一起比一比。")
            elif region not in c["marks"] and photos < 3:
                lines.append(hint + "也可以给最后一处补张底片。")
            else:
                lines.append("旧采样点值得再访。")
    return lines


def arrive(g, make_lot, faces):
    t, c = g["trip"], g["campaign"]
    site, name, way = t["site"], t["lead"], t["route"]
    s = STATIONS[site]
    g.update(trip=None, camera="店内")
    c["crew"][name] += 1
    date = stamp(g["day"], g)
    rec = c["records"].setdefault(site, dict(visits=0, first=date, first_day=g["day"]))
    rec["visits"] += 1
    rec["last_day"] = g["day"]
    _, shift = forecast(g, site, t["launch"])
    key = f"{site}/{t['launch']}"
    peak = g["season"].endswith(s.best)
    if way == "B" or (name == "Evelyn" and way == "C"):
        rec["observed"] = True
        g["notes"].append(f"底片显影 · {s.life}。{s.report}")
    rare = (4 if way == "A" else 14) + 9 * peak + 7 * (name == "Hazel")
    # 重访慢慢缩小搜索范围，仍不能通过翻页或读档重掷。
    rare += min(30, 3 * (rec["visits"] - 1))
    if draw(g, "wonder", key).randrange(100) < rare and not rec.get("wonder"):
        rec["wonder"] = date
        g["notes"].append(f"首次发现 · {s.find}")
        g["journal"].append(f"{date} · {s.name} · {s.find}")
    if way == "D":
        cabinet.collect(g, t, s, len(faces) - len(cabinet.FACES), peak, shift)
        return
    empty = way != "A" and draw(g, "loss", key).randrange(100) < {"B": 30, "C": 42}[way] - shift
    if empty:
        g["notes"].append(f"{name} 空手回来。船票泡软了，底片还能看。")
        if name == "Oliver" and way == "C":
            post(g, t["fee"] // 2, "Oliver 退回备用运输费")
            g["notes"].append("Oliver 退回了一半船费。")
    else:
        k = "F" + str(g["day"])
        # 浅滩的便宜航线仍可收全当地矿种，常规取样较多小件。
        regular = [9, 21, 43, 23, 4, 0]
        if s.days == 3 and c.get("catalog_version"):
            regular = [18, 31, 33, 15, 3, 0]
        weights = {"A": regular, "B": [10, 27, 38, 21, 4, 0],
                   "C": [6, 13, 24, 33, 20, 4]}[way]
        # 先固定品级，再生成与品级相关的外皮提示。
        stone = make_lot(g, k, "shore", weights=weights, stream="deposit/" + site)
        cabinet.collect(g, t, s, len(faces) - len(cabinet.FACES), peak, shift)
        stone["fieldsite"] = site
        minerals.generate(g, k, stone, site)
        g["stones"][k] = stone
        g["notes"].append(f"{name} 从{s.name}带回 {k}。还没敲开。")
    g["notes"].append("考察簿更新 · book")
    region = s.region
    if (empty or region in c["stories"] or region in c.get("letters", {})
            or not evidence(g, region)[-1]):
        return
    c.setdefault("letters", {})[region] = t["launch"]
    g["notes"].append(f"包裹下面压着一封来自{REGIONS[region][0]}的信。unseal {region} 拆封，或留着以后再读。")


def unseal(g, region, faces):
    """同一区域只保留一封信。拆信前不生成剧情状态，不占用店里的相机。"""
    c = g["campaign"]
    require(not g["trip"] and region in c.get("letters", {}) and region not in c["stories"],
            "请等队伍回店后，按 book 中的编号拆信。")
    launch_day = c["letters"].pop(region)
    if region == "mist":
        # 另一路径可凭全区观察领航。没有私藏时不伪造锚点或额外结局。
        anchor = next((f"{k} · {minerals.label(x, faces)}" for k, x in g["stones"].items()
                       if x["state"] == "kept"), None)
        voyage.offer(g, launch_day, "B", anchor, invited=True)
    elif region == "egypt":
        egypt.arrive(g)
    elif region == "shanhai":
        shanhai.arrive(g)
    else:
        tag = next((f"她的柜台上放着 {k} 的旧价签。" for k, x in g["stones"].items()
                    if x["state"] in ("sold", "sealed_sale")), "她的柜台上放着一枚褪色的旧价签。")
        crossings.arrive(g, region, tag)


def invitation(g, stage, choice):
    region = ENTRIES.get(stage)
    if not region:
        return
    if choice == "B":
        g["campaign"]["stories"].append(region)
    else:
        if region == "mist":
            g.pop("voyage", None)
        elif region in g.get("visited", []):
            g["visited"].remove(region)
        g["notes"].append("这次先回店。以后在这片地方带回原石，还有机会。")
