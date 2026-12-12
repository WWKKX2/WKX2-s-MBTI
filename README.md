# WKX2's MBTI · 十六型人格图谱

**把公开可读的 16 型人格资料，重做成一套能离线阅读、能答题、能量分、能导出报告的静态站点，并封成 9 MB 的 Windows 单文件 exe。**

![License](https://img.shields.io/badge/license-MIT-blue.svg)
![Python](https://img.shields.io/badge/python-3.10%2B-3776AB.svg)
![Go](https://img.shields.io/badge/go-1.22%2B-00ADD8.svg)
![Runtime requests](https://img.shields.io/badge/运行时外部请求-0-success.svg)
![Pages](https://img.shields.io/badge/GitHub%20Pages-ready-2d5f9e.svg)

![WKX2's MBTI](docs/assets/hero.png)

> 在线版：开启 Pages 后访问 `https://wkkx2.github.io/WKX2-s-MBTI/`（仓库 Settings → Pages → Source 选 **GitHub Actions**）
> exe 版：[Releases](https://github.com/WWKKX2/WKX2-s-MBTI/releases/latest) 下载 `MBTI-16.exe`，双击即用

---

## 目录

- [这是什么](#这是什么)
- [能做什么](#能做什么)
- [快速开始](#快速开始)
- [从源码构建](#从源码构建)
- [仓库结构](#仓库结构)
- [技术栈](#技术栈)
- [内容来源与许可边界](#内容来源与许可边界)
- [已知限制](#已知限制)

---

## 这是什么

一个**纯静态**的 MBTI 图鉴站：共 21 个 HTML 页面（首页 1 / 类型总览 1 / 类型详情 16 / 测试 1 / 方法论 1 / 404 1），
不依赖后端、不请求 CDN、不写 Cookie，双击 `dist/index.html` 就能读完全部正文——把 JS 全禁掉也一样完整。

同一份 `dist/` 被 Go 的 `//go:embed` 打进 `MBTI-16.exe`，用 WebView2 起一个独立窗口，
断网、中文路径、含空格目录、端口被占这四种情况下都能正常启动。

## 能做什么

| 能力 | 实现 |
|---|---|
| 16 型图鉴 | 每型 8 个板块（人格 / 优缺点 / 职场 / 恋爱 / 朋友 / 亲子 / 同事 / 总结），共 1264 个正文块、41 万字符 |
| 在线测试 | OEJTS 32 组双极题，一题一屏，本机 JS 计分，不出网 |
| 结果导出 | 单文件 HTML 报告 + 1080×1350 PNG 分享卡片，全部在浏览器 Blob 里生成 |
| 测试历史 | `localStorage` 保留最近 20 条快照（回看用当时的分数，不随改版走样），可单删 / 清空 |
| 断网可用 | 字体、GSAP、图形、底图全部本地化，运行时外部请求 **0** 条 |
| 无 JS 可读 | 正文为服务端预渲染 HTML，脚本只负责动效与交互 |
| 单文件 exe | Go 静态二进制 + WebView2，9.09 MB，冷启动 158 ms，关窗即退，单实例锁 |

设计语言照用户提供的暗色模板重建：179 个 `--ds-*` 设计变量、8 个本地 woff2 字体、
19 个自制几何 SVG（全部 `currentColor`，不引用任何第三方插画），动效走 GSAP 3.13 本地 vendor + 三路降级。

![16 型几何图形](docs/assets/type-glyphs.png)

## 快速开始

**只想看内容**：直接用浏览器打开 `dist/index.html`。

**想跑本地服务**（字体与脚本行为与线上一致）：

```bash
start.cmd                      # Windows：起 127.0.0.1:8642 并打开浏览器
# 或手动
python -m http.server 8642 --directory dist
```

**想要一个能双击的 exe**：从 [Releases](https://github.com/WWKKX2/WKX2-s-MBTI/releases/latest) 下载 `MBTI-16.exe`。
它是绿色版——不装依赖、不写注册表、不建服务，只会在 `%LOCALAPPDATA%\WKX2MBTI\WebView2` 放一份浏览器缓存。

## 从源码构建

只重建站点（毫秒级，纯标准库，无需 `pip install`）：

```bash
python build/build.py          # content/*.json + quiz/oejts_items.json → dist/，跑完自动 6 项自检
python build/check_css.py      # 设计 token 自检：变量闭包 / 对比度 / 字号阶梯
```

连 exe 一起重建（Windows，需 Python 3.10+ 与 Go 1.22+）：

```bat
build.bat
```

`build.bat` 五步：建站 → `robocopy dist pack\dist /MIR` → `go-winres make`（可选，仅重做图标时）→
`go build -H=windowsgui -s -w` → 打印产物体积。Go 用便携版或 PATH 里的都行，
`D:\Dev\Go` 这类作者本机路径只作为优先探测项，找不到会自动回落到 `PATH`。

## 仓库结构

```
WKX2-s-MBTI/
├─ build/                    构建期代码与站点源资产
│  ├─ build.py               973 行：JSON + 模板 → 21 页 HTML，含死链/无JS自检
│  ├─ check_css.py           设计 token 自检
│  ├─ make_assets.py         16 型几何 SVG + 品牌标 + favicon
│  ├─ make_ico.py            exe 图标（多尺寸 ico）
│  ├─ make_starfield.py      星空底图调色压缩（PNG → 两档 WebP）
│  └─ assets/                css / js(+gsap vendor) / fonts / svg / img
├─ content/                  结构化内容
│  ├─ types.json             16 型总表：代号 / 别名 / 角色色 / 四维倾向
│  ├─ types/*.json           每型 8 板块正文（16 份）
│  ├─ zh_overrides.json      中文标题 / 引言 / 要点覆盖
│  └─ extract.py             从抓取存档抽取 → 上述 JSON（需自备存档，见下）
├─ quiz/                     题库与计分
│  ├─ oejts_items.json       32 题中英对照 + 维度归属 + 计分系数
│  ├─ mini_ipip_items.json   20 题 Mini-IPIP（大五交叉校验）
│  ├─ 问卷-中文版.md          可直接照做的版本
│  └─ score.py               计分脚本，无第三方依赖
├─ pack/                     Go 外壳
│  ├─ main.go                WebView2 窗口 + 内置 HTTP 服务 + 单实例锁
│  ├─ winres/                图标、版本号、manifest
│  └─ dist/                  构建时从 ../dist 镜像（.gitignore）
├─ dist/                     构建产物：21 页 + 资源，2.09 MB（跟随仓库，Pages 直接发布它）
├─ docs/                     文档
│  ├─ project.md             项目文档：决策表 / 实测数据 / 风险登记（最值得读）
│  ├─ design-system.md       179 个设计 token
│  ├─ wireframe.md           桌面与移动线框
│  ├─ design-audit.md        模板解剖
│  ├─ visual-assets.md       视觉资产清单
│  ├─ brief.md               开工提示词（需求原点）
│  └─ reference/template.html 视觉基准模板
├─ build.bat                 一键重建（建站 → 内嵌 → 编译 exe）
├─ start.cmd                 本地预览
└─ .github/workflows/        CI 构建校验 + Pages 发布
```

## 技术栈

| 层 | 选型 | 说明 |
|---|---|---|
| 站点生成 | Python 3 标准库 | 零第三方依赖，幂等重建，自检不过就报错 |
| 前端 | 原生 HTML / CSS / JS | 多页静态生成，不用 SPA 路由，`file://`、本地服务、exe 三种宿主行为一致 |
| 动效 | GSAP 3.13 + ScrollTrigger（本地 vendor） | 用户的 `prefers-reduced-motion` 与不支持时整体降级 |
| 外壳 | Go 1.22+、`jchv/go-webview2` | 静态二进制 + `//go:embed`，无需 C 编译器 |
| CI/CD | GitHub Actions | push 校验 dist 与源码同步；dist 变更自动发布 Pages |

## 内容来源与许可边界

- **代码 / 样式 / 自制 SVG**：MIT，见 [LICENSE](LICENSE)。
- **16 型正文与中文引言**：抽取自 16Personalities 公开页面，版权归 NERIS Analytics Limited，
  **不在 MIT 范围内**，仅作个人非商业的学习整理；未使用其 logo、插画与动画。
- **OEJTS 1.2 题项**：CC BY-NC-SA 4.0，**不得商用**，衍生作品沿用同许可。
- **Mini-IPIP / IPIP**：公有领域。
- 字体 OFL 1.1、GSAP 标准许可、Go 与 WebView2 的许可：明细见 [NOTICE.md](NOTICE.md)。

> 抓取存档 `16personalities_pages/`（25 MB / 334 文件）**不随仓库分发**。
> 想从零重建 `content/` 的话，按 `content/extract.py` 里的路径约定自行准备该目录。

**本项目是个人项目，与 Myers & Briggs Foundation、The Myers-Briggs Company、NERIS Analytics Limited 均无隶属关系。**
测试结果仅供自我观察，不构成心理学评估或医学诊断。

## 已知限制

- 单主题（只做暗色），不做浅色切换。
- 中文只覆盖标题、引言与要点，正文保留英文原文——这是存档里中文内容的实际覆盖度决定的。
- 测试为 OEJTS 自报式量表，原作者声明不作可靠性保证；结果页已注明。
- `file://` 下 Chrome 系浏览器可能限制部分字体加载，建议用 `start.cmd` 或 exe。
- Lighthouse 尚未在 CI 中跑（离线 `file://` 场景不可测，需起本地 HTTP 服务）。
- 三档断点（375 / 768 / 1440）只做过 360 px 容器溢出检查，未逐页复核。

---

<sub>English: A fully offline, single-file-distributable MBTI type atlas (21 static pages) with a built-in 32-item OEJTS quiz, report export, and a Go + WebView2 Windows shell. No backend, no CDN, zero runtime network requests. Content © 16Personalities; OEJTS items under CC BY-NC-SA 4.0 — non-commercial use only. Code MIT.</sub>
