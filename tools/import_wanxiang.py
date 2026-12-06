# -*- coding: utf-8 -*-
"""把万象（amzxyz/rime-wanxiang，CC BY 4.0）的数据转成本仓库可用的格式。

产出：
  data/pinyin_overrides_generated.tsv     多音字/错音校正（去声调后作 pypinyin 覆盖表）
  cn_dicts/term_place_wanxiang.dict.yaml  地名（占体积大头，单独一份）
  cn_dicts/term_name_wanxiang.dict.yaml   名人 + 艺人
  cn_dicts/wordfreq_wanxiang.dict.yaml    2–4 字高频词，用于校准 base 的词频排序

原始文件放在 data/wanxiang/，由 tools/fetch_wanxiang.py 下载。
"""
import os
import re
import sys
import unicodedata

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

SRC = os.path.join(ROOT, "data", "wanxiang")
OUT_OVERRIDE = os.path.join(ROOT, "data", "pinyin_overrides_generated.tsv")
CJK_RE = re.compile(r"^[\u3400-\u4dbf\u4e00-\u9fff]+$")
CODE_RE = re.compile(r"^[a-z]+(?: [a-z]+)*$")

UMAP = str.maketrans({"ü": "v", "ǖ": "v", "ǘ": "v", "ǚ": "v", "ǜ": "v", "Ü": "v"})


def strip_tone(s):
    s = unicodedata.normalize("NFD", s.translate(UMAP))
    return "".join(c for c in s if not unicodedata.combining(c))


def read_dict(path):
    """返回 [(词, 带调码, 权重)]，跳过头部与注释。"""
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
            word, code = parts[0].strip(), parts[1].strip()
            try:
                weight = int(parts[2]) if len(parts) > 2 else 1
            except ValueError:
                weight = 1
            rows.append((word, code, weight))
    return rows


def load_common():
    """主词库已有的词，万象不再重复收，省体积。"""
    common = set()
    for rel in ("cn_dicts/8105.dict.yaml", "cn_dicts/base.dict.yaml", "cn_dicts/ext.dict.yaml"):
        path = os.path.join(ROOT, rel)
        started = False
        with open(path, encoding="utf-8") as f:
            for line in f:
                if not started:
                    if line.strip() == "...":
                        started = True
                    continue
                if line.strip() and not line.startswith("#"):
                    common.add(line.split("\t")[0])
    return common


def load_syllables():
    """从现有词库收集合法音节，防止万象的儿化音等怪码把词典写坏。"""
    syls = set()
    for rel in ("cn_dicts/8105.dict.yaml", "cn_dicts/base.dict.yaml", "cn_dicts/ext.dict.yaml"):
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
                code = parts[1].strip()
                if code:
                    syls.update(code.split())
    syls.update({"m", "n", "ng", "hm", "hng", "er", "o", "yo", "lo", "ei"})
    return syls


def normalize(rows, min_w=2_000_000, max_w=8_000_000, keep=None, max_len=30, syllables=None):
    """去重、去声调、校验音节，再按原始权重从高到低给权重。"""
    rows = sorted(rows, key=lambda r: -r[2])
    seen, out = set(), []
    for word, code, weight in rows:
        if word in seen:
            continue
        if not CJK_RE.match(word) or len(word) > max_len:
            continue
        if keep and not keep(word, weight):
            continue
        code = " ".join(strip_tone(code).split())
        if not CODE_RE.match(code):
            continue
        if syllables and any(s not in syllables for s in code.split()):
            continue
        if len(code.split()) != len(word):
            continue  # 字音对不上就不要，宁可少
        seen.add(word)
        out.append((word, code))
    n = len(out)
    step = max(1, (max_w - min_w) // max(n, 1) + 1)
    return [(w, c, max(min_w, max_w - i * step)) for i, (w, c) in enumerate(out)]


def write_dict(rel, name, rows, note):
    path = os.path.join(ROOT, rel)
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write("# %s\n" % note)
        f.write("# 来源：amzxyz/rime-wanxiang（CC BY 4.0），由 tools/import_wanxiang.py 转换，勿手改\n")
        f.write("# 词条数：%d\n" % len(rows))
        f.write("---\n")
        f.write("name: %s\n" % name)
        f.write('version: "1"\n')
        f.write("sort: by_weight\n")
        f.write("use_preset_vocabulary: false\n")
        f.write("columns:\n  - text\n  - code\n  - weight\n")
        f.write("...\n")
        for w, c, wt in rows:
            f.write("%s\t%s\t%d\n" % (w, c, wt))
    print("%-40s %6d 条" % (rel, len(rows)))


def main():
    syls = load_syllables()
    common = load_common()

    # 1) 多音字 + 错音校正 → 覆盖表
    overrides = []
    # 只用 duoyin（正确的多音字词表）。cuoyin 是「错音对照表」，记的是错误读音，
    # 当覆盖表用会把错的当对的（例如 优惠券 juàn / 曝光 pù），所以不要。
    for fn in ("duoyin.dict.yaml",):
        p = os.path.join(SRC, fn)
        if not os.path.exists(p):
            print("缺少", fn, "跳过")
            continue
        for word, code, _ in read_dict(p):
            code = " ".join(strip_tone(code).split())
            if CJK_RE.match(word) and CODE_RE.match(code) and len(code.split()) == len(word):
                overrides.append((word, code))
    seen = set()
    with open(OUT_OVERRIDE, "w", encoding="utf-8", newline="\n") as f:
        f.write("# 由 tools/import_wanxiang.py 从万象 duoyin/cuoyin 生成（CC BY 4.0），勿手改\n")
        f.write("# 格式：词<TAB>无调全拼\n")
        for word, code in overrides:
            if word in seen:
                continue
            seen.add(word)
            f.write("%s\t%s\n" % (word, code))
    print("%-40s %6d 条" % ("data/pinyin_overrides_generated.tsv", len(seen)))

    # 2) 地名
    p = os.path.join(SRC, "diming.dict.yaml")
    if os.path.exists(p):
        # 砍到县级：权重 ≥200，或名字本身带行政后缀（市/县/区/旗/州/盟/省），
        # 后者兜住那些权重低但确实是县级的地名；乡镇/村/街道一律不要。
        SUFFIX = ("市", "县", "区", "旗", "州", "盟", "省")
        rows = normalize(read_dict(p),
                         keep=lambda w, wt: (len(w) >= 2 and w not in common
                                             and (wt >= 200 or w.endswith(SUFFIX))),
                         syllables=syls, max_w=4_000_000, min_w=1_000_000)
        write_dict("cn_dicts/term_place_wanxiang.dict.yaml", "term_place_wanxiang", rows, "地名（万象 diming）")
    else:
        print("缺少 diming，跳过地名")

    # 3) 名人 + 艺人
    rows = []
    for fn in ("mingren.dict.yaml", "yiren.dict.yaml"):
        p = os.path.join(SRC, fn)
        if os.path.exists(p):
            rows.extend(read_dict(p))
    if rows:
        write_dict("cn_dicts/term_name_wanxiang.dict.yaml", "term_name_wanxiang",
                   normalize([r for r in rows if r[0] not in common],
                             syllables=syls, max_w=4_500_000, min_w=1_500_000),
                   "名人、艺人（万象 mingren + yiren）")
    else:
        print("缺少 mingren/yiren，跳过人名")

    # 4) 2–4 字高频词，用于校准排序（取权重最高的 5 万条）
    p = os.path.join(SRC, "jichu.dict.yaml")
    if os.path.exists(p):
        raw = read_dict(p)
        raw.sort(key=lambda r: -r[2])
        # 只校准 3–4 字：2 字是核心高频词，重排风险大于收益，交给 base 自己
        # 只校准实词：含虚词的 3–4 字组合（"自己的""如果你"）留给组句，不抢候选
        FUNC = set("的了是我你他她它很都就还又吧呢啊嘛哦呀之其")
        picked = [(w, c, wt) for w, c, wt in raw
                  if 3 <= len(w) <= 4 and not (set(w) & FUNC) and w not in common][:50_000]
        print("jichu：3–4 字实词候选 %d 条，取前 5 万" % len(
            [1 for w, c, wt in raw if 3 <= len(w) <= 4 and not (set(w) & FUNC)]))

        write_dict("cn_dicts/wordfreq_wanxiang.dict.yaml", "wordfreq_wanxiang",
                   normalize(picked, syllables=syls, max_w=1_500_000, min_w=600_000),
                   "3–4 字补充词（只收主库没有的，不改已有排序）")
    else:
        print("缺少 jichu，跳过词频校准")
    import apply_priority
    apply_priority.run()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
