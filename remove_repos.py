# -*- coding: utf-8 -*-
"""remove_repos.py —— 按仓库名从 data.js 四个位置删除条目（用于清理重复）。"""
import re
import sys

NAMES = sys.argv[1:]
if not NAMES:
    raise SystemExit("用法：python remove_repos.py owner/repo ...")

src = open("data.js", encoding="utf-8").read()
removed = []

for n in NAMES:
    before = len(src)
    # REPOS 数组行
    src = re.sub(r'\{n:"%s",d:"[^"]*",s:\d+,l:"[^"]*",c:"[^"]*"\},?\n' % re.escape(n), "", src)
    # 三个对象里的 "name":... 行
    src = re.sub(r'^\s*"%s":.*\n' % re.escape(n), "", src, flags=re.M)
    if len(src) != before:
        removed.append(n)

open("data.js", "w", encoding="utf-8", newline="\n").write(src)
print("已删除:", removed)
print("当前项目:", src.count('{n:"'))
