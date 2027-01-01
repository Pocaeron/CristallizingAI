"""旅行藏品柜。采集点也包括当地港口和集市，设定为虚构交易记录。"""

from .field import draw, stamp, term

KINDS = ("香料", "贝壳", "植物标本")
# 固定编号随着存档流转。只在末尾新增，旧藏品沿用原编号。
CATALOG = (
    ("mist", ("海盐茴香", "盐粒在细长的籽沟里排成一线。"), ("雾纹宝螺", "背上的灰斑聚成一小团海雾。"), ("盐沼补血草", "压平后，纸上的紫花仍像要散开。")),
    ("cape", ("烘焙杜松子", "锡盒里留着船炉的焦香。"), ("针锚角贝", "牙白的细管微微弯着，两端都通光。"), ("滨海刺芹", "蓝灰的叶缘勾住了包纸。")),
    ("lagoon", ("帆袋肉豆蔻", "船员用一小块旧帆布裹着，袋口透出木香。"), ("霞帆扇贝", "每一道放射肋都从粉白过渡到橘红。"), ("漂流马尾藻", "气囊在压纸上印出一连串句号。")),
    ("north", ("烟熏川蒿籽", "闻起来像雪夜里推开一扇厨房的门。"), ("霜脊贻贝", "黑蓝的外壳下露出一线碎银。"), ("白桦冬芽", "芽鳞合得紧，背后夹着一片去年秋天的叶。")),
    ("pine", ("松烟葛缕子", "小摊主在罐底画了一条黑面包。"), ("琥珀色林蜗壳", "一圈极薄的壳，放到字上还能读。"), ("双针松枝", "松针总是两根一束，像装订册子的小钉。")),
    ("fjord", ("极昼莳萝", "一夜没黑，晒盘里满是清香。"), ("蓝唇玉螺", "壳口一抹蓝，像是从石滩上借来的。"), ("棉穗草", "白絮越过了标本纸的边界。")),
    ("andes", ("山火辣椒", "深红的干果中还留着灶烟。"), ("倒雨塔螺化石", "岩层里躺着一座颠倒的小塔。"), ("云林凤梨叶", "叶面一层银白鳞片，轻得几乎看不见。")),
    ("salt", ("镜湖粉红胡椒", "晒盐人的纸袋上有一枚被水洇开的红指印。"), ("盐封湖螺", "最后一圈旋纹里结着一粒方盐。"), ("盐地藜", "叶背的粉末在黑纸上印出一个浅色的影子。")),
    ("terrace", ("紫穗香叶", "揉皱的叶角散出薄荷和柑橘香。"), ("绯带山蜗壳", "红带顺着旋纹绕了四周。"), ("红藜花序", "压过的穗子像一支小小的红火把。")),
    ("shanhai", ("山道木姜子", "摊主隔着纸捻了一颗，柠檬香跑了出来。"), ("石中菊石", "石面上的螺旋被一道白脉截成两段。"), ("古道卷柏", "薄纸里蜷着一只攥紧的绿拳头。")),
    ("creek", ("流青山胡椒", "果梗边系着一根青线。"), ("溪纹河蚬", "黄绿细线一道紧挨一道，记录着水位。"), ("铁线蕨", "黑茎上挂着几把小扇子。")),
    ("bamboo", ("竹筒花椒", "竹筒的塞子也沾上了椒香。"), ("竹节烟管螺", "细壳上每隔一圈就有一道凸棱。"), ("苦竹箨", "干透的细绒只朝一个方向倒。")),
    ("egypt", ("西岸孜然", "装香料的粗麻袋上缝了一条小船。"), ("河日蚌壳", "壳内一圈暖金，随着光线挪动。"), ("纸莎草伞序", "从一点散开的细梗撑起一把纸伞。")),
    ("dune", ("沙丘芫荽籽", "籽粒在陶瓶里滚动，像一场很小的沙暴。"), ("风蚀骨螺", "旧海床的遗物，尖刺已被沙磨圆。"), ("沙地柽柳", "细枝的阴影比枝条本身还清楚。")),
    ("oasis", ("苇市小豆蔻", "商队的绿荚藏在一杯空咖啡里。"), ("珠光盘蜷", "扁圆的壳里裹着一粒泉砂。"), ("蓝睡莲花瓣", "边缘已经褪白，中心仍有一线蓝。")),
)
INDEX = {site: i * len(KINDS) for i, (site, *_) in enumerate(CATALOG)}
FACES = tuple((name, text, 0) for _, *entries in CATALOG for name, text in entries)
GRADES = (("随行小样", 215), ("完整标本", 490), ("珍藏级", 960), ("孤品级", 2250))


def demand(g):
    return draw(g, "natural-demand", term(g["day"])).choice(KINDS)


def collect(g, t, station, offset, peak, weather):
    """D 专程换样，其他路线有机会捎回。已记录物种仍能找到更好的品相。"""
    site, way = t["site"], t["route"]
    tag = f"{site}/{t['launch']}"
    if way != "D" and draw(g, "souvenir", tag).randrange(100) >= (
            {"A": 9, "B": 28, "C": 13}[way] + 6 * peak):
        return
    museum = g["campaign"].setdefault("cabinet", {})
    first = INDEX[site]
    choices = list(range(first, first + len(KINDS)))
    unseen = [i for i in choices if str(i) not in museum]
    rng = draw(g, "souvenir-kind", tag)
    # 专程换样优先补图鉴，仍有机会拿到重复品。
    if way == "D" and unseen and rng.randrange(100) < 75:
        i = rng.choice(unseen)
    else:
        weights = [2, 2, 2]
        weights[(term(t["launch"]) + first // 3) % 3] += 3
        i = rng.choices(choices, weights)[0]
    kind = KINDS[i % 3]
    bonus = 5 * peak + 4 * (way == "D") + weather // 3
    quality = draw(g, "souvenir-quality", tag).choices(range(4), [40-bonus, 39, 18+bonus, 3])[0]
    label, base = GRADES[quality]
    amount = base * draw(g, "souvenir-price", tag).randint(90, 110) // 100
    k = "R" + str(g["day"])
    g["stones"][k] = dict(source="cabinet", grade=offset+i, state="open", checked=False,
                          skin=f"{kind} · {label}", appraisal=amount, souvenir=i,
                          origin=station.name, quality=quality)
    fresh = str(i) not in museum
    rec = museum.setdefault(str(i), dict(first=stamp(g["day"], g), best=quality, count=0))
    rec.update(count=rec["count"]+1, best=max(quality, rec["best"]))
    name, detail, _ = FACES[i]
    g["notes"].append(f"{'首次入册' if fresh else '再次带回'} · {k} {kind}「{name}」· {label}。{detail}")
    if fresh:
        g["journal"].append(f"{rec['first']} · {station.name} · {kind}「{name}」")


def progress(g, site):
    first = INDEX[site]
    known = g["campaign"].get("cabinet", {})
    return sum(str(first + j) in known for j in range(len(KINDS)))


def page(g):
    museum = g["campaign"].get("cabinet", {})
    lines = [f"百物柜 · {len(museum)}/{len(FACES)} 种 · 本季客人偏爱{demand(g)}，现卖加价三成。",
             "远行时回电 D 专程换样。R 编号可直接 keep、sell 或挂牌。售出和寄出仍保留记录。"]
    origins, held = {}, {}
    for k, s in g["stones"].items():
        if "souvenir" in s:
            i = s["souvenir"]
            origins[i] = s["origin"]
            if s["state"] in ("kept", "open"):
                held.setdefault(i, []).append(k)
    for j, kind in enumerate(KINDS):
        ids = sorted(int(i) for i in museum if int(i) % 3 == j)
        lines.append(f"【{kind}】{len(ids)}/{len(CATALOG)}")
        for i in ids:
            rec = museum[str(i)]
            lines.append(f"{origins[i]} · {FACES[i][0]} · {rec['first']} 首见 · 共 {rec['count']} 件 · "
                         f"最佳 {GRADES[rec['best']][0]} · 在店 {', '.join(held.get(i, [])) or '无'}")
    return lines
