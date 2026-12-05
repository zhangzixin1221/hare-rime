# -*- coding: utf-8 -*-
"""同步上游 rime-ice 词库（只取词库文件，不碰方案与配置）。"""
import os
import sys
import time
import urllib.request

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

REPO = "iDvel/rime-ice"
REF = "main"  # 跟随上游主分支
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

FILES = [
    "cn_dicts/8105.dict.yaml",
    "cn_dicts/base.dict.yaml",
    "cn_dicts/ext.dict.yaml",
    "cn_dicts/others.dict.yaml",
    "en_dicts/en.dict.yaml",
    "en_dicts/en_ext.dict.yaml",
]


def fetch(rel, dest):
    url = "https://api.github.com/repos/%s/contents/%s?ref=%s" % (REPO, rel, REF)
    for attempt in range(5):
        try:
            req = urllib.request.Request(url, headers={
                "User-Agent": "rime-dict-sync",
                "Accept": "application/vnd.github.raw",
            })
            with urllib.request.urlopen(req, timeout=300) as r:
                data = r.read()
            if len(data) < 1000:
                raise IOError("too small %d" % len(data))
            os.makedirs(os.path.dirname(dest), exist_ok=True)
            with open(dest, "wb") as f:
                f.write(data)
            return len(data)
        except Exception as e:
            print("  retry %d %s: %s" % (attempt + 1, rel, e), flush=True)
            time.sleep(3 + attempt * 5)
    raise SystemExit("FAILED " + rel)


for rel in FILES:
    dest = os.path.join(ROOT, rel)
    n = fetch(rel, dest)
    print("%9d B  %s" % (n, rel), flush=True)
print("DONE")
