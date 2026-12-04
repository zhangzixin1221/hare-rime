# -*- coding: utf-8 -*-
"""把万象的中英混输词（data/wanxiang/mixed.dict.yaml）转成小鹤双拼码，并入 cn_en。

转换用 tools/flypy_map.py 的规则表；该表已用 rime-ice 自带的
cn_en.txt（全拼）/ cn_en_flypy.txt（小鹤）平行语料回验过，可以放心用。
每次运行会先删掉上次追加的段落，再重新生成，保证幂等。
"""
import os
import re
import sys
import unicodedata

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)

import flypy_map  # noqa: E402

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

TABLE = os.path.join(ROOT, "en_dicts", "cn_en_flypy.txt")
MIXED = os.path.join(ROOT, "data", "wanxiang", "mixed.dict.yaml")
MARK = "# ---- 万象中英混输（CC BY 4.0）----"
TRUE_END = "# 此行之后不能写注释"

UMAP = str.maketrans({"ü": "v", "ǖ": "v", "ǘ": "v", "ǚ": "v", "ǜ": "v", "Ü": "v"})


def strip_tone(s):
    s = unicodedata.normalize("NFD", s.translate(UMAP))
    return "".join(c for c in s if not unicodedata.combining(c))


def read_base():
    """返回（表头+原有条目, 已有词集合）。"""
    lines, started = [], False
    with open(TABLE, encoding="utf-8") as f:
        for line in f:
            if line.startswith(MARK):
                break
            lines.append(line.rstrip("\n"))
    words = set()
    for line in lines:
        if line.startswith("#") or not line.strip():
            continue
        words.add(line.split("\t")[0])
    return lines, words


def read_mixed():
    rows, started = [], False
    with open(MIXED, encoding="utf-8") as f:
        for line in f:
            line = line.rstrip("\n")
            if not started:
                if line.strip() == "...":
                    started = True
                continue
            if not line.strip() or line.startswith("#"):
                continue
            parts = line.split("\t")
            if len(parts) >= 2:
                rows.append((parts[0].strip(), parts[1].strip()))
    return rows


def main():
    lines, have = read_base()
    out, skipped = [], []
    for text, code in read_mixed():
        m = re.match(r"^([A-Za-z]+)'(.+)$", code)
        if not m:
            skipped.append((text, code, "没有字母前缀"))
            continue
        prefix, rest = m.group(1), m.group(2)
        syls = [strip_tone(s) for s in rest.split("'") if s.strip()]
        if not syls or any(not re.match(r"^[a-z]+$", s) for s in syls):
            skipped.append((text, code, "音节非法"))
            continue
        fly = prefix + "".join(flypy_map.to_flypy(s) for s in syls)
        if not re.match(r"^[A-Za-z]+$", fly):
            skipped.append((text, code, "转换后含非字母"))
            continue
        if text in have:
            skipped.append((text, code, "已存在"))
            continue
        have.add(text)
        out.append((text, fly))
        low = fly[0].lower() + fly[1:]
        if low != fly:
            out.append((text, low))

    with open(TABLE, "w", encoding="utf-8", newline="\n") as f:
        for line in lines:
            f.write(line + "\n")
        f.write(MARK + "\n")
        for text, code in out:
            f.write("%s\t%s\n" % (text, code))
    print("新增 %d 行（%d 条词），跳过 %d 条 %s" % (len(out), len(out) // 2, len(skipped), skipped[:5]))
    for text, code in out[:6]:
        print("  %s\t%s" % (text, code))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
