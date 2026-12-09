#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""build_rank.py —— 预计算榜单，产出 rank-data.js（B 方案）

为什么要有它：
  原来「本周/本月/今年」是前端现调 GitHub 搜索接口 -> 只能拿 20 条、受 10 次/分钟限流、
  国内常连不上，而且口径是「该时段新建的仓库」不是「涨星最快」。
  这里改成：用仓库自己的快照算增量，一次算好全量，前端读静态文件即可。

产出 window.RANK_DATA：
  {version, updated, ranges:{day|week|month|year|all:{basis, span, items:[{n,s,d}]}}}

basis 说明（前端要如实展示，别假装是实时）：
  real     —— 有对应时间跨度的快照，增量是真的
  approx   —— 只有近似跨度的快照（比如 9 天当 7 天用），会给出实际天数
  fallback —— 没有历史快照，退回按星标总数排
"""
from __future__ import annotations

import json
import os
import re
import time

ROOT = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(ROOT, "rank-data.js")
TOP = 100          # 每档保留多少条


def load_repos_djs() -> list[tuple[str, int]]:
    """从 data.js 拿全量名单和兜底星标（顺序即人工编排顺序）。"""
    src = open(os.path.join(ROOT, "data.js"), encoding="utf-8").read()
    body = re.search(r"const REPOS\s*=\s*(\[.*?\n\];)", src, re.S).group(1)
    return [(n, int(s)) for n, s in re.findall(r'\{n:"([^"]+)",d:"[^"]*",s:(\d+)', body)]


def main() -> None:
    names = load_repos_djs()
    if not names:
        raise SystemExit("data.js 里没解析到仓库")

    # ---- 当前星标（repos.json 优先，缺了用 data.js 的兜底值） ----
    cur: dict[str, int] = dict(names)
    hist: dict[str, list] = {}
    updated, upd_iso = "", ""
    p = os.path.join(ROOT, "repos.json")
    if os.path.exists(p):
        j = json.load(open(p, encoding="utf-8"))
        updated = (j.get("updated") or "")[:10]
        upd_iso = j.get("updated") or ""
        for n, v in (j.get("repos") or {}).items():
            if isinstance(v, dict):
                if isinstance(v.get("s"), int):
                    cur[n] = v["s"]
                if isinstance(v.get("hist"), list):
                    hist[n] = [x for x in v["hist"] if isinstance(x, (int, float))]

    # ---- 历史快照：weekly.json（周）+ daily.json（日）合并，同一天以日快照为准 ----
    series: dict[str, dict[str, int]] = {}
    wp = os.path.join(ROOT, "weekly.json")
    if os.path.exists(wp):
        for s in json.load(open(wp, encoding="utf-8")).get("snapshots", []):
            if isinstance(s.get("stars"), dict) and s.get("date"):
                series[s["date"]] = {k: v for k, v in s["stars"].items() if isinstance(v, int)}
    dp = os.path.join(ROOT, "daily.json")
    if os.path.exists(dp):
        for s in json.load(open(dp, encoding="utf-8")).get("points", []):
            if isinstance(s.get("stars"), dict) and s.get("date"):
                series[s["date"]] = {k: v for k, v in s["stars"].items() if isinstance(v, int)}
    snaps = sorted(series.items())

    today = updated or time.strftime("%Y-%m-%d")

    def delta_over(days: int):
        """找最接近「今天 - days」的那期快照，算增量。返回 (items, span_days) 或 (None, 0)。"""
        if not snaps:
            return None, 0
        t0 = time.mktime(time.strptime(today, "%Y-%m-%d"))
        best, best_gap = None, None
        for date, stars in snaps:
            gap = abs((t0 - time.mktime(time.strptime(date, "%Y-%m-%d"))) / 86400 - days)
            if best_gap is None or gap < best_gap:
                best, best_gap = (date, stars), gap
        date, stars = best
        span = round((t0 - time.mktime(time.strptime(date, "%Y-%m-%d"))) / 86400)
        if span <= 0:
            return None, 0
        items = []
        for n, s_now in cur.items():
            old = stars.get(n)
            if old is None or s_now < old:
                continue
            items.append({"n": n, "s": s_now, "d": s_now - old})
        items.sort(key=lambda x: -x["d"])
        return items[:TOP], span

    def by_total():
        items = [{"n": n, "s": s, "d": 0} for n, s in cur.items() if s > 0]
        items.sort(key=lambda x: -x["s"])
        return items[:TOP]

    ranges: dict[str, dict] = {}

    # 今日：hist 是「随变化追加」的点，实际跨度约 7~9 天 —— 如实标注，不假装 24 小时
    day_items, day_span = [], 0
    dl = []
    for n, h in hist.items():
        if len(h) >= 2 and cur.get(n, 0) > h[0]:
            dl.append({"n": n, "s": cur[n], "d": cur[n] - int(h[0])})
    if len(dl) >= 5:
        dl.sort(key=lambda x: -x["d"])
        day_items = dl[:TOP]
        day_span = 0   # 由前端按「快照累积天数」提示，不写死
    ranges["day"] = {
        "basis": "approx" if day_items else "fallback",
        "span": "最近累积的快照区间",
        "items": day_items or by_total(),
    }

    # 各档位允许的跨度误差：超出就宁可退回总星标，也不假装是这个时间段
    TOLERANCE = {"week": 2, "month": 7, "year": 90}
    for key, days in (("week", 7), ("month", 30), ("year", 365)):
        items, span = delta_over(days)
        tol = TOLERANCE[key]
        # 跨度差太多（比如拿 30 天快照冒充「今年」）就不算这一档，退回总星标
        if items and len(items) >= 5 and abs(span - days) <= tol:
            ranges[key] = {
                "basis": "real" if abs(span - days) <= max(1, tol // 2) else "approx",
                "span": f"近 {span} 天",
                "items": items,
            }
        else:
            ranges[key] = {"basis": "fallback", "span": f"暂无 {days} 天历史快照", "items": by_total()}

    ranges["all"] = {"basis": "real", "span": "", "items": by_total()}

    payload = {
        "version": upd_iso or today,
        "updated": today,
        "generated": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "top": TOP,
        "ranges": ranges,
    }

    js = ("/* 由 build_rank.py 生成，请勿手改。\n"
          "   预计算榜单：全量参与的星标增量排行，前端直接读，不走 GitHub 接口。 */\n"
          "window.RANK_DATA = " + json.dumps(payload, ensure_ascii=False, separators=(",", ":")) + ";\n")
    open(OUT, "w", encoding="utf-8", newline="\n").write(js)

    kb = os.path.getsize(OUT) / 1024
    print(f"✅ 榜单预计算完成 → rank-data.js（{kb:.1f} KB）")
    for k in ("day", "week", "month", "year", "all"):
        r = ranges[k]
        print(f"   {k:<6} {r['basis']:<9} {r['span'] or '—':<10} {len(r['items'])} 条")


if __name__ == "__main__":
    main()
