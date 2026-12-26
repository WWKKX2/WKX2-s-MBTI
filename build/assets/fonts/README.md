# 本地字体包

模板 `MBTI人格网站模板.html` 唯一的外部依赖是字体 CSS，本目录把 4 个字族全部本地化，站点由此变为**零外链**。

## 来源

- CSS 来源：`https://miaoda.feishu.cn/fonts/css2`（模板 `<link>` 指向的同一地址）
- 字体文件：由该 CSS 内的 `url()` 逐一取回，未做任何改绘
- 取回日期：2026-12-12
- 许可：4 族均为 **SIL Open Font License 1.1**，原文见同目录 `LICENSE-OFL-*.txt`

| 字族 | 用途（模板中的角色） | 版权行 |
|---|---|---|
| DM Sans | 正文 `--ds-font-body` | Copyright 2014 The DM Sans Project Authors |
| Montserrat | 备选标题字（`--ds-font-display` 的 fallback） | Copyright 2024 The Montserrat.Git Project Authors |
| Host Grotesk | 主标题 `--ds-font-display` | Copyright 2023 The Host Grotesk Project Authors |
| Fragment Mono | 等宽 `--ds-font-mono` | Copyright 2022 The Fragment-Mono Project Authors |

## 为什么只有 8 个文件，却声明了 20 条 `@font-face`

实测发现：该 CSS 对同一字族的 400 / 500 / 600 / 700 返回**完全相同的文件**（SHA-256 一致），即这些是**可变字体**，一个文件覆盖全字重。因此按"字族 × 子集"去重落盘，但在 `fonts.css` 里仍按模板原来的 4 个字重分别声明、共用同一 `src`，以保证 `font-weight:500/600` 能命中正确文件、浏览器不做合成加粗。

## 子集策略

只取 `latin` 与 `latin-ext`：

- `latin-ext` 是必需的——正文有 `ł`（"Marie Skłodowska-Curie"）等字符；
- 中文**不下载**：模板字体栈本来就以 `Noto Sans SC / PingFang SC / Microsoft YaHei` 兜底，本项目中文策略也定为系统栈（详见 `design-audit.md` §3.1）。

## 二次子集化（2026-12-26）

在 `latin` / `latin-ext` 两份原始文件基础上，`build/subset_fonts.py` 用 fonttools 按站点实际用字再做一次子集化（未裁剪的原始 8 个文件留档在 `build/assets/preview/fonts-full/`，不进 dist）。当前入库的 8 个 woff2 合计 **96,180 B**（原 235,264 B，约 −59%）：dm-sans-latin 26,448 / dm-sans-latin-ext 1,400 / fragment-mono-latin 19,896 / fragment-mono-latin-ext 2,816 / host-grotesk-latin 13,460 / host-grotesk-latin-ext 1,580 / montserrat-latin 26,480 / montserrat-latin-ext 4,100。缺字由 `fonts.css` 的 `unicode-range` 与系统字体栈自然兜底；行内中文仍走系统字体。

## 文件清单（原始字体，未子集化）
|---|---|
| `dm-sans-latin.woff2` | 36,932 |
| `dm-sans-latin-ext.woff2` | 18,228 |
| `host-grotesk-latin.woff2` | 20,296 |
| `host-grotesk-latin-ext.woff2` | 11,828 |
| `fragment-mono-latin.woff2` | 25,224 |
| `fragment-mono-latin-ext.woff2` | 14,112 |
| `montserrat-latin.woff2` | 37,956 |
| `montserrat-latin-ext.woff2` | 70,688 |
| **合计** | **235,264 B（0.22 MB）** |

## 约束达成

- `fonts.css` 内全部为相对路径 `url('xxx.woff2')`，**无前导 `/`、无 http(s)、无 `@import`**；
- 每条 `@font-face` 均带 `font-display:swap` 与 `unicode-range`，中文请求不会命中这些文件；
- 页面以并列 `<link>` 引入，不用 `@import`（避免串行阻塞）。

## 重建方法

```bash
python build/assets/fonts/fetch_fonts.py   # 重新下载原始 8 个 woff2
python build/subset_fonts.py               # 按站点实际用字重新子集化（需 fonttools + brotli）
```

`fetch_fonts.py` 需要联网，按 SHA-256 去重，重复执行幂等；`fonts-manifest.json` 记录原始文件的 sha256 前 16 位与实际字节数。`subset_fonts.py` 首次运行会自动把当前 woff2 备份到 `preview/fonts-full/`，之后收集 `dist/**/*.html`、JS、CSS、`build/*.py`、`content/**/*.json`、`quiz/**/*.json` 等出现过的全部码位并重写 `fonts/*.woff2`。

## 视觉影响

零。字族、字重、子集与模板原样一致，只是请求目标从 CDN 换成本地文件。
