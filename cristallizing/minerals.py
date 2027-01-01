"""长线开石。图录和展签只读已揭晓的标本，未知标本不进入任何进度。"""
from .field import draw, require
from .inscriptions import match
from .mineral_data import POOLS, SPECS

# 品相不和矿种绑定。基础价仍按旧档六档计算。
CONDITIONS = {"局部磕损": -12, "边缘微损": -6, "完整": 0, "保存极佳": 6}
PAIRS = ("一组对件，原本共用一张小签。", "一块旧标签沿中线撕开，两边的编号正好对得上。")
FAKES = {
    "玻璃仿水晶": ("卖家说是天然水晶。复检单上写着人造玻璃，放大后看见一串小气泡。", 25),
    "染色玛瑙冒充原色": ("玛瑙是真的。复检确认那抹蓝是后来染的，跟货签承诺的天然色不符。", 65),
    "拼接晶洞": ("洞口的晶簇和底座来自两块石头。复检时在接缝里看到了胶。", 45),
    "树脂仿虫珀": ("一只小飞虫，六条腿都在。复检确认包住它的是现代合成树脂。", 30),
}
ASSAY_FEE = 65
FAKE_RATE = 10
WARNING = "Iris 提醒，货签有疑点。"
# 个别纹理只在相应形态上描述。未列出的配对以条目自身的候选集为限。
LIMITS = {
    ("菱锰矿", "白色环带"): ("钟乳状", "条带块"),
    ("孔雀石", "同心条带"): ("钟乳状", "葡萄状"),
    ("孔雀石", "丝绢光泽"): ("放射束",),
    ("赤铁矿", "镜面光泽"): ("板晶", "玫瑰状"),
    ("黄铁矿", "平行条纹"): ("立方体", "五角十二面体"),
    ("石盐", "阶梯凹面"): ("漏斗晶",),
    ("霰石", "聚片双晶"): ("假六方柱",),
    ("萤石", "幻影"): ("立方体", "八面体"),
    ("磁铁矿", "平行条纹"): ("八面体", "菱形十二面体"),
}


def features(name, form):
    return tuple(x for x in SPECS[name].features if form in LIMITS.get((name, x), (form,)))


def fake(g, k):
    return "campaign" in g and draw(g, "counterfeit", k).randrange(100) < FAKE_RATE


def suspect(g, k):
    """同一批货反复查看不会改变 Iris 的初筛结果。"""
    return draw(g, "screen", k).randrange(100) < (75 if fake(g, k) else 8)


def assay_result(g, k):
    return "货签不实" if fake(g, k) else "货签相符，品相未知"


# 每条货线可有多处采集点。矿脉环境只在本矿种已有的伴生名单内选材。
ASSOCIATIONS = {
    "萤石": {"铅锌矿脉": ("方铅矿", "闪锌矿", "黄铁矿"), "脉石带": ("重晶石", "石英", "方解石")},
    "方铅矿": {"铅锌矿脉": ("闪锌矿",), "萤石脉": ("萤石",)},
    "重晶石": {"铅锌矿脉": ("方铅矿",), "萤石脉": ("萤石",)},
    "黄铁矿": {"石英脉": ("石英",), "碳酸盐脉": ("方解石",)},
}


def variety(g, k, site=None):
    pool = POOLS[site] if site else tuple(SPECS)
    return draw(g, "mineral/type", f"{site or 'market'}/{k}").choice(pool)


def generate(g, k, s, site=None):
    """只在入库时固定完整记录。货架上的真假与入库共用同一个编号。"""
    if site is None and fake(g, k):
        s["fake"] = draw(g, "imitation", k).choice(tuple(FAKES))
        return
    tag = f"{site or 'market'}/{k}"
    def rng(stream):
        return draw(g, "mineral/" + stream, tag)

    name = variety(g, k, site)
    spec = SPECS[name]
    form = rng("form").choice(spec.forms)
    color = rng("color").choice(spec.colors)
    condition = rng("condition").choices(tuple(CONDITIONS), [18, 25, 43, 14])[0]
    choices = features(name, form)
    feature = host = ""
    if choices and (spec.inherent or rng("detail").randrange(100) < 45):
        feature = rng("feature").choice(choices)
    environment = ""
    neighbors = spec.neighbors
    if name in ASSOCIATIONS:
        environment = rng("vein").choice(tuple(ASSOCIATIONS[name]))
        neighbors = ASSOCIATIONS[name][environment]
    if neighbors and rng("matrix").randrange(100) < 35:
        host = rng("host").choice(neighbors)
        if environment:
            s["vein"] = environment
    s["mineral"] = dict(name=name, color=color, form=form, condition=condition,
                        feature=feature, host=host)


def validate(s):
    if "fake" in s:
        require(s["source"] == "market" and s["fake"] in FAKES and "mineral" not in s
                and not any(k in s for k in ("finish", "ask", "half")), "问题货记录有误。")
        return
    p = s["mineral"]
    name = p["name"]
    require(name in SPECS, "未知矿样。")
    spec = SPECS[name]
    require((s["source"] == "market" and "fieldsite" not in s)
            or (s["source"] == "shore" and s.get("fieldsite") == spec.site), "矿样路线有误。")
    if "vein" in s:
        require(p["host"] in ASSOCIATIONS.get(name, {}).get(s["vein"], ()), "共生环境不符。")
    require(p["color"] in spec.colors and p["form"] in spec.forms
            and p["condition"] in CONDITIONS and p["host"] in ("", *spec.neighbors)
            and (p["feature"] in features(name, p["form"])
                 or (p["feature"] == "" and not spec.inherent)), "矿样特征有误。")


def epithet(p):
    return match(p["name"], (p["color"], p["form"], p["feature"], p["host"]))


def label(s, faces):
    if "fake" in s:
        return "问题货 · " + s["fake"]
    if "mineral" not in s:
        return faces[s["grade"]][0]
    p = s["mineral"]
    title, _ = epithet(p)
    return p["name"] + ("「" + title + "」" if title else "") + (" · 对件" if s["grade"] == 4 else "")


def describe(s, faces):
    if "fake" in s:
        return label(s, faces), FAKES[s["fake"]][0]
    p = s["mineral"]
    _, story = epithet(p)
    facts = [p["color"], p["form"], p["condition"]]
    if p["feature"]:
        facts.append(p["feature"])
    if p["host"]:
        if "vein" in s:
            facts.append(s["vein"])
        facts.append("伴有" + p["host"])
    line = " · ".join(facts) + "。"
    if s["grade"] == 4:
        line += PAIRS[int("half" in s)]
    if p["feature"].endswith("潜质") and not story:
        line += "能否显出光带，还要看包裹体方向和弧面。"
    return label(s, faces), line + story


def price(s, base):
    if "fake" in s:
        return FAKES[s["fake"]][1]
    if "mineral" not in s:
        return base
    p = s["mineral"]
    # 词条不叠乘。普通柜台只给一次展签加价，点名收购另走委托报价。
    return base * (100 + CONDITIONS[p["condition"]] + 3 * bool(epithet(p)[0])) // 100


def revealed(g):
    for k, s in g["stones"].items():
        if "mineral" in s and s["state"] not in ("raw", "sealed_sale") and s.get("half") != "右":
            yield k, s["mineral"]


def known(g):
    return {p["name"] for _, p in revealed(g)}


def page(g, site=None):
    require(site is None or site in POOLS, "请用 minerals 或 minerals 站点代码。")
    pool = POOLS[site] if site else SPECS
    rows, titles = {}, {}
    for k, p in revealed(g):
        if p["name"] not in pool:
            continue
        rows.setdefault(p["name"], []).append(k)
        title, _ = epithet(p)
        if title:
            titles.setdefault(title, k)
    lines = [f"矿石图录 · {site or '全店'} · 已录 {len(rows)} 种",
             "只记已开真品。卖出、寄出仍留卡，对件算一件。minerals 站点代码 查该站品种。"]
    for group in dict.fromkeys(SPECS[name].group for name in pool):
        names = [name for name in pool if SPECS[name].group == group]
        items = [f"{n} ×{len(rows[n])}（{rows[n][-1]}）" for n in names if n in rows]
        if items:
            lines.append(f"【{group}】" + "、".join(items))
    if titles:
        lines.append("暗语 · 用 card 编号 重读展签")
        lines.extend(f"「{t}」· {k}" for t, k in titles.items())
    if not site:
        fakes = [f"{k} {s['fake']}" for k, s in g["stones"].items()
                 if "fake" in s and s["state"] not in ("raw", "sealed_sale")]
        if fakes:
            lines.append(f"验货簿 · 问题货 {len(fakes)} 件 · " + "、".join(fakes))
    return lines
