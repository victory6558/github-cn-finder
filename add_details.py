#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""add_details.py —— 只往 DETAIL 里补条目（不动 REPOS）

输入 JSON：[{"n":"owner/repo","det":"🎯…\\n✨…\\n💻…\\n🛠…"}]
已存在详情的条目会被跳过，不会覆盖手写内容。
"""
from __future__ import annotations

import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(ROOT, "data.js")


def main() -> None:
    if len(sys.argv) < 2:
        raise SystemExit("用法：python add_details.py details.json [--dry-run]")
    items = json.load(open(sys.argv[1], encoding="utf-8"))
    dry = "--dry-run" in sys.argv

    src = open(DATA, encoding="utf-8").read()
    lines = src.split("\n")

    body = re.search(r"const REPOS\s*=\s*(\[.*?\n\];)", src, re.S).group(1)
    names = set(re.findall(r'\{n:"([^"]+)"', body))

    m = re.search(r"const DETAIL\s*=\s*(\{.*?\n\};)", src, re.S)
    start = src[: m.start()].count("\n")
    end = src[: m.end()].count("\n") - 1          # detail 块的结束行（}; 那行）
    existing = set(re.findall(r'"([^"]+)"\s*:', m.group(1)))

    add, skip = [], []
    for it in items:
        n = it["n"]
        if n not in names:
            print(f"  ✗ {n} 不在 REPOS 里，跳过")
            continue
        if n in existing:
            skip.append(n)
            continue
        det = it.get("det", "").strip()
        if len(det) < 40:
            print(f"  ✗ {n} 详情太短，跳过")
            continue
        add.append("  %s:%s," % (json.dumps(n, ensure_ascii=False), json.dumps(det, ensure_ascii=False)))

    print(f"待写入 {len(add)} 条 · 已有详情跳过 {len(skip)} 条")
    if dry or not add:
        return

    lines[end:end] = add
    open(DATA, "w", encoding="utf-8", newline="\n").write("\n".join(lines))
    print(f"✅ 已写入 DETAIL：+{len(add)} 条")


if __name__ == "__main__":
    main()
