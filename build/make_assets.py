"""视觉资产生成器（P5）。

产出：
  build/assets/svg/brand-mark.svg        品牌标（四角星，currentColor）
  build/assets/svg/favicon.svg           站点图标
  build/assets/svg/nebula.svg            首页星云静态兜底（无 Canvas 时用）
  build/assets/svg/type/{slug}.svg ×16   16 型几何图形（currentColor）
  build/assets/preview/type-glyphs.png   16 型图形总览（供人工过目）
  build/assets/preview/hero-nebula.png   首页主视觉预览

设计语法（16 型图形不是随手画的，四个字母各管一层）：
  第 1 字母 E/I → 环绕层：I = 同心内聚环，E = 向外射线
  第 2 字母 S/N → 纹理层：S = 正交方框，N = 交叉弧线
  第 3 字母 T/F → 核心形：T = 菱形（锐角），F = 圆（圆润）
  第 4 字母 J/P → 排布：J = 正位对称，P = 旋转 22.5° + 核心微偏 + 点缀错位

颜色单一事实源：全部从 build/assets/css/tokens.css 读取，不在本文件写死。
纯标准库，无第三方依赖。重跑幂等。

用法：
    python build/make_assets.py            # 生成全部
    python build/make_assets.py --svg-only # 只生成 SVG，跳过 PNG 预览
"""

from __future__ import annotations

import io
import math
import re
import struct
import sys
import zlib
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CSS = ROOT / "build" / "assets" / "css" / "tokens.css"
SVG_DIR = ROOT / "build" / "assets" / "svg"
TYPE_DIR = SVG_DIR / "type"
FUNC_DIR = SVG_DIR / "func"
PREVIEW_DIR = ROOT / "build" / "assets" / "preview"

FUNC_ORDER = ["ni", "ne", "si", "se", "ti", "te", "fi", "fe"]

TYPE_ORDER = [
    ("analysts", ["intj", "intp", "entj", "entp"]),
    ("diplomats", ["infj", "infp", "enfj", "enfp"]),
    ("sentinels", ["istj", "isfj", "estj", "esfj"]),
    ("explorers", ["istp", "isfp", "estp", "esfp"]),
]
ROLE_LABEL = {
    "analysts": "ANALYSTS",
    "diplomats": "DIPLOMATS",
    "sentinels": "SENTINELS",
    "explorers": "EXPLORERS",
}


# ── 读取 token ────────────────────────────────────────────────────────────
def load_tokens() -> dict[str, str]:
    src = io.open(CSS, encoding="utf-8").read()
    src = re.sub(r"(?s)/\*.*?\*/", "", src)
    return {m.group(1): m.group(2).strip()
            for m in re.finditer(r"(--[\w-]+)\s*:\s*([^;]+);", src)}


TOKENS = load_tokens()


def hexrgb(v: str) -> tuple[int, int, int]:
    h = v.lstrip("#")
    if len(h) == 3:
        h = "".join(c * 2 for c in h)
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))  # type: ignore[return-value]


BG = hexrgb(TOKENS["--ds-color-bg-page"])
BRAND = hexrgb(TOKENS["--ds-color-brand"])
TYPE_RGB = {c: hexrgb(TOKENS["--type-" + c]) for _, cs in TYPE_ORDER for c in cs}


# ── 几何图元（240×240 画布，中心 120,120）────────────────────────────────
# 每个图元 = (kind, 参数..., 线宽, 不透明度)
def glyph_primitives(code: str) -> list[tuple]:
    code = code.upper()
    e_i, s_n, t_f, j_p = code[0], code[1], code[2], code[3]
    cx, cy = 120.0, 120.0
    rot = 0.0 if j_p == "J" else math.radians(22.5)
    ox, oy = (0.0, 0.0) if j_p == "J" else (6.0, -4.0)
    P: list[tuple] = []

    def R(x: float, y: float) -> tuple[float, float]:
        """绕中心旋转（P 型整体转 22.5°）"""
        dx, dy = x - cx, y - cy
        return (cx + dx * math.cos(rot) - dy * math.sin(rot),
                cy + dx * math.sin(rot) + dy * math.cos(rot))

    # 统一外环：所有 16 型共用，建立"同一套图谱"的识别
    P.append(("ring", cx, cy, 104.0, 1.0, 0.16))

    # 环绕层 E/I
    if e_i == "I":
        P.append(("ring", cx, cy, 52.0, 1.6, 0.5))
    else:
        for k in range(6):
            a = math.tau * k / 6 + (rot if j_p == "P" else 0.0)
            x1, y1 = cx + 58 * math.cos(a), cy + 58 * math.sin(a)
            x2, y2 = cx + 88 * math.cos(a), cy + 88 * math.sin(a)
            P.append(("seg", x1, y1, x2, y2, 1.8, 0.55))

    # 纹理层 S/N
    if s_n == "S":
        half = 66.0
        corners = [R(cx - half, cy - half), R(cx + half, cy - half),
                   R(cx + half, cy + half), R(cx - half, cy + half)]
        for i in range(4):
            a, b = corners[i], corners[(i + 1) % 4]
            P.append(("seg", a[0], a[1], b[0], b[1], 1.4, 0.42))
    else:
        for start in (math.radians(200), math.radians(20)):
            P.append(("arc", cx, cy, 86.0, start + rot, start + rot + math.radians(120), 1.6, 0.48))

    # 核心形 T/F
    if t_f == "T":
        r = 34.0
        pts = [(cx + ox, cy - r + oy), (cx + r + ox, cy + oy),
               (cx + ox, cy + r + oy), (cx - r + ox, cy + oy)]
        pts = [R(x, y) for x, y in pts]
        for i in range(4):
            a, b = pts[i], pts[(i + 1) % 4]
            P.append(("seg", a[0], a[1], b[0], b[1], 2.4, 0.95))
    else:
        P.append(("ring", cx + ox, cy + oy, 32.0, 2.4, 0.95))

    # 核心点
    P.append(("dot", cx + ox, cy + oy, 4.5, 0.0, 1.0))

    # 点缀：J 四点对称，P 三点错位
    spots = [0, 90, 180, 270] if j_p == "J" else [15, 130, 250]
    for deg in spots:
        a = math.radians(deg) + rot
        P.append(("dot", cx + 96 * math.cos(a), cy + 96 * math.sin(a), 3.0, 0.0, 0.55))
    return P


def primitives_to_svg(prims: list[tuple], uid: str) -> str:
    out = [
        f'<defs><radialGradient id="core-{uid}">'
        '<stop offset="0" stop-color="currentColor" stop-opacity=".22"/>'
        '<stop offset="1" stop-color="currentColor" stop-opacity="0"/>'
        '</radialGradient></defs>',
        f'<circle cx="120" cy="120" r="64" fill="url(#core-{uid})" stroke="none"/>',
    ]
    for p in prims:
        kind = p[0]
        if kind == "ring":
            _, cx, cy, r, w, op = p
            out.append(f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{r:.1f}" '
                       f'stroke="currentColor" stroke-width="{w}" opacity="{op}"/>')
        elif kind == "dot":
            _, cx, cy, r, _w, op = p
            out.append(f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{r:.1f}" '
                       f'fill="currentColor" stroke="none" opacity="{op}"/>')
        elif kind == "seg":
            _, x1, y1, x2, y2, w, op = p
            out.append(f'<path d="M{x1:.1f} {y1:.1f}L{x2:.1f} {y2:.1f}" '
                       f'stroke="currentColor" stroke-width="{w}" stroke-linecap="round" opacity="{op}"/>')
        elif kind == "arc":
            _, cx, cy, r, a0, a1, w, op = p
            x1, y1 = cx + r * math.cos(a0), cy + r * math.sin(a0)
            x2, y2 = cx + r * math.cos(a1), cy + r * math.sin(a1)
            large = 1 if (a1 - a0) > math.pi else 0
            out.append(f'<path d="M{x1:.1f} {y1:.1f}A{r:.1f} {r:.1f} 0 {large} 1 {x2:.1f} {y2:.1f}" '
                       f'stroke="currentColor" stroke-width="{w}" stroke-linecap="round" opacity="{op}"/>')
    return "\n    ".join(out)


def write_type_svgs() -> list[Path]:
    TYPE_DIR.mkdir(parents=True, exist_ok=True)
    paths = []
    for _, codes in TYPE_ORDER:
        for code in codes:
            body = primitives_to_svg(glyph_primitives(code), code)
            svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 240 240" '
                   f'fill="none" role="img" aria-label="{code.upper()} 几何图形">\n'
                   f'  <g>\n    {body}\n  </g>\n</svg>\n')
            p = TYPE_DIR / f"{code}.svg"
            io.open(p, "w", encoding="utf-8", newline="\n").write(svg)
            paths.append(p)
    return paths


BRAND_PATH = "M16 3l3.6 9.4L29 16l-9.4 3.6L16 29l-3.6-9.4L3 16l9.4-3.6z"


# ── 荣格八维功能图形（240×240 画布）──────────────────────────────────────
def function_primitives(fid: str) -> list[tuple]:
    """每个功能一个几何母题：同一外环 + 各自的「收 / 放 / 层 / 现 / 构 / 推 / 尺 / 联」。"""
    cx, cy = 120.0, 120.0
    P: list[tuple] = [("ring", cx, cy, 104.0, 1.0, 0.16)]
    if fid == "ni":      # 向内收拢：上下括号向中轴合拢，核心环 + 中心点
        P += [
            ("arc", cx, cy, 84.0, math.radians(205), math.radians(335), 1.8, 0.55),
            ("arc", cx, cy, 84.0, math.radians(25), math.radians(155), 1.8, 0.55),
            ("seg", cx, 54.0, cx, 96.0, 1.6, 0.6),
            ("seg", cx, 144.0, cx, 186.0, 1.6, 0.6),
            ("ring", cx, cy, 34.0, 2.2, 0.95),
            ("dot", cx, cy, 5.0, 0.0, 1.0),
        ]
    elif fid == "ne":    # 向外发散：中心向六方射出，末端分叉成小节点
        P.append(("dot", cx, cy, 6.0, 0.0, 1.0))
        for k in range(6):
            a = math.tau * k / 6 - math.pi / 2
            x1, y1 = cx + 24 * math.cos(a), cy + 24 * math.sin(a)
            x2, y2 = cx + 72 * math.cos(a), cy + 72 * math.sin(a)
            P += [
                ("seg", x1, y1, x2, y2, 1.8, 0.8),
                ("dot", x2, y2, 5.0, 0.0, 0.9),
            ]
            for da in (-0.55, 0.55):
                b = a + da
                bx, by = x2 + 22 * math.cos(b), y2 + 22 * math.sin(b)
                P += [("seg", x2, y2, bx, by, 1.3, 0.45), ("dot", bx, by, 3.0, 0.0, 0.55)]
    elif fid == "si":    # 归档分层：方框里四条横向档案线
        for a, b in [((66, 74), (174, 74)), ((174, 74), (174, 166)),
                     ((174, 166), (66, 166)), ((66, 166), (66, 74))]:
            P.append(("seg", a[0], a[1], b[0], b[1], 1.4, 0.4))
        for y, x2 in [(94, 150), (114, 162), (134, 154), (154, 142)]:
            P.append(("seg", 84.0, float(y), float(x2), float(y), 2.0, 0.85))
        P.append(("dot", 84.0, 94.0, 3.5, 0.0, 0.9))
    elif fid == "se":    # 当下爆发：中心菱形 + 八向射线
        pts = [(cx, cy - 42), (cx + 42, cy), (cx, cy + 42), (cx - 42, cy)]
        for i in range(4):
            a, b = pts[i], pts[(i + 1) % 4]
            P.append(("seg", a[0], a[1], b[0], b[1], 2.2, 0.95))
        P.append(("dot", cx, cy, 6.0, 0.0, 1.0))
        for k in range(8):
            a = math.tau * k / 8
            r1 = 54.0 if k % 2 == 0 else 50.0
            r2 = 90.0 if k % 2 == 0 else 74.0
            P.append(("seg", cx + r1 * math.cos(a), cy + r1 * math.sin(a),
                      cx + r2 * math.cos(a), cy + r2 * math.sin(a), 1.8, 0.6 if k % 2 == 0 else 0.38))
    elif fid == "ti":    # 内部构架：嵌套方框 + 对角支撑
        for half, w, op in [(78.0, 1.4, 0.42), (46.0, 2.2, 0.95)]:
            c = [(cx - half, cy - half), (cx + half, cy - half),
                 (cx + half, cy + half), (cx - half, cy + half)]
            for i in range(4):
                a, b = c[i], c[(i + 1) % 4]
                P.append(("seg", a[0], a[1], b[0], b[1], w, op))
        for sx in (-1, 1):
            for sy in (-1, 1):
                P.append(("seg", cx + 46 * sx, cy + 46 * sy, cx + 78 * sx, cy + 78 * sy, 1.2, 0.32))
        P.append(("dot", cx, cy, 4.5, 0.0, 1.0))
    elif fid == "te":    # 外部推进：三条带箭头的流程条
        P.append(("seg", 70.0, 82.0, 70.0, 158.0, 1.6, 0.5))
        for y, x2 in [(92, 150), (120, 172), (148, 136)]:
            P += [
                ("seg", 70.0, float(y), float(x2), float(y), 2.2, 0.88),
                ("seg", float(x2) - 10, y - 7.0, float(x2), float(y), 2.0, 0.88),
                ("seg", float(x2) - 10, y + 7.0, float(x2), float(y), 2.0, 0.88),
            ]
        P.append(("dot", 70.0, 120.0, 4.5, 0.0, 0.95))
    elif fid == "fi":    # 内在准星：同心内环 + 四个方向点
        P += [
            ("ring", cx, cy, 46.0, 2.2, 0.95),
            ("ring", cx, cy, 20.0, 1.6, 0.6),
            ("dot", cx, cy, 4.5, 0.0, 1.0),
        ]
        for k in range(4):
            a = math.radians(45 + 90 * k)
            P.append(("dot", cx + 68 * math.cos(a), cy + 68 * math.sin(a), 4.0, 0.0, 0.55))
    elif fid == "fe":    # 关系联结：三环相交 + 中心点
        for ox, oy in [(120, 90), (92, 144), (148, 144)]:
            P.append(("ring", float(ox), float(oy), 34.0, 1.9, 0.82))
        P.append(("dot", 120.0, 126.0, 5.0, 0.0, 1.0))
    else:
        raise ValueError("未知功能：%s" % fid)
    return P


def write_function_svgs() -> list[Path]:
    FUNC_DIR.mkdir(parents=True, exist_ok=True)
    paths = []
    for fid in FUNC_ORDER:
        body = primitives_to_svg(function_primitives(fid), "fn-" + fid)
        label = {"ni": "Ni 内倾直觉", "ne": "Ne 外倾直觉", "si": "Si 内倾感觉", "se": "Se 外倾感觉",
                 "ti": "Ti 内倾思考", "te": "Te 外倾思考", "fi": "Fi 内倾情感", "fe": "Fe 外倾情感"}[fid]
        svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 240 240" '
               f'fill="none" role="img" aria-label="{label} 几何图形">\n'
               f'  <g>\n    {body}\n  </g>\n</svg>\n')
        p = FUNC_DIR / f"{fid}.svg"
        io.open(p, "w", encoding="utf-8", newline="\n").write(svg)
        paths.append(p)
    return paths


def write_brand_and_favicon() -> list[Path]:
    SVG_DIR.mkdir(parents=True, exist_ok=True)
    brand = (
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 32 32" fill="none" '
        'role="img" aria-label="WKX2\'s MBTI">\n'
        f'  <path d="{BRAND_PATH}" fill="currentColor"/>\n'
        '  <circle cx="16" cy="16" r="3.2" fill="var(--ds-color-bg-page, #0a0a0a)"/>\n'
        '</svg>\n'
    )
    p1 = SVG_DIR / "brand-mark.svg"
    io.open(p1, "w", encoding="utf-8", newline="\n").write(brand)

    # favicon 不能用 CSS 变量（浏览器以独立文档加载），颜色从 token 取值写死
    bg = TOKENS["--ds-color-bg-page"]
    br = TOKENS["--ds-color-brand"]
    fav = (
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 32 32">\n'
        f'  <rect width="32" height="32" rx="7" fill="{bg}"/>\n'
        f'  <path d="{BRAND_PATH}" fill="{br}"/>\n'
        f'  <circle cx="16" cy="16" r="3.2" fill="{bg}"/>\n'
        '</svg>\n'
    )
    p2 = SVG_DIR / "favicon.svg"
    io.open(p2, "w", encoding="utf-8", newline="\n").write(fav)
    return [p1, p2]


def write_nebula() -> Path:
    """首页 Hero 的静态兜底：Canvas 不可用时仍有一层星云。"""
    n = [TOKENS[f"--ds-nebula-{i}"] for i in range(1, 8)]
    halo = TOKENS["--ds-color-nebula-halo"]
    page = TOKENS["--ds-color-bg-page"]
    svg = f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1600 900" preserveAspectRatio="xMidYMid slice" role="presentation">
  <defs>
    <linearGradient id="base" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0" stop-color="{n[1]}"/>
      <stop offset=".55" stop-color="{n[0]}"/>
      <stop offset="1" stop-color="{page}"/>
    </linearGradient>
    <radialGradient id="g1" cx=".22" cy=".18" r=".5">
      <stop offset="0" stop-color="{n[5]}" stop-opacity=".85"/>
      <stop offset="1" stop-color="{n[5]}" stop-opacity="0"/>
    </radialGradient>
    <radialGradient id="g2" cx=".74" cy=".12" r=".46">
      <stop offset="0" stop-color="{n[3]}" stop-opacity=".8"/>
      <stop offset="1" stop-color="{n[3]}" stop-opacity="0"/>
    </radialGradient>
    <radialGradient id="g3" cx=".5" cy=".52" r=".58">
      <stop offset="0" stop-color="{n[2]}" stop-opacity=".9"/>
      <stop offset="1" stop-color="{n[2]}" stop-opacity="0"/>
    </radialGradient>
    <radialGradient id="g4" cx=".86" cy=".46" r=".34">
      <stop offset="0" stop-color="{n[6]}" stop-opacity=".55"/>
      <stop offset="1" stop-color="{n[6]}" stop-opacity="0"/>
    </radialGradient>
    <radialGradient id="g5" cx=".1" cy=".6" r=".4">
      <stop offset="0" stop-color="{n[4]}" stop-opacity=".6"/>
      <stop offset="1" stop-color="{n[4]}" stop-opacity="0"/>
    </radialGradient>
    <radialGradient id="halo" cx=".5" cy="0" r=".7">
      <stop offset="0" stop-color="{halo}"/>
      <stop offset="1" stop-color="{halo}" stop-opacity="0"/>
    </radialGradient>
  </defs>
  <rect width="1600" height="900" fill="url(#base)"/>
  <rect width="1600" height="900" fill="url(#g3)"/>
  <rect width="1600" height="900" fill="url(#g1)"/>
  <rect width="1600" height="900" fill="url(#g2)"/>
  <rect width="1600" height="900" fill="url(#g4)"/>
  <rect width="1600" height="900" fill="url(#g5)"/>
  <rect width="1600" height="900" fill="url(#halo)"/>
</svg>
'''
    p = SVG_DIR / "nebula.svg"
    io.open(p, "w", encoding="utf-8", newline="\n").write(svg)
    return p


# ── 纯标准库光栅化（只为生成预览 PNG，站点本身用 SVG）────────────────────
class Canvas:
    def __init__(self, w: int, h: int, bg: tuple[int, int, int]):
        self.w, self.h = w, h
        row = bytes(bg) * w
        self.buf = bytearray(row * h)

    def blend(self, x: int, y: int, rgb: tuple[int, int, int], a: float) -> None:
        if a <= 0.003 or x < 0 or y < 0 or x >= self.w or y >= self.h:
            return
        i = (y * self.w + x) * 3
        b = self.buf
        inv = 1.0 - a
        b[i] = int(rgb[0] * a + b[i] * inv)
        b[i + 1] = int(rgb[1] * a + b[i + 1] * inv)
        b[i + 2] = int(rgb[2] * a + b[i + 2] * inv)

    def downsample(self, f: int) -> "Canvas":
        w, h = self.w // f, self.h // f
        out = Canvas(w, h, BG)
        src, dst = self.buf, out.buf
        n = f * f
        for y in range(h):
            for x in range(w):
                r = g = b = 0
                for dy in range(f):
                    base = ((y * f + dy) * self.w + x * f) * 3
                    for dx in range(f):
                        i = base + dx * 3
                        r += src[i]; g += src[i + 1]; b += src[i + 2]
                j = (y * w + x) * 3
                dst[j] = r // n; dst[j + 1] = g // n; dst[j + 2] = b // n
        return out

    def blit(self, other: "Canvas", ox: int, oy: int) -> None:
        for y in range(other.h):
            ty = oy + y
            if ty < 0 or ty >= self.h:
                continue
            s = y * other.w * 3
            d = (ty * self.w + ox) * 3
            self.buf[d:d + other.w * 3] = other.buf[s:s + other.w * 3]

    def save(self, path: Path) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        raw = bytearray()
        stride = self.w * 3
        for y in range(self.h):
            raw.append(0)
            raw += self.buf[y * stride:(y + 1) * stride]

        def chunk(tag: bytes, data: bytes) -> bytes:
            return (struct.pack(">I", len(data)) + tag + data
                    + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))

        png = (b"\x89PNG\r\n\x1a\n"
               + chunk(b"IHDR", struct.pack(">IIBBBBB", self.w, self.h, 8, 2, 0, 0, 0))
               + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
               + chunk(b"IEND", b""))
        path.write_bytes(png)


AA = 1.0


def _cov(d: float, half: float) -> float:
    """距离 → 覆盖率（1px 羽化）"""
    t = half + AA - d
    if t <= 0:
        return 0.0
    if t >= 2 * AA:
        return 1.0
    return t / (2 * AA)


def draw_seg(c: Canvas, x1: float, y1: float, x2: float, y2: float,
             w: float, rgb, op: float, glow: bool = True) -> None:
    dx, dy = x2 - x1, y2 - y1
    L2 = dx * dx + dy * dy
    passes = [(w * 3.2, op * 0.10), (w, op)] if glow else [(w, op)]
    for width, alpha in passes:
        if alpha <= 0.004:
            continue
        half = width / 2
        pad = half + AA + 1
        x0 = int(min(x1, x2) - pad); x9 = int(max(x1, x2) + pad) + 1
        y0 = int(min(y1, y2) - pad); y9 = int(max(y1, y2) + pad) + 1
        for y in range(max(0, y0), min(c.h, y9)):
            py = y + 0.5
            for x in range(max(0, x0), min(c.w, x9)):
                px = x + 0.5
                t = 0.0 if L2 == 0 else max(0.0, min(1.0, ((px - x1) * dx + (py - y1) * dy) / L2))
                qx, qy = x1 + t * dx, y1 + t * dy
                d = math.hypot(px - qx, py - qy)
                a = _cov(d, half) * alpha
                if a > 0.003:
                    c.blend(x, y, rgb, a)


def draw_ring(c: Canvas, cx: float, cy: float, r: float, w: float,
              rgb, op: float, glow: bool = True) -> None:
    passes = [(w * 3.2, op * 0.10), (w, op)] if glow else [(w, op)]
    for width, alpha in passes:
        if alpha <= 0.004:
            continue
        half = width / 2
        pad = r + half + AA + 1
        x0 = int(cx - pad); x9 = int(cx + pad) + 1
        y0 = int(cy - pad); y9 = int(cy + pad) + 1
        for y in range(max(0, y0), min(c.h, y9)):
            py = y + 0.5
            for x in range(max(0, x0), min(c.w, x9)):
                px = x + 0.5
                d = abs(math.hypot(px - cx, py - cy) - r)
                a = _cov(d, half) * alpha
                if a > 0.003:
                    c.blend(x, y, rgb, a)


def draw_arc(c: Canvas, cx: float, cy: float, r: float, a0: float, a1: float,
             w: float, rgb, op: float) -> None:
    half = w / 2
    pad = r + half + AA + 1
    x0 = int(cx - pad); x9 = int(cx + pad) + 1
    y0 = int(cy - pad); y9 = int(cy + pad) + 1
    e0 = (cx + r * math.cos(a0), cy + r * math.sin(a0))
    e1 = (cx + r * math.cos(a1), cy + r * math.sin(a1))
    span = a1 - a0
    for y in range(max(0, y0), min(c.h, y9)):
        py = y + 0.5
        for x in range(max(0, x0), min(c.w, x9)):
            px = x + 0.5
            ang = math.atan2(py - cy, px - cx)
            rel = (ang - a0) % math.tau
            if rel <= span:
                d = abs(math.hypot(px - cx, py - cy) - r)
            else:
                d = min(math.hypot(px - e0[0], py - e0[1]),
                        math.hypot(px - e1[0], py - e1[1]))
            a = _cov(d, half) * op
            if a > 0.003:
                c.blend(x, y, rgb, a)


def draw_dot(c: Canvas, cx: float, cy: float, r: float, rgb, op: float) -> None:
    pad = r + AA + 1
    for y in range(int(cy - pad), int(cy + pad) + 1):
        for x in range(int(cx - pad), int(cx + pad) + 1):
            d = math.hypot(x + 0.5 - cx, y + 0.5 - cy)
            a = _cov(d, r) * op
            if a > 0.003:
                c.blend(x, y, rgb, a)


def draw_glow(c: Canvas, cx: float, cy: float, r: float, rgb, op: float) -> None:
    """核心柔光：与 SVG 里的 radialGradient 同参数（二次衰减）。"""
    for y in range(max(0, int(cy - r)), min(c.h, int(cy + r) + 1)):
        for x in range(max(0, int(cx - r)), min(c.w, int(cx + r) + 1)):
            d = math.hypot(x + .5 - cx, y + .5 - cy) / r
            if d >= 1:
                continue
            a = (1 - d) ** 2 * op
            if a > .004:
                c.blend(x, y, rgb, a)


def fill_poly_aa(c: Canvas, pts: list[tuple[float, float]], rgb, op: float) -> None:
    """扫描线填充 + 2×2 子采样抗锯齿（用于品牌标实心星形）。"""
    xs = [p[0] for p in pts]; ys = [p[1] for p in pts]
    x0, x9 = int(min(xs)) - 1, int(max(xs)) + 2
    y0, y9 = int(min(ys)) - 1, int(max(ys)) + 2
    n = len(pts)
    subs = [(0.25, 0.25), (0.75, 0.25), (0.25, 0.75), (0.75, 0.75)]
    for y in range(max(0, y0), min(c.h, y9)):
        for x in range(max(0, x0), min(c.w, x9)):
            hits = 0
            for sx, sy in subs:
                px, py = x + sx, y + sy
                inside = False
                j = n - 1
                for i in range(n):
                    xi, yi = pts[i]; xj, yj = pts[j]
                    if (yi > py) != (yj > py):
                        t = (py - yi) / (yj - yi)
                        if px < xi + t * (xj - xi):
                            inside = not inside
                    j = i
                hits += inside
            if hits:
                c.blend(x, y, rgb, op * hits / 4)


def render_prims(c: Canvas, prims: list[tuple], rgb, scale: float = 1.0,
                 ox: float = 0.0, oy: float = 0.0) -> None:
    draw_glow(c, 120 * scale + ox, 120 * scale + oy, 64 * scale, rgb, 0.22)
    for p in prims:
        k = p[0]
        if k == "ring":
            _, cx, cy, r, w, op = p
            draw_ring(c, cx * scale + ox, cy * scale + oy, r * scale, w * scale, rgb, op)
        elif k == "dot":
            _, cx, cy, r, _w, op = p
            draw_dot(c, cx * scale + ox, cy * scale + oy, r * scale, rgb, op)
        elif k == "seg":
            _, x1, y1, x2, y2, w, op = p
            draw_seg(c, x1 * scale + ox, y1 * scale + oy, x2 * scale + ox, y2 * scale + oy,
                     w * scale, rgb, op)
        elif k == "arc":
            _, cx, cy, r, a0, a1, w, op = p
            draw_arc(c, cx * scale + ox, cy * scale + oy, r * scale, a0, a1, w * scale, rgb, op)


# ── 极简线条字（只为预览图标注，站点文字一律用真字体）────────────────────
FONT: dict[str, list[tuple[float, float, float, float]]] = {
    "A": [(0, 1, .5, 0), (.5, 0, 1, 1), (.2, .62, .8, .62)],
    "B": [(0, 0, 0, 1), (0, 0, .68, .12), (.68, .12, .68, .38), (.68, .38, 0, .5),
          (0, .5, .78, .62), (.78, .62, .78, .88), (.78, .88, 0, 1)],
    "K": [(0, 0, 0, 1), (1, 0, 0, .55), (.28, .4, 1, 1)],
    "W": [(0, 0, .25, 1), (.25, 1, .5, .45), (.5, .45, .75, 1), (.75, 1, 1, 0)],
    "2": [(.05, .2, .5, 0), (.5, 0, .95, .25), (.95, .25, .1, 1), (.1, 1, 1, 1)],
    "D": [(0, 0, 0, 1), (0, 0, .65, .16), (.65, .16, .65, .84), (.65, .84, 0, 1)],
    "E": [(1, 0, 0, 0), (0, 0, 0, 1), (0, 1, 1, 1), (0, .5, .72, .5)],
    "F": [(1, 0, 0, 0), (0, 0, 0, 1), (0, .5, .72, .5)],
    "I": [(.5, 0, .5, 1), (.15, 0, .85, 0), (.15, 1, .85, 1)],
    "J": [(.2, 0, 1, 0), (.78, 0, .78, .74), (.78, .74, .5, 1), (.5, 1, .18, .84)],
    "L": [(0, 0, 0, 1), (0, 1, 1, 1)],
    "M": [(0, 1, 0, 0), (0, 0, .5, .55), (.5, .55, 1, 0), (1, 0, 1, 1)],
    "N": [(0, 1, 0, 0), (0, 0, 1, 1), (1, 1, 1, 0)],
    "O": [(math.cos(math.tau * i / 12) * .5 + .5, math.sin(math.tau * i / 12) * .5 + .5,
           math.cos(math.tau * (i + 1) / 12) * .5 + .5, math.sin(math.tau * (i + 1) / 12) * .5 + .5)
          for i in range(12)],
    "P": [(0, 1, 0, 0), (0, 0, .78, .12), (.78, .12, .78, .38), (.78, .38, 0, .5)],
    "R": [(0, 1, 0, 0), (0, 0, .78, .12), (.78, .12, .78, .38), (.78, .38, 0, .5), (.34, .5, 1, 1)],
    "S": [(1, .14, .58, 0), (.58, 0, .14, .2), (.14, .2, .5, .5),
          (.5, .5, .88, .76), (.88, .76, .46, 1), (.46, 1, .04, .84)],
    "T": [(0, 0, 1, 0), (.5, 0, .5, 1)],
    "X": [(0, 0, 1, 1), (1, 0, 0, 1)],
    "Y": [(0, 0, .5, .5), (1, 0, .5, .5), (.5, .5, .5, 1)],
    " ": [],
}


def draw_text(c: Canvas, text: str, x: float, y: float, h: float,
              rgb, op: float, w: float = 2.0, tracking: float = .42) -> float:
    cw = h * .62
    for ch in text.upper():
        for (a, b, d, e) in FONT.get(ch, []):
            draw_seg(c, x + a * cw, y + b * h, x + d * cw, y + e * h, w, rgb, op, glow=False)
        x += cw + h * tracking
    return x


def text_width(text: str, h: float, tracking: float = .42) -> float:
    cw = h * .62
    return len(text) * (cw + h * tracking) - h * tracking


# ── 预览图 ────────────────────────────────────────────────────────────────
def make_glyph_sheet(path: Path) -> None:
    SS = 2
    pad, col_w, row_h = 64, 368, 430
    W, H = pad * 2 + col_w * 4, 150 + row_h * 4 + 30
    sheet = Canvas(W, H, BG)
    white = hexrgb(TOKENS["--ds-color-text-primary"])
    desc = (132, 132, 132)

    for ri, (role, codes) in enumerate(TYPE_ORDER):
        ry = 150 + ri * row_h
        rgb = TYPE_RGB[codes[0]]
        draw_seg(sheet, pad, ry - 34, pad + 26, ry - 34, 3, rgb, .9, glow=False)
        draw_text(sheet, ROLE_LABEL[role], pad + 40, ry - 44, 17, desc, .85, w=1.6)
        for ci, code in enumerate(codes):
            cx0 = pad + ci * col_w
            tile = Canvas(300 * SS, 300 * SS, BG)
            render_prims(tile, glyph_primitives(code), TYPE_RGB[code],
                         scale=1.25 * SS, ox=0, oy=0)
            tile = tile.downsample(SS)
            sheet.blit(tile, cx0 + (col_w - 300) // 2, ry)
            label = code.upper()
            tw = text_width(label, 24)
            draw_text(sheet, label, cx0 + (col_w - tw) / 2, ry + 320, 24, white, .92, w=2.2)
    sheet.save(path)


def make_hero_preview(path: Path) -> None:
    W, H = 1600, 620
    c = Canvas(W, H, BG)
    n = [hexrgb(TOKENS[f"--ds-nebula-{i}"]) for i in range(1, 8)]
    base_top, base_mid = n[1], n[0]

    # 底层竖向渐变
    for y in range(H):
        t = y / (H - 1)
        if t < .55:
            k = t / .55
            rgb = tuple(int(base_top[i] * (1 - k) + base_mid[i] * k) for i in range(3))
        else:
            k = (t - .55) / .45
            rgb = tuple(int(base_mid[i] * (1 - k) + BG[i] * k) for i in range(3))
        row = bytes(rgb) * W
        c.buf[y * W * 3:(y + 1) * W * 3] = row

    # 五团径向光斑（与 nebula.svg 同参数）
    blobs = [(0.22, .18, .42, n[5], .50), (0.74, .12, .38, n[3], .46),
             (0.50, .52, .50, n[2], .55), (0.86, .46, .28, n[6], .32),
             (0.10, .60, .34, n[4], .34)]
    for fx, fy, fr, rgb, strength in blobs:
        bx, by, br = fx * W, fy * H, fr * W
        for y in range(H):
            dy = y + .5 - by
            if abs(dy) > br:
                continue
            for x in range(W):
                dx = x + .5 - bx
                d = math.hypot(dx, dy) / br
                if d >= 1:
                    continue
                a = (1 - d) ** 2 * strength
                if a > .004:
                    c.blend(x, y, rgb, a)

    # 暗色遮罩：上淡下浓，把星云压回模板那种"近黑里透出蓝"的调子
    for y in range(H):
        t = y / (H - 1)
        mask = 0.42 + 0.50 * (t ** 1.4)
        for x in range(W):
            c.blend(x, y, BG, mask)

    # 星尘：确定性分布，不用随机数
    for i in range(150):
        a = i * 2.399963
        r = math.sqrt((i + .5) / 150)
        x = W * (.5 + .48 * r * math.cos(a))
        y = H * (.5 + .46 * r * math.sin(a))
        size = 0.9 + (i % 5) * 0.35
        op = .18 + (i % 7) * .07
        draw_dot(c, x, y, size, (200, 218, 255), op)

    # 品牌标：实心四角星 + 中心挖空（与模板同形，放大 7 倍）
    star = [(16, 3), (19.6, 12.4), (29, 16), (19.6, 19.6),
            (16, 29), (12.4, 19.6), (3, 16), (12.4, 12.4)]
    s = 7.0
    scx, scy = W / 2, H / 2 - 20
    ox, oy = scx - 16 * s, scy - 16 * s
    draw_glow(c, scx, scy, 150, BRAND, .30)
    fill_poly_aa(c, [(ox + x * s, oy + y * s) for x, y in star], BRAND, 1.0)
    draw_dot(c, scx, scy, 3.2 * s, BG, 1.0)
    draw_ring(c, scx, scy, 96, 1.2, BRAND, .30)
    draw_ring(c, scx, scy, 132, 1.0, BRAND, .16)

    label = "WKX2 MBTI"
    tw = text_width(label, 20)
    draw_text(c, label, (W - tw) / 2, H / 2 + 140, 20, (249, 250, 251), .9, w=2.0)
    c.save(path)


def check() -> int:
    """资产自检：XML 合法、零外链、零绝对路径、颜色与 token 一致、数量齐全。"""
    import xml.etree.ElementTree as ET

    fails: list[str] = []
    svgs = sorted(SVG_DIR.rglob("*.svg"))
    expect = 16 + 3 + len(FUNC_ORDER)
    print("SVG 文件 %d 个（应为 %d）" % (len(svgs), expect))
    if len(svgs) != expect:
        fails.append("数量不符")

    for p in svgs:
        src = io.open(p, encoding="utf-8").read()
        try:
            ET.fromstring(src)
        except ET.ParseError as e:
            fails.append("%s XML 非法：%s" % (p.name, e))
        if re.search(r"https?://(?!www\.w3\.org)", src):
            fails.append("%s 含外链" % p.name)
        if re.search(r'(?:href|src|xlink:href)\s*=\s*["\']/', src):
            fails.append("%s 含绝对路径" % p.name)
        if "<image" in src or "<foreignObject" in src:
            fails.append("%s 含位图或外部对象" % p.name)

    # 类型图形必须用 currentColor，交由页面 CSS 控色
    for _, codes in TYPE_ORDER:
        for code in codes:
            src = io.open(TYPE_DIR / f"{code}.svg", encoding="utf-8").read()
            if "currentColor" not in src:
                fails.append("%s.svg 未使用 currentColor" % code)
            if re.search(r"#[0-9a-fA-F]{3,8}", src):
                fails.append("%s.svg 出现硬编码颜色" % code)

    # 八维功能图形同样只吃 currentColor，不允许硬编码颜色
    for fid in FUNC_ORDER:
        src = io.open(FUNC_DIR / f"{fid}.svg", encoding="utf-8").read()
        if "currentColor" not in src:
            fails.append("func/%s.svg 未使用 currentColor" % fid)
        if re.search(r"#[0-9a-fA-F]{3,8}", src):
            fails.append("func/%s.svg 出现硬编码颜色" % fid)

    # favicon / nebula 是独立文档，颜色必须与 token 同值
    fav = io.open(SVG_DIR / "favicon.svg", encoding="utf-8").read()
    for t in ("--ds-color-bg-page", "--ds-color-brand"):
        if TOKENS[t] not in fav:
            fails.append("favicon.svg 缺少 token 值 %s" % t)
    neb = io.open(SVG_DIR / "nebula.svg", encoding="utf-8").read()
    for i in range(1, 8):
        if TOKENS[f"--ds-nebula-{i}"] not in neb:
            fails.append("nebula.svg 缺少 --ds-nebula-%d" % i)

    total = sum(p.stat().st_size for p in svgs)
    print("SVG 合计 %d 字节（%.1f KB）" % (total, total / 1024))
    for p in sorted(PREVIEW_DIR.glob("*.png")):
        print("预览 %-24s %7d 字节" % (p.name, p.stat().st_size))

    if fails:
        print("失败 %d 项：" % len(fails))
        for f in fails:
            print("   ✗ %s" % f)
        return 1
    print("资产自检全部通过 ✅")
    return 0


def main() -> int:
    if "--check" in sys.argv:
        return check()
    svg_only = "--svg-only" in sys.argv
    paths = write_type_svgs() + write_function_svgs() + write_brand_and_favicon() + [write_nebula()]
    total = sum(p.stat().st_size for p in paths)
    print("SVG %d 个，合计 %d 字节（%.1f KB）" % (len(paths), total, total / 1024))
    for p in paths:
        print("   %-52s %6d" % (str(p.relative_to(ROOT)), p.stat().st_size))
    if not svg_only:
        PREVIEW_DIR.mkdir(parents=True, exist_ok=True)
        p1 = PREVIEW_DIR / "type-glyphs.png"
        make_glyph_sheet(p1)
        print("预览 %s  %d 字节" % (p1.relative_to(ROOT), p1.stat().st_size))
        p2 = PREVIEW_DIR / "hero-nebula.png"
        make_hero_preview(p2)
        print("预览 %s  %d 字节" % (p2.relative_to(ROOT), p2.stat().st_size))
    return 0


if __name__ == "__main__":
    sys.exit(main())
