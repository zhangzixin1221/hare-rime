# -*- coding: utf-8 -*-
"""把白霜的细胞词库（cn_dicts_cell，GPL-3.0）过滤、重赋权后并入本仓库。

白霜细胞词库原权重只有 0–4，直接并入会被主词库全面压制，所以按词内排序
重新映射到各自的区间（低于本仓库 term_* 的 300–500 万，高于 base 的常规词频）。

原始文件放在 data/cells/raw/，由 tools/fetch_cells.py 下载。
"""
import glob
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
SRC = os.path.join(ROOT, "data", "cells", "raw")

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

CJK_RE = re.compile(r"^[\u3400-\u4dbf\u4e00-\u9fff]+$")
CODE_RE = re.compile(r"^[a-z]+(?: [a-z]+)*$")
# 长度 ≥3 时出现这些字，基本是跨词边界的短语（"一个巨大的"），不是词条
STOP = set("的了是我你他她它很都就还又吧呢啊嘛哦呀")
# 白霜细胞词库 80% 的词权重是 0（自动凑数），只收人工/语料确认过的
MIN_SRC_WEIGHT = 1

# 源文件: (输出名, 标题, 最高权重, 最低权重, 最短, 最长, 额外过滤)
CATS = {
    "shulihua":         ("cell_shulihua", "数理化（白霜细胞词库）",         4_500_000, 3_000_000, 2, 8, None),
    "industry_product": ("cell_industry", "工业产品（白霜细胞词库）",       4_000_000, 2_500_000, 2, 8, None),
    "history":          ("cell_history",  "历史人物与事件（白霜细胞词库）", 3_000_000, 1_000_000, 2, 8, None),
    "geography":        ("cell_geo",      "地理专名（白霜细胞词库）",       2_000_000, 1_000_000, 2, 8, None),
    "place":            ("cell_place",    "地名与机构（白霜细胞词库）",     3_000_000, 1_000_000, 2, 8, "no_yi"),
    "animal":           ("cell_animal",   "动物（白霜细胞词库）",           2_000_000, 1_000_000, 2, 8, None),
    "idiom":            ("cell_idiom",    "成语（白霜细胞词库，经新华字典成语表校验）", 4_000_000, 2_000_000, 3, 6, "idiom_white"),
    "literature":       ("cell_lit",      "文学与诗句（白霜细胞词库）",     3_000_000, 1_000_000, 4, 8, None),
    "exthot":           ("cell_hot",      "网络热词（白霜细胞词库，已清洗）", 1_500_000, 500_000, 2, 6, "no_yi"),
}

HEAD = """# Rime dictionary
# encoding: utf-8
#
# ------- {title} -------
# 来源：白霜拼音 https://github.com/gaboolic/rime-frost 的 cn_dicts_cell/{src}（GPL-3.0）
# 由 tools/import_cells.py 过滤、重赋权生成，勿手改
---
name: {name}
version: "1"
sort: by_weight
use_preset_vocabulary: false
columns:
  - text
  - code
  - weight
...
"""


def load_common():
    """主词库已有的词，细胞词库不再重复收。不含本脚本生成的 cell_*。"""
    common = set()
    for path in glob.glob(os.path.join(ROOT, "cn_dicts", "*.dict.yaml")):
        if os.path.basename(path).startswith("cell_"):
            continue
        started = False
        with open(path, encoding="utf-8") as f:
            for line in f:
                if not started:
                    if line.strip() == "...":
                        started = True
                    continue
                if not line.strip() or line.startswith("#"):
                    continue
                parts = line.split("\t")
                if len(parts) >= 2:
                    common.add(parts[0].strip())
    return common


def read_rows(path):
    rows = []
    started = False
    with open(path, encoding="utf-8") as f:
        for line in f:
            line = line.rstrip("\n")
            if not started:
                if line.strip() == "...":
                    started = True
                continue
            if not line.strip() or line.startswith("#"):
                continue
            parts = line.split("\t")
            if len(parts) < 2:
                continue
            word = parts[0].strip()
            code = parts[1].strip()
            try:
                weight = int(parts[2]) if len(parts) > 2 else 1
            except ValueError:
                weight = 1
            rows.append((word, code, weight))
    return rows


def good(word, code, lo, hi, extra):
    if not CJK_RE.match(word):
        return False
    if not (lo <= len(word) <= hi):
        return False
    if "〇" in word or "○" in word:
        return False
    if len(word) >= 3 and (set(word) & STOP):
        return False
    if extra == "no_yi" and word.startswith("一"):
        return False
    if not CODE_RE.match(code):
        return False
    if len(code.split()) != len(word):
        return False
    return True


def main():
    if not os.path.isdir(SRC):
        raise SystemExit("缺少 data/cells/raw/")
    common = load_common()
    print("主词库索引 %d 条" % len(common))

    white = None
    wp = os.path.join(ROOT, "data", "cells", "idiom_whitelist.txt")
    if os.path.exists(wp):
        with open(wp, encoding="utf-8") as f:
            white = {l.strip() for l in f if l.strip() and not l.startswith("#")}
        print("成语白名单 %d 条" % len(white))

    block = set()
    bp = os.path.join(ROOT, "data", "cells", "blocklist.txt")
    if os.path.exists(bp):
        with open(bp, encoding="utf-8") as f:
            block = {l.strip() for l in f if l.strip() and not l.startswith("#")}
        print("人工排除 %d 条" % len(block))

    seen = set()
    total = 0
    for src, (name, title, max_w, min_w, lo, hi, extra) in CATS.items():
        path = os.path.join(SRC, src + ".dict.yaml")
        if not os.path.exists(path):
            print("缺少 %s，跳过" % path)
            continue
        rows = read_rows(path)
        picked = []
        for word, code, weight in rows:
            if word in seen or word in common:
                continue
            if word in block:
                continue
            if weight < MIN_SRC_WEIGHT and len(word) < 4:
                continue  # 短词必须有依据；4 字以上长术语同码竞争小，放行
            if extra == "idiom_white" and (not white or word not in white):
                continue
            if not good(word, code, lo, hi, extra):
                continue
            seen.add(word)
            picked.append((word, code, weight))
        picked.sort(key=lambda r: -r[2])
        n = len(picked)
        step = max(1, (max_w - min_w) // max(n, 1) + 1)
        out = os.path.join(ROOT, "cn_dicts", name + ".dict.yaml")
        with open(out, "w", encoding="utf-8", newline="\n") as f:
            f.write(HEAD.format(title=title, src=src, name=name))
            for i, (word, code, _) in enumerate(picked):
                f.write("%s\t%s\t%d\n" % (word, code, max(min_w, max_w - i * step)))
        print("%-24s %7d 条（源 %d，过滤后）" % (name, n, len(rows)))
        total += n
    print("合计 %d 条" % total)
    import apply_priority
    apply_priority.run()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
