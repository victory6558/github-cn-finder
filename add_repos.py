#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""add_repos.py —— 把新项目安全写入 data.js

要同时维护四个位置，漏一个就会出问题：
  REPOS     项目本体（卡片列表、搜索、分类都读它）
  REPO_ZH   中文名（卡片标题用）
  DETAIL    四段详情（展开时用，可留空）
  USAGE     人群标签（"我的"页按人群筛）

用法：
  python add_repos.py new_repos.json            # 真正写入
  python add_repos.py new_repos.json --dry-run  # 只校验，不写

new_repos.json 格式（数组）：
  [{"n":"owner/repo","d":"一句话中文简介","zh":"中文名","c":"分类","l":"语言",
    "u":["程序员"],"det":"🎯应用场景：…\\n✨主要功能：…\\n💻适用平台：…\\n🛠怎么用起来：…"}]
"""
from __future__ import annotations

import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(ROOT, "data.js")

NAME_RE = re.compile(r"^[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+$")


def js(s: str) -> str:
    """Python 字符串 → JS 字符串字面量（含引号）。"""
    return json.dumps(s, ensure_ascii=False)


def find_block(lines: list[str], decl: str) -> tuple[int, int]:
    """找到 `const X = {` / `const X = [` 的起止行（返回 [开始, 结束) 的下标）。"""
    start = None
    for i, ln in enumerate(lines):
        if re.match(r"\s*const " + re.escape(decl) + r"\s*=", ln):
            start = i
            break
    if start is None:
        raise SystemExit(f"找不到 const {decl}")
    for j in range(start + 1, len(lines)):
        s = lines[j].strip()
        if s in ("};", "];"):
            return start, j
    raise SystemExit(f"{decl} 找不到结束行")


def main() -> None:
    if len(sys.argv) < 2:
        raise SystemExit("用法：python add_repos.py new_repos.json [--dry-run]")
    path = sys.argv[1]
    dry = "--dry-run" in sys.argv

    entries = json.load(open(path, encoding="utf-8"))
    src = open(DATA, encoding="utf-8").read()
    lines = src.split("\n")

    # ---- 现有数据，用于查重 ----
    m = re.search(r"const REPOS\s*=\s*(\[.*?\n\];)", src, re.S)
    have = set(re.findall(r'\{n:"([^"]+)"', m.group(1)))
    cats = re.search(r"const CATS\s*=\s*\[(.*?)\]", src, re.S)
    cat_list = [c.strip().strip('"') for c in cats.group(1).split(",") if c.strip().strip('"')]
    usages = re.search(r"const USAGES\s*=\s*\[(.*?)\]", src, re.S)
    usage_list = [u.strip().strip('"') for u in usages.group(1).split(",") if u.strip().strip('"')]

    errors, seen = [], set()
    for e in entries:
        n = e.get("n", "")
        if not NAME_RE.match(n):
            errors.append(f"仓库名不合法: {n}")
            continue
        if n in have:
            errors.append(f"已收录: {n}")
        if n in seen:
            errors.append(f"本批次重复: {n}")
        seen.add(n)
        if not e.get("d"):
            errors.append(f"{n} 缺中文简介")
        if len(e.get("d", "")) > 60:
            errors.append(f"{n} 简介过长（{len(e['d'])} 字，建议 ≤40）")
        if e.get("c") not in cat_list:
            errors.append(f"{n} 分类不在 CATS 里: {e.get('c')}")
        bad_u = [u for u in e.get("u", []) if u not in usage_list]
        if bad_u:
            errors.append(f"{n} 人群标签不合法: {bad_u}")

    if errors:
        print("❌ 校验未通过：")
        for x in errors:
            print("   -", x)
        sys.exit(1)

    print(f"✅ 校验通过：{len(entries)} 条，分类/标签/查重都没问题")
    if dry:
        print("（--dry-run，不写入）")
        return

    # ---- 四个插入点 ----
    pos = {}
    for decl in ("REPOS", "REPO_ZH", "DETAIL", "USAGE"):
        pos[decl] = find_block(lines, decl)

    new_repos, new_zh, new_det, new_usage = [], [], [], []
    for e in entries:
        n = e["n"]
        new_repos.append(
            '{n:%s,d:%s,s:0,l:%s,c:%s},' % (js(n), js(e["d"]), js(e.get("l", "")), js(e["c"]))
        )
        new_zh.append("  %s:%s," % (js(n), js(e.get("zh") or n.split("/")[-1])))
        if e.get("det"):
            new_det.append("  %s:%s," % (js(n), js(e["det"])))
        if e.get("u"):
            new_usage.append("  %s:%s," % (js(n), js(e["u"])))

    # 从后往前插，避免行号错位
    plan = sorted([
        (pos["REPOS"][1], new_repos),
        (pos["REPO_ZH"][1], new_zh),
        (pos["DETAIL"][1], new_det),
        (pos["USAGE"][1], new_usage),
    ], key=lambda x: -x[0])

    for idx, block in plan:
        if block:
            lines[idx:idx] = block

    open(DATA, "w", encoding="utf-8", newline="\n").write("\n".join(lines))
    print(f"✅ 已写入 data.js：REPOS +{len(new_repos)}，REPO_ZH +{len(new_zh)}，"
          f"DETAIL +{len(new_det)}，USAGE +{len(new_usage)}")
    print("   下一步：跑 python fetch-data.py 补真实 star，再跑 build_pages.py 生成项目页")


if __name__ == "__main__":
    main()
