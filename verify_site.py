#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""verify_site.py —— 逐项核对站点里的数字和引用是否真的对得上"""
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.abspath(__file__))
os.chdir(ROOT)

ok = True


def line(label, good, detail=""):
    global ok
    if not good:
        ok = False
    print(f"  {'✅' if good else '❌'} {label:<28} {detail}")


print("=== 1. 数据规模 ===")
src = open("data.js", encoding="utf-8").read()
repos = len(re.findall(r'\{n:"', src))
line("data.js 项目数", repos == 499, f"{repos}")

ai = json.load(open("ai.json", encoding="utf-8"))
items = ai if isinstance(ai, list) else (ai.get("skills") or ai.get("items"))
line("ai.json 技能数", len(items) == 299, f"{len(items)}")
dsh = [x for x in items if "dsh" in json.dumps(x, ensure_ascii=False).lower()]
line("DSH 专区", True, f"{len(dsh)} 个")

print("\n=== 2. 页面产物 ===")
p_pages = [f for f in os.listdir("p") if f.endswith(".html")]
line("p/ 项目页", len(p_pages) == 499, f"{len(p_pages)}")
lst = open("list.html", encoding="utf-8").read()
line("list.html 条目", lst.count('class="list-item"') == 499, f'{lst.count(chr(34)+"list-item"+chr(34))} 处')
sm = open("sitemap.xml", encoding="utf-8").read().count("<loc>")
line("sitemap 条目", sm == 501, f"{sm}")

aih = open("ai/index.html", encoding="utf-8").read()
m = re.search(r"(\d+)\s*个", aih)
line("ai 页技能数文案", "299" in aih, "299" if "299" in aih else "未找到 299")

print("\n=== 3. 榜单数据 ===")
rd = open("rank-data.js", encoding="utf-8").read()
m = re.search(r"window\.RANK_DATA\s*=\s*(\{.*\})", rd, re.S)
if m:
    try:
        data = json.loads(m.group(1))
        rng = data.get("ranges", {})
        line("榜单档位", sorted(rng.keys()) == ["all", "day", "month", "week", "year"], ",".join(sorted(rng.keys())))
        sizes = {k: len(v.get("items", [])) for k, v in rng.items()}
        line("每档条数=100", all(v == 100 for v in sizes.values()), str(sizes))
    except Exception as e:
        line("rank-data.js 解析", False, str(e))
else:
    line("rank-data.js 格式", False, "没找到 window.RANK_DATA")

print("\n=== 4. 过期数字 ===")
idx = open("index.html", encoding="utf-8").read()
for bad, why in [("500 个", "项目数已变 499"), ("183 个", "旧项目数"), ("97 个", "旧技能数"),
                 ("300 个", "技能数已变 299"), ("42 个", "旧 DSH 数")]:
    hit = idx.count(bad)
    line(f'index.html 无"{bad}"', hit == 0, f"{hit} 处" if hit else "")

print("\n=== 5. 已删内容不得复现 ===")
ALL = []
for base, dirs, files in os.walk("."):
    dirs[:] = [d for d in dirs if d not in {"dist", "desktop", ".tmp-pw", "content", "node_modules", ".git"}]
    for f in files:
        if os.path.splitext(f)[1].lower() in {".html", ".js", ".json", ".py", ".xml", ".txt"}:
            ALL.append(os.path.join(base, f))
SELF = os.path.abspath(__file__)
for word in ["小红书", "xiaohongshu", "涨星榜", "qrcode.min.js", "subscribe/index.html"]:
    hits = [p for p in ALL if os.path.abspath(p) != SELF and word in open(p, encoding="utf-8", errors="ignore").read()]
    line(f'无"{word}"', not hits, str(hits[:2]) if hits else "")

print("\n=== 6. Service Worker 缓存清单 ===")
sw = open("sw.js", encoding="utf-8").read()
m = re.search(r"const ASSETS = \[(.*?)\];", sw, re.S)
if m:
    names = re.findall(r'"([^"]+)"', m.group(1))
    missing = []
    for n in names:
        rel = n.lstrip("./")
        if rel in ("", "index.html"):
            continue
        if not os.path.exists(rel):
            missing.append(n)
    line("ASSETS 全部存在", not missing, str(missing) if missing else f"{len(names)} 项")
else:
    line("ASSETS 列表", False, "没找到")

print("\n=== 7. 关键文件都在 ===")
for f in ["index.html", "data.js", "ai.json", "repos.json", "weekly.json", "weekly-data.js",
          "rank-data.js", "sw.js", "manifest.json", "robots.txt", "sitemap.xml",
          "list.html", "og-cover.png", "logo-mark.png"]:
    line(f, os.path.exists(f), "" if os.path.exists(f) else "缺失")

print("\n" + ("全部通过 ✅" if ok else "有问题 ❌"))
sys.exit(0 if ok else 1)
