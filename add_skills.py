#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""add_skills.py —— 把新技能写入 ai.json

用法：
  python add_skills.py skills_batch.json            # 写入
  python add_skills.py skills_batch.json --dry-run  # 只校验

输入：[{"n":"owner/repo","zh":"中文名","w":"干什么","who":"适合谁",
        "p":["cc","dsh"],"u":"code","h":"skill-dir","x":"注意","s":12345,"src":"community"}]
写完后记得跑 python build_ai.py 重建页面。
"""
from __future__ import annotations

import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.abspath(__file__))
AI = os.path.join(ROOT, "ai.json")
NAME_RE = re.compile(r"^[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+$")


def main() -> None:
    if len(sys.argv) < 2:
        raise SystemExit("用法：python add_skills.py skills_batch.json [--dry-run]")
    batch = json.load(open(sys.argv[1], encoding="utf-8"))
    dry = "--dry-run" in sys.argv

    data = json.load(open(AI, encoding="utf-8"))
    plats = {p["id"] for p in data["plats"]}
    uses = {u["id"] for u in data["uses"]}
    hows = set(data["hows"].keys())
    have = {i["n"].lower() for i in data["items"]}

    errs, seen = [], set()
    for it in batch:
        n = it.get("n", "")
        if not NAME_RE.match(n):
            errs.append(f"仓库名不合法: {n}")
            continue
        if n.lower() in have:
            errs.append(f"已收录: {n}")
        if n.lower() in seen:
            errs.append(f"本批重复: {n}")
        seen.add(n.lower())
        for f in ("zh", "w", "who"):
            if not it.get(f):
                errs.append(f"{n} 缺字段 {f}")
        if len(it.get("w", "")) > 60:
            errs.append(f"{n} 的 w 太长（{len(it['w'])} 字，建议 ≤45）")
        bad_p = [p for p in it.get("p", []) if p not in plats]
        if bad_p:
            errs.append(f"{n} 平台编码不合法: {bad_p}")
        if not it.get("p"):
            errs.append(f"{n} 没填平台")
        if it.get("u") not in uses:
            errs.append(f"{n} 用途编码不合法: {it.get('u')}")
        if it.get("h") not in hows:
            errs.append(f"{n} 安装方式编码不合法: {it.get('h')}")
        if it.get("src", "community") not in ("official", "bigco", "community"):
            errs.append(f"{n} 来源编码不合法: {it.get('src')}")
        if not isinstance(it.get("s"), int) or it["s"] < 0:
            errs.append(f"{n} 星标必须是数字")

    if errs:
        print(f"❌ 校验未通过（{len(errs)} 处）：")
        for e in errs[:30]:
            print("   -", e)
        sys.exit(1)

    print(f"✅ 校验通过：{len(batch)} 条")
    if dry:
        return

    for it in batch:
        data["items"].append({
            "n": it["n"], "zh": it["zh"], "w": it["w"], "who": it["who"],
            "p": it["p"], "u": it["u"], "h": it["h"],
            "x": it.get("x", ""), "s": it["s"],
            "d": it.get("d", ""), "src": it.get("src", "community"),
        })

    json.dump(data, open(AI, "w", encoding="utf-8", newline="\n"), ensure_ascii=False, indent=1)
    print(f"✅ 已写入 ai.json：{len(data['items']) - len(batch)} → {len(data['items'])} 条")
    print("   下一步：python build_ai.py")


if __name__ == "__main__":
    main()
