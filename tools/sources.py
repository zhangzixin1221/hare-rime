# -*- coding: utf-8 -*-
"""热榜抓取：微博、百度、头条、抖音、B站。

每个函数返回 [(排名, 标题), ...]；任一源失败只影响自己。
"""
import json
import urllib.request

UA_DESKTOP = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
)
UA_IPHONE = (
    "Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15 "
    "(KHTML, like Gecko) Version/17.0 Mobile/15E148 Safari/604.1"
)


def _get_json(url, headers=None, timeout=25):
    req = urllib.request.Request(url, headers=headers or {"User-Agent": UA_DESKTOP})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        raw = r.read()
    return json.loads(raw.decode("utf-8", "replace"))


def weibo():
    """微博热搜。需要 Referer，否则 403。"""
    data = _get_json(
        "https://weibo.com/ajax/side/hotSearch",
        {
            "User-Agent": UA_DESKTOP,
            "Referer": "https://weibo.com/",
            "Accept": "application/json, text/plain, */*",
        },
    )
    out = []
    for i, item in enumerate(data["data"]["realtime"]):
        if item.get("is_ad"):
            continue
        word = (item.get("word") or "").strip()
        if word:
            out.append((i, word))
    return out


def baidu():
    """百度热搜（移动端榜单，结构多一层容器）。"""
    data = _get_json("https://top.baidu.com/api/board?platform=wise&tab=realtime")
    out = []
    for card in data["data"]["cards"]:
        for group in card.get("content") or []:
            for item in group.get("content") or []:
                word = (item.get("word") or "").strip()
                if word:
                    out.append((len(out), word))
    return out


def toutiao():
    data = _get_json("https://www.toutiao.com/hot-event/hot-board/?origin=toutiao_pc")
    return [
        (i, (item.get("Title") or "").strip())
        for i, item in enumerate(data["data"])
        if (item.get("Title") or "").strip()
    ]


def douyin():
    data = _get_json(
        "https://aweme.snssdk.com/aweme/v1/hot/search/list/", {"User-Agent": UA_IPHONE}
    )
    words = (data.get("data") or {}).get("word_list") or []
    out = []
    for i, item in enumerate(words):
        word = (item.get("word") or "").strip()
        if word:
            out.append((i, word))
    return out


def bilibili():
    data = _get_json(
        "https://api.bilibili.com/x/web-interface/search/square?limit=50",
        {"User-Agent": UA_DESKTOP, "Referer": "https://www.bilibili.com/"},
    )
    items = ((data.get("data") or {}).get("trending") or {}).get("list") or []
    return [
        (i, (item.get("keyword") or item.get("show_name") or "").strip())
        for i, item in enumerate(items)
        if (item.get("keyword") or item.get("show_name") or "").strip()
    ]


SOURCES = {
    "weibo": weibo,
    "baidu": baidu,
    "toutiao": toutiao,
    "douyin": douyin,
    "bilibili": bilibili,
}
