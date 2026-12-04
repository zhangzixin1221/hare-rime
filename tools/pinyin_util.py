# -*- coding: utf-8 -*-
"""注音工具：把词转成 Rime 词典要的全拼码，并做格式校验。"""
import re

from pypinyin import Style, lazy_pinyin

CODE_RE = re.compile(r"^[a-z]+(?: [a-z]+)*$")
CJK_RE = re.compile(r"^[\u3400-\u4dbf\u4e00-\u9fff]+$")

# 少数梗/人名读音与 pypinyin 默认不同，放 data/pinyin_overrides.tsv 覆盖
OVERRIDES = {}


def load_overrides(*paths):
    """按传入顺序加载，后面的覆盖前面的（手写表应放最后）。"""
    for path in paths:
        try:
            with open(path, encoding="utf-8") as f:
                for line in f:
                    line = line.strip()
                    if not line or line.startswith("#"):
                        continue
                    parts = line.split("\t")
                    if len(parts) >= 2 and parts[1].strip():
                        OVERRIDES[parts[0]] = parts[1].strip()
        except FileNotFoundError:
            pass
    return OVERRIDES


def to_code(word):
    """返回全拼码（音节用空格分隔）；无法可靠注音时返回 None。"""
    if word in OVERRIDES:
        code = OVERRIDES[word]
        return code if CODE_RE.match(code) else None
    if not CJK_RE.match(word):
        return None
    syls = lazy_pinyin(word, style=Style.NORMAL, errors=lambda ch: "")
    if not syls or any(not s for s in syls):
        return None
    code = " ".join(syls)
    if not CODE_RE.match(code):
        return None
    return code


def is_good_word(word, min_len=2, max_len=12):
    """只保留纯汉字、长度合理的词条。"""
    if not (min_len <= len(word) <= max_len):
        return False
    return bool(CJK_RE.match(word))
