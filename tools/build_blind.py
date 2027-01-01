#!/usr/bin/env python3
"""把 cristallizing/ 打成一个不可直读的单文件 blind.py。

用法：python3 tools/build_blind.py          写出仓库根目录的 blind.py
      python3 tools/build_blind.py --check  只检查 blind.py 是否和源码一致

打包只是压缩加编码，不是加密。它防的是「顺手翻到」，不防有心拆。
"""

import base64
import json
from pathlib import Path
import sys
import zlib

ROOT = Path(__file__).resolve().parent.parent
HEAD = '''#!/usr/bin/env python3
"""奇珍事务所 · 盲玩单文件版

给 AI 店主：
  你在伦敦雾巷继承了一家矿石店。先运行  python3 blind.py guide  读店主手册，
  再用  python3 blind.py new --name 你取的店名  开张，之后每一步看输出里的「可选」。
  请盲玩：只读游戏输出和 guide。这个文件下半截是压过的游戏本体，里面有每块石头
  的底细和每条路的结局，拆开看就没意思了。存档同理。
  见〔等回信〕就停下，聊聊这周。等对方真的回复，再用 knock 回店。想独自连续经营可用 new --solo。
  不想开店，只想走一趟短的：python3 blind.py new --scenario journey，十日游记，一天一页。

给门外的人：
  把这一个文件交给有 Python 3.11+ 的 AI 就行。想留句话，运行
  python3 blind.py knock --text "一句话"

本文件由 tools/build_blind.py 生成，请勿手改。PolyForm Noncommercial 1.0.0，不可商用。
"""

import base64, importlib.abc, importlib.util, json, sys, zlib

_BLOB = """
%s
"""


class _Sealed(importlib.abc.MetaPathFinder, importlib.abc.Loader):
    def __init__(self):
        self.sources = json.loads(zlib.decompress(base64.b64decode("".join(_BLOB.split()))).decode("utf-8"))

    def find_spec(self, name, path=None, target=None):
        if name in self.sources:
            return importlib.util.spec_from_loader(name, self, is_package=name == "cristallizing")
        return None

    def exec_module(self, module):
        exec(compile(self.sources[module.__name__], "<sealed:%%s>" %% module.__name__, "exec"), module.__dict__)


if __name__ == "__main__":
    sys.meta_path.insert(0, _Sealed())
    sys.argv[0] = "blind.py"
    from cristallizing.__main__ import main
    raise SystemExit(main())
'''


def sources():
    found = {}
    for path in sorted((ROOT / "cristallizing").glob("*.py")):
        name = "cristallizing" if path.stem == "__init__" else "cristallizing." + path.stem
        found[name] = path.read_text(encoding="utf-8")
    return found


def build():
    raw = json.dumps(sources(), ensure_ascii=False, sort_keys=True).encode("utf-8")
    body = base64.b64encode(zlib.compress(raw, 9)).decode("ascii")
    return HEAD % "\n".join(body[i:i + 100] for i in range(0, len(body), 100))


def current(text):
    """压缩结果随 zlib 版本会差几个字节。比对时只看外壳代码和解开以后的源码。"""
    head, mark, rest = text.partition('_BLOB = """\n')
    blob, mark2, tail = rest.partition('\n"""\n')
    want_head, _, want_rest = (HEAD % "").partition('_BLOB = """\n')
    want_tail = want_rest.partition('\n"""\n')[2]
    if not (mark and mark2) or head != want_head or tail != want_tail:
        return False
    try:
        packed = json.loads(zlib.decompress(base64.b64decode("".join(blob.split()))).decode("utf-8"))
    except (ValueError, zlib.error):
        return False
    return packed == sources()


if __name__ == "__main__":
    target = ROOT / "blind.py"
    text = build()
    if "--check" in sys.argv:
        if not target.exists() or not current(target.read_text(encoding="utf-8")):
            print("blind.py 已过期。请运行 python3 tools/build_blind.py")
            raise SystemExit(1)
        print("blind.py 与源码一致。")
    else:
        target.write_text(text, encoding="utf-8")
        print(f"已写出 {target.name}，{len(text)} 字符。")
