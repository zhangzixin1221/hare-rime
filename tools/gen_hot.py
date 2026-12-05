# -*- coding: utf-8 -*-
"""生成 cn_dicts/hot.dict.yaml：每天抓热榜 → 抽词 → 注音 → 滚动 30 天 → 写词典。

抽词规则（热榜标题大多是新闻句子，不能整条收）：
    1. 按连续汉字切段，段长 2–8 字；
    2. 丢掉含代词/虚词的段（"的了吗呢"、"我你他" 等，基本是句子）；
    3. 丢掉紧跟数字的量词残段（"3万元生活费" 会切出 "万生活费"）；
    4. 丢掉带谓语词性的段（jieba 词性含动词/代词/副词/连词等）；
    5. 丢掉现有词库里已经有的词——热词库只负责"新词"，不重复已有词条。

用法：
    python tools/gen_hot.py                # 抓网络，更新词典与状态
    python tools/gen_hot.py --dry-run      # 只打印统计，不写文件
    python tools/gen_hot.py --date 2026-12-03
"""
import argparse
import os
import re
import sys
from datetime import date, datetime, timedelta, timezone

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)

import sources  # noqa: E402
from pinyin_util import is_good_word, load_overrides, to_code  # noqa: E402

import jieba.posseg as pseg  # noqa: E402

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

STATE = os.path.join(ROOT, "data", "hot_state.tsv")
OVERRIDES = os.path.join(ROOT, "data", "pinyin_overrides.tsv")
OUT = os.path.join(ROOT, "cn_dicts", "hot.dict.yaml")
BLACKLIST = os.path.join(ROOT, "data", "hot_blacklist.txt")

KEEP_DAYS = 30
MAX_ENTRIES = 2500
MIN_LEN = 2
MAX_LEN = 8          # 热榜里超过 8 字的基本是新闻标题，收进来只会污染候选
BASE_WEIGHT = 9_500_000
RANK_STEP = 5000     # 名次越靠前权重越高；权重固定，避免每天全表重排
MIN_WEIGHT = 6_000_000
CST = timezone(timedelta(hours=8))

CJK_RUN = re.compile(r"[\u4e00-\u9fff]+")        # 标题里连续的一段汉字
LEAD_INDEX = re.compile(r"^\d+\s*[.、)．]\s*")   # "1. " "2、" 这类序号
# 片段里出现这些字，基本是句子或从句，不是可输入的词
BAD_CHARS = set("的了是吗呢吧啊哦呀我你他她它这那就都还又很把被让给怎啥")
# 紧跟在数字后面的量词残段（"3万元生活费" 会切出 "万生活费"）
MEASURE_HEAD = set("万亿元岁条个名位年月日天周分秒次届号点折成只张件批")
# jieba 词性：出现这些说明这段带谓语/指代，是句子片段
SENTENCE_POS = {"v", "vd", "r", "u", "d", "p", "c", "y", "e", "o"}
MAX_TOKENS = 2       # 一个词最多由两个词素拼成，再多就是标题残段


def load_known_words(dict_dir):
    """收集现有词库里的词：热词库只收这里没有的新词，避免用旧词抢占权重。"""
    known = set()
    try:
        names = sorted(os.listdir(dict_dir))
    except FileNotFoundError:
        return known
    for name in names:
        if not name.endswith(".dict.yaml") or name.startswith(("hot", "meme")):
            continue
        in_body = False
        with open(os.path.join(dict_dir, name), encoding="utf-8") as f:
            for line in f:
                if not in_body:
                    if line.strip() == "...":
                        in_body = True
                    continue
                word = line.split("\t", 1)[0].strip()
                if word:
                    known.add(word)
    return known


def load_blacklist():
    """手写黑名单：抓歪了的词写进 data/hot_blacklist.txt，以后不再收。"""
    words = set()
    try:
        with open(BLACKLIST, encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if line and not line.startswith("#"):
                    words.add(line.split("\t")[0])
    except FileNotFoundError:
        pass
    return words


def clean(title):
    """标题 → 可入词库的候选词列表；整句标题可能切出多个片段。"""
    t = LEAD_INDEX.sub("", title.strip())
    t = t.strip("#＃ ").replace("\u200b", "")
    words = []
    for m in CJK_RUN.finditer(t):
        seg = m.group()
        if not (MIN_LEN <= len(seg) <= MAX_LEN):
            continue
        if m.start() and t[m.start() - 1].isdigit() and seg[0] in MEASURE_HEAD:
            continue
        if set(seg) & BAD_CHARS:
            continue
        if not is_good_word(seg, MIN_LEN, MAX_LEN):
            continue
        toks = [(w, f) for w, f in pseg.cut(seg) if w.strip()]
        if len(toks) > MAX_TOKENS:          # 3 个以上词拼在一起，是标题残段不是词
            continue
        if {flag for _, flag in toks} & SENTENCE_POS:
            continue
        words.append(seg)
    return words


def load_state(path):
    rows = {}
    if not os.path.exists(path):
        return rows
    with open(path, encoding="utf-8") as f:
        for line in f:
            parts = line.rstrip("\n").split("\t")
            if len(parts) < 6:
                continue
            word, code, first, last, best, srcs = parts[:6]
            rows[word] = {
                "code": code,
                "first": first,
                "last": last,
                "best": int(best),
                "sources": set(s for s in srcs.split(",") if s),
            }
    return rows


def write_state(path, state):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        for word in sorted(state):
            v = state[word]
            f.write(
                "\t".join(
                    [
                        word,
                        v["code"],
                        v["first"],
                        v["last"],
                        str(v["best"]),
                        ",".join(sorted(v["sources"])),
                    ]
                )
                + "\n"
            )


def write_dict(path, rows, today):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(
            "# 每日热词（GitHub Actions 自动生成，勿手改）\n"
            "# 来源：微博热搜 / 百度热搜 / 今日头条 / 抖音热榜 / B站热搜\n"
            "# 保留最近 %d 天，最多 %d 条；更新日期 %s\n" % (KEEP_DAYS, MAX_ENTRIES, today)
        )
        f.write("---\n")
        f.write("name: hot\n")
        f.write('version: "%s"\n' % today)
        f.write("sort: by_weight\n")
        f.write("use_preset_vocabulary: false\n")
        f.write("columns:\n  - text\n  - code\n  - weight\n")
        f.write("...\n")
        for text, code, weight in rows:
            f.write("%s\t%s\t%d\n" % (text, code, weight))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--date", help="覆盖日期，如 2026-12-03")
    ap.add_argument("--sources", default=",".join(sources.SOURCES))
    args = ap.parse_args()

    today = args.date or datetime.now(CST).strftime("%Y-%m-%d")
    load_overrides(os.path.join(ROOT, "data", "pinyin_overrides_generated.tsv"), OVERRIDES)
    known = load_known_words(os.path.join(ROOT, "cn_dicts"))
    black = load_blacklist()
    print("[INFO] 现有词库 %d 条，黑名单 %d 条；热词只收不在其中的新词"
          % (len(known), len(black)))

    picked = {}
    errors = {}
    for name in [s.strip() for s in args.sources.split(",") if s.strip()]:
        fn = sources.SOURCES.get(name)
        if not fn:
            errors[name] = "unknown source"
            continue
        try:
            items = fn()
        except Exception as e:  # 单源失败不影响整体
            errors[name] = "%s: %s" % (type(e).__name__, e)
            continue
        ok = 0
        for rank, title in items:
            for word in clean(title):
                if word in known or word in black:
                    continue
                ok += 1
                rec = picked.get(word)
                if rec is None:
                    picked[word] = {"rank": rank, "sources": {name}}
                else:
                    rec["rank"] = min(rec["rank"], rank)
                    rec["sources"].add(name)
        print("[%s] 抓取 %d 条，新增 %d 词" % (name, len(items), ok))

    if errors:
        for k, v in errors.items():
            print("[WARN] %s 失败：%s" % (k, v))
    if not picked:
        print("[ERROR] 所有热搜源都没拿到可用词条，保留旧文件")
        return 1

    state = load_state(STATE)
    for word in [w for w in state if w in black]:
        del state[word]  # 拉黑过的词直接从滚动池里清掉
    for word, rec in picked.items():
        code = to_code(word)
        if not code:
            continue
        old = state.get(word)
        if old is None:
            state[word] = {
                "code": code,
                "first": today,
                "last": today,
                "best": rec["rank"],
                "sources": set(rec["sources"]),
            }
        else:
            old["last"] = today
            old["best"] = min(old["best"], rec["rank"])
            old["sources"] |= rec["sources"]
            old["code"] = old["code"] or code

    # 滚动淘汰：超过 KEEP_DAYS 没再上榜的丢掉
    cutoff = (date.fromisoformat(today) - timedelta(days=KEEP_DAYS)).isoformat()
    removed = [w for w, v in state.items() if v["last"] < cutoff]
    for w in removed:
        del state[w]

    # 权重只跟“最好名次”有关，同一个词的权重每天不变 → 不产生无意义的每日 diff
    ordered = sorted(
        state.items(),
        key=lambda kv: (max(MIN_WEIGHT, BASE_WEIGHT - kv[1]["best"] * RANK_STEP), kv[0]),
        reverse=True,
    )
    ordered = ordered[:MAX_ENTRIES]
    kept = {}
    rows = []
    for word, v in ordered:
        weight = max(MIN_WEIGHT, BASE_WEIGHT - v["best"] * RANK_STEP)
        rows.append((word, v["code"], weight))
        kept[word] = v

    print("今日新增/命中 %d 条；淘汰 %d 条；写入 %d 条" % (len(picked), len(removed), len(rows)))
    if args.dry_run:
        for text, code, weight in rows[:10]:
            print("  %s\t%s\t%d" % (text, code, weight))
        return 0

    write_dict(OUT, rows, today)
    write_state(STATE, kept)
    print("写入", OUT)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
