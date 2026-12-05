# -*- coding: utf-8 -*-
"""官媒要闻抓取：新华网时政 / 人民网 / 中新网 / 光明网 / 中国政府网。

每个函数返回 [(排名, 标题), ...]，排名就是标题在页面里出现的先后，越靠前越重要。
标题只从「带日期的文章链接」里取，这样导航栏、专题名、友情链接不会被当成新闻。
全部走公开页面 / 公开 JSON，不需要任何 key；单家失败只影响自己。
"""
import json
import re
import urllib.request

UA = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
)

# 文章链接基本都带发布日期：/20261205/、/2026-12/05/、/2026/12/05/
ARTICLE_HREF = re.compile(r"/20\d\d[-/]?\d\d[-/]?\d\d/|/20\d\d[-/]\d\d[-/]|content_\d+\.htm")
ANCHOR = re.compile(r"<a[^>]+href=[\"']([^\"']+)[\"'][^>]*>(.*?)</a>", re.S | re.I)
TAG = re.compile(r"<[^>]+>")
# 标题：纯汉字 + 中文标点；【视频】这类栏目标记先剥掉
TITLE_OK = re.compile(r"^[\u4e00-\u9fff，、：“”‘’！？…—·]+$")
MARK = re.compile(r"【[^】]*】")


def _get(url, referer=None):
    headers = {"User-Agent": UA}
    if referer:
        headers["Referer"] = referer
    last = None
    for _ in range(2):  # 官媒站点偶尔抽风，失败重试一次再放弃
        try:
            req = urllib.request.Request(url, headers=headers)
            with urllib.request.urlopen(req, timeout=25) as r:
                return r.read()
        except Exception as e:  # noqa: BLE001
            last = e
    raise last


def _decode(raw):
    m = re.search(rb'charset=["\']?([\w-]+)', raw[:4000], re.I)
    charset = m.group(1).decode("ascii", "ignore") if m else "utf-8"
    try:
        return raw.decode(charset, "replace")
    except LookupError:
        return raw.decode("utf-8", "replace")


def _clean(text):
    text = MARK.sub("", TAG.sub("", text))
    return re.sub(r"[\s\u3000]+", "", text)


def _html_titles(url):
    """首页/频道页：抓带日期的文章链接，取链接文字当标题。"""
    html = _decode(_get(url))
    out, seen = [], set()
    for href, body in ANCHOR.findall(html):
        if not ARTICLE_HREF.search(href):
            continue
        title = _clean(body)
        if not (6 <= len(title) <= 40) or not TITLE_OK.match(title):
            continue
        if title in seen:
            continue
        seen.add(title)
        out.append(title)
    return out


def _json_titles(url, referer=None):
    """中国政府网要闻列表走一个公开 JSON。"""
    data = json.loads(_decode(_get(url, referer)))
    out = []
    for item in data:
        title = _clean(item.get("TITLE") or "")
        if 6 <= len(title) <= 40:
            out.append(title)
    return out


def xinhua():
    """新华网 · 时政频道。"""
    return _html_titles("https://www.news.cn/politics/")


def people():
    """人民网 · 首页要闻。"""
    return _html_titles("http://www.people.com.cn/")


def chinanews():
    """中国新闻网 · 首页要闻。"""
    return _html_titles("https://www.chinanews.com.cn/")


def gmw():
    """光明网 · 首页要闻（光明日报社）。"""
    return _html_titles("https://www.gmw.cn/")


def gov():
    """中国政府网 · 要闻列表。"""
    return _json_titles(
        "https://www.gov.cn/yaowen/liebiao/YAOWENLIEBIAO.json",
        referer="https://www.gov.cn/yaowen/liebiao/",
    )


# 键名会写进 data/hot_state.tsv 的 sources 列，保持英文短名
SOURCES = {
    "xinhua": xinhua,
    "people": people,
    "chinanews": chinanews,
    "gmw": gmw,
    "gov": gov,
}

LABELS = {
    "xinhua": "新华网",
    "people": "人民网",
    "chinanews": "中新网",
    "gmw": "光明网",
    "gov": "中国政府网",
}
