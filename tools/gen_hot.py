# -*- coding: utf-8 -*-
"""生成 cn_dicts/hot.dict.yaml：每天抓热榜 → 清洗 → 注音 → 滚动 30 天 → 写词典。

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

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

STATE = os.path.join(ROOT, "data", "hot_state.tsv")
OVERRIDES = os.path.join(ROOT, "data", "pinyin_overrides.tsv")
OUT = os.path.join(ROOT, "cn_dicts", "hot.dict.yaml")

KEEP_DAYS = 30
MAX_ENTRIES = 2500
MAX_LEN = 6          # 热榜里超过 6 字的多是新闻标题，进词库只会污染候选
# 含这些虚词的标题基本是句子，不是词，收进词库只会让候选变脏
FUNC_CHARS = set("的了是吗呢吧啊哦呀是我你他她它这那就都还又很把被让给在有不没很怎啥")
BASE_WEIGHT = 9_500_000
RANK_STEP = 5000     # 名次越靠前权重越高；权重固定，避免每天全表重排
MIN_WEIGHT = 6_000_000
CST = timezone(timedelta(hours=8))

CJK_ONLY = re.compile(r"^[\u4e00-\u9fff]{2,%d}$" % MAX_LEN)


def clean(title):
    """标题 → 可入词库的词；不合格返回 None。"""
    t = title.strip()
    t = re.sub(r"^\d+\s*[.、)．]\s*", "", t)  # 去掉 "1. " "2、"
    t = t.strip("#＃ ")
    t = t.replace(" ", "").replace("\u3000", "")
    t = t.replace("\u200b", "")
    if not t:
        return None
    # 带括号、标点、数字、字母的新闻标题一律不要，只收干净的词/短语
    if not CJK_ONLY.match(t):
        return None
    if not is_good_word(t):
        return None
    if set(t) & FUNC_CHARS:
        return None
    return t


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
            word = clean(title)
            if not word:
                continue
            ok += 1
            rec = picked.get(word)
            if rec is None:
                picked[word] = {"rank": rank, "sources": {name}}
            else:
                rec["rank"] = min(rec["rank"], rank)
                rec["sources"].add(name)
        print("[%s] 抓取 %d 条，可用 %d 条" % (name, len(items), ok))

    if errors:
        for k, v in errors.items():
            print("[WARN] %s 失败：%s" % (k, v))
    if not picked:
        print("[ERROR] 所有热搜源都没拿到可用词条，保留旧文件")
        return 1

    state = load_state(STATE)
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
