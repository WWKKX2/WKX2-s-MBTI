# -*- coding: utf-8 -*-
"""字体子集化（构建期一次性脚本，不进 dist；需要 fonttools + brotli）。

用法：python build/subset_fonts.py
输入：build/assets/preview/fonts-full/*.woff2（原始 latin + latin-ext 子集，fetch_fonts.py 产物）
输出：build/assets/fonts/*.woff2（覆盖为只含站点实际用到的拉丁字符的子集）

为什么能这么小：四个字族的 woff2 原始子集覆盖整套 latin（约 220 字形）与 latin-ext（约 150 字形），
而本站全部页面 / 脚本 / 题库 / 文案实际用到的非 CJK 字符只有约 130 个。按实测字符集裁剪后
8 个文件从 235 KB 降到约 96 KB；中文始终走系统字体栈，不受影响。
以后内容出现新字符时：重新跑 fetch_fonts.py → 把 fonts/*.woff2 复制回 preview/fonts-full/ → 再跑本脚本；
或者直接重新跑本脚本（未收录字符会由浏览器自动回退到系统字体，不会出现方框）。
"""
from __future__ import annotations

import io
import shutil
import sys
from pathlib import Path

from fontTools.ttLib import TTFont
from fontTools.subset import Subsetter, Options

ROOT = Path(__file__).resolve().parent.parent
FONTS = ROOT / "build" / "assets" / "fonts"
FULL = ROOT / "build" / "assets" / "preview" / "fonts-full"


def used_codepoints() -> set[int]:
    chars: set[str] = set()
    globs = [
        "dist/**/*.html", "dist/assets/js/*.js", "dist/assets/css/*.css",
        "build/*.py", "build/assets/js/*.js",
        "content/**/*.json", "quiz/**/*.json",
    ]
    for pat in globs:
        for p in ROOT.glob(pat):
            if p.is_file():
                chars |= set(p.read_text(encoding="utf-8", errors="ignore"))
    chars |= {chr(c) for c in range(0x20, 0x7F)}
    return {ord(c) for c in chars if ord(c) <= 0x2FFF}


def main() -> int:
    src_dir = FULL if FULL.exists() else FONTS
    if not FULL.exists():
        FULL.mkdir(parents=True, exist_ok=True)
        for f in FONTS.glob("*.woff2"):
            shutil.copy2(f, FULL / f.name)
        src_dir = FULL
    used = used_codepoints()
    total_before = total_after = 0
    for f in sorted(src_dir.glob("*.woff2")):
        font = TTFont(io.BytesIO(f.read_bytes()))
        cmap = set(font.getBestCmap().keys())
        keep = sorted(used & cmap)
        opts = Options()
        opts.flavor = "woff2"
        opts.layout_features = ["*"]
        opts.name_IDs = ["*"]
        opts.notdef_outline = True
        opts.recalc_bounds = False
        opts.recalc_timestamp = False
        sub = Subsetter(options=opts)
        sub.populate(unicodes=keep)
        sub.subset(font)
        out = FONTS / f.name
        font.save(out)
        before, after = f.stat().st_size, out.stat().st_size
        total_before += before
        total_after += after
        print("%-32s %7d -> %6d  (%d 码位)" % (f.name, before, after, len(keep)))
    print("合计 %d -> %d 字节（%.1f%%）" % (total_before, total_after, total_after * 100 / max(1, total_before)))
    return 0


if __name__ == "__main__":
    sys.exit(main())