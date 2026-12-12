# 模板解剖审计（P2）

- 审计对象：`MBTI人格网站模板.html`（54,740 字节 / 51,554 字符 / 913 行 / 1 个内联 `<style>` / 1 个内联 `<script>`）
- 方法：脚本解析内联样式表（正则抽规则与声明，不做目测）；对比度按 WCAG 2.1 相对亮度公式实算；token 与字面量做集合比对
- 日期：2026-12-12
- 用途：P3 线框、P4 token 化的唯一依据。**本文件不写任何 CSS 代码**，只写规格与判定

---

## 0. 七条结论（先看这里）

1. **模板的"设计系统"只覆盖了一半。** 57 个 token = 33 颜色 + 6 圆角 + 12 间距 + 1 模糊 + 1 阴影 + 4 字体。**字号、行高、字距、动画时长、缓动函数、z-index 全部零 token**——字号是 15 个硬编码值 + 2 个 `clamp()`。P4 的头等任务是补一套字阶与动效 token。
2. **不是"全 token 化"样板。** 规则体里另有 **92 处字面量颜色、49 种取值**。其中 51 处只是把已有 token 的值又写了一遍（换成 `var()` 零视觉变化），另外 **41 处 / 26 种必须新增 token**。
3. **模板没有正文排版。** 全局 `h1,h2,h3,h4,p,figure,blockquote,ul,ol{margin:0}` + `ul,ol{list-style:none}`，没有任何文章级间距、列表符号、引用块样式。16 个详情页 90% 是长文，这是 P4 的第一必改项。
4. **模板没有浅色主题。** `body[data-theme="dark"]` 只挂了属性，CSS 里零浅色分支。按 Q4 结论：本期只做暗色，`tokens.css` 预留 `[data-theme="light"]` 覆盖块但不启用。
5. **量表点数冲突。** 模板是 7 点（`data-v="1"…"7"`），OEJTS 是 5 点（1–5，3 为中点）。只能借圆点尺寸阶梯与双极色，点数与计分必须重写。
6. **字体已本地化完毕**：8 个 woff2 / 235,264 字节（0.22 MB）/ 20 条 `@font-face` / 零外链 / 4 族均 SIL OFL 1.1。
7. **五类页面零现成样式**：类型详情、类型总览、测试、方法论、404。它们必须按同一套 token 派生——**属于"仿照设计语言"，不宣称"模板里就有"**，验收时单独确认。

---

## 1. 实测概况

| 指标 | 实测 |
|---|---|
| 文件 / 字符 / 行 | 54,740 B / 51,554 / 913 |
| `<style>` / `<script>` | 1 / 1（无外部 css、无外部 js） |
| CSS 规则数 | 203 |
| 声明属性种类 | 139 |
| 类名数 | 122 |
| `:root` token | **57** |
| 颜色 token | 33（含 4 个角色色） |
| 字号 token / 硬编码字号 | **0 / 15 档 + 2 个 clamp** |
| 媒体查询 | 11 条（6 个宽度断点 + 2 个 max 补偿 + `hover:hover`×2 + `prefers-reduced-motion`） |
| `@keyframes` / Canvas | 少量入场与粒子；Canvas 2 处（hero 漂浮、CTA 星团） |
| 外部请求 | 仅字体 1 处（已本地化，见 §3.5） |
| `<img>` / 位图 | 0（全部图形为 CSS 渐变 / SVG / Canvas） |

---

## 2. 色板

### 2.1 全部 33 个颜色 token（原样导出，未改写）

**品牌（2）**

| token | 值 | 用途 |
|---|---|---|
| `--ds-color-brand` | `#6799fe` | 主蓝，链接、焦点、进度、徽标渐变起点 |
| `--ds-color-brand-deep` | `#fff` | 命名与值不符：实际是主按钮的白色填充 |

**文字（4）**

| token | 值 | 对比度（on `#0a0a0a`） |
|---|---|---|
| `--ds-color-text-primary` | `#fff` | **19.80** ✅ |
| `--ds-color-text-secondary` | `hsla(0,0%,100%,.8)` | **12.58** ✅ |
| `--ds-color-text-description` | `hsla(0,0%,100%,.5)` | **5.29** ✅（压 `surface-1` 上降到 **4.70**，仍过 AA） |
| `--ds-color-text-placeholder` | `hsla(0,0%,100%,.3)` | **2.61** ❌ 仅可用于非必要占位提示 |

**背景（8）**

| token | 值 | 备注 |
|---|---|---|
| `--ds-color-bg-page` | `#0a0a0a` | 页面底色 |
| `--ds-color-bg-surface-1` | `hsla(0,0%,100%,.06)` | 卡片/玻璃底；**与 `--ds-color-border-default` 同值**，语义撞车 |
| `--ds-color-bg-surface-2` | `hsla(0,0%,100%,.04)` | 次级面 |
| `--ds-color-bg-surface-3` | `hsla(0,0%,100%,.02)` | 三级面 |
| `--ds-color-bg-surface-raised` | `hsla(0,0%,100%,.25)` | 浮起面（偏亮，实为高亮态） |
| `--ds-color-bg-overlay` | `#262626` | 浮层/提示条 |
| `--ds-color-bg-code` | `rgba(0,0,0,.35)` | 代码底（比页面更深，反向） |
| `--ds-color-bg-hover` | `hsla(0,0%,100%,.06)` | 行 hover；与 `surface-1` 同值 |

**边框（5）**：`subtle .08` / `default .06` / `divider .25` / `hover .2` / `strong .24`——五档透明度跨度小（.06–.25），实测视觉区分依赖其它属性配合；`default` 与 `surface-1` 完全同值，建议 P4 合并或重定义。

**按钮（11）**：`primary-bg #fff` / `primary-text #0a0a0a` / `primary-hover-bg rgba(0,0,0,.2)`（**全站唯一"反相"按钮态**，白底压黑）/ `secondary-bg`（=surface-1）/ `secondary-text #fff` / `secondary-border .15` / `secondary-hover-bg .2` / `secondary-hover-border .6` / `ghost-hover-bg .08` / `ghost-hover-border .2`（与 `border-hover` 同值）。

**角色色（4，注释自称"内容层唯一彩色来源"）**

| token | 值 | 对比度 | 可用性 |
|---|---|---|---|
| `--role-analysts` | `#88619a` | **3.98** | ⚠️ 不达 4.5，**只能做图形/色块/≥24px 大字** |
| `--role-diplomats` | `#33a474` | 6.32 | ✅ 正文可用 |
| `--role-sentinels` | `#4298b4` | 6.02 | ✅ 正文可用 |
| `--role-explorers` | `#e4ae3a` | 9.82 | ✅ 正文可用 |

### 2.2 字面量颜色：92 处 / 49 种

**可零改动换成已有 token 的 51 处**（P4 直接替换，无视觉变化）

| 次数 | 字面量 | 对应 token |
|---|---|---|
| 19 | `#fff` | `--ds-color-text-primary`（或 `--ds-btn-primary-bg`，按语境） |
| 4 | `#0a0a0a` | `--ds-color-bg-page` / `--ds-btn-primary-text` |
| 3 | `hsla(0,0%,100%,.06)` | `--ds-color-bg-surface-1` |
| 3 | `hsla(0,0%,100%,.2)` | `--ds-color-border-hover` |
| 2 | `hsla(0,0%,100%,.25)` | `--ds-color-border-divider` |
| 2 | `hsla(0,0%,100%,.08)` | `--ds-color-border-subtle` |
| 2 | `#e4ae3a` | `--role-explorers` |
| 1 各 | `.8 / .5 / .3 / .04 / .02 / .24 / .15 / .6 / .12 / .14`、`#6799fe`、`#262626`、`rgba(0,0,0,.35)`、`rgba(0,0,0,.2)`、`#88619a`、`#33a474`、`#4298b4` | 各自对应的 `--ds-*` / `--role-*` |

> 说明：`.14` 无精确对应（最接近 `.15` = `btn-secondary-border`），已归入"需新增"。

**必须新增 token 的 41 处 / 26 种**

| 组 | 值 | 出现 | 建议新 token |
|---|---|---|---|
| 纯黑（遮罩/描边/渐变收口） | `#000`×6、`#000000fc`×2、`#000000e8`×2 | 10 | `--ds-color-mask-strong` / `--ds-color-mask-soft` / `--ds-color-absolute-black` |
| 星云渐变 | `#1a3870`×3、`#2d5f9e`×3、`#4a8ac4`×2、`#35618f`、`#274a75`、`#0d1524`、`#0a0f1a` | 12 | `--ds-nebula-1…6`（深→亮 6 阶，只用于背景光斑） |
| 品牌浅色/徽标渐变 | `#8fb4ff`×2、`#f9fafb`×2 | 4 | `--ds-color-brand-light` / `--ds-color-on-brand` |
| 窗口拟物 | `#101012`、`#0d0d0f` | 2 | `--ds-window-bg` / `--ds-window-main-bg` |
| 交通灯 | `#ff5f57`、`#febc2e`、`#28c840` | 3 | `--ds-traffic-red/yellow/green` |
| 代码高亮 | `#7fd6a4`（string，对比度 11.37）、`#e4ae3a`（number） | 2 | `--ds-code-string` / `--ds-code-number` |
| 阴影/粒子 | `rgba(0,0,0,.55)`、`rgba(0,0,0,.08)`、`rgba(120,160,220,.25)` | 3 | `--ds-shadow-float` / `--ds-shadow-soft` / `--ds-particle` |
| 零散透明白 | `.035`×2、`.045`、`.14`、`.35`、`.45` | 6 | 并入上方"边框/背景"梯度，或新增 `--ds-color-bg-surface-4`、`--ds-color-text-muted` |

### 2.3 16 型代号色派生（P4 直接取用）

模板只有 4 个角色色，但站点需要 16 个类型标识。派生规则：**同一角色内 4 型按"向白混合 0% / 8% / 16% / 24%"拉开明度**，色相与饱和度不动，跨角色仍一眼可分组。

| 角色 | 基色 | ① | ② | ③ | ④ |
|---|---|---|---|---|---|
| analysts | `#88619a` | INTJ `#88619a` | INTP `#926ea2` | ENTJ `#9b7aaa` | ENTP `#a587b2` |
| diplomats | `#33a474` | INFJ `#33a474` | INFP `#43ab7f` | ENFJ `#54b38a` | ENFP `#64ba95` |
| sentinels | `#4298b4` | ISTJ `#4298b4` | ISFJ `#51a0ba` | ESTJ `#60a8c0` | ESFJ `#6fb1c6` |
| explorers | `#e4ae3a` | ISTP `#e4ae3a` | ISFP `#e6b44a` | ESTP `#e8bb5a` | ESFP `#eac169` |

对比度实测（on `#0a0a0a`）：15 个 ≥4.5 ✅；**INTJ `#88619a` = 3.98 是唯一不达正文标准的**（INTP 恰好 4.69 压线通过）。

**由此定一条硬规则（写进 P4）**：代号色用于描边、圆点、色块、≥18px 标题；**≤14px 的类型代码徽标文字必须取 `--ds-color-text-primary`**，不要用代号色自绘文字。analysts 组另配 `--role-analysts-ink: #9674a6`（**5.04**）供"必须着色的小字"兜底。

---

## 3. 字体

### 3.1 字族与分工

| token | 栈 | 用途 |
|---|---|---|
| `--ds-font-body` | `"DM Sans", system-ui, … , "Noto Sans SC", "PingFang SC", "Microsoft YaHei", sans-serif` | 正文。**中文字体栈模板本来就带**，与本项目"中文走系统栈"的决策天然一致 |
| `--ds-font-display` | `"Host Grotesk", "Montserrat", var(--ds-font-body)` | 大标题（Hero / H1 / 数字） |
| `--ds-font-mono` | `"Fragment Mono", "Roboto Mono", ui-monospace, …` | 代码、命令行、序号 |
| `--ds-font-sans` | `var(--ds-font-body)` | 别名，实测近乎冗余 |

### 3.2 字号：15 档硬编码 + 2 个 clamp（零 token）

| 值 | 出现次数 | 语境 |
|---|---|---|
| 14px | 最多 | 正文/导航/列表主字号 |
| 15px / 15.5px | 多 | 正文变体、按钮 |
| 13.5px / 13px / 12.5px / 12px | 多 | 说明、meta、标签 |
| 11.5 / 11 / 10.5 / 10 / 8px | 少 | 角标、微注、窗口内小字 |
| 16 / 19 / 20px | 少 | 卡片标题、小节标题 |
| `clamp(34px, 5vw, 44px)` | 1 | 区块大标题 |
| `clamp(26px, 3.4vw, 36px)` | 1 | 次级大标题 |

> 问题：14/13.5/13/12.5/12/11.5/11/10.5 这 8 档挤在 10–14px 区间，级差 0.5–1px，属于典型的"边写边调"。P4 必须收敛成 7–8 档命名阶梯（见 §12.2），否则详情页长文会继承这套噪声。

### 3.3 字重 / 字距 / 行高

- 字重只用了 **400（×9）/ 500（×15）/ 600（×1）**，无 700。字体文件已备 700（`<strong>` 用得上）。
- 字距 5 档：`-.02em`（大标题紧排）、`-.01em`（小标题）、`.14em` / `.18em` / `.22em`（全大写小标签的宽排）。
- 行高 8 档：`1`、`1.3`、`120%`、`135%`、`150%`、`160%`、`175%`、`1.9`。正文落在 150–160%，**长文阅读偏紧**（正文 16px/1.6 约 25.6px 行距尚可，但 14px/1.5 = 21px 会显拥挤）。

### 3.4 排版硬缺陷（P4 必改）

| 缺陷 | 证据 | 后果 |
|---|---|---|
| 无正文块间距 | 全局 `h1..ol{margin:0}` | 详情页所有 `<p>` 会粘成一坨 |
| 列表无符号 | `ul,ol{list-style:none}` | 详情页大量 `<ul>` 会变成无标记的裸行 |
| 无引用/引文样式 | 有 `.ds-pullquote` 一类的展示型类，但没有 `blockquote` 的内容级排版 | 存档里每个板块几乎都有一段引文 |
| 无 `max-width` 阅读栏 | 容器按 12 列布局设计 | 英文长文每行会超过 100 字符，可读性差 |

### 3.5 字体本地化结果（已完成）

| 文件 | 字节 |
|---|---|
| `dm-sans-latin.woff2` | 36,932 |
| `dm-sans-latin-ext.woff2` | 18,228 |
| `host-grotesk-latin.woff2` | 20,296 |
| `host-grotesk-latin-ext.woff2` | 11,828 |
| `fragment-mono-latin.woff2` | 25,224 |
| `fragment-mono-latin-ext.woff2` | 14,112 |
| `montserrat-latin.woff2` | 37,956 |
| `montserrat-latin-ext.woff2` | 70,688 |
| **合计** | **235,264 B ≈ 0.22 MB** |

- 实测发现：CDN 对同字族的 400/500/600/700 返回**同一个文件**（SHA-256 相同，属可变字体），故按"字族 × 子集"去重落盘，`@font-face` 仍分别声明 4 个字重、共用 `src`。
- 20 条 `@font-face` 全部带 `font-display:swap` 与 `unicode-range`，路径为相对 `url('*.woff2')`，**零外链、零 CDN**。
- 只取 `latin` + `latin-ext`（正文含 `ł`，来自 "Marie Skłodowska-Curie"）；中文不下载，走 §3.1 的系统栈。
- 许可：4 族均为 **SIL Open Font License 1.1**，`LICENSE-OFL-*.txt` 已随包（`build/assets/fonts/`）。

---

## 4. 间距

12 步阶梯，4 → 200px：`4 / 8 / 12 / 16 / 24 / 32 / 40 / 56 / 80 / 120 / 160 / 200`。节奏是"小步密、大步疏"（前 4 步翻倍，之后 1.4–2×），适合落地页分节，不适合密集表单。

**实测越界值（组件私有魔法数）**：`5 / 6 / 7 / 9 / 10 / 14 / 26 / 28 / 34 / 340 / 400 / 500 / 1020 / 1140 / 1280`。其中 1020 / 1140 / 1280 是容器最大宽度的三档覆写，340 / 400 / 500 是侧栏与媒体块宽度，其余是 5–28px 的微调。

处理原则：**阶梯用于布局与分节；组件内部微调保留原值但就近吸附**（如 14→16 会让紧凑组件变形，故保留 14 并注明"组件私有"）。

---

## 5. 圆角 / 阴影 / 玻璃

| 圆角 token | 值 | 用途 |
|---|---|---|
| `--ds-radius-pill` | 100px | 胶囊按钮、标签、导航条 |
| `--ds-radius-card` | 24px | 主卡片 |
| `--ds-radius-panel` | 16px | 面板、折叠块 |
| `--ds-radius-media` | 12px | 媒体容器 |
| `--ds-radius-input` | 10px | 输入框 |
| `--ds-radius-sm` | 8px | 小控件、侧栏项 |

另有 4 个未 token 化的组件私有圆角：**18px**（窗口外框）、**14px**（聊天气泡）、**9px**（小卡片）、**5px**（徽标），以及 `50%`（圆点）。

阴影很克制：真阴影只有 2 条 + 1 条 inset token（`--ds-shadow-card: hsla(0,0%,100%,.12) 0 1px 0 0 inset`，是 1px 顶部高光而非投影）。层次主要靠**边框透明度 + 玻璃模糊**（`backdrop-filter: blur(var(--ds-blur-glass))`，12px，出现 4 次）。

> 结论：本设计的"深浅"是描边驱动，不是阴影驱动。派生页面（卡片、侧栏、结果卡）必须沿用同一手法，**不要引入重投影**，否则会立刻显得不像同一套设计。

---

## 6. 动效

| 项 | 实测 |
|---|---|
| 签名缓动 | `cubic-bezier(.22,.61,.36,1)` ×5（入场/大位移） |
| 其它缓动 | `ease` ×10、`linear` ×8（全在渐变与粒子）、`ease-out` ×1 |
| 时长 | `.18s`、`.2s`（×15，主力微交互）、`.3s`、`.35s`、`.36s`（面板）、`.8s`、`.9s`、`1.1s`（入场） |
| 入场范式 | IntersectionObserver（threshold 约 .18）触发：透明度 0→1 + 位移 **16–40px** + `blur(8–12px)`→0，即"上浮 + 渐清" |
| 粒子 | hero 与 CTA 两处 Canvas；`DPR ≤ 2`；离屏/不可见时暂停；密度按面积计算（1/26000 px² 与 1/9000） |
| 无障碍 | `prefers-reduced-motion` 在 CSS 与 JS 两侧都有处理 ✅ |

**语义分档（P4 固化）**：微交互 `.18–.2s` / 面板与展开 `.3–.36s` / 入场 `.8–1.1s`；缓动只留 2 条（签名曲线 + `linear` 给纯渐变/粒子）。

---

## 7. 布局与断点

| 断点 | 触发 |
|---|---|
| `640px` / `max-639` | 网格降为单列、字号回落 |
| `768px` / `max-767` | 导航与卡片排布切换 |
| `900px` | 桌面导航出现（移动端为收起态） |
| `1024px` | 双列栅格成形 |
| `1280px` | 容器放宽、侧栏宽度调整 |
| `1560px` | 大屏留白与最大宽度封顶 |

其它：`(hover:hover)` 保护两处 hover 效果；`z-index` 只有 `-1 / 0 / 10 / 50` 四档（层级很浅，派生时注意别引入更高的值）；`position` 使用 `absolute ×11 / relative ×6 / sticky ×1`（仅导航吸顶）。

---

## 8. 组件清单（16 个）

| # | 组件 | 主要类 | 判定 | 说明 |
|---|---|---|---|---|
| 1 | 吸顶导航 | `.ds-header-wrapper` `.ds-header-bar` | ✅ 可复刻 | 需把单页锚点 `#types/#theory/#quick/#test` 改为**跨页相对链接** |
| 2 | 品牌标 | `.ds-brand` `.ds-brand-mark` `.ds-brand-word` `.ds-brand-chip` | ✅ 可复刻 | 自制 SVG 几何星形，非 16p 资产 |
| 3 | 语言切换 | `.ds-locale-toggle` | ❌ **删除** | 假交互（点击无行为），按既定决策移除 |
| 4 | 按钮三态 | `.ds-btn-primary` `.ds-btn-secondary` `.ds-btn-ghost`（含 m/s/xs 尺寸） | ⚠️ 改造 | hover 是径向扩散；`primary-hover` 反相压黑要保留；**必须新增 `:focus-visible`** |
| 5 | 容器 | `.ds-container` | ✅ 可复刻 | 三档最大宽 |
| 6 | 文字层级 | `.ds-text-hero` `.ds-text-heading1` `.ds-text-subtitle` `.ds-text-body` `.ds-text-body-sm` `.ds-text-caption` `.ds-text-xs` | ⚠️ 改造 | 类有了，但字号是硬编码；需接 §12.2 的新字阶 |
| 7 | Hero 星云 | `.ds-hero-section` `.ds-hero-bg` `.ds-hero-nebula` + Canvas | ✅ 可复刻 | 遮罩用 `#000000fc/#000000e8`，需 token 化 |
| 8 | 窗口预览（假会话） | `.ds-window` `.ds-window-sidebar` `.ds-window-main` `.ds-chat` `.ds-trait-inline` | ⚠️ **改造** | 结构保留，内容换成**真实 INTJ 档案摘录**（现为 `SITE_DATA` 假数据：74/81/68/72/63） |
| 9 | 特色卡 | `.ds-feature-card` `.ds-feature-copy` `.ds-feature-media` | ✅ 可复刻 | 详情页板块卡可直接沿用 |
| 10 | 维度条 | `.ds-trait-row` `.ds-trait-track` `.ds-trait-fill` | ✅ 可复刻 | 测试结果页直接复用，数据换成 OEJTS 实测分 |
| 11 | 16 型图谱 | `.ds-type-map` `.ds-type-role` `.ds-type-chips` `.ds-type-chip` | ✅ 可复刻并升级 | **是类型总览页的现成骨架**：4 角色 × 4 型的 chips 直接放大成卡片网格 |
| 12 | Likert 量表 | `.ds-quiz` `.ds-quiz-progress` `.ds-likert` `.ds-likert-dot` | ❌ **必改** | 7 点 → 5 点；圆点尺寸阶梯 26/21/16/13 与双极色可留 |
| 13 | 代码/速查 | `.ds-quick-panel` `.ds-cmdline` `.ds-copy-btn` `.ds-codeblock` | ⚠️ 部分保留 | 方法论页可复用代码块与复制按钮；速查面板本身是给开发者看的，站点不用 |
| 14 | CTA 星团 | `.ds-cta-*` | ✅ 可复刻 | 用于"开始测试"与页脚上方 |
| 15 | 页脚 | `.ds-footer-*` | ⚠️ 改造 | 需补：内容来源与许可声明、非官方声明、"本测试不构成诊断" |
| 16 | 入场动画 | `.ds-enter` `.ds-hero-enter` | ✅ 可复刻 | 需在 `reduced-motion` 下整体关闭 |

**模板内必须清掉的假数据**（实测统计）：`SITE_DATA` 的 INTJ-A 假分数、"Question 12 / 60"、"约 12 分钟"、Hero 假会话；全文"示例" 16 处、"待接入" 3 处、"占位" 2 处。P6 交付前需全站零命中（已列入验收自检）。

---

## 9. 可复刻 vs 必改（对照 `项目文档.md` R1）

| 项 | 处理 | 风险 |
|---|---|---|
| 配色 / 圆角 / 间距 / 玻璃 / 星云 | 原样复刻（补 §2.2 的 26 个新 token） | 低 |
| 字体 | 原样复刻（已本地化） | 低 |
| 字号 / 行高 / 字距 | **重建**为命名阶梯 | 中：视觉会有 ≤2px 的位移，属可接受微调 |
| 正文排版（p/ul/ol/blockquote/引文/pullquote） | **新增** | 中：这是"新增"不是"复刻"，验收需说明 |
| 导航锚点 | **改**为跨页相对链接 | 低 |
| 语言切换 | **删除** | 低 |
| Hero 假会话内容 | **替换**为真实档案 | 低 |
| Likert 7 点 | **重写**为 5 点 | 中：交互与配色可留，几何必须重算 |
| 浅色主题 | 只预留 token，不启用 | 低 |
| 5 类未覆盖页面 | **派生**（§10） | 高：这是本项目最大的"原创"部分，验收单独确认 |

---

## 10. 模板未覆盖 → 派生规格（P3 线框时逐页确认）

### 10.1 类型详情页（×16）
- **结构**：Hero 变体（类型代码大字 + 英文名 + 中文名 + 昵称 + 4 个字母 chip + 角色徽标）→ 双栏（左锚点侧栏 sticky / 右长文）→ 板块 8 个（Overview / Strengths & Weaknesses / Romantic Relationships / Friendships / Parenthood / Career Path / Workplace / Conclusion）→ 底部"上一型 / 下一型"。
- **复用**：`.ds-container`、`.ds-text-*`、`.ds-feature-card`（板块卡）、角色色 token。
- **必须新增**：长文排版（§3.4 四项缺陷）、锚点侧栏（模板有 `.ds-sidebar` 类但那是窗口内的假侧栏，需重做）、板块标题层级、引文块。
- **中文策略（D10-a）**：板块标题双语；每个板块顶部一段中文引言（存档 `intro_zh` 已有）+ 中文要点列表；正文英文原文。中文引言需明确标注"本项目译文"。

### 10.2 类型总览页
- **结构**：4 个角色分组（analysts / diplomats / sentinels / explorers），每组 4 张卡片（代号色描边 + 类型码 + 英文名 + 中文名 + 一句 tagline）。
- **复用**：`.ds-type-map` / `.ds-type-role` / `.ds-type-chips` 直接升级为网格。
- **新增**：卡片 hover 态（模板 chips 是静态的）、角色分组标题、计数。

### 10.3 测试页
- **结构**：进度条 + 32 题分页（每页 4–8 题）+ 5 点量表 + 提交 → 结果卡（四维分数条 + 类型码 + 跳转详情页）。
- **复用**：`.ds-trait-row/track/fill`、`.ds-quiz-progress`、圆点尺寸阶梯。
- **必改**：7 点 → 5 点（直径阶梯重算）；选项文案用 OEJTS 官方 5 档；计分按题库四个方程（中点 24，区间 8–40）。
- **技术约束**：纯前端静态，**禁止运行时 `fetch()`** → 32 题数据必须内联进 HTML 或作为同目录 JS 变量（题库 JSON 在构建期注入）。

### 10.4 方法论页
- **结构**：长文（MBTI 来源、四维解释、本测试的局限、计分说明、参考来源）。
- **复用**：`.ds-codeblock`（展示计分方程）、`.ds-text-*`。
- **新增**：文章级排版（同 10.1）、目录锚点。

### 10.5 404
- 极简居中：大号类型码风格的"404" + 一句说明 + 返回首页按钮。复用按钮与容器即可，无新增组件。

---

## 11. 无障碍审计

**已经做对的**：语义标签 `header/nav/main/footer`；`lang` 属性；量表的 `radiogroup` + `aria-checked`；装饰元素 `aria-hidden`；`prefers-reduced-motion` 双端处理；`(hover:hover)` 保护。

**明确的缺口**：

| 缺口 | 实测 | 修法 |
|---|---|---|
| **`:focus` / `:focus-visible` 样式为 0** | 伪类统计里只有 hover×16、nth-child×3 | P4 全局加一条 2px `--ds-color-brand` 焦点环 + 2px offset，不裁切 |
| 对比度不达标 | 占位文字 **2.61**；`--role-analysts` **3.98**；INTJ 代号色同值 | 占位文字仅用于非必要提示；代号色限制在图形/大字（§2.3 硬规则） |
| `h1` 用 `<br/>` 分行 | 模板 H1 内含换行标签 | 派生页面用块级 `<span>`，读屏不乱读 |
| 无 skip link | 模板无"跳到主内容" | P4 加隐藏式 skip link |
| 决定按钮缺状态 | `.ds-locale-toggle` 无 `aria-pressed`（且将被删除） | — |

目标：Lighthouse Accessibility ≥ 95（`项目文档.md` §7 验收项）。

---

## 12. P4 token 化方案

### 12.1 文件结构（P4 只产出前两个，组件样式留到 P6）

```
build/assets/css/
  tokens.css      # 全部变量 + [data-theme="light"] 预留块（不启用）
  typography.css  # 字阶、行高、字距、正文排版（补齐 §3.4 四项缺陷）
```
字体：`build/assets/fonts/fonts.css` 已有，`tokens.css` 顶部 `@import` 或由页面并列 `<link>`（**并列 link 更稳，避免 `@import` 阻塞**）。

### 12.2 新增字阶（替代 15 档硬编码）

| token | 值 | 用途 |
|---|---|---|
| `--ds-text-xs` | 11px / 1.45 | 角标、微注 |
| `--ds-text-sm` | 12.5px / 1.55 | meta、标签 |
| `--ds-text-caption` | 13.5px / 1.6 | 说明文字 |
| `--ds-text-body` | 15px / 1.65 | 正文（详情页正文可提到 16px / 1.75） |
| `--ds-text-lead` | 19px / 1.6 | 板块引言 |
| `--ds-text-h3` | 20px / 1.4 | 小节标题 |
| `--ds-text-h2` | `clamp(26px, 3.4vw, 36px)` / 1.25 | 区块标题 |
| `--ds-text-h1` | `clamp(34px, 5vw, 44px)` / 1.15 | 页面主标题 |
| `--ds-text-mega` | `clamp(56px, 9vw, 96px)` / 1 | 类型代码大字（新增，仅详情页 Hero） |

字距：`--ds-tracking-tight: -.02em`、`--ds-tracking-snug: -.01em`、`--ds-tracking-wide: .14em`、`--ds-tracking-wider: .22em`。
行高：只用上面每档内置值，不再单独出 token（避免二维组合爆炸）。

### 12.3 新增动效 token

`--ds-dur-fast: .2s`、`--ds-dur-base: .32s`、`--ds-dur-enter: .9s`、`--ds-ease: cubic-bezier(.22,.61,.36,1)`、`--ds-ease-linear: linear`。

### 12.4 26 种字面量 → token 命名（同 §2.2 表）

统一前缀 `--ds-`；星云色独立成组 `--ds-nebula-*`（只允许出现在背景层）；交通灯与窗口拟物加注释"仅 Hero 预览窗使用"。

### 12.5 浅色预留（不启用）

`[data-theme="light"]` 块只覆盖 12 个关键变量（`bg-page`、4 个 `bg-surface`、4 个文字色、3 个 border），值取同色相反推。**本期不加切换按钮、不做浅色验收**；只保证系统 `prefers-color-scheme: light` 下不破版（即 `body` 不跟随系统自动变色，因为 token 只挂在 `[data-theme]` 上）。

---

## 13. P3 线框时需要一并拍板的三件事（不阻塞 P2）

1. **详情页正文规格**：`16px / 1.75 / 单栏 68ch` 还是沿用模板的 `15px / 1.65 / 容器全宽`？我推荐前者（英文长文可读性明显更好），代价是与首页正文略有差异。
2. **16 型代号色**：采用 §2.3 的"同角色 4 档明度"（推荐，列表页可扫读），还是四型同色、只靠类型码区分？
3. **详情页锚点侧栏在移动端**：折叠成顶部横向滚动 chips（推荐，零 JS），还是底部抽屉（需 JS）？

---

## 附：P2 自检清单

| 验收项（`项目文档.md` §7 P2） | 结果 |
|---|---|
| 产出 `design-audit.md`，含色板 / 字体 / 间距 / 圆角阴影 / 动效曲线 / 组件清单 | ✅ 第 2–8 节 |
| 明确"可复刻 / 必改"两栏 | ✅ 第 9 节 |
| 模板未覆盖页面的派生规则写清 | ✅ 第 10 节 |
| 无外部依赖（字体本地化 + 许可） | ✅ 第 3.5 节，8 文件 / 0.22 MB / OFL |
| 此阶段不写任何 CSS | ✅ 本文件零代码块 |
