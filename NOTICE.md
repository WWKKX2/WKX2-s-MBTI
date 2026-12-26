# 第三方内容与许可边界

本仓库自行编写的代码、样式、自制 SVG 与构建脚本以 [MIT](LICENSE) 授权。
**下面列出的第三方内容不属于 MIT 范围**，各自遵循其原始许可。

---

## 1. 16 型人格正文 —— © 16Personalities（NERIS Analytics Limited）

`content/types/*.json`、`content/zh_overrides.json` 以及由它们渲染出的 `dist/type/*.html`、
`dist/index.html` 等页面中的**人格描述正文与中文引言**，抽取自 16Personalities 公开页面：

- 英文正文：890,489 字符（214 个页面存档的正文）
- 简体中文引言：39,280 字符（23 个页面存档）

这些文本版权归 NERIS Analytics Limited 所有，本项目**不主张任何权利**，也未获得商业授权。
收录目的仅为个人非商业的学习与研究（把公开可读的页面整理成可离线阅读、可检索的图鉴）。

本项目刻意避免复制对方的受版权保护视觉资产：**没有**使用其 logo、插画、动画与图标，
16 型图形均由 `build/make_assets.py` 自制的几何 SVG（`currentColor`）生成。

> 若权利人认为此处引用不当，请开 Issue，我会在最短时间内移除相关文本。
> 若要商用，请务必先用自有内容替换 `content/`。

**抓取存档 `16personalities_pages/`（25 MB / 334 文件）不随本仓库分发**，见 `.gitignore`。
如需从头重建内容，请自行按 `content/extract.py` 的路径约定准备该目录。

## 2. 测试题 —— OEJTS 1.2（CC BY-NC-SA 4.0）

`quiz/oejts_items.json`、`quiz/问卷-中文版.md` 中的 32 组双极题项来自
**Open Extended Jungian Type Scales 1.2**，作者 Eric J. Van Bramer，
以 **CC BY-NC-SA 4.0** 发布：

- 必须署名（已在 `quiz/README.md` 与站点 `method.html` 中标注）
- **不得商用**
- 衍生作品（含本项目的计分实现与中文译文）沿用同一许可

原作者明确声明不提供任何可靠性或准确性保证；本站的测试结果不构成任何心理或医学诊断。

## 3. IPIP-50 / Mini-IPIP（IPIP）—— 公有领域

`quiz/ipip50_items.json` 的 50 个陈述题项是 Goldberg (1992) 的 50 项 Big-Five Factor Markers，
来自 IPIP（International Personality Item Pool）官网（`ipip.ori.org`），**公有领域**，可自由复制、
修改、翻译与商用。中文采用 IPIP 官网的 Sih-Ci Jhu 繁体译本（仅做一一对应的繁转简，措辞未改）。
本站用它构成「完整版 82 题」的 50 道陈述题，四维映射（E/O/A/C → E/I、S/N、T/F、J/P）与
「OEJTS 标准分 + IPIP 标准分等权平均」的合成公式由本站定义，依据 McCrae & Costa (1989) 的经典对应关系，
未经独立信效度验证；IPIP 第五因子情绪稳定性仅作附加参考，不参与四字母。

`quiz/mini_ipip_items.json` 的 20 个题项同属 IPIP、**公有领域**（未接入网站，保留备查）。

## 4. 运行时 JavaScript

`build/assets/js/` 下的 `site.js`、`quiz.js`、`jungian-quiz.js`、`jungian-bank.js` 均为本项目原创实现（原生 rAF / IntersectionObserver / Canvas），随代码一同按 MIT 发布；站点不再包含任何第三方 JavaScript 库或 vendor 目录。

## 5. 字体 —— SIL Open Font License 1.1

`build/assets/fonts/` 下 8 个 woff2 与对应的 `LICENSE-OFL-*.txt`（原始未裁剪字体留档在 `build/assets/preview/fonts-full/`，不进 dist）：

| 字族 | 用途 |
|---|---|
| DM Sans | 正文 |
| Host Grotesk | 标题 |
| Fragment Mono | 代码 / 数字 |
| Montserrat | 强调 |

字体在构建期从公开 CDN 下载后本地化，并用 `build/subset_fonts.py` 按站点实际用字做子集化（8 个文件 235,264 → 96,180 字节），**运行时零外部请求**；OFL 允许随软件再分发。

## 6. 运行时与依赖

| 组件 | 许可 |
|---|---|
| Go 标准库（静态链接进 exe） | BSD-3-Clause |
| `github.com/jchv/go-webview2` | MIT |
| `golang.org/x/sys` | BSD-3-Clause |
| 图标 / 版本资源生成 `go-winres`（仅构建期） | MIT |
| Microsoft Edge WebView2 Runtime（用户机器自带） | Microsoft 许可 |

## 7. 非官方声明

本项目与 Myers & Briggs Foundation、The Myers-Briggs Company、NERIS Analytics Limited
均无任何隶属或授权关系。MBTI® 与 16Personalities® 是其各自权利人的商标。
