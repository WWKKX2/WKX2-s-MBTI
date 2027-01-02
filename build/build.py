"""站点生成器（P6）。

读 content/*.json + quiz/oejts_items.json + quiz/ipip50_items.json + quiz/jungian8_items.json
+ quiz/jungian-functions/data/question-bank.json + quiz/jungian_k2c_zh.json
→ 渲染 26 个 HTML 到 dist/。纯标准库，无第三方依赖。

用法：
    python build/build.py             # 生成并自检
    python build/build.py --no-check  # 只生成

约定：
    · 本地资源与站内链接用相对路径，根页面无前缀，type/ 下统一 "../"；
      唯一外链例外是作者主页 https://wwkkx2.github.io（仅 <a> 点击跳转，不加载任何外部资源）
    · 颜色只出现在 tokens.css；页面只注入 --card-accent 变量
    · 禁用运行时 fetch：题库在构建期内联为 <script type="application/json">
"""

from __future__ import annotations

import html
import io
import json
import math
import random
import re
import shutil
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from minify import minify_css, minify_js
import pair_model

ROOT = Path(__file__).resolve().parent.parent
CONTENT = ROOT / "content"
QUIZ = ROOT / "quiz" / "oejts_items.json"
IPIP_QUIZ = ROOT / "quiz" / "ipip50_items.json"
JUNG_QUIZ = ROOT / "quiz" / "jungian8_items.json"
JUNG_BANK = ROOT / "quiz" / "jungian-functions" / "data" / "question-bank.json"
JUNG_K2C_ZH = ROOT / "quiz" / "jungian_k2c_zh.json"
ASSETS = ROOT / "build" / "assets"
DIST = ROOT / "dist"

SITE_NAME = "WKX2's MBTI"
SITE_TAGLINE = "十六型人格图谱"
AUTHOR_URL = "https://wwkkx2.github.io"
AUTHOR_HREFS = ("https://wwkkx2.github.io", "https://wwkkx2.github.io/")
ROOT_PAGES = [
    "index.html", "types.html", "functions.html", "functions-test.html",
    "functions-bank.html", "pair.html", "test.html", "archive.html",
    "method.html", "404.html",
]
PAIR_MODEL: dict | None = None


def get_pair_model() -> dict:
    global PAIR_MODEL
    if PAIR_MODEL is None:
        PAIR_MODEL = pair_model.load_model(ROOT)
    return PAIR_MODEL
GH_MARK_PATH = ("M12 .5C5.65.5.5 5.65.5 12c0 5.09 3.29 9.4 7.86 10.92.58.11.79-.25.79-.55 0-.27-.01-1.16-.02-2.1-3.2.7-3.88-.76-3.88-.76-.52-1.33-1.28-1.69-1.28-1.69-1.05-.71.08-.7.08-.7 1.16.08 1.77 1.19 1.77 1.19 1.03 1.76 2.7 1.25 3.35.96.1-.75.4-1.25.73-1.54-2.55-.29-5.24-1.28-5.24-5.68 0-1.26.45-2.28 1.19-3.09-.12-.29-.52-1.46.11-3.05 0 0 .97-.31 3.17 1.18a11 11 0 0 1 5.78 0c2.2-1.49 3.17-1.18 3.17-1.18.63 1.59.23 2.76.11 3.05.74.81 1.19 1.83 1.19 3.09 0 4.41-2.69 5.38-5.26 5.67.41.35.78 1.05.78 2.12 0 1.53-.01 2.76-.01 3.14 0 .3.2.66.8.55A11.51 11.51 0 0 0 23.5 12C23.5 5.65 18.35.5 12 .5Z")
GH_HOME_LINK = (f'<a class="gh-home" href="{AUTHOR_URL}" target="_blank" rel="noopener noreferrer" '
                f'title="GitHub 主页 · wwkkx2.github.io" aria-label="作者 GitHub 主页 wwkkx2.github.io（新标签页打开）">'
                f'<svg class="gh-home-icon" viewBox="0 0 24 24" fill="currentColor" aria-hidden="true"><path d="{GH_MARK_PATH}"/></svg>'
                f'<span class="gh-home-text">wwkkx2.github.io</span></a>')
GH_MENU_LINK = (f'<a class="gh-menu-link" href="{AUTHOR_URL}" target="_blank" rel="noopener noreferrer">'
                f'作者主页 · wwkkx2.github.io ↗</a>')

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
IPIP_DOC = json.loads(io.open(IPIP_QUIZ, encoding="utf-8").read())
JUNG_DOC = json.loads(io.open(JUNG_QUIZ, encoding="utf-8").read())
JUNG_BANK_DOC = json.loads(io.open(JUNG_BANK, encoding="utf-8").read())
JUNG_BANK_TESTS = {t["id"]: t for t in JUNG_BANK_DOC["tests"]}
JUNG_K2C_ZH_DOC = json.loads(io.open(JUNG_K2C_ZH, encoding="utf-8").read())
K2C_ZH = JUNG_K2C_ZH_DOC["translations"]
FUNCTIONS_DOC = json.loads(io.open(CONTENT / "functions.json", encoding="utf-8").read())
FUNCTIONS = FUNCTIONS_DOC["functions"]
FUNC_BY_ID = {f["id"]: f for f in FUNCTIONS}
TYPE_FUNCTIONS = json.loads(io.open(CONTENT / "type_functions.json", encoding="utf-8").read())
FUNC_POSITIONS = TYPE_FUNCTIONS["positions"]
FUNC_POS_NAME = {p["key"]: p["name_zh"] for p in FUNC_POSITIONS}
STACK_KEYS = ["dominant", "auxiliary", "tertiary", "inferior"]
SHADOW_KEYS = ["nemesis", "critic", "trickster", "demon"]
FUNC_GROUP_NAME = {g["key"]: g["name_zh"] for g in FUNCTIONS_DOC["groups"]}
FUNC_ATTITUDE_NAME = {a["key"]: a["name_zh"] for a in FUNCTIONS_DOC["attitudes"]}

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


# 页面转场：站内跳转后到达页在首帧前挂上 .pt-boot，由 transitions.css 的伪元素遮罩自动揭开；
# 2.5s 内的时间戳才生效，避开手动输入地址 / 强制刷新时残留的旧标记。
PT_BOOT_SCRIPT = (
    "<script>(function(){try{var pt=sessionStorage.getItem('wkx2mbti.pt');"
    "if(!pt){return;}sessionStorage.removeItem('wkx2mbti.pt');"
    "var d=Date.now()-(+pt||0);if(d>=0&&d<2500){document.documentElement.classList.add('pt-boot');}"
    "}catch(e){}})();</script>"
)


# ── 局部模板 ──────────────────────────────────────────────────────────────
def head(title: str, desc: str, root: str, extra: str = "") -> str:
    return f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(title)}</title>
<meta name="description" content="{attr(desc)}">
<meta name="color-scheme" content="dark light">
<script>try{{var t=localStorage.getItem('wkx2mbti.theme');document.documentElement.dataset.theme=(t==='light'||t==='dark')?t:'dark';}}catch(e){{document.documentElement.dataset.theme='dark';}}</script>
{PT_BOOT_SCRIPT}
<link rel="icon" href="{root}assets/svg/favicon.svg" type="image/svg+xml">
<link rel="stylesheet" href="{root}assets/css/app.min.css">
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
<div class="psyche-bg" aria-hidden="true">
  <div class="psyche-aurora pa1"></div>
  <div class="psyche-aurora pa2"></div>
  <div class="psyche-grid"></div>
  <svg class="psyche-constellation" viewBox="0 0 1600 1000" preserveAspectRatio="xMidYMid slice" fill="none" stroke="currentColor" stroke-width="1" aria-hidden="true" focusable="false"><g stroke-dasharray="3 6" opacity=".85"><path d="M96 196 164 248 232 182 304 258 384 206"/><path d="M1218 736 1310 812 1418 768M1310 812 1354 904"/><path d="M64 596 138 668 98 756"/></g><g stroke-dasharray="2 5" opacity=".7"><circle cx="232" cy="182" r="44"/><circle cx="1310" cy="812" r="124"/><circle cx="1354" cy="904" r="34"/><circle cx="138" cy="668" r="30"/></g><g class="pc-dots" stroke="none"><path d="M94 194h4v4h-4zM162 246h4v4h-4zM230 180h4v4h-4zM302 256h4v4h-4zM382 204h4v4h-4zM1216 734h4v4h-4zM1308 810h4v4h-4zM1416 766h4v4h-4zM1352 902h4v4h-4zM62 594h4v4h-4zM136 666h4v4h-4zM96 754h4v4h-4z"/></g></svg>
  <svg class="psyche-mandala" viewBox="0 0 900 900" fill="none" stroke="currentColor" stroke-width="1">
    <circle cx="450" cy="450" r="430" stroke-dasharray="2 10"/>
    <circle cx="450" cy="450" r="388"/>
    <circle cx="450" cy="450" r="360" stroke-dasharray="1 16"/>
    <circle cx="450" cy="450" r="270" opacity=".7"/>
    <circle cx="450" cy="450" r="176" stroke-dasharray="4 6"/>
    <circle cx="450" cy="450" r="72"/>
    <path d="M450 20v860M20 450h860M146 146l608 608M754 146 146 754" opacity=".6"/>
    <rect x="278" y="278" width="344" height="344" transform="rotate(45 450 450)"/>
    <rect x="278" y="278" width="344" height="344" opacity=".5"/>
    <path d="M450 90 810 450 450 810 90 450Z" opacity=".55"/>
    <path d="M450 176 724 450 450 724 176 450Z" opacity=".4"/>
    <g fill="currentColor" stroke="none">
      <circle cx="450" cy="90" r="5"/><circle cx="704.6" cy="195.4" r="5"/><circle cx="810" cy="450" r="5"/><circle cx="704.6" cy="704.6" r="5"/>
      <circle cx="450" cy="810" r="5"/><circle cx="195.4" cy="704.6" r="5"/><circle cx="90" cy="450" r="5"/><circle cx="195.4" cy="195.4" r="5"/>
      <circle cx="450" cy="274" r="3"/><circle cx="626" cy="450" r="3"/><circle cx="450" cy="626" r="3"/><circle cx="274" cy="450" r="3"/>
    </g>
    <circle cx="450" cy="450" r="10" fill="currentColor" stroke="none"/>
  </svg>
  <div class="psyche-grain"></div>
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
           f'<a href="{root}functions.html"{cur("functions")}>八维</a>'
           f'<a href="{root}test.html"{cur("test")}>测试</a>'
           f'<a href="{root}pair.html"{cur("pair")}>配对</a>'
           f'<a href="{root}archive.html"{cur("archive")}>档案</a>'
           f'<a href="{root}method.html"{cur("method")}>方法论</a>'
           f'</nav>')
    menu = f"""<details class="menu">
  <summary>菜单</summary>
  <div class="menu-panel">
    <a href="{root}index.html"{cur("home")}>首页</a>
    <a href="{root}types.html"{cur("types")}>十六型</a>
    <a href="{root}functions.html"{cur("functions")}>八维</a>
    <a href="{root}functions-test.html"{cur("functions-test")}>八维测试</a>
    <a href="{root}pair.html"{cur("pair")}>配对实验室</a>
    <a href="{root}test.html"{cur("test")}>测试</a>
    <a href="{root}archive.html"{cur("archive")}>本地档案</a>
    <a href="{root}method.html"{cur("method")}>方法论</a>
    {GH_MENU_LINK}
    <a class="btn btn-primary btn-sm" href="{root}test.html">开始测试</a>
  </div>
</details>"""
    return f"""<header class="site-header">
  <div class="header-inner">
    {brand(root)}
    {nav}
    <div class="header-actions">
      {GH_HOME_LINK}
      <button class="theme-toggle" type="button" data-theme-toggle aria-label="切换到亮色模式" title="切换到亮色模式" aria-pressed="false">
        <svg class="tt-icon tt-sun" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="12" cy="12" r="4"/><path d="M12 2.5v2.2M12 19.3v2.2M4.6 4.6l1.6 1.6M17.8 17.8l1.6 1.6M2.5 12h2.2M19.3 12h2.2M4.6 19.4l1.6-1.6M17.8 6.2l1.6-1.6"/></svg>
        <svg class="tt-icon tt-moon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M20.5 14.2A8.5 8.5 0 1 1 9.8 3.5a7 7 0 0 0 10.7 10.7Z"/></svg>
      </button>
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
        <p>一个能离线读完的十六型人格图鉴。类型描述取自公开存档，测试用公开量表；页面运行零外部请求。</p>
        <p class="footer-author">作者 GitHub 主页 · <a href="{AUTHOR_URL}" target="_blank" rel="noopener noreferrer">wwkkx2.github.io ↗</a></p>
      </div>
      <div class="footer-col">
        <h4>目录</h4>
        <ul>
          <li><a href="{root}index.html">首页</a></li>
          <li><a href="{root}types.html">十六型</a></li>
          <li><a href="{root}functions.html">荣格八维</a></li>
          <li><a href="{root}functions-test.html">八维测试</a></li>
          <li><a href="{root}pair.html">配对实验室</a></li>
          <li><a href="{root}test.html">测试</a></li>
          <li><a href="{root}archive.html">本地档案</a></li>
          <li><a href="{root}method.html">方法论</a></li>
        </ul>
      </div>
      <div class="footer-col">
        <h4>关于</h4>
        <ul>
          <li><a href="{root}method.html#origin">内容来源</a></li>
          <li><a href="{root}method.html#functions">八维与类型</a></li>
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
          <li><span>动效 · 原生零依赖</span></li>
          <li><span>类型描述 · 非官方衍生</span></li>
          <li><span>八维内容与自测 · 本项目原创</span></li>
        </ul>
      </div>
    </div>
    <div class="footer-legal">
      <p>本站为非官方衍生作品。十六型人格的类型描述来自 16personalities.com（NERIS Analytics Limited），本站与其没有隶属关系，也未获得其授权或背书；不使用其商标、插画、动画与字体。</p>
      <p>本站不提供心理诊断、医疗建议或人格评测服务。测试结果仅供自我探索参考，不构成任何专业意见。</p>
      <p>本站页面与资源全部本地加载：浏览与测试过程不发起任何外部请求、不采集数据、不使用 cookie（页眉 / 页脚的作者主页链接仅在你点击时在新标签页打开 wwkkx2.github.io）。测试历史只写在你自己的浏览器里（localStorage），可以随时删除。© 2026 {SITE_NAME}</p>
    </div>
  </div>
</footer>
"""


def tail(root: str, extra_js: str = "") -> str:
    return f"""<script src="{root}assets/js/site.js" defer></script>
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


FUNC_GLYPH_SRC = ROOT / "build" / "assets" / "svg" / "func"
_FUNC_GLYPH_CACHE: dict[str, str] = {}


def function_markup(fid: str) -> str:
    if fid not in _FUNC_GLYPH_CACHE:
        raw = io.open(FUNC_GLYPH_SRC / f"{fid.lower()}.svg", encoding="utf-8").read()
        raw = re.sub(r"<\?xml[^>]*\?>\s*", "", raw)
        raw = re.sub(r'\srole="img"|\saria-label="[^"]*"', "", raw)
        raw = raw.replace("<svg ", '<svg aria-hidden="true" focusable="false" ', 1)
        _FUNC_GLYPH_CACHE[fid] = re.sub(r"\n\s*", "", raw).strip()
    return _FUNC_GLYPH_CACHE[fid]


def function_glyph(fid: str, cls: str = "") -> str:
    c = f"fn-glyph {cls}".strip()
    return f'<span class="{c}">{function_markup(fid)}</span>'


def func_var(fid: str) -> str:
    return f'var({FUNC_BY_ID[fid]["color_token"]})'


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


# ── 首页 · 滚动叙事（P15：视差 / 滚动吸附 / 横向滚动）────────────────────────
def _px_pines(trees: list[tuple[float, float, float]]) -> str:
    """松树剪影路径：每棵两层叠三角，base 落在山脊线下沿，与山体同色自然融合。"""
    out = []
    for x, base, h in trees:
        out.append(
            "M%.0f %.0f L%.0f %.0f L%.0f %.0f Z M%.0f %.0f L%.0f %.0f L%.0f %.0f Z" % (
                x - 9, base, x, base - h, x + 9, base,
                x - 6, base - 16, x, base - h - 14, x + 6, base - 16))
    return "".join(out)


def _px_star_svg() -> str:
    rng = random.Random(1507)
    pts = []
    for _ in range(54):
        pts.append('<circle cx="%.1f" cy="%.1f" r="%s" opacity="%.2f"/>' % (
            rng.uniform(0, 1600), rng.uniform(0, 780),
            rng.choice(["0.9", "1.1", "1.3", "1.6", "2"]), rng.uniform(0.3, 0.95)))
    for _ in range(6):
        pts.append('<rect x="%.1f" y="%.1f" width="3.2" height="3.2" opacity="%.2f"/>' % (
            rng.uniform(40, 1560), rng.uniform(30, 620), rng.uniform(0.5, 0.9)))
    return ('<svg class="px-stars-svg" viewBox="0 0 1600 1000" preserveAspectRatio="xMidYMin slice" '
            'aria-hidden="true" focusable="false"><g fill="currentColor">' + "".join(pts) + "</g></svg>")


PX_CONST_SVG = (
    '<svg viewBox="0 0 1440 520" preserveAspectRatio="xMidYMin slice" fill="none" aria-hidden="true" focusable="false">'
    '<g stroke="currentColor" stroke-width="1" stroke-dasharray="4 7" opacity=".8">'
    '<path d="M118 138 228 82 326 148 438 96 548 166"/>'
    '<path d="M1010 128 1132 70 1252 140 1366 96"/>'
    '<path d="M620 74 704 118 796 78"/></g>'
    '<g stroke="currentColor" stroke-width="1" opacity=".42">'
    '<circle cx="326" cy="148" r="54"/><circle cx="1132" cy="70" r="34"/><circle cx="704" cy="118" r="22"/></g>'
    '<g fill="currentColor" stroke="none">'
    '<rect x="116" y="136" width="4" height="4"/><rect x="226" y="80" width="4" height="4"/>'
    '<rect x="324" y="146" width="4" height="4"/><rect x="436" y="94" width="4" height="4"/>'
    '<rect x="546" y="164" width="4" height="4"/><rect x="1008" y="126" width="4" height="4"/>'
    '<rect x="1130" y="68" width="4" height="4"/><rect x="1250" y="138" width="4" height="4"/>'
    '<rect x="1364" y="94" width="4" height="4"/><rect x="702" y="116" width="4" height="4"/></g></svg>'
)

PX_FAR_RIDGE = (
    "M0 250 C110 222 190 168 290 176 C390 184 444 236 540 232 C640 228 700 142 806 132 "
    "C900 124 952 198 1046 214 C1138 230 1216 186 1300 170 C1360 160 1410 176 1440 182"
)
PX_MID_RIDGE = (
    "M0 330 C110 292 200 244 300 258 C404 272 468 334 580 322 C686 310 760 228 870 222 "
    "C980 216 1046 288 1144 308 C1240 328 1316 280 1392 266 C1420 262 1436 270 1440 272"
)
PX_NEAR_RIDGE = (
    "M0 392 C96 356 186 322 292 336 C400 350 468 414 588 396 C696 380 776 318 884 324 "
    "C986 330 1060 388 1160 398 C1256 408 1340 360 1440 342"
)
PX_FRONT_RIDGE = (
    "M0 470 C160 440 260 408 380 424 C500 440 580 480 720 474 C860 468 960 410 1090 408 "
    "C1220 406 1320 452 1440 448"
)


def _px_astrolabe_svg() -> str:
    """星盘：细线刻度环 + 两条偏心轨道 + 金色星核，像一页雕版星图而不是一团发光球。"""
    ticks = []
    for deg in range(0, 360, 5):
        rad = math.radians(deg)
        r1, r2 = (170, 186) if deg % 15 == 0 else (178, 186)
        x1, y1 = 200 + r1 * math.sin(rad), 200 - r1 * math.cos(rad)
        x2, y2 = 200 + r2 * math.sin(rad), 200 - r2 * math.cos(rad)
        ticks.append("M%.1f %.1fL%.1f %.1f" % (x1, y1, x2, y2))
    orb = math.radians(-24)
    px_, py_ = 200 + 150 * math.cos(orb), 200 + 150 * math.sin(orb)
    parts = [
        '<svg viewBox="0 0 400 400" aria-hidden="true" focusable="false" fill="none">',
        '<g stroke="currentColor" stroke-width="1">',
        '<circle cx="200" cy="200" r="192" opacity=".4"/>',
        '<circle cx="200" cy="200" r="156" opacity=".5"/>',
        '<circle cx="200" cy="200" r="120" opacity=".26"/>',
        '<circle cx="200" cy="200" r="92" stroke-dasharray="1.5 7" opacity=".6"/>',
        '<path d="M14 200H386M200 14V386" opacity=".22"/>',
        '<path d="%s" opacity=".62"/>' % "".join(ticks),
        "</g>",
        '<g class="px-astro-spin" stroke="currentColor" stroke-width="1" opacity=".55">',
        '<circle cx="200" cy="200" r="142" stroke-dasharray="46 18 10 18"/>',
        '<path d="M200 44 195 54H205Z" fill="currentColor" stroke="none"/>',
        "</g>",
        '<g class="px-astro-orbit" stroke="currentColor" stroke-width="1" opacity=".62">',
        '<ellipse cx="200" cy="200" rx="150" ry="54" transform="rotate(-24 200 200)"/>',
        '<circle cx="%.1f" cy="%.1f" r="3.6" class="px-astro-gold-dot" stroke="none"/>' % (px_, py_),
        '<circle cx="63" cy="261" r="2" fill="currentColor" stroke="none" opacity=".7"/>',
        "</g>",
        '<g fill="currentColor" stroke="none">',
        '<circle cx="200" cy="8" r="2.8"/><circle cx="392" cy="200" r="2.8"/>',
        '<circle cx="200" cy="392" r="2.8"/><circle cx="8" cy="200" r="2.8"/>',
        '<rect x="92" y="102" width="3" height="3" opacity=".8"/>',
        '<rect x="306" y="238" width="3" height="3" opacity=".7"/>',
        '<rect x="118" y="292" width="2.6" height="2.6" opacity=".6"/>',
        '<rect x="286" y="78" width="2.6" height="2.6" class="px-astro-gold-dot"/>',
        "</g>",
        '<circle cx="200" cy="200" r="16" class="px-astro-gold-ring"/>',
        '<circle cx="200" cy="200" r="5.5" class="px-astro-gold-dot"/>',
        "</svg>",
    ]
    return "".join(parts)


def _px_ridge_svg(ridge: str, inner: str = "", rim: bool = True) -> str:
    out = ['<svg class="px-ridge" viewBox="0 0 1440 520" preserveAspectRatio="xMidYMax slice" aria-hidden="true" focusable="false">',
           '<path class="px-ridge-body" d="%s L1440 520 L0 520 Z"/>' % ridge]
    # 与山脊同形的等高线：像测绘地图的雕版线，画出山体内部的起伏层次
    for dy, op in ((22, ".42"), (50, ".3"), (84, ".2")):
        out.append('<path class="px-contour" d="%s" transform="translate(0 %d)" opacity="%s"/>' % (ridge, dy, op))
    if inner:
        out.append('<g class="px-ridge-body">%s</g>' % inner)
    if rim:
        out.append('<path class="px-rim" d="%s"/>' % ridge)
    out.append("</svg>")
    return "".join(out)


def _px_mid_svg() -> str:
    pines = _px_pines([(352, 292, 44), (382, 296, 30), (1020, 320, 44), (1050, 324, 28), (1290, 306, 38), (1320, 310, 26)])
    observatory = (
        '<rect x="784" y="176" width="60" height="54" rx="2"/>'
        '<path d="M778 176 A36 36 0 0 1 850 176 Z"/>'
        '<path d="M842 162 L880 130 L888 140 L852 172 Z"/>'
        '<circle cx="885" cy="135" r="4.5"/>'
        '<rect x="812" y="150" width="3" height="20" rx="1.5" class="px-window"/>'
        '<rect x="790" y="196" width="6" height="10" rx="1" class="px-window" opacity=".8"/>'
    )
    return _px_ridge_svg(PX_MID_RIDGE, '<path d="%s"/>%s' % (pines, observatory))


def _px_near_svg() -> str:
    pines = _px_pines([(140, 380, 62), (176, 384, 42), (812, 366, 60), (848, 370, 40), (1216, 420, 56), (1250, 422, 36)])
    return _px_ridge_svg(PX_NEAR_RIDGE, '<path d="%s"/>' % pines)


def _px_front_svg() -> str:
    pines = _px_pines([(268, 492, 128), (298, 496, 178), (334, 494, 142), (366, 498, 100),
                       (1100, 488, 108), (1134, 490, 168), (1174, 488, 138), (1206, 490, 96)])
    return _px_ridge_svg(PX_FRONT_RIDGE, '<path d="%s"/>' % pines, rim=False)


def _px_parallax_section() -> str:
    # 八维星点：原漂浮代号升级为可逐颗点亮、也可点开详解的 8 个认知功能节点
    fn_nodes = "".join(
        f'<a class="px-fn" data-px-fn href="functions.html#fn-{f["slug"]}" style="--fn-color: {func_var(f["id"])}">'
        f'<i class="px-fn-dot" aria-hidden="true"></i><b>{f["id"]}</b><span>{esc(f["name_zh"])}</span></a>'
        for f in FUNCTIONS)

    # 第一章 · 四字母：四组对轴胶囊（左极取外向 / 直觉 / 思考 / 计划一端）
    axis_chips = "".join(
        f'<span class="px-axis"><b>{lb}</b><i>{esc(lb_zh)}</i><u aria-hidden="true"></u>'
        f'<i>{esc(la_zh)}</i><b>{la}</b></span>'
        for _key, la_zh, la, lb_zh, lb, _desc in AXIS_ROW)

    # 第二章 · 八维：八枚功能小签（随进度逐颗点亮，与天上星点同步）
    fn_chips = "".join(
        f'<span class="px-fchip" data-px-chip style="--fn-color: {func_var(f["id"])}">'
        f'<b>{f["id"]}</b><i>{esc(f["short_zh"])}</i></span>'
        for f in FUNCTIONS)

    # 第三章 · 功能栈与阴影：以 INTJ 为例的阳面四席 / 阴影四位
    intj_tf = TYPE_FUNCTIONS["types"]["INTJ"]
    pos_short = {k: FUNC_POS_NAME[k].replace("功能", "") for k in STACK_KEYS + SHADOW_KEYS}

    def _px_slots(codes, keys, shadow=False):
        cls = "px-stack-row px-stack-shadow" if shadow else "px-stack-row"
        tag = "阴影" if shadow else "阳面"
        slots = "".join(
            f'<span class="px-slot" style="--fn-color: {func_var(c)}"><em>{pos_short[k]}</em><b>{c}</b></span>'
            for c, k in zip(codes, keys))
        return f'<div class="{cls}"><span class="px-stack-tag">{tag}</span>{slots}</div>'

    stack_html = _px_slots(intj_tf["stack"], STACK_KEYS) + _px_slots(intj_tf["shadow"], SHADOW_KEYS, shadow=True)
    stack_sentence = (
        "以 INTJ 为例：" + "、".join(f"{pos_short[k]} {c}" for c, k in zip(intj_tf["stack"], STACK_KEYS))
        + " 站在阳面；" + "、".join(f"{pos_short[k]} {c}" for c, k in zip(intj_tf["shadow"], SHADOW_KEYS))
        + " 沉在阴影里。")

    # 第四章 · 四象原型：四组角色入口
    role_cells = "".join(
        f'<a class="px-role" href="types.html#role-{r["key"]}" style="--role-color: var(--role-{r["key"]})">'
        f'<b>{esc(r["name_zh"])}</b><span>{" ".join(c for c in ORDER if TYPE_BY_CODE[c]["role"] == r["key"])}</span></a>'
        for r in ROLES)

    chapter_items = [
        ("01 · 表层", "四组偏好，拼出四个字母",
         "注意力投向哪里、如何接收信息、依据什么做决定、怎样安排生活——四组偏好各取一端，拼成最先被看见的四个字母。",
         f'<div class="px-axes">{axis_chips}</div>'),
        ("02 · 中层", "字母背后，是八种认知功能",
         "四个字母只是外壳。拆回荣格八维：Ni / Ne / Si / Se 负责感知，Ti / Te / Fi / Fe 负责判断——八种功能，才是十六型背后的运行方式。",
         f'<div class="px-fchips">{fn_chips}</div>'),
        ("03 · 深层", "阳面四席，与阴影里的四个位置",
         stack_sentence,
         f'<div class="px-stack">{stack_html}</div>'),
        ("04 · 原型", "原型把十六型收拢成四片星域",
         "分析家、外交家、守护者、探险家——每一片星域各有四种人格，共十六型。沿着下一条山脊，继续看它们的完整档案。",
         f'<div class="px-roles">{role_cells}</div>'),
    ]
    chapters = "".join(
        f'<div class="px-chapter{" is-active" if i == 0 else ""}" data-px-chapter>'
        f'<span class="px-ch-x">{k}</span><h3 class="px-ch-t">{esc(t)}</h3>'
        f'<p class="px-ch-p">{esc(p)}</p>{vis}</div>'
        for i, (k, t, p, vis) in enumerate(chapter_items))

    steps = ""
    for i, label in enumerate(["四字母", "八维", "功能栈", "四象"]):
        cur = ' aria-current="true"' if i == 0 else ""
        steps += (f'<button type="button" class="px-step" data-px-step="{i}"{cur}>'
                  f'<b>{i + 1:02d}</b><span>{label}</span></button>')

    return f"""<section class="px" data-px aria-label="心灵剖面 · 视差滚动">
  <div class="px-pin" data-px-pin>
    <div class="px-sky" data-k="16" aria-hidden="true"></div>
    <div class="px-stars" data-k="16" aria-hidden="true">{_px_star_svg()}</div>
    <div class="px-halo" data-px-halo aria-hidden="true">{_px_astrolabe_svg()}</div>
    <div class="px-const" data-x="240" data-k="26" aria-hidden="true">{PX_CONST_SVG}</div>
    <div class="px-drift" data-x="64" data-k="34" aria-label="荣格八维 · 认知功能星点">{fn_nodes}</div>
    <div class="px-layer px-far" data-k="52" aria-hidden="true">{_px_ridge_svg(PX_FAR_RIDGE)}</div>
    <div class="px-layer px-mid" data-k="96" aria-hidden="true">{_px_mid_svg()}</div>
    <div class="px-layer px-near" data-k="140" aria-hidden="true">{_px_near_svg()}</div>
    <div class="px-layer px-front" data-k="184" aria-hidden="true">{_px_front_svg()}</div>
    <div class="px-scrim" aria-hidden="true"></div>
    <div class="px-copy">
      <span class="px-kicker">心灵剖面</span>
      <h2 class="px-title"><span class="px-line">向下，看见人格的</span><span class="px-line px-line-accent">深层结构</span></h2>
      <p class="px-lead">四字母只是表面。再往下，是八种认知功能、阴影里的四个位置，以及一套从荣格那里借来的原型语言——滚动，像沿着山脊走向一座观星台。</p>
      <div class="px-story" data-px-story>
        <nav class="px-steps" aria-label="心灵剖面章节">{steps}</nav>
        <div class="px-chapters">{chapters}</div>
      </div>
    </div>
    <div class="px-hud" aria-hidden="true">
      <svg class="px-dial" viewBox="0 0 44 44" aria-hidden="true" focusable="false"><circle class="px-dial-bg" cx="22" cy="22" r="18"/><circle class="px-dial-fg" data-px-dial cx="22" cy="22" r="18" pathLength="100"/></svg>
      <div class="px-hud-txt"><b data-px-pct>00%</b><span data-px-read>远 0 · 中 0 · 近 0 · 前 0 px</span></div>
    </div>
    <div class="px-cue" aria-hidden="true">继续下滑<span>↓</span></div>
  </div>
</section>"""


def _index_roles_snap() -> str:
    slides = []
    dots = []
    for i, role in enumerate(ROLES, 1):
        key = role["key"]
        members = [TYPE_BY_CODE[c] for c in ORDER if TYPE_BY_CODE[c]["role"] == key]
        cards = "".join(type_card(m, "") for m in members)
        doms = " · ".join(esc(TYPE_FUNCTIONS["types"][m["code"]]["stack"][0]) for m in members)
        slides.append(f"""<article class="snap-slide" data-snap-slide style="--role-color: var(--role-{key})">
  {glyph(members[0], "", "snap-glyph")}
  <div class="snap-inner container">
    <div class="snap-copy">
      <span class="snap-num" aria-hidden="true">{i:02d}</span>
      <span class="snap-kicker">ROLE {i:02d} / 04 · 四象星盘</span>
      <h3 class="snap-title">{esc(role['name_zh'])}<span class="snap-en">{esc(role['name_en'])}</span></h3>
      <p class="snap-note">{esc(ROLE_NOTE[key])}</p>
      <p class="snap-doms"><span>主导功能</span>{doms}</p>
      <a class="btn btn-secondary btn-sm snap-more" href="types.html#role-{key}">查看{esc(role['name_zh'])} 4 型 →</a>
    </div>
    <div class="snap-cards" data-stagger>{cards}</div>
  </div>
</article>""")
        dots.append(f'<button type="button" class="sn-dot" data-snap-i="{i - 1}" style="--role-color: var(--role-{key})" aria-label="跳到{esc(role["name_zh"])}"><span>{esc(role["name_zh"])}</span><i aria-hidden="true"></i></button>')
    return f"""<section class="section-tight snap-shell" id="roles" aria-label="十六型图谱 · 四象星盘">
  <div class="container">
    <div class="section-head">
      <h2>十六型图谱</h2>
      <a class="more" href="types.html">查看全部 →</a>
    </div>
  </div>
  <div class="snap-deck" data-snap-deck>
    {''.join(slides)}
  </div>
  <aside class="sn-dots" data-snap-dots aria-label="四组角色滑屏导航">{''.join(dots)}</aside>
</section>"""


def _index_functions_rail() -> str:
    cards = []
    for i, f in enumerate(FUNCTIONS, 1):
        kws = "".join("<span>%s</span>" % esc(k) for k in f["keywords"])
        cards.append(f"""<a class="hs-card hs-fn" href="functions.html#fn-{f['slug']}" style="--fn-color: {func_var(f['id'])}">
  <span class="hs-step"><b>{i:02d}</b> / 08 · {esc(FUNC_GROUP_NAME[f['group']])}</span>
  {function_glyph(f['id'], 'hs-glyph')}
  <span class="hs-code">{f['id']}</span>
  <h3 class="hs-zh">{esc(f['name_zh'])}</h3>
  <span class="hs-en">{esc(f['name_en'])}</span>
  <p class="hs-tag">{esc(f['tagline'])}</p>
  <div class="hs-kw">{kws}</div>
  <span class="hs-go" aria-hidden="true">展开详解 →</span>
</a>""")
    intro = """<div class="hs-card hs-intro">
  <span class="hs-kicker">JUNGIAN FUNCTIONS · 荣格八维</span>
  <h3 class="hs-title">十六型背后的八种认知功能</h3>
  <p>把四个字母拆回八种心理功能——Ni 与 Ne、Si 与 Se、Ti 与 Te、Fi 与 Fe，看清每一型的功能排序（主导、辅助、第三、劣势与阴影），也看懂测试结果从哪里来。</p>
  <span class="hs-hint">沿星廊横移，逐一看八种功能</span>
</div>"""
    end = """<div class="hs-card hs-end">
  <span class="hs-kicker">GO DEEPER · 继续探索</span>
  <h3 class="hs-title">把八种功能，放回你的类型里</h3>
  <p>做完八维自测，会得到一份八种功能的得分排序与 16 型拟合；也可以先读八维详解或翻扩展题库，对照每一型的阳面与阴影功能栈。</p>
  <div class="hs-actions">
    <a class="btn btn-primary btn-sm" href="functions-test.html">开始八维自测 · 96 题 →</a>
    <a class="btn btn-secondary btn-sm" href="functions.html">查看荣格八维 →</a>
    <a class="btn btn-ghost btn-sm" href="functions-bank.html">扩展题库 · 756 题</a>
  </div>
</div>"""
    return f"""<section class="section-tight" aria-label="荣格八维 · 认知星廊">
  <div class="container">
    <div class="section-head">
      <h2>荣格八维</h2>
      <a class="more" href="functions.html">查看八维详解 →</a>
    </div>
  </div>
  <div class="hs" data-hs>
    <div class="hs-pin">
      <div class="hs-track" data-hs-track>
        {intro}
        {''.join(cards)}
        {end}
      </div>
      <div class="hs-hud" aria-hidden="true">
        <span class="hs-count"><b data-hs-num>01</b> / 08</span>
        <span class="hs-bar"><i data-hs-bar></i></span>
        <span class="hs-tip">向下滚动 · 星廊横移</span>
      </div>
    </div>
  </div>
</section>"""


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
        ("32 / 82 题量表", "简版 OEJTS 1.2 的 32 题，或加做 IPIP-50 的 82 题完整版；另有荣格八维自测：长版 96 题、精简版 48 题与 Caloz 原版 30 题。题序随机，全部在本机完成。"),
        ("全部离线", "不联网、不采集、不落盘。断网、换台机器，内容照样读得完。"),
    ]
    feat_html = "".join(
        f"""<div class="card enter" data-tilt>
      <div class="card-icon" aria-hidden="true">{icon}</div>
      <h3>{esc(t)}</h3>
      <p>{esc(d)}</p>
    </div>""" for (t, d), icon in zip(features, ICONS))

    first = QUIZ_DOC["items"][0]
    scale = "".join(f'<label><input type="radio" name="demo" value="{v}" disabled><span class="dot"></span></label>'
                    for v in range(1, 6))

    axis_rows = "".join(
        f"""<div class="axis-row" data-tilt>
      <div class="axis-name"><span class="zh">{esc(AXIS_NAME_ZH[key])}</span><span class="en">{esc(AXIS_NAME_EN[key])}</span></div>
      <div class="axis-poles"><span class="pole">{esc(la)} {esc(a)}</span><span class="arrow" aria-hidden="true"></span><span class="pole">{esc(lb)} {esc(b)}</span></div>
      <p class="axis-desc">{esc(desc)}</p>
    </div>""" for key, a, la, b, lb, desc in AXIS_ROW)

    hero_stack = "".join(
        f'<span class="window-stack-item" style="--fn-color: {func_var(fid)}"><i>{esc(FUNC_POS_NAME[k].replace("功能", ""))}</i><b>{fid}</b></span>'
        for k, fid in zip(STACK_KEYS, TYPE_FUNCTIONS["types"]["INTJ"]["stack"]))

    return head(f"{SITE_NAME}｜{SITE_TAGLINE}", "十六型人格图谱：十六型、八个生活板块、荣格八维认知功能与一套可离线的五点量表测试。", "") + \
        header("home", "") + f"""<main id="main">
<section class="hero">
  <div class="hero-bg" data-hero-bg aria-hidden="true">
    <div class="hero-bg-img"></div>
    <div class="hero-mask"></div>
  </div>
  <div class="hero-inner">
    <div data-hero-copy>
      <span class="hero-badge">16 types · 8 functions · 8 sections</span>
      <h1 class="ds-text-hero"><span class="hero-line">十六型</span><span class="hero-line hero-line-accent">人格图谱</span></h1>
      <p class="hero-epigraph" aria-hidden="true"><span>原型</span><i></i><span>潜意识</span><i></i><span>个体化</span></p>
      <p class="hero-sub">从四组角色、八个人生板块到荣格八维，把十六型人格整理成一份能一口气读完、也能随手查的图鉴。</p>
      <div class="hero-cta">
        <a class="btn btn-primary" href="test.html">开始测试</a>
        <a class="btn btn-secondary" href="types.html">浏览十六型</a>
      </div>
    </div>
    <div class="hero-visual">
      <div class="hero-orbit" aria-hidden="true"><span></span><span></span><span></span></div>
      <div class="window" data-tilt data-hero-window>
        <div class="window-bar" aria-hidden="true">
          <span class="window-dot r"></span><span class="window-dot y"></span><span class="window-dot g"></span>
          <span class="window-title">psyche atlas / type 01</span>
        </div>
        <div class="window-body">
          <div class="window-code">{hero_t['code']}</div>
          <div class="window-name">{esc(hero_t['name_zh'])} · {esc(hero_t['nickname_en'])}</div>
          <div class="window-letters">{letters}</div>
          <div class="window-stack">{hero_stack}</div>
          <div class="window-meta">
            <span>{esc(hero_t['role_name_zh'])}</span>
            <span>8 个板块</span>
            <span>约 {wan(hero_chars)}</span>
            <span>阅读约 {read_minutes(hero_chars)} 分钟</span>
          </div>
        </div>
      </div>
      <div class="hero-visual-caption"><span>ARCHETYPE · 01</span><i></i><span>功能栈 Ni → Te → Fi → Se</span></div>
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

{_px_parallax_section()}

{_index_roles_snap()}

<section class="section-tight">
  <div class="container">
    <div class="section-head">
      <h2>先测一次，再读一型</h2>
      <a class="more" href="test.html">开始测试 →</a>
    </div>
    <div class="quiz q-showcase" style="max-width:640px">
      <div class="q q-demo enter" data-tilt role="group" aria-label="第 1 题：{attr(first['left_zh'])} 还是 {attr(first['right_zh'])}">
        <div class="q-head"><span class="q-index">第 1 题</span><span class="q-axis">{esc(first['axis'])}</span></div>
        <span class="visually-hidden">第 1 题：{esc(first['left_zh'])} 还是 {esc(first['right_zh'])}</span>
        <div class="q-pair">
          <div class="q-side"><span class="zh">{esc(first['left_zh'])}</span><span class="en">{esc(first['left_en'])}</span></div>
          <span class="q-vs" aria-hidden="true">or</span>
          <div class="q-side"><span class="zh">{esc(first['right_zh'])}</span><span class="en">{esc(first['right_en'])}</span></div>
        </div>
        <div class="scale">{scale}</div>
        <div class="scale-legend"><span>完全偏左</span><span>两者皆可</span><span>完全偏右</span></div>
      </div>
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

{_index_functions_rail()}

<section class="section">
  <div class="container" style="text-align:center">
    <h2 class="ds-text-heading2" style="margin-bottom:var(--ds-space-3)">十六种人格，总有一种像你</h2>
    <p class="ds-text-body" style="color:var(--ds-color-text-description);margin-bottom:var(--ds-space-6)">简版 32 题约 6 分钟，完整版 82 题约 15 分钟，八维自测 48 / 96 / 30 题约 7–14 分钟，题序每次随机。答完就能直接跳到对应类型的完整解读。</p>
    <div class="hero-cta" style="justify-content:center">
      <a class="btn btn-primary" href="test.html">开始测试</a>
      <a class="btn btn-secondary" href="functions-test.html">八维自评</a>
      <a class="btn btn-ghost" href="types.html">浏览十六型</a>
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
    <span class="page-eyebrow">ARCHETYPE INDEX · 原型索引</span>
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


# ── 荣格八维 ──────────────────────────────────────────────────────────────
def page_functions() -> str:
    def f_chip(fid: str, href: str = "") -> str:
        f = FUNC_BY_ID[fid]
        if not href:
            href = "#fn-" + f["slug"]
        return f'<a class="chip" href="{href}" style="--fn-color: {func_var(fid)}"><b>{fid}</b>{esc(f["name_zh"])}</a>'

    # 模型说明：感知 / 判断 两组
    model_cards = []
    for g in FUNCTIONS_DOC["groups"]:
        members = [f for f in FUNCTIONS if f["group"] == g["key"]]
        chips = "".join(f_chip(f["id"]) for f in members)
        model_cards.append(f"""<div class="card fn-model-card enter" data-tilt>
      <h3>{esc(g['name_zh'])}<span class="en">{esc(g['name_en'])}</span></h3>
      <p>{esc(g['desc'])}</p>
      <div class="chips">{chips}</div>
    </div>""")
    attitudes = "".join(
        f'<div class="fn-attitude"><b>{esc(a["name_zh"])}</b><span>{esc(a["name_en"])}</span><p>{esc(a["desc"])}</p></div>'
        for a in FUNCTIONS_DOC["attitudes"])

    # 四对姊妹功能对照
    pair_rows = "".join(
        f"""<div class="axis-row" data-tilt>
      <div class="axis-name"><span class="zh">{esc(p['name_zh'])}</span><span class="en">{esc(p['name_en'])}</span></div>
      <div class="axis-poles"><span class="pole">{p['left']} · {esc(FUNC_BY_ID[p['left']]['name_zh'])}</span><span class="arrow" aria-hidden="true"></span><span class="pole">{p['right']} · {esc(FUNC_BY_ID[p['right']]['name_zh'])}</span></div>
      <p class="axis-desc">{esc(p['desc'])}</p>
    </div>""" for p in FUNCTIONS_DOC["pairs"])

    cards = "".join(f"""<a class="fn-card enter" data-tilt href="#fn-{f['slug']}" style="--fn-color: {func_var(f['id'])}">
      {function_glyph(f['id'])}
      <span class="fn-code">{f['id']}</span>
      <span class="fn-zh">{esc(f['name_zh'])}</span>
      <span class="fn-en">{esc(f['name_en'])}</span>
      <span class="fn-tag">{esc(f['tagline'])}</span>
      <span class="fn-kw">{esc(' · '.join(f['keywords']))}</span>
    </a>""" for f in FUNCTIONS)

    # 每个功能出现在哪些类型的阳面栈里
    belongs: dict[str, list[tuple[str, str]]] = {f["id"]: [] for f in FUNCTIONS}
    for code in ORDER:
        tf = TYPE_FUNCTIONS["types"][code]
        for k, fid in zip(STACK_KEYS, tf["stack"]):
            belongs[fid].append((code, FUNC_POS_NAME[k].replace("功能", "")))

    toc_items = "".join(
        f'<li><a href="#fn-{f["slug"]}"><span class="num">{i:02d}</span>{f["id"]} {esc(f["short_zh"])}</a></li>'
        for i, f in enumerate(FUNCTIONS, 1))
    toc_items += '<li><a href="#stack-matrix"><span class="num">附</span>16 型功能栈</a></li>'
    toc_html = ('<nav class="toc" aria-label="本页目录" data-toc><div class="toc-inner">'
                '<div class="toc-title">本页目录</div><ol>' + toc_items + '</ol>'
                '</div></nav>')
    chips_html = ('<nav class="toc-chips" aria-label="功能跳转" data-toc-chips><ul>'
                  + "".join(f'<li><a href="#fn-{f["slug"]}">{f["id"]}</a></li>' for f in FUNCTIONS)
                  + '<li><a href="#stack-matrix">功能栈总表</a></li>'
                  + '</ul></nav>')

    fn_secs = []
    for f in FUNCTIONS:
        fid = f["id"]
        body_parts = "".join(
            f'<div class="fn-part"><h3>{esc(sec["title"])}</h3><div class="prose">{render_blocks(sec["blocks"])}</div></div>'
            for sec in f["sections"])
        kws = "".join(f'<span class="chip">{esc(k)}</span>' for k in f["keywords"])
        type_chips = "".join(
            f'<a class="chip" href="type/{TYPE_BY_CODE[c]["slug"]}.html"><b>{c}</b>{esc(pos)}</a>'
            for c, pos in belongs[fid])
        fn_secs.append(f"""<section class="sec fn-sec" id="fn-{f['slug']}" style="--fn-color: {func_var(fid)}">
  <div class="fn-head">
    {function_glyph(fid)}
    <div class="fn-head-main">
      <div class="fn-head-top">
        <span class="fn-badge">{esc(FUNC_GROUP_NAME[f['group']])} · {esc(FUNC_ATTITUDE_NAME[f['attitude']])}</span>
        <span class="fn-abbr">{esc(f['short_zh'])} · {esc(f['name_en'])}</span>
      </div>
      <h2 class="fn-title"><span class="fn-code-big">{fid}</span><span class="zh">{esc(f['name_zh'])}</span><span class="en">{esc(f['name_en'])}</span></h2>
      <p class="fn-tagline">{esc(f['tagline'])}</p>
      <div class="fn-kws">{kws}</div>
    </div>
  </div>
  <div class="fn-body">
    {body_parts}
  </div>
  <div class="fn-types"><span>阳面栈中带有 {fid} 的类型：</span>{type_chips}</div>
  <a class="sec-top" href="#main">↑ 回到目录</a>
</section>""")

    # 16 型功能栈矩阵
    def pills(codes: list[str], keys: list[str], shadow: bool = False) -> str:
        out = []
        for k, fid in zip(keys, codes):
            f = FUNC_BY_ID[fid]
            cls = "fn-pill is-shadow" if shadow else "fn-pill"
            out.append(f'<a class="{cls}" href="#fn-{f["slug"]}" style="--fn-color: {func_var(fid)}"><i>{esc(FUNC_POS_NAME[k].replace("功能", ""))}</i><b>{fid}</b></a>')
        return '<span class="mx-arrow" aria-hidden="true">→</span>'.join(out)

    matrix_rows = []
    for code in ORDER:
        t = TYPE_BY_CODE[code]
        tf = TYPE_FUNCTIONS["types"][code]
        matrix_rows.append(f"""<tr style="--card-accent: var(--type-{t['slug']})">
        <th scope="row"><a class="mx-type" href="type/{t['slug']}.html"><span class="mx-code">{code}</span><span class="mx-name">{esc(t['name_zh'])} · {esc(t['nickname_en'])}</span></a></th>
        <td><span class="mx-stack">{pills(tf['stack'], STACK_KEYS)}</span></td>
        <td><span class="mx-stack">{pills(tf['shadow'], SHADOW_KEYS, True)}</span></td>
      </tr>""")

    return head(f"荣格八维 · 认知功能图谱｜{SITE_NAME}",
                "荣格八维：Ni、Ne、Si、Se、Ti、Te、Fi、Fe 八种认知功能详解，以及十六型人格的功能栈与阴影功能。", "") + \
        header("functions", "") + f"""<main id="main">
<div class="container">
  {breadcrumb([('首页', 'index.html'), ('荣格八维', None)])}
  <div class="test-head">
    <span class="page-eyebrow">JUNGIAN FUNCTIONS · 认知功能图谱</span>
    <h1 class="ds-text-heading1">荣格八维</h1>
    <p class="hero-sub">八种认知功能，十六型背后的另一条解释线：同一件事，我们怎样看见它，又怎样对它下判断。</p>
    <div class="test-meta">
      <span>8 项认知功能</span><span>4 感知 · 4 判断</span><span>2 种态度</span><span>16 型功能栈</span>
    </div>
    <p class="test-note">理论依据 C. G. Jung《心理类型》(1921) 与通行的八维认知功能模型；全部中文文案为本项目原创整理。页面中的「类型 → 功能栈」是按通行理论推导的对应关系，不是八维实测结果，详见<a href="method.html#functions">方法论</a>。</p>
    <div class="fn-test-cta">
      <a class="btn btn-primary" href="functions-test.html">开始八维自测 · 96 题 →</a>
      <a class="btn btn-ghost btn-sm" href="functions-bank.html">扩展题库 · 9 套 756 题</a>
      <span>长版 96 / 精简 48 / Caloz 30 题任选；本机计分，不上传</span>
    </div>
  </div>

  <div class="fn-model-grid">{''.join(model_cards)}</div>
  <div class="fn-attitude-row">{attitudes}</div>

  <section class="section-tight" style="padding-top:0">
    <div class="section-head">
      <h2>八项功能</h2>
      <span class="more">点击卡片跳到详解 ↓</span>
    </div>
    <div class="fn-grid" data-stagger>{cards}</div>
  </section>

  <section class="section-tight" style="padding-top:0">
    <div class="section-head"><h2>四对姊妹功能</h2></div>
    <div class="axis-table" data-stagger>{pair_rows}</div>
  </section>

  {chips_html}
  <div class="doc-layout">
    {toc_html}
    <div class="doc-main">
      {''.join(fn_secs)}

      <section class="sec fn-matrix-sec" id="stack-matrix">
        <div class="sec-head">
          <span class="sec-num">附</span>
          <h2 class="sec-title"><span class="zh">16 型功能栈总表</span><span class="en">Type Stack Matrix</span></h2>
        </div>
        <p class="cog-lead">每一型由四个阳面功能按「主导 → 辅助 → 第三 → 劣势」排序，阴影功能则按同一顺序取相反态度的对宫功能。</p>
        <div class="table-scroll">
          <table class="fn-matrix">
            <thead>
              <tr><th scope="col">类型</th><th scope="col">阳面：主导 → 辅助 → 第三 → 劣势</th><th scope="col">阴影：对立 → 批判 → 捣蛋 → 恶魔</th></tr>
            </thead>
            <tbody>
              {''.join(matrix_rows)}
            </tbody>
          </table>
        </div>
        <p class="ds-text-sm" style="margin-top:var(--ds-space-4);color:var(--ds-color-text-placeholder)">阳面排法采用 Grant/Brownsword 模型通行排序；阴影名称采用 Beebe 八功能模型。点击任意功能代码可跳到对应详解；想知道自己八项功能的相对强弱，可以做<a href="functions-test.html" style="color:var(--ds-color-brand)">八维自测</a>（长版 96 / 精简 48 / Caloz 30 题），想读更多原站题面可以逛<a href="functions-bank.html" style="color:var(--ds-color-brand)">扩展题库</a>（9 套 756 题；第三方题面，非临床量表）。</p>
        <a class="sec-top" href="#main">↑ 回到目录</a>
      </section>
    </div>
  </div>
</div>
</main>
""" + footer("") + tail("")


# ── 类型详情 ──────────────────────────────────────────────────────────────
def cog_block(code: str) -> str:
    """类型页「认知功能栈」板块：4 个阳面功能卡 + 4 个阴影功能链接。"""
    tf = TYPE_FUNCTIONS["types"][code]
    root = "../"
    stack_items = []
    for i, (k, fid) in enumerate(zip(STACK_KEYS, tf["stack"]), 1):
        f = FUNC_BY_ID[fid]
        stack_items.append(f"""<a class="stack-item" role="listitem" href="{root}functions.html#fn-{f['slug']}" style="--fn-color: {func_var(fid)}">
        <span class="pos">{i:02d} · {esc(FUNC_POS_NAME[k])}</span>
        <span class="code">{fid}</span>
        <span class="name">{esc(f['name_zh'])}</span>
        <span class="fit">{esc(tf['fit_zh'][fid])}</span>
      </a>""")
    shadow_parts = []
    for k, fid in zip(SHADOW_KEYS, tf["shadow"]):
        f = FUNC_BY_ID[fid]
        shadow_parts.append(f'<a href="{root}functions.html#fn-{f["slug"]}">{fid} {esc(f["name_zh"])}</a><span class="shadow-pos">{esc(FUNC_POS_NAME[k])}</span>')
    shadow_chain = '<span class="mx-arrow" aria-hidden="true">→</span>'.join(shadow_parts)
    return f"""<section class="cog-block" id="cog" aria-labelledby="cog-title">
  <div class="section-head">
    <h2 id="cog-title" style="font-size:var(--ds-text-h3);font-weight:var(--ds-weight-medium)">认知功能栈</h2>
    <a class="more" href="{root}functions.html">八维详解 →</a>
  </div>
  <p class="cog-lead">{esc(tf['summary_zh'])}</p>
  <div class="stack-bar" role="list" aria-label="阳面功能栈：主导到劣势">
      {''.join(stack_items)}
  </div>
  <div class="stack-shadow">
    <span class="stack-shadow-label">阴影功能</span>
    <span class="shadow-chain">{shadow_chain}</span>
  </div>
  <p class="cog-shadow-note">{esc(tf['shadow_note_zh'])}</p>
  <p class="cog-note ds-text-sm">功能栈由四字母类型按通行理论推导（Grant/Brownsword 阳面 + Beebe 阴影），并非八维实测结果。点击功能代码查看详解。</p>
</section>"""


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
                '<a class="toc-archive-link" href="../archive.html#clips">☆ 我的摘抄档案 →</a>'
                '</div></nav>')
    chips_html = ('<nav class="toc-chips" aria-label="板块跳转" data-toc-chips><ul>'
                  + '<li><a href="#cog">认知功能</a></li>'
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
        <span class="page-eyebrow type-eyebrow">ARCHETYPE PROFILE · 类型档案</span>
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

  {cog_block(code)}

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
    ipip_items = IPIP_DOC["items"]
    axis_name = {a["key"]: a["name_zh"] for a in AXIS_META}
    ipip_labels = IPIP_DOC["answer_scale"]["labels_zh"]
    total_quick = len(items)
    total_full = len(items) + len(ipip_items)

    fields = []
    for i, it in enumerate(items, 1):
        key = it["axis"]
        radios = "".join(
            f'<label><input type="radio" name="{it["id"]}" value="{v}" '
            f'aria-label="{attr(READ_LABEL[v])}"><span class="dot"></span></label>'
            for v in range(1, 6))
        legend_text = f'第 {i} 题：{it["left_zh"]} 还是 {it["right_zh"]}'
        legend = f'<legend class="visually-hidden">{esc(legend_text)}</legend>' if i > 1 else ""
        fields.append(f"""<fieldset class="q q-oejts" id="q-{it['id']}" data-ci="{i - 1}" data-kind="pair">
  <div class="q-head"><span class="q-index">{i:02d} / {total_quick}</span><span class="q-axis" title="{esc(axis_name[key])}">{esc(key)}</span></div>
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

    for j, it in enumerate(ipip_items, 1):
        key = it["axis"]
        radios = "".join(
            f'<label><input type="radio" name="{it["id"]}" value="{v}" '
            f'aria-label="{attr(ipip_labels[v - 1])}"><span class="dot"></span></label>'
            for v in range(1, 6))
        legend_text = f'第 {j} 题：{it["zh"]}'
        fields.append(f"""<fieldset class="q q-ipip" id="q-{it['id']}" data-ci="{total_quick + j - 1}" data-kind="stmt">
  <div class="q-head"><span class="q-index">{j:02d} / {len(ipip_items)}</span><span class="q-axis" title="{esc(axis_name.get(key, '情绪稳定性（附加）'))}">{esc(key)}</span></div>
  <legend class="visually-hidden">{esc(legend_text)}</legend>
  <div class="q-stmt">
    <p class="zh">{esc(it['zh'])}</p>
    <p class="en">{esc(it['en'])}</p>
  </div>
  <div class="scale">{radios}</div>
  <div class="scale-legend"><span>非常不符合</span><span>中立</span><span>非常符合</span></div>
  <div class="q-echo"></div>
</fieldset>""")

    payload = {
        "items": [{k: it[k] for k in ("id", "axis", "left_zh", "left_en", "right_zh", "right_en")}
                  for it in items],
        "ipip": [{
            "id": it["id"],
            "axis": it["axis"],
            "high": it["high"],
            "zh": it["zh"],
            "en": it["en"],
            "dir": 1 if it["keyed"] == "+" else -1,
        } for it in ipip_items],
        "ipip_scale": {
            "min": IPIP_DOC["scoring"]["factor_total_range"][0],
            "max": IPIP_DOC["scoring"]["factor_total_range"][1],
            "midpoint": IPIP_DOC["scoring"]["midpoint"],
            "labels_zh": ipip_labels,
        },
        "modes": {
            "quick": {"label": "简版", "total": total_quick},
            "full": {"label": "完整版", "total": total_full},
        },
        "extra_axis": {"key": "ES", "name_zh": "情绪稳定性", "high_label": "稳定", "low_label": "敏感"},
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
            "stack": TYPE_FUNCTIONS["types"][t["code"]]["stack"],
            "shadow": TYPE_FUNCTIONS["types"][t["code"]]["shadow"],
            "summary_zh": TYPE_FUNCTIONS["types"][t["code"]]["summary_zh"],
        } for t in TYPES},
        # 八维功能字典：结果页、导出报告与 PNG 卡片里拼功能栈用
        "functions": {f["id"]: {
            "id": f["id"],
            "slug": f["slug"],
            "name_zh": f["name_zh"],
            "name_en": f["name_en"],
            "color": f["color_token"],
        } for f in FUNCTIONS},
        "positions": {k: FUNC_POS_NAME[k].replace("功能", "") for k in STACK_KEYS + SHADOW_KEYS},
        # 八个字母的中文释义（内向/外向…），报告与卡片里逐维标注用
        "letter_labels": {L["letter"]: L["label_zh"] for t in TYPES for L in t["letters"]},
        "site_name": SITE_NAME,
    }
    payload_json = json.dumps(payload, ensure_ascii=False, separators=(",", ":"))

    return head(f"十六型测试（简版 32 题 / 完整版 82 题）｜{SITE_NAME}",
                "简版 32 题（OEJTS 1.2）或完整版 82 题（OEJTS 1.2 + IPIP-50），题序随机，五点量表，本机计分。", "") + \
        header("test", "") + f"""<main id="main">
<div class="container">
  {breadcrumb([('首页', 'index.html'), ('测试', None)])}
  <div class="test-head">
    <span class="page-eyebrow">TYPE INVENTORY · 十六型量表</span>
    <h1 class="ds-text-heading1">十六型测试</h1>
    <div class="test-meta">
      <span>简版 32 题</span><span>完整版 82 题</span><span>五点量表</span><span>题序随机</span><span>本机计分</span><span>本机保存，不上传</span>
    </div>
    <p class="test-note">简版 32 题来自 OEJTS 1.2（Open Extended Jungian Type Scales，CC BY-NC-SA 4.0），每题给出一对短语，选更接近的一端；完整版再加 50 道 IPIP-50 陈述题（公有领域，Goldberg 1992），合成分的算法见<a href="method.html#score">方法论</a>。每次开始题目顺序都会随机打乱。这不是临床工具，不构成诊断。</p>
  </div>

  <div class="start-card card" id="start-card">
    <h2>选择版本开始</h2>
    <p>一次一题，选完自动进入下一题；想回改随时点上一题或下面的题号。每次开始都会重新打乱题目顺序。</p>
    <div class="start-choices">
      <button class="btn btn-primary start-choice" type="button" id="btn-start-full">
        <span class="choice-name">完整版 · 82 题</span>
        <span class="choice-desc">OEJTS 1.2 + IPIP-50 · 约 15 分钟</span>
      </button>
      <button class="btn btn-secondary start-choice" type="button" id="btn-start-quick">
        <span class="choice-name">简版 · 32 题</span>
        <span class="choice-desc">OEJTS 1.2 · 约 6 分钟</span>
      </button>
    </div>
    <div id="resume-banner" class="resume-banner" hidden></div>
    <a class="start-history" id="start-history" href="#history" hidden>查看测试历史（<span id="history-count">0</span> 条）</a>
    <a class="start-cross" href="functions-test.html">想做荣格八维自测？长版 96 / 精简 48 / Caloz 30 题 →</a>
    <a class="start-cross" href="archive.html">去本地档案室看四维趋势图、摘抄笔记与 JSON 备份 →</a>
    <noscript><p class="ds-text-sm" style="margin-top:var(--ds-space-4)">你的浏览器禁用了 JavaScript：结果计算不可用，但下面 82 道题（OEJTS 32 题 + IPIP-50）仍可正常阅读与作答。你也可以直接<a href="types.html">浏览十六型</a>。</p></noscript>
  </div>

  <div id="axis-progress" class="axis-progress" aria-live="polite"></div>

  <div id="quiz-wrap">
    <div class="quiz" id="quiz">
      <h2 class="qset-label">第一部分 · OEJTS 1.2 · {total_quick} 题</h2>
      {''.join(fields[:total_quick])}
      <h2 class="qset-label">第二部分 · IPIP-50 · {len(ipip_items)} 题（完整版加做）</h2>
      {''.join(fields[total_quick:])}
    </div>
    <div class="qbar">
      <button class="btn btn-secondary btn-sm" type="button" id="btn-prev">← 上一题</button>
      <span class="qbar-hint" id="qbar-hint"></span>
      <span class="spacer"></span>
      <button class="btn btn-primary btn-sm" type="button" id="btn-next">下一题 →</button>
    </div>
    <div class="q-keys-hint"><kbd>1</kbd>–<kbd>5</kbd> 选答 · <kbd>←</kbd><kbd>→</kbd> 翻题 · 进度自动存在本机</div>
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


# ── 荣格八维自评测试 ──────────────────────────────────────────────────────
def jungian_modes() -> dict:
    """三套八维自测模式：quick（自编 48）、full（自编 48 + Keys2Cognition 48）、caloz（Michael Caloz 30）。
    题目与来源都在构建期内联进 functions-test.html；计分统一按 1–5 计分题标尺。"""
    j_items = JUNG_DOC["items"]
    fn_order = JUNG_DOC["function_order"]
    own = [{
        "id": it["id"], "kind": "stmt", "src": "own",
        "fn": it["fn"], "dir": it["dir"], "text": it["text"], "text_en": "",
    } for it in j_items]

    k2c_src = JUNG_BANK_TESTS["k2c"]["items"]
    k2c = []
    for no in range(1, 49):
        it = next(x for x in k2c_src if x["no"] == no)
        zh = K2C_ZH.get(str(no), "")
        assert zh and it.get("trait") in fn_order, f"K2C 第 {no} 题缺中文对照或功能标签"
        k2c.append({
            "id": "K2C-%02d" % no, "kind": "stmt", "src": "k2c",
            "fn": it["trait"], "dir": 1, "text": zh, "text_en": it["text"],
        })

    caloz_src = JUNG_BANK_TESTS["caloz"]
    block_titles = {b["key"]: b["title"] for b in caloz_src.get("blocks", [])}
    choice_prompt = {
        25: "以下四种类型家族中，哪一种最像你？",
        26: "在压力很大或状态最差时，你更像下面哪一种？",
    }
    caloz = []
    for it in caloz_src["items"]:
        no = it["no"]
        if it["kind"] == "pair":
            a_fn = it["A"].get("trait", "")
            b_fn = it["B"].get("trait", "")
            scored = (it.get("block") in ("A", "B") and a_fn in fn_order
                      and b_fn in fn_order and a_fn != b_fn)
            caloz.append({
                "id": "CAL-%02d" % no, "kind": "pair", "src": "caloz", "no": no,
                "block": it.get("block", ""), "block_title": block_titles.get(it.get("block", ""), ""),
                "prompt": it.get("q", ""), "scored": scored,
                "A": {"text": it["A"]["text"], "fn": a_fn if scored else ""},
                "B": {"text": it["B"]["text"], "fn": b_fn if scored else ""},
            })
        elif it["kind"] == "choice":
            caloz.append({
                "id": "CAL-%02d" % no, "kind": "choice", "src": "caloz", "no": no,
                "block": it.get("block", ""), "block_title": block_titles.get(it.get("block", ""), ""),
                "prompt": choice_prompt.get(no, "请选择最符合的一项。"), "scored": False,
                "opts": [{"label": o.get("label", ""), "text": o.get("text", ""),
                          "fn": o.get("trait", "")} for o in it.get("opts", [])],
            })
        else:
            raise ValueError("未知的 Caloz 题型：%r" % it["kind"])

    # 校验：三种模式每个功能的可计分题数是否一致（统一标尺 1–5）
    for m_id, items in (("quick", own), ("full", own + k2c), ("caloz", caloz)):
        cnt = {f: 0 for f in fn_order}
        for it in items:
            if it["kind"] == "stmt":
                cnt[it["fn"]] += 1
            elif it["kind"] == "pair" and it["scored"]:
                cnt[it["A"]["fn"]] += 1
                cnt[it["B"]["fn"]] += 1
        assert len(set(cnt.values())) == 1, f"{m_id} 各功能题数不均：{cnt}"
        assert list(cnt.values())[0] > 0
        if m_id == "quick":
            assert list(cnt.values())[0] == 6
        if m_id == "caloz":
            assert list(cnt.values())[0] == 6 and len(items) == 30

    return {
        "default_mode": "full",
        "modes": {
            "quick": {
                "id": "quick", "label": "精简版 · 48 题", "short": "48 题",
                "desc": "自编 48 题 · 中文 · 约 7 分钟", "minutes": 7,
                "items": own,
                "formula_note": "每项功能 6 题（3 正 3 反），原始分 6–30，中点 18。",
                "source_note": "48 道题目与计分规则为本项目原创。",
            },
            "full": {
                "id": "full", "label": "长版 · 96 题", "short": "96 题",
                "desc": "自编 48 + Keys2Cognition 48 · 中英对照 · 约 14 分钟", "minutes": 14,
                "items": own + k2c,
                "formula_note": "每项功能 12 题（自编 6 + Keys2Cognition 6），原始分 12–60，中点 36。",
                "source_note": "自编 48 题为本项目原创；Keys2Cognition CPA 48 题版权归 Dario Nardi / Radiance House 所有，英文原题配本项目中文对照。",
            },
            "caloz": {
                "id": "caloz", "label": "Caloz 原版 · 30 题", "short": "Caloz 30",
                "desc": "Michael Caloz 认知功能测试 · 英文原版 · 约 12 分钟", "minutes": 12,
                "items": caloz,
                "formula_note": "前 24 题两两对比计入功能分（每项功能 6 题，原始分 6–30）；第 25–30 题记录作答但不计入功能分。",
                "source_note": "题目为 Michael Caloz 认知功能测试英文原版（michaelcaloz.com）；功能分按选项标签由本站自行计分，不是原站官方算法。",
            },
        },
    }


def page_jungian_test() -> str:
    j_items = JUNG_DOC["items"]
    fn_order = JUNG_DOC["function_order"]
    by_fn = {fid: [it for it in j_items if it["fn"] == fid] for fid in fn_order}
    per_fn = JUNG_DOC["scoring"]["items_per_function"]
    # 无 JS 时按轮次交错八项功能平铺（精简版 48 题）；JS 启动后再按所选模式重建并打乱
    ordered = [by_fn[fid][r] for r in range(per_fn) for fid in fn_order]
    assert len(ordered) == len(j_items) == len(fn_order) * per_fn
    labels = JUNG_DOC["scale"]["labels_zh"]
    jtotal = len(ordered)
    modes = jungian_modes()

    fields = []
    for i, it in enumerate(ordered, 1):
        radios = "".join(
            f'<label><input type="radio" name="{it["id"]}" value="{v}" '
            f'aria-label="{attr(labels[v - 1])}"><span class="dot"></span></label>'
            for v in range(1, 6))
        fields.append(f"""<fieldset class="q q-jungian" id="q-{it['id']}" data-ci="{i - 1}" data-kind="stmt">
  <div class="q-head"><span class="q-index">{i:02d} / {jtotal}</span><span class="q-axis" title="荣格八维自评">精简版 · 自编</span></div>
  <legend class="visually-hidden">第 {i} 题：{esc(it['text'])}</legend>
  <div class="q-stmt">
    <p class="zh">{esc(it['text'])}</p>
  </div>
  <div class="scale">{radios}</div>
  <div class="scale-legend"><span>非常不符合</span><span>中立</span><span>非常符合</span></div>
  <div class="q-echo"></div>
</fieldset>""")

    payload = {
        "default_mode": modes["default_mode"],
        "modes": modes["modes"],
        "function_order": fn_order,
        "scale": {
            "min": 1, "max": 5, "midpoint": 3,
            "labels_zh": labels,
            "pair_labels_zh": ["坚决选 A", "略偏 A", "中立 / 两者皆可", "略偏 B", "坚决选 B"],
        },
        "scoring": JUNG_DOC["scoring"],
        "types": {t["code"]: {
            "code": t["code"],
            "name_zh": t["name_zh"],
            "nickname_en": t["nickname_en"],
            "role_name_zh": t["role_name_zh"],
            "tagline": strip_name_prefix(t["tagline_zh"], t["name_zh"]),
            "accent": "--type-" + t["slug"],
            "href": "type/" + t["slug"] + ".html",
            "glyph": glyph_markup(t["slug"]),
            "stack": TYPE_FUNCTIONS["types"][t["code"]]["stack"],
            "shadow": TYPE_FUNCTIONS["types"][t["code"]]["shadow"],
            "summary_zh": TYPE_FUNCTIONS["types"][t["code"]]["summary_zh"],
        } for t in TYPES},
        "functions": {fid: {
            "id": fid,
            "slug": FUNC_BY_ID[fid]["slug"],
            "name_zh": FUNC_BY_ID[fid]["name_zh"],
            "name_en": FUNC_BY_ID[fid]["name_en"],
            "color": FUNC_BY_ID[fid]["color_token"],
            "tagline": FUNC_BY_ID[fid]["tagline"],
            "glyph": function_markup(fid),
        } for fid in fn_order},
        "positions": {k: FUNC_POS_NAME[k].replace("功能", "") for k in STACK_KEYS + SHADOW_KEYS},
        "site_name": SITE_NAME,
    }
    payload_json = json.dumps(payload, ensure_ascii=False, separators=(",", ":"))

    return head(f"荣格八维测试（96 题长版 / 48 题精简 / Caloz 30）｜{SITE_NAME}",
                "荣格八维自评：长版 96 题（原创 48 题 + Keys2Cognition 48 题）、精简版 48 题、Michael Caloz 原版 30 题，测量 Ni、Ne、Si、Se、Ti、Te、Fi、Fe 的相对强弱，并按功能栈匹配最接近的十六型。", "") + \
        header("functions-test", "") + f"""<main id="main">
<div class="container">
  {breadcrumb([('首页', 'index.html'), ('荣格八维', 'functions.html'), ('八维测试', None)])}
  <div class="test-head">
    <span class="page-eyebrow">FUNCTION ASSESSMENT · 八维自评</span>
    <h1 class="ds-text-heading1">荣格八维测试</h1>
    <div class="test-meta">
      <span>三档：96 / 48 / 30 题</span><span>8 项认知功能</span><span>五点量表</span><span>题序随机</span><span>本机计分</span><span>不上传</span>
    </div>
    <p class="test-note">三种版本任选，共用同一套计分口径：<b>长版 96 题</b> = 本站原创 48 题 + Keys2Cognition（CPA）48 题（英文原题配中文对照）；<b>精简版 48 题</b> = 纯原创中文；<b>Caloz 原版 30 题</b> = Michael Caloz 认知功能测试英文原版。作答时隐藏功能归属，答完得到八项功能的相对强弱与按功能栈加权的十六型拟合排序。它是探索性自评，不是经信效度检验的心理量表。计分公式、来源与局限见<a href="method.html#score">方法论</a>，功能释义见<a href="functions.html">荣格八维</a>。</p>
  </div>

  <div class="start-card card" id="jt-start-card">
    <h2>选一个版本开始</h2>
    <div id="jt-resume-banner" class="resume-banner" hidden></div>
    <ul class="jt-rules">
      <li><b>长版 96 题</b>：原创 48 题 + Keys2Cognition 48 题（每项功能 12 题），英文原题配中文对照，约 14 分钟。</li>
      <li><b>精简版 48 题</b>：原创中文，每项功能 6 题（正反各 3），约 7 分钟。</li>
      <li><b>Caloz 原版 30 题</b>：英文原版，含 24 道功能两两对比与 6 道选择题；只有前 24 题计入功能分，约 12 分钟。</li>
      <li><b>作答时不显示功能标签</b>，按平时的真实样子选，没有标准答案。</li>
    </ul>
    <div class="start-choices is-triple" role="group" aria-label="选择测试版本">
      <button class="btn btn-primary start-choice" type="button" id="btn-start" data-jt-mode="full">
        <span class="choice-name">长版 · 96 题</span>
        <span class="choice-desc">原创 48 + K2C 48 · 约 14 分钟</span>
      </button>
      <button class="btn btn-secondary start-choice" type="button" id="btn-start-quick" data-jt-mode="quick">
        <span class="choice-name">精简版 · 48 题</span>
        <span class="choice-desc">原创中文 · 约 7 分钟</span>
      </button>
      <button class="btn btn-secondary start-choice" type="button" id="btn-start-caloz" data-jt-mode="caloz">
        <span class="choice-name">Caloz 原版 · 30 题</span>
        <span class="choice-desc">英文原版 · 约 12 分钟</span>
      </button>
    </div>
    <p class="jt-bank-link">想先浏览更多题？<a href="functions-bank.html">扩展题库</a>收录工作区整理的 9 套原站题面（共 756 题）；其中 Keys2Cognition 与 Michael Caloz 已接入本测试，其余 7 套仅提供题面阅读与对照，不自动计分。</p>
    <a class="start-history" id="start-history" href="#history" hidden>查看测试历史（<span id="history-count">0</span> 条）</a>
    <a class="start-cross" href="archive.html">去本地档案室看八维雷达图与历次均值增减 →</a>
    <noscript><p class="ds-text-sm" style="margin-top:var(--ds-space-4)">你的浏览器禁用了 JavaScript：结果计算与三档切换不可用，下面平铺的是精简版 48 道原创题，仍可阅读与作答。你也可以直接<a href="functions.html">阅读荣格八维</a>或前往<a href="functions-bank.html">扩展题库</a>。</p></noscript>
  </div>

  <div id="jt-progress" class="jt-progress" aria-live="polite"></div>

  <div id="quiz-wrap">
    <div class="quiz" id="quiz">
      <div class="qset-label">荣格八维自评 · 精简版 48 题（无 JavaScript 兜底）</div>
      {''.join(fields)}
    </div>
    <div class="qbar">
      <button class="btn btn-secondary btn-sm" type="button" id="btn-prev">← 上一题</button>
      <span class="qbar-hint" id="qbar-hint"></span>
      <span class="spacer"></span>
      <button class="btn btn-primary btn-sm" type="button" id="btn-next">下一题 →</button>
    </div>
    <div class="q-keys-hint"><kbd>1</kbd>–<kbd>5</kbd>（选择题可到 <kbd>8</kbd>）选答 · <kbd>←</kbd><kbd>→</kbd> 翻题 · 自动存进度</div>
    <div class="jump" id="jump" role="group" aria-label="题号跳转"></div>
  </div>

  <div id="result" class="result" hidden></div>

  <section class="history" id="history" aria-labelledby="history-title" hidden>
    <div class="history-head">
      <h2 id="history-title">八维测试历史</h2>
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
<script type="application/json" id="jungian-data">{payload_json}</script>
""" + footer("") + tail("", '<script src="assets/js/jungian-quiz.js" defer></script>\n')


# ── 荣格八维扩展题库浏览 ──────────────────────────────────────────────────
def page_jungian_bank() -> str:
    tests = JUNG_BANK_DOC["tests"]
    bank_total = sum(len(t["items"]) for t in tests)
    choice_prompt = {
        "familyChoice": "以下四种类型家族中，哪一种最像你？",
        "inferiorChoice": "在压力很大或状态最差时，你更像下面哪一种？",
    }
    scored_sets = {
        "k2c": "这套题已接入 <a href=\"functions-test.html\">荣格八维测试</a>：48 道陈述题带中文对照，作为「长版 96 题」的后半部分参与计分。",
        "caloz": "这套题已接入 <a href=\"functions-test.html\">荣格八维测试</a>：在测试页选择「Caloz 原版 · 30 题」，前 24 题两两对比会计入功能分，其余 6 题记录作答不计分。",
    }
    tabs = []
    sections = []
    for idx, t in enumerate(tests):
        tid = t["id"]
        count = len(t["items"])
        tabs.append(
            f'<button class="jb-tab" type="button" role="tab" id="jb-tab-{tid}" '
            f'aria-controls="jb-{tid}" data-set="{tid}" aria-selected="{"true" if idx == 0 else "false"}">'
            f'<b>{esc(t["name"])}</b><span>{count} 题</span></button>')
        item_html = []
        for n, it in enumerate(t["items"], 1):
            if "text" in it:  # 陈述题
                trait = ""
                if it.get("trait"):
                    trait = f' <span class="jb-trait" title="原站功能标签">{esc(it["trait"])}</span>'
                body = f'<p class="jb-text">{esc(it["text"])}</p>{trait}'
            elif "left" in it:  # Mistype 双极滑块
                body = (
                    f'<p class="jb-q">{esc(it.get("header", ""))}</p>'
                    f'<div class="jb-polar">'
                    f'<div class="jb-pole"><b>左</b><span>{esc(it["left"])}</span></div>'
                    f'<div class="jb-vs" aria-hidden="true">↔</div>'
                    f'<div class="jb-pole"><b>右</b><span>{esc(it["right"])}</span></div>'
                    f'</div>')
            elif it.get("kind") == "pair":  # Caloz 二选一
                def side(tag, side_obj):
                    tr = side_obj.get("trait")
                    chip = f' <span class="jb-trait" title="原站功能标签">{esc(tr)}</span>' if tr else ""
                    text = esc(side_obj["text"]).replace("\n", "<br>")
                    return f'<div class="jb-pair-side"><b>{tag}</b>{chip}<p>{text}</p></div>'
                q = f'<p class="jb-q">{esc(it["q"])}</p>' if it.get("q") else ""
                body = q + '<div class="jb-pair">' + side("A", it["A"]) + side("B", it["B"]) + '</div>'
            elif it.get("kind") == "choice":  # Caloz 多选一
                prompt = choice_prompt.get(it.get("name", ""), "请选择最符合的一项。")
                opts = []
                for o in it.get("opts", []):
                    tr = o.get("trait")
                    chip = f' <span class="jb-trait" title="原站功能标签">{esc(tr)}</span>' if tr else ""
                    text = esc(o["text"]).replace("\n", "<br>")
                    opts.append(f'<li><b>{esc(o.get("label", ""))}</b>{chip}<p>{text}</p></li>')
                body = f'<p class="jb-q">{esc(prompt)}</p><ul class="jb-opts">{"".join(opts)}</ul>'
            else:
                raise ValueError(f"未知题型：{tid} #{it.get('no')}")
            item_html.append(
                f'<li class="jb-item"><span class="jb-no">{n:02d}</span>'
                f'<div class="jb-body">{body}</div></li>')
        connected = scored_sets.get(
            tid,
            '这套题的逐题功能标签与原站计分键未随题面提供，本站不猜标签、不自动计分，仅作题面阅读与对照。'
            '想直接测八维，请用 <a href="functions-test.html">八维测试</a>。')
        meta_bits = [t.get("lang", ""), t.get("author", "")]
        if t.get("tags"):
            meta_bits.append(" / ".join(t["tags"]))
        sections.append(f"""<section class="jb-set" id="jb-{tid}" data-set="{tid}" data-count="{count}" role="tabpanel" aria-labelledby="jb-tab-{tid}">
  <header class="jb-set-head">
    <div class="jb-set-title"><h2>{esc(t['name'])}</h2><span class="jb-set-count">{count} 题</span></div>
    <p class="jb-meta">{esc(' · '.join(b for b in meta_bits if b))}</p>
    <p class="jb-desc">{esc(t.get('desc', ''))}</p>
    <p class="jb-scale-line"><b>作答刻度</b>{esc(' / '.join(t.get('scale', [])))}</p>
    <p class="jb-source"><b>原始来源</b>{esc(t.get('url', ''))}</p>
    <p class="jb-connected">{connected}</p>
  </header>
  <ol class="jb-items">{''.join(item_html)}</ol>
</section>""")

    return head(f"荣格八维扩展题库（9 套 · {bank_total} 题）｜{SITE_NAME}",
                f"工作区整理的 9 套荣格八维题面合集，共 {bank_total} 题，支持按题库切换与题干搜索；其中 Keys2Cognition 与 Michael Caloz 已接入八维测试并计分。", "") + \
        header("functions-test", "") + f"""<main id="main">
<div class="container">
  {breadcrumb([('首页', 'index.html'), ('荣格八维', 'functions.html'), ('八维测试', 'functions-test.html'), ('扩展题库', None)])}
  <div class="test-head">
    <span class="page-eyebrow">SOURCE ARCHIVE · 原站题本</span>
    <h1 class="ds-text-heading1">荣格八维扩展题库</h1>
    <div class="test-meta">
      <span>9 套</span><span>{bank_total} 题</span><span>2 套可计分</span><span>7 套仅题面</span><span>零外部请求</span>
    </div>
    <p class="test-note">这里收录工作区整理的全部 9 套荣格八维题面（共 {bank_total} 题），按题库切换、可按题干搜索。其中 <b>Keys2Cognition 48 题</b> 与 <b>Michael Caloz 30 题</b> 已接入<a href="functions-test.html">八维测试</a>并参与计分；其余 7 套的原站计分键没有随题面公开，本站不臆造功能归属，只提供题面阅读与对照。题目文本版权归各原作者 / 平台所有，仅作个人非商业学习使用（非 MIT 许可）。</p>
  </div>

  <div class="jb-bank" id="jb-bank">
    <div class="jb-controls">
      <div class="jb-tabs" role="tablist" aria-label="切换题库">
        {''.join(tabs)}
      </div>
      <div class="jb-tools">
        <label class="jb-search"><span class="visually-hidden">搜索当前题库的题干</span><input type="search" id="jb-search" placeholder="搜索当前题库的题干…" autocomplete="off"></label>
        <label class="jb-toggle"><input type="checkbox" id="jb-traits"> 显示功能标签（会剧透）</label>
        <span class="jb-match" id="jb-match" aria-live="polite"></span>
      </div>
    </div>
    <div class="jb-panels">
      {''.join(sections)}
    </div>
    <p class="jb-footnote">Keys2Cognition CPA 的名称与量表为 Radiance House 所有；Michael Caloz 认知功能测试版权归 Michael Caloz 所有；其余题面版权归各自平台与原作者所有。本页仅作个人、非商业的离线阅读与对照，不提供原站计分算法与常模，也不能作为心理诊断依据。</p>
  </div>
</div>
</main>
""" + footer("") + tail("", '<script src="assets/js/jungian-bank.js" defer></script>\n')


# ── 方法论 ────────────────────────────────────────────────────────────────
def page_method() -> str:
    eq = QUIZ_DOC["scoring"]["equations"]
    eq_block = "\n".join(f"{k}  {eq[k]}" for k in ("EI", "SN", "TF", "JP"))
    rng = QUIZ_DOC["scoring"]["range"]
    mid = QUIZ_DOC["scoring"]["midpoint"]

    return head(f"方法论与来源｜{SITE_NAME}",
                "这个站点是什么、内容从哪来、荣格八维怎么与类型结合、测试怎么算分、许可与免责。", "") + \
        header("method", "") + f"""<main id="main">
<div class="container">
  {breadcrumb([('首页', 'index.html'), ('方法论', None)])}
  <div class="test-head">
    <span class="page-eyebrow">METHOD &amp; SOURCES · 方法与来源</span>
    <h1 class="ds-text-heading1">方法论与来源</h1>
    <p class="hero-sub" style="margin-bottom:0">这个站点做什么、不做什么，内容与题目各从哪来，分数怎么算。</p>
  </div>

  <article class="doc-article" style="padding:var(--ds-space-6) 0 var(--ds-space-9)">
    <h2 id="what">一、这个站点是什么</h2>
    <div class="prose">
      <p>这是一份十六型人格的图鉴：十六个类型，每一型八个板块，从引言、优势与劣势，一路写到恋爱、友谊、为人父母、职业路径、职场习惯和结语。它同时也带三套测试——简版 32 题（OEJTS 1.2）、完整版 82 题（OEJTS 1.2 + IPIP-50），以及独立的荣格八维自测（长版 96 题 / 精简版 48 题 / Caloz 原版 30 题）；另有一份收录 9 套原站题面（756 题）的扩展题库供阅读对照。答完可以直接跳到对应类型的解读。</p>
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

    <h2 id="functions">四、荣格八维：与十六型怎么结合</h2>
    <div class="prose">
      <p>十六型用四个字母描述"你是哪一型"；荣格八维则进一步问：这一型在感知世界与做判断时，最常用的是哪几种心理功能，它们的先后次序如何。八种功能由四种心理功能（直觉 N、感觉 S、思考 T、情感 F）乘以两种态度（内倾 i、外倾 e）构成：Ni / Ne、Si / Se、Ti / Te、Fi / Fe。</p>
      <p>每一型的阳面功能栈按"主导 → 辅助 → 第三 → 劣势"排列，例如 INTJ 为 Ni → Te → Fi → Se；阴影功能按同一顺序取相反态度的对宫功能（Ne → Ti → Fe → Si），名称采用 Beebe 八功能模型。类型详情页的「认知功能栈」、测试结果页与八维页的总表，都使用这同一套对应关系。</p>
      <p>需要说明的是：本站的 OEJTS 32 题与 IPIP-50 都只测四个二分维度（IPIP-50 另附一个情绪稳定性参考分，不参与四字母），测不出八维；十六型测试结果页里的功能栈是由四字母类型按通行理论推导出来的，并非八维实测结果。</p>
      <p>为了让八维也有一份可直接做的自测，本站另设了独立的「荣格八维测试」，提供三种版本：<b>精简版 48 题</b>（本站原创，八项功能各 6 道自评陈述，3 道正向、3 道反向）、<b>长版 96 题</b>（原创 48 题 + Keys2Cognition CPA 48 题，英文原题配本项目中文对照）和 <b>Caloz 原版 30 题</b>（Michael Caloz 认知功能测试英文原版）。作答时隐藏题目归属的功能标签；结果给出八项功能的原始分与相对强弱，并用每型的功能栈权重（主导 4、辅助 3、第三 2、劣势 1）对八项得分加权，排出最接近的三个类型——匹配指数只是相对排序的换算，不是概率或准确率。本站原创的 48 题与加权公式没有经过独立信效度检验；第三方题本（Keys2Cognition、Michael Caloz 及其余 7 套扩展题库）的题面版权归原作者 / 平台所有，其常模与官方计分流程未收录，只作个人非商业的学习与自测。八维页、类型页与自编文案为本项目原创整理，理论依据为 C. G. Jung《心理类型》(1921) 及通行的功能栈与阴影功能模型。</p>
    </div>

    <h2 id="score">五、测试怎么算分</h2>
    <div class="prose">
      <p>测试有三档，共用一套五点作答方向：</p>
      <ul>
        <li><strong>简版 · 32 题</strong>：OEJTS 1.2 全部 32 题。每题给出一对短语，五个选项从"完全偏左"到"完全偏右"，中间是"两者皆可"，记 1 到 5 分；每道题只归入一个维度，四个维度各 8 题。</li>
        <li><strong>完整版 · 82 题</strong>：OEJTS 1.2 的 32 题，加上 IPIP-50（Goldberg 1992）全部 50 道陈述题。陈述题从"非常不符合"到"非常符合"记 1 到 5 分，负向题按"6 − 作答"反向计分。IPIP 的 5 个因子中，外向性（E）对应 E/I、开放性/智力想象力（O）对应 S/N、宜人性（A）对应 T/F、尽责性（C）对应 J/P；第五个因子情绪稳定性（ES）只作为附加参考分展示，不参与四字母。</li>
        <li><strong>荣格八维自测 · 三种版本</strong>：独立页面，不计入四字母，三档共用 1–5 计分题标尺。八项认知功能（Ni、Ne、Si、Se、Ti、Te、Fi、Fe）在每个版本里的计分题数相同：精简版 48 题为原创 48 题（每项 6 题，3 正 3 反，原始分 6–30，中点 18）；长版 96 题再加 Keys2Cognition 48 题（每项 6 题，按符合程度记 1–5，正向计入，每项共 12 题，原始分 12–60，中点 36）；Caloz 原版 30 题中前 24 道两两对比题计入功能分（A 端功能记 v、B 端功能记 6 − v，每项 6 题，原始分 6–30，中点 18），第 25–30 题只记录作答、不计入功能分。</li>
      </ul>
      <p>两种版本每次开始答题时，题目顺序都会用 Fisher–Yates 算法随机打乱；题号与跳转条按当前显示顺序重排，计分仍按每道题自己的编号，所以同一套作答无论出现顺序如何，结果不变。</p>
      <p><strong>简版计分</strong>：每个维度按 OEJTS 1.2 官方给定的方程求和，正负号决定该题偏向哪一端：</p>
      <pre><code>{esc(eq_block)}</code></pre>
      <p>每个维度的原始分落在 {rng[0]} 到 {rng[1]} 之间，中点 {mid}。高于 {mid} 取该维度的高极，否则取低极——这正是官方"more than 24"的措辞。四个字母拼起来，就是你的类型码。全部 32 题都选"两者皆可"时，四个维度会精确落在 {mid}，这是校验方程没有错位的方法。</p>
      <p><strong>完整版计分</strong>：每个维度先各自标准化，再等权平均。OEJTS 一侧取 z₁ =（原始分 − 24）/ 16，范围 −1 到 +1，正方向为 OEJTS 该维高极；IPIP 一侧取 z₂ =（因子分 − 30）/ 20，因子分是该因子 10 题反向计分后的和，范围 10 到 50，正方向为对应的四字母一端（E、N、F、J）。合成分 z =（z₁ + z₂）/ 2，再换算为 0–100 的位置：50 + 50 × z。位置高于 50 取高极，否则取低极；全部选 3 时两表都落在中点，合成分精确为 50。</p>
      <p>需要强调：这个"两表等权合成"只在本站定义，没有经过独立信效度检验；IPIP-50 测的是大五因子而不是 MBTI 本身，四维映射依据的是 McCrae &amp; Costa (1989) 的经典对应关系。它更适合当作交叉参考，不是官方 MBTI 分数。</p>
      <p><strong>八维自测计分</strong>：设某功能有 n 道计分题（精简版 6、长版 12、Caloz 6），每道计分题统一换算为 1–5 分（陈述题正向记 v、反向记 6 − v；Caloz 对比题 A 端功能记 v、B 端功能记 6 − v），计分和为 S，先算每小题平均分 m = S / n，再减去八项平均分的总平均 m̄，得到相对分 c = m − m̄（正值表示该功能相对你自己八项平均更强，负值更弱）。对每个类型 T，取其阳面功能栈 [主导, 辅助, 第三, 劣势] = [f₁, f₂, f₃, f₄]，计算加权拟合 fit(T) = (4c₁ + 3c₂ + 2c₃ + 1c₄) / 10；匹配指数 = 50 + 25 × fit(T)，截断到 0–100，按匹配指数从高到低排前三。之所以先做个人中心化，是为了抵消「逢题就选符合」或「普遍选不符合」的作答风格：排序看的是八项之间的相对轮廓，而不是绝对高低。全部选「中立」时八项 c 全为 0、所有类型匹配指数都是 50（精简版八项各 18 分、长版各 36 分、Caloz 各 18 分），这是校验计分没有错位的方法。这套权重与公式只在本站定义，未经过独立信效度检验，匹配指数不是概率，也不代表分类准确率；长版与 Caloz 的题面来自第三方，本站按题目功能标签计分，不是原站官方算法，也未使用原站常模。</p>
      <p>计分在浏览器里完成，题目数据随页面一起下发，没有请求，也没有服务端。每次做完十六型测试或八维自评，结果会写进你浏览器的 localStorage（十六型测试键名 <code>wkx2mbti.history.v1</code>，八维自评键名 <code>wkx2mbti.jungian8.v1</code>，各最多保留 20 条），用来支撑「测试历史」；旧版简版记录仍可回看。它不离开这台设备，可以在测试页上逐条删除或一键清空。作答中途的未完成进度也会暂存在本机（键名 <code>wkx2mbti.resume.type.v1</code> 与 <code>wkx2mbti.resume.jungian.v1</code>），刷新或关掉页面后下次进入测试页可一键接着原来的随机题序与答案继续；出结果、主动放弃或在档案室清空后自动删除。你在类型详情页摘抄的段落与备注（<code>wkx2mbti.clips.v1</code>）以及收藏的配对组合（<code>wkx2mbti.pairs.v1</code>）同样只留在本机，可在<a href="archive.html">本地档案室</a>统一检索、写备注、导出 JSON 备份或导入恢复。</p>
    </div>

    <h2 id="license">六、许可与署名</h2>
    <div class="prose">
      <p>本站使用的每一份外部材料都有明确许可，逐项列出：</p>
    </div>
    <dl>
      <dt>OEJTS 1.2 题项</dt>
      <dd>CC BY-NC-SA 4.0。要求署名、不得商用、衍生作品沿用同一许可。本站为非商业的个人项目，题目原样使用、未改措辞；中文译文为本项目新译。</dd>
      <dt>IPIP-50 题项（完整版使用）</dt>
      <dd>公有领域（Public domain），可自由复制、修改、翻译与使用。英文原题与计分键来自 IPIP 官网（ipip.ori.org，Goldberg 1992 的 50 项 Big-Five Factor Markers）；中文采用官网收录的 Sih-Ci Jhu 繁体译本，仅做一一对应的繁转简，措辞未改。四维映射与合成公式由本站在第五节定义。</dd>
      <dt>字体（DM Sans / Host Grotesk / Fragment Mono / Montserrat）</dt>
      <dd>SIL Open Font License 1.1，允许嵌入与再分发。四个字族的许可原文随站点一同提供，位于 assets/fonts/ 目录。</dd>
      <dt>动效与构建压缩（本项目原生实现）</dt>
      <dd>全站动效由本地 <code>site.js</code> 以原生 IntersectionObserver / Canvas / requestAnimationFrame 实现，不使用任何第三方动画库；样式与脚本在构建期由 <code>build/minify.py</code> 折叠压缩并合并为单文件（<code>assets/css/app.min.css</code> 与 <code>assets/js/*.js</code>），无外部依赖、无运行时请求。</dd>
      <dt>荣格八维文案与自编题目（functions.json / type_functions.json / jungian8_items.json）</dt>
      <dd>本项目原创整理：功能文案、精简版 48 道自编题目、中文对照与加权匹配公式均为本站编写。理论依据为 C. G. Jung《心理类型》(1921) 与通行认知功能模型（Grant/Brownsword、Beebe）；功能图形为本项目自制几何 SVG。自编题目与公式未经独立信效度检验。</dd>
      <dt>第三方八维题本（quiz/jungian-functions/ 与 quiz/jungian_k2c_zh.json）</dt>
      <dd>题目文本版权归各原作者 / 平台所有，<b>不属于本项目 MIT 许可</b>，仅作个人、非商业的学习整理与离线自测；若公开分发或商用需自行确认来源条款。本站接入范围：Keys2Cognition CPA 48 题（Radiance House / Dario Nardi；英文原题，中文对照为本项目翻译）用于长版 96 题；Michael Caloz 30 题（英文原版，michaelcaloz.com）作为 Caloz 模式；扩展题库页（functions-bank.html）以只读题面形式收录全部 9 套共 756 题（Sakinorva 256 / 96、Michael Caloz 30、Mistype Investigator 80、Keys2Cognition 48、IDR Labs 48、才储 92、荣格斯专业版 72、标准版 34）。各套原站的计分流程、常模与解读未收录；本站不臆造未公开的功能标签，未公开计分键的 7 套只提供题面阅读。除精简版外，八维测试的计分都只是本站按题面标签换算的探索性结果。</dd>
      <dt>类型描述文本</dt>
      <dd>来自 16personalities.com，版权归 NERIS Analytics Limited。本站为非官方衍生作品，与其没有隶属关系，未获授权或背书，不使用其商标、插画、动画与字体。若权利人提出异议，相关内容将下架。</dd>
    </dl>

    <h2 id="limits">七、局限与免责</h2>
    <div class="prose">
      <p>这不是心理诊断，也不是心理测量工具。OEJTS 的作者本人就写明不提供任何可靠性或准确性保证；完整版的合成分是本站在两套公开量表之上做的二次换算，同样没有独立验证；MBTI 与"十六型人格"这套框架在学术界的效度也一直有争议。八维测试的精简版 48 题和加权匹配公式完全由本站自编，没有做过因子分析、重测信度或常模检验；长版 96 题与 Caloz 30 题使用的是第三方公开题本，本站只按题面已有的功能标签套用自己的加权公式，既不是原站官方计分，也没有做过效标关联。三种模式都容易受作答风格、当下心情与对「理想自我」的期待影响，结果只适合对照八维词条做自我观察，不要把它当成测出了某种「真实功能强度」。扩展题库中的 9 套题面仅作阅读与对照，第三方题本的重测信度与效度同样有限。请把它当成一面镜子，而不是一张判决书。</p>
      <p>类型描述是刻板印象的系统化整理：它描述某一群人的常见倾向，不能预测某一个具体的人。读到"不像自己"的段落，那很正常——十六型本来就只有十六个格子，装不下所有人。</p>
      <p>如果你正在经历持续的情绪困扰，这个站点帮不上忙，请找专业人士。</p>
    </div>

    <h2 id="tech">八、技术说明</h2>
    <div class="prose">
      <p>全站 26 个 HTML 页面（含配对实验室与本地档案室），由 Python 脚本从结构化数据生成，没有前端框架、没有打包器、没有前端路由。所有链接与资源都是相对路径，因此放在任何目录、用任何方式打开都能工作。</p>
      <p>没有 CDN，没有远程字体，没有运行时请求，没有统计脚本。动效由本地原生脚本实现，不依赖任何第三方动画库，同样不产生任何网络请求。禁用 JavaScript 之后，除"测试结果计算""配对实时切换""本地存储聚合"与装饰性动效之外的一切功能照常可用：正文完整、目录可跳、菜单可开，配对页默认组合的静态报告与双语对照也完整可读。</p>
      <p>图形全部自制：类型图形是按四个字母分层生成的几何图形；八种认知功能各有独立的几何母题（内联 SVG，颜色只来自 tokens.css）；首页星空底图由 AI 生成后经本地调色压缩为两档 WebP（1600 / 800 宽，合计约 153 KB），随站点一同分发；页面背景的星点是 Canvas 实时绘制的。没有任何一张素材来自第三方图库，也没有任何远程图片请求。</p>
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
        <a class="btn btn-ghost" href="pair.html">配对实验室</a>
      </div>
    </div>
  </div>
</div>
</main>
""" + footer("") + tail("")



# ── 配对实验室（pair.html）与本地档案室（archive.html）─────────────────────
def page_pair() -> str:
    m = get_pair_model()
    a0, b0, c0 = "INTJ", "ENFP", "relationships"
    ctx0 = pair_model.CONTEXT_BY_KEY[c0]

    def stack_mini(code: str) -> str:
        tf = m["tf"][code]
        items = []
        for i, fid in enumerate(tf["stack"]):
            f = m["functions"][fid]
            items.append(
                f'<span class="pm-item" style="--fn-color: var({attr(f["color_token"])})">'
                f'<i>{esc(pair_model.STACK_POS_SHORT[i])}</i><b>{esc(fid)}</b></span>'
            )
        return '<span class="pm-sep" aria-hidden="true">·</span>'.join(items)

    def summary_card(code: str, side: str) -> str:
        t = m["types"][code]
        badge = "A 方" if side == "a" else "B 方"
        return (
            f'<article class="pair-side card" id="pair-card-{side}" style="--card-accent: var(--type-{attr(t["slug"])})">'
            f'<div class="pair-side-top"><span class="pair-side-badge">{badge}</span>'
            f'<span class="pair-side-role" id="pa-role-{side}">{esc(t["role_name_zh"])}</span></div>'
            f'<div class="pair-side-title"><b class="pair-side-code" id="pa-code-{side}">{esc(code)}</b>'
            f'<span class="pair-side-name" id="pa-name-{side}">{esc(t["name_zh"])} · {esc(t["nickname_en"])}</span></div>'
            f'<p class="pair-side-tag" id="pa-tag-{side}">{esc(t["tagline_zh"])}</p>'
            f'<div class="pm-stack" id="pa-stack-{side}">{stack_mini(code)}</div>'
            f'<a class="pair-side-link" id="pa-link-{side}" href="type/{attr(t["slug"])}.html">打开 {esc(code)} 完整图鉴 →</a>'
            f'</article>'
        )

    def chip_row(side: str, sel: str) -> str:
        btns = []
        for code in m["order"]:
            t = m["types"][code]
            on = code == sel
            label = f'{code} · {t["name_zh"]}（{t["role_name_zh"]}）'
            btns.append(
                f'<button type="button" class="pair-chip{" is-active" if on else ""}" data-pick="{code}" '
                f'aria-pressed="{"true" if on else "false"}" style="--card-accent: var(--type-{attr(t["slug"])})" '
                f'title="{attr(label)}">{esc(code)}</button>'
            )
        who = "A 方" if side == "a" else "B 方"
        return f'<div class="pair-chip-row" id="pair-row-{side}" role="group" aria-label="选择 {who}类型">' + "".join(btns) + '</div>'

    ctx_btns = "".join(
        f'<button type="button" class="pair-ctx-btn{" is-active" if c["key"] == c0 else ""}" data-ctx="{c["key"]}" '
        f'aria-pressed="{"true" if c["key"] == c0 else "false"}"><b>{esc(c["name_zh"])}</b>'
        f'<span>{esc(c["short"])}语境</span></button>'
        for c in pair_model.CONTEXTS
    )

    presets = [
        ("INTJ", "ENFP", "relationships"),
        ("INTJ", "INFJ", "relationships"),
        ("INTJ", "INTJ", "relationships"),
        ("ENTJ", "INFP", "relationships"),
        ("ENTJ", "INTP", "work"),
        ("ESFJ", "ISTP", "work"),
        ("ISFJ", "ESTJ", "friends"),
        ("ENFJ", "INTJ", "careers"),
    ]
    preset_parts = []
    for pa, pb, pc in presets:
        pr = pair_model.analyze(m, pa, pb, pc)
        preset_parts.append(
            f'<button type="button" class="pair-preset" data-preset="{pa},{pb},{pc}">'
            f'<b>{esc(pa)} × {esc(pb)}</b><span>{esc(pair_model.CONTEXT_BY_KEY[pc]["short"])} · {esc(pr["shape"]["label"])}</span></button>'
        )

    default_rel = pair_model.render_rel_view(m, pair_model.analyze(m, a0, b0, c0), "")
    default_cmp = pair_model.render_compare_html(m, a0, b0)
    payload_json = json.dumps(pair_model.build_payload(m), ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    ctx_desc0 = ctx0["intro"]

    return head(f"配对实验室与类型对照｜{SITE_NAME}",
                "任意两个类型的四字母与认知功能栈交叉对照、四种关系语境下的存档原文、逐段并排比较，支持导出配对报告与卡片。", "",
                extra='<noscript><style>.pair-js-only{display:none!important}</style></noscript>') + \
        header("pair", "") + f"""<main id="main">
<div class="container pair-shell">
  {breadcrumb([('首页', 'index.html'), ('配对实验室', None)])}
  <div class="test-head">
    <span class="page-eyebrow">PAIR LAB · 结构交叉与逐段对照</span>
    <h1 class="ds-text-heading1">配对实验室</h1>
    <div class="test-meta">
      <span>256 种类型组合</span><span>4 种相处语境</span><span>功能栈交叉矩阵</span><span>存档原文引注</span><span>零虚假配对率</span><span>纯本机计算</span>
    </div>
    <p class="test-note">选任意两型、挑一个语境，并排看四字母同向/分歧数、阳面功能栈、4×4 功能交叉矩阵、由具体字母与功能关系触发的相处提示，以及两型在 16personalities 存档里该板块的中文要点译文与英文金句。<b>本站不编「配对成功率」或「适配百分比」</b>——两个人能不能相处好，远比四个字母复杂；这里给的是可逐项核对的结构事实和出处原文。</p>
  </div>

  <noscript>
    <p class="p-noscript-note">当前浏览器禁用了 JavaScript：下方静态展示默认组合 <b>INTJ × ENFP</b>（亲密关系语境）的完整结构报告，并在其后附上两型「中文导读原文 + 8 板块中文要点」的逐段并排对照。开启 JavaScript 后可自由切换 256 种组合、4 种语境与视图模式，并导出 HTML 报告与 PNG 卡片。</p>
  </noscript>

  <div class="pair-picker">
    <div class="pair-summary-row">
      {summary_card(a0, "a")}
      <div class="pair-swap-mid pair-js-only">
        <button class="btn btn-secondary btn-sm pair-swap-btn" type="button" id="btn-pair-swap" title="交换 A、B 两方位置" aria-label="交换 A、B 两方位置">⇄<span class="pair-swap-word">交换</span></button>
      </div>
      {summary_card(b0, "b")}
    </div>

    <div class="pair-controls card pair-js-only">
      <div class="pair-chip-line">
        <span class="pair-line-label">A 方选择</span>
        {chip_row("a", a0)}
      </div>
      <div class="pair-chip-line">
        <span class="pair-line-label">B 方选择</span>
        {chip_row("b", b0)}
      </div>

      <div class="pair-ctx-row">
        <div class="pair-ctx-group" role="group" aria-label="选择相处语境">{ctx_btns}</div>
        <div class="pair-mode-seg" role="group" aria-label="查看模式">
          <button type="button" class="is-active" data-pmode="rel" aria-pressed="true">结构对照报告</button>
          <button type="button" data-pmode="compare" aria-pressed="false">逐段并排对照</button>
        </div>
      </div>
      <p class="pair-ctx-desc" id="pair-ctx-desc">{esc(ctx_desc0)}</p>

      <div class="pair-actions">
        <button class="btn btn-secondary btn-sm" type="button" id="btn-pair-random">随机抽一组</button>
        <button class="btn btn-secondary btn-sm" type="button" id="btn-pair-fav" aria-pressed="false">☆ 收藏这组配对</button>
        <button class="btn btn-ghost btn-sm" type="button" id="btn-pair-share">复制分享链接</button>
        <span class="pair-actions-sep" aria-hidden="true"></span>
        <button class="btn btn-primary btn-sm" type="button" id="btn-pair-report">导出打印报告</button>
        <button class="btn btn-primary btn-sm" type="button" id="btn-pair-card">导出配对卡片图</button>
      </div>
      <p class="pair-note" id="pair-note" aria-live="polite"></p>
      <div class="pair-favs" id="pair-favs" hidden></div>
    </div>

    <div class="pair-presets pair-js-only">
      <span class="pair-presets-label">精选结构组合（标签为该组合真实的结构形态）：</span>
      <div class="pair-presets-list">{''.join(preset_parts)}</div>
    </div>
  </div>

  <div id="pair-view" class="pair-view" aria-live="polite">{default_rel}</div>
  <noscript>
    <div class="pair-noscript-cmp">
      <div class="section-head"><h2>INTJ × ENFP · 逐段并排对照（无脚本静态版）</h2>
      <p class="p-head-note">中文导读来自存档中文站原文，8 板块要点为本项目译文；开启 JavaScript 后此区随所选两型实时切换。</p></div>
      {default_cmp}
    </div>
  </noscript>
</div>
</main>
<script type="application/json" id="pair-data">{payload_json}</script>
""" + footer("") + tail("", '<script src="assets/js/pair.js" defer></script>\n')


def page_archive() -> str:
    modes_raw = jungian_modes()["modes"]
    j8_modes = {}
    for mid, md in modes_raw.items():
        compact = []
        for it in md["items"]:
            kind = it.get("kind")
            if kind == "stmt":
                compact.append(["s", it["fn"], it.get("dir", 1)])
            elif kind == "pair":
                compact.append(["p", it["A"]["fn"], it["B"]["fn"], 1 if it.get("scored") else 0])
            else:
                compact.append(["c"])
        j8_modes[mid] = {"label": md["label"], "short": md["short"], "items": compact}

    payload = {
        "order": ORDER,
        "types": {t["code"]: {"slug": t["slug"], "name_zh": t["name_zh"], "role_name_zh": t["role_name_zh"]} for t in TYPES},
        "axes": QUIZ_DOC["scoring"]["axes"],
        "range": QUIZ_DOC["scoring"]["range"],
        "functions": {f["id"]: {"name_zh": f["name_zh"], "short_zh": f["short_zh"]} for f in FUNCTIONS},
        "function_order": JUNG_DOC["function_order"],
        "j8_modes": j8_modes,
        "contexts": pair_model.CONTEXTS,
        "sections": [{"key": k, "title_zh": SECTIONS_META[k]["title_zh"]} for k in SECTIONS_ORDER],
    }
    payload_json = json.dumps(payload, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")

    return head(f"本地档案室与摘抄笔记｜{SITE_NAME}",
                "在本机汇总十六型与荣格八维测试历史趋势、八维雷达对比、段落摘抄与备注、收藏配对，并支持 JSON 全量备份与导入恢复。", "",
                extra='<noscript><style>.arc-js-only{display:none!important}</style></noscript>') + \
        header("archive", "") + f"""<main id="main">
<div class="container arc-shell">
  {breadcrumb([('首页', 'index.html'), ('本地档案室', None)])}
  <div class="test-head">
    <span class="page-eyebrow">LOCAL ARCHIVE · 只属于你的记录</span>
    <h1 class="ds-text-heading1">本地档案室</h1>
    <div class="test-meta">
      <span>四维倾向轨迹</span><span>八维雷达对比</span><span>段落摘抄与备注</span><span>收藏配对管理</span><span>JSON 导入导出</span><span>零上传</span>
    </div>
    <p class="test-note">这一页把散落在两套测试里的历史、你在类型详情页点「☆ 摘抄」收下的段落与写的备注、以及配对实验室里收藏的组合全部汇总到本机浏览器里。所有数据只读这台设备的 localStorage，不上传、不联网；换电脑或清浏览器缓存前，记得先点下方「导出 JSON 备份」。</p>
  </div>

  <noscript>
    <p class="p-noscript-note">当前浏览器禁用了 JavaScript：测试历史、摘抄备注与收藏配对都保存在本机 localStorage，必须靠浏览器脚本读取，因此无法在禁用脚本时列出。你仍然可以正常使用本站全部阅读功能，或前往 <a href="test.html">十六型测试</a>、<a href="functions-test.html">荣格八维测试</a>、<a href="pair.html">配对实验室</a> 查看静态内容。</p>
  </noscript>

  <section class="arc-stats" aria-label="本地数据概览">
    <div class="arc-stat card"><span>十六型测试</span><b id="stat-type">0</b><small>次记录</small></div>
    <div class="arc-stat card"><span>八维测试</span><b id="stat-j8">0</b><small>次记录</small></div>
    <div class="arc-stat card"><span>段落摘抄</span><b id="stat-clips">0</b><small>条（含备注）</small></div>
    <div class="arc-stat card"><span>收藏配对</span><b id="stat-pairs">0</b><small>组</small></div>
    <div class="arc-stat arc-stat-size card"><span>本机存储占用</span><b id="arc-storage-size">0.0 KB</b><small>仅统计本站 4 个业务键</small></div>
  </section>

  <p class="arc-status" id="arc-status" role="status" aria-live="polite"></p>

  <section class="arc-section" id="trend" aria-labelledby="arc-trend-h">
    <div class="section-head"><h2 id="arc-trend-h">一、十六型四维倾向轨迹</h2>
      <p class="p-head-note">把每次测试的四维结果换算为 0–100 的位置（越靠上越偏 E / N / T / P 高极，50 为量表中点）；简版用 OEJTS 原始分线性换算，完整版用两表等权合成分，所以跨版本连线只作趋势参考。鼠标悬停在圆点上可看精确时间与分数。</p></div>
    <div class="card arc-panel" id="arc-type-chart"><p class="arc-muted">正在读取本机测试记录…</p></div>
  </section>

  <section class="arc-section" id="radar" aria-labelledby="arc-radar-h">
    <div class="section-head"><h2 id="arc-radar-h">二、荣格八维雷达与均值增减</h2>
      <p class="p-head-note">自动读取本机最近一次与上一次八维测试的逐题答案，用与测试页完全相同的规则现场重算八项均值（跨档位比较的是个人内部的相对轮廓，不同档位题本不同，绝对均值差仅供参考）。</p></div>
    <div class="card arc-panel" id="arc-j8-radar"><p class="arc-muted">正在读取本机八维记录…</p></div>
  </section>

  <section class="arc-section" id="clips" aria-labelledby="arc-clips-h">
    <div class="section-head"><h2 id="arc-clips-h">三、我的段落摘抄与备注</h2>
      <p class="p-head-note">在任意类型详情页：中文导读小标题块与 8 个板块的「中文要点」旁有点击即存的「☆ 摘抄」按钮；英文正文或任意段落可直接用鼠标选中文字后点弹出的「☆ 摘抄选中内容」。这里支持全文搜索、按类型/板块筛选、写个人备注（自动保存），并一键导出 Markdown。</p></div>
    <div class="arc-clip-toolbar arc-js-only">
      <div class="arc-clip-filters">
        <input type="search" id="arc-clip-q" class="arc-input" placeholder="搜索摘抄原文或备注关键词…" aria-label="搜索摘抄或备注">
        <select id="arc-clip-type" class="arc-select" aria-label="按类型筛选"></select>
        <select id="arc-clip-sec" class="arc-select" aria-label="按板块筛选"></select>
      </div>
      <div class="arc-clip-opsbar">
        <span class="arc-muted" id="arc-clip-count">共 0 条</span>
        <button class="btn btn-secondary btn-sm" type="button" id="btn-arc-clips-md">导出 Markdown</button>
      </div>
    </div>
    <div id="arc-clip-list" class="arc-clip-list"></div>
  </section>

  <section class="arc-section" id="fav-pairs" aria-labelledby="arc-fav-h">
    <div class="section-head"><h2 id="arc-fav-h">四、收藏的类型配对</h2>
      <p class="p-head-note">与 <a href="pair.html">配对实验室</a> 共用同一组本地收藏；点「打开这组配对」会自动切回当时收藏的 A 方、B 方与语境（URL 参数同步，可以直接复制网址分享给别人）。</p></div>
    <div id="arc-fav-list"></div>
  </section>

  <section class="arc-section" id="backup" aria-labelledby="arc-backup-h">
    <div class="section-head"><h2 id="arc-backup-h">五、备份、迁移与清空</h2>
      <p class="p-head-note">备份文件是带版本标识的普通 JSON 文本，内容只有上面四类本地记录，不含主题偏好。导入时脚本会先校验结构与每个字段的取值范围，不合法的记录会被剔除或拒绝，写入失败会自动回滚到导入前的值。</p></div>
    <div class="card arc-backup-card arc-js-only">
      <div class="arc-backup-grid">
        <div class="arc-backup-cell">
          <h3>导出全部本地档案</h3>
          <p>把测试历史、摘抄与备注、收藏配对打包为一个 <code>.json</code> 文件下载到本地。建议换设备或清理浏览器数据前先导出一份。</p>
          <button class="btn btn-primary btn-sm" type="button" id="btn-arc-export">导出 JSON 备份</button>
        </div>
        <div class="arc-backup-cell">
          <h3>从备份文件恢复</h3>
          <p>选择之前导出的 JSON 文件。「合并去重」保留本机已有内容并并入备份里的新记录（历史仍按时间最多各留 20 条）；「覆盖恢复」会用备份内容替换这四类本地记录。</p>
          <div class="arc-import-controls">
            <select id="arc-import-mode" class="arc-select" aria-label="导入方式">
              <option value="merge">合并去重（推荐）</option>
              <option value="replace">覆盖恢复（替换现有）</option>
            </select>
            <input type="file" id="arc-file" accept=".json,application/json" hidden>
            <button class="btn btn-secondary btn-sm" type="button" id="btn-arc-import">选择备份文件导入…</button>
          </div>
        </div>
        <div class="arc-backup-cell arc-backup-danger">
          <h3>清空本机业务记录</h3>
          <p>删除这 4 类记录以及两套测试的断点续答暂存进度。<b>不会改动你的亮/暗主题设置</b>。为防止误触，需要 4.5 秒内连点两次确认；建议先导出备份。</p>
          <button class="btn btn-ghost btn-sm arc-danger-btn" type="button" id="btn-arc-clear">清空本地档案数据</button>
        </div>
      </div>
    </div>
  </section>
</div>
</main>
<script type="application/json" id="archive-data">{payload_json}</script>
""" + footer("") + tail("", '<script src="assets/js/archive.js" defer></script>\n')


# ── 输出 ──────────────────────────────────────────────────────────────────
# 样式合并顺序（与原 <link> 顺序一致；fonts.css 里的 woff2 相对路径改写到 ../fonts/）
CSS_BUNDLE_ORDER = [
    ("fonts", "fonts.css"),
    ("css", "tokens.css"),
    ("css", "typography.css"),
    ("css", "components.css"),
    ("css", "theme.css"),
    ("css", "light.css"),
    ("css", "transitions.css"),
    ("css", "scroll.css"),
]
JS_FILES = ["site.js", "quiz.js", "jungian-quiz.js", "jungian-bank.js", "pair.js", "archive.js"]


def read_text(path: Path) -> str:
    with io.open(path, "r", encoding="utf-8") as f:
        return f.read()


def write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with io.open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(text)


def build_css_bundle() -> str:
    chunks = []
    for sub, name in CSS_BUNDLE_ORDER:
        css = minify_css(read_text(ASSETS / sub / name)).strip()
        if sub == "fonts":
            css = re.sub(r"url\((['\"]?)([^'\")]+\.woff2)\1\)", r"url('../fonts/\2')", css)
        chunks.append(css)
    return "\n".join(chunks) + "\n"


def build() -> list[Path]:
    if DIST.exists():
        # 预览用的本地服务器/浏览器标签会把 dist 目录压在 cwd 上，Windows 可能删不掉目录本身
        # —— 重试几次；仍被占用时退化为清空能删的子项、原地覆写，避免整个构建失败
        for attempt in range(6):
            try:
                shutil.rmtree(DIST)
                break
            except PermissionError:
                if attempt == 5:
                    for child in list(DIST.iterdir()):
                        try:
                            if child.is_dir():
                                shutil.rmtree(child)
                            else:
                                child.unlink()
                        except PermissionError:
                            pass
                    DIST.mkdir(parents=True, exist_ok=True)
                    break
                time.sleep(0.4)
    written = []

    pages = {
        "index.html": page_index(),
        "types.html": page_types(),
        "functions.html": page_functions(),
        "functions-test.html": page_jungian_test(),
        "functions-bank.html": page_jungian_bank(),
        "pair.html": page_pair(),
        "test.html": page_test(),
        "archive.html": page_archive(),
        "method.html": page_method(),
        "404.html": page_404(),
    }
    assert sorted(pages) == sorted(ROOT_PAGES), "pages 与 ROOT_PAGES 不一致"
    for name, html_text in pages.items():
        p = DIST / name
        write(p, html_text)
        written.append(p)

    for code in ORDER:
        p = DIST / "type" / (TYPE_BY_CODE[code]["slug"] + ".html")
        write(p, page_type(code))
        written.append(p)

    # 资源：字体 / SVG / 图片等静态文件原样复制（preview、构建期脚本不进 dist）。
    # CSS 与 JS 不进 dist 源目录，而是在下方编译成单文件压缩产物（dist/assets/css、dist/assets/js）。
    STATIC_SKIP_TOP = {"preview", "css", "js"}
    SKIP_FILES = {"README.md", "fetch_fonts.py", "fonts-manifest.json", "fonts.css"}
    for src in sorted(ASSETS.rglob("*")):
        if not src.is_file():
            continue
        rel = src.relative_to(ASSETS)
        if rel.parts and rel.parts[0] in STATIC_SKIP_TOP:
            continue
        if src.name in SKIP_FILES:
            continue
        dst = DIST / "assets" / rel
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, dst)

    # 样式：7 份源 CSS 合并 + 压缩为单请求 app.min.css
    (DIST / "assets" / "css").mkdir(parents=True, exist_ok=True)
    (DIST / "assets" / "css" / "app.min.css").write_text(build_css_bundle(), encoding="utf-8", newline="\n")

    # 脚本：删注释 / 缩进后输出为同名文件（页面里的 <script src> 引用保持不变）
    (DIST / "assets" / "js").mkdir(parents=True, exist_ok=True)
    for name in JS_FILES:
        src_js = read_text(ASSETS / "js" / name)
        (DIST / "assets" / "js" / name).write_text(minify_js(src_js), encoding="utf-8", newline="\n")

    # GitHub Pages 用：关掉 Jekyll，避免下划线开头的资源被吞；两种部署模式都兼容
    (DIST / ".nojekyll").write_bytes(b"")
    return written


# ── 自检 ──────────────────────────────────────────────────────────────────
FORBIDDEN = ["TODO", "FIXME", "示例", "占位", "待接入", "lorem"]
LINK_RE = re.compile(r'(?:href|src)="([^"]+)"')
TAG_LINK_RE = re.compile(r'<([a-zA-Z][a-zA-Z0-9:-]*)\b[^<>]*?(?<![\w:-])(href|src)\s*=\s*"([^"]+)"', re.I)


def self_check() -> int:
    fails: list[str] = []
    notes: list[str] = []
    html_files = sorted(DIST.rglob("*.html"))
    print("=" * 70)
    print("1. 页面数量")
    expected_pages = len(ROOT_PAGES) + len(ORDER)
    print("   HTML %d 个（应为 %d）" % (len(html_files), expected_pages))
    if len(html_files) != expected_pages:
        fails.append("HTML 数量不是 %d" % expected_pages)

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
    print("3. 外链 / 绝对路径 / 内联远程资源（仅放行作者主页 <a> 点击链接）")
    for p in html_files:
        text = io.open(p, encoding="utf-8").read()
        for m in TAG_LINK_RE.finditer(text):
            tag, a, u = m.group(1).lower(), m.group(2).lower(), m.group(3)
            if u.startswith(("http://", "https://", "//")):
                if not (tag == "a" and a == "href" and u in AUTHOR_HREFS):
                    fails.append("%s 引用未许可外链 %s" % (p.relative_to(DIST), u))
            elif u.startswith("/"):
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
            if u.startswith(("#", "mailto:", "data:", "http://", "https://", "//")):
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
    print("6. 八维模块（functions.html 8 个功能锚点 + 16 型页功能栈）")
    fn_text = io.open(DIST / "functions.html", encoding="utf-8").read()
    fn_ids = set(re.findall(r'id="([^"]+)"', fn_text))
    fn_ok = True
    if fn_text.count('class="sec fn-sec"') != len(FUNCTIONS):
        fails.append("functions.html 功能章节数 %d（应 %d）" % (fn_text.count('class="sec fn-sec"'), len(FUNCTIONS)))
        fn_ok = False
    for f in FUNCTIONS:
        slug = f["slug"]
        if ("fn-" + slug) not in fn_ids:
            fails.append("functions.html 缺锚点 #fn-%s" % slug)
            fn_ok = False
            continue
        m = re.search(r'<section class="sec fn-sec" id="fn-%s".*?</section>' % slug, fn_text, re.S)
        if not m or (m.group(0).count("<p>") + m.group(0).count("<li>")) < 8:
            fails.append("功能 %s 正文块不足" % f["id"])
            fn_ok = False
    if "stack-matrix" not in fn_ids:
        fails.append("functions.html 缺锚点 #stack-matrix")
        fn_ok = False
    if fn_text.count('class="fn-pill') < 16 * 8:
        fails.append("16 型功能栈矩阵条目不足（%d，应 %d）" % (fn_text.count('class="fn-pill'), 16 * 8))
        fn_ok = False
    for m2 in re.finditer(r'href="#(fn-[a-z]+|stack-matrix)"', fn_text):
        if m2.group(1) not in fn_ids:
            fails.append("functions.html 页内锚点失效 #%s" % m2.group(1))
            fn_ok = False
    for code in ORDER:
        slug = TYPE_BY_CODE[code]["slug"]
        text = io.open(DIST / "type" / (slug + ".html"), encoding="utf-8").read()
        if 'class="cog-block" id="cog"' not in text:
            fails.append("%s 缺认知功能栈板块" % code)
            fn_ok = False
            continue
        cog = text.split('class="cog-block" id="cog"', 1)[1].split("</section>", 1)[0]
        tf = TYPE_FUNCTIONS["types"][code]
        for fid in tf["stack"] + tf["shadow"]:
            if f'#fn-{FUNC_BY_ID[fid]["slug"]}' not in cog:
                fails.append("%s 功能栈缺 %s 链接" % (code, fid))
                fn_ok = False
        for fid in tf["stack"]:
            if f">{fid}<" not in cog:
                fails.append("%s 功能栈缺 %s 卡片" % (code, fid))
                fn_ok = False
        if cog.count('class="stack-item"') != 4:
            fails.append("%s 阳面功能卡片数 %d（应 4）" % (code, cog.count('class="stack-item"')))
            fn_ok = False
    print("   %s" % ("✓ functions.html 8 个功能章节 + 16 型矩阵 + 16 型页功能栈均完整" if fn_ok else "✗ 见失败项"))

    print("=" * 70)
    print("7. 八维测试（functions-test.html：三档模式 + 16 型拟合 payload；functions-bank.html：9 套题库）")
    jt_ok = True
    jt_text = io.open(DIST / "functions-test.html", encoding="utf-8").read()
    if jt_text.count('class="q q-jungian"') != 48:
        fails.append("functions-test.html 静态兜底题目数 %d（应 48）" % jt_text.count('class="q q-jungian"'))
        jt_ok = False
    if 'src="assets/js/jungian-quiz.js"' not in jt_text:
        fails.append("functions-test.html 缺 jungian-quiz.js")
        jt_ok = False
    mj = re.search(r'<script type="application/json" id="jungian-data">(.*?)</script>', jt_text, re.S)
    if not mj:
        fails.append("functions-test.html 缺 jungian-data payload")
        jt_ok = False
    else:
        jp = json.loads(mj.group(1))
        fo = jp.get("function_order", [])
        modes = jp.get("modes", {})
        expect = {"quick": (48, 6), "full": (96, 12), "caloz": (30, 6)}
        jfmt = {fid: [0, 0] for fid in fo}
        if len(fo) != 8 or set(modes) != set(expect):
            fails.append("八维测试模式或功能列表不符：%s" % list(modes))
            jt_ok = False
        for mid, (n_items, n_fn) in expect.items():
            md = modes.get(mid, {})
            items = md.get("items", [])
            if len(items) != n_items:
                fails.append("八维 %s 模式题数 %d（应 %d）" % (mid, len(items), n_items))
                jt_ok = False
            cnt = {fid: 0 for fid in fo}
            for it in items:
                if it.get("kind") == "stmt":
                    if it.get("fn") in cnt:
                        cnt[it["fn"]] += 1
                        if mid == "quick" and it.get("dir") in (1, -1):
                            jfmt[it["fn"]][0 if it["dir"] == 1 else 1] += 1
                    if mid == "full" and it.get("src") == "k2c" and not (it.get("text") and it.get("text_en")):
                        fails.append("长版 K2C 题目缺中文对照或英文原题")
                        jt_ok = False
                elif it.get("kind") == "pair" and it.get("scored"):
                    for side in ("A", "B"):
                        fid = it.get(side, {}).get("fn")
                        if fid in cnt:
                            cnt[fid] += 1
                elif mid == "caloz" and it.get("kind") == "choice":
                    if len(it.get("opts", [])) not in (4, 8):
                        fails.append("Caloz 选择题选项数异常（第 %s 题）" % it.get("no"))
                        jt_ok = False
            if any(v != n_fn for v in cnt.values()):
                fails.append("八维 %s 模式每功能计分题数不均：%s" % (mid, cnt))
                jt_ok = False
            if mid == "caloz":
                npair = sum(1 for it in items if it.get("kind") == "pair" and it.get("scored"))
                nchoice = sum(1 for it in items if it.get("kind") == "choice")
                nfree = sum(1 for it in items if it.get("kind") == "pair" and not it.get("scored"))
                if (npair, nchoice, nfree) != (24, 2, 4):
                    fails.append("Caloz 题型分布 %d/%d/%d（应 24/2/4）" % (npair, nchoice, nfree))
                    jt_ok = False
        if any(v != [3, 3] for v in jfmt.values()):
            fails.append("精简版正反题结构不符（应 8 功能 × 正反各 3 题）：%s" % jfmt)
            jt_ok = False
        if len(jp.get("functions", {})) != 8 or len(jp.get("types", {})) != 16:
            fails.append("八维测试 payload 功能/类型数不符")
            jt_ok = False
        for code, tp in jp.get("types", {}).items():
            if len(tp.get("stack", [])) != 4 or len(tp.get("shadow", [])) != 4:
                fails.append("八维测试 %s 功能栈不完整" % code)
                jt_ok = False
        if not all(k in jp.get("scoring", {}) for k in ("raw_min", "raw_max", "stack_weights", "fit_rule", "index_rule")):
            fails.append("八维测试 payload 缺计分规则")
            jt_ok = False
    jt_js = DIST / "assets" / "js" / "jungian-quiz.js"
    if not jt_js.exists():
        fails.append("dist 缺 assets/js/jungian-quiz.js（请检查 build/assets/js）")
        jt_ok = False

    jb_ok = True
    jb_path = DIST / "functions-bank.html"
    if not jb_path.exists():
        fails.append("dist 缺 functions-bank.html")
        jb_ok = False
    else:
        jb_text = io.open(jb_path, encoding="utf-8").read()
        bank_sets = sum(len(t["items"]) for t in JUNG_BANK_DOC["tests"])
        if jb_text.count('class="jb-set"') != 9:
            fails.append("functions-bank.html 题库套数 %d（应 9）" % jb_text.count('class="jb-set"'))
            jb_ok = False
        if jb_text.count('class="jb-item"') != bank_sets:
            fails.append("functions-bank.html 题目数 %d（应 %d）" % (jb_text.count('class="jb-item"'), bank_sets))
            jb_ok = False
        if 'src="assets/js/jungian-bank.js"' not in jb_text:
            fails.append("functions-bank.html 缺 jungian-bank.js")
            jb_ok = False
        for t in JUNG_BANK_DOC["tests"]:
            if ('id="jb-%s"' % t["id"]) not in jb_text:
                fails.append("functions-bank.html 缺题库 %s" % t["id"])
                jb_ok = False
    if not (DIST / "assets" / "js" / "jungian-bank.js").exists():
        fails.append("dist 缺 assets/js/jungian-bank.js")
        jb_ok = False
    ok7 = jt_ok and jb_ok
    print("   %s" % ("✓ 三档模式（48/96/30）payload 齐全 + 9 套 756 题扩展题库完整" if ok7 else "✗ 见失败项"))

    print("=" * 70)
    print("7b. 新功能落点（pair.html 静态报告与 payload / 续答容器 / archive.html 骨架）")
    pk_ok = True
    pk_checks = [
        ("pair.html", ['id="pair-data"', 'id="pair-view"', 'data-view="rel"', 'id="pair-row-a"', 'id="pair-row-b"',
                       'data-pmode="compare"', 'src="assets/js/pair.js"', 'data-view="compare"', 'type="application/json"']),
        ("test.html", ['id="resume-banner"', 'class="q-keys-hint"', 'href="archive.html"']),
        ("functions-test.html", ['id="jt-resume-banner"', 'class="q-keys-hint"', 'href="archive.html"']),
        ("archive.html", ['id="archive-data"', 'id="arc-type-chart"', 'id="arc-j8-radar"', 'id="arc-clip-list"',
                          'id="arc-fav-list"', 'id="arc-file"', 'src="assets/js/archive.js"', 'type="application/json"']),
        ("index.html", ['href="pair.html"', 'href="archive.html"', 'href="method.html"']),
    ]
    for rel, needles in pk_checks:
        p = DIST / rel
        if not p.exists():
            fails.append("缺页面 " + rel)
            pk_ok = False
            continue
        body = io.open(p, encoding="utf-8").read()
        for n in needles:
            if n not in body:
                fails.append("%s 缺标记 %s" % (rel, n))
                pk_ok = False
    pk_pair = io.open(DIST / "pair.html", encoding="utf-8").read() if (DIST / "pair.html").exists() else ""
    if pk_pair.count("data-pick=") != 32:
        fails.append("pair.html 两行 16 型选择按钮数异常：%d（应 32）" % pk_pair.count("data-pick="))
        pk_ok = False
    print("   %s" % ("✓ 配对页默认报告与无 JS 对照直出 + 两页续答容器 + 档案室结构齐全" if pk_ok else "✗ 见失败项"))

    print("=" * 70)
    print("8. 计量")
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
