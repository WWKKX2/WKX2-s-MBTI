# 生成 Windows exe / 窗口图标：build/assets/ico/app.ico
#
# 图形沿用 brand-mark.svg 的四角星（viewBox 32：星芒 3→29，中心挖 r=3.2 的孔），
# 但 exe 图标不能吃 currentColor / var()，所以这里把色值写死成设计 token 的值：
#   brand #6799FE / brand-light #8FB4FF / 页面底 #0A0A0A
# 4 倍超采样后按 16…256 各尺寸落 ico（PIL 自带缩放质量对 16px 够用）。
import math
import os

from PIL import Image, ImageDraw, ImageFilter

ROOT = os.path.dirname(os.path.abspath(__file__))
OUT_DIR = os.path.join(ROOT, "assets", "ico")
OUT = os.path.join(OUT_DIR, "app.ico")

S = 1024          # 4× of 256
STAR = [(16, 3), (19.6, 12.4), (29, 16), (19.6, 19.6),
        (16, 29), (12.4, 19.6), (3, 16), (12.4, 12.4)]
BRAND = (103, 153, 254)
BRAND_LIGHT = (143, 180, 255)
BG_TOP = (22, 31, 56)
BG_BOT = (10, 12, 22)
SIZES = [16, 20, 24, 32, 40, 48, 64, 96, 128, 256]


def lerp(a, b, t):
    return tuple(round(a[i] + (b[i] - a[i]) * t) for i in range(3))


def main():
    os.makedirs(OUT_DIR, exist_ok=True)

    # 圆角方底 + 竖向渐变
    base = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(base)
    for y in range(S):
        d.line([(0, y), (S, y)], fill=lerp(BG_TOP, BG_BOT, y / (S - 1)) + (255,))

    mask = Image.new("L", (S, S), 0)
    ImageDraw.Draw(mask).rounded_rectangle([0, 0, S - 1, S - 1], radius=int(S * 0.225), fill=255)
    base.putalpha(mask)

    # 星：单独一层，先做外发光再贴到不透明层上
    star_pts = [(x / 32 * S, y / 32 * S) for x, y in STAR]
    glow = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    ImageDraw.Draw(glow).polygon(star_pts, fill=BRAND + (255,))
    glow = glow.filter(ImageFilter.GaussianBlur(S * 0.045))

    body = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    bd = ImageDraw.Draw(body)
    bd.polygon(star_pts, fill=BRAND + (255,))
    # 星的上半截打亮，做出一点体积
    hi = [(x / 32 * S, y / 32 * S) for x, y in [(16, 3), (19.6, 12.4), (16, 16), (12.4, 12.4)]]
    bd.polygon(hi, fill=BRAND_LIGHT + (200,))
    # 中心孔：挖回底色，保持 brand-mark 的"空心"特征
    r = 2.7 / 32 * S
    bd.ellipse([S / 2 - r, S / 2 - r, S / 2 + r, S / 2 + r], fill=(0, 0, 0, 0))

    out = Image.alpha_composite(base, glow)
    out = Image.alpha_composite(out, body)

    # 中心孔填底色（透明孔在深色任务栏上会糊成一片），边缘用一圈暗 brand 柔化
    hole = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    hd = ImageDraw.Draw(hole)
    hd.ellipse([S / 2 - r, S / 2 - r, S / 2 + r, S / 2 + r], fill=lerp(BG_TOP, BG_BOT, 0.5) + (255,))
    ring = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    ImageDraw.Draw(ring).ellipse(
        [S / 2 - r * 1.06, S / 2 - r * 1.06, S / 2 + r * 1.06, S / 2 + r * 1.06],
        outline=(74, 114, 200, 90),
        width=max(2, int(S * 0.006)),
    )
    hole = Image.alpha_composite(hole, ring.filter(ImageFilter.GaussianBlur(S * 0.004)))
    out = Image.alpha_composite(out, hole)

    out.save(OUT, format="ICO", sizes=[(s, s) for s in SIZES])

    # 顺手留 PNG 给 go-winres（它只吃 png 且必须 ≤256×256）与文档预览
    out.resize((512, 512), Image.LANCZOS).save(
        os.path.join(OUT_DIR, "app-512.png"), format="PNG", optimize=True
    )
    out.resize((256, 256), Image.LANCZOS).save(
        os.path.join(OUT_DIR, "app-256.png"), format="PNG", optimize=True
    )
    print("ico  %s  %d B  (%s)" % (OUT, os.path.getsize(OUT), ",".join(map(str, SIZES))))


if __name__ == "__main__":
    main()
