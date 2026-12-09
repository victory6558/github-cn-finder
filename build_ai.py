#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""build_ai.py — AI 技能库子页生成器（v1.45.0）

读取：ai.json（人工策展：仓库 / 中文名 / 干什么 / 谁需要 / 适配平台 / 用途 / 装法 / 是否自用）
输出：ai/index.html
用法：python build_ai.py
纯标准库；幂等。
"""
import html as html_mod
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_pages as bp  # noqa: E402  复用 PAGE_CSS / esc / BASE_URL

ROOT = os.path.dirname(os.path.abspath(__file__))
AI_FILE = os.path.join(ROOT, "ai.json")
OUT_DIR = os.path.join(ROOT, "ai")
BASE = bp.BASE_URL
SITE = "八级甲的GitHub中文站"

SRC = {
    "official": ("◆", "官方", "s-off"),
    "bigco": ("▲", "大厂", "s-big"),
    "community": ("●", "社区", "s-com"),
}

AI_CSS = """
/* v1.45.1：顶栏定高 48px —— 吸顶的筛选条要正好贴在这条线下面，
   否则 top:0 会让筛选条钻到顶栏底下，只露出半行（用户反馈「贴边线」）。 */
:root{--head:48px}
.site-head{height:var(--head);padding:0 16px;box-sizing:border-box}
.wrap{max-width:760px;margin:0 auto;padding:0 16px 24px}
.nav2{display:flex;gap:16px;font-size:13px;padding:14px 0 0}
.nav2 a{color:var(--accent);text-decoration:none}
h1{font-size:23px;margin:18px 0 6px;line-height:1.35}
.sub{color:var(--text2);font-size:13px;line-height:1.7;margin:0 0 14px}
.lead{background:var(--card);border:1px solid var(--border);border-left:3px solid var(--accent);
  border-radius:8px;padding:12px 14px;font-size:13px;line-height:1.75;margin:14px 0}
.lead b{color:var(--text)}
/* v1.46.0：DSH 专区。单独一块，不做成子页 —— 子页会把 DSH 那几十条拆到另一个入口，
   新人从搜索进来还是落在这页，专区只是给老用户一个直达按钮。 */
.zone{background:linear-gradient(180deg,rgba(127,127,127,.10),rgba(127,127,127,.02));
  border:1px solid var(--border);border-left:3px solid var(--accent);
  border-radius:9px;padding:13px 15px;margin:18px 0 2px}
.zone .zh-h{display:flex;align-items:baseline;gap:8px;flex-wrap:wrap}
.zone .zt{font-size:15px;font-weight:600;color:var(--text)}
.zone .zn{font-size:12px;color:var(--accent);border:1px solid var(--border);
  border-radius:10px;padding:1px 8px;line-height:1.6}
.zone p{margin:8px 0 11px;font-size:13px;line-height:1.75;color:var(--text2)}
.zone p b{color:var(--text)}
.zone .zb{display:inline-block;font-size:13px;padding:6px 14px;border-radius:7px;
  background:var(--accent);color:#fff;text-decoration:none;line-height:1.6}
.zone .zb:hover{filter:brightness(1.1)}
.zone .zm{font-size:12px;color:var(--text2);margin-left:12px;text-decoration:none;
  border-bottom:1px dashed var(--border)}
h2.sec{font-size:15px;margin:26px 0 10px;display:flex;align-items:baseline;gap:8px}
h2.sec .m{font-size:12px;color:var(--text2);font-weight:400}
.filters{position:sticky;top:var(--head);z-index:5;background:var(--bg);
  padding:12px 0 14px;box-shadow:0 8px 12px -8px rgba(0,0,0,.65);margin-bottom:2px}
.frow{display:flex;gap:6px;flex-wrap:wrap;margin:5px 0}
.frow .lab{font-size:12px;color:var(--text2);line-height:26px;width:34px;flex:none}
.chip{font-size:12px;padding:4px 11px;border-radius:14px;border:1px solid var(--border);
  background:var(--card);color:var(--text2);cursor:pointer;user-select:none;line-height:1.5}
.chip:hover{border-color:var(--accent);color:var(--text)}
.chip.on{background:var(--accent);border-color:var(--accent);color:#fff}
.count{font-size:12px;color:var(--text2);margin:10px 0 2px}
.cards{display:grid;gap:10px;margin:8px 0 0}
.card{position:relative;background:var(--card);border:1px solid var(--border);border-radius:10px;padding:13px 15px}
.card:hover{border-color:var(--accent)}
.card .top{display:flex;align-items:center;gap:8px;flex-wrap:wrap;padding-right:26px}
/* 星数和心形绑成一组，一起靠右；分开放会被 margin-left:auto 挤到下一行 */
.card .right{margin-left:auto;display:flex;align-items:center;gap:4px;flex:0 0 auto}
.card .zh{font-size:15px;font-weight:600}
/* v1.45.2：仓库地址原来只是 11.5px 灰字，看不出能点 —— 做成带 ↗ 的胶囊 */
.card .rn{display:inline-flex;align-items:center;gap:3px;font-size:11.5px;color:var(--accent);
  text-decoration:none;border:1px solid var(--border);border-radius:999px;padding:1px 8px 1px 7px;
  background:var(--bg);white-space:nowrap;line-height:1.7}
.card .rn:hover{border-color:var(--accent)}
.card .rn .ext{font-size:10px;opacity:.75}
.card .fav.on{color:var(--accent2)}
.card .st{margin-left:0;font-size:11.5px;color:var(--star)}
.card .fav{position:absolute;top:12px;right:12px;background:none;border:none;padding:0;cursor:pointer;
  line-height:0;color:var(--text2);transition:color .15s}
.card .fav svg{width:19px;height:19px;display:block;fill:none;stroke:currentColor;
  stroke-width:1.7;stroke-linejoin:round;stroke-linecap:round;transition:fill .15s}
.card .fav.on svg{fill:currentColor}
.card .w{font-size:13.5px;line-height:1.65;margin:7px 0 0;color:var(--text)}
.card .who{font-size:12.5px;color:var(--text2);line-height:1.6;margin:5px 0 0}
.card .tags{display:flex;gap:5px;flex-wrap:wrap;margin:9px 0 0}
.tag{font-size:11px;padding:2px 8px;border-radius:5px;background:rgba(88,166,255,.12);color:var(--accent)}
.tag.u{background:rgba(240,180,41,.12);color:var(--star);margin-left:auto}
.tag.m{background:rgba(63,185,80,.14);color:#3fb950}
.card .tags .fit{font-size:11px;color:var(--text2);margin-right:2px;line-height:1.9}
.src{font-size:10.5px;padding:1px 7px;border-radius:4px;line-height:1.6;white-space:nowrap;vertical-align:2px}
.s-off{background:rgba(10,132,255,.16);color:#0a84ff}
.s-big{background:rgba(163,113,247,.16);color:#a371f7}
.s-com{background:rgba(139,148,158,.14);color:var(--text2)}
.card .w{font-size:13.5px;line-height:1.65;margin:7px 0 0;color:var(--text)}
.card .x{font-size:12px;color:#d29922;line-height:1.6;margin:6px 0 0}
.legend{font-size:11.5px;color:var(--text2);margin:6px 0 0;display:flex;gap:12px;flex-wrap:wrap}
.card .how{font-size:12px;color:var(--text2);margin:8px 0 0;padding-top:8px;border-top:1px dashed var(--border);line-height:1.6}
.card .how b{color:var(--text);font-weight:500}
.card .x{font-size:12px;color:#d29922;line-height:1.6;margin:5px 0 0}
.empty{color:var(--text2);font-size:13px;padding:20px 0}
.guide{font-size:13px;line-height:1.9;color:var(--text2);margin:8px 0 0}
.guide code{background:var(--card);border:1px solid var(--border);border-radius:4px;padding:1px 5px;font-size:12px;color:var(--text)}
.guide b{color:var(--text)}
.rule{background:var(--card);border:1px solid var(--border);border-radius:9px;padding:12px 15px;
  font-size:12.5px;line-height:1.8;color:var(--text2);margin:14px 0 0}
.rule b{color:var(--text)}
footer{margin-top:26px;font-size:12px;color:var(--text2);line-height:1.9}
footer a{color:var(--accent);text-decoration:none}
@media(min-width:640px){h1{font-size:27px}.guide{columns:2;column-gap:26px}}

/* ==========================================================================
   v0.15 技能页重做：解决「局促」
   --------------------------------------------------------------------------
   原来 chip 只有 4px 内边距、卡片圆角 10px、筛选条带重投影，和主站的设计
   语言完全脱节。这里统一成：更大的点击区、发丝线、18px 圆角、克制的阴影。
   ========================================================================== */

.wrap{max-width:820px;padding:0 20px 40px}
.nav2{gap:18px;font-size:13px;padding:16px 0 0}
.nav2 a{color:var(--text2);transition:color .15s}
.nav2 a:hover{color:var(--accent)}

h1{font-size:28px;line-height:1.2;letter-spacing:-.03em;margin:20px 0 8px;font-weight:700}
.sub{font-size:13.5px;line-height:1.75;margin:0 0 20px;color:var(--text2)}

/* 说明卡 / 专区：去掉硬边条，改成柔和底色 + 发丝线 */
.lead,.zone{
  border:.5px solid var(--hairline);border-left-width:.5px;
  border-radius:18px;padding:16px 18px;font-size:13.5px;line-height:1.75;
}
.lead{background:var(--card);margin:18px 0}
.zone{background:var(--card);margin:20px 0 4px}
.zone p{font-size:13px;line-height:1.8;margin:10px 0 14px}
.zone .zb{border-radius:12px;padding:9px 16px;font-size:13px;font-weight:600}
.zone .zm{font-size:12.5px;border-bottom:none;color:var(--accent)}

h2.sec{font-size:17px;letter-spacing:-.02em;margin:34px 0 14px;font-weight:600}
h2.sec .m{font-size:12px;letter-spacing:.02em}

/* 筛选区：从「贴边的一条」改成一张独立面板 */
.filters{
  background:var(--card);border:.5px solid var(--hairline);border-radius:18px;
  padding:16px 18px;margin:0 0 16px;box-shadow:none;
  position:sticky;top:calc(var(--head) + 10px);z-index:5;
  -webkit-backdrop-filter:blur(20px);backdrop-filter:blur(20px);
}
.frow{display:flex;gap:8px;flex-wrap:wrap;margin:0 0 12px;align-items:center}
.frow:last-of-type{margin-bottom:0}
/* v0.15：筛选收进面板，不再一上来铺两排胶囊 */
.filter-row{display:flex;align-items:center;gap:8px;margin:0 0 12px}
.filter-toggle{flex:0 0 auto;padding:6px 14px;border-radius:999px;background:var(--card);
  border:.5px solid var(--hairline);color:var(--text);font-size:12.5px;font-family:inherit;
  cursor:pointer;white-space:nowrap;line-height:1.6;box-shadow:0 1px 2px var(--shadow)}
.filter-toggle.active{background:var(--accent);color:#fff;border-color:transparent}
.filter-panel{display:none;margin:0 0 14px;padding:14px 16px;background:var(--card);
  border:.5px solid var(--hairline);border-radius:16px}
.filter-panel.show{display:block}
.frow .lab{font-size:11.5px;letter-spacing:.06em;color:var(--text2);width:38px;flex:none;line-height:1.4}

.chip{
  font-size:12.5px;padding:7px 13px;border-radius:999px;border:none;
  background:var(--fill);color:var(--text);line-height:1.4;font-weight:500;
  transition:background .15s,color .15s;
}
.chip:hover{filter:brightness(1.12)}
.chip.on{background:var(--text);color:var(--bg);font-weight:600}

.legend{
  display:flex;flex-wrap:wrap;gap:16px;margin-top:14px;padding-top:14px;
  border-top:.5px solid var(--hairline);font-size:11.5px;color:var(--text2);
}
.legend .src{border:none;border-radius:8px;padding:2px 8px;font-size:11px}

.count{font-size:12px;color:var(--text2);margin:0 0 12px;letter-spacing:.02em}

/* 卡片：和主站统一。v0.15 起间距和内边距都加大，避免「一条挨一条」 */
.cards{gap:18px;margin:0}
/* v0.16：宽屏两列 —— 单列 860px 一屏只能看一张卡，比发现页低效太多 */
@media(min-width:900px){
  .cards{grid-template-columns:repeat(2,minmax(0,1fr));gap:18px 20px;align-items:start}
}
@media(min-width:1500px){
  .cards{grid-template-columns:repeat(3,minmax(0,1fr))}
}
.card{
  border:.5px solid var(--hairline);border-radius:20px;padding:20px 22px;
  box-shadow:0 1px 2px var(--shadow);background:var(--card);
}
.card:hover{border-color:var(--hairline)}
.card .zh{font-size:16.5px;letter-spacing:-.02em}
.card .w{font-size:13.5px;line-height:1.75;margin:12px 0 0}
.card .who{font-size:12.5px;line-height:1.7;margin:10px 0 0}
.card .tags{margin-top:14px;gap:7px}
/* 「怎么装」默认折叠：它在卡片里最长，展开会把列表拉得很散 */
.how-wrap{margin-top:14px;padding-top:12px;border-top:.5px solid var(--hairline)}
.how-wrap > summary{
  list-style:none;cursor:pointer;font-size:12px;font-weight:600;color:var(--accent);
  display:inline-flex;align-items:center;gap:5px;
}
.how-wrap > summary::-webkit-details-marker{display:none}
.how-wrap > summary::after{content:"▾";font-size:10px;opacity:.8;transition:transform .2s}
.how-wrap[open] > summary::after{transform:rotate(180deg)}
.how-wrap .how{
  font-size:12.5px;color:var(--text2);margin:9px 0 0;padding:0 0 0 2px;
  line-height:1.75;border-top:none;
}

@media(min-width:640px){
  .wrap{max-width:1120px}
  h1{font-size:36px}
}
@media(min-width:900px){ h1{font-size:40px} }
/* v0.16：头部与卡片区同宽，左右边缘对齐 */
.intro{max-width:none}
/* 覆盖旧版 .stats 卡片样式：这里只是行内元信息，不该有白底圆角 */
.stats{background:none;border:0;border-radius:0;padding:0;margin:0 0 14px;
  font-size:12.5px;color:var(--text2);letter-spacing:.01em;line-height:1.6}
.stats b{color:var(--text);font-weight:600}
.stats .dot{margin:0 8px;opacity:.45}
"""


def esc(s):
    return html_mod.escape(str(s), quote=True)


def fmt_star(n):
    return f"{n/1000:.1f}k" if n >= 1000 else str(n)


def build():
    d = json.load(open(AI_FILE, encoding="utf-8"))
    items = d["items"]
    plats = {p["id"]: p["zh"] for p in d["plats"]}
    uses = {u["id"]: u["zh"] for u in d["uses"]}
    hows = d["hows"]
    by_n = {i["n"]: i for i in items}

    # ---- 筛选条 ----
    def chips(kind, mapping, first="全部"):
        out = [f'<span class="chip on" data-{kind}="all">{first}</span>']
        cnt = {}
        for it in items:
            if kind == "plat":
                for p in it["p"]:
                    cnt[p] = cnt.get(p, 0) + 1
            else:
                cnt[it["u"]] = cnt.get(it["u"], 0) + 1
        for k, label in mapping.items():
            c = cnt.get(k, 0)
            if not c:
                continue
            out.append(f'<span class="chip" data-{kind}="{esc(k)}">{esc(label)}<span style="opacity:.6"> {c}</span></span>')
        return "".join(out)

    # ---- 卡片 ----
    cards = []
    for it in sorted(items, key=lambda x: (x["u"], -x["s"])):
        tags = "".join(f'<span class="tag">{esc(plats[p])}</span>' for p in it["p"])
        use_tag = f'<span class="tag u">{esc(uses[it["u"]])}</span>'
        mine = '<span class="tag m">作者在用</span>' if it.get("mine") else ""
        glyph, label, cls = SRC.get(it.get("src", "community"), SRC["community"])
        src_badge = f'<span class="src {cls}" title="来源：{esc(label)}">{glyph} {esc(label)}</span>'
        note = f'<p class="x">注意：{esc(it["x"])}</p>' if it.get("x") else ""
        cards.append(
            f'<article class="card" id="{esc(it["n"])}" data-p="{esc(" ".join(it["p"]))}" data-u="{esc(it["u"])}">'
            f'<div class="top"><span class="zh">{esc(it["zh"])}</span>{src_badge}'
            f'<a class="rn" href="https://github.com/{esc(it["n"])}" target="_blank" rel="noopener" '
            f'title="打开 GitHub 仓库">{esc(it["n"])}<span class="ext">↗</span></a>'
            f'<span class="right"><span class="st">★ {fmt_star(it["s"])}</span>'
            f'<button class="fav" data-n="{esc(it["n"])}" data-zh="{esc(it["zh"])}" '
            f'data-s="{it["s"]}" data-u="{esc(uses[it["u"]])}" '
            f'data-p="{esc(" / ".join(plats[p] for p in it["p"]))}" '
            f'aria-label="收藏" aria-pressed="false"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 21.35l-1.45-1.32C5.4 15.36 2 12.28 2 8.5 2 5.42 4.42 3 7.5 3c1.74 0 3.41.81 4.5 2.09C13.09 3.81 14.76 3 16.5 3 19.58 3 22 5.42 22 8.5c0 3.78-3.4 6.86-8.55 11.54L12 21.35z"/></svg></button></span></div>'
            f'<p class="w">{esc(it["w"])}</p>'
            f'<p class="who">适合：{esc(it["who"])}</p>'
            f'<div class="tags"><span class="fit">适配</span>{tags}{use_tag}{mine}</div>'
            f'<details class="how-wrap"><summary>怎么装</summary>'
            f'<p class="how">{esc(hows.get(it["h"], ""))}</p></details>'
            f'{note}'
            f'</article>'
        )

    dsh_n = sum(1 for i in items if "dsh" in i["p"])

    # 主站项目数不写死：它一直在涨，写死过一次就再也对不上了
    try:
        n_site = len(bp.load_data()["repos"])
    except Exception:
        n_site = 500
    body = f"""
<div class="wrap">
 <div class="nav2"><a href="../index.html">← 回首页</a><a href="../list.html">全部项目</a><a href="#dsh">DSH 专区</a></div>
 <h1>AI 技能库</h1>
 <div class="intro">
 <div class="stats"><b>{len(items)}</b> 个技能<span class="dot">·</span><b>{dsh_n}</b> 个 DSH 专区<span class="dot">·</span>更新于 {esc(d["updated"])}</div>
 <p class="sub">这里是「装进 AI 助手里的东西」——skill、插件、MCP 服务器。和主站的 {n_site} 个开源项目分开收，因为那是装给你自己的软件，这些是装给 AI 的。</p>

 <div class="lead">
  <b>为什么单独一页：</b>主站按「干什么用」分类开源项目，但技能和插件不是软件，它们的分类轴是<b>装给哪个 AI</b> + <b>解决什么问题</b>。混在一起会两头都搜不到。
 </div>

 <div class="zone" id="dsh">
  <div class="zh-h"><span class="zt">DeepSeek Harness 专区</span><span class="zn">{dsh_n} 个</span></div>
  <p><b>DSH 跟别家不是一个路数。</b>Claude Code、Codex、Cursor 基本只能加 MCP，DSH 是万物皆插件：界面、输入框、浏览器、手机端、开机自启都能换，所以这一栏长得最快，也最容易挑花眼。<b>先想清楚要换掉哪一块</b>，再往下翻。</p>
  <a class="zb" href="?p=dsh">只看这 {dsh_n} 个 →</a>
  <a class="zm" href="../ai/index.html">还是看全部 {len(items)} 个</a>
 </div>
 </div>

 <h2 class="sec" id="all">全部 {len(items)} 个 <span class="m">按平台和用途筛</span></h2>
 <div class="filter-row">
  <button class="filter-toggle" id="fToggle" type="button">筛选：<span id="fLabel">全部</span></button>
 </div>
 <div class="filter-panel" id="fPanel">
  <div class="frow"><span class="lab">平台</span>{chips("plat", plats)}</div>
  <div class="frow"><span class="lab">用途</span>{chips("use", uses)}</div>
  <div class="legend"><span><span class="src s-off">◆ 官方</span> 平台厂商自己出的</span>
   <span><span class="src s-big">▲ 大厂</span> 公司团队出品</span>
   <span><span class="src s-com">● 社区</span> 个人开发者</span></div>
 </div>
 <div class="count" id="cnt">共 {len(items)} 个</div>
 <div class="cards" id="cards">{''.join(cards)}</div>
 <div class="empty" id="empty" style="display:none">没有符合条件的，换个筛选试试。</div>

 <h2 class="sec">装之前先看这四条</h2>
 <div class="rule">
  <b>一、技能是「给 AI 的提示词」，不是代码。</b>它不会让你的模型变强，只会让模型按某种套路干活。模型本身不行，装什么都没有。<br>
  <b>二、别一次装十个。</b>每个技能都会往上下文里占地方，装多了互相抢指令，效果反而比裸装差。<br>
  <b>三、装之前看一眼它要什么权限。</b>能读文件、能执行命令、能联网的技能，等于把你的机器交给别人写的提示词。用 <a href="#NVIDIA/SkillSpector" style="color:var(--accent)">SkillSpector</a> 这类工具先扫一遍。<br>
  <b>四、看更新日期。</b>这个生态三个月就换代，2025 年的技能在 2026 年可能连语法都对不上。本页只收最近三个月有提交的。
 </div>

 <h2 class="sec">各平台装在哪</h2>
 <div class="guide">
  <b>Claude Code</b><br>插件：<code>/plugin</code> 打开市场搜名字；技能：放进 <code>.claude/skills/</code>；MCP：<code>claude mcp add</code>。<br>
  <b>Codex</b>：技能目录 <code>.codex/</code>，MCP 走 <code>~/.codex/config.toml</code>。<br>
  <b>Cursor</b>：规则放项目内 <code>.cursor/rules/</code>，MCP 在设置里加。<br>
  <b>DeepSeek Harness</b>：插件市场里直接搜；手动装则解压到工作区 <code>.skill/</code>。<br>
  <b>其他客户端</b>：只要是 MCP 客户端，配置里加一条命令即可，和上面几家通用。
 </div>

 <div class="rule">
  <b>收录标准</b>：能装在至少一个主流代理上 · 最近三个月有提交 · 不是纯链接清单（清单类单列）· 简介里写清适配哪个 AI，不用再点进仓库猜。<br>
  <b>数据</b>：星数和更新时间取自 GitHub，最后核对 {esc(d["updated"])}。技能类仓库改得快，装之前以仓库 README 为准。
 </div>

 <footer>
  共 {len(items)} 个 · 更新于 {esc(d["updated"])} · <a href="https://github.com/victory6558/github-cn-finder">项目源码</a> · <a href="../index.html">回到发现器</a>
 </footer>
</div>
<script>
(function(){{
  var plats = document.querySelectorAll('[data-plat]'),
      uses  = document.querySelectorAll('[data-use]'),
      cards = [].slice.call(document.querySelectorAll('.card')),
      cnt   = document.getElementById('cnt'),
      empty = document.getElementById('empty'),
      fTog  = document.getElementById('fToggle'),
      fLbl  = document.getElementById('fLabel'),
      fPan  = document.getElementById('fPanel'),
      PZ    = {json.dumps(plats, ensure_ascii=False)},
      UZ    = {json.dumps(uses, ensure_ascii=False)},
      curP = 'all', curU = 'all';
  function apply(){{
    var n = 0;
    cards.forEach(function(c){{
      var okP = curP === 'all' || (' ' + c.dataset.p + ' ').indexOf(' ' + curP + ' ') > -1;
      var okU = curU === 'all' || c.dataset.u === curU;
      var show = okP && okU;
      c.style.display = show ? '' : 'none';
      if (show) n++;
    }});
    cnt.textContent = '共 ' + n + ' 个' + (n === {len(items)} ? '' : '（已筛选）');
    empty.style.display = n ? 'none' : '';
    if (fLbl) {{
      var parts = [];
      if (curP !== 'all' && PZ[curP]) parts.push(PZ[curP]);
      if (curU !== 'all' && UZ[curU]) parts.push(UZ[curU]);
      fLbl.textContent = parts.length ? parts.join(' · ') : '全部';
      fTog.classList.toggle('active', parts.length > 0);
    }}
  }}
  plats.forEach(function(el){{ el.addEventListener('click', function(){{
    plats.forEach(function(x){{ x.classList.remove('on'); }}); el.classList.add('on');
    curP = el.dataset.plat; apply();
  }}); }});
  uses.forEach(function(el){{ el.addEventListener('click', function(){{
    uses.forEach(function(x){{ x.classList.remove('on'); }}); el.classList.add('on');
    curU = el.dataset.use; apply();
  }}); }});
  // 筛选面板开关：点按钮展开，点空白处收起（选完不自动收，方便连续挑平台+用途）
  if (fTog && fPan) {{
    fTog.addEventListener('click', function(e){{
      e.stopPropagation();
      fPan.classList.toggle('show');
    }});
    document.addEventListener('click', function(e){{
      if (!fPan.classList.contains('show')) return;
      if (e.target.closest('#fToggle') || e.target.closest('#fPanel')) return;
      fPan.classList.remove('show');
    }});
  }}
  // 支持 ?u=code&p=cc 直达
  var q = new URLSearchParams(location.search);
  var pu = q.get('u'), pp = q.get('p');
  if (pu) {{ var t = document.querySelector('[data-use="' + pu + '"]'); if (t) t.click(); }}
  if (pp) {{ var t2 = document.querySelector('[data-plat="' + pp + '"]'); if (t2) t2.click(); }}
  // ?p=dsh 时把标题换成专区版：同一页，只是收窄了范围，别让人以为跳走了
  if (pp === 'dsh') {{
    var h1 = document.querySelector('h1'), sb = document.querySelector('.sub');
    if (h1) h1.textContent = 'DSH 专区';
    if (sb) sb.textContent = 'DeepSeek Harness 的插件：能换界面、换输入框、换浏览器，也能装进手机。下面是全部 {len(items)} 个里筛出的 {dsh_n} 个，点「筛选：DeepSeek Harness」把平台切回「全部」就能看完整列表。';
    document.title = 'DSH 专区 · {dsh_n} 个 DeepSeek Harness 插件与技能';
  }}
}})();
</script>
"""

    FAV_SCRIPT = """<script>
/* v1.45.2 技能收藏；v1.45.3 加写保护 —— 11-30 那次收藏被清空的教训：
   读不出来的时候绝不写。宁可这次点不动，也不覆盖还存在的收藏。 */
(function(){
  var KEY = "gh_favs_ai", SNAP = "gh_favs_ai_snap";
  var corrupt = false, warned = false;
  function backup(k){
    try{ var raw = localStorage.getItem(k); if(raw) localStorage.setItem(k + "_bak_" + Date.now(), raw); }catch(e){}
  }
  function load(){
    var st = { names: new Set(), snap: {} };
    var rawF = null, rawS = null;
    try{ rawF = localStorage.getItem(KEY); rawS = localStorage.getItem(SNAP); }
    catch(e){ corrupt = true; return st; }
    if(rawF){
      try{
        var v = JSON.parse(rawF);
        if(Array.isArray(v)) st.names = new Set(v.filter(function(x){ return typeof x === "string"; }));
        else { corrupt = true; backup(KEY); }
      }catch(e){ corrupt = true; backup(KEY); }
    }
    if(rawS){
      try{
        var o = JSON.parse(rawS);
        if(o && typeof o === "object" && !Array.isArray(o)) st.snap = o;
        else { corrupt = true; backup(SNAP); }
      }catch(e){ corrupt = true; backup(SNAP); }
    }
    return st;
  }
  function write(k, val){
    var raw = JSON.stringify(val);
    try{ localStorage.setItem(k, raw); return localStorage.getItem(k) === raw; }
    catch(e){ return false; }
  }
  var state = load();
  function paint(){
    var bs = document.querySelectorAll(".card .fav");
    for(var i = 0; i < bs.length; i++){
      var b = bs[i], on = state.names.has(b.dataset.n);
      /* 心形由 .on 类的填充控制 */
      b.className = on ? "fav on" : "fav";
      b.setAttribute("aria-pressed", on ? "true" : "false");
      b.setAttribute("aria-label", on ? "取消收藏" : "收藏");
    }
  }
  document.addEventListener("click", function(ev){
    var b = ev.target.closest ? ev.target.closest(".card .fav") : null;
    if(!b) return;
    var n = b.dataset.n;
    // 每次点击都重读一遍：别的标签页改过之后，不能用旧数据覆盖
    var st = load();
    if(st.names.has(n)){ st.names.delete(n); delete st.snap[n]; }
    else {
      st.names.add(n);
      st.snap[n] = { zh: b.dataset.zh, s: +b.dataset.s || 0, u: b.dataset.u || "", p: b.dataset.p || "" };
    }
    var okS = write(SNAP, st.snap);
    var okF = write(KEY, Array.from(st.names));
    if(!okF || !okS){
      alert("收藏没能存到本机（隐私模式或存储已满）。这次点击没有生效，原有收藏没动。");
      state = load(); paint();
      return;
    }
    if(corrupt && !warned){
      warned = true;
      alert("本机原有的技能收藏数据有损坏，已备份到 localStorage 的 *_bak_ 键。显示或保存可能不全，建议到「我的」页核对一下。");
    }
    state = st; paint();
  });
  window.addEventListener("storage", function(ev){
    if(ev.key === SNAP || ev.key === KEY){ corrupt = false; state = load(); paint(); }
  });
  paint();
})();
</script>
"""

    page = (
        '<!DOCTYPE html>\n<html lang="zh-CN">\n<head>\n<meta charset="utf-8">\n'
        '<meta name="viewport" content="width=device-width, initial-scale=1.0">\n'
        "<title>AI 技能库 · 装给 AI 的 skill、插件和 MCP 服务器</title>\n"
        '<meta name="description" content="按平台和用途整理的 AI 技能库：Claude Code、Codex、Cursor、DeepSeek Harness 的 skill、插件与 MCP 服务器中文说明，写清每个装完会发生什么、适合哪个 AI。">\n'
        f'<link rel="canonical" href="../ai/index.html">\n'
        f'<link rel="icon" href="{BASE}/icon.svg" type="image/svg+xml">\n'
        '<meta name="theme-color" content="#f5f5f7" media="(prefers-color-scheme: light)">\n''<meta name="theme-color" content="#000000" media="(prefers-color-scheme: dark)">\n'
        '<meta property="og:title" content="AI 技能库 · 装给 AI 的 skill、插件和 MCP">\n'
        f'<meta property="og:description" content="{len(items)} 个 AI 技能与插件，按平台和用途整理，每个都写清装完会发生什么。">\n'
        f'<meta property="og:url" content="{BASE}/ai/">\n'
        '<meta property="og:type" content="website">\n'
        '<meta name="twitter:card" content="summary_large_image">\n'
        f"<style>\n{bp.PAGE_CSS}{AI_CSS}\n</style>\n"
        "</head>\n<body>\n"
        f'<header class="site-head"><span class="logo"><img class="logo-img" src="../logo-mark.png" alt="">{SITE}</span>'
        f'<a class="back" href="../index.html">← 返回首页</a></header>\n'
        + body +
        "\n" + FAV_SCRIPT +
        "\n" + bp.render_nav("ai") +
        "</body>\n</html>\n"
    )

    os.makedirs(OUT_DIR, exist_ok=True)
    with open(os.path.join(OUT_DIR, "index.html"), "w", encoding="utf-8", newline="\n") as f:
        f.write(page)
    print(f"✅ ai/index.html · {len(items)} 个 · {len(page)} 字节")


if __name__ == "__main__":
    build()