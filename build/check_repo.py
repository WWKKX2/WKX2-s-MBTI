#!/usr/bin/env python3
"""WKX2's MBTI · 仓库不变量校验（唯一的可执行规则清单）

把以前只写在 README / AGENTS.md / docs/*.md 里的「应该怎样」变成会失败的命令：

    python build/check_repo.py              # 跑全部规则，失败退出码 1
    python build/check_repo.py --list       # 列出规则 id
    python build/check_repo.py --facts      # 输出机器可测的当前事实（JSON）
    python build/check_repo.py --json       # 机器可读结果
    python build/check_repo.py --only css,pack   # 按 id 或区域过滤

纯标准库；Windows / Linux 通用。规则分区域：
  data.*   content/ 与 quiz/ 的结构化数据（类型 / 功能栈 / 题库 schema）
  score.*  计分与拟合的参考实现（黄金向量）
  css.*    设计 token / 闭包 / 白名单 / check_css.py 自检
  dist.*   dist/ 静态站产物（页数 / 离线 / 死链 / 无 JS / 镜像）
  pack.*   Go 外壳与 exe 策略（关闭语义 / 标题栏 / 体积 / 镜像）
  repo.*   仓库策略（.gitignore / CI 契约）
  docs.*   面向 agent 的文本本身（命令可解析 / 关键事实与仓库一致 / 体积上限）
  promo.*  宣传片工程（可选：promo-video/ 不入库，缺失时跳过）
"""
from __future__ import annotations

import argparse
import hashlib
import importlib.util
import io
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

FUNCTIONS8 = ["Ni", "Ne", "Si", "Se", "Ti", "Te", "Fi", "Fe"]
TYPES16 = ["INTJ", "INTP", "ENTJ", "ENTP", "INFJ", "INFP", "ENFJ", "ENFP",
           "ISTJ", "ISFJ", "ESTJ", "ESFJ", "ISTP", "ISFP", "ESTP", "ESFP"]
AXES4 = ["EI", "SN", "TF", "JP"]
SECTIONS8 = ["introduction", "strengths", "relationships", "friends",
             "parents", "careers", "work", "conclusion"]
BLOCK_TYPES = {"p", "h2", "pullquote", "list", "quote"}
FORBIDDEN = ["TODO", "FIXME", "示例", "占位", "待接入", "lorem"]
ROOT_PAGES = ["index.html", "types.html", "functions.html", "functions-test.html",
              "functions-bank.html", "test.html", "pair.html", "archive.html", "method.html", "404.html"]
BANK_SETS = {"sakinorva256": 256, "sakinorva96": 96, "caloz": 30, "mistype": 80, "k2c": 48,
             "idrlabs": 48, "apesk": 92, "jungus72": 72, "jungus34": 34}
TOKEN_COUNT = 229
CSS_FILES = ["components.css", "light.css", "scroll.css", "theme.css", "tokens.css", "transitions.css", "typography.css"]
# 运行时由 site.js 写入元素内联 style 的变量（CSS 里均带缺省值）：
#   --bx / --by 按钮径向扩散原点；--gx / --gy 卡片眩光位置；--i 交错入场序号
INLINE_VARS = {"--card-accent", "--role-color", "--bx", "--by", "--gx", "--gy", "--i", "--btn-fill-d", "--wb-tb-h"}
REQUIRED_TOKENS = (["--ds-fn-" + f.lower() for f in FUNCTIONS8] +
                   ["--ds-z-veil", "--ds-dur-leave", "--ds-dur-reveal", "--ds-dur-boot",
                    "--ds-color-bg-page", "--ds-psyche-header", "--ds-color-text-primary"])
EXE_LIMIT = 12 * 1024 * 1024
PROMO_SCENES = ["s1-home", "s2-atlas", "s3-type", "s4-functions",
                "s5-quiz", "s6-result", "s7-facts", "s8-end"]
PROMO_STARTS = [0.0, 3.8, 6.9, 13.9, 17.7, 22.8, 29.2, 33.7]
PROMO_DURATIONS = [3.8, 3.1, 7.0, 3.8, 5.1, 6.4, 4.5, 3.8]

LINK_RE = re.compile(r'(?:href|src)\s*=\s*"([^"]+)"')
TAG_LINK_RE = re.compile(r'<([a-zA-Z][a-zA-Z0-9:-]*)\b[^<>]*?(?<![\w:-])(href|src)\s*=\s*"([^"]+)"', re.I)
# 用户明确要求的唯一外部导航地址（作者 GitHub Pages 主页）：
# 仅允许作为 <a href="..."> 由用户点击打开；禁止作为 <link> / <script src> / 图片 / 字体等资源加载。
AUTHOR_HREFS = frozenset({"https://wwkkx2.github.io", "https://wwkkx2.github.io/"})
VAR_RE = re.compile(r"var\(\s*(--[\w-]+)")
DEF_RE = re.compile(r"(--[\w-]+)\s*:")
COLOR_RE = re.compile(r"#[0-9a-fA-F]{3,8}\b|rgba?\([^)]*\)|hsla?\([^)]*\)")
COMMENT_RE = re.compile(r"(?s)/\*.*?\*/")

RULES: list = []


def rule(rid: str, area: str, title: str, optional: bool = False, requires: tuple = (), needs: str | None = None):
    def deco(fn):
        fn._rule = {"id": rid, "area": area, "title": title, "optional": optional,
                    "requires": requires, "needs": needs}
        RULES.append(fn)
        return fn
    return deco


# ── 基础工具 ────────────────────────────────────────────────────────────────
def read(root: Path, rel: str) -> str:
    with open(root / rel, encoding="utf-8") as fh:
        return fh.read()


def loadj(root: Path, rel: str):
    return json.loads(read(root, rel))


def strip_comments(s: str) -> str:
    return COMMENT_RE.sub("", s)


def sha_tree(base: Path) -> dict:
    return {p.relative_to(base).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in sorted(base.rglob("*")) if p.is_file()}


def _other(letter: str) -> str:
    return {"N": "S", "S": "N", "T": "F", "F": "T"}[letter]


def derive_stack(code: str) -> tuple[list[str], list[str]]:
    """四字母类型 → 阳面 4 功能 + 阴影 4 功能（Grant/Brownsword 栈 + Beebe 阴影命名）。

    主导：IxxJ / ExxP 是感知功能，IxxP / ExxJ 是判断功能；态度 = E→e / I→i。
    辅助：另一类功能 + 相反态度；第三：辅助的对偶字母 + 与主导同态度；
    劣势：主导的对偶字母 + 与辅助同态度；阴影 = 阳面逐位翻转态度。
    """
    e = code[0] == "E"
    j = code[3] == "J"
    p_letter, j_letter = code[1], code[2]
    dom_p = j != e
    dom = (p_letter if dom_p else j_letter) + ("e" if e else "i")
    aux = (j_letter if dom_p else p_letter) + ("i" if e else "e")
    ter = _other(aux[0]) + dom[1]
    inf = _other(dom[0]) + aux[1]
    stack = [dom, aux, ter, inf]
    shadow = [f[0] + ("i" if f[1] == "e" else "e") for f in stack]
    return stack, shadow


def _block_ok(b: dict) -> bool:
    """正文块合法：type 在白名单内，且 text 非空或 items（列表块）非空且每项非空。"""
    if b.get("type") not in BLOCK_TYPES:
        return False
    if str(b.get("text", "")).strip():
        return True
    items = b.get("items")
    return isinstance(items, list) and bool(items) and all(str(x).strip() for x in items)


def facts(root: Path = ROOT) -> dict:
    """机器可测的当前事实。文档里写的数字必须与这里一致（docs.readme_facts / promo.facts）。"""
    dist = root / "dist"
    html = sorted(dist.rglob("*.html"))
    dist_files = [p for p in dist.rglob("*") if p.is_file()] if dist.exists() else []
    assets_src = root / "build" / "assets"
    tok = strip_comments(read(root, "build/assets/css/tokens.css"))
    tokens = sorted(set(m.group(1) for m in DEF_RE.finditer(tok)))
    exe = root / "MBTI-16.exe"
    exe_bytes = exe.stat().st_size if exe.exists() else 0
    types_doc = loadj(root, "content/types.json")
    block_counts: dict[str, int] = {}
    blocks = 0
    for t in types_doc.get("types", []):
        doc = loadj(root, f"content/types/{t['slug']}.json")
        for s in doc.get("sections", []):
            for b in s.get("blocks", []):
                block_counts[b.get("type", "?")] = block_counts.get(b.get("type", "?"), 0) + 1
                blocks += 1
    bank = loadj(root, "quiz/jungian-functions/data/question-bank.json")
    oejts = loadj(root, "quiz/oejts_items.json")
    ipip = loadj(root, "quiz/ipip50_items.json")
    j8 = loadj(root, "quiz/jungian8_items.json")
    return {
        "pages": len(html),
        "dist_files": len(dist_files),
        "dist_bytes": sum(p.stat().st_size for p in dist_files),
        "dist_mb": round(sum(p.stat().st_size for p in dist_files) / 1048576, 2),
        "tokens": len(tokens),
        "css_files": len(list((root / "build/assets/css").glob("*.css"))),
        "woff2": len(list((assets_src / "fonts").glob("*.woff2"))),
        "svg": len(list((assets_src / "svg").rglob("*.svg"))),
        "types": len(types_doc.get("types", [])),
        "blocks": blocks,
        "block_types": block_counts,
        "bank_sets": len(bank.get("tests", [])),
        "bank_items": sum(len(t.get("items", [])) for t in bank.get("tests", [])),
        "oejts_items": len(oejts.get("items", [])),
        "ipip_items": len(ipip.get("items", [])),
        "jungian8_items": len(j8.get("items", [])),
        "exe_bytes": exe_bytes,
        "exe_mb": round(exe_bytes / 1e6, 2),
        "exe_sha256": hashlib.sha256(exe.read_bytes()).hexdigest().upper() if exe.exists() else "",
    }


def _run_node_check(root: Path, rels: list[str]) -> list[str]:
    node = shutil.which("node")
    out = []
    for rel in rels:
        r = subprocess.run([node, "--check", str(root / rel)], capture_output=True, text=True)
        if r.returncode != 0:
            out.append("%s 语法错误：%s" % (rel, (r.stderr or r.stdout).strip().splitlines()[-1:] or ""))
    return out


# ── data.*：结构化数据 schema ────────────────────────────────────────────────
@rule("data.types", "data", "content/types.json：16 型、4 角色、8 板块、四维字母")
def check_data_types(root):
    v = []
    d = loadj(root, "content/types.json")
    types = d.get("types", [])
    if len(types) != 16 or sorted(t.get("code", "") for t in types) != sorted(TYPES16):
        v.append("types 必须恰好是 16 个标准代号，实际 %d 个" % len(types))
    role_keys = [r.get("key") for r in d.get("roles", [])]
    if role_keys != ["analysts", "diplomats", "sentinels", "explorers"]:
        v.append("roles 必须是 analysts/diplomats/sentinels/explorers，实际 %s" % role_keys)
    sec_keys = [s.get("key") for s in d.get("sections", [])]
    if sec_keys != SECTIONS8:
        v.append("sections 顺序/键不符：%s" % sec_keys)
    if [a.get("key") for a in d.get("axis_meta", [])] != AXES4:
        v.append("axis_meta 必须是 %s" % AXES4)
    for t in types:
        code = t.get("code", "")
        if t.get("slug") != code.lower():
            v.append("%s slug 应为 %s" % (code, code.lower()))
        if t.get("role") not in role_keys:
            v.append("%s role 非法：%s" % (code, t.get("role")))
        if not re.fullmatch(r"#[0-9a-f]{6}", t.get("color", "")):
            v.append("%s color 非 #rrggbb" % code)
        ax = t.get("axes", {})
        if list(ax) != AXES4 or any(ax.get(k) != code[i] for i, k in enumerate(AXES4)):
            v.append("%s axes 与四字母不一致：%s" % (code, ax))
        for k in ("nickname_en", "name_zh", "tagline_en", "tagline_zh"):
            if not str(t.get(k, "")).strip():
                v.append("%s 缺 %s" % (code, k))
    return v


@rule("data.type_files", "data", "content/types/*.json：每型 8 板块、块类型白名单、非空正文")
def check_data_type_files(root):
    v = []
    types = loadj(root, "content/types.json")["types"]
    for t in types:
        rel = "content/types/%s.json" % t["slug"]
        if not (root / rel).exists():
            v.append("缺文件 %s" % rel)
            continue
        d = loadj(root, rel)
        if d.get("code") != t["code"] or d.get("slug") != t["slug"]:
            v.append("%s code/slug 与总表不符" % rel)
        secs = d.get("sections", [])
        if [s.get("key") for s in secs] != SECTIONS8:
            v.append("%s 板块顺序不符：%s" % (rel, [s.get("key") for s in secs]))
        for s in secs:
            blocks = s.get("blocks") or []
            if not blocks:
                v.append("%s %s 无正文块" % (rel, s.get("key")))
            for b in blocks:
                if b.get("type") not in BLOCK_TYPES:
                    v.append("%s %s 未知块类型 %r" % (rel, s.get("key"), b.get("type")))
                elif not _block_ok(b):
                    v.append("%s %s 有空文本块（type=%s）" % (rel, s.get("key"), b.get("type")))
            if not str(s.get("lead_en", "")).strip():
                v.append("%s %s 缺 lead_en" % (rel, s.get("key")))
        if not (d.get("intro_zh", {}).get("sections")):
            v.append("%s 缺中文导读 intro_zh.sections" % rel)
    return v


@rule("data.functions", "data", "content/functions.json：8 功能 × 4 节、分组/态度/颜色 token 合法")
def check_data_functions(root):
    v = []
    d = loadj(root, "content/functions.json")
    fns = d.get("functions", [])
    ids = [f.get("id") for f in fns]
    if sorted(ids) != sorted(FUNCTIONS8):
        v.append("functions 必须恰好 8 个：%s" % ids)
    groups = {g["key"] for g in d.get("groups", [])}
    attitudes = {a["key"] for a in d.get("attitudes", [])}
    for f in fns:
        fid = f.get("id", "")
        if f.get("slug") != fid.lower():
            v.append("%s slug 应为 %s" % (fid, fid.lower()))
        if f.get("color_token") != "--ds-fn-%s" % fid.lower():
            v.append("%s color_token 应为 --ds-fn-%s" % (fid, fid.lower()))
        want_group = "perceiving" if fid[0] in "NS" else "judging"
        want_att = "introverted" if fid.endswith("i") else "extraverted"
        if f.get("group") != want_group or f.get("attitude") != want_att:
            v.append("%s group/attitude 应为 %s/%s" % (fid, want_group, want_att))
        if f.get("group") not in groups or f.get("attitude") not in attitudes:
            v.append("%s group/attitude 不在枚举内" % fid)
        secs = f.get("sections", [])
        if [s.get("key") for s in secs] != ["how", "strength", "blind", "growth"]:
            v.append("%s sections 键不符：%s" % (fid, [s.get("key") for s in secs]))
        total = 0
        for s in secs:
            bs = s.get("blocks") or []
            if not bs or any(not _block_ok(b) for b in bs):
                v.append("%s %s 块为空或不合法" % (fid, s.get("key")))
            total += len(bs)
        if total < 8:
            v.append("%s 正文块 %d（应 ≥8）" % (fid, total))
    for p in d.get("pairs", []):
        if p.get("left") not in ids or p.get("right") not in ids:
            v.append("pairs %s 引用了不存在的功能" % p.get("key"))
    return v


@rule("data.type_functions", "data", "content/type_functions.json：阳面/阴影栈必须能由四字母推导")
def check_data_type_functions(root):
    v = []
    d = loadj(root, "content/type_functions.json")
    if [p.get("key") for p in d.get("positions", [])] != ["dominant", "auxiliary", "tertiary", "inferior",
                                                         "nemesis", "critic", "trickster", "demon"]:
        v.append("positions 键/顺序不符")
    tf = d.get("types", {})
    if sorted(tf) != sorted(TYPES16):
        v.append("types 键不是 16 型：%s" % sorted(tf))
    for code in TYPES16:
        t = tf.get(code) or {}
        stack, shadow = derive_stack(code)
        if t.get("stack") != stack:
            v.append("%s 阳面栈 %s（应 %s）" % (code, t.get("stack"), stack))
        if t.get("shadow") != shadow:
            v.append("%s 阴影栈 %s（应 %s）" % (code, t.get("shadow"), shadow))
        if set(t.get("fit_zh", {})) != set(stack):
            v.append("%s fit_zh 键应等于阳面栈" % code)
        for k in ("summary_zh", "shadow_note_zh"):
            if not str(t.get(k, "")).strip():
                v.append("%s 缺 %s" % (code, k))
        for f in stack:
            if not str(t.get("fit_zh", {}).get(f, "")).strip():
                v.append("%s fit_zh[%s] 为空" % (code, f))
    return v


@rule("data.oejts", "data", "quiz/oejts_items.json：32 题、计分方程与题项系数/常数/区间一致")
def check_data_oejts(root):
    v = []
    d = loadj(root, "quiz/oejts_items.json")
    items = d.get("items", [])
    if len(items) != 32:
        v.append("题数 %d（应 32）" % len(items))
    ids = [it.get("id") for it in items]
    if ids != ["Q%d" % i for i in range(1, 33)]:
        v.append("题号必须按 Q1..Q32 顺序")
    sc = d.get("scoring", {})
    axmeta = sc.get("axes", {})
    eqs = sc.get("equations", {})
    if list(axmeta) != AXES4 or list(eqs) != AXES4:
        v.append("scoring.axes / equations 必须是 %s" % AXES4)
        return v
    for axis in AXES4:
        mine = [it for it in items if it.get("axis") == axis]
        if len(mine) != 8:
            v.append("%s 题数 %d（应 8）" % (axis, len(mine)))
        for it in mine:
            if it.get("coefficient") not in (1, -1):
                v.append("%s coefficient 必须 ±1：%r" % (it.get("id"), it.get("coefficient")))
            if it.get("pole_at_5") not in (axmeta[axis]["high_pole"], axmeta[axis]["low_pole"]):
                v.append("%s pole_at_5=%r 不在 %s 两端" % (it.get("id"), it.get("pole_at_5"), axis))
            for k in ("left_en", "right_en", "left_zh", "right_zh"):
                if not str(it.get(k, "")).strip():
                    v.append("%s 缺 %s" % (it.get("id"), k))
        m = re.match(r"^\s*(-?\d+)\s*(.*)$", eqs[axis])
        if not m:
            v.append("%s 方程无法解析：%r" % (axis, eqs[axis]))
            continue
        const = int(m.group(1))
        terms = re.findall(r"([+-])\s*(Q\d+)", m.group(2))
        if const != axmeta[axis]["constant"]:
            v.append("%s 方程常数 %d ≠ scoring.axes.constant %r" % (axis, const, axmeta[axis]["constant"]))
        want = sorted((it["id"], it["coefficient"]) for it in mine)
        got = sorted((q, 1 if s == "+" else -1) for s, q in terms)
        if got != want:
            v.append("%s 方程与题项系数不一致：方程 %s / 题项 %s" % (axis, got, want))
        lo = const + sum(min(c * 1, c * 5) for _, c in got)
        hi = const + sum(max(c * 1, c * 5) for _, c in got)
        if [lo, hi] != sc.get("range"):
            v.append("%s 原始分区间 [%d,%d] ≠ scoring.range %r" % (axis, lo, hi, sc.get("range")))
        if (lo + hi) / 2 != sc.get("midpoint"):
            v.append("%s 中点 %s ≠ scoring.midpoint %r" % (axis, (lo + hi) / 2, sc.get("midpoint")))
    return v


@rule("data.ipip50", "data", "quiz/ipip50_items.json：50 题 × 5 因子各 10、正反向键与官方计数一致")
def check_data_ipip50(root):
    v = []
    d = loadj(root, "quiz/ipip50_items.json")
    items = d.get("items", [])
    if len(items) != 50:
        v.append("题数 %d（应 50）" % len(items))
    if [it.get("id") for it in items] != ["P%d" % i for i in range(1, 51)]:
        v.append("题号必须按 P1..P50 顺序")
    if [it.get("num") for it in items] != list(range(1, 51)):
        v.append("num 必须 1..50 连续")
    want_plus = {"E": 5, "A": 6, "C": 6, "O": 7, "ES": 2}
    map4 = d.get("mapping_to_four_axes", {})
    factor_axis = {"E": "EI", "O": "SN", "A": "TF", "C": "JP", "ES": "ES"}
    cnt = {k: [0, 0] for k in want_plus}
    for it in items:
        f = it.get("factor")
        if f not in want_plus:
            v.append("%s factor=%r 非法" % (it.get("id"), f))
            continue
        if it.get("keyed") not in ("+", "-"):
            v.append("%s keyed=%r 非法" % (it.get("id"), it.get("keyed")))
            continue
        cnt[f][0 if it["keyed"] == "+" else 1] += 1
        if cnt[f][0] + cnt[f][1] > 10:
            pass
        axis = it.get("axis")
        if axis != factor_axis[f]:
            v.append("%s factor %s 应映射 axis %s，实际 %s" % (it.get("id"), f, factor_axis[f], axis))
        elif map4.get(axis, {}).get("factor") != f or it.get("high") != map4.get(axis, {}).get("high"):
            v.append("%s axis/high 与 mapping_to_four_axes 不一致" % it.get("id"))
        for k in ("en", "zh"):
            if not str(it.get(k, "")).strip():
                v.append("%s 缺 %s" % (it.get("id"), k))
    for f, p in want_plus.items():
        if cnt[f] != [p, 10 - p]:
            v.append("因子 %s 正/反向题数 %s（应 [%d,%d]）" % (f, cnt[f], p, 10 - p))
    sc = d.get("scoring", {})
    if sc.get("midpoint") != 30 or sc.get("factor_total_range") != [10, 50]:
        v.append("IPIP-50 midpoint 应 30、factor_total_range 应 [10,50]")
    return v


@rule("data.jungian8", "data", "quiz/jungian8_items.json：48 题、8 功能 × 正反各 3、计分常数")
def check_data_jungian8(root):
    v = []
    d = loadj(root, "quiz/jungian8_items.json")
    items = d.get("items", [])
    if [it.get("id") for it in items] != ["J%02d" % i for i in range(1, 49)]:
        v.append("必须是 48 题且 id 为 J01..J48")
    if d.get("function_order") != FUNCTIONS8:
        v.append("function_order 应为 %s" % FUNCTIONS8)
    cnt = {(f, s): 0 for f in FUNCTIONS8 for s in (1, -1)}
    for it in items:
        k = (it.get("fn"), it.get("dir"))
        if k not in cnt:
            v.append("%s fn/dir 非法：%r" % (it.get("id"), k))
            continue
        cnt[k] += 1
        if not str(it.get("text", "")).strip():
            v.append("%s text 为空" % it.get("id"))
    for (f, s), n in cnt.items():
        if n != 3:
            v.append("%s dir=%+d 题数 %d（应 3）" % (f, s, n))
    sc = d.get("scoring", {})
    if (sc.get("items_per_function"), sc.get("raw_min"), sc.get("raw_max"), sc.get("raw_mid")) != (6, 6, 30, 18):
        v.append("scoring 常数应为 6 / 6 / 30 / 18")
    if sc.get("stack_weights") != {"dominant": 4, "auxiliary": 3, "tertiary": 2, "inferior": 1}:
        v.append("stack_weights 应为 4/3/2/1")
    if "clamp(50 + 25 * fit" not in str(sc.get("index_rule", "")):
        v.append("index_rule 应为 clamp(50 + 25 * fit, 0, 100)")
    return v


@rule("data.k2c_zh", "data", "quiz/jungian_k2c_zh.json：48 条中文对照键 1..48 齐全")
def check_data_k2c(root):
    v = []
    d = loadj(root, "quiz/jungian_k2c_zh.json")
    tr = d.get("translations", {})
    want = {str(i) for i in range(1, 49)}
    if set(tr) != want:
        v.append("translations 键应为 1..48，缺 %s" % sorted(want - set(tr))[:5])
    for k, s in tr.items():
        if not str(s).strip():
            v.append("translations[%s] 为空" % k)
    return v


@rule("data.question_bank", "data", "question-bank.json：9 套 756 题、各套题数、K2C/Caloz 功能标签分布")
def check_data_bank(root):
    v = []
    d = loadj(root, "quiz/jungian-functions/data/question-bank.json")
    tests = d.get("tests", [])
    if [t.get("id") for t in tests] != list(BANK_SETS):
        v.append("题库 id/顺序不符：%s" % [t.get("id") for t in tests])
        return v
    total = 0
    for t in tests:
        items = t.get("items", [])
        total += len(items)
        if t.get("count") != BANK_SETS[t["id"]] or len(items) != BANK_SETS[t["id"]]:
            v.append("%s count=%r items=%d（应 %d）" % (t["id"], t.get("count"), len(items), BANK_SETS[t["id"]]))
        for it in items:
            ok = any(str(it.get(k, "")).strip() for k in ("text", "left", "right", "name"))
            if it.get("kind") == "pair":
                ok = bool(str((it.get("A") or {}).get("text", "")).strip() and str((it.get("B") or {}).get("text", "")).strip())
            if not ok:
                v.append("%s 第 %s 题无题面" % (t["id"], it.get("no")))
    if d.get("total") != 756 or total != 756:
        v.append("total=%r / 实计 %d（应 756）" % (d.get("total"), total))
    k2c = [t for t in tests if t["id"] == "k2c"][0]
    tc: dict[str, int] = {}
    for it in k2c["items"]:
        tc[it.get("trait")] = tc.get(it.get("trait"), 0) + 1
    if tc != {f: 6 for f in FUNCTIONS8}:
        v.append("K2C 逐功能标签分布应为 8 功能各 6：%s" % tc)
    caloz = [t for t in tests if t["id"] == "caloz"][0]
    scored = [it for it in caloz["items"] if it.get("kind") == "pair" and (it.get("A") or {}).get("trait") in FUNCTIONS8]
    unscored = [it for it in caloz["items"] if it.get("kind") == "pair" and (it.get("A") or {}).get("trait") not in FUNCTIONS8]
    choice = [it for it in caloz["items"] if it.get("kind") == "choice"]
    if (len(scored), len(unscored), len(choice)) != (24, 4, 2):
        v.append("Caloz 题型分布 %d/%d/%d（应 24 计分 pair / 4 不计分 pair / 2 choice）" % (len(scored), len(unscored), len(choice)))
    ct: dict[str, int] = {}
    for it in scored:
        for side in ("A", "B"):
            tr = (it.get(side) or {}).get("trait")
            if tr not in FUNCTIONS8:
                v.append("Caloz 第 %s 题 %s 端 trait 非法：%r" % (it.get("no"), side, tr))
            else:
                ct[tr] = ct.get(tr, 0) + 1
    if ct != {f: 6 for f in FUNCTIONS8}:
        v.append("Caloz 24 道计分题每功能应恰好 6 题：%s" % ct)
    return v


# ── score.*：计分参考实现（黄金向量）──────────────────────────────────────
@rule("score.oejts", "score", "quiz/score.py 黄金向量：全 5→INFP 20/32/20/28、全 1→ESTJ 28/16/28/20、全 3→ISFJ 24×4、示例→INTJ")
def check_score_oejts(root):
    v = []
    spec = importlib.util.spec_from_file_location("_score_mod", root / "quiz/score.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    doc = loadj(root, "quiz/oejts_items.json")
    golden = {5: ("INFP", {"EI": 20, "SN": 32, "TF": 20, "JP": 28}),
              1: ("ESTJ", {"EI": 28, "SN": 16, "TF": 28, "JP": 20}),
              3: ("ISFJ", {"EI": 24, "SN": 24, "TF": 24, "JP": 24})}
    for ans, (want_code, want_raw) in golden.items():
        code, raw, _ = mod.score_oejts(doc, {it["id"]: ans for it in doc["items"]})
        if code != want_code or raw != want_raw:
            v.append("全选 %d → %s %s（应 %s %s）" % (ans, code, raw, want_code, want_raw))
    for k, c in doc["scoring"]["axes"].items():
        if mod.CONSTANTS.get(k) != c["constant"]:
            v.append("score.py CONSTANTS[%s]=%r 与数据 %r 不一致" % (k, mod.CONSTANTS.get(k), c["constant"]))
    sample = loadj(root, "quiz/answers.sample.json")
    code, _, _ = mod.score_oejts(doc, sample["oejts"])
    if code != "INTJ":
        v.append("answers.sample.json 应为 INTJ，实算 %s" % code)
    return v


@rule("score.ipip50", "score", "IPIP-50 计分：全选 3 → 每因子 30（中点），反向公式 6-v")
def check_score_ipip50(root):
    v = []
    d = loadj(root, "quiz/ipip50_items.json")
    mp = d["scoring"]["midpoint"]
    for ans in (3,):
        tot: dict[str, int] = {}
        for it in d["items"]:
            x = (6 - ans) if it["keyed"] == "-" else ans
            tot[it["factor"]] = tot.get(it["factor"], 0) + x
        for f, t in tot.items():
            if t != mp:
                v.append("全选 %d 因子 %s=%d（应 %d）" % (ans, f, t, mp))
    if sorted(tot) != ["A", "C", "E", "ES", "O"]:
        v.append("因子集合应 E/A/C/O/ES：%s" % sorted(tot))
    return v


def _j8_eval(root: Path, answers: dict):
    d = loadj(root, "quiz/jungian8_items.json")
    tf = loadj(root, "content/type_functions.json")["types"]
    sc = d["scoring"]
    raw = {f: 0 for f in FUNCTIONS8}
    for it in d["items"]:
        v_ = answers[it["id"]]
        raw[it["fn"]] += v_ if it["dir"] == 1 else 6 - v_
    n = sc["items_per_function"]
    m = {f: raw[f] / n for f in FUNCTIONS8}
    mean = sum(m.values()) / 8
    c = {f: m[f] - mean for f in FUNCTIONS8}
    w = sc["stack_weights"]
    keys = ["dominant", "auxiliary", "tertiary", "inferior"]
    out = {}
    for code in TYPES16:
        stack = tf[code]["stack"]
        fit = sum(w[k] * c[f] for k, f in zip(keys, stack)) / 10
        out[code] = max(0.0, min(100.0, 50 + 25 * fit))
    return raw, out


@rule("score.jungian8", "score", "八维自评参考实现：全选 3 → 全型 50；Fi/Ne/Si/Te 极端向量 → ENFP 100")
def check_score_jungian8(root):
    v = []
    d = loadj(root, "quiz/jungian8_items.json")
    raw, idx = _j8_eval(root, {it["id"]: 3 for it in d["items"]})
    for f in FUNCTIONS8:
        if abs(raw[f] - 18) > 1e-9:
            v.append("全选 3 时 %s 原始分 %s（应 18）" % (f, raw[f]))
    for code, val in idx.items():
        if abs(val - 50) > 1e-6:
            v.append("全选 3 时 %s 指数 %s（应 50）" % (code, val))
    high = {"Fi", "Ne", "Si", "Te"}
    ans = {}
    for it in d["items"]:
        want_high = it["fn"] in high
        ans[it["id"]] = (5 if it["dir"] == 1 else 1) if want_high else (1 if it["dir"] == 1 else 5)
    raw2, idx2 = _j8_eval(root, ans)
    if abs(idx2["ENFP"] - 100) > 1e-6:
        v.append("极端向量 ENFP 指数 %s（应 100）" % idx2["ENFP"])
    for f in high:
        if abs(raw2[f] - 30) > 1e-9:
            v.append("极端向量 %s 原始分 %s（应 30）" % (f, raw2[f]))
    return v


@rule("score.balance", "score", "三档八维测试每功能计分题数：精简 6 / 长版 12 / Caloz 6")
def check_score_balance(root):
    v = []
    j8 = loadj(root, "quiz/jungian8_items.json")["items"]
    bank = loadj(root, "quiz/jungian-functions/data/question-bank.json")
    k2c = [t for t in bank["tests"] if t["id"] == "k2c"][0]["items"]
    caloz = [t for t in bank["tests"] if t["id"] == "caloz"][0]["items"]
    zh = loadj(root, "quiz/jungian_k2c_zh.json")["translations"]
    quick = {f: 0 for f in FUNCTIONS8}
    for it in j8:
        quick[it["fn"]] += 1
    if any(n != 6 for n in quick.values()):
        v.append("精简版每功能 %s（应 6）" % quick)
    full = {f: 0 for f in FUNCTIONS8}
    for it in j8:
        full[it["fn"]] += 1
    for it in k2c:
        if it.get("trait") in full:
            full[it["trait"]] += 1
        if not str(zh.get(str(it.get("no")), "")).strip():
            v.append("长版 K2C 第 %s 题缺中文对照" % it.get("no"))
    if len(j8) + len(k2c) != 96 or any(n != 12 for n in full.values()):
        v.append("长版题数 %d / 每功能 %s（应 96 / 12）" % (len(j8) + len(k2c), full))
    cz = {f: 0 for f in FUNCTIONS8}
    scored = [it for it in caloz if it.get("kind") == "pair" and (it.get("A") or {}).get("trait") in FUNCTIONS8]
    for it in scored:
        for side in ("A", "B"):
            cz[it[side]["trait"]] += 1
    if len(caloz) != 30 or len(scored) != 24 or any(n != 6 for n in cz.values()):
        v.append("Caloz 题数 %d / 计分 %d / 每功能 %s（应 30 / 24 / 6）" % (len(caloz), len(scored), cz))
    return v


# ── css.*：设计系统 ─────────────────────────────────────────────────────────
@rule("css.tokens", "css", "tokens.css：%d 个唯一 token、亮色覆盖块、关键 token 齐全、无 prefers-color-scheme" % TOKEN_COUNT)
def check_css_tokens(root):
    v = []
    src = read(root, "build/assets/css/tokens.css")
    active = strip_comments(src)
    names = [m.group(1) for m in DEF_RE.finditer(active)]
    uniq = sorted(set(names))
    if len(uniq) != TOKEN_COUNT:
        v.append("唯一 token %d 个（应 %d）" % (len(uniq), TOKEN_COUNT))
    for t in REQUIRED_TOKENS:
        if t not in uniq:
            v.append("缺关键 token %s" % t)
    if '[data-theme="light"]' not in active:
        v.append('tokens.css 缺 [data-theme="light"] 覆盖块')
    if "prefers-color-scheme" in active:
        v.append("CSS 不得使用 prefers-color-scheme（亮暗只由 data-theme 显式切换）")
    for p in sorted((root / "build/assets/css").glob("*.css")):
        if "prefers-color-scheme" in strip_comments(read(root, "build/assets/css/" + p.name)):
            v.append("%s 使用了 prefers-color-scheme" % p.name)
    return v


@rule("css.hardcoded", "css", "tokens.css 之外不得出现硬编码颜色")
def check_css_hardcoded(root):
    v = []
    for name in CSS_FILES:
        p = root / "build/assets/css" / name
        if not p.exists():
            v.append("缺 CSS 文件 %s" % name)
            continue
        if name == "tokens.css":
            continue
        hits = sorted(set(COLOR_RE.findall(strip_comments(read(root, "build/assets/css/" + name)))))
        if hits:
            v.append("%s 硬编码颜色：%s" % (name, hits[:6]))
    return v


@rule("css.closure", "css", "全部 var() 引用可解析（含页面注入/运行时/宿主变量白名单）")
def check_css_closure(root):
    v = []
    defined = set()
    refs = 0
    body = ""
    for name in CSS_FILES:
        p = root / "build/assets/css" / name
        if not p.exists():
            continue
        txt = strip_comments(read(root, "build/assets/css/" + name))
        body += "\n" + txt
        defined |= {m.group(1) for m in DEF_RE.finditer(txt)}
        refs += len(VAR_RE.findall(txt))
    allowed = defined | INLINE_VARS
    bad = sorted({m.group(1) for m in VAR_RE.finditer(body) if m.group(1) not in allowed})
    for b in bad:
        v.append("未定义变量引用 %s" % b)
    if refs < 2000:
        v.append("var() 引用数 %d 异常偏低（应 ≥2000）" % refs)
    return v


@rule("css.external", "css", "CSS 不得含 http(s) 外链、前导 / 绝对路径、@import")
def check_css_external(root):
    v = []
    files = ["build/assets/css/" + n for n in CSS_FILES] + ["build/assets/fonts/fonts.css"]
    for rel in files:
        if not (root / rel).exists():
            v.append("缺 %s" % rel)
            continue
        body = strip_comments(read(root, rel))
        if re.search(r"https?:", body):
            v.append("%s 含 http(s) 外链" % rel)
        if re.search(r"url\(\s*['\"]?/", body):
            v.append("%s 含前导 / 绝对路径" % rel)
        if "@import" in body:
            v.append("%s 含 @import" % rel)
    return v


@rule("css.self_check", "css", "python build/check_css.py 退出码 0（对比度 / 字体存在 / 变量统计）")
def check_css_script(root):
    r = subprocess.run([sys.executable, "build/check_css.py"], cwd=str(root), capture_output=True, text=True,
                       encoding="utf-8", errors="replace")
    if r.returncode != 0:
        tail = " | ".join((r.stdout or r.stderr).strip().splitlines()[-6:])
        return ["check_css.py 失败：%s" % tail]
    return []


# ── dist.*：静态站产物 ──────────────────────────────────────────────────────
def _expected_pages(root: Path) -> set:
    types = loadj(root, "content/types.json")["types"]
    return set(ROOT_PAGES) | {"type/%s.html" % t["slug"] for t in types}


@rule("dist.pages", "dist", "dist/ 恰好 26 页：10 个根页面 + 16 个类型详情页")
def check_dist_pages(root):
    dist = root / "dist"
    if not dist.exists():
        return ["dist/ 不存在"]
    got = {p.relative_to(dist).as_posix() for p in dist.rglob("*.html")}
    want = _expected_pages(root)
    v = []
    if got != want:
        miss = sorted(want - got)
        extra = sorted(got - want)
        if miss:
            v.append("缺页面：%s" % miss)
        if extra:
            v.append("多出页面：%s" % extra)
    if len(got) != 26:
        v.append("HTML 数 %d（应 26）" % len(got))
    return v


@rule("dist.clean", "dist", "dist 的 HTML/JS 不含禁用词（TODO/FIXME/示例/占位/待接入/lorem）")
def check_dist_clean(root):
    v = []
    dist = root / "dist"
    files = sorted(dist.rglob("*.html")) + sorted((dist / "assets/js").glob("*.js"))
    for p in files:
        txt = p.read_text(encoding="utf-8")
        hit = [w for w in FORBIDDEN if w in txt]
        if hit:
            v.append("%s 含 %s" % (p.relative_to(dist).as_posix(), hit))
    return v


@rule("dist.offline", "dist", "dist 零外部资源请求：仅放行作者主页 <a href> 白名单，禁外部资源/绝对路径/fetch，运行时 JS 无网络 API")
def check_dist_offline(root):
    v = []
    dist = root / "dist"
    for p in sorted(dist.rglob("*.html")):
        txt = p.read_text(encoding="utf-8")
        for m in TAG_LINK_RE.finditer(txt):
            tag, attr, u = m.group(1).lower(), m.group(2).lower(), m.group(3)
            if u.startswith(("http://", "https://", "//")):
                if not (tag == "a" and attr == "href" and u in AUTHOR_HREFS):
                    v.append("%s 引用未许可外链 %s（仅允许 <a href> 指向作者主页）" % (p.relative_to(dist).as_posix(), u))
            elif u.startswith("/"):
                v.append("%s 使用绝对路径 %s" % (p.relative_to(dist).as_posix(), u))
        if "fetch(" in txt:
            v.append("%s 含 fetch(" % p.relative_to(dist).as_posix())
    net_re = re.compile(r"fetch\s*\(|XMLHttpRequest|WebSocket|EventSource|sendBeacon")
    for p in sorted((dist / "assets/js").glob("*.js")):
        txt = p.read_text(encoding="utf-8")
        if net_re.search(txt):
            v.append("运行时 JS %s 含网络 API" % p.name)
        if re.search(r"https?://", txt):
            v.append("运行时 JS %s 含 http(s) 字符串" % p.name)
    for p in sorted((dist / "assets/css").glob("*.css")):
        txt = p.read_text(encoding="utf-8")
        if re.search(r"https?:|@import|url\(\s*['\"]?/", txt):
            v.append("编译 CSS %s 含外链 / 绝对路径 / @import" % p.name)
    return v


@rule("dist.links", "dist", "dist 本地相对链接全部可解析（零死链；外部链接由 dist.offline 白名单看守）")
def check_dist_links(root):
    v = []
    dist = root / "dist"
    for p in sorted(dist.rglob("*.html")):
        txt = p.read_text(encoding="utf-8")
        for m in LINK_RE.finditer(txt):
            u = m.group(1)
            if u.startswith(("#", "mailto:", "data:", "http://", "https://", "//")):
                continue
            path = u.split("#")[0].split("?")[0]
            if not path:
                continue
            if not (p.parent / path).resolve().exists():
                v.append("%s → %s" % (p.relative_to(dist).as_posix(), u))
    return v


@rule("dist.nojs", "dist", "无 JS 可读：16 个类型页各 8 板块，正文块 ≥ 期望块数 95%")
def check_dist_nojs(root):
    v = []
    types = loadj(root, "content/types.json")["types"]
    for t in types:
        rel = "dist/type/%s.html" % t["slug"]
        txt = read(root, rel)
        expect = sum(len(s["blocks"]) for s in loadj(root, "content/types/%s.json" % t["slug"])["sections"])
        secs = txt.count('<section class="sec"')
        blocks = (txt.count("<p>") + txt.count("<li>") + txt.count("<blockquote>") + txt.count('class="pullquote"'))
        if secs != 8 or blocks < expect * 0.95:
            v.append("%s 板块 %d / 块 %d（应 8 / ≥%d）" % (t["code"], secs, blocks, int(expect * 0.95)))
    return v


@rule("dist.assets_mirror", "dist", "dist/assets 静态资源镜像 build/assets（字体/SVG/图），CSS/JS 为编译压缩产物")
def check_dist_assets_root(root):
    v = []
    src = root / "build/assets"
    dist = root / "dist/assets"
    skip_names = {"README.md", "fetch_fonts.py", "fonts-manifest.json", "fonts.css"}
    compiled_top = {"preview", "css", "js"}
    for p in sorted(src.rglob("*")):
        if not p.is_file():
            continue
        rel = p.relative_to(src)
        if rel.parts and rel.parts[0] in compiled_top:
            continue
        if p.name in skip_names:
            continue
        target = dist / rel
        if not target.exists():
            v.append("dist 缺 assets/%s" % rel.as_posix())
        elif target.read_bytes() != p.read_bytes():
            v.append("dist/assets/%s 与源文件不一致" % rel.as_posix())
    # 编译产物：CSS 只剩合并后的 app.min.css；JS 只有 4 个同名压缩文件（没有 vendor 目录）
    want_css = {"app.min.css"}
    got_css = {p.name for p in (dist / "css").glob("*") if p.is_file()} if (dist / "css").exists() else set()
    if got_css != want_css:
        v.append("dist/assets/css 应只有 app.min.css，实际 %s" % sorted(got_css))
    want_js = {"site.js", "quiz.js", "jungian-quiz.js", "jungian-bank.js", "pair.js", "archive.js"}
    got_js = {p.name for p in (dist / "js").glob("*") if p.is_file()} if (dist / "js").exists() else set()
    if got_js != want_js:
        v.append("dist/assets/js 应只有 %s，实际 %s" % (sorted(want_js), sorted(got_js)))
    for name in sorted(want_js):
        sp = root / "build/assets/js" / name
        dp = dist / "js" / name
        if sp.exists() and dp.exists():
            if dp.stat().st_size >= sp.stat().st_size:
                v.append("dist/assets/js/%s 未压缩（%d ≥ 源 %d）" % (name, dp.stat().st_size, sp.stat().st_size))
            if "/*" in dp.read_text(encoding="utf-8"):
                v.append("dist/assets/js/%s 仍含块注释" % name)
    bundle = dist / "css" / "app.min.css"
    if bundle.exists():
        btxt = bundle.read_text(encoding="utf-8")
        if "/*" in btxt:
            v.append("dist/assets/css/app.min.css 仍含注释")
        if "@font-face" not in btxt or "url('../fonts/" not in btxt:
            v.append("app.min.css 缺内联字体声明")
        if "starfield-1600.webp" not in btxt:
            v.append("app.min.css 未引用 starfield-1600.webp")
    return v


@rule("dist.js_syntax", "dist", "node --check：6 个运行时源文件 + dist 压缩产物 + titlebar_inject.js", needs="node")
def check_dist_js_syntax(root):
    names = ["site.js", "quiz.js", "jungian-quiz.js", "jungian-bank.js", "pair.js", "archive.js"]
    rels = (["build/assets/js/" + n for n in names] + ["pack/titlebar_inject.js"] +
            ["dist/assets/js/" + n for n in names])
    missing = [r for r in rels if not (root / r).exists()]
    if missing:
        return ["缺 JS 文件：%s" % missing]
    return _run_node_check(root, rels)


# ── pack.*：Go 外壳 / exe ───────────────────────────────────────────────────
@rule("pack.policy", "pack", "Go 外壳：embed all:dist、127.0.0.1:0、禁止 Terminate()、windowsgui 静态单文件")
def check_pack_policy(root):
    v = []
    main_go = read(root, "pack/main.go")
    bat = read(root, "build.bat")
    if "//go:embed all:dist" not in main_go:
        v.append("main.go 缺 //go:embed all:dist")
    if 'net.Listen("tcp", "127.0.0.1:0")' not in main_go:
        v.append('main.go 必须监听 "127.0.0.1:0"（仅回环 + 随机端口）')
    if "LOCALAPPDATA" not in main_go or "app.log" not in main_go:
        v.append("main.go 缺 LOCALAPPDATA / app.log 约定")
    for p in sorted((root / "pack").glob("*.go")):
        code = "\n".join(re.sub(r"//.*$", "", ln) for ln in p.read_text(encoding="utf-8").splitlines())
        if re.search(r"\bTerminate\s*\(", code):
            v.append("%s 调用了 Terminate()（关闭只允许 Dispatch + Destroy）" % p.name)
    for token in ("-H=windowsgui", '"..\\MBTI-16.exe"', "robocopy dist pack\\dist /MIR"):
        if token not in bat:
            v.append("build.bat 缺 %r" % token)
    return v


@rule("pack.titlebar", "pack", "仿 macOS 标题栏契约：EDGE=10、三色交通灯、激活态真值、sync 命令")
def check_pack_titlebar(root):
    v = []
    js = read(root, "pack/titlebar_inject.js")
    go = read(root, "pack/titlebar.go")
    for token in ("var EDGE = 10;", "#ff5f57", "#febc2e", "#28c840", "#4c4e58", "#d3cfc8",
                  'data-mac-active', "__macSetActive", "wkx2mac.active", "__wbWinCmd", 'setAttribute(\'data-mac\''):
        if token not in js:
            v.append("titlebar_inject.js 缺 %s" % token)
    for token in ("func (t *titleBar) activeNow()", "func (t *titleBar) syncState()", "procGetAncestor", "gaRoot",
                  'case "sync":', "dwmwaWindowCornerPreference"):
        if token not in go:
            v.append("titlebar.go 缺 %s" % token)
    return v


@rule("pack.exe", "pack", "MBTI-16.exe 存在且 ≤ 12 MB（体积预算）", optional=True, requires=("MBTI-16.exe",))
def check_pack_exe(root):
    exe = root / "MBTI-16.exe"
    if not exe.exists():
        return ["缺 MBTI-16.exe"]
    size = exe.stat().st_size
    v = []
    if size > EXE_LIMIT:
        v.append("MBTI-16.exe %.2f MB 超出 12 MB 预算" % (size / 1048576))
    if size < 8 * 1024 * 1024:
        v.append("MBTI-16.exe 只有 %.2f MB，疑似不是完整内嵌产物" % (size / 1048576))
    return v


@rule("pack.dist_sync", "pack", "pack/dist 与 dist 逐文件 SHA-256 一致（exe 内嵌的是最新站点）", optional=True, requires=("pack/dist",))
def check_pack_dist_sync(root):
    a = sha_tree(root / "dist")
    b = sha_tree(root / "pack/dist")
    if a == b:
        return []
    diff = sorted(set(a) ^ set(b)) or [k for k in a if a.get(k) != b.get(k)]
    return ["pack/dist 与 dist 不一致：%s（共 %d 处）" % (diff[:5], len(diff))]


# ── repo.*：仓库策略 ────────────────────────────────────────────────────────
@rule("repo.gitignore", "repo", ".gitignore 必须继续忽略归档/镜像/二进制/宣传片工程")
def check_repo_gitignore(root):
    lines = {ln.strip() for ln in read(root, ".gitignore").splitlines()}
    need = ["/16personalities_pages/", "/deepseek_harness/", "/pack/dist/", "/MBTI-16.exe", "/promo-video/"]
    miss = [n for n in need if n not in lines]
    return ["`.gitignore` 缺 %s" % miss] if miss else []


@rule("repo.ci", "repo", "CI 必须执行 build.py / check_css.py / check_repo.py / unittest 与 dist 漂移检查")
def check_repo_ci(root):
    ci = read(root, ".github/workflows/ci.yml")
    need = ["python build/build.py", "python build/check_css.py", "python build/check_repo.py",
            "unittest", "git status --porcelain -- dist"]
    miss = [n for n in need if n not in ci]
    return ["ci.yml 缺步骤：%s" % miss] if miss else []


# ── docs.*：agent 可见文本自身的契约 ───────────────────────────────────────
@rule("docs.agents", "docs", "AGENTS.md 存在、≤ 3000 字符、反引号里的每个仓库路径都真实存在")
def check_docs_agents(root):
    p = root / "AGENTS.md"
    if not p.exists():
        return ["缺根目录 AGENTS.md"]
    txt = p.read_text(encoding="utf-8")
    v = []
    if len(txt) > 3000:
        v.append("AGENTS.md %d 字符，超出 3000 预算" % len(txt))
    for raw_tok in re.findall(r"`([^`]+)`", txt):
        tok = raw_tok.strip()
        for prefix in ("python ", "node ", "./"):
            if tok.startswith(prefix):
                tok = tok[len(prefix):].strip()
                break
        if not tok or re.search(r"\s", tok):
            continue
        if not re.search(r"\.(py|md|bat|cmd|js|json|yml|html|css)$", tok):
            continue
        if not (root / tok).exists():
            # promo-video/ 是本地工程、不入库：CI 里目录本身不存在时跳过
            if tok.startswith("promo-video/") and not (root / "promo-video").exists():
                continue
            v.append("AGENTS.md 引用了不存在的路径 `%s`" % raw_tok.strip())
    return v


@rule("docs.promo_pointer", "docs", "promo-video/AGENTS.md ≤ 1500 字符；CLAUDE.md 只是一行指向 AGENTS.md 的指针",
      optional=True, requires=("promo-video",))
def check_docs_promo_pointer(root, base=None):
    pv = root / "promo-video"
    if not pv.exists():
        return []
    v = []
    a = pv / "AGENTS.md"
    c = pv / "CLAUDE.md"
    if not a.exists():
        return ["缺 promo-video/AGENTS.md"]
    at = a.read_text(encoding="utf-8")
    if len(at) > 1500:
        v.append("promo-video/AGENTS.md %d 字符，超出 1500 预算（框架手册交给已安装的 skill）" % len(at))
    if "../build/check_repo.py" not in at:
        v.append("promo-video/AGENTS.md 未指向 ../build/check_repo.py")
    if not c.exists():
        v.append("缺 promo-video/CLAUDE.md")
    else:
        ct = c.read_text(encoding="utf-8")
        nonempty = [ln for ln in ct.splitlines() if ln.strip()]
        if len(nonempty) > 3 or len(ct) > 240 or "AGENTS.md" not in ct:
            v.append("promo-video/CLAUDE.md 必须是指向 AGENTS.md 的指针（≤3 行、≤240 字符）")
    return v


@rule("docs.readme_facts", "docs", "README 的关键数字与仓库实测一致（页数 / token / 文件数 / exe 字节 / 题库 / 正文块）")
def check_docs_readme_facts(root):
    rd = read(root, "README.md")
    f = facts(root)
    need = [
        "%d 个 HTML 页面" % f["pages"],
        "%d 个 `--ds-*` 设计变量" % f["tokens"],
        "%d 个文件 / %s MB" % (f["dist_files"], ("%.2f" % f["dist_mb"])),
        "%s 字节" % format(f["exe_bytes"], ","),
        "%s MB（%s 字节）" % (f["exe_mb"], format(f["exe_bytes"], ",")),
        "%d 个本地 woff2" % f["woff2"],
        "%d 个自制几何 SVG" % f["svg"],
        "%d 题" % f["bank_items"],
        "%d 套" % f["bank_sets"],
        "%d 个正文块" % f["blocks"],
    ]
    # exe 不入库：CI 等工作区里没有 MBTI-16.exe 时，facts() 会把它算成 0 字节，跳过这两条
    if not (root / "MBTI-16.exe").exists():
        need = [n for n in need if "字节" not in n]
    return ["README.md 缺与实测一致的事实串：%r" % n for n in need if n not in rd]


@rule("docs.local_links", "docs", "README / AGENTS / NOTICE / 设计文档里的本地 Markdown 链接都指向存在的文件")
def check_docs_local_links(root):
    v = []
    targets = ["README.md", "AGENTS.md", "NOTICE.md", "docs/design-system.md", "promo-video/AGENTS.md"]
    for rel in targets:
        p = root / rel
        if not p.exists():
            continue
        txt = p.read_text(encoding="utf-8")
        for m in re.finditer(r"\[[^\]]*\]\(([^)\s]+)\)", txt):
            u = m.group(1)
            if u.startswith(("http://", "https://", "mailto:", "#")):
                continue
            path = u.split("#")[0]
            if path and not (p.parent / path).exists():
                v.append("%s 本地链接失效：%s" % (rel, u))
    return v


# ── promo.*：宣传片工程（可选，promo-video/ 不入库）────────────────────────
@rule("promo.structure", "promo", "宣传片：37.5 s / 1920×1080 / 8 场景首尾相接；确定性（无 Math.random / Date.now / fetch）；素材存在",
      optional=True, requires=("promo-video",))
def check_promo_structure(root):
    pv = root / "promo-video"
    v = []
    idx = (pv / "index.html").read_text(encoding="utf-8")
    if 'data-duration="37.5"' not in idx or "1920" not in idx or "1080" not in idx:
        v.append("index.html 根元数据应 1920×1080 / data-duration=37.5")
    pat = re.compile(r'data-composition-src="([^"]+)"\s+data-start="([\d.]+)"\s+data-duration="([\d.]+)"')
    scenes = pat.findall(idx)
    if len(scenes) != 8:
        v.append("场景数 %d（应 8）" % len(scenes))
    else:
        for i, (src, start, dur) in enumerate(scenes):
            if not src.endswith(PROMO_SCENES[i] + ".html"):
                v.append("第 %d 场应为 %s，实际 %s" % (i + 1, PROMO_SCENES[i], src))
            if abs(float(start) - PROMO_STARTS[i]) > 1e-6 or abs(float(dur) - PROMO_DURATIONS[i]) > 1e-6:
                v.append("%s 时间 (%s, %s)（应 %s, %s）" % (PROMO_SCENES[i], start, dur, PROMO_STARTS[i], PROMO_DURATIONS[i]))
            cp = pv / src
            if not cp.exists():
                v.append("缺场景文件 %s" % src)
            else:
                ct = cp.read_text(encoding="utf-8")
                if 'data-width="1920"' not in ct or 'data-height="1080"' not in ct:
                    v.append("%s 缺 1920×1080 根声明" % src)
    if abs(sum(PROMO_DURATIONS) - 37.5) > 1e-9:
        v.append("场景总时长应为 37.5")
    for p in [pv / "index.html"] + sorted((pv / "compositions").glob("*.html")):
        txt = p.read_text(encoding="utf-8")
        for bad in ("Math.random", "Date.now", "new Date(", "fetch(", "XMLHttpRequest"):
            if bad in txt:
                v.append("%s 含非确定性/网络调用 %s" % (p.name, bad))
        for m in re.finditer(r'(?:src|href)="(assets/[^"]+)"', txt):
            if not (pv / m.group(1)).exists():
                v.append("%s 引用了不存在的素材 %s" % (p.name, m.group(1)))
        for m in re.finditer(r"url\(['\"]?(assets/[^'\")]+)", txt):
            if not (pv / m.group(1)).exists():
                v.append("%s 引用了不存在的素材 %s" % (p.name, m.group(1)))
    return v


@rule("promo.facts", "promo", "宣传片画面里的数字与仓库实测一致（exe MB / 9 套 756 题 / 96·48·30 / 26 页）",
      optional=True, requires=("promo-video",))
def check_promo_facts(root):
    pv = root / "promo-video"
    f = facts(root)
    mb = "%.2f MB" % f["exe_mb"]
    v = []
    comps = {p.name: p.read_text(encoding="utf-8") for p in sorted((pv / "compositions").glob("*.html"))}
    for name, txt in comps.items():
        for m in re.finditer(r"(\d+\.\d+)\s*MB", txt):
            if m.group(0) != mb:
                v.append("%s 写的 %s ≠ 当前 exe %s" % (name, m.group(0), mb))
    s7 = comps.get("s7-facts.html", "")
    for need in ("%d 套题库 · %d 题" % (f["bank_sets"], f["bank_items"]), "96 / 48 / 30", mb):
        if need not in s7:
            v.append("s7-facts.html 缺 %r" % need)
    s8 = comps.get("s8-end.html", "")
    if "%s · %d 页离线站点 · 0 外部请求" % (mb, f["pages"]) not in s8:
        v.append("s8-end.html 事实行应为 %r" % ("MBTI-16.exe · %s · %d 页离线站点 · 0 外部请求" % (mb, f["pages"])))
    return v


@rule("promo.artifact", "promo", "成片 WKX2-MBTI-promo.mp4 存在且 ≥ 40 MB（十进制）", optional=True, requires=("promo-video/WKX2-MBTI-promo.mp4",))
def check_promo_artifact(root):
    mp4 = root / "promo-video/WKX2-MBTI-promo.mp4"
    if not mp4.exists():
        return ["缺成片 promo-video/WKX2-MBTI-promo.mp4"]
    if mp4.stat().st_size < 40_000_000:
        return ["成片体积异常：%.2f MB" % (mp4.stat().st_size / 1e6)]
    return []



# ── 2026-12 自主功能拓展：配对模型与本地数据跨页契约 ─────────────────────────
@rule("pair.contract", "pair", "配对实验室：参考模型 256 组合覆盖 5 形态且对称无虚假分数；pair.html 内嵌 16×4 数据与 SSR/无 JS 双视图")
def check_pair_contract(root):
    v = []
    root = Path(root)
    pm_path = root / "build/pair_model.py"
    js_src = root / "build/assets/js/pair.js"
    html_path = root / "dist/pair.html"
    for p in (pm_path, js_src, html_path):
        if not p.exists():
            v.append("缺配对功能文件：%s" % p.relative_to(root).as_posix())
    if v:
        return v

    spec = importlib.util.spec_from_file_location("_pair_contract_mod", pm_path)
    pm = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(pm)
    m = pm.load_model(root)
    order = m["order"]
    if len(order) != 16:
        v.append("功能栈模型类型数 %d（应 16）" % len(order))

    ctx_keys = [c["key"] for c in pm.CONTEXTS]
    if ctx_keys != ["relationships", "friends", "work", "careers"]:
        v.append("配对语境键 %s 异常" % ctx_keys)

    shapes_256 = set()
    for a in order:
        raa = pm.analyze(m, a, a, "work")
        if raa["shape"]["key"] != "mirror_self" or raa["same_axes"] != 4 or raa["diff_axes"] != 0:
            v.append("%s 自配形态/计数异常" % a)
            break
        for b in order:
            r1 = pm.analyze(m, a, b, "relationships")
            r2 = pm.analyze(m, b, a, "relationships")
            shapes_256.add(r1["shape"]["key"])
            if r1["shape"]["key"] not in pm.SHAPE_META:
                v.append("未知形态键 %s" % r1["shape"]["key"])
                break
            if (r1["shape"]["key"] != r2["shape"]["key"] or r1["same_axes"] != r2["same_axes"]
                    or r1["diff_axes"] != r2["diff_axes"] or r1["shared_count"] != r2["shared_count"]):
                v.append("配对计数/形态不对称：%s × %s" % (a, b))
                break
            if r1["same_axes"] + r1["diff_axes"] != 4:
                v.append("四字母同向+分歧 != 4：%s × %s" % (a, b))
                break
            for bad_k in ("score", "match_rate", "percent", "compatibility_pct"):
                if bad_k in r1:
                    v.append("结果混入打分/百分比字段 %s" % bad_k)
    missing_shapes = set(pm.SHAPE_META) - shapes_256
    if missing_shapes:
        v.append("16×16 组合未覆盖全部 5 种结构形态，缺：%s" % sorted(missing_shapes))

    # 网页静态产物：内嵌数据与 Python 参考模型一致、SSR 默认报告与无 JS 对照同在
    h = html_path.read_text(encoding="utf-8")
    md = re.search(r'<script type="application/json" id="pair-data">(.*?)</script>', h, re.S)
    if not md:
        v.append("pair.html 缺 #pair-data JSON 数据块")
    else:
        try:
            payload = json.loads(md.group(1))
        except Exception as exc:
            payload = None
            v.append("pair.html #pair-data 不是合法 JSON：%s" % exc)
        if isinstance(payload, dict):
            if set(payload.get("types", {}).keys()) != set(order) or len(payload.get("types", {})) != 16:
                v.append("pair.html #pair-data types 不是完整 16 型")
            pctx = [c.get("key") for c in payload.get("contexts", [])]
            if pctx != ctx_keys:
                v.append("pair.html #pair-data contexts 与模型不一致：%s" % pctx)
            dft = payload.get("default", {})
            if set(dft) >= {"a", "b", "ctx"} and dft["a"] in m["types"] and dft["b"] in m["types"]:
                ref = pm.analyze(m, dft["a"], dft["b"], dft["ctx"])
                lbl = ref["shape"]["label"]
                # SSR 报告与 JS 渲染共享同一形态标题与计数串
                needle = "四字母同向 %d / 分歧 %d · 阳面共有功能 %d 个" % (ref["same_axes"], ref["diff_axes"], ref["shared_count"])
                if lbl not in h:
                    v.append("pair.html SSR 缺参考模型形态标签「%s」" % lbl)
                if needle not in h:
                    v.append("pair.html SSR 可核对计数与参考模型不一致（应含 %r）" % needle)
                if ref["ex_a"]["lead_zh"] not in h or ref["ex_b"]["lead_zh"] not in h:
                    v.append("pair.html SSR 缺参考模型 lead_zh 中文要点译文")

    if 'data-view="rel"' not in h:
        v.append("pair.html 缺静态预渲染报告 data-view=rel")
    ns = re.findall(r"<noscript>(.*?)</noscript>", h, re.S)
    if not any('data-view="compare"' in b for b in ns):
        v.append("pair.html 的 <noscript> 内缺静态并排对照 data-view=compare")

    jtxt = js_src.read_text(encoding="utf-8")
    fake_pct = re.compile(r"(配对率|适配率|配对成功率|契合度|匹配度)[^0-9<>]{0,6}[0-9]+(?:\.[0-9]+)?\s*%")
    for label, s in (("pair.html", h), ("pair.js", jtxt)):
        mfp = fake_pct.search(s)
        if mfp:
            v.append("%s 出现百分比配对打分断言：%s" % (label, mfp.group(0)))
    return v


@rule("dist.local_data", "localdata", "本地数据跨页契约：4 个业务键名跨页一致、续答/键盘监听接线、导入 schema 校验、原文跳转链接与主题键隔离")
def check_dist_local_data(root):
    v = []
    root = Path(root)
    rels = {
        "pair_src": "build/assets/js/pair.js",
        "arc_src": "build/assets/js/archive.js",
        "q_src": "build/assets/js/quiz.js",
        "j_src": "build/assets/js/jungian-quiz.js",
        "pair_min": "dist/assets/js/pair.js",
        "arc_min": "dist/assets/js/archive.js",
        "q_min": "dist/assets/js/quiz.js",
        "j_min": "dist/assets/js/jungian-quiz.js",
        "test_h": "dist/test.html",
        "jtest_h": "dist/functions-test.html",
        "arc_h": "dist/archive.html",
        "method_h": "dist/method.html",
    }
    txt = {}
    for k, rel in rels.items():
        p = root / rel
        if not p.exists():
            v.append("缺文件：%s" % rel)
            return v
        txt[k] = p.read_text(encoding="utf-8")

    # 1. 跨页共享的 4 个业务 localStorage 键：pair.js / archive.js / 压缩产物必须同名
    business_keys = ("wkx2mbti.history.v1", "wkx2mbti.jungian8.v1", "wkx2mbti.clips.v1", "wkx2mbti.pairs.v1")
    for k in ("pair_src", "pair_min"):
        if "wkx2mbti.pairs.v1" not in txt[k]:
            v.append("%s 缺少配对收藏键 wkx2mbti.pairs.v1" % rels[k])
    for k in ("arc_src", "arc_min"):
        for bk in business_keys:
            if bk not in txt[k]:
                v.append("%s 缺少共享业务键 %s" % (rels[k], bk))

    # 2. 断点续答与键盘快捷键
    if 'id="resume-banner"' not in txt["test_h"]:
        v.append("test.html 缺 #resume-banner 容器")
    if 'id="jt-resume-banner"' not in txt["jtest_h"]:
        v.append("functions-test.html 缺 #jt-resume-banner 容器")
    for key, rkey in (("q_src", "wkx2mbti.resume.type.v1"), ("j_src", "wkx2mbti.resume.jungian.v1")):
        s = txt[key]
        for token in (rkey, "keydown", "ArrowLeft", "ArrowRight", "clearResume"):
            if token not in s:
                v.append("%s 续答/键盘契约缺少 %r" % (key, token))
    for key in ("q_min", "j_min"):
        for token in ("wkx2mbti.resume.", "ArrowLeft", "ArrowRight"):
            if token not in txt[key]:
                v.append("%s 压缩产物缺少 %r" % (rels[key], token))

    # 3. 档案室备份 schema / 校验导出 / 主题键保护 / method.html 诚实说明
    for k in ("arc_src", "arc_min"):
        if "wkx2mbti.backup.v1" not in txt[k]:
            v.append("%s 缺少备份 schema wkx2mbti.backup.v1" % rels[k])
        if "localStorage.clear(" in txt[k] or "localStorage.clear (" in txt[k]:
            v.append("%s 调用 localStorage.clear() 会连主题偏好一起抹掉" % rels[k])
        if "removeItem(" not in txt[k]:
            v.append("%s 缺少按键精准 removeItem 清理" % rels[k])
    for token in ("__arcValidateBackup", "__arcComputeJ8"):
        if token not in txt["arc_src"]:
            v.append("archive.js 缺可测纯函数导出 %s" % token)
    for token in ("wkx2mbti.resume.type.v1", "wkx2mbti.resume.jungian.v1", "wkx2mbti.clips.v1", "archive.html"):
        if token not in txt["method_h"]:
            v.append("method.html 隐私/存储说明缺 %s" % token)

    # 4. 16 个类型页均可跳到档案室摘抄区
    types = loadj(root, "content/types.json")["types"]
    for t in types:
        tp = root / "dist/type" / (t["slug"] + ".html")
        if not tp.exists() or "archive.html#clips" not in tp.read_text(encoding="utf-8"):
            v.append("类型页 %s 缺跳回本地档案室摘抄链接" % t["slug"])
    return v

# ── 运行器 ──────────────────────────────────────────────────────────────────
def _skip_reason(fn, root: Path) -> str | None:
    meta = fn._rule
    if meta["needs"] and not shutil.which(meta["needs"]):
        return "缺少可执行程序 %s" % meta["needs"]
    for req in meta["requires"]:
        if not (root / req).exists():
            return "缺少 %s（可选）" % req if meta["optional"] else "缺少 %s" % req
    return None


def run_rules(root: Path = ROOT, only: list[str] | None = None) -> list[dict]:
    results = []
    for fn in RULES:
        meta = fn._rule
        if only and not any(meta["id"] == o or meta["id"].startswith(o + ".") or meta["area"] == o for o in only):
            continue
        reason = _skip_reason(fn, root)
        if reason:
            results.append({"id": meta["id"], "area": meta["area"], "title": meta["title"],
                            "status": "skip", "reason": reason, "violations": []})
            continue
        try:
            vio = fn(root) or []
        except Exception as exc:  # 规则自身崩了也算失败，避免静默放过
            vio = ["规则执行异常：%s: %s" % (type(exc).__name__, exc)]
        results.append({"id": meta["id"], "area": meta["area"], "title": meta["title"],
                        "status": "pass" if not vio else "fail", "violations": vio})
    return results


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="WKX2's MBTI 仓库不变量校验")
    ap.add_argument("--list", action="store_true", help="列出规则 id")
    ap.add_argument("--facts", action="store_true", help="输出机器可测事实 JSON")
    ap.add_argument("--json", action="store_true", dest="as_json", help="机器可读结果")
    ap.add_argument("--only", default="", help="只跑指定区域或 id，逗号分隔（如 css,pack 或 data.types）")
    args = ap.parse_args(argv)

    if args.list:
        for fn in RULES:
            m = fn._rule
            print("%-22s %-6s %s" % (m["id"], m["area"], m["title"]))
        return 0
    if args.facts:
        print(json.dumps(facts(ROOT), ensure_ascii=False, indent=2))
        return 0

    only = [s.strip() for s in args.only.split(",") if s.strip()] or None
    results = run_rules(ROOT, only)
    failed = [r for r in results if r["status"] == "fail"]
    if args.as_json:
        print(json.dumps({"ok": not failed, "counts": _counts(results), "results": results}, ensure_ascii=False, indent=2))
    else:
        for r in results:
            mark = {"pass": "PASS", "fail": "FAIL", "skip": "SKIP"}[r["status"]]
            print("[%s] %-20s %s" % (mark, r["id"], r["title"]))
            if r["status"] == "fail":
                for x in r["violations"][:12]:
                    print("        ✗ %s" % x)
            elif r["status"] == "skip":
                print("        · %s" % r["reason"])
        c = _counts(results)
        print("-" * 70)
        print("规则 %d：通过 %d / 失败 %d / 跳过 %d" % (len(results), c["pass"], c["fail"], c["skip"]))
    return 1 if failed else 0


def _counts(results):
    return {"pass": sum(1 for r in results if r["status"] == "pass"),
            "fail": sum(1 for r in results if r["status"] == "fail"),
            "skip": sum(1 for r in results if r["status"] == "skip")}


if __name__ == "__main__":
    sys.exit(main())