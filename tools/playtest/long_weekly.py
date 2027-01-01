"""每周等回信：默认开局每七天停一次，停着的时候只能翻阅，knock 之后接着开。"""
from __future__ import annotations

from harness import Refused, Shop

WAIT = "等回信"


def waiting(shop):
    return bool(shop.data.get("waiting"))


def run(seeds=12, weeks=10):
    out = dict(games=0, stops=[], leaked=[], stuck=[], reads_ok=0, solo_stops=0)
    for seed in range(seeds):
        shop = Shop(f"weekly/{seed}", weekly=True)
        out["games"] += 1
        stops = 0
        try:
            for _ in range(weeks * 12):
                if waiting(shop):
                    stops += 1
                    day = shop.data["day"]
                    for cmd in ("work", "advance --days 1", "batch --days 7", "next", "dispatch pine", "deed",
                                "resolve survey --choice A", "buy G1"):
                        try:
                            shop.do(cmd)
                            if shop.data["day"] != day or not waiting(shop):
                                out["leaked"].append(f"weekly/{seed} 第 {day} 天停着时 {cmd} 照样执行了")
                        except (Refused, ValueError, SystemExit):
                            pass
                    for cmd in ("journal", "book", "minerals", "cabinet", "status"):
                        shop.do(cmd)
                        out["reads_ok"] += 1
                    shop.do("knock --text 继续")
                    shop.data = shop.do("status")
                    if waiting(shop):
                        out["stuck"].append(f"weekly/{seed} 第 {day} 天 knock 之后还停着")
                        break
                    continue
                if shop.data.get("pending") == "survey":
                    shop.try_do("resolve survey --choice A")
                elif "next" in shop.actions:
                    shop.try_do("next")
                elif "dispatch pine" in shop.actions and shop.cash > 1500 and stops % 3 == 1:
                    shop.try_do("dispatch pine")
                else:
                    shop.try_do("work" if "work" in shop.actions else "advance --days 1")
                if shop.data["day"] > weeks * 7:
                    break
        except Refused as err:
            out["stuck"].append(f"weekly/{seed} {err}")
        out["stops"].append((stops, shop.data["day"]))
        shop.close()
    solo = Shop("weekly/solo")
    for _ in range(40):
        if "next" in solo.actions:
            break
        solo.try_do("work" if "work" in solo.actions else "advance --days 1")
        out["solo_stops"] += waiting(solo)
    solo.close()
    return out


if __name__ == "__main__":
    print(run())
