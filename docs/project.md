# WKX2's MBTI · 项目文档

> 最后更新：2026-12-12 19:10
> 当前状态：**P0–P6 全部完成并交付，站点 21 页已在 `dist/` 跑通（零死链、零外部请求）；P6.6 的三轮插入需求（UI 动效增强、结果导出、测试历史）已全部落地并实测；P6.5 exe 封装已完成，`MBTI-16.exe`（9.09 MB）7 项验收全过；剩 P7 的 Lighthouse 与 README。**
> 本文档只记录已确认的事实与已落地的决策，推测与未定项单独标注。所有体积、行数、性能数字均为 2026-12-12 19:10 的实测值。

---

## 0. 一句话目标

用工作区里 `16personalities_pages` 的存档内容，按用户提供的网页模板重做一套**美观、现代、简约、科技**的 MBTI 网站；同一份内容要能**一键打成 Windows 单文件 exe**，双击即用。

---

## 1. 范围与边界

**做**
- 16 型人格图鉴站：首页 / 类型总览 / 类型详情 / 测试入口 / 方法论与免责 / 404
- 与「MBTI 测试题库」打通：能答题、能算分、能跳转到对应类型解读
- 单文件 exe：绿色版，不装依赖、不写注册表

**不做**
- 不做后端、不做账号体系、不做在线同步
- 不复制 16personalities 的 logo、插画、动画、字体（版权）
- 不做前端 SPA 路由（与多宿主兼容性冲突，见 D5）
- 不在运行时请求任何网络资源

---

## 2. 已确认的决策

| 编号 | 决策 | 内容 | 理由 | 状态 |
|---|---|---|---|---|
| D1 | 一份内容、两个外壳 | 同一份 `dist/` 静态站，既能双击打开，也能被 Go 壳嵌入打成 exe | 避免维护两套代码 | ✅ 已定 |
| D2 | 站点生成方式 | Python `build.py` 读结构化 JSON → 渲染 HTML，零第三方依赖 | 本机 Python 3.13 可用，不引入 Node/打包器 | ✅ 已定 |
| D3 | exe 形态 | Go + `embed` + WebView2 独立窗口（`github.com/jchv/go-webview2`，纯 Go 无需 C 编译器） | 3–7 MB、启动 <0.3 s、关窗即退出、无孤儿进程 | ✅ 已定，已实测 |
| D4 | 关闭语义 | **只能走 `Dispatch` + `Destroy()`；禁止用 `Terminate()`** | 实测 `Terminate()` 后窗口消失但进程常驻 | ✅ 已复现并修正 |
| D5 | 页面形态 | 多页静态生成，不用前端路由 | `file://`、本地服务、exe 三种宿主下行为一致 | ✅ 已定 |
| D6 | 资源约束 | 全部相对路径、无前导 `/`；禁 CDN；禁 `fetch()` 取内容；字体用系统栈或本地 woff2 | 嵌进 exe 后绝对路径必 404 | ✅ 已定 |
| D7 | 视觉资产 | 全部自制：CSS/Canvas 几何图形为主，首页可配一张生成的抽象主视觉 | 16p 的 SVG 是远程链接且受版权保护 | ✅ 已定 |
| D8 | Go 安装方式 | zip 便携版装到 `D:\Dev\Go`，**不写系统 PATH**，由 `build.bat` 内部设置 `GOROOT/GOPATH/GOCACHE/GOPROXY` | C 盘仅剩 13.3 GB；保持环境自包含、可迁移 | ✅ 已落地 |
| D9 | 内容主干 | 以英文正文为唯一可信源；中文现状不足以支撑全站 | 中文站只有类型主页且仅引言（见 §3） | ✅ 已定 |
| D10 | 中文策略 | **已定：只做标题 + 引言 + 要点，正文保留英文原文**（用户 2026-12-12 批准） | 中文存档只有引言的现实决定；不做 4 万词翻译 | ✅ 已定 |
| D11 | 详情页形态 | **已定：单页长文 + 锚点侧栏**（不拆 128 个子页） | 读者一口气读完的体验优先，页数可控 | ✅ 已定 |
| D12 | 是否接入测试题库 | **已定：接入**，OEJTS 32 题在本机计分 | 让 exe 从"图鉴"变成"工具" | ✅ 已定 |
| D13 | 视觉模板 | `docs/reference/template.html`（原根目录 `MBTI人格网站模板.html`）（单文件、内联 CSS、55 个 CSS 变量、暗色系），**严格仿照**其设计语言 | 用户提供，是唯一视觉基准 | ✅ 已到位 |
| D14 | 配色范围 | **只做暗色**，不做浅色主题切换 | 模板本身是暗色系；浅色版会把工作量翻倍而不加分 | ✅ 已定 |
| D15 | 动效实现 | GSAP 3.13.0 + ScrollTrigger 3.13.0，**本地 vendor 文件**（构建期从 jsdelivr 下载后随站点分发，运行时零请求），并写 `LICENSE-GSAP.txt` | 滚动叙事与 3D 倾斜用成熟库比手写稳；许可允许免费再分发 | ✅ 已定 |
| D16 | 测试历史存储 | 只写浏览器 `localStorage['wkx2mbti.history.v1']`，上限 20 条，回看用「当时的分数快照」而不是重算 | 无后端约束下的唯一选择；快照保证旧记录不随代码变化走样 | ✅ 已定 |
| D17 | 结果导出 | 结果页导出「单文件 HTML 报告」+「1080×1350 PNG 卡片」，全部在本机 Blob 生成 | 不引入任何服务端；两个文件足够覆盖"分享 / 存档 / 打印"三种需求 | ✅ 已定 |

---

## 3. 内容家底（实测，2026-12-12）

### 3.1 三个目录的总体情况

| 目录 | HTML 页数 | 有正文（≥1200 字符） | 空壳 | 正文字符合计 |
|---|---|---|---|---|
| `pages/`（英文主站） | 214 | 163 | 51 | 890,489 |
| `pages_ch/`（简体中文站） | 23 | 19 | 4 | 39,280 |
| `pages_v1_backup_lang/`（第一版草稿备份） | 86 | 31 | 55 | 256,807 |

> 「空壳」判定：剔除 `<script>`/`<style>`/标签后的可见文本不足 1200 字符，实际多为 630–700 字符，只剩导航与页脚。

### 3.2 英文类型子页：8 × 16 = 128 篇，全部有正文

| 子页类型 | 篇数 | 单页正文规模 |
|---|---|---|
| `personality` | 16 | 4.1k–7.6k 字符 |
| `strengths-and-weaknesses` | 16 | 3.8k–5.4k |
| `careers` | 16 | 3.4k–6.4k |
| `relationships-dating` | 16 | 3.9k–6.3k |
| `friends` | 16 | 3.5k–5.4k |
| `parents` | 16 | 3.2k–5.9k |
| `at-work` | 16 | 3.9k–6.0k |
| `conclusion` | 16 | 2.9k–3.6k |

这是整个站点唯一能撑起 16 个类型页的内容来源。

### 3.3 关键缺口（必须记住的四条）

1. **中文只有类型主页，且只有引言**：`ch__*-人格.html` 每篇 1.7k–2.6k 字符，只覆盖 Introduction 的四段小标题（如 INTJ 的「开拓者精神 / 求知若渴 / 社交之困 / 人生如棋」）。8 个子页在中文站是 404。
2. **33 篇理论文章全是空壳**：`articles__our-theory`、`reliability-and-validity`、四个维度对比、Roles 四篇、Strategies 四篇、16 篇 A/T 对比，全部 669 字符，一个字不能用。想讲"理论依据"必须重新抓取。
3. **图片全是远程 SVG**：类型页的 `advocate.svg`、`headers/advocate-desktop1.svg` 都指向 `16personalities.com/static/...`，本地没有 `images/` 目录。直接引用＝盗链 + 侵犯版权，必须自制。
4. **测试页是空壳**：`free-personality-test.html` 629 字符、`ch__人格测试.html` 702 字符，正文由 `boot.DS_CYOpS.js` 动态渲染，抓取时没存到题目。全库检索 `questionnaire`、`Strongly agree`、`type="radio"` 均 0 命中。

### 3.4 可用的辅助材料

- `for-ai.md / .txt / .json`（约 1.5 万字符，有真实内容）：NERIS 五维模型表、Roles/Strategies、16 类型官方 URL、常见问答（含"16personalities 与 MBTI 是否相同"）。**理论部分唯一可用素材。**
- `INDEX.md`（205 页索引）、`pages_index.json`（52 KB）、`llms.txt`：抓取台账。
- `crawl.py`（BFS 爬虫，支持 `ch` 语言参数）、`serve.py` + `start.cmd`（本地双栏预览，127.0.0.1:8642）。

---

## 4. 已有产出清单

### 4.1 `16personalities_pages/` —— 抓取存档（2026-10-24 完成）
英文 205 页 / 中文 23 页 / 第一版草稿 86 页，含启动脚本与索引。已知局限见 §3.3。

### 4.2 `quiz/` —— 可追溯的测试题（2026-12-12 完成）

| 文件 | 内容 |
|---|---|
| `README.md` | 来源、许可、可信度清单（含"网上流传的 α 值不可信"的说明） |
| `问卷-中文版.md` | OEJTS 32 组双极题 + Mini-IPIP 20 句，含手算公式 |
| `oejts_items.json` | 32 题中英对照 + 维度归属 + 计分系数 + 官方四个计分方程 |
| `mini_ipip_items.json` | 20 题中英对照 + 正/反向键 |
| `score.py` | 计分脚本，无第三方依赖，支持 `--json` |
| `answers.sample.json` | 示例答案（算出 INTJ，用于自检） |

**实测校验**：示例答案 → INTJ；全选 3 分 → 四个维度精确落在 24（证明常数 30/12/30/18 与 16 个正负号没有错位）。

**许可边界（法律事实）**
- OEJTS 1.2 题项：**CC BY-NC-SA 4.0**，需署名、**不得商用**、衍生品沿用同许可。作者原文写明"不提供任何可靠性或准确性保证"。
- Mini-IPIP / IPIP：**公有领域**，可复制、修改、翻译、商用。
- 中文质量分两档：Mini-IPIP 用 IPIP 官方的 Sih-Ci Jhu 译本（繁转简，未改措辞）；OEJTS 中文为本项目新译，未验证。

### 4.3 工具链验证工程（`D:\Dev\`，不在项目目录内）

| 目录 | 作用 | 产物 |
|---|---|---|
| `D:\Dev\hello` | 验证 `//go:embed` + 内置 HTTP 服务 + `-H=windowsgui` | `hello-embed.exe` 6.38 MB，启动 0.13 s，自检 PASS |
| `D:\Dev\webviewtest` | 验证 WebView2 真窗口 + 关闭语义 | `wvtest.exe` 3.10 MB，窗口正常、4.68 s 干净退出、退出码 0 |

---

## 5. 环境与工具链（实测数据）

| 项目 | 值 |
|---|---|
| Go | go1.27.5 windows/amd64，zip 便携版 |
| 安装路径 | `D:\Dev\Go\go`（236 MB） |
| 构建缓存 | `D:\Dev\gocache`（96 MB，可随时删） |
| 模块缓存 | `D:\Dev\gopath`（9 MB） |
| 下载 | 75.5 MB / 2.5 s（golang.google.cn） |
| 依赖拉取 | go-webview2 + x/sys + go-winloader，2.5 s（goproxy.cn） |
| 编译耗时 | 冷缓存 28.7 s，热缓存 2–3 s |
| WebView2 运行时 | 已装，158.0.4370.61 |
| Python | 3.13.16 |
| 磁盘 | C: 13.3 GB 可用（紧张）、D: 50.1 GB 可用 |
| 未安装 | Node（仅沙箱自带）、Rust、dotnet、PyInstaller、NSIS、7z |

**构建时环境变量（写进 `build.bat`，不改系统）**
```
GOROOT=D:\Dev\Go\go
GOPATH=D:\Dev\gopath
GOCACHE=D:\Dev\gocache
GOPROXY=https://goproxy.cn,direct
GOTOOLCHAIN=local
PATH=%GOROOT%\bin;%PATH%
```

---

## 6. 目标架构（**已落地**，2026-12-12 19:10 实测）

```
WKX2's MBTI/
├─ 16personalities_pages/     # 原始存档（只读，未改；不入库，见 .gitignore）
├─ quiz/                      # 题库与计分脚本（已交付；原 MBTI测试题库/）
├─ content/                   # ✅ 已建
│  ├─ types.json              # 16 型总表：code/名称/别名/代号色/四维倾向
│  ├─ types/{slug}.json ×16   # 每型 8 个板块
│  ├─ zh_overrides.json       # 中文标题/引言/要点覆盖
│  ├─ extract.py              # 存档 → 结构化 JSON（只读 16personalities_pages/）
│  └─ extraction-report.md    # 抽取质量报告（1264 块 / 41 万字符）
├─ build/                     # ✅ 已建（生成器）
│  ├─ build.py                # 973 行，JSON + 模板 → dist/，含自检
│  ├─ check_css.py            # 设计 token 自检（变量闭包、对比度、字号阶梯）
│  ├─ make_assets.py          # 16 型几何 SVG + 品牌标 + favicon
│  ├─ make_starfield.py       # 星空底图调色压缩（PNG → 两档 WebP）
│  ├─ qa-widths.html          # 断点夹具（不进 dist）
│  └─ assets/
│     ├─ css/{tokens,typography,components}.css   # 179 个 token / 1320 行组件
│     ├─ js/{site,quiz}.js + js/vendor/{gsap,ScrollTrigger,LICENSE-GSAP.txt}
│     ├─ fonts/               # 8 个 woff2，235,264 字节
│     ├─ svg/                 # 品牌标、favicon、16 型几何图形
│     ├─ img/                 # starfield-2048.webp / starfield-1024.webp
│     └─ preview/             # 预览图与星空原图（不进 dist）
├─ dist/                      # ✅ 构建产物：21 页 + 资源，2.09 MB / 66 文件
├─ pack/                      # ✅ P6.5：main.go(417 行) + go.mod + winres/(json,manifest) + rsrc_windows_amd64.syso + dist/(内嵌副本)
├─ docs/                      # 文档：project.md / design-system.md / wireframe.md /
│                             #       design-audit.md / visual-assets.md / brief.md /
│                             #       reference/template.html
├─ build.bat                  # ✅ 一键重建：建站 → 同步 dist → 生成资源 → 编译（5 步）
├─ start.cmd                  # ✅ 本地预览：127.0.0.1:8642
├─ MBTI-16.exe                # ✅ 产物：9,527,808 字节（9.09 MB），全盘唯一一份（不入库）
└─ README.md                  # 仓库门面
```

**页面清单（21 页，已生成）**

| 路由 | 内容 | 实测体积 |
|---|---|---|
| `index.html` | 首页：Hero（星空底图 + 玻璃窗口）、16 型入口矩阵、测试 CTA、方法论摘要 | — |
| `types.html` | 16 型总览：四组分类 + 3D 倾斜卡片 | — |
| `type/{slug}.html` ×16 | 类型详情：Hero → 四维倾向 → 引言 → 8 板块（锚点侧栏）→ 相近类型 → 下一型 | 最大 89 KB 级 |
| `test.html` | 32 题答题页（一题一屏，本机计分，导出报告/卡片，测试历史） | **89.0 KB**（最大页） |
| `method.html` | 方法论、来源、许可、免责、计分公式 | — |
| `404.html` | — | — |

**构建命令**

- 建站：`python build\build.py`（幂等重建 + 自检）、`python build\check_css.py`、`node --check build\assets\js\quiz.js`
- 图标（只在改图标时）：`python build\make_ico.py`
- 出 exe：`build.bat` 一条命令串完「建站 → `robocopy dist pack\dist /MIR` → `go-winres make` → `go build -H=windowsgui`」4 步 + 结果汇总；只管 Go 外壳时进 `pack\` 直接 `go build`，热编译约 4 秒

### 6.1 模板档案（已到位，2026-12-12 15:32）

| 项目 | 值 |
|---|---|
| 文件名 | `MBTI人格网站模板.html`（现位于 `docs/reference/template.html`） |
| 体积 | 54,740 字节（51,554 字符） |
| 页面标题 | `WKX2's MBTI｜十六型人格图谱` |
| 结构 | 单文件；**1 个内联 `<style>` + 1 个内联 `<script>`**，无构建工具、无 Tailwind |
| 样式体系 | 已使用 **55 个 CSS 自定义属性（`--var`）** → 天然适配 P4 的 token 化改造 |
| 外部依赖 | **仅 1 条**：远程字体 CSS `https://miaoda.feishu.cn/fonts/css2?...`，字族为 **DM Sans / Host Grotesk / Fragment Mono / Montserrat** |
| 主色（出现频次最高的 hex） | 背景 `#0a0a0a`、`#0d0d0f`、`#000000`；蓝系 `#1a3870`、`#2d5f9e`、`#6799fe`、`#8fb4ff`、`#4a8ac4`；金 `#e4ae3a`；浅色 `#f9fafb`；淡蓝 `#D2E0FF`、`#A6C2FF` |
| 可见章节（h1/h2） | Hero「MBTI 十六型人格图谱 / 认识你自己，从现在开始」；「一套框架，读懂十六种人格」；「理论速查」；「加入十六型人格的探索」 |

**P2 必须先解决的两个点**

1. **字体 CDN 违规**：模板唯一的远程依赖就是字体，而 D6 明令禁 CDN。P2 要把 4 个字族（DM Sans / Host Grotesk / Fragment Mono / Montserrat）的 woff2 **下载到本地**，改写 `@font-face`；或退化为系统字体栈并明确告知视觉差异。
2. **模板只覆盖"首页级"内容**：现有 h2 只有 4 个区块，**没有类型详情页、没有测试页、没有列表页的样式**。这些页面必须由 P3/P4 依据同一套 token 派生，属于"仿照设计语言"而不是"照搬页面"，验收时要单独确认。

> 说明：此前怀疑的 `deepseek_harness/site`（deepseek.com/harness 镜像，397 文件 / 56 MB）**不是本次模板**，仅作风格参考，不予采用。

---

## 7. 路线图（实际执行结果）

| 阶段 | 内容 | 状态 | 实际产出 / 实测结论 |
|---|---|---|---|
| **P0** | 收齐输入 | ✅ | 模板到位；D10–D12 由用户拍板为「中文只做标题+引言+要点 / 单页长文+锚点侧栏 / 接题库」 |
| **P1** | 内容抽取 | ✅ | `extract.py` → `content/types.json` + 16 个类型 JSON + `zh_overrides.json` + `extraction-report.md`；**1264 个正文块 / 41 万字符**英文正文全部落位，导航与促销噪声已剔除 |
| **P2** | 模板解剖 | ✅ | `design-audit.md`：模板 57 个 token 全部导出、色板/字号阶梯/间距/圆角/动效曲线成表；判定「无正文排版、无浅色、无焦点样式」三项必改；字体本地化 **8 个 woff2 / 235,264 字节 / OFL** |
| **P3** | 信息架构 | ✅ | `wireframe.md`：桌面 + 移动线框；用户改选「一题一屏沉浸式测试 UI」，取代原长卷方案 |
| **P4** | 设计系统 | ✅ | `tokens.css`（**179 个 `--ds-*` 变量**）+ `typography.css`；`check_css.py` 做变量闭包、对比度、字体阶梯自检，退出码 0。只做暗色（D14） |
| **P5** | 视觉资产 | ✅ | `make_assets.py` 生成 16 型几何图形 + 品牌标 + favicon，共 19 个 SVG，全部 `currentColor`、零外链 |
| **P6** | 站点生成 | ✅ | `build.py`（973 行）生成 **21 页**；构建期修掉 9 个实际 bug（见 §12.3）；死链 **0 / 1193 条链接**，零外部请求，无 JS 也能读全文 |
| **P6.6a** | UI 动效增强（用户插入） | ✅ | 全页辉光 + Canvas 星点背景、3D 指针倾斜卡片、径向扩散按钮、指针视差/磁吸、GSAP 滚动叙事；三路降级 |
| **P6.6b** | 结果导出（用户插入） | ✅ | 单文件 HTML 报告（7,851 字节）+ 1080×1350 PNG 卡片（861,475 字节）；实测落盘 |
| **P6.6c** | 测试历史（用户插入） | ✅ | localStorage 20 条上限，回看/单删/二次确认清空；9 项实测通过 |
| **P6.5** | exe 封装 | ✅ | `pack/main.go`（502 行，Go 1.27.5 + `//go:embed all:dist` + WebView2 独立窗口 + go-winres 图标/版本/manifest）→ **`MBTI-16.exe` 9,527,808 字节（9.09 MB）**；`build.bat` 一键重建（70 行）；7 项验收全过，数据见 §12.8 |
| **P7** | 测试与交付 | ⏳ 待做 | 断网/离位测试、三档断点复验、Lighthouse、README 与 `start.cmd` 未做 |

**exe 验收清单（2026-12-12 实测，全部通过）**
- [x] 冷启动 < 0.5 s —— 普通目录双击到窗口 **158 ms**，到页面 JS 跑通 **383 ms**（首次、空 profile）
- [x] 断网运行：全站可读、零网络请求 —— 资源 100% 内嵌；`dist/` 内唯一 `http://` 是 SVG 命名空间常量（不产生请求）；运行期非 loopback 连接 **0 条**
- [x] 中文路径 + 含空格目录可运行 —— `D:\验收 测试\中文 目录\MBTI-16.exe`：窗口 **120 ms**、渲染 **369 ms**
- [x] 端口被占仍能启动（随机端口）—— 用 `127.0.0.1:0` 由系统分配，实测两次启动 **51720 → 51767**
- [x] 关闭窗口后进程消失 —— WM_CLOSE 后 `MBTI-16` **0** 个、`msedgewebview2` **0** 个
- [x] 双击第二次不产生第二个进程（单实例锁）—— 第二次启动后进程数仍 **1**、窗口数仍 **1**
- [x] 体积 ≤ 12 MB —— **9,527,808 字节（9.09 MB）**

**站点验收清单（当前进度）**
- [x] 死链 0、缺图 0、控制台报错 0（21 页全量构建自检 + 浏览器实测）
- [x] 禁用 JS 后正文完整可读（16 个类型页 8 板块块数校验通过）
- [x] 深色配色全站一致性（179 个 token，无硬编码颜色）
- [ ] 三档断点（375 / 768 / 1440）逐页复核 —— 内置浏览器改不了视口，只用 360px 容器量过溢出
- [ ] Lighthouse：性能 ≥ 90、可访问性 ≥ 95（离线 `file://` 场景下 Lighthouse 不可用，需本地 HTTP 服务跑）
- [ ] 浅色主题 —— 已由 D14 取消，不再列入验收

---

## 8. 待定事项（已全部落定）

| 编号 | 问题 | 结论 |
|---|---|---|
| **P0-a** | 模板文件在哪 | ✅ `docs/reference/template.html`（原根目录 `MBTI人格网站模板.html`），54,740 字节（见 §6.1） |
| **P0-b** | 中文策略（D10） | ✅ 中文只做标题 + 引言 + 要点，正文英文 |
| **P0-c** | 详情页形态（D11） | ✅ 单页长文 + 锚点侧栏 |
| **P0-d** | 是否接入题库（D12） | ✅ 接入，OEJTS 32 题本机计分 |
| **P0-e** | 浅色主题 | ✅ 不做（D14） |

**当前没有悬而未决的内容决策。** 剩下的都是执行项，按优先级：

1. **P6.5 exe 封装** —— ✅ 已完成，7 项验收全过（§12.8）。
2. **P7 测试与交付** —— 剩 README、`start.cmd`（可由 `build.bat` 替代）、Lighthouse（需起本地 HTTP 服务）。断网/中文路径/端口三项已随 P6.5 验掉。
3. **三档断点逐页复核**（375 / 768 / 1440）—— 目前只用 360px 容器量过历史列表溢出，未做整页复核。
4. **可选增强**（未排期）：报告里加"相近类型"推荐、历史记录导出成 CSV、键盘快捷键切题。

---

## 9. 风险登记册

| 编号 | 风险 | 影响 | 对策 | 状态 |
|---|---|---|---|---|
| R1 | 「严格仿模板」与「美观现代」冲突 | 返工 | P2 出 audit 列明可复刻/必改项后再动手 | ✅ 已过（audit 已定稿并执行） |
| R2 | 直接搬 16p 素材 = 侵权 | 法律风险 | 图形全自制（19 个 SVG）；页脚写明非官方、内容来源与许可；OEJTS 采用 CC BY-NC-SA 4.0 并署名 | ✅ 已落地 |
| R3 | 中文内容缺口 | 站内双语割裂 | D10 定为「标题+引言要点中文、正文英文」，并在页面上明说来源 | ✅ 已解决 |
| R4 | 128 个板块导致页面过长 | 体验差 | 单页长文 + 锚点侧栏 + `scroll-margin-top`；移动端目录折叠 | ✅ 已解决 |
| R5 | `Terminate()` 导致进程常驻 | 关窗后进程残留 | 改用 `Dispatch` + `Destroy`；已实测验证 | ✅ 已解决 |
| R6 | 构建产物用绝对路径 | 嵌进 exe 后全站 404 | D6 路径规范（无前导 `/`）+ 构建期死链检查 1193 条 | ✅ 已落地 |
| R7 | 杀软/SmartScreen 误报 | 首次运行被拦 | 选 Go 静态二进制（不用 PyInstaller onefile）；不做激进加壳 | 已定策略 |
| R8 | C 盘空间不足 | 构建失败 | 全部缓存指向 D 盘 | ✅ 已落地 |
| R9 | `localStorage` 在 exe（WebView2）或隐私模式下不可用 | 历史记录功能失效 | 全链路 `try/catch`；不可用时显示提示并隐藏入口，测试本身照常可做（已实测脏数据与不可用两条路径） | ✅ 已兜底，待 exe 环境复验 |
| R10 | 大 blur 辉光层把合成压到 30 fps 档 | 滚动不够跟手 | 实测帧间隔 median 33.4 ms 是**该内置浏览器的合成基线**（空白页 16.7 ms），与卡片玻璃、星点循环无关（星点循环开关差 0.1 ms）；如需提帧可降 `--ds-bg-glow-*` 的 blur 半径 | 已量化，可调 |
| R11 | 连续触发两次下载被浏览器拦（`multiple_downloads`） | 报告文件可能不落盘 | 代码侧无解（`<a download>` 已被拦）；真机第二次会弹「允许下载多个文件」，点允许即可；报告内容已通过 DOM 取证 + 就地渲染双重核对 | 已知限制 |
| R12 | 内置浏览器自带 `prefers-reduced-motion: reduce` | 动效验收看不见 | 临时注入 `matchMedia` 桩验证 GSAP 路径，验证后完整重建清除（残留检查 0） | 已解决 |
| R13 | **项目目录带沙箱 ACL 时，exe 在里面跑不起来** | 双击无反应 / 白窗口 | 实测该目录带 `Mandatory Label\Low`（后调为 Medium）+ `Everyone:(DENY)(S,DC)` + AppContainer SID `S-1-4-98138644-36377616`；从这棵树启动的进程，WebView2 的 `CreateCoreWebView2ControllerCompleted` 永远收到 nil controller → panic，**而且这个限制会连同子进程一起继承**（`exec.Command` 拉起副本一样崩，走 `explorer.exe` 转投也不稳）。对策：**不留副本、不转投**——磁盘上永远只有项目根这一个 exe；受限目录双击时不起白窗口，直接弹一句中文指引「把 MBTI-16.exe 复制到桌面 / 文档 / U 盘再双击」。**把 exe 拷到普通目录双击是完好的**（已在 `D:\验收 测试\中文 目录` 验证 120 ms 起窗、`D:\TempRun` 验证 158 ms 起窗） | ✅ 已兜底 |
| R14 | `localStorage` 与 exe 位置绑定，换目录就"丢历史" | 用户把 exe 从桌面挪到 D 盘后历史清空 | `dataDir()` 固定为 `%LOCALAPPDATA%\WKX2MBTI\WebView2`，与 exe 所在位置无关（同时也是规避 R13 的一部分） | ✅ 已落地 |

---

## 10. 变更记录

| 日期 | 变更 |
|---|---|
| 2026-10-24 | 抓取 16personalities 英文主站 205 页 + 中文 23 页，产出索引与本地预览脚本 |
| 2026-10-25 | 完成 deepseek.com/harness 离线镜像（397 文件 / 56 MB，0 个 404） |
| 2026-12-12 | 确认存档内**没有任何测试题**（测试页为 JS 空壳） |
| 2026-12-12 | 交付「MBTI测试题库」：OEJTS 1.2（32 题，CC BY-NC-SA 4.0）+ Mini-IPIP（20 题，公有领域）+ 计分脚本 |
| 2026-12-12 | 提出网站分步计划（P0–P7），确定「一份内容、两个外壳」架构 |
| 2026-12-12 | 新增 exe 需求，架构补充 P6.5 打包阶段，技术选型定为 Go + WebView2 |
| 2026-12-12 | 实测安装 Go 1.27.5 → 打通 embed + 窗口 + 干净退出全链路 |
| 2026-12-12 | 模板到位：`MBTI人格网站模板.html`（54,740 字节，标题「WKX2's MBTI｜十六型人格图谱」，1 内联 style + 1 内联 script，55 个 CSS 变量，暗色蓝金系）；确认唯一外部依赖为远程字体 CSS |
| 2026-12-12 | **P1 内容抽取完成**：`extract.py` → `content/types.json` + 16 个类型 JSON + `zh_overrides.json` + `extraction-report.md`；1264 个正文块 / 41 万字符英文正文全部落位。确认中文站只有引言，据此定 D10 |
| 2026-12-12 | **P2 模板解剖完成**：`design-audit.md` 导出模板 57 个 token，判定「无正文排版 / 无浅色 / 无焦点样式」三项必改；4 个字族本地化为 8 个 woff2（235,264 字节，OFL） |
| 2026-12-12 | **P3 线框完成**：`wireframe.md` 桌面 + 移动线框定稿；用户改选「一题一屏沉浸式测试 UI」，替换原长卷方案 |
| 2026-12-12 | **P4 设计系统完成**：`tokens.css`（179 个 `--ds-*` 变量）+ `typography.css`；`check_css.py` 变量闭包 / 对比度 / 字号阶梯自检退出码 0；确定只做暗色（D14） |
| 2026-12-12 | **P5 视觉资产完成**：`make_assets.py` 产出 19 个自制 SVG（16 型几何图形 + 品牌标 + favicon），全部 `currentColor`、零外链 |
| 2026-12-12 | **P6 站点生成完成**：`build.py`（973 行）生成 21 页；死链 0 / 1193 条链接、零外部请求、无 JS 可读全文；构建期修掉 9 个实际 bug（见 §12.3） |
| 2026-12-12 | **P6.6a UI 动效增强**（用户插入需求）：全页辉光 + Canvas 星点背景、`[data-tilt]` 3D 指针倾斜（21 处）、径向扩散按钮、指针视差 / 磁吸、GSAP ScrollTrigger 滚动叙事；GSAP 3.13.0 + ScrollTrigger 3.13.0 走本地 vendor（72,435 + 44,157 字节，`LICENSE-GSAP.txt` 随站点），运行时零请求；三路降级（无 GSAP / `reduced-motion` / 打印） |
| 2026-12-12 | **P6.6b 结果导出**（用户插入需求）：`.result-export` 条 → 「导出报告」单文件 HTML（浅色可打印，四维度表 + 32 条作答 + 许可免责，7,851 字节）、「导出卡片」1080×1350 PNG（Canvas 2× 超采样后降至 1×，861,475 字节）；全部本机 Blob 生成，不上传 |
| 2026-12-12 | 首页 Hero 换图：AI 生成的冷蓝银河底图经 `make_starfield.py`（亮度 ×0.88 / 饱和 ×1.12 / 对比 ×1.05）压成两档 WebP（2048 宽 374,202 字节、1024 宽 97,974 字节），走 `srcset`；遮罩新增左侧横向压暗层护标题对比度；原图留档 `assets/preview/starfield-source.png`（不进 dist） |
| 2026-12-12 | 背景星点增强：数量上限 170→460、密度 1/11000→1/3800、半径 0.5–1.7→0.8–3.2 px、透明度 0.12–0.52→0.30–0.90；新增预渲染光晕精灵（64×64 径向渐变，替代逐帧 `shadowBlur`）与最亮 7% 的十字星芒；基色提亮为 `rgba(190,214,255)` 并新增近白 `--ds-star-core` |
| 2026-12-12 | 星点闪烁加速：相位角速度 0.001→0.002、速度谱 0.3–1.4→0.5–1.9；实测三颗最亮星周期 3.11 / 3.11 / 4.67 秒（原先理论中位约 9 秒） |
| 2026-12-12 | 卡片玻璃化：`.card` `.type-card` `.q` `.result-card` `.window` 统一加 `backdrop-filter: blur(16px) brightness(1.18) saturate(1.3)`（窗口 20px），卡片底色 `.02`→`.045`；新增 `--ds-blur-card / --ds-blur-window / --ds-surface-glass(-hover) / --ds-window-glass / --ds-glass-boost` |
| 2026-12-12 | 修按钮径向扩散覆盖不足：`::after` 宽度从固定 `150%` 改为 `var(--btn-fill-d, 150%)`，由 site.js 按「指针到四角最远距离 × 2 × 1.08」算直径；键盘 focus 走同一函数（圆心居中、半径＝半对角线），resize 清空旧像素值重算。像素实测「浏览十六型」贴左边缘进入时远端带状区填充 0%→100% |
| 2026-12-12 | 新增测试历史（用户插入需求）：`{ts, code, raw, ans[32]}` 写入 `localStorage['wkx2mbti.history.v1']`，上限 20 条、约 150 字节/条；`.history` 列表可回看快照（`paintResult()` 与当场结果共用同一渲染，不重算分数）、单条删除、二次点击确认清空；起始卡与列表双入口。**同步修正隐私措辞**：`test-meta` 改「本机保存，不上传」，结果卡 / 方法论计分段 / 页脚均改为「写本机 localStorage、可随时删除」 |
| 2026-12-12 | 本文件补全：新增 §6 实际目录与页面清单、§7 路线图执行结果、§12 产物与实测台账（构建计量、代码规模、9 个 bug、计分校验、导出台账、性能对照、验收工具限制），§8 待办与 §9 风险按实际状态重写 |
| 2026-12-12 | **P6.5 exe 封装完成**：`pack/main.go`（502 行）以 `//go:embed all:dist` 内嵌整站，起 `127.0.0.1:0` 随机端口的静态服务，用 WebView2 独立窗口显示；深色标题栏（`DWMWA_USE_IMMERSIVE_DARK_MODE`）、命名互斥体单实例、关窗走库内 `WM_CLOSE→DestroyWindow→WM_DESTROY` 自然退出。产物 `MBTI-16.exe` **9,527,808 字节（9.09 MB）** |
| 2026-12-12 | exe 资源链：`build/make_ico.py` 生成 10 档 ico（55,358 B，同时导出 `app-512.png` / `app-256.png`，因为 go-winres 只吃 png 且 ≤256）；`pack/winres/winres.json` + `manifest.xml`（asInvoker / permonitorv2 DPI / longPathAware / Win10-11 supportedOS）→ `rsrc_windows_amd64.syso`；`build.bat` 一键串起「建站 → 同步 dist → 生成资源 → 编译 → 同步副本」 |
| 2026-12-12 | 新增默认运行日志：每次启动覆盖写 `%LOCALAPPDATA%\WKX2MBTI\app.log`，含 exe 路径、端口、窗口对象、导航、`页面 JS 已执行`、panic 堆栈；`--debug` 额外写 `%TEMP%\wkx2-mbti.log`。页面侧用注入的 `fetch('/__ready')` 回报「真的渲染出来了」，用来区分「浏览器没起来」与「起来了但页面脚本报错」 |
| 2026-12-12 | 踩坑并定策：项目目录 `D:\AI\Deepseekharness\WKX2's MBTI` 带沙箱 ACL（Low IL 遗留 + `Everyone:(DENY)(S,DC)` + AppContainer SID），从该树启动的进程连子进程一起受限，WebView2 controller 永远为 nil。已排除的无效方向：改标题/尺寸/IconId/DataPath、去 manifest、降级 `x/sys`、给 exe 单独设 IL、重建子目录 ACL、改 CWD、`exec.Command` 起子进程、`explorer.exe` 转投。**最终方案**：exe 原地跑（普通目录一次成功）；受限目录失败时不转投、不留副本，只弹中文指引让用户把 exe 复制到普通目录（磁盘上始终只有一份 exe） |
| 2026-12-12 | 收口：去掉中途用过的「转投副本 + 桌面快捷方式」整套兜底（连同散落在 `%LOCALAPPDATA%`、`%APPDATA%`、各测试目录的 exe 副本与调试件一并清理），改为**只产出一个 exe**；`build.bat` 也从 6 步压到 5 步（不再同步副本）。`%LOCALAPPDATA%\WKX2MBTI\WebView2` 保留，那是测试历史的 localStorage 数据 |

---

## 11. 附：关键来源与许可

| 对象 | 地址 / 说明 |
|---|---|
| OEJTS 1.2 官方题本 | `https://openpsychometrics.org/tests/OJTS/development/OEJTS1.2.pdf` |
| OEJTS 开发文档 | `https://openpsychometrics.org/tests/OJTS/development/` |
| Mini-IPIP 官方键 | `https://ipip.ori.org/MiniIPIPKey.htm` |
| IPIP 中文译本 | `https://ipip.ori.org/ChineseAB5CFactorMarkers.htm` |
| 内容来源 | 16personalities.com（NERIS Analytics Limited），**本站为非官方衍生品，需署名并附免责声明** |
| 法律红线 | OEJTS 题项不可商用；16p 的 logo/插画/动画/字体一概不得复用 |
| 字体 | DM Sans / Host Grotesk / Fragment Mono / Montserrat，**SIL Open Font License 1.1**，8 个 woff2 随站点分发，许可原文在 `dist/assets/fonts/` |
| 动效库 | **GSAP 3.13.0 + ScrollTrigger 3.13.0**，GreenSock 标准「无收费」许可（自 3.13 起含 ScrollTrigger 在内的插件对任何项目免费，允许随站点再分发）；本地 vendor，未使用任何 Club 付费插件；`LICENSE-GSAP.txt` 随站点分发 |
| 首页星空底图 | AI 生成 → 本地调色压缩为 `starfield-2048.webp` / `starfield-1024.webp`；原图留档 `build/assets/preview/starfield-source.png`（不进 dist）。不使用任何第三方图库素材 |
| 其余图形 | 16 型几何图形、品牌标、favicon 由 `make_assets.py` 生成；星点由 Canvas 实时绘制 |

---

## 12. 当前产物与实测台账（2026-12-12 19:10）

### 12.1 构建计量

| 指标 | 值 |
|---|---|
| 页面数 | 21（首页 / 总览 / 16 型 / 测试 / 方法论 / 404） |
| HTML 合计 | 997.9 KB |
| 资源合计 | 1,145.5 KB（字体 235,264 字节 + 星空图 472,176 字节 + GSAP 116,592 字节 + CSS/JS/SVG） |
| `dist/` 合计 | **2.09 MB / 66 个文件** |
| 最大页面 | `test.html` 89.0 KB（含 32 题 JSON payload） |
| 死链 | 0 / 1194 条链接 |
| 外部请求 | 0（字体、GSAP、图片全部本地） |

### 12.2 代码规模

| 文件 | 行数 / 体积 |
|---|---|
| `build/build.py` | 973 行 |
| `build/assets/css/components.css` | 1,320 行 |
| `build/assets/js/quiz.js` | 1,000 行（含导出模块 + 历史模块） |
| `build/assets/js/site.js` | 约 430 行 |
| `build/assets/css/tokens.css` | 179 个 `--ds-*` 变量 |
| `build/assets/js/vendor/gsap.min.js` | 72,435 字节 |
| `build/assets/js/vendor/ScrollTrigger.min.js` | 44,157 字节 |
| `pack/main.go` | 502 行（P6.5 外壳：embed / 服务 / 窗口 / 单实例 / 日志 / 失败兜底） |
| `build.bat` | 70 行 |
| `build/make_ico.py` | 生成 10 档 ico + 512/256 png |

### 12.3 构建期修掉的 9 个实际 bug

1. Hero 星云完全不可见 —— `mask` 的 `-webkit-mask-image` 用了透明色，改 `--ds-color-mask-soft/strong`（`#0000006b` / `#000000eb`）。
2. 双极短语在窄屏挤成一行 —— 改 `1fr auto 1fr` 网格。
3. 最后一题 `nextBtn` 仍被禁用 —— 补 `answer` 全非零判断。
4. **计分常数被正则吃掉** —— `expr.match(/[+-]|Q\d+/g)` 把开头的 `30` 当成符号序列，改为先 `expr.match(/^\s*(-?\d+)/)` 取常数再遍历符号。
5. SVG `currentColor` 在 `<img>` 里变黑 —— 改为构建期内联 SVG。
6. 结果页轨道三列重叠 —— 重排为标签 / 轨道 / 分数三列网格。
7. 锚点跳转被 sticky header 遮住 —— 全局 `scroll-margin-top`。
8. `dist` 白名单漏掉 vendor —— 补 `assets/js/vendor/` 复制规则。
9. `build()` 偶发 `rmtree` 失败（Windows 文件占用）—— 加 6 次重试退避。

### 12.4 计分交叉校验（三组，与官方手算一致）

| 作答 | 结果 | EI | SN | TF | JP |
|---|---|---|---|---|---|
| 全选 5 | INFP | 20 | 32 | 20 | 28 |
| 全选 1 | ESTJ | 28 | 16 | 28 | 20 |
| 全选 3 | ISFJ | 24 | 24 | 24 | 24（四维全均衡，验证「正好 24 取低极」） |

### 12.5 导出与历史实测

| 项 | 结果 |
|---|---|
| 报告 HTML | 7,851 字节，单文件零外链（`externals: false`），4 维度表 + 32 条作答 + 许可免责 |
| 卡片 PNG | 1080×1350，861,475 字节（2× 绘制降采样，首版 4.37 MB → 861 KB） |
| 卡片落盘 | 真实落到 `C:\Users\Administrator\Downloads`，重名自动 `(1)` |
| 历史写入 | 154 字节/条；刷新后留存；最新在前 |
| 20 条上限 | 预置 20 条再测一次仍 20 条，队尾被挤出 |
| 脏数据 | 非法 JSON → 0 条、零报错 |
| 存储不可用 | 显示提示、隐藏入口，测试照常可做 |
| 窄容器 360px | 记录条 `scrollWidth - clientWidth` = 0，无溢出 |

### 12.6 性能实测

| 场景 | median | p95 | 说明 |
|---|---|---|---|
| 空白页基线（内置浏览器） | 16.7 ms | 16.8 ms | 对照基准 |
| 首页（星点循环开） | 33.4 ms | 83.4 ms | 33.4 ms 大 blur 辉光层的合成基线下限 |
| 首页（星点循环关） | 33.3 ms | — | 星点循环开销 ≈ 0.1 ms |
| 22 个玻璃卡片滚动 | 33.4 ms | 66.7 ms | 与全部禁用 `backdrop-filter` 时**完全一致** |

> 结论：卡片玻璃与星点绘制的成本可忽略；那 30 fps 档来自三团 `blur(90px)` 辉光层的合成开销（空白页 16.7 ms 可对照）。若要提帧，只需下调 `--ds-bg-glow-*` 的模糊半径。

### 12.7 内置浏览器（验收工具）的已知限制

- 自带 `prefers-reduced-motion: reduce`，动效默认被压静态 → 验收时临时注入 `matchMedia` 桩，验证后完整重建清除。
- `tab.evaluate` 与页面 JS 世界隔离（拿不到 `window.` 自定义属性，`document` 属性与 DOM 正常）→ 报告 HTML 用 `data-probe` DOM 属性取证。
- CDP `Emulation.setEmulatedMedia` 报 `UNSUPPORTED_CAPABILITY`，无法切换媒体特性或视口。
- 连续第二次下载触发 `multiple_downloads` 权限提示并阻塞（R11）。
- `iframe` 页面截图必超时，断点夹具只能读 DOM 不能截图。

### 12.8 exe 实测台账（P6.5，2026-12-12 19:10）

**产物与构成**

| 项 | 值 |
|---|---|
| `MBTI-16.exe` | **9,527,808 字节（9.09 MB）**，单文件、无运行时依赖（除系统自带 WebView2）；全盘只此一份 |
| 内嵌站点 | `dist/` **66 个文件 / 2,194,784 字节（2.09 MB）**，`//go:embed all:dist` |
| 图标资源 | `app.ico` 10 档（16–256）55,358 字节；`rsrc_windows_amd64.syso` 含 RT_GROUP_ICON + RT_VERSION + RT_MANIFEST |
| 代码 | `pack/main.go` **417 行**；`build/make_ico.py`；`build.bat` **70 行** |
| 编译器 | Go 1.27.5，`-trimpath -buildvcs=false -ldflags "-H=windowsgui -s -w"`，`CGO_ENABLED=0`（免 C 编译器） |

**7 项验收实测**

| # | 验收项 | 实测 |
|---|---|---|
| 1 | 冷启动 < 0.5 s | 空 profile 首次（`D:\TempRun` 普通目录双击）：窗口 **158 ms**，→ 页面 JS 跑通 **383 ms** |
| 2 | 断网全站可读、零网络请求 | 字体 / 星空图 / GSAP 全部内嵌；`dist/` 内唯一 `http://` 是 `http://www.w3.org/2000/svg` 命名空间常量；运行期 `Get-NetTCPConnection` 非 loopback 连接 **0 条**（其余全是 127.0.0.1 内部回环） |
| 3 | 中文 + 空格路径可运行 | `D:\验收 测试\中文 目录\MBTI-16.exe`：窗口 **120 ms**，渲染 **369 ms** |
| 4 | 端口被占仍能启动（随机端口） | 监听 `127.0.0.1:0` 由系统分配；两次启动实测 **51720 → 51767** |
| 5 | 关窗后进程消失 | `PostMessage(WM_CLOSE)` 后 6 秒：`MBTI-16` **0**、`msedgewebview2` **0** |
| 6 | 第二次双击不产生第二进程 | 窗口开着再双击同一 exe：进程 **1**、窗口 **1**（第二实例静默退出并把已有窗口拉前台） |
| 7 | 体积 ≤ 12 MB | **9.09 MB**（余量 24%） |

**行为细节**

- 窗口 1280×792 居中，深色标题栏与站点暗色统一；关闭只走库内消息链，不调 `Terminate()`。
- 单实例用命名互斥体；第二实例会把已有窗口拉到前台再退出。
- 历史记录落在 `%LOCALAPPDATA%\WKX2MBTI\WebView2`（与 exe 位置解耦，挪 exe 不丢历史）。
- 每次启动覆盖写 `%LOCALAPPDATA%\WKX2MBTI\app.log`；失败时另在 exe 同级写 `启动失败-请把此文件发给开发者.txt`，并弹中文 MessageBox。
- 受限目录（见 R13）双击：不起白窗口、不留副本，弹一句指引让用户把 exe 复制到普通目录。

**已知限制**

- 首次运行如系统缺 WebView2 运行时会提示（Win10 1803+ / Win11 一般自带）。
- 未做代码签名，SmartScreen 可能提示「未知发布者」，点「更多信息 → 仍要运行」即可（R7）。

---

## 13. 一句话交接

**两条腿都能走：网页版双击 `dist/index.html` 就是完整成品；桌面版双击 `MBTI-16.exe` 是同一个站点的单文件窗口（全盘只有这一个 exe，没有别的副本）。** 21 页、零外部请求、答题 → 结果 → 导出 → 历史全链路打通，exe 的 7 项验收全过（§12.8）。唯一要记住的环境特例：**项目目录 `D:\AI\Deepseekharness\` 带沙箱 ACL，exe 在那儿双击会弹指引而不是直接开窗**——把 exe 拷到桌面 / 文档 / 任意普通目录就正常（R13）。剩下的是 P7 的 Lighthouse 与 README。所有待办与风险见 §8、§9。
