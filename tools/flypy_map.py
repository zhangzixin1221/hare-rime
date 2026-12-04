# -*- coding: utf-8 -*-
"""小鹤双拼映射：先按规则生成，再用 rime-ice 的平行语料校验、自动修正。"""
import re

# 声母 -> 双拼键
INITIALS = {"zh": "v", "ch": "i", "sh": "u"}
CONSONANTS = set("bpmfdtnlgkhjqxrzcsyw")

# 韵母 -> 双拼键（有���母时）
FINALS = {
    "a": "a", "o": "o", "e": "e", "i": "i", "u": "u", "v": "v",
    "ai": "d", "ei": "w", "ao": "c", "ou": "z",
    "an": "j", "en": "f", "ang": "h", "eng": "g", "er": "r",
    "ia": "x", "ie": "p", "iao": "n", "iu": "q", "ian": "m", "in": "b",
    "iang": "l", "ing": "k", "iong": "s", "ong": "s",
    "ua": "x", "uo": "o", "uai": "k", "ui": "v", "uan": "r", "un": "y",
    "uang": "l", "ue": "t", "ve": "t", "van": "r", "vn": "y",
}

# 零声母（pypinyin 会给 yi/ya/wu/wo/yu 这类写法）
ZERO = {
    "a": "aa", "o": "oo", "e": "ee", "ai": "ai", "ei": "ei", "ao": "ao",
    "ou": "ou", "an": "an", "en": "en", "ang": "ah", "eng": "eg", "er": "er",
    "yi": "yi", "ya": "ya", "ye": "ye", "yao": "yn", "you": "yq", "yan": "ym",
    "yin": "yb", "yang": "yl", "ying": "yk", "yong": "ys", "yu": "yu",
    "yue": "yt", "yuan": "yr", "yun": "yy",
    "wu": "wu", "wa": "wa", "wo": "wo", "wai": "wd", "wei": "ww",
    "wan": "wj", "wen": "wf", "wang": "wh", "weng": "wg",
}


def split(syl):
    for ini in ("zh", "ch", "sh"):
        if syl.startswith(ini):
            return ini, syl[2:]
    if syl and syl[0] in CONSONANTS and len(syl) > 1:
        return syl[0], syl[1:]
    return "", syl


def to_flypy(syl):
    ini, fin = split(syl)
    if not ini:
        return ZERO.get(syl, fin)
    if fin in FINALS:
        return INITIALS.get(ini, ini) + FINALS[fin]
    return INITIALS.get(ini, ini) + fin


def build_map(syllables):
    return {s: to_flypy(s) for s in syllables}
