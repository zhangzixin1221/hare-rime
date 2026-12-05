# -*- coding: utf-8 -*-
"""从 gaboolic/rime-frost 拉取白霜的细胞词库原始文件（cn_dicts_cell）。"""
import os
import sys
import time
import urllib.request

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

REPO = "gaboolic/rime-frost"
REF = "master"
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "data", "cells", "raw")

# 只取 import_cells.py 用到的这几类
CELLS = [
    "shulihua", "industry_product", "history", "geography", "place",
    "animal", "idiom", "literature", "exthot",
]


def fetch(rel, dest):
    url = "https://api.github.com/repos/%s/contents/%s?ref=%s" % (REPO, rel, REF)
    for attempt in range(5):
        try:
            req = urllib.request.Request(url, headers={
                "User-Agent": "hare-rime-import",
                "Accept": "application/vnd.github.raw",
            })
            with urllib.request.urlopen(req, timeout=600) as r:
                data = r.read()
            if len(data) < 100:
                raise IOError("too small %d" % len(data))
            with open(dest, "wb") as f:
                f.write(data)
            return len(data)
        except Exception as e:
            print("  retry %d %s: %s" % (attempt + 1, rel, e), flush=True)
            time.sleep(3 + attempt * 5)
    raise SystemExit("FAILED " + rel)


os.makedirs(OUT, exist_ok=True)
for name in CELLS:
    rel = "cn_dicts_cell/%s.dict.yaml" % name
    dest = os.path.join(OUT, "%s.dict.yaml" % name)
    if os.path.exists(dest) and os.path.getsize(dest) > 100:
        print("skip %s" % rel, flush=True)
        continue
    t0 = time.time()
    n = fetch(rel, dest)
    print("%9d B  %5.1fs  %s" % (n, time.time() - t0, rel), flush=True)
print("DONE")
