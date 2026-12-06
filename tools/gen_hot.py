# -*- coding: utf-8 -*-
"""生成 cn_dicts/hot.dict.yaml：抓官媒要闻 → 多源共识抽事件词 → 注音 → 滚动 30 天 → 写词典。

选词规则（“核心大事件”＝同一天多家官媒都在报的那几条）：
    1. 标题按连续汉字切段，枚举 2–8 字的子串；
    2. 同一子串要出现在 ≥2 家官媒的标题里（多源共识）才算当天事件，
       只有一家在报的多数是栏目名、单篇稿子的说法，不收；
    3. 子串必须能用 jieba 切成 1–3 段、每段都是名词性（人名/地名/机构/名词），
       首尾不能是介词或助词，否则是半句话；
    4. 被更长候选包含的短串丢掉，只留最完整的事件名；
    5. data/hot_stopwords.txt 的通用公文词、data/hot_blacklist.txt 的人工黑名单都不收；
    6. 命中家数越多、页面名次越前，权重越高；条目保留最近 30 天。

用法：
    python tools/gen_hot.py                # 抓网络，更新词典与状态
    python tools/gen_hot.py --dry-run      # 只打印统计，不写文件
    python tools/gen_hot.py --date 2026-12-05
    python tools/gen_hot.py --sources xinhua,people
"""
import argparse
import os
import re
import sys
from datetime import date, datetime, timedelta, timezone

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)

import jieba.posseg as pseg  # noqa: E402
import sources  # noqa: E402
from pinyin_util import load_overrides, to_code  # noqa: E402

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

STATE = os.path.join(ROOT, "data", "hot_state.tsv")
OVERRIDES = os.path.join(ROOT, "data", "pinyin_overrides.tsv")
OUT = os.path.join(ROOT, "cn_dicts", "hot.dict.yaml")
BLACKLIST = os.path.join(ROOT, "data", "hot_blacklist.txt")
STOPWORDS = os.path.join(ROOT, "data", "hot_stopwords.txt")

KEEP_DAYS = 30
MAX_ENTRIES = 1200
MIN_SOURCES = 2        # 至少几家官媒同时报，才算“核心大事件”
MIN_LEN = 3
MAX_LEN = 8
BASE_WEIGHT = 9_500_000
STEP_PER_SOURCE = 1_000_000
RANK_STEP = 3_000
MIN_WEIGHT = 6_000_000
CST = timezone(timedelta(hours=8))

CJK_RUN = re.compile(r"[\u4e00-\u9fff]+")
# 名词性词性：人名/地名/机构/专有名词/名词/动名词
PROPER_POS = {"nr", "ns", "nt", "nz", "nrt"}
NOUN_POS = PROPER_POS | {"ng", "n", "vn", "an", "j", "l", "i"}
# 普通名词要多这么多个源同时报才收（专名只要 MIN_SOURCES 个）
STRICT_SOURCES = 3
# 含这些字的片段基本是句子
BAD_CHARS = set("的了是吗呢吧啊哦呀我你他她它这那就都还又很把被让给怎啥")
# 首尾是这些字说明切在了半句话中间
EDGE_CHARS = set("在向对为与和及将把被从以于")
# 以这些动词开头的多半是“会见某某”“弘扬某某”这种报道动作，不是事件名
VERB_PREFIX = (
    "会见", "重温", "弘扬", "普及", "亮相", "宣传", "学习", "推动", "加强", "举行",
    "举办", "召开", "强调", "指出", "落实", "贯彻", "深化", "促进", "保障", "实现",
    "提升", "打造", "构建", "推进", "开展", "组织", "参加", "出席", "主持", "调研",
    "考察", "签署", "发布", "解读", "聚焦", "关注", "回应", "部署", "实施", "加快",
    "着力", "持续", "树立", "传承", "宣介", "阐释", "展示", "讲述", "报道", "增强",
    "掀起", "培育", "巩固", "健全", "完善", "优化", "扩大", "提高", "树立",
)
# 这些动词收尾同理
VERB_SUFFIX = ("举行", "召开", "举办", "开幕", "闭幕", "启动", "上线", "发布", "亮相")


def load_word_set(path):
    """一行一个词的文件（黑名单 / 停用词），# 开头是注释。"""
    words = set()
    try:
        with open(path, encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if line and not line.startswith("#"):
                    words.add(line.split("\t")[0])
    except FileNotFoundError:
        pass
    return words


def normalize(title):
    """标题标准化：去掉【】栏目标记、空格，以及 丨/| 这类分隔符。"""
    title = re.sub(r"【[^】]*】", "", title)
    return re.sub(r"[\s\u3000丨|·]+", " ", title.strip())


def collect(titles_by_source):
    """标题 → 候选事件词：{word: {"sources": set, "best": 名次, "proper": bool}}。

    只收 jieba 判为「名词性」的整词，不拼相邻词，避免把通稿句子切成一串半截短语。
    专名（人名/地名/机构/专有名词）门槛低；普通名词要求更多官媒同时报。
    """
    hits = {}
    for name, titles in titles_by_source.items():
        for rank, title in enumerate(titles):
            for word, flag in pseg.cut(normalize(title)):
                if flag not in NOUN_POS:
                    continue
                if not (MIN_LEN <= len(word) <= MAX_LEN):
                    continue
                if not CJK_RUN.fullmatch(word):
                    continue
                rec = hits.get(word)
                if rec is None:
                    hits[word] = {
                        "sources": {name},
                        "best": rank,
                        "proper": flag in PROPER_POS,
                    }
                else:
                    rec["sources"].add(name)
                    rec["best"] = min(rec["best"], rank)
    return hits


def acceptable(word, rec, stop, black):
    """事件名是否可用：黑名单/停用词/边界/专名门槛。"""
    if word in black or word in stop:
        return False
    if set(word) & BAD_CHARS:
        return False
    if word[0] in EDGE_CHARS or word[-1] in EDGE_CHARS:
        return False
    if word.startswith(VERB_PREFIX) or word.endswith(VERB_SUFFIX):
        return False
    toks = [(w, f) for w, f in pseg.cut(word) if w.strip()]
    if not toks or "".join(w for w, _ in toks) != word:   # 边界对不上，是半截词
        return False
    if not all(flag in NOUN_POS for _, flag in toks):
        return False
    if rec["proper"]:
        return True
    # 普通名词：只有“多家都在报 + 至少 4 字”才算大事，否则太容易凑数
    return len(word) >= 4 and len(rec["sources"]) >= STRICT_SOURCES


def weight_of(nsrc, best):
    """命中家数越多、页面名次越前，权重越高；同一事件第二天权重不变。"""
    weight = BASE_WEIGHT - (len(sources.SOURCES) - nsrc) * STEP_PER_SOURCE - best * RANK_STEP
    return max(MIN_WEIGHT, weight)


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
            "# 来源：新华网 / 人民网 / 中国新闻网 / 光明网 / 中国政府网 要闻\n"
            "# 只收 ≥%d 家官媒同一天报道的事件词；保留最近 %d 天，最多 %d 条；更新日期 %s\n"
            % (MIN_SOURCES, KEEP_DAYS, MAX_ENTRIES, today)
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
    ap.add_argument("--date", help="覆盖日期，如 2026-12-05")
    ap.add_argument("--sources", default=",".join(sources.SOURCES))
    args = ap.parse_args()

    today = args.date or datetime.now(CST).strftime("%Y-%m-%d")
    load_overrides(os.path.join(ROOT, "data", "pinyin_overrides_generated.tsv"), OVERRIDES)
    black = load_word_set(BLACKLIST)
    stop = load_word_set(STOPWORDS)

    titles_by_source = {}
    errors = {}
    for name in [s.strip() for s in args.sources.split(",") if s.strip()]:
        fn = sources.SOURCES.get(name)
        if not fn:
            errors[name] = "unknown source"
            continue
        try:
            titles = fn()
        except Exception as e:  # 单家失败不影响整体
            errors[name] = "%s: %s" % (type(e).__name__, e)
            continue
        titles_by_source[name] = titles
        print("[%s] %s 抓取 %d 条要闻" % (name, sources.LABELS.get(name, ""), len(titles)))

    if errors:
        for k, v in errors.items():
            print("[WARN] %s 失败：%s" % (k, v))
    if not titles_by_source:
        print("[ERROR] 所有官媒都抓取失败，保留旧文件")
        return 1
    if len(titles_by_source) < MIN_SOURCES:
        print("[WARN] 只有 %d 家官媒可用，不足以判断共识，今天跳过（保留旧文件）"
              % len(titles_by_source))
        return 0

    hits = collect(titles_by_source)
    consensual = {w: r for w, r in hits.items() if len(r["sources"]) >= MIN_SOURCES}
    print("[INFO] 子串 %d 个，≥%d 家共识 %d 个" % (len(hits), MIN_SOURCES, len(consensual)))

    picked = {}
    for word, rec in consensual.items():
        if acceptable(word, rec, stop, black):
            picked[word] = rec

    # 丢掉被更长候选包含的短串，只留最完整的事件名
    longest = sorted(picked, key=len, reverse=True)
    final = {}
    for word in longest:
        if any(word != other and word in other for other in final):
            continue
        final[word] = picked[word]

    if not final:
        print("[ERROR] 今天没有共识事件词，保留旧文件")
        return 1

    state = load_state(STATE)
    for word in [w for w in state if w in black]:
        del state[word]  # 拉黑过的词直接从滚动池里清掉
    for word, rec in final.items():
        code = to_code(word)
        if not code:
            continue
        srcs = rec["sources"]
        old = state.get(word)
        if old is None:
            state[word] = {
                "code": code,
                "first": today,
                "last": today,
                "best": rec["best"],
                "sources": set(srcs),
            }
        else:
            old["last"] = today
            old["best"] = min(old["best"], rec["best"])
            old["sources"] = set(srcs)  # 共识按当天算，不累加历史
            old["code"] = old["code"] or code

    # 滚动淘汰：超过 KEEP_DAYS 没再被共识到的丢掉
    cutoff = (date.fromisoformat(today) - timedelta(days=KEEP_DAYS)).isoformat()
    removed = [w for w, v in state.items() if v["last"] < cutoff]
    for w in removed:
        del state[w]

    ordered = sorted(
        state.items(),
        key=lambda kv: (weight_of(len(kv[1]["sources"]), kv[1]["best"]), kv[0]),
        reverse=True,
    )
    ordered = ordered[:MAX_ENTRIES]

    rows = []
    kept = {}
    for word, v in ordered:
        rows.append((word, v["code"], weight_of(len(v["sources"]), v["best"])))
        kept[word] = v

    dist = {}
    for v in kept.values():
        dist[len(v["sources"])] = dist.get(len(v["sources"]), 0) + 1
    print("今日达成共识 %d 个；淘汰 %d 条；写入 %d 条；家数分布 %s"
          % (len(final), len(removed), len(rows),
             " ".join("%d家×%d" % (k, dist[k]) for k in sorted(dist, reverse=True))))
    if args.dry_run:
        for text, code, weight in rows[:20]:
            print("  %s\t%s\t%d" % (text, code, weight))
        return 0

    write_dict(OUT, rows, today)
    write_state(STATE, kept)
    print("写入", OUT)
    import apply_priority
    apply_priority.run()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
