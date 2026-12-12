# -*- coding: utf-8 -*-
"""把生成好的星空原图压成站点用的两张 WebP（构建期一次性脚本，不进 dist）。

用法：python build/make_starfield.py
输入：build/assets/preview/starfield-source.png（AI 生成的原图，preview 不进 dist）
输出：build/assets/img/starfield-2048.webp / starfield-1024.webp
"""
import io
import sys
from pathlib import Path

from PIL import Image, ImageEnhance

ROOT = Path(__file__).resolve().parent.parent
IMG = ROOT / "build" / "assets" / "img"
RAW = ROOT / "build" / "assets" / "preview" / "starfield-source.png"


def grade(im: Image.Image) -> Image.Image:
    """轻微压暗 + 提饱和，让底图不抢正文对比度，同时保住蓝色调。"""
    im = ImageEnhance.Brightness(im).enhance(0.88)
    im = ImageEnhance.Color(im).enhance(1.12)
    im = ImageEnhance.Contrast(im).enhance(1.05)
    return im


def main() -> int:
    if not RAW.exists():
        print("缺少原图：", RAW)
        return 1
    src = Image.open(io.BytesIO(RAW.read_bytes())).convert("RGB")
    print("原图", src.size, RAW.stat().st_size, "B")
    src = grade(src)
    total = 0
    for w in (2048, 1024):
        h = round(src.height * w / src.width)
        out = IMG / ("starfield-%d.webp" % w)
        im = src.resize((w, h), Image.LANCZOS)
        im.save(out, "WEBP", quality=82, method=6)
        n = out.stat().st_size
        total += n
        print("%-22s %sx%s  %7.1f KB" % (out.name, w, h, n / 1024))
    print("合计 %.1f KB" % (total / 1024))
    return 0


if __name__ == "__main__":
    sys.exit(main())