"""枚举全部基础组合，再拿一万家店的首批三件货复核市场抽样。"""
from collections import Counter
from itertools import product
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from cristallizing import minerals as m, shop


def combinations():
    titles = set()
    count = 0
    for name, spec in m.SPECS.items():
        for form in spec.forms:
            choices = m.features(name, form) + (() if spec.inherent else ("",))
            for color, feature, host in product(spec.colors, choices, ("", *spec.neighbors)):
                p = dict(name=name, form=form, color=color, feature=feature, host=host, condition="完整")
                m.validate(dict(mineral=p, source="market"))
                title, _ = m.epithet(p)
                if title:
                    titles.add(title)
                count += 1
    return count, titles


def audit(n=10000):
    table, kinds = Counter(), Counter()
    for seed in range(n):
        g = shop.new_game(str(seed), "long")
        for k, s in shop.market(g).items():
            warn = m.suspect(g, k)
            m.generate(g, k, s)
            table["问题货" if "fake" in s else "真品", "存疑" if warn else "未报"] += 1
            if "fake" in s:
                kinds[s["fake"]] += 1
    return table, kinds


if __name__ == "__main__":
    count, titles = combinations()
    print("常规条目", len(m.SPECS), "基础组合", count, "含品相", count * len(m.CONDITIONS), "暗语", len(titles))
    table, kinds = audit()
    for kind in ("真品", "问题货"):
        print(kind, "总数", sum(table[kind, flag] for flag in ("存疑", "未报")),
              "存疑", table[kind, "存疑"], "未报", table[kind, "未报"])
    print(dict(kinds))
