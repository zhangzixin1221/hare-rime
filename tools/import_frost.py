# -*- coding: utf-8 -*-
"""把白霜 rime-frost（GPL-3.0）的 base/ext 转成本仓库词库。

白霜的词频用 7.45 亿字语料重算，量级是 0–66 万；本仓库自建词（term/hot/meme/万象）
在 300–950 万。直接覆盖会把白霜词全部压死，所以权重统一 ×20 对齐。
白霜默认不挂 tencent，本仓库保留自己的 98 万条，不在此脚本处理。

原始文件放在 data/frost/raw/，由 tools/fetch_frost.py 下载。
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
SRC = os.path.join(ROOT, "data", "frost", "raw")

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

SCALE = 20

HEAD = """# Rime dictionary
# encoding: utf-8
#
# ------- {title} -------
# 来源：白霜拼音 https://github.com/gaboolic/rime-frost（GPL-3.0）
# 白霜用 7.45 亿字语料重算字频词频，第三方评测（rime-schema-compare 2026-11-30）
# 无模型整句正确率 75.0%、文字正确率 95.5%，同模型 82.95%/97.1%。
# 本文件权重 = 白霜原值 × {scale}，对齐本仓库的百万级权重体系；由 tools/import_frost.py 生成，勿手改。
---
name: {name}
version: "2026-12-05"
sort: by_weight
...
"""


def convert(fn, name, title):
    path = os.path.join(SRC, fn)
    out = os.path.join(ROOT, "cn_dicts", fn)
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
            weight = max(1, weight * SCALE)
            rows.append((word, code, weight))
    with open(out, "w", encoding="utf-8", newline="\n") as f:
        f.write(HEAD.format(title=title, scale=SCALE, name=name))
        for word, code, weight in rows:
            f.write("%s\t%s\t%d\n" % (word, code, weight))
    print("%-28s %7d 条  最大权重 %d" % (os.path.relpath(out, ROOT), len(rows), max(w for _, _, w in rows)))
    return len(rows)


def main():
    if not os.path.exists(os.path.join(SRC, "base.dict.yaml")):
        raise SystemExit("缺少 data/frost/raw/base.dict.yaml，先跑 tools/fetch_frost.py")
    convert("base.dict.yaml", "base", "基础词库（白霜 rime-frost）")
    if os.path.exists(os.path.join(SRC, "ext.dict.yaml")):
        convert("ext.dict.yaml", "ext", "扩展词库（白霜 rime-frost）")
    import apply_priority
    apply_priority.run()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
