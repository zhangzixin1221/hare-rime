# -*- coding: utf-8 -*-
"""从 amzxyz/rime-wanxiang 拉取需要的原始词库（走 GitHub API 的 raw 媒体类型）。"""
import os
import sys
import time
import urllib.request

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

REPO = "amzxyz/rime-wanxiang"
REF = "wanxiang"
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "data", "wanxiang")

FILES = [
    "dicts/duoyin.dict.yaml",
    "dicts/cuoyin.dict.yaml",
    "dicts/diming.dict.yaml",
    "dicts/mingren.dict.yaml",
    "dicts/yiren.dict.yaml",
    "dicts/mixed.dict.yaml",
    "dicts/jichu.dict.yaml",
]


def fetch(rel, dest):
    url = "https://api.github.com/repos/%s/contents/%s?ref=%s" % (REPO, rel, REF)
    for attempt in range(5):
        try:
            req = urllib.request.Request(url, headers={
                "User-Agent": "rime-dict-import",
                "Accept": "application/vnd.github.raw",
            })
            with urllib.request.urlopen(req, timeout=600) as r:
                data = r.read()
            if len(data) < 200:
                raise IOError("too small %d" % len(data))
            with open(dest, "wb") as f:
                f.write(data)
            return len(data)
        except Exception as e:
            print("  retry %d %s: %s" % (attempt + 1, rel, e), flush=True)
            time.sleep(3 + attempt * 5)
    raise SystemExit("FAILED " + rel)


os.makedirs(OUT, exist_ok=True)
for rel in FILES:
    dest = os.path.join(OUT, os.path.basename(rel))
    if os.path.exists(dest) and os.path.getsize(dest) > 200:
        print("skip %s" % rel, flush=True)
        continue
    t0 = time.time()
    n = fetch(rel, dest)
    print("%9d B  %5.1fs  %s" % (n, time.time() - t0, rel), flush=True)
print("DONE")
