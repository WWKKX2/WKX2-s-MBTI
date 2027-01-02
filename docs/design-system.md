# 设计系统（P4）

> **给 agent 的读法（2026-12-26）**：本文是 P4（2026-12-12）起的设计依据与当时实测记录，文中 164 / 225 等数字是历史快照；当前规范由 `python build/check_css.py` 与 `python build/check_repo.py --only css` 执行，当前数字用 `python build/check_repo.py --facts`。

- 依据：`design-audit.md`（P2 实测）、`wireframe.md`（P3 定稿，含用户改选的「一题一屏」）
- 产物：`build/assets/css/tokens.css`、`build/assets/css/typography.css`、`build/check_css.py`
- 自检命令：`python build\check_css.py`（退出码 0 = 全通过）
- 日期：2026-12-12

---

## 1. 变量总账：164 个（模板 57 + 新增 107）

脚本实测：模板原有 57 个变量**一个没丢**，新增 107 个。

| 类别 | 数量 | 内容 |
|---|---|---|
| 模板原样保留 | 57 | 33 颜色（含 4 角色色）+ 6 圆角 + 12 间距 + 1 模糊 + 1 阴影 + 4 字体栈 |
| 新增 · 16 型代号色 | 16 | `--type-intj` … `--type-esfp` |
| 新增 · 字面量派生色与语义色 | 28 | 见第 2 节 |
| 新增 · 字阶与排版 | 30 | 10 字号 + 10 行高 + 6 字距 + 4 字重 |
| 新增 · 动效 | 8 | 4 时长 + 2 缓动 + 2 入场参数 |
| 新增 · 布局与层级 | 17 | 容器 3 档、顶栏 2 档、侧栏 2 档、阅读栏、题卡、留白 2 档、操作条、触点、z-index 4 档 |
| 新增 · 组件私有圆角与窗口阴影 | 5 | 18/14/9/5px 圆角 + 预览窗投影 |
| 新增 · 焦点环 | 3 | 颜色、宽度、偏移 |
| **合计** | **164** | |

---

## 2. 新增的 28 个颜色 token（按实际语境命名，不编号堆砌）

模板规则体里有 92 处字面量颜色。其中 51 处只是把已有 token 的值又写了一遍（P6 直接换 `var()`，零视觉变化）；剩下的按用途命名如下：

| token | 值 | 原字面量出现 | 语境 |
|---|---|---|---|
| `--ds-color-absolute-black` | `#000` | 6 | 遮罩、描边、打印黑 |
| `--ds-color-mask-strong` | `#000000fc` | 2 | Hero 遮罩上段 |
| `--ds-color-mask-soft` | `#000000e8` | 2 | Hero 遮罩下段 |
| `--ds-nebula-1` … `-7` | `#0a0f1a` `#0d1524` `#1a3870` `#274a75` `#2d5f9e` `#35618f` `#4a8ac4` | 12 | 星云光斑，深→亮 7 阶，**只允许出现在背景层** |
| `--ds-color-nebula-halo` | `rgba(120,160,220,.25)` | 1 | 星云顶部光晕 |
| `--ds-color-brand-light` | `#8fb4ff` | 2 | 维度条渐变末端 |
| `--ds-color-text-brand` | `#f9fafb` | 2 | 品牌字与徽标字（比纯白略暖，18.95:1） |
| `--ds-window-bg` / `--ds-window-main-bg` / `--ds-window-sidebar-bg` | `#101012` / `#0d0d0f` / `hsla(0,0%,100%,.045)` | 3 | Hero 预览窗拟物，仅首页 |
| `--ds-shadow-window` | `rgba(0,0,0,.55)` | 1 | 预览窗大投影 |
| `--ds-traffic-red` / `-yellow` / `-green` | `#ff5f57` / `#febc2e` / `#28c840` | 3 | 预览窗交通灯 |
| `--ds-code-string` / `--ds-code-number` / `--ds-code-key` | `#7fd6a4` / `#e4ae3a` / `var(--ds-color-brand-light)` | 3 | 方法论页计分方程高亮 |
| `--ds-color-grid-line` | `hsla(0,0%,100%,.035)` | 2 | CTA 网格线 |
| `--ds-color-bg-header-scrolled` | `hsla(0,0%,100%,.14)` | 1 | 顶栏滚动态底 |
| `--ds-color-border-chip` | `hsla(0,0%,100%,.35)` | 1 | 品牌徽标描边 |
| `--ds-color-text-badge` | `hsla(0,0%,100%,.52)` | 1 | 小徽标文字（**值已上调，见第 4 节**） |
| `--role-analysts-ink` | `#9674a6` | — | 分析家组小字兜底（5.04:1） |
| `--prose-accent` | `var(--ds-color-brand)` | — | 长文强调色，详情页按角色注入 |

> P2 报告里写「26 种需新增」，实际落地是 **28 个新 token 覆盖 25 种字面量**：`--ds-code-key` 复用品牌浅色、`--ds-code-number` 与探险家角色色同值但语义独立，另加 `--role-analysts-ink` 与 `--prose-accent` 两个派生语义色；还有 1 种（`rgba(0,0,0,.08)`，只用在 `.ds-locale-toggle-item`）**随语言切换控件删除而消失**，不再需要 token。

---

## 3. 字阶：15 档硬编码 → 10 档命名

| token | 字号 | 行高 | 用途 |
|---|---|---|---|
| `--ds-text-xs` | 11px | 1.45 | 角标、微注、全大写小标签 |
| `--ds-text-sm` | 12.5px | 1.55 | meta、等宽序号 |
| `--ds-text-caption` | 13.5px | 1.6 | 说明文字 |
| `--ds-text-body` | 15px | 1.65 | 常规正文（首页、卡片、导语） |
| `--ds-text-prose` | **16px** | **1.75** | 详情页与方法论长文（P3 定稿） |
| `--ds-text-lead` | 19px | 1.6 | 板块引言、引语 |
| `--ds-text-h3` | 20px | 1.4 | 小节标题 |
| `--ds-text-h2` | `clamp(26px,3.4vw,36px)` | 1.25 | 区块标题 |
| `--ds-text-h1` | `clamp(34px,5vw,44px)` | 1.15 | 页面主标题 |
| `--ds-text-mega` | `clamp(56px,9vw,96px)` | 1 | 类型代码大字（仅详情页 Hero） |

模板原来 10–14px 区间挤了 8 档（级差 0.5–1px），现收敛为 4 档。字距 6 档、字重 4 档（补 700 供 `<strong>`）。

---

## 4. 对模板的唯一一处取值修改

| token | 模板原值 | 现值 | 原因 |
|---|---|---|---|
| `--ds-color-text-badge` | `hsla(0,0%,100%,.45)` | `hsla(0,0%,100%,.52)` | 原值实测 **4.48:1**，差 0.02 未过 WCAG AA；上调后 **5.66:1**。视觉差异约 2 个灰阶，肉眼几乎不可辨 |

其余 56 个模板变量**值完全未动**。这是刻意的：P2 定的口径是"可复刻的原样复刻"，只有无障碍硬伤才改。

---

## 5. 16 型代号色（已写入 tokens.css）

同角色内按「向白混合 0% / 8% / 16% / 24%」拉开明度，色相饱和度不动。

| 角色 | ① | ② | ③ | ④ |
|---|---|---|---|---|
| 分析家 | INTJ `#88619a` (3.98) | INTP `#926ea2` (4.69) | ENTJ `#9b7aaa` (5.43) | ENTP `#a587b2` (6.32) |
| 外交家 | INFJ `#33a474` (6.32) | INFP `#43ab7f` (6.95) | ENFJ `#54b38a` (7.72) | ENFP `#64ba95` (8.48) |
| 守护者 | ISTJ `#4298b4` (6.02) | ISFJ `#51a0ba` (6.68) | ESTJ `#60a8c0` (7.41) | ESFJ `#6fb1c6` (8.28) |
| 探险家 | ISTP `#e4ae3a` (9.82) | ISFP `#e6b44a` (10.36) | ESTP `#e8bb5a` (11.02) | ESFP `#eac169` (11.62) |

**硬规则**：代号色用于描边、圆点、色块、≥18px 标题；**≤14px 的类型码文字一律用白色**。INTJ 是唯一不达 4.5 的（3.98），需要着色小字时用 `--role-analysts-ink`（5.04）。

### 5.1 八维功能色（2026-12-19 新增）

`--ds-fn-ni #88619a`(3.98 ⚠ 仅图形/大字/描边) · `--ds-fn-ne #a587b2`(6.32) · `--ds-fn-si #4298b4`(6.02) · `--ds-fn-se #6fb1c6`(8.28) · `--ds-fn-ti #e4ae3a`(9.82) · `--ds-fn-te #eac169`(11.62) · `--ds-fn-fi #33a474`(6.32) · `--ds-fn-fe #64ba95`(8.48)。四组功能族沿用角色色系（N 紫 / S 蓝 / T 金 / F 绿），**内倾取深档、外倾取浅档**；规则与类型代号色一致：只用于描边、功能图形与 ≥18px 的大号功能码，小字用正文色。`tokens.css` 合计 195 个 token。

---

## 6. typography.css 补了什么

模板的四项排版缺陷（P2 §3.4）逐条修掉：

| 缺陷 | 修法 |
|---|---|
| 全局 `p{margin:0}`，长文粘成一坨 | `.prose > * + *` 给 24px 块距，`p + p` 给 16px |
| `ul,ol{list-style:none}`，列表变裸行 | `.prose ul{list-style:disc}` / `ol{decimal}`，左内边距 24px，`::marker` 用描述色 |
| 无引用块样式 | `blockquote` 左 2px 描边 + 19px 斜体 + `cite` 署名（存档 25 处）；`.pullquote` 角色色左条 + 三级面底（存档 184 处） |
| 无阅读栏宽度 | `.prose{max-width:var(--ds-measure)}` = 68ch，靠左不居中 |

另外补齐模板**完全没有**的无障碍基础设施：

- `:focus-visible` 2px 品牌色焦点环 + 2px 偏移（模板 0 条焦点样式）
- `.skip-link` 跳到主内容（键盘 Tab 首项）
- `.visually-hidden` 供读屏专用文本
- `::selection` 品牌色选中态
- `prefers-reduced-motion` 全局降级
- `@media print` 长文黑白可读（详情页打印即一份档案）

存档只有 5 种内容块（p 770 / h2 253 / pullquote 184 / list 32 / quote 25），`.prose` 已全覆盖，P6 渲染器只需 5 个分支。

---

## 7. 主题策略

- 变量默认即暗色，写在 `:root`。**不使用 `prefers-color-scheme`**，因此系统切浅色时站点不会变色、不会破版。
- 文件末尾保留 `[data-theme="light"]` 覆盖块，**整块注释掉、未启用**，也没有任何切换控件。将来接入只需解注释 + 加一个属性。
- 这比 P3 线框里写的「token 只挂 `[data-theme="dark"]`」更简单，效果等价（系统浅色同样不影响），已在此说明偏差。

---

## 8. 自检结果（`python build\check_css.py`）

| 检查项 | 结果 |
|---|---|
| 变量数 ≥ 模板原有 57 | ✅ 164（原有 57 个零丢失） |
| tokens.css 之外零硬编码颜色 | ✅ typography.css 0 处 |
| 全部 CSS 无 http(s) 外链 | ✅ tokens / typography / fonts 三个文件均干净 |
| 全部 CSS 无前导 `/` 绝对路径 | ✅ |
| 全部 CSS 无 `@import` | ✅（字体用并列 `<link>` 引入） |
| 146 处 `var()` 引用全部可解析 | ✅ |
| 正文级文字色对比度 ≥ 4.5 | ✅ 主文字 19.80 / 次级 12.58 / 描述 5.29 / 品牌字 18.95 / 徽标 5.66 / 品牌蓝 7.13 / 浅蓝 9.56 / 代码绿 11.37 |
| 16 型代号色对比度 | ✅ 15 个 ≥4.5；INTJ 3.98 已按规则限制用途（脚本列为提示而非失败） |
| fonts.css 引用的 8 个 woff2 全部在磁盘 | ✅ 20 条声明 / 8 个文件 |

脚本退出码 **0**。

---

## 9. 已知限制

1. **占位文字色 2.61:1 不达标**，保留模板原值，但只允许用于输入框 placeholder 这类非必要提示，不得承载正文。本站没有输入框，实际不会用到。
2. **组件 CSS 尚未写**（P6 的事）。本阶段只交付变量与文字排版，页面上还看不到卡片、按钮、量表的外观。
3. **字阶收敛会带来 ≤2px 的版面位移**，属 P2 已声明的可接受微调。
4. `--ds-color-brand-deep` 名字与值不符（值是 `#fff`），是模板原命名。**保留不改**，避免破坏与模板的对应关系；使用时按注释理解。

---

## 10. 2026-12-19 主题深化：「心灵星图 / Psyche Atlas」

- 目标：让站点从通用暗色星空升级为贴合 MBTI / 荣格分析心理学的视觉气质——深夜靛蓝底、紫罗兰星云、哑金星盘细线、星盘曼陀罗与带光晕的玻璃卡片。
- 文件结构：`tokens.css` 追加 30 个主题 token（总数 225，颜色 79）；新增 `theme.css`（约 40 KB，全部颜色引用 `--ds-*`，0 处硬编码颜色），在 `components.css` 之后加载做主题化覆盖（结尾处按钮/开始选项不覆盖，沿用原扁平样式）；`check_css.py` 自动纳入校验。
- 视觉语汇：
  - 背景：`head()` 注入 `.psyche-bg`（极光 + 240s 慢转 8 节点曼陀罗 SVG + 星尘颗粒），与既有星图 canvas / 光斑叠加；`prefers-reduced-motion` 与 `@media print` 下降级。
  - 字体：新增 `--ds-font-serif`（Georgia / Times / Songti 栈），只用于英文眉题、题记、卡片序数与金色页脚小节标题；中文正文仍用无衬线。
  - 眉题：各页 `test-head` 增加 `page-eyebrow`（如 `JUNGIAN FUNCTIONS · 认知功能图谱`），类型页增加 `ARCHETYPE PROFILE · 类型档案`。
  - 首页：Hero 标题双行分层与紫→蓝→金渐变、`原型 · 潜意识 · 个体化` 题记、预览窗加功能栈四枚胶囊与轨道环、`.window-title` 改 `psyche atlas / type 01`。Hero 背景 `.hero-bg` 使用多段 `mask-image` 渐隐（不透明到 48%，66% / 81% / 92% 逐级衰减，100% 全透明），`.hero-mask` 底部不再铺不透明底色，星野在底部约一半高度柔化融入下方连续的固定星图背景，消除与下一板块的拼接硬边。
- 按钮：**保持美化前的扁平样式**——主按钮为纯白胶囊（`--ds-btn-primary-bg` + 深色文字），次按钮为深色半透明胶囊 + 细边框，开始卡的版本选项同样平直；不使用蓝紫渐变、珐琅描边或主题光晕（用户确认扁平观感更好）。
  - 卡片：类型卡 / 功能卡按 `--card-accent` / `--fn-color` 染顶部渐变线、径向光晕与序号衬线水印；功能图标加圆形轨道光晕；角色分组线与计数改为角色色 + 哑金；四维与姊妹对照行改独立玻璃条。
  - 页面：类型详情 Hero 大字渐变 + 图标同心环（实线 + 虚线）；测试与八维测试的 `.test-note` 改左侧金线手记样式，`.start-card` 加顶部星标与径向光，选项改玻璃/渐变卡，`scale` 选中点改发光星体；题库、方法论、页脚同步换肤。
- 验证：`build.py` 8 项自检全过（24 页、外链 0、死链 0 / 1905 条）；`check_css.py` 225 token、硬编码色 0、2033 处 `var()` 全解析；Chromium 1440 / 390 宽九页截图目检无溢出、控制台 0 报错，旧 `cdp_verify.js` 与 `cdp_verify_jungian_bank.js` 回归全过。

---

## 11. 2026-12-19 亮色主题：「晨光纸页 / Morning Paper」

- 目标：不改默认暗色体验，新增一套可在顶栏一键切换的亮色视觉——暖象牙纸底（`#f5f2ea`）、深墨蓝文字（`#1d2136`）、深紫罗兰与古金点缀，与暗色「心灵星图」共享同一套版式与组件，不跟随系统 `prefers-color-scheme`（延续 D14 的显式切换思路，由 D24 取代）。
- Token：`tokens.css` 末尾启用完整 `[data-theme="light"]` 覆盖块（约 80 个浅色值，并入原有 225 个变量名，总数不变）：纸色底 / 近白玻璃面与边框、墨蓝主按钮 + 象牙白字、纸白玻璃次按钮 + 深字（保持扁平，无渐变）、墨色文字三级、浅色星云与光晕；16 型色、4 个角色色与 8 个八维功能色在亮底上整体压深一档（如 `--role-analysts #5f3f75`、`--role-diplomats #176b49`、`--role-sentinels #236b86`、`--role-explorers #7e5f12`），保证浅底小字对比；`[data-theme="light"]` 同时写 `color-scheme: light`。
- 视觉层：新增 `build/assets/css/light.css`（约 4 KB，0 硬编码颜色，加载在 `theme.css` 之后）：亮色下隐藏白色星点 canvas、暗色星尘与颗粒；首页 Hero 的暗色银河图 `display:none`，改为日光纸页渐变天光（保留 `.hero-bg` 底部多段 `mask-image` 羽化，与下方纸面无缝衔接）；`.hero-mask` 去掉左侧暗雾，标题去掉暗底阴影；星盘曼陀罗降权；卡片 / 功能条 / 测试卡阴影收轻；量表选中星体改为深墨紫珠；顶栏新增 36px 圆按钮 `.theme-toggle`（太阳 / 月亮双 SVG 按主题切换显隐）。
- 切换逻辑：`build.py` 在 `<head>` 内联脚本中先读 `localStorage['wkx2mbti.theme']`（`light` / `dark`，缺省 `dark`）写 `<html data-theme>` 再加载样式防闪烁；`site.js` 末尾绑定 `[data-theme-toggle]` 点击切换、写入存储、同步 `aria-label` / `title` / `aria-pressed` 与 `<meta name="color-scheme">`，并监听 `storage` 事件做跨标签页同步。
- 验证：`check_css.py` 全过（225 token、5 份 CSS 0 硬编码色、2049 处 `var()` 全解析）；`build.py` 8 项自检通过（24 页、死链 0 / 1929 条、HTML 1680.8 KB + 资源 1310.4 KB = 2.92 MB / 82 文件）；Chromium CDP 1440 / 390 亮色与暗色各九页截图无溢出、控制台 0 报错；`cdp_theme_verify.js` 17 项全过（默认暗色、点击切亮、localStorage、刷新保持、跨页保持、meta 同步、切回暗色）；旧 `cdp_verify.js` 与 `cdp_verify_jungian_bank.js` 回归 `errors=[]`；`build.bat` 重建 `MBTI-16.exe` 10,397,696 字节（9.92 MB），`dist` 与 `pack/dist` 82 文件哈希 0 差异。

---

## 12. 2027-01-02 首页滚动叙事：「心灵剖面 / 四象星盘 / 八维星廊」

- 目标：在既有「心灵星图 / 晨光纸页」双主题之上给首页加三段滚动叙事（参考 skill `scroll-motion-web` 的 03 视差 / 05 滚动吸附 / 06 横向滚动配方），不新增页面、不新增 token、不引外部依赖。样式集中在新增的 `build/assets/css/scroll.css`（第 7 份 CSS，合并进 `app.min.css`）。
- ① 视差「心灵剖面」（`.px`）：240vh 舞台 + `sticky 100svh`。天空渐变 → 星点 SVG → 月轮光晕（`.px-halo`）→ 星座虚线 → 漂浮的八维代号 → 四层山脊（远 70svh / 中 75svh / 近 79svh / 前 84svh，`bottom:-360px` 出血）→ 暗角 → 文案 → 右上深度环 HUD → 滚动提示。视觉语汇延续站点的「星图 + 山脊 + 观星台」：观星台坐在中景山脊上、望向右上方的月轮；四层山脊配色用 `color-mix` 从 `--ds-ink-*` / `--ds-accent-*`（2027-01-02 由 `--ds-violet-*` 更名）混出（暗色由远到近渐深，亮色由远到近渐青瓷），每条山脊描 `--px-rim` 细线。位移只走 `translate3d`，`[data-theme="light"] .px` 单独一组 `--px-*` 值。
- ② 滚动吸附「四象星盘」（`.snap-shell` / `.snap-slide`）：每屏 100svh，左侧描边大号 + 角色眉题 + 角色名 / 英文 / 说明 / 主导功能胶囊 / 入口按钮，右侧 2×2 类型卡；背景是角色色 `.snap-slide::before/::after` 大环与水印几何（复用 `glyph()`），卡片沿用 `[data-stagger]` 入场。吸附只在桌面（≥980px、no-preference）开整页 `y proximity`，右侧 `.sn-dots` 圆点胶囊（激活项展开角色名）与 `IntersectionObserver` 联动。
- ③ 横向「八维星廊」（`.hs` / `.hs-card`）：钉住舞台里的横向轨道，intro 卡 → 8 张功能卡（`--fn-color` 染图标 / 顶线 / 关键词胶囊；第 4 / 8 张曾为强调着色卡 `.hs-card-tint`，2027-01-02 全局换色时已取消，8 张统一为同款玻璃卡，见 §13）→ 收尾 CTA 卡；底部 `01 / 08` 编号与 `scaleX` 进度条。默认是原生 `overflow-x:auto` 横滑带 x-mandatory snap，只有 ≥761px 且 no-preference 才由 JS 接管成 `translate3d` 钉住横移。
- 降级：`@media (max-width:760px)` 缩小山体 / 收文案贴底 / 隐藏 HUD；`@media (prefers-reduced-motion: reduce)` 全部改静态版式、清 `transform`；`@media print` 隐藏舞台装饰、三段还原为纯文字流。

---

## 13. 2027-01-02 全局换色：「墨青极夜 · 青瓷星辉 · 鎏金细线」

- 目标：用户反馈八维星廊两张卡「配色串了」，要求先与其余卡统一，再「整体网页的配色以你的审美重写一下，美化」。全站弃用初版「靛紫 + 藏蓝 + 哑金」，重写为更安静的**深墨青极夜 + 青瓷 + 鎏金细线**；亮色对应**暖纸 + 松烟墨 + 青瓷古金**。变量总数仍 229，颜色仍只在 `tokens.css`。
- Token 改名（语义中性，1:1 换名不增减）：`--ds-violet-500/400/300` → `--ds-accent-500/400/300`；`--ds-psyche-glow-violet` → `--ds-psyche-glow-accent`。`--ds-azure-400` / `--ds-teal-400` / `--ds-gold-400` / `--ds-rose-400` 保留原名（色相名仍准确）。
- 暗色「心灵星图」新色板：`--ds-ink-0..3` = `#060d10 / #0a1519 / #102229 / #17323b`；`--ds-accent-500/400/300` = `#4ebfb0 / #7bd7c9 / #b2ede3`；`azure-400 #8cc3e2`、`teal-400 #72d2b0`、`gold-400 #e0b774`、`rose-400 #d996a7`；正文暖象牙 `#f4f0e6`（17.20:1），secondary / description（5.63:1）/ placeholder（2.63:1 仅占位）同色相透明度；玻璃面与描边取墨青底 + 薄荷白细线 `rgba(123,215,201,.16/.32)`；发光取青瓷 / 月蓝 / 鎏金三档。角色 / 16 型 / 八维色保留「紫 / 翠 / 青 / 琥珀」内容分组，按新底重定值（暗色下 16 型色全部 ≥ 5.7:1）。
- 亮色「晨光纸页」新色板：暖纸底 `#f4f0e5`、松烟墨字 `#1e2a2a`（12.99:1）、青瓷品牌 `#1e6e65`（5.31:1）、`brand-light #1a5f57`、focus `#1c6d64`；主按钮深松烟 `#1f3a36` + 暖白字；星云洗色改淡青瓷 / 淡赭石；16 型 / 八维色压深一档（`#5b4478` 紫、`#1e6a55` 翠、`#23607f` 青、`#7a5a18` 琥珀）。
- 星野底图与 Hero 粒子：`.hero-bg-img` 滤镜改 `saturate(118%) hue-rotate(-46deg) brightness(.86)`，把蓝紫银河转到青绿与墨青底同源（亮色仍隐藏底图走渐变天光）；`site.js` `readColors()` 粒子渐变改读 `--ds-accent-300 → --ds-azure-400 → --ds-gold-400` 并更新回退 RGB。
- 星廊统一：删掉 `build.py` 的 `tint` 注入与 `scroll.css` 的 `.hs-card-tint` 规则，Se / Fe 与其他 6 张共用 `.hs-card`。
- 验证：`check_css.py` 全过（229 token、7 CSS 0 硬编码色、3239 处 `var()` 全解析；亮色品牌 / 品牌浅色 / analysts-ink / code-string 对比度均 ≥ 4.5，16 型色里 ENTP/ENFJ/ENFP/ESFJ/ESTP/ESFP 6 个浅档 <4.5 仅记提示）；`check_repo.py` 40/40；`unittest` 22/22；`p15_probe.js` 25/25；暗 / 亮两主题 13 页无头截图目检（`recolor-shots/`，工作区临时目录）。

---

## 14. 2027-01-02 模块衔接过渡柔化：让滚动舞台从页面底纹里浮现

- 原则：页面底色不是单色而是固定的星图 / 纸面点阵层（`body` 固定渐变 + `.psyche-bg`）。模块边界不用边框线或实色面板去「切」，而是用 **alpha 蒙版渐隐**（透出底纹）或 **在盒内自然衰减到 0 的柔光**；不新增 token，不写颜色字面量。
- 视差舞台（`.px`）：去掉 `border-block`；`mask-image` 按 `--px-fade-top / --px-fade-bot` 上下渐隐整块舞台（默认 96 / 112px，`.js-motion .px` 170 / 190px，≤760px 64 / 88px，reduced-motion 64 / 72px，print 清蒙版）。钉住舞台 240vh 中只有进入与退出段落在视口内，所以中段画面完整，头尾像山雾一样融进背景；移动端 `.px-copy` 底距抬到 84px 让开底部蒙版。
- 滚动吸附（`.snap-slide::before`）：角色色光晕叠加顶 / 底各 16% 的 `mask-image`，四屏交接不出现色带台阶。
- 横向星廊（`.hs`）：取消 `border-block` 与实底 `linear-gradient` 面板；常态只留两团边缘归零的柔和径向光；`.hs.is-pinned` 用沿长盒分布的双侧柔光 + 上下各 `15vh` 的 `mask-image`（小于卡片垂直留白 19vh），进入 / 退出与页面底连续；亮色下卡片直接浮在暖纸点阵上，与其余区块一致。
- 页脚（`.site-footer`）：`margin-top: 0`、`border-top` 透明，底色 `transparent → ink-1` 缓沉；`::before` 由整宽硬线改为居中 `min(880px, 74%)` 两端渐隐的星平线（opacity .34 / 亮色 .42）。
- 验证：`p15_probe.js` 25/25；`seam_probe.js` 边界截图暗 / 亮复拍无硬边；`check_css.py` 229 token 0 硬编码色；`check_repo.py` 40/40；`unittest` 22/22。

---

## 15. 2027-01-02 视差舞台「心灵剖面」：雕版星图 / 观测手帖

- 气质基调：用户反馈首版（胶囊标签 / 模糊光球 / 渐变文字 / 玻璃气泡 / 流星）「AI 味重」，整章改为铜版星图与观测手帖的语汇——细线、刻度、衬线、账页，不用圆角卡片、发光、彩色渐变与英文小标题。
- 天空与星盘：`.px-sky` 只留三段墨色渐变 + 极淡暖金地平辉光；删除 `.px-shoot` 流星与关键帧；星点微闪放慢到 10s（opacity .82→1）。`.px-halo` 由发光球换为内联 SVG 细线星盘（`build.py::_px_astrolabe_svg`，viewBox 400×400）：同心细圆 r192 / 156 / 120、r92 虚线、十字准线、72 根刻度（每 5°，每 15° 加长）、160s 顺转弧环带北向三角、90s 逆转椭圆轨道带金色行星点、四角菱形星标、金色星核与金环；`transform-box: view-box` 绕圆心旋转；`color-mix(accent-300 36%)`，亮色同源。
- 山脊与等高线：`_px_ridge_svg` 在填充山体之后插入 3 条同形轮廓（`.px-contour`，下移 22 / 50 / 84px，opacity .42 / .3 / .2，1px 非缩放描边），建筑与松树由内层同色填充盖住不被线穿过；观星台窗灯去掉发光投影，仅 5.6s 呼吸。
- 排版：kicker 改纯中文「心灵剖面」（衬线、字距 .34em、金色、菱形前缀）；`.px-title` 用衬线 `clamp(32px, 4.2vw, 56px)`，第二行改纯色古金（去掉渐变文字）；章节眉题去掉英文，统一 `01 · 表层` / `02 · 中层` / `03 · 深层` / `04 · 原型`。
- 账页式章节（去卡片）：`.px-steps` 改为文字标签栏（底部细线，激活态金色文字 + `::after` 下划线 scaleX 0→1，0.45s，点按滚到 0.13 / 0.39 / 0.65 / 0.89 进度中心）。`01` 四轴为两列账页（无框、每行下细线、轴间细线，衬线字母 19px）；`02` 八功能为 8 列账页（上下细线 + 列间 inset 分隔线，点亮时字色取 `--fn-color` 并铺 6% 淡底，无边框无光晕）；`03` 功能栈为两行对照表（46px 标签列 + 4 列，槽位衬线 21px 功能色，阴影行整体压低，opacity .78 / .58）；`04` 角色为单列目录（细线分隔，名字前 5px 角色色菱形，悬浮 / 聚焦时名字、底线染角色色并浮出 `→`）。
- 八维星点：`.px-fn` 去掉胶囊边界、浮动动画与 hover 光晕，改为 5px 旋转 45° 的镂空菱形 + 衬线代号；点亮时菱形填 `--fn-color` 并带 3px 16% 淡晕；中文名改为无底色的细线注记（顶部 1px 功能色细线 + 衬线小字），仍绝对定位不挤动兄弟；错落仍用 nth-child margin-top，容器 top 14%、`data-x=64 / data-k=34`。
- 指针景深视差与降级：JS 不变——指针归一化 ±1 叠加 7.5%，halo ±30 / 22px、title ±4 / 3px，帧间隔指数缓动 `1-0.86^(dt/16.7)`，静止停表；`prefers-reduced-motion` 隐藏章节、恢复 `.px-lead`、星盘停转（`.px-astro-spin / .px-astro-orbit / .px-stars-svg / .px-window { animation: none }`）、隐藏 HUD 与步骤提示、舞台回落 `--px-h`；≤760px 各账页缩字号，星点一排 10.5px 隐藏注记，星盘 `right: 4%`；打印隐藏舞台装饰并还原导语。
