"""站点生成器（P6）。

读 content/*.json + quiz/oejts_items.json → 渲染 21 个 HTML 到 dist/。
纯标准库，无第三方依赖。

用法：
    python build/build.py             # 生成并自检
    python build/build.py --no-check  # 只生成

约定：
    · 所有资源与链接用相对路径，根页面无前缀，type/ 下统一 "../"
    · 颜色只出现在 tokens.css；页面只注入 --card-accent / --prose-accent 两个变量
    · 禁用运行时 fetch：题库在构建期内联为 <script type="application/json">
"""

from __future__ import annotations

import html
import io
import json
import re
import shutil
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CONTENT = ROOT / "content"
QUIZ = ROOT / "quiz" / "oejts_items.json"
ASSETS = ROOT / "build" / "assets"
DIST = ROOT / "dist"

SITE_NAME = "WKX2's MBTI"
SITE_TAGLINE = "十六型人格图谱"

SECTIONS_ORDER = ["introduction", "strengths", "relationships", "friends",
                  "parents", "careers", "work", "conclusion"]


def esc(s: str) -> str:
    return html.escape(s, quote=False)


def attr(s: str) -> str:
    return html.escape(s, quote=True)


def wan(n: int) -> str:
    return "%.1f 万字符" % (n / 10000)


def read_minutes(chars: int) -> int:
    # 英文正文按 6.2 字符/词、200 词/分钟估算，向上取整
    return max(1, round(chars / 6.2 / 200))


# ── 数据 ──────────────────────────────────────────────────────────────────
TYPES_DOC = json.loads(io.open(CONTENT / "types.json", encoding="utf-8").read())
TYPES = TYPES_DOC["types"]
ROLES = TYPES_DOC["roles"]
AXIS_META = TYPES_DOC["axis_meta"]
SECTIONS_META = {s["key"]: s for s in TYPES_DOC["sections"]}
ZH = json.loads(io.open(CONTENT / "zh_overrides.json", encoding="utf-8").read())
QUIZ_DOC = json.loads(io.open(QUIZ, encoding="utf-8").read())

TYPE_BY_CODE = {t["code"]: t for t in TYPES}
TYPE_FILES = {t["code"]: json.loads(io.open(CONTENT / "types" / (t["slug"] + ".json"), encoding="utf-8").read())
              for t in TYPES}
ORDER = [t["code"] for t in TYPES]

ROLE_NOTE = {
    "analysts": "以理性、策略与长远规划见长，习惯先想清楚再动手。",
    "diplomats": "关注人与意义，擅长共情、沟通，也擅长把一群人带起来。",
    "sentinels": "重视秩序、责任与可靠，把答应过的事看得比什么都重。",
    "explorers": "灵活、务实、享受当下，遇到变化反而更来劲。",
}

AXIS_ROW = [
    ("EI", "内向", "I", "外向", "E", "注意力更愿意投向外部世界，还是收回自己的内心。"),
    ("SN", "实感", "S", "直觉", "N", "更相信看得见的具体经验，还是更相信事物之间的联系与可能。"),
    ("TF", "情感", "F", "思考", "T", "更依循逻辑与一致性，还是更依循价值与他人的感受。"),
    ("JP", "随机", "P", "计划", "J", "更愿意保留选择的余地，还是尽早把事情定下来。"),
]
AXIS_NAME_ZH = {a["key"]: a["name_zh"] for a in AXIS_META}
AXIS_NAME_EN = {a["key"]: a["name_en"] for a in AXIS_META}


# ── 局部模板 ──────────────────────────────────────────────────────────────
def head(title: str, desc: str, root: str, extra: str = "") -> str:
    return f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(title)}</title>
<meta name="description" content="{attr(desc)}">
<meta name="color-scheme" content="dark">
<link rel="icon" href="{root}assets/svg/favicon.svg" type="image/svg+xml">
<link rel="stylesheet" href="{root}assets/fonts/fonts.css">
<link rel="stylesheet" href="{root}assets/css/tokens.css">
<link rel="stylesheet" href="{root}assets/css/typography.css">
<link rel="stylesheet" href="{root}assets/css/components.css">
<script>document.documentElement.classList.add('js');</script>
{extra}</head>
<body>
<a class="skip-link" href="#main">跳到主内容</a>
<div class="page-bg" aria-hidden="true">
  <div class="page-bg-parallax" data-bg-parallax>
    <div class="page-bg-glow g1"></div>
    <div class="page-bg-glow g2"></div>
    <div class="page-bg-glow g3"></div>
    <canvas class="page-bg-stars" data-stars></canvas>
  </div>
  <div class="page-bg-vignette"></div>
</div>
<div class="scroll-progress" data-progress aria-hidden="true"></div>
"""


def brand(root: str) -> str:
    return f"""<a class="brand" href="{root}index.html" aria-label="{SITE_NAME} 首页">
  <img class="brand-mark" src="{root}assets/svg/brand-mark.svg" alt="" width="26" height="26">
  <span class="brand-word">{SITE_NAME}</span>
  <span class="brand-chip">16</span>
</a>"""


def header(active: str, root: str) -> str:
    def cur(k: str) -> str:
        return ' aria-current="page"' if k == active else ""

    nav = (f'<nav class="nav" aria-label="主导航">'
           f'<a href="{root}types.html"{cur("types")}>十六型</a>'
           f'<a href="{root}test.html"{cur("test")}>测试</a>'
           f'<a href="{root}method.html"{cur("method")}>方法论</a>'
           f'</nav>')
    menu = f"""<details class="menu">
  <summary>菜单</summary>
  <div class="menu-panel">
    <a href="{root}index.html"{cur("home")}>首页</a>
    <a href="{root}types.html"{cur("types")}>十六型</a>
    <a href="{root}test.html"{cur("test")}>测试</a>
    <a href="{root}method.html"{cur("method")}>方法论</a>
    <a class="btn btn-primary btn-sm" href="{root}test.html">开始测试</a>
  </div>
</details>"""
    return f"""<header class="site-header">
  <div class="header-inner">
    {brand(root)}
    {nav}
    <div class="header-actions">
      <a class="btn btn-primary btn-sm" href="{root}test.html">开始测试</a>
      {menu}
    </div>
  </div>
</header>
"""


def footer(root: str) -> str:
    return f"""<footer class="site-footer">
  <div class="container">
    <div class="footer-main">
      <div class="footer-brand">
        {brand(root)}
        <p>一个能离线读完的十六型人格图鉴。类型描述取自公开存档，测试用公开量表，全站不联网。</p>
      </div>
      <div class="footer-col">
        <h4>目录</h4>
        <ul>
          <li><a href="{root}index.html">首页</a></li>
          <li><a href="{root}types.html">十六型</a></li>
          <li><a href="{root}test.html">测试</a></li>
          <li><a href="{root}method.html">方法论</a></li>
        </ul>
      </div>
      <div class="footer-col">
        <h4>关于</h4>
        <ul>
          <li><a href="{root}method.html#origin">内容来源</a></li>
          <li><a href="{root}method.html#license">许可与署名</a></li>
          <li><a href="{root}method.html#limits">局限与免责</a></li>
          <li><a href="{root}method.html#tech">技术说明</a></li>
        </ul>
      </div>
      <div class="footer-col">
        <h4>许可</h4>
        <ul>
          <li><span>OEJTS 1.2 · CC BY-NC-SA 4.0</span></li>
          <li><span>IPIP · 公有领域</span></li>
          <li><span>字体 · SIL OFL 1.1</span></li>
          <li><span>GSAP 3.13 · 标准许可</span></li>
          <li><span>类型描述 · 非官方衍生</span></li>
        </ul>
      </div>
    </div>
    <div class="footer-legal">
      <p>本站为非官方衍生作品。十六型人格的类型描述来自 16personalities.com（NERIS Analytics Limited），本站与其没有隶属关系，也未获得其授权或背书；不使用其商标、插画、动画与字体。</p>
      <p>本站不提供心理诊断、医疗建议或人格评测服务。测试结果仅供自我探索参考，不构成任何专业意见。</p>
      <p>全站离线运行：不发起网络请求、不采集任何数据、不使用 cookie。测试历史只写在你自己的浏览器里（localStorage），可以随时删除。© 2026 {SITE_NAME}</p>
    </div>
  </div>
</footer>
"""


def tail(root: str, extra_js: str = "") -> str:
    return f"""<script src="{root}assets/js/vendor/gsap.min.js" defer></script>
<script src="{root}assets/js/vendor/ScrollTrigger.min.js" defer></script>
<script src="{root}assets/js/site.js" defer></script>
{extra_js}</body>
</html>
"""


def breadcrumb(items: list[tuple[str, str | None]]) -> str:
    """items: [(label, href or None)]，最后一项是当前页。"""
    parts = []
    for i, (label, href) in enumerate(items):
        if href:
            parts.append(f'<a href="{href}">{esc(label)}</a>')
        else:
            parts.append(f'<span aria-current="page">{esc(label)}</span>')
        if i < len(items) - 1:
            parts.append('<span class="sep" aria-hidden="true">/</span>')
    return '<nav class="breadcrumb" aria-label="面包屑">' + "".join(parts) + "</nav>"


def type_card(t: dict, root: str) -> str:
    return f"""<a class="type-card enter" data-tilt href="{root}type/{t['slug']}.html" style="--card-accent: var(--type-{t['slug']})">
  {glyph(t, root, 'card-glyph')}
  <div class="code">{t['code']}</div>
  <div class="name">{esc(t['name_zh'])} · {esc(t['nickname_en'])}</div>
  <div class="tagline">{esc(strip_name_prefix(t['tagline_zh'], t['name_zh']))}</div>
  <span class="arrow" aria-hidden="true">→</span>
</a>"""


def strip_name_prefix(tagline: str, name: str) -> str:
    """中文标语原文以类型名开头（"架构师富有想象力…"）。卡片里已经有名字，
    这里只裁掉重复的前缀；完整原句保留在详情页 meta。"""
    if tagline.startswith(name):
        return tagline[len(name):].lstrip("，, ")
    return tagline


GLYPH_SRC = ROOT / "build" / "assets" / "svg" / "type"
_GLYPH_CACHE: dict[str, str] = {}


def glyph_markup(slug: str) -> str:
    """把类型 SVG 读成内联标记：<img> 里的 currentColor 会变黑，mask 的相对 url 又会被解析到
    CSS 目录下；内联是唯一能同时保持「颜色吃 CSS 变量」和「相对路径安全」的做法。"""
    if slug not in _GLYPH_CACHE:
        raw = io.open(GLYPH_SRC / f"{slug}.svg", encoding="utf-8").read()
        raw = re.sub(r"<\?xml[^>]*\?>\s*", "", raw)
        raw = re.sub(r'\srole="img"|\saria-label="[^"]*"', "", raw)
        raw = raw.replace("<svg ", '<svg aria-hidden="true" focusable="false" ', 1)
        _GLYPH_CACHE[slug] = re.sub(r"\n\s*", "", raw).strip()
    return _GLYPH_CACHE[slug]


def glyph(t: dict, root: str, cls: str = "") -> str:
    c = f'glyph {cls}'.strip()
    return f'<span class="{c}">{glyph_markup(t["slug"])}</span>'


def render_blocks(blocks: list[dict]) -> str:
    out = []
    for b in blocks:
        kind = b["type"]
        if kind == "p":
            out.append(f"<p>{esc(b['text'])}</p>")
        elif kind == "h2":
            out.append(f"<h3>{esc(b['text'])}</h3>")
        elif kind == "list":
            tag = "ol" if b.get("ordered") else "ul"
            items = "".join(f"<li>{esc(x)}</li>" for x in b["items"])
            out.append(f"<{tag}>{items}</{tag}>")
        elif kind == "quote":
            by = b.get("by")
            cite = f"<cite>{esc(by)}</cite>" if by else ""
            out.append(f"<blockquote><p>{esc(b['text'])}</p>{cite}</blockquote>")
        elif kind == "pullquote":
            out.append(f'<aside class="pullquote">{esc(b["text"])}</aside>')
        else:
            raise ValueError("未知内容块类型：%s" % kind)
    return "\n      ".join(out)


# ── 首页 ──────────────────────────────────────────────────────────────────
def page_index() -> str:
    hero_t = TYPE_BY_CODE["INTJ"]
    hero_doc = TYPE_FILES["INTJ"]
    hero_chars = sum(s["char_count"] for s in hero_doc["sections"])
    letters = "".join(f'<span class="chip"><b>{esc(L["letter"])}</b>{esc(L["label_zh"])}</span>'
                      for L in hero_t["letters"])

    features = [
        ("四组角色", "分析家、外交家、守护者、探险家——四种观察世界的角度，各自四种类型。"),
        ("八个板块", "每一型都从引言写到结语：优势、恋爱、友谊、父母、职业、职场。"),
        ("32 题量表", "OEJTS 1.2 的五点量表，所选即所算，全部在本机完成。"),
        ("全部离线", "不联网、不采集、不落盘。断网、换台机器，内容照样读得完。"),
    ]
    feat_html = "".join(
        f"""<div class="card enter" data-tilt>
      <div class="card-icon" aria-hidden="true">{icon}</div>
      <h3>{esc(t)}</h3>
      <p>{esc(d)}</p>
    </div>""" for (t, d), icon in zip(features, ICONS))

    groups = []
    for role in ROLES:
        members = [TYPE_BY_CODE[c] for c in ORDER if TYPE_BY_CODE[c]["role"] == role["key"]]
        cards = "".join(type_card(m, "") for m in members)
        groups.append(f"""<div class="role-group">
    <div class="role-head">
      <span class="role-line" style="--role-color: var(--role-{role['key']})" aria-hidden="true"></span>
      <h3>{esc(role['name_zh'])}</h3>
      <span class="en">{esc(role['name_en'])}</span>
      <span class="count">04</span>
    </div>
    <div class="type-grid" data-stagger>{cards}</div>
  </div>""")

    first = QUIZ_DOC["items"][0]
    scale = "".join(f'<label><input type="radio" name="demo" value="{v}" disabled><span class="dot"></span></label>'
                    for v in range(1, 6))

    axis_rows = "".join(
        f"""<div class="axis-row">
      <div class="axis-name"><span class="zh">{esc(AXIS_NAME_ZH[key])}</span><span class="en">{esc(AXIS_NAME_EN[key])}</span></div>
      <div class="axis-poles"><span class="pole">{esc(la)} {esc(a)}</span><span class="arrow" aria-hidden="true"></span><span class="pole">{esc(lb)} {esc(b)}</span></div>
      <p class="axis-desc">{esc(desc)}</p>
    </div>""" for key, a, la, b, lb, desc in AXIS_ROW)

    return head(f"{SITE_NAME}｜{SITE_TAGLINE}", "十六型人格图谱：十六型、八个生活板块、一套可离线的五点量表测试。", "") + \
        header("home", "") + f"""<main id="main">
<section class="hero">
  <div class="hero-bg" data-hero-bg aria-hidden="true">
    <img src="assets/img/starfield-2048.webp"
srcset="assets/img/starfield-1024.webp 1024w, assets/img/starfield-2048.webp 2048w"
sizes="100vw" alt="" width="2048" height="1152" decoding="async" fetchpriority="high">
    <div class="hero-mask"></div>
  </div>
  <div class="hero-inner">
    <div data-hero-copy>
      <span class="hero-badge">16 types · 8 sections</span>
      <h1 class="ds-text-hero">十六型<br>人格图谱</h1>
      <p class="hero-sub">从四组角色到八个人生板块，把十六型人格整理成一份能一口气读完、也能随手查的图鉴。</p>
      <div class="hero-cta">
        <a class="btn btn-primary" href="test.html">开始测试</a>
        <a class="btn btn-secondary" href="types.html">浏览十六型</a>
      </div>
    </div>
    <div class="window" data-tilt data-hero-window>
      <div class="window-bar" aria-hidden="true">
        <span class="window-dot r"></span><span class="window-dot y"></span><span class="window-dot g"></span>
        <span class="window-title">type / intj</span>
      </div>
      <div class="window-body">
        <div class="window-code">{hero_t['code']}</div>
        <div class="window-name">{esc(hero_t['name_zh'])} · {esc(hero_t['nickname_en'])}</div>
        <div class="window-letters">{letters}</div>
        <div class="window-meta">
          <span>{esc(hero_t['role_name_zh'])}</span>
          <span>8 个板块</span>
          <span>约 {wan(hero_chars)}</span>
          <span>阅读约 {read_minutes(hero_chars)} 分钟</span>
        </div>
      </div>
    </div>
  </div>
</section>

<section class="section">
  <div class="container">
    <div class="section-head">
      <h2>一套框架，读懂十六种人格</h2>
    </div>
    <div class="feature-grid" data-stagger>{feat_html}
    </div>
  </div>
</section>

<section class="section-tight">
  <div class="container">
    <div class="section-head">
      <h2>十六型图谱</h2>
      <a class="more" href="types.html">查看全部 →</a>
    </div>
    {''.join(groups)}
  </div>
</section>

<section class="section-tight">
  <div class="container">
    <div class="section-head">
      <h2>先测一次，再读一型</h2>
      <a class="more" href="test.html">开始 32 题 →</a>
    </div>
    <div class="quiz" style="max-width:640px">
      <fieldset class="q">
        <div class="q-head"><span class="q-index">第 1 题</span><span class="q-axis">{esc(first['axis'])}</span></div>
        <legend class="visually-hidden">第 1 题：{esc(first['left_zh'])} 还是 {esc(first['right_zh'])}</legend>
        <div class="q-pair">
          <div class="q-side"><span class="zh">{esc(first['left_zh'])}</span><span class="en">{esc(first['left_en'])}</span></div>
          <span class="q-vs" aria-hidden="true">or</span>
          <div class="q-side"><span class="zh">{esc(first['right_zh'])}</span><span class="en">{esc(first['right_en'])}</span></div>
        </div>
        <div class="scale">{scale}</div>
        <div class="scale-legend"><span>完全偏左</span><span>两者皆可</span><span>完全偏右</span></div>
      </fieldset>
      <p class="q-echo">这是第 1 题的原样呈现。真实测试里，一次只出现一题。</p>
    </div>
  </div>
</section>

<section class="section-tight">
  <div class="container">
    <div class="section-head"><h2>理论速查</h2></div>
    <div class="axis-table" data-stagger>{axis_rows}
    </div>
  </div>
</section>

<section class="section">
  <div class="container" style="text-align:center">
    <h2 class="ds-text-heading2" style="margin-bottom:var(--ds-space-3)">十六种人格，总有一种像你</h2>
    <p class="ds-text-body" style="color:var(--ds-color-text-description);margin-bottom:var(--ds-space-6)">32 道题，大约 6 分钟。答完就能直接跳到对应类型的完整解读。</p>
    <div class="hero-cta" style="justify-content:center">
      <a class="btn btn-primary" href="test.html">开始测试</a>
      <a class="btn btn-secondary" href="types.html">浏览十六型</a>
    </div>
  </div>
</section>
</main>
""" + footer("") + tail("")


ICONS = [
    '<svg width="20" height="20" viewBox="0 0 20 20" fill="none" stroke="currentColor" stroke-width="1.4"><circle cx="5" cy="5" r="2.2"/><circle cx="15" cy="5" r="2.2"/><circle cx="5" cy="15" r="2.2"/><circle cx="15" cy="15" r="2.2"/></svg>',
    '<svg width="20" height="20" viewBox="0 0 20 20" fill="none" stroke="currentColor" stroke-width="1.4"><path d="M3 5h14M3 10h14M3 15h9"/></svg>',
    '<svg width="20" height="20" viewBox="0 0 20 20" fill="none" stroke="currentColor" stroke-width="1.4"><rect x="2.5" y="4" width="15" height="12" rx="2"/><path d="M6 10l2.5 2.5L14 7.5"/></svg>',
    '<svg width="20" height="20" viewBox="0 0 20 20" fill="none" stroke="currentColor" stroke-width="1.4"><path d="M10 2.5v15M2.5 10h15"/><circle cx="10" cy="10" r="7.5"/></svg>',
]


# ── 总览 ──────────────────────────────────────────────────────────────────
def page_types() -> str:
    anchors = "".join(
        f'<a class="chip" href="#role-{r["key"]}"><span class="role-dot" style="--role-color: var(--role-{r["key"]})" aria-hidden="true"></span>{esc(r["name_zh"])} 4</a>'
        for r in ROLES)
    blocks = []
    for r in ROLES:
        members = [TYPE_BY_CODE[c] for c in ORDER if TYPE_BY_CODE[c]["role"] == r["key"]]
        cards = "".join(type_card(m, "") for m in members)
        blocks.append(f"""<section class="role-group" id="role-{r['key']}">
  <div class="role-head">
    <span class="role-line" style="--role-color: var(--role-{r['key']})" aria-hidden="true"></span>
    <h2 style="font-size:var(--ds-text-h3);font-weight:var(--ds-weight-medium)">{esc(r['name_zh'])}</h2>
    <span class="en">{esc(r['name_en'])}</span>
    <span class="count">04 / 16</span>
  </div>
  <p class="role-note">{esc(ROLE_NOTE[r['key']])}</p>
  <div class="type-grid" data-stagger>{cards}</div>
</section>""")

    return head(f"十六型人格图谱｜{SITE_NAME}",
                "四种角色、十六种组合。每一型八个板块，从引言到结语的完整解读。", "") + \
        header("types", "") + f"""<main id="main">
<div class="container">
  {breadcrumb([('首页', 'index.html'), ('十六型', None)])}
  <div class="test-head">
    <h1 class="ds-text-heading1">十六型人格图谱</h1>
    <p class="hero-sub" style="margin-bottom:var(--ds-space-5)">四种角色，十六种组合。点击任意一型进入完整解读——每一型八个板块，约 2 万到 3 万字符。</p>
    <div class="chips">{anchors}</div>
  </div>
  <div style="padding:var(--ds-space-6) 0 var(--ds-space-9)">
  {''.join(blocks)}
  </div>
</div>
</main>
""" + footer("") + tail("")


# ── 类型详情 ──────────────────────────────────────────────────────────────
def page_type(code: str) -> str:
    t = TYPE_BY_CODE[code]
    doc = TYPE_FILES[code]
    chars = sum(s["char_count"] for s in doc["sections"])
    root = "../"

    # 中文引言：存档原文，四段小标题
    intro_parts = []
    for s in doc["intro_zh"]["sections"]:
        if s.get("kind") == "lead":
            continue
        body = "".join(f"<p>{esc(b['text'])}</p>" for b in s["blocks"] if b["type"] == "p")
        if body:
            intro_parts.append(f'<div class="intro-item"><h3>{esc(s.get("heading") or "")}</h3>{body}</div>')

    # 目录
    toc_items = []
    for i, sec in enumerate(doc["sections"], 1):
        key = sec["key"]
        zh = SECTIONS_META[key]["title_zh"]
        toc_items.append(f'<li><a href="#s-{key}"><span class="num">{i:02d}</span>{esc(zh)}</a></li>')
    toc_html = ('<nav class="toc" aria-label="本页目录" data-toc><div class="toc-inner">'
                '<div class="toc-title">本页目录</div><ol>' + "".join(toc_items) + '</ol>'
                '<button class="btn btn-secondary btn-sm toc-toggle" type="button" data-zh-toggle aria-pressed="false" hidden>中文速览</button>'
                '</div></nav>')
    chips_html = ('<nav class="toc-chips" aria-label="板块跳转" data-toc-chips><ul>'
                  + "".join(f'<li><a href="#s-{s["key"]}">{esc(SECTIONS_META[s["key"]]["title_zh"])}</a></li>'
                            for s in doc["sections"])
                  + "</ul></nav>")

    # 8 个板块
    secs = []
    for i, sec in enumerate(doc["sections"], 1):
        key = sec["key"]
        zh = SECTIONS_META[key]["title_zh"]
        lead_zh = ZH["leads"].get(code, {}).get(key, sec.get("lead_zh", ""))
        body = render_blocks(sec["blocks"])
        secs.append(f"""<section class="sec" id="s-{key}">
  <div class="sec-head">
    <span class="sec-num">{i:02d}</span>
    <h2 class="sec-title"><span class="zh">{esc(zh)}</span><span class="en">{esc(sec['title_en'])}</span></h2>
  </div>
  <div class="prose" data-zh-only="false">
    <div class="prose-lead">{esc(lead_zh)}</div>
    <div class="prose-en">
      {body}
    </div>
  </div>
  <a class="sec-top" href="#main">↑ 回到目录</a>
</section>""")

    # 相近类型 + 上一/下一型
    siblings = [TYPE_BY_CODE[c] for c in ORDER if TYPE_BY_CODE[c]["role"] == t["role"] and c != code]
    sib_cards = "".join(type_card(s, root) for s in siblings)
    idx = ORDER.index(code)
    prev_code = ORDER[idx - 1] if idx > 0 else ORDER[-1]
    next_code = ORDER[idx + 1] if idx < len(ORDER) - 1 else ORDER[0]
    prev_t, next_t = TYPE_BY_CODE[prev_code], TYPE_BY_CODE[next_code]

    letters = "".join(f'<span class="chip"><b>{esc(L["letter"])}</b>{esc(L["label_zh"])}</span>'
                      for L in t["letters"])

    return head(f"{code} {t['name_zh']} · {t['nickname_en']}｜{SITE_NAME}",
                f"{code}（{t['name_zh']}）的完整解读：优势与劣势、恋爱、友谊、为人父母、职业路径、职场习惯与结语。",
                root) + \
        header("types", root) + f"""<main id="main">
<div class="container">
  {breadcrumb([('首页', root + 'index.html'), ('十六型', root + 'types.html'), (t['role_name_zh'], root + 'types.html#role-' + t['role']), (code, None)])}
  <div class="type-hero" style="--card-accent: var(--type-{t['slug']});--prose-accent: var(--type-{t['slug']})">
    <div class="type-hero-inner">
      <div>
        <div class="code">{t['code']}</div>
        <div class="names"><span class="name-zh">{esc(t['name_zh'])}</span><span class="name-en">{esc(t['nickname_en'])}</span></div>
        <p class="tagline">{esc(t['tagline_zh'])}</p>
        <div class="chips">{letters}</div>
        <div class="type-meta">
          <span>{esc(t['role_name_zh'])} {esc(t['role_name_en'])}</span>
          <span>8 个板块</span>
          <span>约 {wan(chars)}</span>
          <span>阅读约 {read_minutes(chars)} 分钟</span>
        </div>
      </div>
      {glyph(t, root, 'glyph')}
    </div>
  </div>

  <div class="intro-block">
    <h2>中文导读</h2>
    <div class="intro-cols">
      {''.join(intro_parts)}
    </div>
    <p class="ds-text-sm" style="margin-top:var(--ds-space-4)">以上为存档中文站原文。板块标题、中文要点为本项目译文，正文保留英文原文。</p>
  </div>

  {chips_html}
  <div class="doc-layout">
    {toc_html}
    <div class="doc-main">
      {''.join(secs)}
      <div class="pager">
        <a href="{root}type/{prev_t['slug']}.html"><span class="dir">← 上一型</span><span class="who">{prev_t['code']} {esc(prev_t['name_zh'])}</span></a>
        <a class="next" href="{root}type/{next_t['slug']}.html"><span class="dir">下一型 →</span><span class="who">{next_t['code']} {esc(next_t['name_zh'])}</span></a>
      </div>
    </div>
  </div>

  <section style="padding-bottom:var(--ds-space-9)">
    <div class="section-head"><h2 style="font-size:var(--ds-text-h3);font-weight:var(--ds-weight-medium)">同为{esc(t['role_name_zh'])}的其他三型</h2></div>
    <div class="type-grid">{sib_cards}</div>
  </section>
</div>
</main>
""" + footer(root) + tail(root)


# ── 测试 ──────────────────────────────────────────────────────────────────
def page_test() -> str:
    items = QUIZ_DOC["items"]
    axis_name = {a["key"]: a["name_zh"] for a in AXIS_META}

    fields = []
    for i, it in enumerate(items, 1):
        key = it["axis"]
        radios = "".join(
            f'<label><input type="radio" name="{it["id"]}" value="{v}" '
            f'aria-label="{attr(READ_LABEL[v])}"><span class="dot"></span></label>'
            for v in range(1, 6))
        legend_text = f'第 {i} 题：{it["left_zh"]} 还是 {it["right_zh"]}'
        legend = f'<legend class="visually-hidden">{esc(legend_text)}</legend>' if i > 1 else ""
        fields.append(f"""<fieldset class="q" id="q-{it['id']}">
  <div class="q-head"><span class="q-index">{i:02d} / 32</span><span class="q-axis" title="{esc(axis_name[key])}">{esc(key)}</span></div>
  {legend}
  <div class="q-pair">
    <div class="q-side"><span class="zh">{esc(it['left_zh'])}</span><span class="en">{esc(it['left_en'])}</span></div>
    <span class="q-vs" aria-hidden="true">or</span>
    <div class="q-side"><span class="zh">{esc(it['right_zh'])}</span><span class="en">{esc(it['right_en'])}</span></div>
  </div>
  <div class="scale">{radios}</div>
  <div class="scale-legend"><span>完全偏左</span><span>两者皆可</span><span>完全偏右</span></div>
  <div class="q-echo"></div>
</fieldset>""")

    jump = "".join(f'<button type="button" data-idx="{i}" aria-label="跳到第 {i} 题">{i}</button>'
                   for i in range(1, len(items) + 1))

    payload = {
        "items": [{k: it[k] for k in ("id", "axis", "left_zh", "left_en", "right_zh", "right_en")}
                  for it in items],
        "scoring": {k: QUIZ_DOC["scoring"][k] for k in ("axes", "equations", "range", "midpoint")},
        "types": {t["code"]: {
            "code": t["code"],
            "name_zh": t["name_zh"],
            "nickname_en": t["nickname_en"],
            "role_name_zh": t["role_name_zh"],
            "tagline": strip_name_prefix(t["tagline_zh"], t["name_zh"]),
            "accent": "--type-" + t["slug"],
            "href": "type/" + t["slug"] + ".html",
            "glyph": glyph_markup(t["slug"]),
        } for t in TYPES},
        # 八个字母的中文释义（内向/外向…），报告与卡片里逐维标注用
        "letter_labels": {L["letter"]: L["label_zh"] for t in TYPES for L in t["letters"]},
        "site_name": SITE_NAME,
    }
    payload_json = json.dumps(payload, ensure_ascii=False, separators=(",", ":"))

    return head(f"十六型简版测试｜{SITE_NAME}",
                "32 道五点量表题，约 6 分钟，本机计分。题目来自 OEJTS 1.2。", "") + \
        header("test", "") + f"""<main id="main">
<div class="container">
  {breadcrumb([('首页', 'index.html'), ('测试', None)])}
  <div class="test-head">
    <h1 class="ds-text-heading1">十六型简版测试</h1>
    <div class="test-meta">
      <span>32 题</span><span>五点量表</span><span>约 6 分钟</span><span>本机计分</span><span>本机保存，不上传</span>
    </div>
    <p class="test-note">题目来自 OEJTS 1.2（Open Extended Jungian Type Scales，CC BY-NC-SA 4.0）。每题给出一对短语，你只需选自己更接近的一端。这不是临床工具，不构成诊断，详见<a href="method.html">方法论</a>。</p>
  </div>

  <div class="start-card card" id="start-card">
    <h2>准备好了就开始</h2>
    <p>一次一题，选完自动进入下一题；想回改随时点上一题或下面的题号。</p>
    <button class="btn btn-primary" type="button" id="btn-start">开始答题</button>
    <a class="start-history" id="start-history" href="#history" hidden>查看测试历史（<span id="history-count">0</span> 条）</a>
    <noscript><p class="ds-text-sm" style="margin-top:var(--ds-space-4)">你的浏览器禁用了 JavaScript：结果计算不可用，但下面 32 道题仍可正常阅读与作答。你也可以直接<a href="types.html">浏览十六型</a>。</p></noscript>
  </div>

  <div id="axis-progress" class="axis-progress" aria-live="polite"></div>

  <div id="quiz-wrap">
    <div class="quiz" id="quiz">
      {''.join(fields)}
    </div>
    <div class="qbar">
      <button class="btn btn-secondary btn-sm" type="button" id="btn-prev">← 上一题</button>
      <span class="qbar-hint" id="qbar-hint"></span>
      <span class="spacer"></span>
      <button class="btn btn-primary btn-sm" type="button" id="btn-next">下一题 →</button>
    </div>
    <div class="jump" id="jump" role="group" aria-label="题号跳转"></div>
  </div>

  <div id="result" class="result" hidden></div>

  <section class="history" id="history" aria-labelledby="history-title" hidden>
    <div class="history-head">
      <h2 id="history-title">测试历史</h2>
      <span class="history-hint">最多留 20 条，只存在这台设备的浏览器里，不上传</span>
    </div>
    <ol class="history-list" id="history-list"></ol>
    <p class="history-empty" id="history-empty" hidden>这个浏览器不允许本地存储（可能是隐私模式），所以历史记录不可用。测试本身照常可以做。</p>
    <div class="history-foot" id="history-foot" hidden>
      <button class="btn btn-ghost btn-sm" type="button" id="btn-clear-history">清除全部记录</button>
    </div>
  </section>
</div>
</main>
<script type="application/json" id="quiz-data">{payload_json}</script>
""" + footer("") + tail("", '<script src="assets/js/quiz.js" defer></script>\n')


READ_LABEL = {1: "完全偏左", 2: "偏左", 3: "两者皆可", 4: "偏右", 5: "完全偏右"}


# ── 方法论 ────────────────────────────────────────────────────────────────
def page_method() -> str:
    eq = QUIZ_DOC["scoring"]["equations"]
    eq_block = "\n".join(f"{k}  {eq[k]}" for k in ("EI", "SN", "TF", "JP"))
    rng = QUIZ_DOC["scoring"]["range"]
    mid = QUIZ_DOC["scoring"]["midpoint"]

    return head(f"方法论与来源｜{SITE_NAME}",
                "这个站点是什么、内容从哪来、测试怎么算分、许可与免责。", "") + \
        header("method", "") + f"""<main id="main">
<div class="container">
  {breadcrumb([('首页', 'index.html'), ('方法论', None)])}
  <div class="test-head">
    <h1 class="ds-text-heading1">方法论与来源</h1>
    <p class="hero-sub" style="margin-bottom:0">这个站点做什么、不做什么，内容与题目各从哪来，分数怎么算。</p>
  </div>

  <article class="doc-article" style="padding:var(--ds-space-6) 0 var(--ds-space-9)">
    <h2 id="what">一、这个站点是什么</h2>
    <div class="prose">
      <p>这是一份十六型人格的图鉴：十六个类型，每一型八个板块，从引言、优势与劣势，一路写到恋爱、友谊、为人父母、职业路径、职场习惯和结语。它同时也带一个 32 题的简版测试，答完可以直接跳到对应类型的解读。</p>
      <p>它不是一个账号系统，不是在线服务，也不是心理测量工具。整站是一个静态文件夹，双击就能打开；打包成 exe 之后同样离线运行，不发起任何网络请求。</p>
      <p>它的目标很朴素：让你在不被广告和弹窗打断的情况下，把一种人格类型从头读到尾。</p>
    </div>

    <h2 id="origin">二、内容从哪来</h2>
    <div class="prose">
      <p>十六型的类型描述来自 16personalities.com（NERIS Analytics Limited）的公开页面。本站抓取并保存了英文站的类型页与八个子页，抽取正文后重新排版，删去了导航、广告与付费引导，保留全部实质内容。</p>
      <p>中文部分只保留三样：类型名、中文标语、以及类型主页的中文引言四段——这些都来自对方的中文站原文。八个板块的中文标题与一句话要点是本项目自己译的，逐条对应英文正文的首句，不新增事实；正文一律保留英文原文，不做批量机器翻译。</p>
      <p>这样处理的原因很简单：中文站本身只有类型主页的引言论，八个子页在中文站是空的。与其把四万字英文硬译成读起来别扭的中文，不如让中文承担"看懂大意"和"找到重点"，英文承担"读细节"。</p>
    </div>

    <h2 id="model">三、四个维度，与五维模型的关系</h2>
    <div class="prose">
      <p>本站用的是四组二分维度：能量方向（E/I）、信息获取（S/N）、决策方式（T/F）、生活方式（J/P）。十六型就是这四组二选一的组合。</p>
      <p>需要说明的是，存档原文用的是五维模型，第五维是"身份"（Identity），表现为类型后面那个 -A 或 -T 后缀（Assertive 坚决型 / Turbulent 动荡型）。本站不测量这一维，因此页面上不呈现它，中文标语也不带这个后缀。</p>
      <p>换句话说：这里讲的是"你是哪一型"，不讲"你有多坚决或多动荡"。少一维，换来的是页面干净、结论明确。</p>
    </div>

    <h2 id="score">四、测试怎么算分</h2>
    <div class="prose">
      <p>32 道题来自 OEJTS 1.2。每题给出一对短语，五个选项从"完全偏左"到"完全偏右"，中间是"两者皆可"，记 1 到 5 分。每道题只归入一个维度，四个维度各 8 题。</p>
      <p>每个维度按官方给定的方程求和，正负号决定该题偏向哪一端：</p>
      <pre><code>{esc(eq_block)}</code></pre>
      <p>每个维度的原始分落在 {rng[0]} 到 {rng[1]} 之间，中点 {mid}。高于 {mid} 取该维度的高极，否则取低极——这正是官方"more than 24"的措辞。四个字母拼起来，就是你的类型码。全部 32 题都选"两者皆可"时，四个维度会精确落在 {mid}，这是校验方程没有错位的方法。</p>
      <p>计分在浏览器里完成，题目数据随页面一起下发，没有请求，也没有服务端。每次做完测试，结果会以 32 个作答值加四个维度分数的形式写进你浏览器的 localStorage（键名 <code>wkx2mbti.history.v1</code>，最多保留 20 条），用来支撑「测试历史」；它不离开这台设备，可以在测试页上逐条删除或一键清空。答题过程中的答案只活在内存里，刷新即清空。</p>
    </div>

    <h2 id="license">五、许可与署名</h2>
    <div class="prose">
      <p>本站使用的每一份外部材料都有明确许可，逐项列出：</p>
    </div>
    <dl>
      <dt>OEJTS 1.2 题项</dt>
      <dd>CC BY-NC-SA 4.0。要求署名、不得商用、衍生作品沿用同一许可。本站为非商业的个人项目，题目原样使用、未改措辞；中文译文为本项目新译。</dd>
      <dt>IPIP / Mini-IPIP</dt>
      <dd>公有领域，可自由复制、修改与商用。本站未使用该量表，仅在题库文档中保留备查。</dd>
      <dt>字体（DM Sans / Host Grotesk / Fragment Mono / Montserrat）</dt>
      <dd>SIL Open Font License 1.1，允许嵌入与再分发。四个字族的许可原文随站点一同提供，位于 assets/fonts/ 目录。</dd>
      <dt>GSAP 3.13.0 + ScrollTrigger（动效库）</dt>
      <dd>GreenSock 标准"无收费"许可：自 3.13 起（被 Webflow 收购后）包括 ScrollTrigger 在内的全部插件对任何项目免费，允许随站点再分发。许可以本地文件形式提供，位于 assets/js/vendor/LICENSE-GSAP.txt。本站未使用任何 Club 付费插件。</dd>
      <dt>类型描述文本</dt>
      <dd>来自 16personalities.com，版权归 NERIS Analytics Limited。本站为非官方衍生作品，与其没有隶属关系，未获授权或背书，不使用其商标、插画、动画与字体。若权利人提出异议，相关内容将下架。</dd>
    </dl>

    <h2 id="limits">六、局限与免责</h2>
    <div class="prose">
      <p>这不是心理诊断，也不是心理测量工具。OEJTS 的作者本人就写明不提供任何可靠性或准确性保证；MBTI 与"十六型人格"这套框架在学术界的效度也一直有争议。请把它当成一面镜子，而不是一张判决书。</p>
      <p>类型描述是刻板印象的系统化整理：它描述某一群人的常见倾向，不能预测某一个具体的人。读到"不像自己"的段落，那很正常——十六型本来就只有十六个格子，装不下所有人。</p>
      <p>如果你正在经历持续的情绪困扰，这个站点帮不上忙，请找专业人士。</p>
    </div>

    <h2 id="tech">七、技术说明</h2>
    <div class="prose">
      <p>全站 21 个 HTML 页面，由 Python 脚本从结构化数据生成，没有前端框架、没有打包器、没有前端路由。所有链接与资源都是相对路径，因此放在任何目录、用任何方式打开都能工作。</p>
      <p>没有 CDN，没有远程字体，没有运行时请求，没有统计脚本。动效库 GSAP 与 ScrollTrigger 以本地文件形式随站点分发（assets/js/vendor/），同样不产生任何网络请求。禁用 JavaScript 之后，除"测试结果计算"与装饰性动效之外的一切功能照常可用：正文完整、目录可跳、菜单可开。</p>
      <p>图形全部自制：类型图形是按四个字母分层生成的几何图形；首页星空底图由 AI 生成后经本地调色压缩为两档 WebP（2048 / 1024 宽，合计约 461 KB），随站点一同分发；页面背景的星点是 Canvas 实时绘制的。没有任何一张素材来自第三方图库，也没有任何远程图片请求。</p>
    </div>
  </article>
</div>
</main>
""" + footer("") + tail("")


# ── 404 ───────────────────────────────────────────────────────────────────
def page_404() -> str:
    return head(f"页面不存在｜{SITE_NAME}", "这个页面不在图谱里。", "") + \
        header("", "") + f"""<main id="main">
<div class="container">
  <div class="err">
    <div class="err-card card">
      <div class="err-code">404</div>
      <p>这个页面不在图谱里。</p>
      <div class="err-actions">
        <a class="btn btn-primary" href="index.html">回首页</a>
        <a class="btn btn-secondary" href="types.html">浏览十六型</a>
      </div>
    </div>
  </div>
</div>
</main>
""" + footer("") + tail("")


# ── 输出 ──────────────────────────────────────────────────────────────────
def write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    io.open(path, "w", encoding="utf-8", newline="\n").write(text)


def build() -> list[Path]:
    if DIST.exists():
        # 预览用的本地服务器会把 cwd 压在 dist 上，Windows 释放句柄有延迟 —— 重试几次再放弃
        for attempt in range(6):
            try:
                shutil.rmtree(DIST)
                break
            except PermissionError:
                if attempt == 5:
                    raise
                time.sleep(0.4)
    written = []

    pages = {
        "index.html": page_index(),
        "types.html": page_types(),
        "test.html": page_test(),
        "method.html": page_method(),
        "404.html": page_404(),
    }
    for name, html_text in pages.items():
        p = DIST / name
        write(p, html_text)
        written.append(p)

    for code in ORDER:
        p = DIST / "type" / (TYPE_BY_CODE[code]["slug"] + ".html")
        write(p, page_type(code))
        written.append(p)

    # 资源：字体、CSS、JS、SVG 全量复制（预览图与构建期脚本不进 dist）
    SKIP_PARTS = {("preview",)}
    SKIP_FILES = {"README.md", "fetch_fonts.py", "fonts-manifest.json"}
    for src in sorted(ASSETS.rglob("*")):
        if not src.is_file():
            continue
        rel = src.relative_to(ASSETS)
        if rel.parts and rel.parts[0] in {"preview"}:
            continue
        if src.name in SKIP_FILES:
            continue
        dst = DIST / "assets" / rel
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, dst)

    # GitHub Pages 用：关掉 Jekyll，避免下划线开头的资源被吞；两种部署模式都兼容
    (DIST / ".nojekyll").write_bytes(b"")
    return written


# ── 自检 ──────────────────────────────────────────────────────────────────
FORBIDDEN = ["TODO", "FIXME", "示例", "占位", "待接入", "lorem"]
LINK_RE = re.compile(r'(?:href|src)="([^"]+)"')


def self_check() -> int:
    fails: list[str] = []
    notes: list[str] = []
    html_files = sorted(DIST.rglob("*.html"))
    print("=" * 70)
    print("1. 页面数量")
    print("   HTML %d 个（应为 21）" % len(html_files))
    if len(html_files) != 21:
        fails.append("HTML 数量不是 21")

    print("=" * 70)
    print("2. 禁用词（TODO / 示例 / 占位 / 待接入 / lorem）")
    for p in html_files + sorted((DIST / "assets" / "js").glob("*.js")):
        text = io.open(p, encoding="utf-8").read()
        hit = [w for w in FORBIDDEN if w in text]
        if hit:
            fails.append("%s 含 %s" % (p.relative_to(DIST), hit))
    if not fails or not any("含 [" in f for f in fails):
        print("   ✓ 全部页面干净")

    print("=" * 70)
    print("3. 外链 / 绝对路径 / 内联远程资源")
    for p in html_files:
        text = io.open(p, encoding="utf-8").read()
        for m in LINK_RE.finditer(text):
            u = m.group(1)
            if u.startswith(("http://", "https://", "//")):
                fails.append("%s 引用外链 %s" % (p.relative_to(DIST), u))
            if u.startswith("/"):
                fails.append("%s 使用绝对路径 %s" % (p.relative_to(DIST), u))
        if "fetch(" in text:
            fails.append("%s 含 fetch(" % p.relative_to(DIST))
    print("   ✓ 检查完毕（详见下方失败项）" if not fails else "   ✗ 见失败项")

    print("=" * 70)
    print("4. 死链检查（相对路径逐条解析）")
    dead = []
    for p in html_files:
        text = io.open(p, encoding="utf-8").read()
        for m in LINK_RE.finditer(text):
            u = m.group(1)
            if u.startswith(("#", "mailto:", "data:")):
                continue
            path = u.split("#")[0].split("?")[0]
            if not path:
                continue
            target = (p.parent / path).resolve()
            if not target.exists():
                dead.append("%s → %s" % (p.relative_to(DIST), u))
    print("   解析链接 %d 条，死链 %d 条" % (
        sum(len(LINK_RE.findall(io.open(p, encoding="utf-8").read())) for p in html_files), len(dead)))
    for d in dead[:20]:
        print("   ✗ %s" % d)
    if dead:
        fails.append("死链 %d 条" % len(dead))

    print("=" * 70)
    print("5. 无 JS 可读性（每个类型页必须含 8 个板块的完整正文）")
    for code in ORDER:
        slug = TYPE_BY_CODE[code]["slug"]
        p = DIST / "type" / (slug + ".html")
        text = io.open(p, encoding="utf-8").read()
        secs = text.count('<section class="sec"')
        blocks = text.count("<p>") + text.count("<li>") + text.count("<blockquote>") + text.count('class="pullquote"')
        doc = TYPE_FILES[code]
        expect_blocks = sum(len(s["blocks"]) for s in doc["sections"])
        ok = secs == 8 and blocks >= expect_blocks * 0.95
        if not ok:
            fails.append("%s 板块 %d / 块 %d（应 %d）" % (code, secs, blocks, expect_blocks))
    print("   %s" % ("✓ 16 个类型页均含 8 板块且块数匹配" if not any("板块" in f for f in fails) else "✗ 见失败项"))

    print("=" * 70)
    print("6. 计量")
    html_bytes = sum(p.stat().st_size for p in html_files)
    asset_bytes = sum(p.stat().st_size for p in (DIST / "assets").rglob("*") if p.is_file())
    print("   HTML 合计 %.1f KB" % (html_bytes / 1024))
    print("   资源合计 %.1f KB" % (asset_bytes / 1024))
    print("   dist 合计 %.2f MB" % ((html_bytes + asset_bytes) / 1024 / 1024))
    biggest = max(html_files, key=lambda p: p.stat().st_size)
    print("   最大页面 %s %.1f KB" % (biggest.relative_to(DIST), biggest.stat().st_size / 1024))

    print("=" * 70)
    if fails:
        print("失败 %d 项：" % len(fails))
        for f in fails:
            print("   ✗ %s" % f)
        return 1
    print("构建自检全部通过 ✅")
    return 0


def main() -> int:
    written = build()
    print("生成 %d 个 HTML → dist/" % len(written))
    if "--no-check" in sys.argv:
        return 0
    return self_check()


if __name__ == "__main__":
    sys.exit(main())
