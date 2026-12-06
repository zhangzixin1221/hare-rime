# -*- coding: utf-8 -*-
"""把 data/memes.tsv（网络梗/流行语清单）生成 cn_dicts/meme.dict.yaml。

清单格式：每行 `词<TAB>分类`，以 # 开头为注释。手改清单后重跑本脚本即可。
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)

from pinyin_util import is_good_word, load_overrides, to_code  # noqa: E402

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

SRC = os.path.join(ROOT, "data", "memes.tsv")
OUT = os.path.join(ROOT, "cn_dicts", "meme.dict.yaml")
BASE_WEIGHT = 8_800_000
STEP = 30
MIN_WEIGHT = 6_000_000


def main():
    load_overrides(os.path.join(ROOT, "data", "pinyin_overrides_generated.tsv"),
                   os.path.join(ROOT, "data", "pinyin_overrides.tsv"))
    rows, skipped = [], []
    seen = set()
    with open(SRC, encoding="utf-8") as f:
        for line in f:
            line = line.rstrip("\n")
            if not line.strip() or line.lstrip().startswith("#"):
                continue
            word = line.split("\t")[0].strip()
            if word in seen:
                continue
            if not is_good_word(word):
                skipped.append(word)
                continue
            code = to_code(word)
            if not code:
                skipped.append(word)
                continue
            seen.add(word)
            rows.append((word, code))
    rows.sort(key=lambda r: r[0])

    with open(OUT, "w", encoding="utf-8", newline="\n") as f:
        f.write(
            "# 网络梗与流行语（由 tools/gen_meme.py 从 data/memes.tsv 生成，勿手改）\n"
            "# 词条数：%d\n" % len(rows)
        )
        f.write("---\n")
        f.write("name: meme\n")
        f.write('version: "1"\n')
        f.write("sort: by_weight\n")
        f.write("use_preset_vocabulary: false\n")
        f.write("columns:\n  - text\n  - code\n  - weight\n")
        f.write("...\n")
        for idx, (word, code) in enumerate(rows):
            weight = max(MIN_WEIGHT, BASE_WEIGHT - idx * STEP)
            f.write("%s\t%s\t%d\n" % (word, code, weight))

    print("写入 %s：%d 条；跳过 %d 条 %s" % (OUT, len(rows), len(skipped), skipped[:10]))
    import apply_priority
    apply_priority.run()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
