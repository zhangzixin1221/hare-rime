# -*- coding: utf-8 -*-
"""把 data/terms/*.tsv 生成 cn_dicts/term_*.dict.yaml（领域词库）。

规则：
- 只收纯汉字词条，2–12 字；
- 已经被主词库高频收录（权重 ≥ 5,000,000）的词跳过，避免把常用词的排序压下去；
- 权重按文件内顺序递减，同一份清单每天生成结果完全一致（不产生无意义 diff）。
"""
import glob
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)

from pinyin_util import is_good_word, load_overrides, to_code  # noqa: E402

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

TERMS_DIR = os.path.join(ROOT, "data", "terms")
OUT_DIR = os.path.join(ROOT, "cn_dicts")
MAIN_DICTS = ["cn_dicts/8105.dict.yaml", "cn_dicts/base.dict.yaml", "cn_dicts/ext.dict.yaml"]
COMMON_WEIGHT = 5_000_000
BASE_WEIGHT = 5_000_000
STEP = 15
MIN_WEIGHT = 3_000_000


def load_common():
    """主词库里权重够高的词，不再重复加。"""
    common = {}
    for rel in MAIN_DICTS:
        path = os.path.join(ROOT, rel)
        started = False
        with open(path, encoding="utf-8") as f:
            for line in f:
                if not started:
                    if line.strip() == "...":
                        started = True
                    continue
                if not line.strip() or line.startswith("#"):
                    continue
                parts = line.rstrip("\n").split("\t")
                if len(parts) < 2:
                    continue
                try:
                    w = int(parts[-1])
                except ValueError:
                    continue
                word = parts[0]
                if w > common.get(word, 0):
                    common[word] = w
    return common


def main():
    load_overrides(os.path.join(ROOT, "data", "pinyin_overrides_generated.tsv"),
                   os.path.join(ROOT, "data", "pinyin_overrides.tsv"))
    common = load_common()
    print("主词库索引 %d 条" % len(common))

    seen = set()
    total = 0
    for src in sorted(glob.glob(os.path.join(TERMS_DIR, "*.tsv"))):
        name = os.path.basename(src)[: -len(".tsv")]
        rows, skipped = [], []
        with open(src, encoding="utf-8") as f:
            for line in f:
                line = line.rstrip("\n")
                if not line.strip() or line.lstrip().startswith("#"):
                    continue
                word = line.split("\t")[0].strip()
                if not word or word in seen:
                    continue
                if not is_good_word(word):
                    skipped.append((word, "非纯汉字或长度不符"))
                    continue
                if common.get(word, 0) >= COMMON_WEIGHT:
                    skipped.append((word, "主词库已高频收录"))
                    continue
                code = to_code(word)
                if not code:
                    skipped.append((word, "注音失败"))
                    continue
                seen.add(word)
                rows.append((word, code))
        rows.sort(key=lambda r: r[0])

        out = os.path.join(OUT_DIR, "term_%s.dict.yaml" % name)
        with open(out, "w", encoding="utf-8", newline="\n") as f:
            f.write("# 领域词库：%s（tools/gen_terms.py 从 data/terms/%s.tsv 生成，勿手改）\n" % (name, name))
            f.write("# 词条数：%d\n" % len(rows))
            f.write("---\n")
            f.write("name: term_%s\n" % name)
            f.write('version: "1"\n')
            f.write("sort: by_weight\n")
            f.write("use_preset_vocabulary: false\n")
            f.write("columns:\n  - text\n  - code\n  - weight\n")
            f.write("...\n")
            for idx, (word, code) in enumerate(rows):
                weight = max(MIN_WEIGHT, BASE_WEIGHT - idx * STEP)
                f.write("%s\t%s\t%d\n" % (word, code, weight))
        total += len(rows)
        print("term_%-8s %4d 条（跳过 %d）" % (name, len(rows), len(skipped)))
        if skipped:
            print("   跳过示例：", skipped[:6])

    print("合计写入 %d 条" % total)
    import apply_priority
    apply_priority.run()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
