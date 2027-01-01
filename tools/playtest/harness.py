"""复核用的店面。只走命令行那一层，不碰游戏内部。

每个 Shop 对应一份临时明文存档。do() 的参数就是玩家会敲的那一行，
返回值是 --json 会给出的那份数据。主程序改了内部实现，只要命令没变，这里不用动。
"""
from __future__ import annotations

import json
import os
from pathlib import Path
import random
import shlex
import sys
import tempfile

# 默认测本仓库。设 CRISTAL_ROOT 可以拿同一套工具去测另一份检出（比如别人的分支）。
ROOT = Path(os.environ.get("CRISTAL_ROOT") or Path(__file__).resolve().parents[2]).resolve()
sys.path.insert(0, str(ROOT))

from cristallizing.__main__ import parser, run  # noqa: E402

os.fsync = lambda fd: None  # 复核跑的是临时存档，不需要落盘保证，省下大半时间。

CLI = parser()
READS = ("status", "board", "journal", "ledger", "card", "papyrus", "atlas", "actions", "workshop", "guide",
         "map", "book", "crew", "plans", "cabinet")


class Refused(Exception):
    """菜单上列着，执行时却被拒绝。"""


class Shop:
    def __init__(self, seed, name=None, scenario=None, weekly=False):
        self.dir = tempfile.TemporaryDirectory(prefix="cristal-")
        self.save = Path(self.dir.name) / "shop.save.json"
        self.seed = str(seed)
        self.steps = 0
        self.log = []
        extra = ["--name", name] if name else []
        if scenario:
            extra += ["--scenario", scenario]
        # 新版长线默认每周停下等回信。机器人没有门外的人，除非专门测这个，都用 --solo。
        if not scenario and not weekly and any(a.dest == "solo" for a in CLI._actions):
            extra += ["--solo"]
        self.data = self.do("new --seed " + shlex.quote(self.seed) + " --plain", *extra)
        self.first_day = [skin.split(" · ")[0] for _, skin in self.data.get("market", {}).values()]

    @classmethod
    def resume(cls, path):
        """接着一份已有的存档玩。存档会被复制到临时目录，原件不动。"""
        import shutil
        self = cls.__new__(cls)
        self.dir = tempfile.TemporaryDirectory(prefix="cristal-")
        self.save = Path(self.dir.name) / "shop.save.json"
        shutil.copy(path, self.save)
        self.seed, self.steps, self.log, self.first_day = str(path), 0, [], []
        self.data = self.do("status")
        return self

    def do(self, line, *extra):
        argv = ["--save", str(self.save), *shlex.split(line), *extra]
        data = run(CLI.parse_args(argv))
        verb = shlex.split(line)[0]
        if verb not in READS:
            self.steps += 1
            self.log.append(line + (" " + " ".join(extra) if extra else ""))
            if "phase" in data:
                self.data = data
        return data

    def try_do(self, line, *extra):
        try:
            return self.do(line, *extra)
        except ValueError as err:
            raise Refused(f"{line} → {err}") from None

    def raw(self):
        return json.loads(self.save.read_text(encoding="utf-8"))

    def ledger(self):
        return self.do("ledger")["ledger"]

    @property
    def actions(self):
        return self.data.get("actions", [])

    @property
    def cash(self):
        return self.data["cash"]

    def sailing(self):
        """今天能去的站。新版首屏不再列航线，要像玩家一样翻 map 才知道。"""
        listed = [a.split()[1] for a in self.actions if a.startswith("dispatch ")]
        if listed or not self.long or self.data["phase"] != "shop" or self.data.get("pending"):
            return listed
        import re
        out = []
        try:
            for line in self.do("map").get("map", []):
                m = re.match(r"^(.)(.) (\w+) · ", line)
                if m and m.group(2) == " ":
                    out.append(m.group(3))
        except ValueError:
            pass
        return out

    @property
    def long(self):
        return bool(self.data.get("campaign"))

    @property
    def over(self):
        return self.data["phase"] == "end" and not {"spring", "next"} & set(self.actions)

    def when(self):
        return f"{self.data['season']} {self.data['day']}"

    def close(self):
        self.dir.cleanup()


def complete(action, shop, rng):
    """菜单给的是动作骨架。需要玩家自己填的参数在这里补上。"""
    verb = action.split()[0]
    if verb == "inscribe":
        return action, ("--text", "复核时写的一句。")
    if verb == "list" and "--price" not in action:
        key = action.split()[1]
        offer = next((row.get("offer", 300) for row in shop.data.get("stock", []) if row["id"] == key), 300)
        return action + f" --price {max(1, int(offer * rng.choice((0.8, 1.0, 1.2, 1.6))))}", ()
    if verb == "cut" and "--style" not in action:
        return action + " --style " + rng.choice(("polish", "ball", "wand")), ()
    return action, ()


def rng_for(seed, label):
    return random.Random(f"{label}/{seed}")
