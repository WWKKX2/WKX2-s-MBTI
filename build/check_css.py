"""设计系统自检（P4 建立，P6/P7 复用）。

用法：
    python build/check_css.py

检查项：
  1. tokens.css 的变量数量与分组
  2. 组件/排版 CSS 里是否出现硬编码颜色（tokens.css 自身除外）
  3. 全部 CSS 是否含外链、绝对路径、@import
  4. 每个 var() 引用是否都能解析到已定义变量
  5. 文字色与 16 型代号色的 WCAG 对比度
  6. fonts.css 引用的 woff2 是否都在磁盘上

退出码：0 = 全部通过；1 = 有失败项。
"""

from __future__ import annotations

import io
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CSS_DIR = ROOT / "build" / "assets" / "css"
FONT_DIR = ROOT / "build" / "assets" / "fonts"

COLOR_RE = re.compile(r"#[0-9a-fA-F]{3,8}\b|rgba?\([^)]*\)|hsla?\([^)]*\)")
VAR_RE = re.compile(r"var\(\s*(--[\w-]+)")
DEF_RE = re.compile(r"(--[\w-]+)\s*:")
COMMENT_RE = re.compile(r"(?s)/\*.*?\*/")

failures: list[str] = []
notes: list[str] = []


def read(p: Path) -> str:
    return io.open(p, encoding="utf-8").read()


def strip_comments(s: str) -> str:
    return COMMENT_RE.sub("", s)


def lum(hexcolor: str) -> float:
    h = hexcolor.lstrip("#")
    if len(h) == 3:
        h = "".join(c * 2 for c in h)
    rgb = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    f = [c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4 for c in rgb]
    return 0.2126 * f[0] + 0.7152 * f[1] + 0.0722 * f[2]


def contrast(a: str, b: str) -> float:
    la, lb = lum(a), lum(b)
    hi, lo = max(la, lb), min(la, lb)
    return (hi + 0.05) / (lo + 0.05)


def blend_white(hexcolor: str, alpha: float) -> str:
    """把 hsla(0,0%,100%,a) 这类白色透明层压到页面底色上，求等效实色。"""
    h = hexcolor.lstrip("#")
    base = [int(h[i:i + 2], 16) for i in (0, 2, 4)]
    out = [round(255 * alpha + c * (1 - alpha)) for c in base]
    return "#%02x%02x%02x" % tuple(out)


def main() -> int:
    css_files = sorted(CSS_DIR.glob("*.css"))
    if not css_files:
        print("✗ 找不到任何 CSS 文件")
        return 1
    fonts_css = FONT_DIR / "fonts.css"

    tokens_src = read(CSS_DIR / "tokens.css")
    tokens_active = strip_comments(tokens_src)
    defined = {m.group(1) for m in DEF_RE.finditer(tokens_active)}

    # 1. 变量统计
    print("=" * 68)
    print("1. tokens.css 变量统计")
    groups = {
        "颜色（含角色/类型/八维/代码/星云）": [t for t in defined if "color" in t or t.startswith("--role") or t.startswith("--type") or t.startswith("--ds-fn") or "nebula" in t or "traffic" in t or "code-" in t or "window" in t or "mask" in t or "grid-line" in t],
        "字体与字阶": [t for t in defined if t.startswith(("--ds-font", "--ds-text", "--ds-leading", "--ds-tracking", "--ds-weight"))],
        "间距/圆角/模糊/阴影": [t for t in defined if t.startswith(("--ds-space", "--ds-radius", "--ds-blur", "--ds-shadow"))],
        "动效": [t for t in defined if t.startswith(("--ds-dur", "--ds-ease", "--ds-enter"))],
        "布局与层级": [t for t in defined if t.startswith(("--ds-container", "--ds-header", "--ds-sidebar", "--ds-measure", "--ds-quiz-card", "--ds-gutter", "--ds-actionbar", "--ds-touch", "--ds-z-"))],
        "按钮与焦点": [t for t in defined if t.startswith(("--ds-btn", "--ds-focus"))],
    }
    for name, items in groups.items():
        print("   %-28s %3d" % (name, len(items)))
    print("   %-28s %3d" % ("合计（去重）", len(defined)))
    if len(defined) < 57:
        failures.append("变量数少于模板原有的 57 个")

    # 2. 硬编码颜色
    print("=" * 68)
    print("2. 硬编码颜色检查（tokens.css 之外一律禁止）")
    for p in css_files:
        if p.name == "tokens.css":
            continue
        body = strip_comments(read(p))
        hits = COLOR_RE.findall(body)
        if hits:
            failures.append("%s 出现硬编码颜色：%s" % (p.name, sorted(set(hits))))
            print("   ✗ %-20s %s" % (p.name, sorted(set(hits))))
        else:
            print("   ✓ %-20s 0 处" % p.name)

    # 3. 外链 / 绝对路径 / @import
    print("=" * 68)
    print("3. 外链、绝对路径、@import 检查")
    for p in css_files + [fonts_css]:
        body = strip_comments(read(p))
        bad = []
        if re.search(r"https?:", body):
            bad.append("http(s) 外链")
        if re.search(r"url\(\s*['\"]?/", body):
            bad.append("前导 / 绝对路径")
        if "@import" in body:
            bad.append("@import")
        if bad:
            failures.append("%s：%s" % (p.name, "、".join(bad)))
            print("   ✗ %-20s %s" % (p.name, "、".join(bad)))
        else:
            print("   ✓ %-20s 干净" % p.name)

    # 4. var() 引用解析
    print("=" * 68)
    print("4. var() 引用解析")
    # 变量可在 tokens.css 定义，也可在组件文件里局部定义（如 .btn 上的 --btn-h）；
    # 另有由页面内联注入的"内容层变量"，允许在 CSS 里直接使用：
    #   --card-accent / --role-color 由 build.py 写在 style 上
    # 以及由 site.js 在运行时按元素写入的"指针状态变量"（CSS 里均带缺省值）：
    #   --bx / --by 按钮径向扩散原点；--gx / --gy 卡片眩光位置；--i 交错入场序号
    # 以及 exe 宿主变量：--wb-tb-h 由 pack/titlebar_inject.js 只在 exe 内注入（CSS 里均带缺省值）
    INLINE_VARS = {"--card-accent", "--role-color", "--bx", "--by", "--gx", "--gy", "--i", "--btn-fill-d", "--wb-tb-h"}
    local_defs: set[str] = set()
    for p in css_files:
        local_defs |= {m.group(1) for m in DEF_RE.finditer(strip_comments(read(p)))}
    resolvable = defined | local_defs | INLINE_VARS

    unresolved: set[str] = set()
    total_refs = 0
    for p in css_files:
        body = strip_comments(read(p))
        for m in VAR_RE.finditer(body):
            total_refs += 1
            if m.group(1) not in resolvable:
                unresolved.add("%s → %s" % (p.name, m.group(1)))
    print("   引用总数 %d" % total_refs)
    if unresolved:
        failures.append("未定义的变量引用：%s" % sorted(unresolved))
        for u in sorted(unresolved):
            print("   ✗ %s" % u)
    else:
        print("   ✓ 全部可解析")

    # 5. 对比度
    print("=" * 68)
    print("5. 对比度（底色 #0a0a0a，WCAG 2.1）")
    values: dict[str, str] = {}
    for m in re.finditer(r"(--[\w-]+)\s*:\s*([^;]+);", tokens_active):
        values[m.group(1)] = m.group(2).strip()

    page = values["--ds-color-bg-page"]

    def resolve(name: str, depth: int = 0) -> str | None:
        if depth > 5 or name not in values:
            return None
        v = values[name]
        if v.startswith("var("):
            return resolve(VAR_RE.search(v).group(1), depth + 1)
        found = COLOR_RE.search(v)
        return found.group(0) if found else None

    def effective(name: str) -> str | None:
        raw = resolve(name)
        if raw is None:
            return None
        if raw.startswith("#"):
            return raw
        m = re.match(r"hsla\(0,\s*0%,\s*100%,\s*\.?([0-9.]+)\)", raw)
        if m:
            a = float("0." + m.group(1) if not m.group(1).startswith("0") else m.group(1))
            return blend_white(page, a)
        return None

    text_tokens = [
        "--ds-color-text-primary", "--ds-color-text-secondary",
        "--ds-color-text-description", "--ds-color-text-placeholder",
        "--ds-color-text-brand", "--ds-color-text-badge",
        "--ds-color-brand", "--ds-color-brand-light",
        "--role-analysts-ink", "--ds-code-string",
    ]
    for t in text_tokens:
        c = effective(t)
        if not c:
            notes.append("无法求值：%s" % t)
            continue
        r = contrast(c, page)
        ok = r >= 4.5
        print("   %s %-32s %-9s %5.2f" % ("✓" if ok else "⚠", t, c, r))
        if not ok and t not in ("--ds-color-text-placeholder",):
            failures.append("%s 对比度 %.2f < 4.5" % (t, r))
        if not ok:
            notes.append("%s = %.2f，仅可用于占位/装饰，不得承载正文" % (t, r))

    print("   ── 16 型代号色 ──")
    below: list[str] = []
    for code in ["intj", "intp", "entj", "entp", "infj", "infp", "enfj", "enfp",
                 "istj", "isfj", "estj", "esfj", "istp", "isfp", "estp", "esfp"]:
        t = "--type-" + code
        c = resolve(t)
        r = contrast(c, page)
        flag = "✓" if r >= 4.5 else "⚠"
        if r < 4.5:
            below.append("%s %s %.2f" % (code.upper(), c, r))
        print("   %s %-14s %-9s %5.2f" % (flag, t, c, r))
    if below:
        notes.append("代号色不达 4.5 的：%s（按规则只用于图形/大字）" % "；".join(below))

    # 6. 字体文件存在性
    print("=" * 68)
    print("6. fonts.css 引用的文件是否都在磁盘上")
    fsrc = strip_comments(read(fonts_css))
    refs = re.findall(r"url\(['\"]?([^'\")]+)['\"]?\)", fsrc)
    missing = [r for r in refs if not (FONT_DIR / r).exists()]
    print("   引用 %d 个文件，去重 %d 个" % (len(refs), len(set(refs))))
    if missing:
        failures.append("字体文件缺失：%s" % missing)
        print("   ✗ 缺失 %s" % missing)
    else:
        print("   ✓ 全部存在")

    # 汇总
    print("=" * 68)
    if notes:
        print("提示（不算失败）：")
        for n in notes:
            print("   · %s" % n)
    if failures:
        print("失败 %d 项：" % len(failures))
        for f in failures:
            print("   ✗ %s" % f)
        return 1
    print("全部通过 ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
