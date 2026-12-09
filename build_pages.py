#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""build_pages.py — 八级甲的GitHub中文站静态项目页生成器（v1.19）

从 data.js 提取全部精选数据，生成：
  p/<owner>-<repo>.html    每个项目的独立静态页（SEO 长尾 / 单项目分享落地页）
  list.html                全量项目清单（站点根，供访客索引与爬虫）
  sitemap.xml              站点地图（首页 + 全部项目页 + 清单页）

纯 Python 标准库，无第三方依赖；幂等（内容不变时输出不变，git diff 干净）。
用法：
  python build_pages.py
"""

import json
import os
import re
import sys
import datetime
import html as html_mod
import urllib.parse

ROOT = os.path.dirname(os.path.abspath(__file__))
DATA_JS = os.path.join(ROOT, "data.js")
DOCS_SUMMARY_JSON = os.path.join(ROOT, "docs_summary.json")
OUT_DIR = os.path.join(ROOT, "p")
BASE_URL = "https://victory6558.github.io/github-cn-finder"
OG_IMAGE = "https://cdn.jsdelivr.net/gh/victory6558/github-cn-finder@main/og-cover.png"
# v1.27.0：每个项目自己的分享封面（build_og.py 生成 og/<owner>-<repo>.png）
OG_DIR_URL = BASE_URL + "/og"

PAGE_CSS = """\
:root{--bg:#000;--card:#1c1c1e;--card2:#2c2c2e;--text:#f5f5f7;--text2:#98989d;--border:rgba(255,255,255,.12);--accent:#0a84ff;--star:#ffd60a;--fill:rgba(120,120,128,.28);--hairline:rgba(255,255,255,.09);--nav:rgba(0,0,0,.72)}
/* 苹果设计层 v2.0：子页没有主题开关，跟随系统偏好 */
@media (prefers-color-scheme: light){:root{--bg:#f5f5f7;--card:#fff;--card2:#fafafc;--text:#1d1d1f;--text2:#6e6e73;--border:rgba(0,0,0,.10);--accent:#0071e3;--star:#ff9500;--fill:rgba(120,120,128,.14);--hairline:rgba(0,0,0,.07);--nav:rgba(255,255,255,.72)}}
*{box-sizing:border-box;margin:0;padding:0}
body{background:var(--bg);color:var(--text);font-family:-apple-system,BlinkMacSystemFont,"Segoe UI","PingFang SC","Microsoft YaHei",sans-serif;line-height:1.7;padding:0 0 40px}
a{color:var(--accent);text-decoration:none}
a:hover{text-decoration:underline}
.site-head{background:var(--card);border-bottom:1px solid var(--border);padding:12px 16px;display:flex;align-items:center;gap:10px;position:sticky;top:0;z-index:10}
.site-head .logo{font-weight:700;font-size:15px}
.site-head .back{margin-left:auto;font-size:13px;color:var(--text2)}
.container{max-width:760px;margin:0 auto;padding:24px 16px}
h1{font-size:24px;line-height:1.4;margin-bottom:4px}
h1 .en{color:var(--text2);font-size:14px;font-weight:400}
.meta-row{color:var(--text2);font-size:13px;margin:8px 0 16px;display:flex;flex-wrap:wrap;gap:8px}
.meta-row .tag{background:var(--card);border:1px solid var(--border);border-radius:999px;padding:2px 10px}
.meta-row .star{color:var(--star)}
.desc{font-size:15px;margin:0 0 18px}
.detail{background:var(--card);border:1px solid var(--border);border-radius:12px;padding:16px;font-size:13.5px;white-space:pre-wrap;margin-bottom:18px}
.detail-tip{font-size:12px;color:var(--text2);margin-top:8px;padding-top:6px;border-top:1px dashed var(--border)}
.links{display:flex;flex-wrap:wrap;gap:10px;margin:18px 0}
.btn{display:inline-block;background:var(--accent);color:#fff;font-weight:600;padding:10px 18px;border-radius:10px;font-size:14px}
.btn.ghost{background:var(--card);color:var(--accent);border:1px solid var(--accent)}
.foot-note{font-size:12px;color:var(--text2);border-top:1px dashed var(--border);padding-top:12px;margin-top:24px}
footer{text-align:center;font-size:12px;color:var(--text2);margin-top:32px}
.list-item{display:flex;align-items:baseline;gap:10px;padding:10px 0;border-bottom:1px dashed var(--border)}
.list-item .nm{font-weight:600;font-size:14.5px}
.list-item .ds{color:var(--text2);font-size:13px;flex:1}
.list-item .st{color:var(--star);font-size:12px;white-space:nowrap}
.related{margin:22px 0 4px;border-top:1px dashed var(--border);padding-top:16px}
.related h2{font-size:16px;margin-bottom:8px}
.related .list-item{padding:7px 0}
.related-more{display:inline-block;margin-top:8px;font-size:13px}
/* v1.33.3：搜索落地页的回站入口——从搜索引擎进来的人只看一页就走 */
/* v1.38.3：项目数据块（服务端渲染，爬虫也能看到真实数字） */
.stats{background:var(--card);border:1px solid var(--border);border-radius:12px;padding:14px 16px;margin:0 0 18px}
.stats h2{font-size:15px;margin:0 0 12px}
.stat-grid{display:grid;grid-template-columns:repeat(3,1fr);gap:12px 8px}
.stat-grid>div{text-align:center}
.stat-grid b{display:block;font-size:16px;color:var(--text);font-weight:700}
.stat-grid span{font-size:11.5px;color:var(--text2)}
.stats .note{font-size:11.5px;color:var(--text2);margin:12px 0 0;line-height:1.6}
.site-promo{margin:22px 0 6px;padding:14px 16px;background:var(--card);border:1px solid var(--border);
  border-left:3px solid var(--accent);border-radius:10px}
.site-promo .sp-title{font-size:14.5px;font-weight:700;margin-bottom:6px}
.site-promo .sp-desc{font-size:13px;color:var(--text2);line-height:1.7;margin-bottom:10px}
.site-promo .sp-links{display:flex;flex-wrap:wrap;gap:8px}
.site-promo .sp-btn{font-size:13px;padding:7px 12px;border-radius:999px;text-decoration:none;
  background:var(--accent);color:#fff;white-space:nowrap}
.site-promo .sp-btn.ghost{background:#21262d;color:var(--text);border:1px solid var(--border)}
.docs{background:var(--card);border:1px solid var(--border);border-radius:12px;padding:16px;margin:18px 0}
.docs h2{font-size:16px;margin-bottom:10px}
.docs .blk{margin-bottom:12px}
.docs .blk:last-of-type{margin-bottom:0}
.docs .lbl{font-size:12px;color:var(--text2);font-weight:600;margin-bottom:4px}
.docs p{font-size:13.5px}
.docs ul,.docs ol{padding-left:20px;font-size:13.5px}
.docs li{margin:3px 0}
.docs code{background:#1f2630;border:1px solid var(--border);border-radius:5px;padding:1px 6px;font-family:Consolas,Monaco,monospace;font-size:12.5px;color:#7ee787}
.docs .foot{font-size:12px;color:var(--text2);border-top:1px dashed var(--border);padding-top:8px;margin-top:8px}
/* ---------- 苹果设计层 v2.0（覆盖上面所有组件，不动类名） ---------- */
body{-webkit-font-smoothing:antialiased;-moz-osx-font-smoothing:grayscale;letter-spacing:-.011em;line-height:1.65;padding:0 0 48px;
  font-family:-apple-system,BlinkMacSystemFont,"SF Pro Text","PingFang SC","Segoe UI Variable Text","Segoe UI","Microsoft YaHei",sans-serif}
.site-head{background:var(--nav);border-bottom:.5px solid var(--hairline);
  -webkit-backdrop-filter:blur(20px) saturate(180%);backdrop-filter:blur(20px) saturate(180%);padding:12px 20px}
.site-head .logo{font-weight:600;font-size:15px;letter-spacing:-.02em;display:flex;align-items:center;gap:8px}
.site-head .logo-img{width:24px;height:24px;object-fit:contain;display:block;flex:0 0 auto}
.site-head .back{font-size:13px;color:var(--accent)}
.container{max-width:720px;padding:28px 20px}
h1{font-size:27px;line-height:1.25;font-weight:700;letter-spacing:-.032em;margin-bottom:6px}
h1 .en{font-size:13.5px;font-weight:400;color:var(--text2);letter-spacing:0}
.meta-row{font-size:12.5px;gap:8px;margin:10px 0 20px}
.meta-row .tag{background:var(--fill);border:none;border-radius:999px;padding:4px 11px;font-weight:500}
.desc{font-size:15.5px;line-height:1.7;margin:0 0 22px;letter-spacing:-.005em}
.detail{background:var(--card);border:.5px solid var(--hairline);border-radius:18px;padding:18px 20px;font-size:14px;line-height:1.75}
.detail-tip{border-top:.5px solid var(--hairline);padding-top:10px;margin-top:12px;font-size:12px}
.btn{background:var(--accent);color:#fff;border-radius:14px;padding:11px 20px;font-size:14px;font-weight:600;letter-spacing:-.01em}
.btn.ghost{background:var(--fill);color:var(--text);border:none}
.btn:active{opacity:.75}
.foot-note{border-top:.5px solid var(--hairline);padding-top:14px;margin-top:28px;font-size:12px}
.list-item{border-bottom:.5px solid var(--hairline);padding:12px 0;gap:12px}
.list-item .nm{font-size:14.5px;font-weight:600;letter-spacing:-.015em}
.list-item .ds{font-size:13px;line-height:1.55}
.list-item .st{font-size:12px;font-weight:500}
.related{border-top:.5px solid var(--hairline);padding-top:18px;margin:26px 0 4px}
.related h2{font-size:16px;font-weight:600;letter-spacing:-.02em}
.stats{background:var(--card);border:.5px solid var(--hairline);border-radius:18px;padding:16px 18px;margin:0 0 20px}
.stats h2{font-size:14px;font-weight:600;letter-spacing:-.01em;margin-bottom:14px}
.stat-grid b{font-size:19px;font-weight:600;letter-spacing:-.02em}
.stat-grid span{font-size:11.5px}
.site-promo{background:var(--card);border:.5px solid var(--hairline);border-left-width:.5px;border-radius:18px;padding:16px 18px;margin:24px 0 6px}
.site-promo .sp-title{font-size:14.5px;font-weight:600;letter-spacing:-.015em}
.site-promo .sp-btn{background:var(--accent);border-radius:999px;padding:8px 14px;font-size:12.5px;font-weight:500}
.site-promo .sp-btn.ghost{background:var(--fill);color:var(--text);border:none}
.docs{background:var(--card);border:.5px solid var(--hairline);border-radius:18px;padding:18px 20px}
.docs h2{font-size:15.5px;font-weight:600;letter-spacing:-.02em}
.docs code{background:var(--fill);border:none;border-radius:7px;color:var(--text);font-size:12.5px;padding:2px 7px}
.foot-note,.detail-tip,.related,.docs .foot{border-style:solid;border-width:.5px 0 0 0}
footer{font-size:12px;color:var(--text2);margin-top:36px}
"""


# ---------------------------------------------------------------------------
# v1.45.1：底部导航（发现 / 榜单 / 技能 / 我的 / 更新）
# 首页的导航写在 index.html 里（要切本地页面，是 JS 事件）；子页是独立静态页，
# 只能靠链接跳回首页再切 tab，所以「榜单 / 我的」走首页的 ?tab= 参数。
# 单列出来而不是塞进 PAGE_CSS：p/ 下的项目页不需要这条导航，塞进去只是白占字节。
# ---------------------------------------------------------------------------
NAV_CSS = """\
.tabbar{position:fixed;bottom:0;left:0;right:0;z-index:30;max-width:720px;margin:0 auto;
  background:var(--nav,rgba(0,0,0,.72));border-top:.5px solid var(--hairline,rgba(255,255,255,.09));display:flex;
  padding-bottom:env(safe-area-inset-bottom);
  -webkit-backdrop-filter:blur(20px) saturate(180%);backdrop-filter:blur(20px) saturate(180%)}
.tabbar .nav-item{flex:1;display:flex;flex-direction:column;align-items:center;gap:4px;
  padding:9px 0 6px;font-size:10px;font-weight:500;line-height:1.2;color:var(--text2);
  text-decoration:none;cursor:pointer;letter-spacing:0}
.tabbar .nav-item:hover{text-decoration:none;color:var(--text)}
.tabbar .nav-item.active{color:var(--accent);font-weight:600}
.tabbar .nav-item svg{width:23px;height:23px;fill:currentColor;display:block}
body{padding-bottom:calc(76px + env(safe-area-inset-bottom))}
"""

NAV_ICONS = {
    "home": '<path d="M8.543 2.295a.75.75 0 0 0-1.086 0l-5.25 5.53a.75.75 0 0 0 .543 1.26h.5v5.165c0 .552.448 1 1 1h3.5v-3.5a.75.75 0 0 1 .75-.75h1a.75.75 0 0 1 .75.75v3.5h3.5a1 1 0 0 0 1-1V9.085h.5a.75.75 0 0 0 .543-1.26l-5.25-5.53Z"/>',
    "rank": '<path d="M2 13V8h2.4v5H2Zm4.8 0V3.5h2.4V13H6.8Zm4.8 0V6h2.4v7h-2.4ZM1 15.6h14v-1.5H1v1.5Z"/>',
    "ai": '<path d="M8 1.2 9.7 6l4.8 1.7-4.8 1.7L8 14.8 6.3 9.4 1.5 7.7 6.3 6 8 1.2Z"/>',
    "me": '<path d="M8 1.2a3.4 3.4 0 1 0 0 6.8 3.4 3.4 0 0 0 0-6.8ZM2 13c0-1.66 1.34-3 3-3h6c1.66 0 3 1.34 3 3v1H2v-1Z"/>',
    "about": '<path d="M8 1a7 7 0 1 0 0 14A7 7 0 0 0 8 1Zm0 1.5a5.5 5.5 0 1 1 0 11 5.5 5.5 0 0 1 0-11ZM7.25 4.6h1.5v1.5h-1.5V4.6Zm0 2.7h1.5v4.1h-1.5V7.3Z"/>',
}

# 顺序与首页 index.html 的 <nav> 一致：发现 榜单 技能 我的 更新
NAV_ITEMS = [
    ("home", "发现", "../index.html"),
    ("rank", "榜单", "../index.html?tab=rank"),
    ("ai", "技能", "../ai/index.html"),
    ("me", "我的", "../index.html?tab=me"),
    ("about", "关于", "../index.html?tab=about"),
]


def render_nav(active=""):
    """返回子页共用的底部导航（含自己的 <style>）。active 取 home/rank/ai/me/update。"""
    items = []
    for key, label, href in NAV_ITEMS:
        cls = "nav-item active" if key == active else "nav-item"
        icon = NAV_ICONS[key]
        items.append(f'<a class="{cls}" href="{href}">'
                     f'<svg viewBox="0 0 16 16">{icon}</svg>{label}</a>')
    return f"<style>{NAV_CSS}</style>\n<nav class=\"tabbar\">{''.join(items)}</nav>\n"


def read_const(text, name):
    """提取 const NAME = ...; 的原始文本（'=' 之后到配平 ';'）"""
    m = re.search(r"\bconst\s+" + re.escape(name) + r"\s*=\s*", text)
    if not m:
        raise ValueError("data.js 缺少 const " + name)
    body = text[m.end():]
    depth = 0
    i = 0
    n = len(body)
    in_str = False
    esc = False
    while i < n:
        c = body[i]
        if in_str:
            if esc:
                esc = False
            elif c == "\\":
                esc = True
            elif c == '"':
                in_str = False
        else:
            if c == '"':
                in_str = True
            elif c in "[{(":
                depth += 1
            elif c in "])}":
                depth -= 1
                if depth == 0:
                    return body[: i + 1]
        i += 1
    raise ValueError("const " + name + " 未闭合")


def quote_keys(js_text):
    """把 JS 对象字面量里的裸键名补引号、去尾随逗号（字符串字面量内的内容原样保留）"""
    parts = re.split(r'("(?:[^"\\]|\\.)*")', js_text)
    out = []
    for p in parts:
        if p.startswith('"'):
            out.append(p)
        else:
            p = re.sub(r"(?<!\w)([A-Za-z_$][\w$]*)(\s*:)", r'"\1"\2', p)
            p = re.sub(r",(\s*)([}\]])", r"\1\2", p)  # JS 允许尾随逗号，JSON 不允许
            out.append(p)
    return "".join(out)


def parse_obj(text):
    """解析 { ... } JS 对象 → dict"""
    return json.loads(quote_keys(text))


def parse_repos_array(text):
    """解析 [ {..}, {..} ] 数组 → list[dict]（逐元素配平，兼容注释/字符串内花括号）"""
    out = []
    i = 0
    n = len(text)
    while i < n:
        c = text[i]
        if c == "{":
            depth = 0
            j = i
            in_str = False
            esc = False
            while j < n:
                cc = text[j]
                if in_str:
                    if esc:
                        esc = False
                    elif cc == "\\":
                        esc = True
                    elif cc == '"':
                        in_str = False
                else:
                    if cc == '"':
                        in_str = True
                    elif cc == "{":
                        depth += 1
                    elif cc == "}":
                        depth -= 1
                        if depth == 0:
                            break
                j += 1
            out.append(parse_obj(text[i : j + 1]))
            i = j + 1
        else:
            i += 1
    return out


def load_data():
    with open(DATA_JS, "r", encoding="utf-8") as f:
        text = f.read()
    repos = parse_repos_array(read_const(text, "REPOS"))
    detail = parse_obj(read_const(text, "DETAIL"))
    repo_zh = parse_obj(read_const(text, "REPO_ZH"))
    cn_desc = parse_obj(read_const(text, "CN_DESC"))
    authors = parse_obj(read_const(text, "AUTHORS"))
    gc = parse_obj(read_const(text, "GC_MIRRORS"))
    gt = parse_obj(read_const(text, "GT_MIRRORS"))
    # 官方文档摘要：文件缺失时优雅降级为空 dict，不报错
    docs = {}
    if os.path.exists(DOCS_SUMMARY_JSON):
        with open(DOCS_SUMMARY_JSON, "r", encoding="utf-8") as f:
            docs = json.load(f)
    return {
        "repos": repos,
        "detail": detail,
        "repo_zh": repo_zh,
        "cn_desc": cn_desc,
        "authors": authors,
        "gc": gc,
        "gt": gt,
        "docs": docs,
    }


def esc(s):
    return html_mod.escape(str(s), quote=True)


def inline_code(s):
    """先 HTML 转义，再把 `反引号命令` 包成行内 <code>"""
    return re.sub(r"`([^`]+)`", r"<code>\1</code>", esc(s))


def build_docs_summary(ds):
    """渲染「官方文档摘要」区块；ds 为空（无条目）返回空串；降级条目只渲染定位+日期免责。"""
    if not ds:
        return ""
    parts = ['<section class="docs"><h2>📖 官方文档摘要</h2>']
    positioning = ds.get("positioning") or ""
    if positioning:
        parts.append(
            '<div class="blk"><div class="lbl">官方定位</div><p>'
            + esc(positioning)
            + "</p></div>"
        )
    if not ds.get("degraded"):
        highlights = ds.get("highlights") or []
        if highlights:
            lis = "".join("<li>" + inline_code(h) + "</li>" for h in highlights)
            parts.append(
                '<div class="blk"><div class="lbl">亮点特性</div><ul>'
                + lis
                + "</ul></div>"
            )
        steps = ds.get("quickstart") or []
        if steps:
            lis = "".join("<li>" + inline_code(s) + "</li>" for s in steps)
            parts.append(
                '<div class="blk"><div class="lbl">快速开始</div><ol>'
                + lis
                + "</ol></div>"
            )
        support = ds.get("support") or ""
        if support:
            parts.append(
                '<div class="blk"><div class="lbl">求助渠道</div><p>'
                + esc(support)
                + "</p></div>"
            )
    date = ds.get("date") or ""
    note = ds.get("note") or ""
    parts.append(
        '<div class="foot">整理日期：'
        + esc(date)
        + " · "
        + esc(note)
        + "</div>"
    )
    parts.append("</section>")
    return "".join(parts)


def build_project_page(n, r, ctx):
    owner = n.split("/")[0]
    repo = n.split("/")[1]
    fname = owner + "-" + repo + ".html"
    zh = ctx["repo_zh"].get(n) or repo
    desc = ctx["cn_desc"].get(n) or r.get("d", "")
    det = ctx["detail"].get(n)
    author_bio = ctx["authors"].get(owner)
    mkey = n.lower()
    gc_url = ctx["gc"].get(mkey)
    gt_url = ctx["gt"].get(mkey)

    meta_row = []
    if r.get("c"):
        meta_row.append('<span class="tag">' + esc(r["c"]) + "</span>")
    if r.get("l"):
        meta_row.append('<span class="tag">' + esc(r["l"]) + "</span>")
    meta_row.append('<span class="star">⭐ ' + esc("{:,}".format(int(r.get("s") or 0))) + " 星标</span>")
    meta_html = " · ".join(meta_row) if meta_row else ""

    detail_html = ""
    if det:
        detail_html = '<section class="detail">' + esc(det) + "</section>"
    else:
        detail_html = '<section class="detail">暂无中文详情，可前往 GitHub 查看项目原文介绍。</section>'

    author_html = ""
    if author_bio:
        # AUTHORS 条目是结构化对象 {t: 类型(org/user), b: 简介正文}，需取 b 字段，避免把对象原样渲染成 {'t':..., 'b':...}
        bio = author_bio.get("b", "") if isinstance(author_bio, dict) else author_bio
        if bio:
            author_html = (
                '<div class="detail-tip">👤 维护者 <a href="https://github.com/'
                + esc(owner)
                + '" target="_blank" rel="noopener">'
                + esc(owner)
                + "</a>："
                + esc(bio)
                + "</div>"
            )

    mirror_html = ""
    if gc_url:
        mirror_html = (
            '<a class="btn ghost" href="'
            + esc(gc_url)
            + '" target="_blank" rel="noopener">⚡ GitCode 国内镜像</a>'
        )
    elif gt_url:
        mirror_html = (
            '<a class="btn ghost" href="'
            + esc(gt_url)
            + '" target="_blank" rel="noopener">⚡ Gitee 国内镜像</a>'
        )

    # P0：JSON-LD（schema.org SoftwareApplication）。原始值不做 HTML 转义，
    # 用 json.dumps 保证合法 JSON；转义 </ 防止 </script> 提前闭合标签。
    # v1.21：name 用项目名本身（站点品牌已由 og:site_name 表达），url 指向仓库主页。
    ld = {
        "@context": "https://schema.org",
        "@type": "SoftwareApplication",
        "name": zh,
        "description": desc,
        "url": "https://github.com/" + n,
        "applicationCategory": r.get("c", "") or "",
        "inLanguage": "zh-CN",
    }
    ld_json = json.dumps(ld, ensure_ascii=False).replace("</", "<\\/")
    ld_html = '<script type="application/ld+json">' + ld_json + "</script>"

    # v1.38.3：项目数据块。之前 star/fork/issue 只靠前端 JS 从 repos.json 注入，
    # 静态 HTML 里没有 —— 爬虫看到的是旧快照，页面正文也只有 600 字左右。
    stats_html = ""
    live_all = ctx.get("live") or {}
    live = (live_all.get("repos") or {}).get(n)
    if live:
        def _num(key):
            v = live.get(key)
            return "{:,}".format(int(v)) if isinstance(v, (int, float)) else "—"

        stats_html = (
            '<section class="stats"><h2>📊 项目数据</h2><div class="stat-grid">'
            '<div><b>' + _num("s") + "</b><span>星标</span></div>"
            '<div><b>' + _num("fk") + "</b><span>Fork</span></div>"
            '<div><b>' + _num("iu") + "</b><span>未解决 Issue</span></div>"
            "<div><b>" + esc(live.get("lg") or "—") + "</b><span>语言</span></div>"
            "<div><b>" + esc(str(live.get("pa") or "—")) + "</b><span>最后提交</span></div>"
            "<div><b>" + ("已归档" if live.get("ar") else "正常维护") + "</b><span>状态</span></div>"
            "</div>"
            '<p class="note">数据来自 GitHub 官方 API，采集于 '
            + esc((live_all.get("updated") or "")[:10])
            + "。未解决 Issue 多不代表项目不好，只说明作者手头积压了多少；"
            "星标数是热度参考，不是质量保证。</p></section>"
        )

    # P0：相关项目互链——同一 c 分类下的其他仓库，按星标降序取前 5，跳过自身
    related_html = ""
    cat = r.get("c") or ""
    if cat:
        siblings = [x for x in ctx["repos"] if x.get("c") == cat and x["n"] != n]
        siblings.sort(key=lambda x: int(x.get("s") or 0), reverse=True)
        rel_items = []
        for x in siblings[:5]:
            xn = x["n"]
            xowner, xrepo = xn.split("/")
            xf = xowner + "-" + xrepo + ".html"
            xzh = ctx["repo_zh"].get(xn) or xrepo
            rel_items.append(
                '<div class="list-item"><span class="nm"><a href="'
                + esc(BASE_URL + "/p/" + xf)
                + '">'
                + esc(xzh)
                + '</a></span><span class="st">⭐ '
                + esc("{:,}".format(int(x.get("s") or 0)))
                + "</span></div>"
            )
        if rel_items:
            related_html = (
                '<section class="related"><h2>📚 相关项目（' + esc(cat) + '）</h2>'
                + "".join(rel_items)
                + '<a class="related-more" href="' + esc(BASE_URL + "/list.html")
                + '">查看全部 →</a></section>'
            )

    # v1.33.3：搜索落地页的回站入口——搜索引擎来的人只看一页就走
    total_repos = len(ctx["repos"])
    cat_q = urllib.parse.quote(cat) if cat else ""
    promo_html = (
        '<section class="site-promo">'
        '<div class="sp-title">这一页来自「八级甲的GitHub中文站」</div>'
        '<div class="sp-desc">收录了 '
        + str(total_repos)
        + " 个开源项目，每个都有这种中文四段说明（应用场景 / 主要功能 / 适用平台 / 怎么用起来），"
        "按分类和人群筛，不用懂英文。</div>"
        '<div class="sp-links">'
        + (
            '<a class="sp-btn" href="' + esc(BASE_URL + "/?cat=" + cat_q) + '">看「' + esc(cat) + '」分类的更多项目 →</a>'
            if cat else ""
        )
        + '<a class="sp-btn ghost" href="' + esc(BASE_URL + "/") + '">回首页逛逛</a>'
        + '<a class="sp-btn ghost" href="' + esc(BASE_URL + "/list.html") + '">查看全部 ' + str(total_repos) + " 个 →</a>"
        "</div></section>"
    )

    # P2：官方文档摘要（无条目则为空串，不渲染）
    docs_html = build_docs_summary(ctx["docs"].get(n))

    # v1.21：星标实时化——repos.json 每小时由 Actions 更新，p 页构建时快照会被覆写为实时值，
    # 并附"数据截至"时间戳（构建页时 star 元素已渲染，脚本放 body 尾部执行）。
    star_script = (
        "<script>(function(){var k=\""
        + esc(n.lower())
        + "\";var s=document.querySelector(\".star\");if(!s)return;"
        + 'fetch("'
        + esc(BASE_URL + "/repos.json")
        + '",{cache:"no-store"}).then(function(r){return r.ok?r.json():null}).then(function(d){'
        + "if(!d||!d.repos||!d.repos[k])return;var e=d.repos[k];if(typeof e.s!==\"number\")return;"
        + 's.textContent="⭐ "+e.s.toLocaleString("en-US")+" 星标";'
        + "var dt=new Date(d.updated);if(isNaN(dt))return;"
        + 'var t=dt.toLocaleString("zh-CN",{hour12:false});'
        + 's.title="数据截至 "+t;'
        + 'var u=document.createElement("span");u.style.cssText="font-size:11px;color:#8b949e;font-weight:400";'
        + 'u.textContent=" · 数据截至 "+t;s.appendChild(u);'
        + "}).catch(function(){});})();</script>"
    )

    page = """<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>__TITLE__</title>
<meta name="description" content="__DESC__">
<link rel="canonical" href="__CANONICAL__">
<link rel="icon" href="__HOME__icon.svg" type="image/svg+xml">
__LDJSON__
<meta property="og:site_name" content="八级甲的GitHub中文站">
<meta property="og:type" content="article">
<meta property="og:title" content="__OGT__">
<meta property="og:description" content="__DESC__">
<meta property="og:image" content="__OGIMG__">
<meta name="theme-color" content="#f5f5f7" media="(prefers-color-scheme: light)">
<meta name="theme-color" content="#000000" media="(prefers-color-scheme: dark)">
<style>
__CSS__
</style>
<!-- 百度统计（v1.22）：全站访问统计；v1.38.3 起与首页一致——只在正式域名、非自动化浏览器上报 -->
<script>
var _hmt = _hmt || [];
(function() {
  // 之前只给首页加了防护，项目页 / 清单页是全裸的：本地预览、自动化访问都会被记进报表
  if(["victory6558.github.io"].indexOf(location.hostname) === -1) return;
  if(navigator.webdriver) return;
  var hm = document.createElement("script");
  hm.src = "https://hm.baidu.com/hm.js?d5056cee7f456be4851294452cc1e765";
  var s = document.getElementsByTagName("script")[0];
  s.parentNode.insertBefore(hm, s);
})();
</script>
</head>
<body>
<header class="site-head">
  <span class="logo"><img class="logo-img" src="../logo-mark.png" alt="">八级甲的GitHub中文站</span>
  <a class="back" href="../index.html">← 回首页看全部项目</a>
</header>
<main class="container">
  <h1>__ZH__ <span class="en">__N__</span></h1>
  <div class="meta-row">__META__</div>
  <p class="desc">__DESC__</p>
  __STATS__
  __DETAIL__
  <div class="links">
    <a class="btn" href="https://github.com/__N__" target="_blank" rel="noopener">去 GitHub 查看 ↗</a>
    __MIRROR__
  </div>
  __DOCS__
  __AUTHOR__
  __RELATED__
  __PROMO__
  <div class="foot-note">💡 说明：中文介绍与星标数据由「八级甲的GitHub中文站」人工整理与自动采集，仅供学习参考；安装/使用请以项目官方文档为准。</div>
</main>
<footer>© 八级甲的GitHub中文站 · <a href="../index.html">返回全部精选</a></footer>
__STARSCRIPT__
</body>
</html>
"""
    return (
        page.replace("__CSS__", PAGE_CSS)
        .replace("__HOME__", BASE_URL + "/")
        .replace("__ZH__", esc(zh))
        .replace("__N__", esc(n))
        .replace("__TITLE__", esc(zh) + " - 八级甲的GitHub中文站")
        .replace("__OGT__", esc(zh) + "（" + esc(n) + "）- 八级甲的GitHub中文站")
        .replace("__DESC__", esc(desc))
        .replace("__CANONICAL__", BASE_URL + "/p/" + esc(fname))
        .replace("__OGIMG__", OG_DIR_URL + "/" + esc(fname.replace(".html", ".png")) if os.path.exists(os.path.join(ROOT, "og", fname.replace(".html", ".png"))) else OG_IMAGE)
        .replace("__META__", meta_html)
        .replace("__DETAIL__", detail_html)
        .replace("__STATS__", stats_html)
        .replace("__MIRROR__", mirror_html)
        .replace("__AUTHOR__", author_html)
        .replace("__LDJSON__", ld_html)
        .replace("__RELATED__", related_html)
        .replace("__PROMO__", promo_html)
        .replace("__DOCS__", docs_html)
        .replace("__STARSCRIPT__", star_script)
    ), fname


def build_list_page(repos, ctx):
    items = []
    for r in repos:
        n = r["n"]
        owner, repo = n.split("/")
        fname = owner + "-" + repo + ".html"
        zh = ctx["repo_zh"].get(n) or repo
        desc = ctx["cn_desc"].get(n) or r.get("d", "")
        items.append(
            '<div class="list-item"><span class="nm"><a href="p/'
            + esc(fname)
            + '">'
            + esc(zh)
            + '</a></span><span class="ds">'
            + esc(desc)
            + '</span><span class="st">⭐ '
            + esc("{:,}".format(int(r.get("s") or 0)))
            + "</span></div>"
        )
    today = datetime.date.today().isoformat()
    return """<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>全部精选 - 八级甲的GitHub中文站</title>
<meta name="description" content="八级甲的GitHub中文站：全部精选开源项目清单，共 __CNT__ 个，全中文介绍。">
<link rel="canonical" href="__BASE__/list.html">
<link rel="icon" href="__BASE__/icon.svg" type="image/svg+xml">
<meta name="theme-color" content="#f5f5f7" media="(prefers-color-scheme: light)">
<meta name="theme-color" content="#000000" media="(prefers-color-scheme: dark)">
<style>
__CSS__
</style>
<!-- 百度统计（v1.22）：全站访问统计；v1.38.3 起与首页一致——只在正式域名、非自动化浏览器上报 -->
<script>
var _hmt = _hmt || [];
(function() {
  // 之前只给首页加了防护，项目页 / 清单页是全裸的：本地预览、自动化访问都会被记进报表
  if(["victory6558.github.io"].indexOf(location.hostname) === -1) return;
  if(navigator.webdriver) return;
  var hm = document.createElement("script");
  hm.src = "https://hm.baidu.com/hm.js?d5056cee7f456be4851294452cc1e765";
  var s = document.getElementsByTagName("script")[0];
  s.parentNode.insertBefore(hm, s);
})();
</script>
</head>
<body>
<header class="site-head">
  <span class="logo"><img class="logo-img" src="logo-mark.png" alt="">八级甲的GitHub中文站</span>
  <a class="back" href="index.html">← 返回首页</a>
</header>
<main class="container">
  <h1>全部精选项目（__CNT__ 个）</h1>
  <p class="desc" style="font-size:13px;color:var(--text2)">清单生成于 __TODAY__ · 每条都有大白话中文介绍，点击进入项目详情</p>
  __ITEMS__
</main>
<footer>© 八级甲的GitHub中文站</footer>
</body>
</html>
""".replace(
        "__CSS__", PAGE_CSS
    ).replace(
        "__BASE__", BASE_URL
    ).replace(
        "__CNT__", str(len(repos))
    ).replace(
        "__TODAY__", today
    ).replace(
        "__ITEMS__", "".join(items)
    )


def build_sitemap(repos, ctx, extra_urls=None):
    urls = []
    # v1.19.2：去掉 lastmod（每次构建标"今天"会让搜索引擎判定字段不可信）
    urls.append(
        "  <url>\n    <loc>" + BASE_URL + "/</loc>\n    <changefreq>daily</changefreq>\n    <priority>1.0</priority>\n  </url>"
    )
    urls.append(
        "  <url>\n    <loc>" + BASE_URL + "/list.html</loc>\n    <changefreq>weekly</changefreq>\n    <priority>0.9</priority>\n  </url>"
    )
    for r in repos:
        n = r["n"]
        owner, repo = n.split("/")
        fname = owner + "-" + repo + ".html"
        urls.append(
            "  <url>\n    <loc>" + BASE_URL + "/p/" + fname + "</loc>\n    <changefreq>weekly</changefreq>\n    <priority>0.8</priority>\n  </url>"
        )
    # v1.25.0：合辑 / 周刊 / RSS 等附加页（由 build_extra.py 传入）
    for path, freq, prio in (extra_urls or []):
        urls.append(
            "  <url>\n    <loc>" + BASE_URL + "/" + path + "</loc>\n    <changefreq>" + freq + "</changefreq>\n    <priority>" + prio + "</priority>\n  </url>"
        )
    return (
        '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        + "\n".join(urls)
        + "\n</urlset>\n"
    )


def load_live():
    """v1.38.3：读 repos.json 的实时数据（star/fork/issue/最后提交/是否归档）。
    拿不到就返回空，页面自动不渲染数据块，不影响构建。"""
    path = os.path.join(ROOT, "repos.json")
    if not os.path.exists(path):
        return {"repos": {}, "updated": ""}
    try:
        with open(path, encoding="utf-8") as f:
            d = json.load(f)
        return {"repos": d.get("repos") or {}, "updated": d.get("updated", "")}
    except Exception:
        return {"repos": {}, "updated": ""}


def main():
    data = load_data()
    data["live"] = load_live()
    repos = data["repos"]
    os.makedirs(OUT_DIR, exist_ok=True)

    # 幂等自检：项目页文件名必须唯一（owner/repo 含连字符时可能碰撞）
    seen = {}
    for r in repos:
        n = r["n"]
        owner, repo = n.split("/")
        fname = owner + "-" + repo + ".html"
        if fname in seen:
            sys.exit("文件名冲突：" + fname + "（" + seen[fname] + " 与 " + n + "）")
        seen[fname] = n

    pages = {}
    for r in repos:
        n = r["n"]
        html_text, fname = build_project_page(n, r, data)
        pages[fname] = html_text
        with open(os.path.join(OUT_DIR, fname), "w", encoding="utf-8", newline="\n") as f:
            f.write(html_text)

    with open(os.path.join(ROOT, "list.html"), "w", encoding="utf-8", newline="\n") as f:
        f.write(build_list_page(repos, data))
    with open(os.path.join(ROOT, "sitemap.xml"), "w", encoding="utf-8", newline="\n") as f:
        f.write(build_sitemap(repos, data))

    print("✅ 已生成 {} 个静态项目页 + list.html + sitemap.xml（共 {} 项）".format(len(pages), len(repos)))


if __name__ == "__main__":
    main()
