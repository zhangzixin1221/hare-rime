# -*- coding: utf-8 -*-
"""仓库自检：词典格式、import_tables 指向、schema 引用是否齐全。"""
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.stdout.reconfigure(encoding="utf-8", errors="replace")

CODE_RE = re.compile(r"^[a-z]+(?: [a-z]+)*$")
LOOSE_CODE_RE = re.compile(r"^[A-Za-z]+(?: [A-Za-z]+)*$")
# 汉字（含扩展 A/B 区）+ 外文人名里的间隔号，上游 rime-ice 就是这么写的
CJK_RE = re.compile(r"^[\u3400-\u4dbf\u4e00-\u9fff\U00020000-\U0003134f·]+$")
# 只对自有词库做严格检查；上游词库按它自己的规矩来
STRICT = {"cn_dicts/hot.dict.yaml", "cn_dicts/meme.dict.yaml"}
STRICT_PREFIX = ("cn_dicts/term_", "cn_dicts/wordfreq_", "cn_dicts/cell_")

errors = []
warnings = []


def read_head(path):
    """返回 (头部行列表, 数据行列表)。"""
    head, body, in_body = [], [], False
    with open(path, encoding="utf-8") as f:
        for line in f:
            line = line.rstrip("\n")
            if not in_body:
                head.append(line)
                if line.strip() == "...":
                    in_body = True
                continue
            if line and not line.startswith("#"):
                body.append(line)
    return head, body


def check_dict(path):
    rel = os.path.relpath(path, ROOT).replace(os.sep, "/")
    strict = rel in STRICT or any(rel.startswith(x) for x in STRICT_PREFIX)
    head, body = read_head(path)
    if not any(l.startswith("---") for l in head):
        errors.append("%s: 缺少 YAML 头 ---" % path)
        return
    bad = 0
    for i, line in enumerate(body, 1):
        parts = line.split("\t")
        if len(parts) not in ((2, 3) if strict else (1, 2, 3)):
            errors.append("%s:%d 列数 %d" % (path, i, len(parts)))
            bad += 1
            continue
        text = parts[0].strip()
        if not text:
            errors.append("%s:%d 空词条" % (path, i))
            bad += 1
        elif strict and not CJK_RE.match(text):
            errors.append("%s:%d 非汉字词条 %r" % (path, i, text))
            bad += 1
        code = parts[1].strip() if len(parts) > 1 else ""
        # 上游词库允许 2 列（只给权重，由 rime 按字表注音）和带连字符/撇号的英文码，
        # 所以编码格式只对自己的词库严格校验。
        if strict and code and not CODE_RE.match(code):
            errors.append("%s:%d 编码非法 %r" % (path, i, code))
            bad += 1
        if len(parts) == 3:
            try:
                int(parts[2])
            except ValueError:
                errors.append("%s:%d 权重非整数 %r" % (path, i, parts[2]))
                bad += 1
        if bad > 20:
            errors.append("%s: 错误过多，跳过后续检查" % path)
            break
    print("%-32s %7d 条" % (os.path.relpath(path, ROOT), len(body)))


def main():
    dicts = []
    for dirpath, _, files in os.walk(ROOT):
        if ".git" in dirpath or any(
            os.sep + x in dirpath for x in ("wanxiang", "cells", "frost")
        ):
            continue  # 原始外部词库（万象/白霜细胞/白霜底库）格式不同，不参与自检
        for fn in files:
            if fn.endswith(".dict.yaml"):
                dicts.append(os.path.join(dirpath, fn))
    dicts.sort()
    names = {os.path.basename(p)[: -len(".dict.yaml")] for p in dicts}

    print("== 词典 ==")
    for p in dicts:
        check_dict(p)

    print("== import_tables ==")
    main_dict = os.path.join(ROOT, "rime_ice.dict.yaml")
    in_imports = False
    found = []
    with open(main_dict, encoding="utf-8") as f:
        for line in f:
            s = line.strip()
            if s.startswith("import_tables:"):
                in_imports = True
                continue
            if in_imports:
                if s.startswith("- ") and not s.startswith("#"):
                    found.append(s[2:].split("#")[0].strip())
                elif s and not s.startswith("#") and not s.startswith("-"):
                    in_imports = False
    for rel in found:
        path = os.path.join(ROOT, rel + ".dict.yaml")
        ok = os.path.exists(path)
        print(("  OK   " if ok else "  MISS ") + rel)
        if not ok:
            errors.append("import_tables 缺少 %s" % rel)

    print("== schema 引用 ==")
    for schema in sorted(f for f in os.listdir(ROOT) if f.endswith(".schema.yaml")):
        with open(os.path.join(ROOT, schema), encoding="utf-8") as f:
            text = f.read()
        for m in re.finditer(r"dictionary:\s*([A-Za-z0-9_]+)", text):
            name = m.group(1)
            if name and name not in names:
                errors.append("%s 引用了不存在的词典 %s" % (schema, name))
                print("  MISS %s -> %s" % (schema, name))

    print("== default.yaml schema_list ==")
    with open(os.path.join(ROOT, "default.yaml"), encoding="utf-8") as f:
        text = f.read()
    for m in re.finditer(r"schema:\s*([A-Za-z0-9_]+)", text):
        name = m.group(1)
        path = os.path.join(ROOT, name + ".schema.yaml")
        print(("  OK   " if os.path.exists(path) else "  MISS ") + name)
        if not os.path.exists(path):
            errors.append("schema_list 缺少 %s.schema.yaml" % name)

    print("== 日常词优先 ==")
    import apply_priority
    bad_priority, per_file = apply_priority.process(check=True)
    if bad_priority:
        errors.append("有 %d 条非日常词压过日常词，跑 python tools/apply_priority.py" % bad_priority)
        for k, v in sorted(per_file.items(), key=lambda kv: -kv[1])[:8]:
            print("  BAD  %-32s %5d" % (k, v))
    else:
        print("  OK   没有非日常词压过日常词")

    print("\n结果：%d 个错误，%d 个警告" % (len(errors), len(warnings)))
    for e in errors[:60]:
        print("  [ERR]", e)
    for w in warnings[:20]:
        print("  [WARN]", w)
    return 1 if errors else 0


if __name__ == "__main__":
    raise SystemExit(main())
