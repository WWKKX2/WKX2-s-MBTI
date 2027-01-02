# WKX2's MBTI · 项目文档

> **给 agent 的读法（2026-12-26）**：规则与当前真值已可执行化——`python build/check_repo.py`（38 条不变量，`--facts` 输出实测数字）是唯一真值来源；本文档是带日期的决策与实测台账，仅供按需追溯，不默认整读。入口见 `AGENTS.md`。

> 最后更新：2026-12-19
> 当前状态：**P0–P6 全部完成并交付，站点 24 页已在 `dist/` 跑通（零死链、零外部请求）；P6.6 的三轮插入需求（UI 动效增强、结果导出、测试历史）已全部落地并实测；P6.5 exe 封装已完成；2026-12-19 新增「荣格八维」模块（functions.html + 16 型功能栈 + 测试结果/报告/卡片同步）、「简版 32 / 完整版 82」双版本测试（新增 IPIP-50 公有领域题库、每次开始随机题序、历史 v2 兼容 v1）、「荣格八维测试」三档版本（长版 96 题 = 原创 48 + Keys2Cognition 48 中英对照；精简版 48 题原创；Caloz 原版 30 题）与「扩展题库」页 functions-bank.html（工作区 9 套 756 题，可切换与搜索，其中 K2C / Caloz 接入测试计分），`MBTI-16.exe` 随站点重建；2026-12-19 UI 深化为「心灵星图 / Psyche Atlas」主题（tokens 225 个 + theme.css：星盘曼陀罗背景、紫金配色、衬线徽标眉题、类型/功能卡光晕、测试星体量表与报告页同步换肤）；2026-12-19 追加亮色主题「晨光纸页 / Morning Paper」（`[data-theme="light"]` token + `light.css` + 顶栏切换按钮 + localStorage 持久化 + 首屏内联脚本防闪烁，暗色默认不变）；剩 P7 的 Lighthouse 与三档断点逐页复核。**
> 本文档只记录已确认的事实与已落地的决策，推测与未定项单独标注。除标注日期外，早期体积、行数、性能数字为 2026-12-12 19:10 的实测值；八维模块、三档八维测试与扩展题库数字为 2026-12-19 实测值（见 §12.9 / §12.11 / §12.12），题库扩充实测见 §12.10。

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
| D14 | 配色范围 | ~~**只做暗色**，不做浅色主题切换~~ → **由 D24 取代**：默认暗色，新增可切换亮色「晨光纸页」 | 原决定基于模板暗色系；2026-12-19 用户明确要求「加个亮色版本」 | ✅ 已落地（D24） |
| D15 | 动效实现 | GSAP 3.13.0 + ScrollTrigger 3.13.0，**本地 vendor 文件**（构建期从 jsdelivr 下载后随站点分发，运行时零请求），并写 `LICENSE-GSAP.txt` | 滚动叙事与 3D 倾斜用成熟库比手写稳；许可允许免费再分发 | ✅ 已定 |
| D16 | 测试历史存储 | 只写浏览器 `localStorage['wkx2mbti.history.v1']`，上限 20 条，回看用「当时的分数快照」而不是重算 | 无后端约束下的唯一选择；快照保证旧记录不随代码变化走样 | ✅ 已定 |
| D17 | 结果导出 | 结果页导出「单文件 HTML 报告」+「1080×1350 PNG 卡片」，全部在本机 Blob 生成 | 不引入任何服务端；两个文件足够覆盖"分享 / 存档 / 打印"三种需求 | ✅ 已定 |
| D18 | 荣格八维形态 | **单页长文 `functions.html`**（模型说明 + 8 个功能锚点章节 + 四对姊妹功能 + 16 型功能栈矩阵），不拆 8 个独立页；类型详情页在「中文导读」后插入 `#cog` 认知功能栈板块，并在页内芯片条加入「认知功能」入口 | 沿用 D11「单页长文 + 锚点侧栏」，页面数 21 → 22 | ✅ 已落地 |
| D19 | 八维与测试的关系 | **一期不做独立八维量表**：OEJTS 32 题只测四维，功能栈一律由四字母类型按通行理论推导，类型页/结果页/报告/卡片全部注明「非八维实测」 | 不新造未验证量表；标明推导边界 | ✅ 已落地（二期由 D21 扩展） |
| D20 | 八维内容与边界 | 全部中文文案原创（依据 C. G. Jung《心理类型》1921 + Grant/Brownsword 阳面栈 + Beebe 阴影命名，不摘抄第三方）；8 个自制几何 SVG（`currentColor`）；阳面顺序与阴影顺序按 `type_functions.json` 为唯一事实源 | 版权干净、来源可追溯；阴影各流派命名有差异，站内只用一套 | ✅ 已落地 |
| D21 | 八维自评（二期） | 新增独立页面 `functions-test.html` + 原创 48 题（`quiz/jungian8_items.json`：8 功能 × 6 题、正反各 3，一期不接入第三方题库）；作答不显示功能标签；个人中心化后按阳面栈权重 4/3/2/1 加权拟合 16 型，匹配指数 = clamp(50 + 25·fit, 0, 100)，展示前三与并列/低区分度提示；题序 Fisher–Yates 随机；历史键 `wkx2mbti.jungian8.v1`（20 条）；导出单文件 HTML 报告；页面数 22 → 23 | 用户明确要求补八维测试；使用原创题避免第三方版权与不可控计分；匹配指数明确标注非概率、未经信效度检验 | ✅ 已落地 2026-12-19（三期由 D22 扩展三档与题库） |
| D22 | 工作区题库接入（三期） | 按用户要求接入 `quiz/jungian-functions/`：① 长版 96 题 = 原创 48 + Keys2Cognition CPA 48（英文原题 + 本项目中文对照）；② 精简版 48 题 = 原创中文；③ Caloz 原版 30 题 = Michael Caloz 英文原版（前 24 题两两对比计功能分，第 25–30 题记录作答不计分）；另有 `functions-bank.html` 收录全部 9 套 756 题原站题面，可切换、搜索、显隐功能标签；其余 7 套未公开逐题标签 / 计分键，只读不计分。三档统一按 1–5 计分题标尺：stmt 正向 v / 反向 6−v，Caloz 对比 A 端 v / B 端 6−v；每功能 n 题（6 / 12 / 6），fit 与匹配指数公式不变；历史同一键 `wkx2mbti.jungian8.v1`，记录加 `mode` 字段并兼容旧 48 题记录；报告文件名带题量。页面数 23 → 24 | 用户明确要求「把工作区的题加进去」；只对有功能标签的题计分，不臆造其余 7 套标签；第三方题面非 MIT、仅个人非商业使用，页面与文档标明来源与算法非原站官方 | ✅ 已落地 2026-12-19 |
| D23 | UI 主题深化 | 新增「心灵星图 / Psyche Atlas」主题层：`tokens.css` 追加 30 个主题 token（共 225 个，颜色 79），新增 `theme.css` 在 `components.css` 之后覆盖；**按钮区不覆盖，保留美化前的扁平白 / 深色胶囊样式（用户确认）**；`head()` 注入 `.psyche-bg` 星盘曼陀罗 / 极光 / 星尘，原星图 canvas 与光斑保留；各页 `test-head` 加衬线中英眉题，类型页加 `ARCHETYPE PROFILE` 眉题；首页 Hero 双层渐变标题、题记、预览窗功能栈与轨道环，且 Hero 背景底部以多段 `mask-image` 羽化渐隐到透明（`.hero-mask` 去掉底部不透明底色），与下方星图背景无硬边拼接；类型 / 功能卡按各自色染顶线与光晕并加衬线序号；题库、方法论、页脚同步 | 用户要求「UI 进一步美化，更符合 MBTI / 荣格八维主题」、Hero 底部羽化，以及「按钮回到美化前扁平样式」；只动视觉层不改任何计分 / 题库 / 历史 / 导出逻辑；全站仍零外部请求 | ✅ 已落地 2026-12-19 |
| D24 | 亮色主题 | 新增「晨光纸页 / Morning Paper」亮色主题：`tokens.css` 启用完整 `[data-theme="light"]` 覆盖（约 80 个浅色值，225 个变量名不变；纸底 `#f5f2ea`、墨蓝字 `#1d2136`、16 型 / 角色 / 八维色压深一档、主按钮墨蓝底象牙白字仍保持扁平）；新增 `light.css`（加载在 `theme.css` 后）：隐藏星点 canvas / 星尘、Hero 暗色银河图替换为日光天光并保留底部羽化、阴影收轻、量表选中星体改深墨紫珠、`.theme-toggle` 太阳 / 月亮按钮；`build.py` `<head>` 内联脚本先读 `localStorage['wkx2mbti.theme']` 写 `data-theme` 防闪烁；`site.js` 绑定点击切换、同步 aria / `meta color-scheme` 并监听 `storage`；暗色为默认，不跟随系统 | 用户要求「加个亮色版本」；不改变任何计分 / 题库 / 历史 / 导出逻辑，全站仍零外部请求 | ✅ 已落地 2026-12-19 |

| D25 | exe 仿 macOS 标题栏（路线 A） | 只在 exe 宿主内（`pack/titlebar.go` + `pack/titlebar_inject.js`）实现：**Go 管窗口、网页层画红绿灯**。① Go 子类化 go-webview2 顶层窗口过程：`WM_NCCALCSIZE` 返回 0 去掉原生标题栏（普通态客户区=整窗）；`WM_NCCALCSIZE(wp≠0)` 在最大化时把客户区夹回在位显示器工作区（实测系统给的最大化窗口矩形比工作区四周各外扩 8px，不收会让内容压进任务栏 8px）；`WM_GETMINMAXINFO` 把最大化位置/尺寸设为工作区；`WM_ACTIVATE`/`WM_SIZE` 通知页面活动/最大化状态；圆角走双路径：Win11（build ≥ 22000，用 `ntdll!RtlGetVersion` 判定）把 `DWMWA_WINDOW_CORNER_PREFERENCE=2` 交给 DWM（自带抗锯齿，最大化自动去圆角）；Win10 等旧系统 DWM 不支持该属性，退回 `SetWindowRgn` + `CreateRoundRectRgn` 给窗口裁出圆角矩形区域（仿 macOS 半径 10 DIP，按窗口 DPI 缩放；`WM_SIZE` 实时重建、`WM_DPICHANGED` 重算、最大化为空区域、还原后重建、最小化保持），呈现真实圆角但边缘无抗锯齿；子类化后补 `SetWindowPos(SWP_FRAMECHANGED)` 触发重算。② `w.Init(titleBarScript)` 在 document 创建时注入 CSS/DOM/JS（不在 `dist/` 里，浏览器版 / GitHub Pages / 导出报告零影响）：38px 高固定标题栏 `#mac-titlebar`（`z-index:2147483000`、`--ds-psyche-header` 毛玻璃 `blur(24px) saturate(160%)`、底部 1px 主题边线）；左上红绿灯每颗 20px 热区 + 12px 圆，中心 x=20/40/60、y=19，颜色 `#ff5f57 / #febc2e / #28c840`，悬停整组浮现 × / − / ⤢ 符号（仅窗口活动时），失焦三圆变灰（暗 `#4c4e58` / 亮 `#d3cfc8`）且不出符号；居中 13px 标题「WKX2's MBTI｜十六型人格图谱」；`body` 让出 38px 并同步站内 sticky 顶栏、滚动进度条、TOC、锚点 `scroll-margin-top`、`.skip-link` 偏移；隐藏页面根滚动条（`html[data-mac="1"]{scrollbar-width:none}` + `::-webkit-scrollbar{width:0;height:0;display:none}`，仿 macOS 不占位不显示，滚轮 / 键盘 / 触控板仍可滚动，站内 `.table-scroll` 等横向容器保持原样）。③ 交互：三按钮 click 与标题栏空白 mousedown / 双击、窗口四边四角缩放热区（`EDGE = 10` px；2026-12-26 由 5px 按用户反馈放大）mousedown 都通过 `w.Bind("__wbWinCmd")` 回 Go（`Dispatch` 到 UI 线程）：`close→w.Destroy()`（沿用 D4）、`min/max→ShowWindow`、`drag` / `resize:<edge>` → `ReleaseCapture()` + `SendMessage(WM_NCLBUTTONDOWN, HTCAPTION / HT*)` 进入系统原生移动/缩放循环（保留 Aero Snap 与系统动画）；最大化时禁用边缘缩放；拖拽走 JS→Go 而不是父窗口 `WM_NCHITTEST`，因为 WebView2 子窗口铺满客户区、命中在子窗口；④ **激活态判定**（2026-12-26 修复，用户反馈「是否聚焦的判定似乎有时不是那么准」）：只认系统真值——主进程 `activeNow()`（`GetForegroundWindow()` 等于宿主，或 `GetAncestor(fg, GA_ROOT)` 等于宿主）+ `WM_ACTIVATE` 下发；页面 `window` 的 `focus` / `blur` 降级为兜底（仅主进程从未回话时才改状态）并每次都 `sendCmd('sync')` 请主进程重推系统真值；`mount()` 先取 `sessionStorage['wkx2mac.active']` 缓存（翻页瞬间不闪灰）再发 `sync`（站内翻页不触发新的 `WM_ACTIVATE`，必须主动要一次）；Go 侧 `syncState()` 重算激活 + 最大化并下发 `__macSetActive` / `__macSetZoomed`，`app.log` 记 `标题栏 WM_ACTIVATE` / `标题栏 sync` 行 | 用户要求「用 Go 写标题栏，高仿 macOS，左上红绿灯，仿到细节」，比较两条路线后选 A（纯 Go GDI 画要自己处理 DPI/缩放/合成，网页层可直接复用站点主题 token 与字体） | ✅ 已落地 2026-12-26（D25） |
| D26 | 页面转场 · 加载反馈（P13） | 多页静态站没有前端路由，翻页本是硬切 → 只在增强层做连续转场，不改导航语义、不发任何请求：① **离场**：`site.js` 以 `click` 委托捕获站内链接（仅 `e.isTrusted`、左键、无修饰键；放行 `download` / `target≠_self` / `data-no-transition` / 外链 / `mailto:` 等 / 同页锚点），`preventDefault` 后给 `<html>` 挂 `.pt-leaving`、懒创建星盘遮罩 `.pt-veil`（66px 外环 + 内虚线环反向转 + 中心脉动核 + 目的地标注「正在前往 · 十六型人格」，`type/*.html` 自动写「INTJ · 类型档案」），旧页 `main` / `.site-header` / `.site-footer` 淡出 + 上移 8px + 缩 0.992 + `blur(5px)`（`--ds-dur-leave: .26s`），300ms 后写 `sessionStorage['wkx2mbti.pt']=Date.now()` 再 `location.href` 跳转；② **到达**：`build.py` 的 `head()` 注入内联脚本 `PT_BOOT_SCRIPT`（2.5s 内的时间戳才生效并立即消费），首帧前给 `<html>` 挂 `.pt-boot`，`transitions.css` 用 `html.pt-boot::before`（不透明幕布 + 两层主题辉光，`pt-curtain` `.78s` 自动淡出）、`::after`（58px 旋转环 `pt-spin`）、`main` `pt-reveal` 渐清；全程 `pointer-events:none` 且纯 CSS `both` 终态为透明，`site.js` 失效也不挡内容；③ **加载反馈**：`site.js` 懒创建顶部 2px 加载条 `.pt-bar`（主题渐变 + 彗尾光点；exe 宿主贴标题栏下沿 `top: var(--wb-tb-h, 0px)`；`.pt-loading` 时滚动进度条临时让位），首次 / 外部进入按 `load` 事件走完（最少露脸 ~0.42s），到达页陪幕布走完（≥760ms）后淡出复位；④ **站内界面切换**（纯 CSS）：一题一屏 `.q.is-current` 步进 `pt-step-in`、开始卡 / 结果卡 `pt-result-in`、题库 `.jb-set` tab 切换 `pt-fade-in`；⑤ **降级**：`prefers-reduced-motion: reduce` 下 JS 不拦截（原生跳转）、CSS 全部关闭；打印隐藏；bfcache 后退 / 前进由 `pageshow(persisted)` 清掉残留状态与未触发的跳转定时器；`tokens.css` 新增 `--ds-dur-leave / --ds-dur-reveal / --ds-dur-boot / --ds-z-veil`（共 229 token）；`check_css.py` 的 `INLINE_VARS` 增列 exe 宿主变量 `--wb-tb-h` | 用户要求「优化界面间切换动画，有丝滑转场动画，可以加个加载的反馈动画」；保持多页静态架构与静默降级，不引入任何外部请求 | ✅ 已落地 2026-12-26 |
| D27 | 首屏 Hero 呼吸字体（P14） | 参考用户提供的 `01-living-type.html`「字仍在呼吸 · Living Type」，把首页 `.hero h1` 两行标题（十六型 / 人格图谱）做成粒子文字；只动增强层（`theme.css` + `site.js` 末尾 IIFE），不新建文件、不新增 token（仍 229）、不发任何请求：① **栅格化**：按两行真实 computed font / weight / size / letterSpacing 重画到离屏 canvas（textBaseline middle、textAlign left，坐标取 span 相对 h1 的 rect 并整体平移 (PAD,PAD)），取 alpha>120 的墨迹像素按字号换算浮点步长 `stepCss = clamp(1.05, fs*CFG.density*.0055, 3.2)`（94px 字号下 ≈2.03px、8px 笔画上约 4 个点）生成粒子，超过 `MAX_PARTS = 6000` 时步长放宽到 `sqrt(inkCss/6000)`；点半径 `clamp(.62, stepCss*.34, 1.35)`（≈0.69px，约步长 1/3），点间留缝；粒子带 `{hx,hy,x,y,vx,vy,seed,ease,r,hot,accent,g}`，入场从 ±22px 散点聚回；第二行按横向比例 t 分 8 档渐变色桶（violet→azure→gold，全部读 `--ds-violet-300 / --ds-azure-400 / --ds-gold-400 / --ds-color-text-primary`，主题切换重读）；② **参数（照用户给的参考页滑杆截图：密度 4 / 流场 0.0 / 拖尾 0.42 / 斥力 1.0）**：`CFG = {density:4, flow:0, trail:.42, force:1}`；弹簧回家 `(hx-x)*.024` + 阻尼 `.865^dt`，`tick` 把一帧拆成 `ceil(dt)` 个 ≤1 帧的子步（总上限 10 帧 ≈167ms），低帧率下物理仍按真实时间推进、不变慢动作；流场 `flowAmp = CFG.flow ? (.048+.09*breath²)*CFG.flow : 0`（flow=0 → 静置时粒子安静待在笔画上成干净点阵，只有整体明暗约 10s 呼吸）；指针斥力半径 132px（`innerWidth<640` 时 96）平方衰减 ×2.35×force；点击脉冲半径 `min(PAD-12, min(260, max(180, innerWidth*.22)))`（外扩 PAD 桌面 250 / 小屏 150，金环整圈装得下、不被画布边框裁掉）强度 `(1-d/R)*9*force` + 扩散金环 `.75s` 缓出（≤4 道）；闪金用「余温」`hot`（速度 >2.3px/帧 时刷新 .14s、之后冷却），低帧率下不会因为速度在子步里衰减而丢闪金；速度 >3 半径 ×1.25；③ **绘制**：透明画布 `.hero-particle` 四边比标题外扩 PAD（桌面 250 / 小屏 150，内联 `left/top = -PAD`、`width/height = OW/OH`，`.hero-particle` 设 `left/top:0; right/bottom:auto; max-width:none` 盖掉 `typography.css` 的 `canvas{max-width:100%}`），每帧用 `destination-out` 以 `rgba(0,0,0,CFG.trail)` 擦淡上一帧（拖尾），暗色 `globalCompositeOperation='lighter'` 叠发光 / 亮色 `'source-over'` 深墨，Path2D 分桶批绘（ink / 8 档 grad / hot）；绘制 alpha 暗色 ink .34 / grad .36 / hot .40、亮色 .55 / .60 / .62，均 × 整体明暗 `pulse=.86+.14*sin(t*.62+.5)`（暗色 lighter 稳态 ≈ alpha÷trail ≈ 0.81）；金环 `.55*(1-k)`、线宽 `1.4*(1-k)+.3`；`localXY` 按画布自身 OW×OH 换算指针坐标；dpr 上限 2；④ **外观**（`theme.css`）：`.hero h1.is-breath-type` 让两行 DOM 文字 `color / -webkit-text-fill-color` 透明、撤掉第二行渐变背景（DOM 文本仍在，读屏 / 无 JS 语义不动），`::before` 加紫金呼吸光晕 `hb-aura 9s ease-in-out infinite alternate`（`--ds-psyche-glow-violet` + `--ds-psyche-glow-gold`），reduced-motion 关光晕；⑤ **生命周期**：IntersectionObserver（rootMargin 80px）滚出视口停 rAF、`visibilitychange` 后台暂停、ResizeObserver 180ms 防抖重建、MutationObserver(`data-theme`) 重算颜色、`document.fonts.ready` 重建、`reducedMQ` 变化时 destroy / setup；⑥ **降级**：`prefers-reduced-motion` / 无 JS / 无 canvas 2D → 原样文字（第一行实色、第二行渐变）+ 无画布；打印隐藏画布与光晕并恢复黑色文字 | 用户要求「把 hero 标题美化，加上呼吸字体，设计参考这个网页里写的」；不动计分 / 题库 / 历史 / 导出，不改导航与页面结构 | ✅ 已落地 2026-12-26 |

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
| `ipip50_items.json` | 50 题 IPIP-50（Goldberg 1992，完整版使用）：英文原题 + Sih-Ci Jhu 官方中文译本的繁转简 + 正/反向计分键 + 四维映射 + 官方 α（E .87 / A .82 / C .79 / ES .86 / O .84） |
| `mini_ipip_items.json` | 20 题中英对照 + 正/反向键（未接入网站） |
| `score.py` | 计分脚本，无第三方依赖，支持 `--json` |
| `answers.sample.json` | 示例答案（算出 INTJ，用于自检） |

**实测校验**：示例答案 → INTJ；全选 3 分 → 四个维度精确落在 24（证明常数 30/12/30/18 与 16 个正负号没有错位）。

**许可边界（法律事实）**
- OEJTS 1.2 题项：**CC BY-NC-SA 4.0**，需署名、**不得商用**、衍生品沿用同许可。作者原文写明"不提供任何可靠性或准确性保证"。
- IPIP-50 / Mini-IPIP（IPIP）：**公有领域**，可复制、修改、翻译、商用。IPIP-50 中文用 IPIP 官网 Sih-Ci Jhu 繁体译本（繁转简，未改措辞）。
- 中文质量：OEJTS 中文为本项目新译，未验证；IPIP-50 / Mini-IPIP 用官方译本。
- 完整版合成口径：每维 z₁=(OEJTS−24)/16、z₂=(IPIP−30)/20，z=(z₁+sign·z₂)/2、位置=50+50z（EI/SN 取 +，TF/JP 取 − 因 OEJTS 高极为 T/P 而 IPIP 高因子为 F/J）；四维映射依据 McCrae & Costa (1989)，合成分由本站定义、未经独立信效度验证；IPIP 第五因子 ES 只作附加参考。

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
│  ├─ jungian8_items.json     # 八维自测精简版 48 题（本项目原创：8 功能 × 6 题，正反各 3，含计分与拟合规则）
│  ├─ jungian_k2c_zh.json     # Keys2Cognition 48 题中文对照（长版 96 题用）
│  ├─ jungian-functions/      # 工作区原站题库合集（9 套 756 题，非 MIT）：K2C 48 与 Caloz 30 接入八维测试，9 套全部收入扩展题库页，仅个人非商业使用
│  ├─ oejts_items.json / ipip50_items.json / mini_ipip_items.json / score.py
├─ content/                   # ✅ 已建
│  ├─ types.json              # 16 型总表：code/名称/别名/代号色/四维倾向
│  ├─ types/{slug}.json ×16   # 每型 8 个板块
│  ├─ functions.json          # 荣格八维：8 个功能原创详解（感知/判断 × 内倾/外倾）
│  ├─ type_functions.json     # 16 型功能栈：阳面 4 位 + 阴影 4 位 + 每型解读
│  ├─ zh_overrides.json       # 中文标题/引言/要点覆盖
│  ├─ extract.py              # 存档 → 结构化 JSON（只读 16personalities_pages/）
│  └─ extraction-report.md    # 抽取质量报告（1264 块 / 41 万字符）
├─ build/                     # ✅ 已建（生成器）
│  ├─ build.py                # 1680 行级，JSON + 模板 → dist/（24 页），含 8 项自检（含三档八维测试与 9 套 756 题扩展题库校验）
│  ├─ check_css.py            # 设计 token 自检（变量闭包、对比度、字号阶梯）
│  ├─ make_assets.py          # 16 型 + 8 个八维功能几何 SVG + 品牌标 + favicon
│  ├─ make_starfield.py       # 星空底图调色压缩（PNG → 两档 WebP）
│  ├─ qa-widths.html          # 断点夹具（不进 dist）
│  └─ assets/
│     ├─ css/{tokens,typography,components,theme,light}.css   # 225 个 token（含 8 个八维功能色 + 主题层 + 亮色覆盖）+ theme.css 心灵星图覆盖 + light.css 晨光纸页覆盖
│     ├─ js/{site,quiz,jungian-quiz,jungian-bank}.js + js/vendor/{gsap,ScrollTrigger,LICENSE-GSAP.txt}
│     ├─ fonts/               # 8 个 woff2，235,264 字节
│     ├─ svg/                 # 品牌标、favicon、16 型几何图形 + func/ 8 个八维功能图形
│     ├─ img/                 # starfield-2048.webp / starfield-1024.webp
│     └─ preview/             # 预览图与星空原图（不进 dist）
├─ dist/                      # ✅ 构建产物：24 页 + 资源，2.92 MB / 82 文件（含 theme.css / light.css）
├─ pack/                      # ✅ P6.5：main.go(417 行) + go.mod + winres/(json,manifest) + rsrc_windows_amd64.syso + dist/(内嵌副本)
├─ docs/                      # 文档：project.md / design-system.md / wireframe.md /
│                             #       design-audit.md / visual-assets.md / brief.md /
│                             #       reference/template.html
├─ build.bat                  # ✅ 一键重建：建站 → 同步 dist → 生成资源 → 编译（5 步）
├─ start.cmd                  # ✅ 本地预览：127.0.0.1:8642
├─ MBTI-16.exe                # ✅ 产物：10,397,696 字节（9.92 MB，24 页版 + 心灵星图 / 晨光纸页双主题），全盘唯一一份（不入库）
└─ README.md                  # 仓库门面
```

**页面清单（24 页，已生成）**

| 路由 | 内容 | 实测体积 |
|---|---|---|
| `index.html` | 首页：Hero（星空底图 + 玻璃窗口）、16 型入口矩阵、测试 CTA、理论速查、八维入口条 | — |
| `types.html` | 16 型总览：四组分类 + 3D 倾斜卡片 | — |
| `type/{slug}.html` ×16 | 类型详情：Hero → 中文导读 → **认知功能栈（#cog）** → 四维倾向 → 8 板块（锚点侧栏）→ 相近类型 → 下一型 | 最大 89 KB 级 |
| `functions.html` | **荣格八维**：模型说明 + 8 项功能卡片 + 四对姊妹功能 + 8 个功能详解（锚点侧栏）+ 16 型功能栈矩阵 + 八维测试与扩展题库入口 | 97.7 KB |
| `functions-test.html` | **荣格八维测试（三档）**：长版 96（原创 48 + K2C 48 中英对照）/ 精简版 48（原创）/ Caloz 原版 30（英文，前 24 题计分）；动态题面、题序随机、作答不显示功能标签、8 功能得分、16 型拟合前三、历史（兼容旧 48 题记录）、报告导出；无 JS 时平铺精简版 48 题 | 186.5 KB |
| `functions-bank.html` | **扩展题库**：9 套 756 题原站题面，按题库切换、题干搜索、功能标签显隐；K2C / Caloz 标注已接入八维测试并链回，其余 7 套注明只读不计分 | **198.6 KB**（最大页） |
| `test.html` | 32 / 82 题答题页（一题一屏，本机计分，结果页含功能栈，导出报告/卡片，测试历史）；起始卡带八维测试入口 | 157.3 KB（含八维栈数据） |
| `method.html` | 方法论、来源、八维与类型结合、许可、免责、计分公式 | — |
| `404.html` | — | — |

**构建命令**

- 建站：`python build\build.py`（幂等重建 + 自检）、`python build\check_css.py`、`node --check build\assets\js\quiz.js`、`node --check build\assets\js\jungian-quiz.js`、`node --check build\assets\js\jungian-bank.js`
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
| **P7** | 测试与交付 | ⏳ 待做 | 剩 Lighthouse、三档断点逐页复核；README 与 `start.cmd` 已补齐 |
| **P8** | 荣格八维模块 | ✅ 2026-12-19 | `content/functions.json`（8 功能原创详解）+ `type_functions.json`（16 型阳面/阴影栈）；`functions.html`、类型页 `#cog`、首页入口、方法论第四节、结果页/报告/卡片功能栈；`self_check` 新增第 6 项八维自检；CI 与 exe 重建通过 |
| **P9** | 荣格八维自评（用户追加） | ✅ 2026-12-19 | `quiz/jungian8_items.json`（原创 48 题 = 8 功能 × 6 题，正反各 3）+ `build/assets/js/jungian-quiz.js` + `functions-test.html`；8 功能原始分（6–30）与相对个人均值、16 型功能栈加权拟合前三、并列/低区分度提示；本机历史 `wkx2mbti.jungian8.v1`、报告导出；`self_check` 新增第 7 项（共 8 项）；首页/八维页/测试页/菜单/页脚入口；页面数 22 → 23；exe 重建 9,992,704 字节 |
| **P10** | 工作区题库接入（用户追加） | ✅ 2026-12-19 | `functions-test.html` 升级三档（长版 96 = 原创 48 + K2C 48 中英对照；精简版 48；Caloz 原版 30）；`quiz/jungian_k2c_zh.json` 新增；`jungian-quiz.js` 重写为动态题面 + 三模式统一标尺计分 + 旧 48 题历史兼容 + 按模式导出报告；新增 `functions-bank.html` + `jungian-bank.js` 收录 9 套 756 题（切换 / 搜索 / 标签显隐），K2C / Caloz 标注可计分；`self_check` 第 7 项覆盖三模式与 9 套题库；页面数 23 → 24；方法论 / README / 本文档同步；exe 随 `build.bat` 重建 |
| **P11** | UI 主题深化「心灵星图」（用户追加） | ✅ 2026-12-19 | `tokens.css` +30 token（共 225）；新增 `theme.css`（42 KB，0 硬编码色）；`head()` 注入 `.psyche-bg` 曼陀罗 SVG；首页 Hero / 类型页 / 八维页 / 测试页 / 题库页 / 方法论 / 页脚全面换肤；`check_css.py` 通过；1440 / 390 九页截图目检 + 两套旧无头脚本回归 `errors=[]`；exe 重建 10,359,808 字节（9.88 MB），`dist` 与 `pack/dist` 81 文件哈希一致 |
| **P12** | 亮色主题「晨光纸页」（用户追加） | ✅ 2026-12-19 | `tokens.css` 启用完整 `[data-theme="light"]` 覆盖（纸底 / 墨字 / 压深后的 16 型与八维色 / 扁平墨蓝主按钮）；新增 `light.css`（隐藏星点与星尘、Hero 日光天光 + 保留底部羽化、阴影收轻、量表墨紫星体、`.theme-toggle` 按钮）；`build.py` `<head>` 内联防闪烁脚本 + 顶栏按钮 + 引入 `light.css`；`site.js` 切换 / localStorage / aria / `storage` 同步；`check_css.py` 5 份 CSS 0 硬编码色；亮暗各 1440 / 390 九页截图 + `cdp_theme_verify.js` 17 项 + 旧两套回归全过；exe 重建 10,397,696 字节（9.92 MB），`dist` 与 `pack/dist` 82 文件哈希一致 |
| **P13** | 页面转场 + 加载反馈（用户追加） | ✅ 2026-12-26 | 新增 `build/assets/css/transitions.css`（212 行，0 硬编码色）：顶部加载条 `.pt-bar`、到达页引导遮罩（`html.pt-boot::before/::after` 幕布 + 58px 旋转环，`pt-curtain .78s` + `pt-reveal .62s`）、离场态（`html.pt-leaving` 三块内容淡出上移失焦 + `.pt-veil` 66px 星盘环 + 目的地标注）、内部切换动画（`pt-step-in` / `pt-result-in` / `pt-fade-in`）；`tokens.css` +4 token（共 229：`--ds-dur-leave .26s`、`--ds-dur-reveal .62s`、`--ds-dur-boot .78s`、`--ds-z-veil 80`）；`components.css` 加 `.pt-loading .scroll-progress{opacity:0}`；`build.py` `head()` 引入 `transitions.css` + 注入 `PT_BOOT_SCRIPT`（2.5s 内时间戳 → 首帧前挂 `.pt-boot`）；`site.js` 末尾加页面转场 / 加载反馈控制器（约 170 行：点击委托、星盘遮罩懒创建、加载条、pageshow 清理）；`check_css.py` `INLINE_VARS` 增列 `--wb-tb-h`；无头 Chromium CDP `pt_verify.js` **43 项全过**（见 §12.14）；`build.bat --nopause` 全链通过，`MBTI-16.exe` 重建 **10,450,432 字节**（9.97 MB），`dist` 与 `pack/dist` 83 文件哈希一致 |
| **P14** | 首屏 Hero 呼吸字体（用户追加） | ✅ 2026-12-26 | `build/assets/css/theme.css` 新增 `.hero h1.is-breath-type` 系列（两行 DOM 文字透明、`::before` 紫金呼吸光晕 `hb-aura 9s alternate`、`.hero-particle` 画布 `left/top:0; max-width:none; z-index:1; pointer-events:none`（尺寸与负偏移由 JS 按「标题实测矩形四边外扩 PAD」内联写入）、reduced-motion 关光晕、打印隐藏画布与光晕并恢复黑字）；`build/assets/js/site.js` 末尾（转场 IIFE 之后、外层闭包内，约 400 行）新增「Hero 呼吸字体（P14）」IIFE：`CFG={density:4, flow:0, trail:.42, force:1}`（照参考页滑杆截图）、离屏栅格化采样（字号换算步长 ≈2.03px、点半径 ≈0.69px、MAX_PARTS 6000、8 档渐变色桶）、弹簧 + 指针斥力（半径 132）+ 点击脉冲（强度 ×9、半径 ≤238）与金环、外扩画布（桌面 250 / `<640` 150，金环与飞出粒子不裁边）、`destination-out` 拖尾 + 明暗呼吸、`tick` 子步（低帧率按真实时间推进）、闪金余温、Path2D 分桶、主题重读 token、离屏 / 后台停 rAF、resize / font 防抖重建、reduced-motion 不启用；未新增 token（仍 229）；无头 Chromium CDP `hb_verify.js` **27 项全过**（见 §12.16），`pt_verify.js` 43 项回归全过；`build.bat --nopause` 重建 `MBTI-16.exe` **10,475,520 字节**（9.99 MiB / 10.48 MB），`dist` 与 `pack/dist` 83 文件哈希一致 |

**exe 验收清单（2026-12-12 实测，全部通过）**
- [x] 冷启动 < 0.5 s —— 普通目录双击到窗口 **158 ms**，到页面 JS 跑通 **383 ms**（首次、空 profile）
- [x] 断网运行：全站可读、零网络请求 —— 资源 100% 内嵌；`dist/` 内唯一 `http://` 是 SVG 命名空间常量（不产生请求）；运行期非 loopback 连接 **0 条**
- [x] 中文路径 + 含空格目录可运行 —— `D:\验收 测试\中文 目录\MBTI-16.exe`：窗口 **120 ms**、渲染 **369 ms**
- [x] 端口被占仍能启动（随机端口）—— 用 `127.0.0.1:0` 由系统分配，实测两次启动 **51720 → 51767**
- [x] 关闭窗口后进程消失 —— WM_CLOSE 后 `MBTI-16` **0** 个、`msedgewebview2` **0** 个
- [x] 双击第二次不产生第二个进程（单实例锁）—— 第二次启动后进程数仍 **1**、窗口数仍 **1**
- [x] 体积 ≤ 12 MB —— **9,527,808 字节（9.09 MB）**

**站点验收清单（当前进度）**
- [x] 死链 0、缺图 0、控制台报错 0（24 页全量构建自检 + 浏览器实测）
- [x] 禁用 JS 后正文完整可读（16 个类型页 8 板块块数校验通过）
- [x] 暗 / 亮双主题配色全站一致性（225 个 token，5 份 CSS 无硬编码颜色；亮色 `[data-theme="light"]` 覆盖 + `light.css`）
- [ ] 三档断点（375 / 768 / 1440）逐页复核 —— 内置浏览器改不了视口，只用 360px 容器量过溢出
- [ ] Lighthouse：性能 ≥ 90、可访问性 ≥ 95（离线 `file://` 场景下 Lighthouse 不可用，需本地 HTTP 服务跑）
- [x] 亮色主题「晨光纸页」—— 2026-12-19 由 P12 落地（D24 取代 D14），暗色仍为默认，可顶栏切换并记忆
- [x] 页面转场与加载反馈 —— 2026-12-26 由 P13 落地（D26）：离场淡出 → 星盘遮罩 → 到达页引导遮罩揭开 → 内容渐清；顶部加载条、内部步进动画、reduced-motion / 无 JS / 锚点 / 修饰键 / 后退缓存全兼容
- [x] 首屏 Hero 呼吸字体 —— 2026-12-26 由 P14 落地（D27）：「十六型 / 人格图谱」栅格化成粒子点阵（参数照参考页滑杆：密度 4 / 流场 0 / 拖尾 0.42 / 斥力 1.0；静置时干净点阵只有明暗在呼吸，指针推开笔画、离开沿弹簧聚回、点击径向脉冲 + 扩散金环 + 高速粒子闪金；画布四边外扩 250px，金环整圈不被裁），亮暗主题各读 token，reduced-motion / 无 JS / 打印回退为普通文字

---

## 8. 待定事项（已全部落定）

| 编号 | 问题 | 结论 |
|---|---|---|
| **P0-a** | 模板文件在哪 | ✅ `docs/reference/template.html`（原根目录 `MBTI人格网站模板.html`），54,740 字节（见 §6.1） |
| **P0-b** | 中文策略（D10） | ✅ 中文只做标题 + 引言 + 要点，正文英文 |
| **P0-c** | 详情页形态（D11） | ✅ 单页长文 + 锚点侧栏 |
| **P0-d** | 是否接入题库（D12） | ✅ 接入，OEJTS 32 题本机计分 |
| **P0-e** | 浅色主题 | ✅ 初版不做（D14）；2026-12-19 用户追加，由 P12 / D24 落地为可切换亮色「晨光纸页」 |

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
| R15 | 荣格八维功能栈被误读为「实测结果」 | 用户把推导当测评 | OEJTS 32 题只测四维，无法实测八维；类型页、结果页、报告、方法论四处均注明「由类型推导，非八维实测」。二期另设独立八维测试（D21 / D22）：精简版 48 题与公式为本站原创，长版 96 题与 Caloz 30 题为第三方题面配本站换算；页面、报告与方法论均标注「探索性自评、匹配指数非概率」 | ✅ 已注明 |
| R16 | 八维拟合被当成「准确率/概率」，或因结果平坦而误读 | 用户把相对指数当心理测量结论 | 结果页与报告同时显示匹配指数（注明非概率）、前三拟合、最高与最低分差过小时给出区分度提示；方法论写明原创题、无信效度/重测/常模、加权公式与中心化理由；全选「中立」时所有类型恰为 50（48 题 18/30、96 题 36/60、Caloz 18/30） | ✅ 已兜底 |
| R17 | 第三方八维题本被当成原站官方结果，或未公开标签的题被硬算分 | 用户把 K2C / Caloz 换算结果与官网对照，或期待 7 套只读题库也能自动出分 | 仅对有原站功能标签的 K2C 48 与 Caloz 24 道对比题计分，并在页面、结果、报告、方法论中写明「本站按题面标签换算，不是原站官方算法、未用原站常模」；其余 7 套只读浏览并说明不猜标签、不自动计分；第三方题面非 MIT、仅个人非商业，README 与许可证页列明来源 | ✅ 已兜底 |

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
| 2026-12-19 | **P8 荣格八维模块落地**：新增 `content/functions.json`（Ni/Ne/Si/Se/Ti/Te/Fi/Fe，每功能约 660–740 汉字的「如何运作 / 擅长什么 / 常见盲点 / 发展建议」原创文案）、`content/type_functions.json`（16 型阳面栈 + 阴影栈 + 每型 summary/fit/阴影说明，并修正 ENFJ 阴影为 Fi→Ne→Si→Te）；新增 `build/assets/svg/func/*.svg` 8 个自制功能图形；`tokens.css` +8 个功能色（`--ds-fn-*`，共 195 token）；`components.css` 新增八维卡片、功能详解、栈条、矩阵、首页入口条、结果页栈样式；`build.py` 新增 `page_functions()`、`cog_block()`、导航/页脚/首页/方法论第四节与测试 payload 的 stack/shadow 字段，页面数 21→22，`self_check` 新增第 6 项八维完整性检查；`quiz.js` 结果页、HTML 报告、PNG 卡片加入功能栈；README / 方法论同步更新；`build.bat` 重建 exe 为 9,809,408 字节 |
| 2026-12-19 | 八维模块验收：`build.py` 7 项自检全过（死链 0 / 1734 条链接）、`check_css.py` 全过；Chromium 无头实测 1440 与 390 宽均无横向溢出（docWidth ≤ winWidth）；全选 5 的 32 题流程得 INFP → Fi→Ne→Si→Te，结果页/报告/卡片一致；控制台报错 0；导出报告含功能栈表，PNG 1080×1350、949,620 字节 |
| 2026-12-19 | **题库扩充 + 随机题序（用户需求）**：新增 `quiz/ipip50_items.json`（公有领域 50 题）；测试页改为「简版 32 / 完整版 82」双版本选择，`build.py` 生成 82 个 fieldset（32 双极 + 50 陈述）并注入 ipip/合成常量；`quiz.js` 每次开始/重测 Fisher–Yates 洗牌（answer 仍按规范序存，与显示序解耦，进度点阵/跳转条/题号/题注全跟随显示序）；完整版每维 OEJTS z 与 IPIP z 等权合成 0–100、ES 附加参考分；历史记录升级 v2（含 mode/oe/ip/pct/ans）并兼容 v1；报告/卡片动态显示版本、82 条作答来源与合成口径；方法论/首页/README/NOTICE/quiz README 同步；CSS 新增起始双按钮、陈述题、历史版本徽标、完整版 18 点进度条样式并隐藏起始页进度条 |
| 2026-12-19 | 题库扩充验收：`build.py` 7 项自检全过（22 页、死链 0 / 1734 条、test.html 157.1 KB）、`check_css.py` 全过、`node --check` 通过；内置浏览器实测——简版全选 3 → ISFJ 24/24/24/24（历史 v2 写入）；完整版按独立 Python 参考实现生成的 82 题作答向量（与页面实现分写）→ INFP、OEJTS 21/26/24/21、IPIP 30/30/34/26/+ES36、合成 45.3125/53.125/45/50.3125，与页面逐项一致；两次开始/重测题序均不同；导出完整版报告（82 条作答 + ES 行 + 来源）与卡片 PNG（1080×1350，含附加 ES 行、OEJTS + IPIP-50 · 82 ITEMS）；v1 旧历史记录（ESTJ 28/16/28/20）可正常回看；首题/陈述题/结果页截图核对无溢出 |
| 2026-12-19 | **P9 八维自评落地**：新增 `quiz/jungian8_items.json`（原创 48 题，8 功能 × 6 题，每功能 3 正 3 反，含 6–30 原始分、个人中心化、栈权重 4/3/2/1、匹配指数 clamp(50+25·fit,0,100) 的规则说明）；新增 `build/assets/js/jungian-quiz.js`（一题一屏、Fisher–Yates 随机题序、作答不显示功能标签、8 功能排序条、16 型拟合前三、并列/低区分度提示、历史 `wkx2mbti.jungian8.v1` 20 条、单文件报告导出、完整键盘可用）；`build.py` 新增 `page_jungian_test()`（`functions-test.html`，页面数 22 → 23），`self_check` 新增第 7 项八维测试校验（原计量改第 8 项），页面数校验改 23；`components.css` 新增 `.jt-*` 样式与 `[hidden]{display:none!important}` 全局兜底（修 `.start-history` 在 0 条时仍可见的问题）；首页/八维页/十六型测试起始卡/菜单/页脚/方法论（第四、五、六、七、八节）同步接入；README 与项目文档更新；`build.bat` 重建 exe 9,992,704 字节 |
| 2026-12-19 | 八维自评验收：`build.py` 8 项自检全过（23 页、死链 0 / 1826 条、functions-test.html 48 题 + 8 功能 + 16 型 payload）；`check_css.py` 全过；`node --check` 通过；Chromium 无头实测——全选 3 得八项 18/30、各型指数 50（ENFJ 仅字母序首位）且并列提示出现；重测清零；极端向量（Fi/Ne/Si/Te=30，Ni/Fe/Ti/Se=6）⇒ ENFP 指数 100 并提示前三并列；历史 2 条正确、刷新持久、回看带快照旗标；导出 `MBTI-八维-ENFP-报告.html` 16,299 字节（含八项功能表、类型栈表、48 作答、零外链）；1440 与 390 宽均无横向溢出；控制台报错 0；原 32/82 十六型测试回归验证仍通过（INFP、控制台 0 报错） |
| 2026-12-19 | **P10 工作区题库接入落地**：`build.py` 新增 `jungian_modes()` / `page_jungian_bank()`，读取 `quiz/jungian-functions/data/question-bank.json`（9 套 756 题）与 `quiz/jungian_k2c_zh.json`（K2C 48 题中文对照）：长版 96 = 原创 48 + K2C 48（英文原题 + 中文对照），精简版 48，Caloz 30（28 道两两对比其中前 24 题计分 + 2 道多选，Q25–30 记录不计分）；`jungian-quiz.js` 重写为按模式动态渲染题面（无 JS 仍平铺精简版 48 题），统一 1–5 标尺（stmt 正向 v / 反向 6−v；Caloz 对比 A 端 v / B 端 6−v；长版每功能 12 题 12–60）、同键历史带 `mode` 兼容旧记录、报告按模式附来源与题量；`functions-bank.html` 198.6 KB 渲染 9 套 756 题（tab 切换 / 题干搜索 / 功能标签开关，零外链）；`functions.html`、首页、测试页、方法论（来源 / 计分 / 许可 / 局限 / 24 页）与页脚入口同步；`self_check` 页面数改 24，第 7 项校验三模式（48/96/30、每功能 6/12/6、K2C 中英齐全、Caloz 24/2/4）与扩展题库 9 套 756 题；README 同步 |
| 2026-12-19 | **P11「心灵星图」UI 主题深化落地**：`tokens.css` 追加 30 个主题 token（靛蓝底、紫罗兰 / 青 / 哑金、玻璃面等，共 225 个；按钮保持原扁平白 / 深色胶囊，不套主题渐变）；新增 `build/assets/css/theme.css`（42 KB）在 `components.css` 后引入：`.psyche-bg` 极光 + 240s 曼陀罗 + 星尘、顶栏滚动态、渐变主按钮、Hero 双层渐变标题 / 题记 / 轨道环 / 预览窗功能栈、`test-head` 渐变标题与 `page-eyebrow` 中英眉题、玻璃手记式 `test-note`、类型卡与功能卡按色渐变顶线 + 光晕 + 衬线序号、类型页大字渐变与同心环、四维 / 姊妹对照玻璃行、`start-card` 星标与发光量表、题库页胶囊 tab 与玻璃题条、方法论金星标题与页脚金色栏目；`build.py` 在 `head()` 注入曼陀罗 SVG，并在 types / functions / test / functions-test / functions-bank / method / 类型页加眉题，首页 Hero 增加功能栈与说明 | 用户要求 UI 更贴合 MBTI / 荣格八维深度心理学主题；不改业务逻辑与数据 |
| 2026-12-19 | **P11 验收**：`build.py` 8 项全过（24 页、外链 0、死链 0 / 1905 条、HTML 1657.5 KB + 资源 1298.3 KB = 2.89 MB / 81 文件、最大页 functions-bank.html 200.2 KB）；`check_css.py` 全过（225 token、4 份 CSS 0 硬编码色、2033 处 var() 可解析）；Chromium CDP 1440 与 390 宽九页（index / functions / functions-test / functions-bank / test / type-intj / type-enfp / types / method）截图目检：无横向溢出（`scrollWidth === clientWidth`）、控制台报错 0，首页 Hero、类型卡、八维卡、题卡、结果卡、题库与方法论布局正常；旧 `cdp_verify.js` 与 `cdp_verify_jungian_bank.js` 全链路回归通过（`errors=[]`）；`build.bat` 重建 exe 10,359,808 字节（9.88 MB），`dist` 与 `pack/dist` 81 文件哈希一致，二进制内嵌 `assets/css/theme.css`、`psyche-mandala`、「心灵星图」与 `functions-bank.html` |
| 2026-12-19 | **P12 亮色主题「晨光纸页」落地**：`tokens.css` 启用完整 `[data-theme="light"]` 覆盖块（纸底 `#f5f2ea`、墨蓝字 `#1d2136`、近白玻璃面、纸白玻璃次按钮、扁平墨蓝主按钮 + 象牙白字；16 型 / 角色 / 八维功能色压深一档保证浅底可读）；新增 `build/assets/css/light.css`（隐藏 `.page-bg-stars` 与 `.psyche-grain`、Hero 暗色银河图隐藏并替换为日光天光且保留 `.hero-bg` 底部羽化、`.hero-mask` 去暗雾、卡片阴影收轻、量表选中星体改深墨紫珠、`.theme-toggle` 36px 太阳 / 月亮按钮）；`build.py` `<head>` 内联脚本先读 `localStorage['wkx2mbti.theme']` 写 `data-theme` 防闪烁，引入 `light.css`，顶栏 `.header-actions` 加切换按钮；`site.js` 末尾绑定切换、写存储、同步 `aria-label`/`aria-pressed`/`meta color-scheme` 并监听 `storage` | 用户要求「加个亮色版本」；默认仍为暗色，不改计分 / 题库 / 历史 / 导出与任何数据 |
| 2026-12-19 | **P12 验收**：`check_css.py` 全过（225 token、5 份 CSS 0 硬编码色、2049 处 `var()` 全解析；亮色色板在 `#f5f2ea` 纸底上逐项校验并压深 ENFP / ESTJ / ESFJ / ESTP / ESFP / Se / teal）；`build.py` 8 项全过（24 页、外链 0、死链 0 / 1929 条、HTML 1680.8 KB + 资源 1310.4 KB = 2.92 MB / 82 文件、最大页 functions-bank.html 201.2 KB）；Chromium CDP 1440 与 390 宽亮色 / 暗色各九页截图目检无溢出、控制台报错 0；`cdp_theme_verify.js` 17 项全过（默认暗色、点击切亮、localStorage 写入、刷新保持、跨页保持、`meta color-scheme` 同步、切回暗色与刷新保持）；旧 `cdp_verify.js` 与 `cdp_verify_jungian_bank.js` 全链路回归 `errors=[]`；`build.bat` 重建 exe 10,397,696 字节（9.92 MB），`dist` 与 `pack/dist` 82 文件哈希 0 差异 |
| 2026-12-26 | **exe 仿 macOS 标题栏落地（D25，路线 A）**：新增 `pack/titlebar.go`（窗口子类化：`WM_NCCALCSIZE`、`WM_GETMINMAXINFO` 工作区最大化、`WM_ACTIVATE`/`WM_SIZE` 状态回调、Win11 圆角、`SWP_FRAMECHANGED` 重算、`__wbWinCmd` 命令分发、`systemLoop` 原生移动/缩放循环）与 `pack/titlebar_inject.js`（`//go:embed` + `w.Init` 注入的 38px 标题栏 CSS/DOM/JS：红绿灯、悬停符号、失焦变灰、居中标题、贴边缩放热区、站内 sticky 偏移补偿）；`pack/main.go` 删除旧的 `darkTitleBar()`（保留 `dwmapi` 声明供复用），在 `w.Init(readyMarker)` 后、`w.Navigate` 前接入 `installTitleBar(w)` + `w.Bind("__wbWinCmd", tb.command)` + `w.Init(titleBarScript)`。`dist/` 与静态站产物零改动 |
| 2026-12-26 | **仿 macOS 标题栏验收**：`go vet ./...` 通过、`build.bat --nopause` 全链通过（`build.py` 8 项自检全过、24 页、外链 0、死链 0 / 1929 条；`git status` 确认 `dist/` 零变化），`MBTI-16.exe` 重建为 **10,422,272 字节**；在 `D:\TempRun` 副本实测：原生标题栏消失（客户区 1280×792=窗口，完整截图见 09/14 号图，暗色主题下毛玻璃条、红绿灯、居中标题、站内顶栏下移正常）；UIA 触发真实按钮走 JS→Bind→Go：最大化 → 窗口 -8,-8–1608,868 但客户区 **1600×860 = 工作区**（不盖任务栏，任务栏区 860–900）、还原 → 160,54–1440,846、最小化 → `IsIconic=True` → `ShowWindow(SW_RESTORE)` 恢复、关闭 → 进程退出、app.log 写「消息循环正常退出」、遗留 WebView2 进程 0；`PostMessage(WM_ACTIVATE)` 测失焦：三圆变灰 `#4c4e58`、激活恢复三色。脚本侧用无头 Chromium CDP 对 `titlebar_inject.js` 隔离页全部断言通过：悬停符号 opacity 0→1、移开回 0；三按钮命令 `close/min/max`；空白处单击 `drag`、双击 `max`；八方向热区光标（ew/ns/nwse/nesw-resize）与 `resize:*` 命令一一对应、内部区域无命令、最大化状态边缘无命令无光标；失焦暗/亮灰值、失焦悬停不出符号、亮色主题条底/标题色/三色圆值、失焦时按钮仍可发命令 |
| 2026-12-26 | **窗口圆角补齐（Win10 回退路径）**：用户追加「给边框加仿 mac 的圆角」——`pack/titlebar.go` 新增 `isWin11OrLater()`（`ntdll!RtlGetVersion`，build ≥ 22000）与 `applyCorners()`：Win11 仍走 DWM `DWMWA_WINDOW_CORNER_PREFERENCE=2`；Win10 走 `SetWindowRgn` + `CreateRoundRectRgn`，半径 10 DIP（`GetDpiForWindow` 缩放，96 DPI = 10px，椭圆宽高 20），在 `WM_SIZE` / `WM_DPICHANGED` 重建、最大化时传 NULL 清空区域、还原后自动重建、最小化跳过；安装日志标注圆角方式（`圆角=SetWindowRgn` / `圆角=DWM`）。实测（`D:\TempRun` 临时副本，1280×792）：`GetWindowRgn` 返回 COMPLEXREGION，`PtInRegion` 采样 (0,0)(1,1)(2,2)(0,5)(5,0) 与四角端点均在外、(4,4)(6,6)(10,10)(0,10)(10,0) 与各边中点均在内；最大化后 client 1600×860 且 `GetWindowRgn` 返回 0（无区域）；还原后区域恢复；`SetWindowPos` 改为 900×600 后区域随尺寸重建（新尺寸四角端点在外、边中点在内）。注：`PrintWindow` 截图不体现区域裁剪，圆角以 `GetWindowRgn` / `PtInRegion` 结果为准 |
| 2026-12-26 | **隐藏右侧滚动条**：用户要求「右侧滚动条隐藏了」——`pack/titlebar_inject.js` 的 CSS 增加两条（仅 `html[data-mac="1"]` 宿主）：`scrollbar-width:none; -ms-overflow-style:none` 与 `::-webkit-scrollbar{width:0;height:0;display:none}`，只作用于页面根滚动条，站内横向滚动容器不受影响；滚动能力不变。重建 `MBTI-16.exe` **10,425,344 字节**；实测（临时副本，1280×792）：PrintWindow 截图右侧原有 17px 经典滚动条消失、内容铺到右边缘；UI Automation `ScrollPattern`：`VerticallyScrollable=True`、`SetScrollPercent(100)` 后滚动位置变化（vPercent 83.3，页面平滑滚动动画进行中）、回到 0 正常，截图见顶部正常滚动进度条；`node --check` 通过 |
| 2026-12-26 | 标题栏验收的边界：本机为 Windows 10 19044（21H2），DWM 圆角属性不生效 → 已改用 `SetWindowRgn` 区域裁剪实现 10 DIP 圆角（实测见上一行）；Win11 的 DWM 抗锯齿圆角路径代码已就位但本机无法验证。拖动 / 边缘缩放 / 双击最大化三项的**真实鼠标手感未实测**（共享桌面会干扰用户操作；独立测试桌面里 WebView2 控制器创建失败，不可用）。已验证同一条 `w.Bind → Dispatch → UI 线程` 通道（最小化 / 最大化 / 关闭均经它生效）与脚本侧全部命令触发；Go 侧 `systemLoop`（`ReleaseCapture` + `SendMessage(WM_NCLBUTTONDOWN, HTCAPTION / HT*)`）仅经代码审查与编译，建议本机手动拖一下确认手感 |
| 2026-12-26 | **P13 页面转场 + 加载反馈落地（D26）**：用户要求「优化界面间切换动画，有丝滑转场动画，可以加个加载的反馈动画」。新增 `build/assets/css/transitions.css`（212 行：`.pt-bar` 顶部加载条、`html.pt-boot::before/::after` 到达页纯 CSS 引导遮罩 + 58px 旋转环、`html.pt-leaving` 离场三块内容淡出 + `.pt-veil` 星盘遮罩（66px 外环 / 内虚线反向环 / 中心脉动核 / 目的地标注）、`pt-step-in` / `pt-result-in` / `pt-fade-in` 内部界面切换、reduced-motion 与 print 全关闭）；`tokens.css` +4 token（共 229：`--ds-dur-leave .26s`、`--ds-dur-reveal .62s`、`--ds-dur-boot .78s`、`--ds-z-veil 80`）；`components.css` 加 `.pt-loading .scroll-progress{opacity:0}`；`build.py` `head()` 引入 `transitions.css` + 注入 `PT_BOOT_SCRIPT`（只认 2.5s 内时间戳，首帧前挂 `.pt-boot`）；`site.js` 末尾加页面转场 / 加载反馈控制器（约 170 行）；`check_css.py` `INLINE_VARS` 增列 `--wb-tb-h` | 不改多页静态架构、不发任何请求、不改计分 / 题库 / 历史 / 导出 |
| 2026-12-26 | **P13 验收**：`build.py` 8 项自检全过（24 页、外链 0、死链 0 / 1953 条、HTML 1688.4 KB + 资源 1327.5 KB = 2.95 MB / 83 文件）；`check_css.py` 全过（229 token、6 份 CSS 0 硬编码色、2107 处 `var()` 全解析）；`node --check` 通过；无头 Chromium CDP `pt_verify.js` **43 项全过**：加载条首进激活 → 1s 内淡出复位、滚动进度条让位与恢复；真实点击站内链接 → `preventDefault` + `.pt-leaving` + 遮罩（标签「正在前往 · 十六型人格」）+ 0.26s 过渡 + 加载条推进 → 到达 types.html 首帧 `.pt-boot` + `pt-curtain`/`pt-spin` 0.78s + `pt-reveal` + 时间戳消费 → 1.2s 后全部清理；同页锚点与 Ctrl+点击不拦截；十六型 / 八维题卡 `pt-step-in`、结果卡 `pt-result-in`、题库 tab `pt-fade-in` 均运行；前进→后退→再点链接与二次转场正常；暗 / 亮遮罩终态（铺满视口、z 80 > 顶栏 50、星盘 66px、main opacity 0 / blur(5px) / 顶栏页脚 0）；reduced-motion 下原生跳转且无遮罩；禁用 JS 正文直出（16 张类型卡、无 `.pt-bar`/`.pt-veil`）；390 宽无横向溢出；全程控制台报错 0；`build.bat --nopause` 重建 `MBTI-16.exe` **10,450,432 字节**，`dist` 与 `pack/dist` 83 文件 SHA-256 0 差异 | 截图：离场遮罩（暗 / 亮 / 390 宽）、引导遮罩中段、结果页加载条，均目检无异常 |
| 2026-12-26 | **exe 窗口缩放热区放大**：用户反馈「想调窗口大小要瞄好一会」——`pack/titlebar_inject.js` 的 `EDGE` 由 5 → **10 CSS px**（四边四角同宽；命中判定与光标切换都用该常量，无其他文件改动）。无头 Chromium CDP 实测 21 项全过：左 x=9 / 右 x=890 / 底 y=590 / 顶 y=9 均出对应缩放光标，边界外 1px（x=10 / x=889 / y=589 / y=10）即恢复无光标；四角 (9,9)(890,9)(9,590)(890,590) 方向光标一一对应；标题栏空白 (450,20) 仍 `drag`、顶边热区 (450,9) 只发 `resize:top` 不误触 `drag`；红绿灯关闭按钮中心 (20,19) 不出缩放光标且仍发 `close`；`__macSetZoomed(true)` 后热区光标与命令全部禁用；`node --check` 通过；`build.bat --nopause` 重建 `MBTI-16.exe` **10,450,432 字节**（10:54，二进制内嵌 `var EDGE = 10`、无 `var EDGE = 5`） |
| 2026-12-26 | **标题栏激活态判定修复**：用户反馈「是否聚焦的判定似乎有时不是那么准」。根因：① `titlebar_inject.js` 里页面 `window` 的 `focus` / `blur` 直接改红绿灯状态，与 Go 的 `WM_ACTIVATE` 双源打架（WebView2 内点击内容 / DOM 焦点在链接间移动 / 原生拖动缩放循环结束都会触发与真实激活态不一致的 `focus` / `blur`，覆盖主进程判定）；② 每次站内翻页都会注入脚本重新 `mount()`，而翻页不触发 `WM_ACTIVATE`，Go 不会重推状态，初始 `doc.hasFocus()` 不可靠。修复：JS 侧新增 `hostActiveKnown` / `hostSetActive(v)`（写入 `sessionStorage['wkx2mac.active']` 再 `setActive`），`window.__macSetActive` 指向它；`mount()` 先读缓存再 `sendCmd('sync')`；`focus` / `blur` 仅在主进程从未回话时兜底，且都发 `sync`；`visibilitychange` 变可见也发 `sync`。Go 侧新增 `procGetAncestor` / `activeNow()` / `syncState()`（重算激活 + 最大化并 `evalBool` 下发），`command` 增 `case "sync"`，`wmActivate` 与 `syncState` 各加一行 `logf` 便于从 `app.log` 追溯 |
| 2026-12-26 | **标题栏激活态判定验收**：`node --check` 通过；无头 Chromium CDP `tb_focus_verify.js` 12 项全过（挂载发 `sync`；`__macSetActive(false)` → 点灰 `rgb(76,78,88)` + 写缓存，此后 `focus` / `blur` 不再覆盖状态只发 `sync`；`__macSetActive(true)` → 点色 `rgb(255,95,87)`；reload 后沿用缓存再 `sync` 点亮；无主进程时 `focus` / `blur` 兜底仍有效）；`go vet ./...` 通过；`MBTI-16.exe` 重建为 **10,454,016 字节**（11:06）；真实 exe（临时副本 + PrintWindow 采样三圆像素（20,19)(40,19)(60,19) + UIA 驱动站内翻页）**12 项全过**，见 §12.15 | 测试环境为共享桌面，外部窗口（浏览器视频等）会抢前台；测试脚本已改为按 `GetForegroundWindow()` 真值驱动并显式记录外部切窗 |
| 2026-12-26 | **P14 Hero 呼吸字体落地（D27）**：用户要求「把 hero 标题美化，加上呼吸字体，设计参考这个网页里写的」（参考 `C:\Users\Administrator\Downloads\vibe-works\01-living-type.html`，仅作设计参考、不进仓库）。`theme.css` 在 `.hero-line-accent` 后新增约 36 行：`.hero h1{position:relative;isolation:isolate}`、`.is-breath-type .hero-line` 文字透明、`::before` 紫金呼吸光晕 `hb-aura 9s ease-in-out infinite alternate`、`.hero-particle{position:absolute;inset:0;z-index:1;pointer-events:none}`、reduced-motion 关光晕；打印块新增 `.hero-particle` 与 `::before{display:none}` + 恢复 `--ds-color-absolute-black`。`site.js` 末尾（转场 IIFE 之后、外层闭包内）新增「Hero 呼吸字体（P14）」IIFE（约 356 行）：`rasterize()` 离屏重画两行标题 → 浮点步长采样（预算 7600 / `<640` 4200、点半径随步长、第二行 8 档渐变色桶）→ `step(dt)` 弹簧 `.024` + 阻尼 `.865^dt` + 三项 sin/cos 流场（`breath` 约 10s 周期）+ 指针斥力（132px / 2.35 平方衰减）→ `burst()` 径向脉冲 + 扩散金环 → `draw()` Path2D 分桶（ink / grad / hot）+ 速度 >2.3 闪金 → 生命周期（IO / RO 防抖 / MO 读主题 / fonts.ready / visibilitychange / reducedMQ 切换 destroy-setup）。未新增 CSS 文件与 token（仍 229 / 6 份 CSS） | 不改页面结构、导航语义、计分 / 题库 / 历史 / 导出；运行时外部请求仍 0 |
| 2026-12-26 | **P14 验收**：`node --check build/assets/js/site.js` 通过；`build.py` 8 项自检全过（24 页、外链 0、死链 0 / 1953 条、HTML 1688.4 KB + 资源 1344.9 KB = 2.96 MB / 83 文件、最大页 functions-bank.html 201.4 KB）；`check_css.py` 全过（229 token、6 份 CSS 0 硬编码色、2110 处 `var()` 全解析）；无头 Chromium CDP `hb_verify.js` 26 项全过（首版参数，已被下一行取代）；`pt_verify.js` 43 项回归全过；`go vet ./...` 通过；`build.bat --nopause` 重建 `MBTI-16.exe` 10,471,936 字节（17:49） | 首版参数（预算 7600/4200、流场常开、脉冲半径 ≤230）经用户反馈后于下一行修正 |
| 2026-12-26 | **P14 修正：参数照参考页截图、画布外扩不裁边、低帧率物理补偿**：用户反馈「边框太小图像会不能完全显示，而且观感不太好，把参数调成像参考图试试」并附当前截图 + 参考页滑杆截图（密度 4 / 流场 0.0 / 拖尾 0.42 / 斥力 1.0）。`site.js`：① `CFG = {density:4, flow:0, trail:.42, force:1}` 取代预算制；步长改为按字号换算 `clamp(1.05, fs*density*.0055, 3.2)`（94px → 2.03px）+ 上限 `MAX_PARTS 6000`；点半径 `clamp(.62, step*.34, 1.35)`（≈0.69px，点间留缝）；② 画布四边外扩 PAD（桌面 250 / `window.innerWidth<640` 150；旧代码用 `W<640` 判定，而桌面 h1 宽 639.5 会误走小屏分支——顺手修掉），`left/top=-PAD`、`width/height=OW/OH`，`burst` 半径 `min(PAD-12, min(260, max(180, innerWidth*.22)))`、强度 `(1-d/R)*9*force`；`localXY` 改按画布自身 OW/OH 换算；③ 流场 `flowAmp = CFG.flow ? … : 0`；`draw()` 改 `destination-out` + `rgba(0,0,0,CFG.trail)` 每帧淡出（拖尾），alpha 重定为暗色 .34/.36/.40、亮色 .55/.60/.62（均 ×pulse）；④ `tick` 把一帧拆成 `ceil(dt)` 个 ≤1 帧子步（单帧总上限 10 帧≈167ms）——无头实测 rAF 仅 ~7fps，旧写法上限 2.2 帧会让物理变成 0.26× 慢动作；⑤ 闪金改「余温」`hot`（速度 >2.3px/帧 刷新 .14s 后冷却），低帧率下不会因速度在子步里衰减而丢闪金。`theme.css` `.hero-particle` 改 `left/top:0; right/bottom:auto; max-width:none`（盖掉 `typography.css` 的 `canvas{max-width:100%}`——它曾把 1139px 的画布压回 639px，导致整张粒子偏移/压缩），打印与 reduced-motion 规则不变。`hb_verify.js` 按新行为改写（四边外扩断言、outside/edge、静置静止 + 明暗呼吸、闪金峰值与落点空洞用页面内逐帧录像器抓瞬态、归一化墨量消除呼吸亮度干扰、390 宽新外扩断言） | 不改页面结构、导航语义、计分 / 题库 / 历史 / 导出；未新增 token（仍 229）；运行时外部请求仍 0 |
| 2026-12-26 | **P14 修正验收**：`node --check` 通过；`build.py` 8 项自检全过（24 页、外链 0、死链 0 / 1953 条、HTML 1688.4 KB + 资源 1348.6 KB = 2.97 MB / 83 文件、最大页 functions-bank.html 201.4 KB）；`check_css.py` 全过（229 token、6 份 CSS 0 硬编码色、2110 处 `var()` 全解析）；无头 Chromium CDP `hb_verify.js` **27 项全过**、`pt_verify.js` 43 项回归全过（0 报错，见 §12.16）；`go vet ./...` 通过；`build.bat --nopause` 重建 `MBTI-16.exe` **10,475,520 字节**（9.99 MiB / 10.48 MB，2026-12-26 18:13，SHA-256 `B782746C05826FB0B1F539E4D7CFB904050269FC962E9A08CAA2465F1C1F03A0`），`dist` 与 `pack/dist` 83 文件 SHA-256 0 差异 | 截图目检：静置为干净规则点阵（与参考图同气质）、两行渐变清晰；点击时金环整圈在画面内、落点金屑飞散、约 4.5s 后聚回原字形 |

---

## 11. 附：关键来源与许可

| 对象 | 地址 / 说明 |
|---|---|
| OEJTS 1.2 官方题本 | `https://openpsychometrics.org/tests/OJTS/development/OEJTS1.2.pdf` |
| OEJTS 开发文档 | `https://openpsychometrics.org/tests/OJTS/development/` |
| Mini-IPIP 官方键 | `https://ipip.ori.org/MiniIPIPKey.htm` |
| IPIP-50 英文原题 | `https://ipip.ori.org/New_IPIP-50-item-scale.htm`（Goldberg 1992, Psychological Assessment 4(1), 26–42） |
| IPIP 五因子官方计分键 | `https://ipip.ori.org/newBigFive5broadKey.htm`（含 α：E .87 / A .82 / C .79 / ES .86 / O .84） |
| IPIP 中文译本 | `https://ipip.ori.org/ChineseAB5CFactorMarkers.htm`（Sih-Ci Jhu 译，繁体；本站仅做繁转简） |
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

## 12.9 荣格八维模块实测台账（2026-12-19）

| 项 | 值 |
|---|---|
| 页面数 | 22（新增 `functions.html` 96.9 KB） |
| dist 体量 | 76 文件 / 2.36 MB（HTML 1223.9 KB + 资源 1193.1 KB） |
| 资源 | 自制 SVG 27 个（16 型 + 8 功能 + 3 基础）；tokens 225 个（颜色 79，含 `--ds-fn-*` 8 个与 P11 主题 token 30 个） |
| 八维内容 | 8 个功能章节 + 16 型矩阵 128 个功能胶囊 + 每型页 4 张阳面卡片 + 4 个阴影链接 |
| 链接 | 解析 1734 条，死链 0，外链 0 |
| 交互实测（Chromium 无头） | 全选 5 → INFP，结果页显示 Fi→Ne→Si→Te 与阴影 Fe→Ni→Se→Ti；历史记录 1 条写入 `wkx2mbti.history.v1`；控制台报错 0 |
| 导出实测 | 报告 `MBTI-INFP-报告.html` 约 10.7 KB，含「认知功能栈（由类型推导）」表与阴影行、零外链；卡片 `MBTI-INFP-卡片.png` 1080×1350、949,620 字节，功能栈行位于标语与四维轨道之间 |
| 响应式 | 1440 / 390 宽下 functions、type/intj、test 页 `scrollWidth ≤ innerWidth`；矩阵在窄屏走 `.table-scroll` 横向滚动 |
| exe | 重建后 9,809,408 字节（9.35 MB），`pack/dist` 镜像含 `functions.html` 与 `assets/svg/func/` |
| 备注 | 工作区 `quiz/jungian-functions/`（9 套八维题库收集，756 题，非本次产出）；版权归原平台，**非 MIT、仅个人非商业**；三期（D22 / §12.12）已按用户要求接入：K2C 48 题与 Caloz 30 题用于八维测试计分，全部 9 套收入只读扩展题库页；其余 7 套因无逐题标签 / 计分键只读不计分 |

---

## 12.10 题库扩充与随机题序实测台账（2026-12-19）

| 项 | 值 |
|---|---|
| 新题库 | `quiz/ipip50_items.json`：50 题 IPIP-50（公有领域），E/A/C/O/ES 各 10 题（正/反向键与官方键页逐题一致：E 5+/5−、A 6+/4−、C 6+/4−、O 7+/3−、ES 2+/8−）；中文为 IPIP 官网 Sih-Ci Jhu 繁体译本逐字繁转简 |
| 测试版本 | 简版 32 题（OEJTS 1.2，原官方方程）/ 完整版 82 题（OEJTS 32 + IPIP 50）；起始卡双按钮选择；`test.html` 157.1 KB、82 个 fieldset、`quiz-data` payload 含 items 32 + ipip 50 + ipip_scale + modes + extra_axis |
| 随机题序 | 每次开始 / 重测调用 Fisher–Yates 洗牌 `order`；`answer` 仍按规范下标存，`data-ci` 绑定；题号 `NN / 32|82`、legend 题注、跳转条与进度点阵均按显示序；实测两次开始/重测的 32 题序列均不同（例如 `Q2,Q30,Q10,Q8,…` vs `Q28,Q16,Q4,Q17,…`），同一答案集计算结果与顺序无关 |
| 简版校验 | 全选 3（32 题，随机序）→ ISFJ，四维 24/24/24/24；历史记录 `v:2, mode:'quick', ans[32]` |
| 完整版校验 | 独立 Python 参考实现生成 82 题作答向量（OEJTS `v=((i*7)%5)+1`、IPIP `v=((i*11+2)%5)+1`）：预期 INFP / oe 21·26·24·21 / ip 30·30·34·26·ES36 / pct 45.3125·53.125·45·50.3125；页面实测 code INFP、各维显示 45、53、45、50 / 100 与 ES 36 / 50 稳定、结果/历史存储数值逐项吻合 |
| 合成分口径 | z₁=(OEJTS−24)/16，z₂=(IPIP−30)/20，z=(z₁+sign·z₂)/2，位置=50+50z；sign：EI +、SN +、TF −、JP −（OEJTS 高极 T/P ↔ IPIP 高因子 A/C=F/J）；高极判定 > 50；全选 3 时 OEJTS 24 / IPIP 30 → 恰好 50 |
| 历史兼容 | 注入 v1 记录 `{v:1, code:'ESTJ', raw:{EI:28,SN:16,TF:28,JP:20}, ans[32]}` 后刷新：列表显示「简版 32 | E 28 · S 16 · T 28 · J 20」，回看 4 轨道 32 条作答、无 ES 行；v2 简版/完整版同列表区分徽标「简版 32」「完整版 82」 |
| 导出实测 | 完整版报告：17,433 字节，单文件、含「完整版 82 题 · 报告」、4 维 + ES 行、82 条作答（第 33 条起为陈述题原文与「有些符合」等）、IPIP/OEJTS 来源与合成口径；卡片：1080×1350、899,738 字节，右上角 `OEJTS + IPIP-50 · 82 ITEMS`、页脚「82 题五点量表 · OEJTS + IPIP-50 合成」、四维下方附加 ES 行，截图核对无重叠 |
| 起始页 / 进度条 | 起始卡可见时进度条隐藏（`#start-card:not([hidden]) ~ #axis-progress`）；完整版每维 18 点（5 px 点 + 2 px 间距）在 1039 px 视口单行；999 px 以下 768 px 以上改 2 列 |
| 测试产物清理 | 测试中生成的 `Downloads/MBTI-INFP-报告.html`、`Downloads/MBTI-INFP-卡片.png` 已删；内置浏览器 localStorage 测试记录已清空；另发现并删除了桌面上遗留的旧版 `MBTI-16.exe`（9,527,808 B，12-12 版）；`build.bat` 重建后全盘只项目根一份 `MBTI-16.exe`（9,809,408 字节 / 9.35 MB，二进制已含 `完整版 · 82 题`、`OEJTS + IPIP-50`、`ipip_scale`、`q-ipip` 等新内容） |

---

## 12.11 荣格八维自评实测台账（初版 48 题，2026-12-19）

| 项 | 值 |
|---|---|
| 题库 | `quiz/jungian8_items.json`：48 题原创中文陈述，8 功能 × 6 题，每功能 3 正（dir=1）/ 3 反（dir=-1）；文本 22–45 字（均值 30.7）；选项 1–5（非常不符合 → 非常符合）；题目与算法为本项目原创，不改编自 `quiz/jungian-functions/` |
| 计分 | 反向题 6 − v；原始分 6–30（中点 18）；m = S/6；c = m − 八项 m 的均值；fit(T) = (4c_主导 + 3c_辅助 + 2c_第三 + 1c_劣势)/10；匹配指数 = clamp(50 + 25·fit, 0, 100)；得分并列时按类型代码字母序，页面给并列/低区分度提示 |
| 页面 | `functions-test.html` 129.8 KB：48 个 `fieldset.q.q-jungian`（无 JS 时可读可作答）+ `jungian-data` payload（items 48 / functions 8 / types 16 各带 stack+shadow / scoring）；JS 启动切步进模式，答题时不显示功能归属；进度条 0–48；跳转条 48 键；上一题/下一题/自动切题 320 ms |
| 随机题序 | 每次开始/重测 Fisher–Yates 重排 `order`；`answer` 按规范下标存，题号/legend/跳转条按显示序 |
| 零假设校验 | 48 题全选 3 → 八项原始分均 18 / 30，delta +0.00，全部 16 型匹配指数 50；字母序首位 ENFJ，触发「第一名与第二名只差 0.0 分」「最高与最低只差 0.00」两条区分度提示 |
| 极端向量校验 | Fi/Ne/Si/Te 全部计高分、Ni/Fe/Ti/Se 全部计低分 → 八项 30/6，条形 100%/0%，delta ±2.00；ENFP 指数 100，前三 ENFP / ESTJ / INFP 并列（均为 Fi·Ne·Si·Te 的排列）并触发并列提示 |
| 合成画像校验（Python 参考实现） | INFP-lean → INFP 69.7 / ENFP 67.9；INTJ-lean → INTJ 69.6 / ENTJ 65.3；ESTJ-lean → ESTJ 63.9 / ISTJ 61.9；ISFP-lean → ISFP 64.5 / ESFP 62.3（同构权重行为符合预期） |
| 历史 | localStorage `wkx2mbti.jungian8.v1`，记录 `{v:1, ts, code, index, ans[48]}`，上限 20 条；刷新后 start-history 显示条数、列表可回看（带「正在查看 … 记录」旗标）、单删、二次确认清空 |
| 导出 | `MBTI-八维-ENFP-报告.html` 16,299 字节：单文件浅色可打印，含匹配指数、前三拟合表、八项功能表（原始分/相对个人均值/区间位置）、类型功能栈表（含每项自评得分）、48 条作答、来源与局限声明；零外链 |
| 响应式 | 1440 宽 `docWidth 1425 ≤ 1440`；390 宽 `docWidth 390 ≤ 390`（起始页、历史回看结果页、功能列表均核对） |
| 入口 | 首页（4 处链接：菜单/八维 banner/底部 CTA）、functions.html（顶部 CTA + 矩阵脚注）、test.html 起始卡 `.start-cross`、菜单、页脚目录 |
| 自检 | `build.py` 8 项全过：23 页、禁用词 0、外链 0、死链 0 / 1826 条链接、16 型页 8 板块、八维模块、八维测试（48 题 / 8 功能 / 16 型 / 规则字段）、计量（HTML 1360.0 KB + 资源 1236.4 KB = 2.54 MB，最大页 test.html 157.3 KB） |
| JS / CSS 校验 | `node --check build/assets/js/jungian-quiz.js` 通过；`check_css.py` 通过（195 token、硬编码色 0、var 解析全部通过）；`[hidden] { display: none !important; }` 补进 components.css 后原 `.start-history` 0 条时不再露出 |
| 回归 | 原 `cdp_verify.js` 重跑：32 题简版全选 5 → INFP、功能栈 Fi→Ne→Si→Te 匹配、报告/卡片导出、390 宽无溢出、控制台报错 0 |
| exe | `build.bat` 重建 `MBTI-16.exe` 10,277,376 字节（9.80 MB）；`dist` 与 `pack/dist` 80 文件哈希逐一一致；二进制已内嵌 `functions-bank.html`、`jungian-bank.js`、`jungian-quiz.js`、K2C 中文对照（如「以下四种类型家族中，哪一种最像你？」）与来源串（Keys2Cognition / Michael Caloz） |

---

## 12.12 三档八维测试与扩展题库实测台账（2026-12-19）

| 项 | 值 |
|---|---|
| 数据源 | `quiz/jungian-functions/data/question-bank.json`：9 套 756 题 = sakinorva256（256）、sakinorva96（96）、caloz（30）、mistype（80）、k2c（48）、idrlabs（48）、apesk（92）、jungus72（72）、jungus34（34）；逐套检查 item 字段后确认仅 `k2c`（每题 `trait`，8 功能各 6 题，5 级正向陈述）与 `caloz`（block A 20 + block B 4 的 pair 选项带 `trait`，block E 4 道传统四维）具备可信功能归属，其余 7 套无逐题标签或原站计分键，只读不计分 |
| 三档结构与计分 | 精简版 48 = 原创 48（8 功能 × 6，6–30）；长版 96 = 原创 48 + K2C 48（英文原题 + `quiz/jungian_k2c_zh.json` 中文对照，8 功能 × 12，12–60，K2C 全正向）；Caloz 30 = 28 道 pair（A/B 对比；前 24 题计分，A 端功能记 v、B 端记 6−v，每功能恰好 6 题 6–30） + 2 道 choice（Q25 类型家族四选一、Q26 压力状态八选一；Q25–30 记录作答不计分）；统一 1–5 标尺：stmt 正向 v / 反向 6−v；功能均值 m = S/n，个人中心化 c = m − m̄，fit(T) = (4c_dom + 3c_lead + 2c_ter + 1c_inf)/10，index = clamp(50 + 25·fit, 0, 100)；全选中立 ⇒ 各型 50（quick 18/30、full 36/60、caloz 18/30） |
| 页面与交互 | `functions-test.html` 186.5 KB：开始卡三按钮 `#btn-start[data-jt-mode=full]` / `#btn-start-quick` / `#btn-start-caloz`，起始卡与结果页附扩展题库链接；动态题面 `.q.q-jungian`（K2C 题 `.q-stmt .zh` + `.en`；Caloz 对比题 `.jt-caloz-opts` 两选项 + 5 点 `.scale`；choice 题 `.jt-choice-opt` 卡片原生 radio）；无 JS 时保留精简版 48 个 `fieldset` 兜底，JS 启动清空；结果页 `.jt-mode-note` 显示该档计分说明；历史键仍 `wkx2mbti.jungian8.v1`，新记录 `{v:1, mode, ts, code, index, ans}`，旧记录缺 `mode` 按精简版 48 回看；历史列表显示模式标签；报告文件名 `MBTI-八维-<CODE>-<48题|96题|Caloz30>-报告.html` |
| 扩展题库页 | `functions-bank.html` 198.6 KB（最大页）+ `jungian-bank.js`：9 个 `.jb-tab` 切题库、`.jb-set` 固定 HTML 渲染共 756 个 `.jb-item`、`#jb-search` 当前题库题干搜索、`#jb-traits` 开关显示 K2C / Caloz 原站功能标签、`#jb-match` 命中统计；K2C 48 题与 Caloz 28 `.jb-pair` + 2 `.jb-opts` 区块带「已接入八维测试」说明与链接；来源 URL 以纯文本展示以保持零外链 |
| 无头浏览器验收 | `cdp_verify_jungian_bank.js`（Chromium 1440 / 390）全过、`errors=[]`：长版 96 全选 3 ⇒ 36/60、ENFJ 指数 50、96 作答、历史 1 条，K2C 中英同屏，导出 23,977 B 零外链；精简版 48 极端向量（Fi/Ne/Si/Te 高）⇒ ENFP 100、栈 30/30、行 30/30 与 6/30，导出 16,510 B；Caloz 30（28 pair + 2 choice）极端向量 ⇒ ENFP 100、八项 30/30 或 6/30、30 作答、mode note 正确，导出 13,110 B；历史含 Caloz 30 / 48 题 / 96 题三条，注入旧版无 mode ESTJ 记录回看首行 14/30；题库页 9 tabs / 756 items、默认 sakinorva256 256 题、K2C 48 题、搜 `gut` 命中 1、traits 显隐正常、Caloz 区块带测试链接；390 宽 bank / test / Caloz 题 `docWidth` 均 390、`optsW 292 ≤ cardW 340`；入口：functions 页 testCta / bankCta、test 页 cross、首页 4+1 链接、方法论 24 页 / 三档 / Caloz / 三方许可全部通过 |
| 文档与截图 | 截图与报告在会话工作区 `jtb-shots/`（jt-intro / jt-full-k2c / jt-caloz-question / jt-caloz-choice / jt-full-result / bank-intro / bank-caloz / jt-mobile-caloz 已目检，无重叠与横向溢出；开始卡按钮文案已收短为「原创 48 + K2C 48 · 约 14 分钟」「英文原版 · 约 12 分钟」并重建）；README / 方法论 / 本文件已按 24 页、三档、9 套 756 题与第三方许可边界更新 |
| 自检 | `build.py` 8 项全过：24 页、禁用词 0、外链 0、死链 0 / 1881 条链接、16 型页 8 板块、八维模块 6 项、第 7 项三档（48/96/30、每功能 6/12/6、K2C 中英 48、Caloz 24 计分 + 2 choice + 4 不计分）与题库 9 套 756 题（含 2 套可计分）、计量（HTML 1618.0 KB + 资源 1256.1 KB = 2.81 MB / 80 文件，最大页 functions-bank.html 198.6 KB）；`check_css.py` 通过（195 token、硬编码色 0；仅既有 INTJ 对比度提示）；`node --check` 三份 JS 通过 |
| exe | `build.bat` 重建 `MBTI-16.exe` 10,397,696 字节（9.92 MB）；`dist` 与 `pack/dist` 82 文件哈希 0 差异；二进制已内嵌 `functions-bank.html`、`jungian-bank.js`、`jungian-quiz.js`、K2C 中文对照与 Caloz 来源串（及 P11 的 `theme.css` / 曼陀罗、P12 的 `light.css` / 亮色主题） |

---

## 12.13 exe 仿 macOS 标题栏实测台账（2026-12-26）

| 项 | 值 |
|---|---|
| 新增文件 | `pack/titlebar.go`（约 320 行，含嵌入脚本、窗口子类化、命令分发）；`pack/titlebar_inject.js`（约 270 行，注入的标题栏样式与交互） |
| 修改文件 | `pack/main.go`（删 `darkTitleBar()`，`installTitleBar(w)` + `w.Bind("__wbWinCmd", tb.command)` + `w.Init(titleBarScript)`）；`docs/project.md`（D25 / 变更记录 / 本节）；`README.md` |
| 未改动 | `dist/`、`pack/dist/`、`build/`、`quiz/`、`build.bat`、`pack/winres/` —— 静态站、GitHub Pages、导出报告零影响 |
| 构建 | `go vet ./...` 通过；`node --check pack/titlebar_inject.js` 通过；`build.bat --nopause` 全链通过（24 页、外链 0、死链 0 / 1929 条、`git status` 中 `dist/` 无变化）；`MBTI-16.exe` **10,425,344 字节**（2026-12-26 07:54，含圆角回退路径与隐藏滚动条） |
| 标题栏规格 | 高 38px；红绿灯 20px 热区 / 12px 圆，中心 x=20/40/60、y=19；`#ff5f57` `#febc2e` `#28c840`；失焦灰暗 `#4c4e58` / 亮 `#d3cfc8`；居中标题 13px / 600 / 86% 不透明度；背景 `--ds-psyche-header` + `blur(24px) saturate(160%)` + 1px 主题边线；边缘缩放热区 10px（2026-12-26 由 5px 放大：四边四角 `EDGE = 10`，标题栏 y≥10 的其余 28px 仍是拖动 / 双击区，红绿灯 20px 热区中心 y=19 不受影响） |
| 窗口行为实测（`D:\TempRun\MBTI-16.exe`，PrintWindow + UIA） | 普通态：窗口 160,54–1440,846（1280×792）、客户区 1280×792、原生标题栏消失、页面 `body` padding-top 38px（截图 09）；最大化（UIA Invoke「最大化 / 还原」→ JS click → Bind → Go → ShowWindow）：`IsZoomed=True`、窗口 -8,-8–1608,868、**客户区 1600×860 = 工作区**，任务栏区（860–900）不覆盖（截图 14，修复前为 1616×876 会压任务栏 8px）；还原 → 160,54–1440,846；最小化（UIA Invoke）→ `IsIconic=True`，`ShowWindow(SW_RESTORE)` 恢复；关闭（UIA Invoke 红点）→ 进程退出、`app.log` 记「消息循环正常退出」、遗留 `msedgewebview2` 0 个；失焦 `WM_ACTIVATE` 0 → 三圆 rgb(76,78,88)，激活恢复正常（截图 11/12 放大目检） |
| 脚本交互实测（无头 Chromium CDP，隔离测试页加载真实 `titlebar_inject.js`） | 900×200 视口：条 900×38、`body` padding-top 38px、三圆 x/y=20/40/60,19、直径 12px、标题中心 x=450、字号 13px；悬停 `.mac-lights` → 三符号 opacity 1（截图目检 × / − / ⤢），移开 → 0；失焦悬停 → 0；按钮命令 `close,min,max`；标题栏空白单击 → `drag`、双击 → `max`；右/左/下/上/左上/右上/左下/右下八方向 → 光标 `ew-resize`×2、`ns-resize`×2、`nwse-resize`×2、`nesw-resize`×2 且命令 `resize:<edge>` 一一对应；内部区域光标 `auto` 无命令；`__macSetZoomed(true)` 后右边缘无光标变化且不下发命令；亮色主题：条底 `rgba(248,245,238,0.84)`、标题色 rgb(90,95,115)、三色圆不变；失焦亮色灰 rgb(211,207,200)；失焦时点按钮仍发 `close` |
| 窗口圆角 | 半径 10 DIP（96 DPI = 10px，`GetDpiForWindow` 缩放，椭圆宽高 20）。Win11：DWM `DWMWA_WINDOW_CORNER_PREFERENCE=2`（抗锯齿，最大化自动去圆角）；Win10 等：`SetWindowRgn` + `CreateRoundRectRgn(0,0,w+1,h+1,2r,2r)`（无抗锯齿），`WM_SIZE` 重建 / `WM_DPICHANGED` 重算 / 最大化传 NULL 清空 / 还原重建 / 最小化跳过，安装日志 `标题栏已安装（仿 macOS，hwnd=…，圆角=SetWindowRgn）`。本机实测：默认 1280×792 → `GetWindowRgn` COMPLEXREGION，`PtInRegion`：(0,0)(1,1)(2,2)(0,5)(5,0)(1279,0)(1279,791) 在外，(4,4)(6,6)(10,10)(0,10)(10,0)(640,0)(640,791)(2,396) 在内；最大化 → client 1600×860、区域类型 0（无区域）；还原 → 区域恢复（(0,0) 外 / (10,10)(640,0) 内）；`SetWindowPos` 改 900×600 后 → 区域随新尺寸重建（(0,0)(899,599) 外、(450,5) 内） |
| 右侧滚动条 | 隐藏（`html[data-mac="1"]{scrollbar-width:none}` + `::-webkit-scrollbar{width:0;height:0;display:none}`，仅根滚动条、仅 exe 宿主）。实测：截图右侧 17px 经典滚动条消失、内容铺满 1280 宽；UIA `ScrollPattern`：`VerticallyScrollable=True`、`SetScrollPercent(100)` → 滚动位置改变、回 0 正常；`HorizontalScrollable=False`（无横向溢出）。代价：不能拖动滚动条滑块，滚轮 / 键盘 / 触控板 / 站内顶部阅读进度条照常 |
| 未实测 | 真实鼠标拖动 / 边缘缩放 / 双击最大化：共享桌面用户正在操作，未注入鼠标事件；独立桌面测试因 WebView2 控制器在此环境返回 nil（go-webview2 panic）不可用；`systemLoop` 部分待手动确认。Win11 的 DWM 抗锯齿圆角本机（Win10 19044）无法验证；Win10 圆角在真实屏幕上的像素观感未截图（`PrintWindow` 不体现区域裁剪，以 `GetWindowRgn` / `PtInRegion` 为准）。亮色主题在 exe 内未单独截图（隔离页已验证取值） |
| 已知限制 | 无原生标题栏后，系统任务栏右键菜单的「还原/最小化/关闭」仍可用（走系统命令）；最大化时系统窗口矩形仍外扩 8px（Windows 对 thick-frame 的固有行为），仅客户区被夹回工作区；Win10 的圆角是区域裁剪，斜边无抗锯齿（放大看有锯齿感），只有 Win11 的 DWM 圆角带平滑边缘 |

---

## 12.14 页面转场与加载反馈实测台账（P13，2026-12-26）

| 项 | 值 |
|---|---|
| 新增文件 | `build/assets/css/transitions.css`（212 行，0 硬编码色，全部取 tokens 变量）；`dist/assets/css/transitions.css`（构建产物） |
| 修改文件 | `build/assets/css/tokens.css`（+4 token：`--ds-dur-leave .26s` / `--ds-dur-reveal .62s` / `--ds-dur-boot .78s` / `--ds-z-veil 80`，共 229）；`build/assets/css/components.css`（`.pt-loading .scroll-progress{opacity:0}`）；`build/build.py`（`head()` 引入 `transitions.css` + 注入 `PT_BOOT_SCRIPT`）；`build/assets/js/site.js`（末尾新增页面转场 / 加载反馈 IIFE）；`build/check_css.py`（`INLINE_VARS` 增列 `--wb-tb-h`）；`README.md`、`docs/project.md`（D26 / P13 / 变更记录 / 本节） |
| 未改动 | 计分 / 题库 / 历史 / 导出逻辑、`quiz*` 数据、`pack/*.go`、`pack/titlebar_inject.js`、`build.bat`；多页静态架构不变，运行时外部请求仍为 0 |
| 构建 | `build.py` 8 项自检全过（24 页、外链 0、死链 0 / 1953 条、HTML 1688.4 KB + 资源 1327.5 KB = 2.95 MB / 83 文件、最大页 functions-bank.html 201.4 KB）；`check_css.py` 全过（229 token、`transitions.css` 等 6 份 CSS 0 硬编码色、2107 处 `var()` 全解析）；`node --check`（site.js / quiz.js / jungian-quiz.js / jungian-bank.js）通过；`build.bat --nopause` 全链通过，`MBTI-16.exe` **10,450,432 字节**（9.97 MB，2026-12-26 10:42），`dist` 与 `pack/dist` 83 文件 SHA-256 0 差异 |
| 转场参数 | 离场：`--ds-dur-leave .26s`，JS 延时 300ms 后跳转；遮罩 `.pt-veil`（`z-index: var(--ds-z-veil)=80`，高于顶栏 50 / 低于 exe 标题栏 2147483000）：两层主题辉光 radial-gradient + `--ds-color-bg-page` 实底、66px 星盘（外环 `border-top/right` 高亮 `pt-spin .9s`、内虚线环 `pt-spin-rev 2.6s`、中心 7px 核 `pt-pulse 1.1s alternate`）；到达：幕布 `pt-curtain` 总时长 `--ds-dur-boot .78s`（0–22% 保持不透明，之后淡出至透明）、58px 环 `pt-spin .9s` + 同曲线淡出、`main` `pt-reveal .62s`（delay .06s，`backwards`，结束即回到常规样式）；顶部加载条 2px（`--ds-color-brand → --ds-color-brand-light → --ds-psyche-hairline` 渐变 + 彗尾光点，`transition: transform .24s / opacity .3s`），首次进入最少露脸 420ms、到达页 ≥760ms 后补满 92%→100% 再淡出 250ms + 复位；`prefers-reduced-motion: reduce`：`.pt-bar / .pt-veil / html.pt-boot::before/::after` `display:none!important`，离场三块与内部动画全部 `none/复位`，JS 不拦截点击 |
| 加载条位置 | 浏览器 / Pages：`top: 0`；exe 宿主（`html[data-mac="1"]`）：`top: var(--wb-tb-h, 0px)` = 38px，贴仿 mac 标题栏下沿；加载期间 `html.pt-loading` 使 `.scroll-progress` 临时 `opacity:0`，结束即恢复 |
| 站内界面切换（纯 CSS，无 JS 改动） | `.quiz[data-mode="stepper"] .q.is-current` → `pt-step-in`（`--ds-dur-base`，上移 14px + 缩 0.985 + blur 5px）；`.start-card:not([hidden])` → `pt-step-in .42s`；`.result:not([hidden]) .result-card` → `pt-result-in .58s`（上移 22px + 缩 0.982 + blur 6px）；`.jb-set:not([hidden])` → `pt-fade-in`；`backwards` 填充，动画结束不残留 `filter` |
| 实测（无头 Chromium 1260，1280×900 / 390×844，`pt_verify.js`，本地 HTTP 服务 dist） | **43 项全过**：① 首次进入 `.pt-bar` 已创建 + `is-on` + `html.pt-loading` + `.scroll-progress` opacity 0 → 1s 后 `is-on/loading` 移除、opacity 0、`scaleX(0)`、滚动进度恢复 1；② 真实鼠标点击顶栏「十六型」：`e.defaultPrevented=1`、`.pt-leaving`、`.pt-veil` 在场且 `transition: opacity 0.26s`、星盘 66px + 内环、标注「正在前往 · 十六型人格」、main 过渡 `opacity, transform, filter / 0.26s` + `pointer-events:none`、加载条推进到 `scaleX(0.86)`；③ 到达 types.html：首帧 `.pt-boot`、`::before` `pt-curtain 0.78s`、`::after` `pt-spin, pt-curtain` + `pointer-events:none`、main `pt-reveal`、`wkx2mbti.pt` 已消费；1.2s 后 `.pt-boot/leaving/loading` 全清、`veil opacity 0`、`main opacity 1`；④ 同页锚点（`#fn-ni`）与 Ctrl+点击均 `prevented=0`、无 `.pt-leaving`、停留原页；⑤ 十六型测试：首题 `pt-step-in`、作答后下一题 `pt-step-in`、答完结果卡 `pt-result-in`；八维测试首题 `pt-step-in`；题库切到 `jb-k2c` 时 `.jb-set:not([hidden])` 为 `pt-fade-in`；⑥ 前进→`history.back()`→回 index：`leaving/boot/loading` 全 false、`veil 0`、`main 1`、无 `is-on`；再点链接到 method.html 正常，method→functions 二次转场照常挂 `.pt-boot` + `pt-reveal` 并消费标记；⑦ 暗 / 亮离场遮罩终态（静态预览 + 截图强制一帧推进）：遮罩尺寸 = `clientWidth × innerHeight`（1265×900 扣 15px 滚动条）、`z 80 > 顶栏 50`、orb 66×66、core 7px、标注在视口内，`main opacity 0 / filter blur(5px)`、顶栏与页脚 opacity 0；亮色 `data-theme=light` 下同样成立（`--ds-color-bg-page #f5f2ea`）；⑧ `reduced-motion: reduce`：`bar display none`、点击链接 `prevented=0` 原生跳转、到达页无 `.pt-boot`、无 `.pt-veil`、无伪元素（`::before display inline`）、`main opacity 1`；⑨ 禁用 JS：`pt-boot` false、无 `.pt-bar` / `.pt-veil` DOM、`main opacity 1`、16 张 `.type-card` 齐全；⑩ 人为挂 `.pt-boot` 截图：伪元素铺满 `clientWidth × 900`、环 58×58、`pointer-events:none`；⑪ 390×844：无横向溢出（scrollWidth 390 = innerWidth）、离场遮罩全显、星盘水平居中 x=195、标注宽 148 |
| 未覆盖 / 已知边界 | 无头 Chromium 的合成帧按需推进：CSS transition 的中间帧不在无头环境逐帧采样（以过渡属性 / 时长、终态、截图与真实浏览器的持续帧为准；用截图触发帧后终态数值均正确）；真实 GUI 浏览器里目视手感（丝滑度）需人工确认一次；`file://` 下与本地 HTTP 行为一致（无 fetch、无跨域资源，仅 `location.href` + `sessionStorage`，`try/catch` 包裹）；若浏览器禁用 `sessionStorage`，到达页退化为普通直切（无引导遮罩，不报错）；后退缓存命中与否都已在 `pageshow(persisted)` 兜底清理 |
| 截图产物 | 离场遮罩暗 / 亮、390 宽离场遮罩、引导遮罩中段、结果页加载条 —— 验收时临时目录 `pt-shots/`，未进仓库 |

---

## 12.15 标题栏激活态判定修复实测台账（2026-12-26）

| 项 | 值 |
|---|---|
| 修改文件 | `pack/titlebar_inject.js`（`hostActiveKnown` / `hostSetActive` / 缓存与 `sync` 逻辑）；`pack/titlebar.go`（`procGetAncestor` / `gaRoot` / `activeNow()` / `syncState()` / `case "sync"` / 两行诊断日志）；`docs/project.md`（D25 ④ / 变更记录 / 本节）、`README.md` |
| 未改动 | `dist/`、`pack/dist/`、`build/`、`quiz/`、`pack/main.go`、`build.bat` |
| 根因 | 双源打架：页面 `window` 的 `focus` / `blur` 直接覆盖主进程 `WM_ACTIVATE` 推来的状态；WebView2 内点击内容、DOM 焦点在链接间移动、原生拖动 / 缩放循环结束时 `window` 的 `focus` / `blur` 与真实窗口激活态不一致。叠加翻页问题：每次站内翻页都重新注入脚本并 `mount()`，但翻页不触发 `WM_ACTIVATE`，Go 不会重推，初始 `doc.hasFocus()` 不可靠 |
| 修复（JS） | 新增 `hostActiveKnown`（主进程是否已回话）与 `hostSetActive(v)`（置已知 → 写 `sessionStorage['wkx2mac.active'] = '1'/'0'` → `setActive(v)`）；`window.__macSetActive = hostSetActive`；`mount()` 初始值优先取缓存、无缓存才用 `doc.hasFocus()`，末尾 `sendCmd('sync')`；`focus` / `blur` 仅在 `!hostActiveKnown` 时改状态，且都 `sendCmd('sync')`；`visibilitychange` 变可见也 `sendCmd('sync')` |
| 修复（Go） | `procGetAncestor` + `gaRoot = uintptr(2)`；`activeNow()`：`GetForegroundWindow()` 等于宿主，或 `GetAncestor(fg, GA_ROOT)` 等于宿主；`syncState()`：按 `activeNow()` / `IsZoomed` 重算并 `evalBool("__macSetActive")` + `evalBool("__macSetZoomed")`；`command` 增 `case "sync"`；`wmActivate` 与 `syncState` 各加一行 `logf`（`标题栏 WM_ACTIVATE → active=` / `标题栏 sync → active=（前台=… 宿主=…）`） |
| 构建 | `node --check pack/titlebar_inject.js` 通过；`go vet ./...` 通过；`build.bat --nopause` 全链通过（`build.py` 8 项自检全过、24 页、外链 0），`MBTI-16.exe` **10,454,016 字节**（2026-12-26 11:06，内嵌 `hostSetActive` / `wkx2mac.active` / `var EDGE = 10`） |
| 隔离页实测（无头 Chromium CDP，`tb_focus_verify.js`，12 项全过） | `mount()` 后发 `sync`；`__macSetActive(false)` → `data-mac-active=0`、三圆 `rgb(76,78,88)`、缓存写 '0'；随后触发 `focus` / `blur` 事件不再改状态（仍灰）且只发 `sync`；`__macSetActive(true)` → 三圆 `rgb(255,95,87)`；reload 后新文档先沿用缓存 '0' 再发 `sync`，主进程回 `true` 后点亮；无主进程（bind 缺失）时 `focus` / `blur` 兜底仍有效。注：`.mac-dot` 有 `transition: background-color .16s`，采样需等 ≥260ms |
| 真实 exe 实测（临时目录副本，纯 stdlib ctypes：`PrintWindow` 采三圆像素 (20,19)(40,19)(60,19) + 真实 `SetForegroundWindow` 切窗 + UIA Invoke 站内翻页，12 项全过） | ① 窗口出现（~250ms）→ 等 `app.log`「页面 JS 已执行」→ 真实前台激活 → 三圆 `(255,95,87)(254,188,46)(40,200,64)` 点亮；② UIA 预热后看到 53 条超链接（WebView2 无障碍树首次调用只返回壳层，需第二次才全）；③ 激活态下 UIA Invoke「十六型」→ 翻到 `十六型人格图谱｜WKX2's MBTI`，新文档挂载 + `sync` 后三圆**保持点亮**；④ UIA `SetFocus` 把 DOM 焦点移到链接「方法论」→ 三圆仍亮；⑤ 真实切到另一个窗口（`SetForegroundWindow` 到测试用 STATIC 窗口）→ 三圆变灰 `(76,78,88)`；⑥ 后台态下 UIA Invoke「八维」→ 翻到 `荣格八维 · 认知功能图谱`，三圆**保持灰**（不误亮）；⑦ 翻页后重新激活 → 三圆恢复点亮；⑧ `WM_CLOSE` → 进程退出码 0。`app.log` 逐行核对：`WM_ACTIVATE` 与 `sync` 的 active 值与 `GetForegroundWindow()` 一致（含 11:10:44 浏览器外部抢前台 → false → 灰；45.663 新页面 `页面 JS 已执行` 后 `sync → active=true`） |
| 边界 / 注意 | 共享桌面上其他程序（浏览器、其他应用）会随时抢走前台，期间红绿灯变灰是**正确**行为；旧版 `tb_exe_check.py` 用 `PostMessage(WM_ACTIVATE)` 人为改状态，与新的「`sync` 按 `GetForegroundWindow()` 重算」相冲突（会被随后的 `sync` 推回真值），已废弃该做法，改为真实切窗验证。Win11 DWM 圆角仍未在本机验证 |
| 回归脚本 | 测试脚本均在 agent 工作区（未进仓库）：`tb_focus_verify.js`（JS 12 项）、`tb_exe_check.py` + `uia_helper.ps1`（真实 exe 12 项）、`tb_verify.js`（热区 21 项）、`pt_verify.js`（转场 43 项） |

## 12.16 首屏 Hero 呼吸字体实测台账（P14，2026-12-26）

| 项 | 值 |
|---|---|
| 修改文件 | `build/assets/css/theme.css`（hero 区块 `.hero-line-accent` 后新增呼吸字体规则 + 打印块恢复黑字规则；二改 `.hero-particle` 为 `left/top:0; right/bottom:auto; max-width:none`）；`build/assets/js/site.js`（末尾转场 IIFE 之后新增「Hero 呼吸字体（P14）」IIFE，约 400 行，685 行起；二改 `CFG` 参数、外扩画布、`destination-out` 拖尾、`tick` 子步、闪金余温）；`docs/project.md`（D27 / P14 / 验收清单 / 变更记录四行 / 本节 / §13）、`README.md`（能力表 + exe 体积 + 已知限制） |
| 未改动 | `tokens.css`（仍 229 token）、`transitions.css`、`components.css`、`light.css`、`build.py`、`check_css.py`、`pack/*.go`、`pack/titlebar_inject.js`、`quiz*` 数据；页面结构与文案零改动，运行时外部请求仍 0 |
| 外观（CSS） | `.hero h1{position:relative;isolation:isolate}`；`.hero h1.is-breath-type .hero-line{color:transparent;-webkit-text-fill-color:transparent;text-shadow:none}`、`.hero-line-accent{background:none}`（DOM 文字仍在，读屏 / 无 JS 不变）；`::before` 呼吸光晕 `hb-aura 9s ease-in-out infinite alternate`（opacity .36↔.78、scale .97↔1.03，两层径向渐变只用 `--ds-psyche-glow-violet` / `--ds-psyche-glow-gold`）；`.hero-particle{position:absolute;left:0;top:0;right:auto;bottom:auto;z-index:1;display:block;max-width:none;pointer-events:none}`（尺寸与负偏移由 JS 内联写入；`max-width:none` 盖掉 `typography.css` 的 `canvas{max-width:100%}`）；`prefers-reduced-motion: reduce` 关光晕；打印块 `.hero-particle, .hero h1.is-breath-type::before{display:none!important}` + 两行恢复 `--ds-color-absolute-black` 实色 |
| 栅格化 | `rasterize()`：按每行真实 computed font（style / weight / size / family）/ letterSpacing 把文字重画到离屏 canvas（textBaseline middle、textAlign left、坐标 = span rect 相对 h1 + PAD）；取 `alpha > 120` 墨迹像素；`stepCss = clamp(1.05, fs*CFG.density*.0055, 3.2)`（94px → 2.03px），`inkCss/step² > MAX_PARTS(6000)` 时步长放宽到 `sqrt(inkCss/6000)`；`dotR = clamp(.62, stepCss*.34, 1.35)`（≈0.69px）；粒子 `{hx,hy,x,y,vx,vy,seed,ease,r,hot,accent,g}`，hx/hy 抖动 ±step*.3、入场散点 ±22px、初速 ±.4；`SMALL = window.innerWidth < 640`（旧版误用 `W < 640`，桌面 h1 宽 639.5 会误走小屏分支）；第二行按横向 t 分 8 档桶 `g` |
| 参数与物理 | `CFG = { density: 4, flow: 0, trail: .42, force: 1 }`（用户参考页滑杆截图）；弹簧 `(hx-x)*.024`；阻尼 `Math.pow(.865, dt)`；`tick`：`dt = min((now-last)/16.667, 10)`，拆成 `ceil(dt)` 个 `sub = dt/n` 子步逐个 `elapsed += .016*sub; step(sub)`（无头 rAF 仅 ~7fps，旧上限 2.2 帧会让物理变 0.26× 慢动作）；流场 `flowAmp = CFG.flow ? (.048+.09*breath²)*CFG.flow : 0`（`breath=.5+.5*sin(t*.62)`）→ flow 0 静置不漂移；指针斥力 `R = SMALL ? 96 : 132`，`repel = f²*2.35*CFG.force`；点击脉冲 `R = min(PAD-12, min(260, max(180, innerWidth*.22)))`（1280 宽 = 238），强度 `(1-d/R)*9*CFG.force`，金环 `r0 8 → r1 R`、时长 `.75s` 三次缓出、`stroke rgba(gold, .55*(1-k))`、线宽 `1.4*(1-k)+.3`、最多 4 道；闪金余温 `hot`：`vx²+vy² > 5.29`（>2.3px/帧）刷新 `.14s`，否则按子步时间递减；速度 >3 半径 ×1.25 |
| 画布 / 绘制 | 画布四边比标题外扩 `PAD`（桌面 250 / `<640` 150）：`OW=W+2PAD, OH=H+2PAD`，内联 `left/top=-PAD`、`width/height=OW/OH`，像素尺寸 `OW*SCALE × OH*SCALE`（SCALE = min(2, dpr)），`localXY` 按画布自身 rect 与 OW/OH 换算；每帧 `destination-out` + `fillRect(0,0,OW,OH)` 以 `rgba(0,0,0,CFG.trail)` 淡出上一帧（拖尾）；暗色 `lighter` / 亮色 `source-over`；Path2D 分桶：`ink`（暗 .34 / 亮 .55×pulse）、8 档 `grad`（暗 .36 / 亮 .60）、`hot`（暗 .40 / 亮 .62），均 × `pulse = .86+.14*sin(t*.62+.5)`（暗色 lighter 稳态 ≈ alpha÷trail：.34/.42 ≈ 0.81）；颜色全部来自 `--ds-color-text-primary / --ds-violet-300 / --ds-azure-400 / --ds-gold-400`（`MutationObserver(data-theme)` 重读） |
| 生命周期 / 降级 | `setup()` 插入 `<canvas class="hero-particle" aria-hidden="true">` + 挂 `is-breath-type`；IntersectionObserver（rootMargin 80px）离屏停 rAF；`visibilitychange` 隐藏暂停；ResizeObserver 180ms 防抖 `rasterize()`；`MutationObserver(documentElement, data-theme)` 重读颜色；`document.fonts.ready` 重建；`reducedMQ` 的 `change` → reduce 时 `destroy()` / 恢复时 `setup()`；`prefers-reduced-motion` 初始不启用（不建画布、不挂类，标题即原文字）；无 canvas 2D / 无 JS 同样原样文字 |
| 构建 | `node --check build/assets/js/site.js` 通过；`python build\build.py` 8 项自检全部通过（24 页、外链 0、死链 0 / 1953 条、HTML 1688.4 KB + 资源 1348.6 KB = 2.97 MB / 83 文件、最大页 functions-bank.html 201.4 KB）；`python build\check_css.py` 全过（229 token、6 份 CSS 0 硬编码色、2110 处 `var()` 全解析）；`go vet ./...` 通过；`build.bat --nopause` 全链通过，`MBTI-16.exe` **10,475,520 字节**（9.99 MiB / 10.48 MB，2026-12-26 18:13，SHA-256 `B782746C05826FB0B1F539E4D7CFB904050269FC962E9A08CAA2465F1C1F03A0`），`dist` 与 `pack/dist` 83 文件 SHA-256 0 差异 |
| 实测（无头 Chromium 1260，1280×900 / 390×844，`hb_verify.js`，本地 HTTP 服务 dist） | **27 项全过**：① 桌面 h1 挂 `is-breath-type`、`<canvas class="hero-particle" aria-hidden="true">` 创建，`position:absolute / pointer-events:none / z-index:1`；② 画布比标题四边各外扩 250px（h1 `[24,242,639,192]`、canvas `[-226,-8,1139,692]`）；③ 两行 `.hero-line` `fill` 透明、第二行渐变 `background:none`；④ h1 文本仍为「十六型人格图谱」；⑤ `::before` 存在且 `animation-name: hb-aura`；⑥ 画布有墨迹 `ink=8442 cover=0.011`，外扩区静置仅 93.6 / 总墨量 7702（1.2%，字形顶端略超出 h1 行框）< 3%；⑦ 墨迹 bbox `[252,244,605,431]` 落在两行行框内；⑧ 静置 0.3s `gridDiff=0.0221`（只含明暗呼吸起伏）、质心动 0.25px；⑨ 静置明暗呼吸：`sumA 7010 → 6258 → 5762 → 5563 → 5749`，峰谷差 **20.6%**（≥5%）；⑩ 悬停：洞心 30px 内墨量 **446.0 → 52.6（−88%）**；⑪ 悬停 `gridDiff=0.3596` vs 静置 `0.0221`；⑫ 指针离开 2.6s：洞心归一化墨量回到 **99%**、质心回位 0.59px；⑬ 点击脉冲（页面内逐帧录像器，pre 5 帧 / post 39 帧）：落点 44px 内归一化墨量最低 **28%**、`shapeDiff` 峰 0.154；⑭ 外扩区墨量 **85.1 → 峰 662.6**、画布边缘 2px 内峰值 **0.0**（金环与飞出粒子整圈画得下、没被裁）；⑮ 闪金：gold 像素 **808 → 峰 5792**；⑯ 约 4.5s 后聚回：归一化墨量 **101%**、`shapeDiff` 0.004（峰 0.154）、外扩区 75.0（基准 85.1）；⑰ 点顶栏切亮色：`data-theme=light`、画布仍在；⑱ 亮色粒子更深：平均亮度 208 → 70；⑲ 亮色明暗仍在呼吸 `gridDiff=0.0617`；⑳ 切回暗色；㉑ `reduced-motion: reduce`：无画布、无 `is-breath-type`、`::before` 无动画；㉒ `reduced-motion` 标题照常显示（第一行实色 `rgb(255,255,255)`、第二行渐变照常）；㉓ 禁用 JS：无画布、无类、h1 文字完整 `rgb(255,255,255)`；㉔ 390 宽：无横向溢出（overflow 0）、画布 1284×815 =（342+300）×2 ×（约 107.5+300）×2 与公式一致、字号 50.7px、`ink=30195`、bbox `[150,146,347,252]` 落在外扩 150 后的字形区域；㉕ 打印（`emulateMedia print`）：画布与光晕 `display:none`、两行 `rgb(0,0,0)`、第二行 `background:none`；㉖ 从 types.html 经站内转场进首页：画布照常创建、`is-breath-type` 在、`.pt-boot` 已清；㉗ 全程控制台报错 / 未捕获异常 0。回归：`pt_verify.js` 43 项全过 |
| 观感调参 | 首版（预算制 7600/4200、流场常开、脉冲击中半径 230 但画布=h1 框）暗色观感为发白斑点、点击金环被画布边框裁成弧线。第二版照用户给的参考页滑杆截图取 **密度 4 / 流场 0.0 / 拖尾 0.42 / 斥力 1.0**：参考页该设置下是干净、明亮、间隔清晰的规则点阵（302px 大字、gap 4px、dot 半径 1.35、静置不动、字形边缘干脆）；本站标题 94px，density 4 按字号换算 ≈2.03px 步长（一条 8px 笔画上约 4 个点）、点半径 ≈0.69px（≈步长 1/3、与参考页 1.35/4 同比例），实测静置截图即为干净点阵、两行渐变清晰。`SMALL` 改按 `window.innerWidth < 640`；画布四边外扩 250px 后点击金环（R=238）整圈都在画布里 |
| 未覆盖 / 已知边界 | 无头环境 rAF 仅约 7fps，已用子步让低帧率下物理按真实时间推进，真实 60fps 下的顺滑手感与每帧耗时未实测；`flow = 0` 时静置粒子不漂移，只有整体明暗约 10s 呼吸 + CSS 光晕 `hb-aura 9s`，若想让粒子重新缓慢流动可把 `CFG.flow` 改回 >0；亮色下粒子为深墨色、观感偏素；dpr 2 高分屏下画布约 2278×1384，内存与帧耗未实测；`hb_verify.js` 用页面内逐帧录像器抓点击脉冲瞬态（闪金只持续 1~2 帧） |
| 截图产物 | `hb-shots/`（验收时临时目录，未进仓库）：`hb-dark-settled.png`（暗色静置点阵）、`hb-dark-hover.png`（悬停空洞）、`hb-dark-burst.png`（点击脉冲：金环整圈 + 落点金屑）、`hb-light.png`（亮色）、`hb-mobile.png`（390 宽 dpr2）、`probe-dark.png`（静置全页）、`zoom-new-title.png`（2× 放大对照）、`ref-params-4-0-42-1.png`（参考页按 4/0/.42/1 渲染的对照） |

---

## 12.17 全站性能与体积优化实测台账（2026-12-26）

| 项 | 值 |
|---|---|
| 修改文件 | `build/assets/js/site.js`（零第三方重写）；`build/assets/css/{components,theme,light,typography,transitions}.css`；新增 `build/minify.py`、`build/subset_fonts.py`；`build/make_starfield.py`、`build/build.py`、`build/check_repo.py`、`build/check_css.py`、`build/tests/test_check_repo.py`、新增 `build/tests/test_minify.py`；字体 8 个 woff2 子集化（原字体备份 `build/assets/preview/fonts-full/`）；星空图换 `starfield-1600.webp` / `starfield-800.webp`；删除 `build/assets/js/vendor/`；`README.md`、`NOTICE.md`、`AGENTS.md`、`promo-video/` 数字与说明、新增 `docs/performance.md` |
| 体积 / 请求 | 首屏资源字节 9 页均值 **−39.4%**（5,367,760 → 3,250,555 B）；请求 150 → 78（中位 17 → 9）；CSS 6 源合并为 `dist/assets/css/app.min.css`（193.8 → 142.6 KB），4 个 JS 压缩，字体 235,264 → 96,180 B，星空 374,202 → 130,128 B（亮色主题不下载底图）；`dist` 74 文件 / 2,442,707 字节（2.33 MB） |
| 运行时 | 移除 GSAP / ScrollTrigger（约 116 KB），`site.js` 原生实现 IntersectionObserver 入场 / 交错、单 rAF 按需指针动效（3D 倾斜 / 磁吸 / 视差 / hero 景深，静止停表）、星点 Canvas 64×64 预渲染精灵（≤300 颗、约 20 fps）、Hero 呼吸粒子 `Path2D.rect` 合批 + 静置缓存 + 跳过物理循环（约 25 fps）、首帧后延迟 `rasterize()` / 星画布初始化；去掉 `barBegin` / `barComplete` / `pageshow` 强制回流与滚动进度重复写；View Transitions 主题切换 |
| 压缩器修复 | 自查发现首版 `minify_css` 误删 `(` 前 / `:` 前空白，会把 `@media (a) and (b)` 压成 `and(`、把 `.a :hover` 变成复合选择器；已改为只在 `{};,` 两侧、`)` 前、`:` 与 `(` 后删空白，保留 `and (` / `:not(` / `.a :hover` 的分词空格；新增 `test_minify.py` 6 条语义测试防回归 |
| 实测（最终 `ab_bench.py` 交错 3 次中位，无头 Chromium 1260 / 1440×900 / 软件光栅） | 首页字节 873,043 → 426,623（−51.1%），请求 17 → 9，空闲 3s JS **1052.3 → 60.0 ms（17.5×）**，Main 1376.1 → 371.0 ms；9 页中位字节 545,576 → 343,411，DCL 289.9 → 64.9 ms，load 359.9 → 250.7 ms；空闲 JS 均值 **368.7 → 90.2 ms（4.1×）**，中位 231.0 → 70.6 ms；星点 `drawImage` 自耗时约 73–99 → 4–10 ms；明细与局限见 `docs/performance.md`。**不宣称全项 100×**：可证的是体积 −31%~−51%、请求约减半、空闲 JS 3–18×、DCL 4.5×；少数页面空闲采样存在波动（见 `docs/performance.md` 脚注） |
| 校验 | `python build\build.py` 自检 8 项全过（HTML 1677.2 KB + 资源 708.2 KB = 2.33 MB，最大页 functions-bank.html 201.0 KB）；`check_css.py` 全过（229 token）；`check_repo.py` **38/38 通过**；`unittest` **11 项全过**（5 `test_check_repo` + 6 `test_minify`）；`smoke.py` 9 页 0 console error / 0 pageerror，主题切换无错；`ui_check.py` 滚动 / 3D tilt（`.card[data-tilt]`）/ 16 型答题结果 / 八维题库 tabs 9 & 搜索 660 项 / ViewTransition / reduced-motion 全过、ALL ERRORS 空 |
| exe | `build.bat --nopause` 全链通过（`dist` 同步 `pack/dist` 0 差异）；`MBTI-16.exe` **9,807,872 字节（9.81 MB）**，SHA-256 `6E9FC891A9C40EFFD62DFEAC77ADBCBCAA152EDA1BFA5E379535B88F66612B31`；README 与 `test_check_repo.py` 的 exe 字节事实已同步，`docs/agent-text-audit.md/.json` 已重生成 |
| 已知残余 | 无头软件光栅下个别长页面偶发 90–300 ms 原生长 task（布局 / 栅格化，非站点 JS；改前同样存在），不作为回归；真实 GPU 帧耗、DPR2 高分屏粒子画布未测；`docs/project.md` 历史章节旧数字仅作台账，不作当前真值 |

---

## 12.18 亮色背景填充、首页 3D 统一与作者主页外链台账（2026-12-26）

| 项 | 值 |
|---|---|
| 用户反馈与根因（实测取证） | ① 亮色白底太空旷；② 首页部分卡片没 3D：Playwright 读 `getComputedStyle(el).transform` 矩阵分解实测，指针到 `(85%,15%)`（目标倾角 4.2°）160ms 后 Hero `.window` 已到 3.63°，而 `.feature-grid .card` 仅 1.24°、`.type-card` 仅 1.04°——根因是 `.js .enter.is-in` 与 `.js-motion [data-stagger].is-in > *` 在入场完成后永久保留 `transform 0.85s` 过渡与 `calc(var(--i)*60ms)` 延迟，rAF 每帧新目标被 CSS transition 二次插值；且 4 个 `.axis-row` 与演示题卡 `<fieldset class="q">` 根本没有 `data-tilt`，眩光 `::after` 也只写了 `.card/.type-card/.window` |
| 3D 统一改动 | `site.js` 入场完成（或 reduced-motion / 无 IO 兜底）后给元素加 `.is-done`（CSS 只保留 `border-color/background-color/box-shadow/color/opacity` 过渡、0 延迟）；`pointerenter` 即加 `.is-tilting`（CSS `!important` 摘掉 transform/filter transition）并在未旋转状态缓存 `rect` 供整次悬停计算（避免旋转后包围盒反噬角度抖动 + 省每帧布局读）；`pointerleave` 缓动归位完成后移除 `.is-tilting` 并清空内联 `transform`。27 张首页卡片全部 `data-tilt`（Hero 1 + 特色 4 + 类型 16 + 理论速查 `.axis-row` 4 + 演示题卡改为 `<div class="q q-demo" data-tilt>` 1 + 八维横幅 1），`functions.html` 4 条姊妹功能 `.axis-row` 同步加 `data-tilt`；`[data-tilt]::after` 眩光通用化 |
| 亮色背景改动 | `light.css`：多层浅色星云渐变底 + `.psyche-grid`（24px 点阵 + 144px 坐标细格，`color-mix` 调 violet token）+ 内联 `.psyche-constellation` SVG（虚线星座折线、轨道参考圆、方点星标，呼应呼吸方块粒子）+ `.psyche-bg::before` 左侧第二个同心星环 + 右侧曼陀罗 opacity `.26` + 左下环纹 `.95` + `.psyche-grain` 改 `multiply` 显示细纸纹 + `.section-head` 细分隔线 + `.axis-row` 轻阴影；`tokens.css` 只改亮色已有 3 个 surface 值（`.82/.95/.58`），**token 总数保持 229**；暗色主题不受影响（`.psyche-grid/.psyche-constellation` 默认 `display:none`） |
| 作者主页链接 | `https://wwkkx2.github.io`（`<a href target="_blank" rel="noopener noreferrer">`）：页眉 `.gh-home`（GitHub Octocat SVG + 文本，900–1179px 只显图标、<900px 收起）、移动菜单 `.gh-menu-link`、页脚 `.footer-author`；页脚「全站不联网」文案改为精确的「页面运行零外部请求，仅在你点击链接时新标签页打开作者主页」；题库页 `零外链` 胶囊改 `零外部请求`；在 Windows exe 宿主内点击则由 `pack/main.go` 无参绑定 `__wbOpenAuthor`（`ShellExecuteW`）调系统默认浏览器打开，不弹内嵌 `_blank` 小窗、不把图鉴窗口导航走 |
| 外链白名单规则 | `check_repo.py` `dist.offline` 改为按标签解析 `href/src`（`TAG_LINK_RE` 防 `data-href` 误判）：只放行 `tag=='a' and attr=='href' and url in AUTHOR_HREFS`（`https://wwkkx2.github.io` 及带尾斜杠的精确串），同域名的 `<link>`/`<script src>`/图片/`iframe`、仿冒域名 `wwkkx2.github.io.evil.com`、http 明文一律拒绝；`dist.links` 只解析本地相对链接；`build.py` 自检 3/4 同步；新增 `build/tests/test_external_links.py` 4 个用例 |
| 验证 | `build.bat` 重建通过；`check_css.py` 全过；`check_repo.py` **38/38 通过**；`unittest` **15/15 通过**（5 `test_check_repo` + 6 `test_minify` + 4 `test_external_links`）；Playwright `verify_ui_round.py`：加载/滚动/切主题全程 **0 外部请求**、0 console/page error，6 组卡片悬停 500ms 渲染倾角全部达 `4.19° / 4.19°`（目标 `4.2°`）、`::after` 眩光 opacity 全部 `1`、离离开后归位并清掉内联 transform；亮色各背景层 `display:block` 且跨页持久；1440/1280/1180/1100/900/899/768/390/360px 页眉无溢出无重叠；`smoke.py` + `ui_check.py` 全过（reduced-motion / 答题结果 / 题库 9 tabs 与搜索 660 项均正常） |
| 产物与体积 | `dist` **74 文件 / 2,501,827 字节（2.39 MiB）**（HTML 合计 1,730.2 KB，因内联星座 SVG 与页眉页脚链接增加约 53 KB）；`MBTI-16.exe` **9,867,776 字节（9.87 MB）**，SHA-256 `27D3A4500242AD513D13BB5B161B237F7B43DB10FFE3447D5BAED3DFADA09F31`；README、宣传片 6 文件、`test_check_repo.py` `promo.facts` 变异串同步到 `9.87 MB` / `2.39 MB`；新增 `pack/main.go` `openAuthorPage`（`ShellExecuteW` 固定打开主页、无参数）+ `w.Bind("__wbOpenAuthor", ...)`，`site.js` 仅在宿主暴露该绑定时拦截点击；真实 exe 测试（从 `%TEMP%` 运行）窗口标题 `WKX2's MBTI｜十六型人格图谱`、标题栏安装、`页面 JS 已执行（渲染成功）`、内嵌 HTML/JS/CSS 含全部新内容、`CloseMainWindow` 正常退出（注：直接从项目目录 `D:\AI\...` 双击/启动会命中 `main.go` 已有的「目录受限 WebView2 起不来」环境策略，非代码缺陷）；改前备份 `D:\AI\Deepseekharness\_backups\WKX2s-MBTI_backup_pre-ui_20261226.zip`（214.39 MB，SHA-256 `A17E97520017C5ED60AD7A439F19348846D42B68BE533671809CAE2F880922E6`） |

---

## 12.19 首页滚动叙事：视差 / 滚动吸附 / 横向星廊实测台账（P15，2027-01-02）

| 项 | 值 |
|---|---|
| 需求与参考 | 用户选定 skill `scroll-motion-web` 与在线参考页，要求在现有 v1.4.0 基础之上加滚动美化，重点 3 视差滚动 / 5 滚动吸附 / 6 横向滚动；只改首页，不新增页面、不引外部请求、不动设计 token |
| 新增 `scroll.css` | `build/assets/css/scroll.css`（第 7 份 CSS，`CSS_BUNDLE_ORDER` 末尾、`check_repo.py` `CSS_FILES` 同步）：三段滚动样式全用既有 `--ds-*` token 与 `color-mix`，零硬编码色；含 `max-width:760px`、`prefers-reduced-motion`、`print` 三套降级；未新增 token（仍 229） |
| ① 视差「心灵剖面」 | 插在首页「一套框架」与「十六型图谱」之间：`<section class="px" data-px>` 240vh 舞台 + `sticky 100svh`；天空 / 星点（`_px_star_svg` seed=1507，54 圆点星 + 6 方点星）/ 月轮光晕 / 星座虚线 / 8 个漂浮八维代号 / 四层山脊 SVG（远 `PX_FAR_RIDGE`；中 `PX_MID_RIDGE` + 松树 + 观星台 `_px_mid_svg`；近 `PX_NEAR_RIDGE` + 松树 `_px_near_svg`；前 `PX_FRONT_RIDGE` + 两侧前层松树 `_px_front_svg`，viewBox 1440×520），层高 70/75/79/84svh、`bottom:360px` 出血由 `::after` 纯色填充防露边；进度 `e2=(p-.5)*2`，位移系数 far 52 / mid 96 / near 140 / front 184 px（`data-k`），halo 34/86、title 22；右上 HUD 深度环（`strokeDashoffset`）+ 百分比 + 四层位移读数。暗 / 亮两套配色（`[data-theme="light"] .px` 以 color-mix 混 violet / ink / gold）。构图经两轮实拍重排：初版四层山脊沉在视口下方（SVG 撑满含出血的盒高被放大 1.2–1.45 倍），改为 SVG 只占可见层高 + 上移四条山脊路径与观星台 / 松树坐标，并把观星台左移 46 单位、位移幅度自 62/128/212/300 降到 52/96/140/184，使 80% 进度不再底部留黑；小屏层高 62/71/76/84svh 让观星台完整入画 |
| ② 滚动吸附「四象星盘」 | 首页原「十六型图谱」4 组卡片网格替换为 4 个 `<article class="snap-slide">`（h2 与「查看全部 →」保留、16 张类型卡原样迁入）：描边大号 01–04、`ROLE 0x / 04 · 四象星盘` 眉题、角色名 + 英文 + 说明 + 主导功能 + 「查看 X 型 →」，右侧 4 张类型卡（`data-stagger` 复用既有错峰入场），每屏一个角色色大环。吸附采用**整页级** `html.snap-on{scroll-snap-type:y proximity}` + `.snap-slide{scroll-snap-align:start}`（仅在 ≥980px 且 no-preference 时由 JS 开启；放弃内层独立滚动容器，避免长页面未到位时吞掉滚轮）；右侧固定圆点胶囊（`data-snap-dots`）按 `IntersectionObserver`（rootMargin -36%/-36%，取最高 intersectionRatio）更新 `aria-current` 并切 `.is-live`，点击 `scrollTo({behavior:'smooth'})`；<980px 或 reduced-motion 为普通堆叠版式 |
| ③ 横向滚动「八维星廊」 | 首页原 `.fn-banner` 八维横幅替换为钉住横向轨道：intro 卡 + 8 张功能卡（`functions.html#fn-{slug}`；第 4 / 8 张曾为强调着色卡 `.hs-card-tint`，该着色卡已在 2027-01-02 全局换色中取消，见 §12.20）+ 收尾 CTA 卡（「开始八维自测 · 96 题」「查看荣格八维 →」「扩展题库 · 756 题」），底部 `01 / 08` 编号与进度条、提示「向下滚动 · 星廊横移」。渐进增强：默认 = 原生横滑轨道（`overflow-x:auto` + `scroll-snap-type:x mandatory`）；仅在 ≥761px 且 no-preference 时 JS 加 `.is-pinned`，`layoutHs()` 设 `hs.style.height = innerHeight + (track.scrollWidth - innerWidth)`，`updateHs` 把进度换算为 `track.translate3d(-p·max)`、进度条 `scaleX(p)`、按卡片中心最近更新编号，`track.focusin` 自动把屏外卡片滚入视口；`resize` / `load` / `fonts.ready` / `ResizeObserver` 重新量高并回写文档总高 |
| JS 接入 | `site.js` 顶部新增 `scrollHooks` 数组：`measureScroll()` → `hooks.measure()`、`paintScroll()` → `hooks.update(y)`、`onReducedChange` → `hooks.reset()`，三段与顶栏进度条 / Hero 共用同一条 passive scroll → rAF；末尾（转场 IIFE 之后）新增「首页滚动叙事（P15）」IIFE，`resetPx` / `resetHs` / 移除 `snap-on` 均可逆 |
| 构建改动 | `build.py`：新增 `import random` 与 `_px_pines / _px_star_svg / PX_CONST_SVG / PX_*_RIDGE / _px_ridge_svg / _px_mid_svg / _px_near_svg / _px_front_svg / _px_parallax_section / _index_roles_snap / _index_functions_rail`，`page_index()` 接入三段并删旧 groups / fn_chips，`CSS_BUNDLE_ORDER` 加 scroll.css；`check_repo.py` `CSS_FILES` 加入 `scroll.css` |
| 验证 | `build.py` 自检全过（26 页、HTML 2001.2 KB + 资源 886.8 KB = 2.82 MB、最大页 functions-bank.html 203.5 KB）；`check_css.py` 全过（229 token、7 份 CSS 0 硬编码色）；无头 Chromium CDP `p15_probe.js`（工作区脚本，非交付物）**25 项全过、0 console error**：桌面 1440×900 视差 20/50/80% 位移符号相反且 HUD 百分比同步、横向轨道 0 → -2063.6 → -4126.6px（max 4127）且编号 01 → 05 → 08；吸附实测滚到第 2 屏上方 140px 与越界 140px 均被原生吸附拉回第 2 屏起点（y=4436），点击第 2 个圆点平滑滚到该屏，四屏 `aria-current` 0→1→2→3；亮色切换无报错；390×844 无横向溢出（吸附 / 钉住均关闭，轨道退化为原生横滑 `scrollWidth 3390`）；目检暗 / 亮桌面三段与移动端三段截图（共 15 张） |
| 产物体积 | `dist` **78 文件 / 2,957,364 字节（2.82 MB）**；`MBTI-16.exe` **10,323,456 字节（10.32 MB）**（版本资源 `pack/winres/winres.json` 同步升至 1.5.0），SHA-256 `A39AB2C4A24AD97FEFA9C733E0F148BAF8EEA7DE8203246D9719F69DC60F1F98`；`README.md` 同步 exe 体积 / 26 张 `[data-tilt]`（原 27 含已删八维横幅）/ 7 份 CSS / 2.82 MB / 新增「滚动叙事」功能行；`AGENTS.md` 6 份 CSS → 7 份；`promo-video/compositions/s7-facts.html`、`s8-end.html` 与 `promo-video/AGENTS.md` 同步 10.25 → 10.32 MB（成片 mp4 未重渲染，画面仍为旧数字） |
| 追加修正 | 用户反馈「有些卡片咋串了 忘改配色了」：原第 4 / 8 张功能卡设计为反色卡（`background: var(--ds-color-text-primary)`），暗色主题下呈白卡、亮色主题下呈深色卡，视觉上像主题配色串了。先改为 `.hs-card-tint` 染色玻璃卡（2027-01-02 全局换色时用户进一步要求「配色要和其他的一些统一」，已去掉该特殊卡，8 张统一为 `.hs-card`，见 §12.20）。`p15_probe.js` 25 项复跑全过、0 console error，`check_css.py` 通过 |
| 已知残余 | ① promo 成片 `WKX2-MBTI-promo.mp4` 画面数字仍为 10.25 MB（未重渲染，`promo-video/AGENTS.md` 已注明只改源码不重渲染即成片为旧值）；② `color-mix` / `100svh` 需较新浏览器（与 `theme.css` / `light.css` 既有写法一致） |

---

## 12.20 全局换色：「墨青极夜 · 青瓷星辉 · 鎏金细线」（2027-01-02）

| 项 | 值 |
|---|---|
| 用户诉求 | 先指出八维星廊卡片「串色」，要求「配色要和其他的一些统一」，再要求「整体网页的配色以你的审美重写一下，美化」 |
| 统一卡片 | 删除 `build.py` `_index_functions_rail()` 的 `tint` 注入与 `scroll.css` 的 `.hs-card-tint` 规则，Se / Fe 回归统一 `.hs-card` 玻璃卡（功能色只染顶线 / 图标 / 角落光晕 / 关键词）；dist 中已无 `hs-card-tint` |
| 色板重写（`tokens.css`） | 暗色「心灵星图」由靛紫 / 藏蓝改为墨青极夜 + 青瓷 + 鎏金：`ink-0..3 #060d10 / #0a1519 / #102229 / #17323b`、`accent-500/400/300 #4ebfb0 / #7bd7c9 / #b2ede3`、`azure-400 #8cc3e2`、`teal-400 #72d2b0`、`gold-400 #e0b774`、`rose-400 #d996a7`、正文暖象牙 `#f4f0e6`（17.20:1）；亮色「晨光纸页」改为暖纸 `#f4f0e5` + 松烟墨 `#1e2a2a`（12.99:1）+ 青瓷 `#1e6e65` + 古金 `#7d5f22`；角色 / 16 型 / 八维色保留「紫 / 翠 / 青 / 琥珀」分组，按新底重新定值 |
| Token 改名（总数仍 229） | `--ds-violet-500/400/300` → `--ds-accent-500/400/300`；`--ds-psyche-glow-violet` → `--ds-psyche-glow-accent`；`components / theme / light / scroll / transitions.css`、`site.js`、`archive.js` 共替换 139 处；`azure / teal / gold / rose` 原名保留（色相名仍准确） |
| 星野底图与粒子 | `.hero-bg-img` 滤镜改 `saturate(118%) hue-rotate(-46deg) brightness(.86)`，蓝紫银河转青绿；`site.js` `readColors()` 粒子渐变换 `--ds-accent-300 → --ds-azure-400 → --ds-gold-400` 并更新回退 RGB |
| 验证 | `build.py` 自检全过（26 页、HTML 2001.2 KB + 资源 886.1 KB = 2.82 MB）；`check_css.py` 全过（229 token、7 份 CSS 0 硬编码色、3239 处 `var()` 全解析）；`check_repo.py` **40/40**；`unittest` **22/22**；`p15_probe.js` **25/25**；无头 Chromium 暗 / 亮 13 页截图目检（工作区 `recolor-shots/`，非交付物） |
| 产物体积 | `dist` **78 文件 / 2,956,532 字节（2.82 MB）**；`MBTI-16.exe` **10,322,944 字节（10.32 MB）**，SHA-256 `6F621F90AE33E4B1AF56E1111FA8ABE4232C11AD4E9624852B76D0686641CCDD`；`README.md` 同步新字节数；`docs/agent-text-audit.md/.json` 重新生成 |

---

## 12.21 模块衔接过渡柔化：舞台羽化 / 星廊去面板 / 页脚软过渡（2027-01-02）

| 项 | 值 |
|---|---|
| 用户诉求 | 「各个模块之间过渡要自然 有的地方不同模块之间衔接痕迹太明显 调整下」 |
| 实测定位 | 无头 Chromium 在 1440×900 暗 / 亮两主题下按模块边界截图（工作区 `seam_probe.js` → `seam-shots/`，非交付物）：① `.px` 视差舞台上下各有一条整宽硬边（`border-block` + `--px-sky-top` 暗色 `ink-3` 比页面底亮、亮色压掉纸面点阵；底边亮色更是一大块深青直接切到纸面）；② `.hs` 横向星廊自带 `border-block` + 实底 `linear-gradient(surface-strong → surface-soft)` 面板，与上下的星图底之间有整宽直线边界；③ `.snap-slide::before` 角色色径向晕在滑屏顶边形成色带台阶；④ `.site-footer` 整宽 `border-top` + 顶部硬起始的底色把它与 CTA 分成两块 |
| 舞台羽化（`.px`） | 去掉 `border-block`；改用 `mask-image`（`--ds-color-absolute-black` 作不透明端，非硬编码色）把整块舞台按 `--px-fade-top / --px-fade-bot` 上下渐隐：默认 96 / 112px，`.js-motion .px` 170 / 190px（240vh 钉住舞台只在进入 / 退出段落在视口内，中段不受影响）；≤760px 64 / 88px（`js-motion` 88 / 104px，`.px-copy` 底距 52 → 84px 让开底部蒙版）；reduced-motion 64 / 72px；`@media print` 清蒙版。透明渐隐直接透出页面固定星图 / 纸面底纹，无须匹配渐变底色 |
| 滑屏光晕 | `.snap-slide::before` 加同源 `mask-image`（顶 / 底各 16% 渐隐），四屏换色不再出现横带台阶；卡片与圆环不受影响 |
| 星廊去面板（`.hs`） | 删 `border-block` 与实底 `linear-gradient`；常态只留两团在盒内衰减到透明的柔光（径向半径 58%×48% / 46%×44%，边缘处 alpha 为 0，移动端与无 JS 横滑带均无边界）；`.hs.is-pinned` 用沿长盒分布的双侧柔光 + 上下各 `15vh` 的 `mask-image` 羽化（小于卡片垂直留白 19vh，卡片与 HUD 不被蒙到），进入 / 退出与页面底连续；reduced-motion 与 print 清蒙版 |
| 页脚软过渡（`.site-footer`） | `margin-top` 归零、`border-top-color: transparent`；背景改 `linear-gradient(180deg, transparent 0%, color-mix(ink-1 58%) 42%, ink-1 100%)` 缓缓沉入；`::before` 细线由整宽改为居中 `min(880px, 74%)` 两端渐隐星平线（opacity .34，亮色 .42） |
| 验证 | `build.py` 自检全过（26 页、78 文件）；`check_css.py` 全过（229 token、0 硬编码色）；`p15_probe.js` **25/25**（含 sticky 钉住、吸附、横移、亮色、移动端）；`seam_probe.js` 边界截图暗 / 亮复拍目检无硬边；`check_repo.py` **40/40**；`unittest` **22/22** |
| 产物体积 | `dist` **78 文件 / 2,958,242 字节（2.82 MB）**；`MBTI-16.exe` **10,324,480 字节（10.32 MB）**，SHA-256 `51918230B2651DE3E1016F6E4BA820F06938C28C70697687E742C78A086138E0`；`README.md` 同步新字节数；`docs/agent-text-audit.md/.json` 重新生成 |

---

## 12.22 视差舞台「心灵剖面」升级：四层 MBTI 章节 + 八维星点 + 指针景深视差（2027-01-02）

| 项 | 值 |
|---|---|
| 用户诉求 | 「把视差滚动的那页 加上一些MBTI人格相关内容 整体增加动态设计，增加滚动动画等 使其丝滑 交互性更强」 |
| 章节叙事（`.px-story`） | 原静态 `.px-lead` 保留给无 JS / 静态 / reduced-motion / 打印；`.js-motion` 下换成四章 `.px-chapter`（CSS grid 同格叠加取最大高，`.is-active` 淡入 + 上浮，离开 `opacity .32s` / `visibility` 延迟 `.32s`，进入 `.5s / .6s`）：**01 表层 · 四字母** 四组对轴胶囊（E 外向—内向 I / N 直觉—实感 S / T 思考—情感 F / J 计划—随机 P，取 `AXIS_ROW`）；**02 中层 · 八维** 8 枚 `.px-fchip` 小签（Ni Ne Si Se Ti Te Fi Fe，`--fn-color` 染功能色）；**03 深层 · 功能栈与阴影** 以 INTJ 为例，阳面四席（主导 Ni / 辅助 Te / 第三 Fi / 劣势 Se）与阴影四位（对立 Ne / 批判 Ti / 捣蛋 Fe / 恶魔 Si，虚线槽位 + 透明度 .66），数据取 `TYPE_FUNCTIONS["types"]["INTJ"]` 与 `FUNC_POS_NAME`；**04 原型 · 四象** 分析家 / 外交家 / 守护者 / 探险家四张入口卡（`--role-*` 左侧色条，`types.html#role-*`） |
| 章节联动 | `.px-steps` 四枚步骤胶囊（四字母 / 八维 / 功能栈 / 四象，`aria-current="true"` 高亮），点击按 0.13 / 0.39 / 0.65 / 0.89 进度中心平滑滚到对应章；滚动阈值 p < .26 / .52 / .78 / ≥ .78 切章（`setChapter` 同时切 `.is-active` 与步骤 `aria-current`） |
| 八维星点（`.px-fn`） | `.px-drift` 内原 8 个 `<span>` 代号升级为可交互 `<a href="functions.html#fn-{slug}">` 节点（圆点 + 代号 + 绝对定位中文名气泡，悬浮 / 键盘聚焦时浮出气泡并染 `--fn-color`，不挤动其它节点）；随第二章进度线性逐颗加 `.is-lit`（p<.26 为 0，.26–.52 线性 1→8，≥.52 全亮），与正文 `.px-fchip` 同步；错落用 `margin-top`、浮动用 `px-fn-float` 7s 交替，`.px-drift` 提至 `z-index:5` 并改为满宽居中 `left:0;width:100%;padding:0 clamp(16px,4.5vw,72px)`，横向滚动系数 `data-x` 210 → 64（全程 8 个节点留在视口内），≤760px 一排 8 个小字号并隐藏气泡，JS 在小屏把横向行程再乘 0.45（`pxDamp`） |
| 指针景深视差 | `.px` 上监听 `pointermove`（忽略 touch）归一化 ±1，按 `data-k` 深度系数叠加到现有 `applyPx(p)`：山脊 / 星空横向 `ex*(kx||ky)*0.075`、纵向 `ey*ky*0.075`，光晕 `±30 / 22px`，标题 `±4 / 3px`；`pointerleave` 缓慢归零；rAF 缓动按帧间隔 `1-0.86^(dt/16.7)`（低帧率也稳定收敛，静止即停表）；指针未介入时保持旧 `translate3d(0,…)` 输出，`p15_probe` 原断言不变 |
| 常驻环境动态（CSS） | `.px-halo::before` 80s 慢转、`::after` 6.5s 呼吸（opacity .28–.62 / scale .93–1.07）、`.px-stars-svg` 8s 微闪、`.px-window` 4.8s 窗灯呼吸；`.px-shoot` 两条流星（金→青瓷拖尾，12s / 16s 周期，仅右上星空区，关键帧 83% 后掠过 300px）；reduced-motion 全部 `animation:none` 且隐藏流星，print 隐藏舞台装饰 |
| 降级与无障碍 | `prefers-reduced-motion`：隐藏 `.px-story` 恢复 `.px-lead`、关闭全部新动画、舞台回落到 `--px-h`；`@media print` 同；无 JS 静态版式只显示导语；星点用真实 `<a>` 可 Tab / 回车进入各功能详解，悬浮同时支持 `:focus-visible`；步骤与入口卡均带 `:focus-visible` 焦点环 |
| 验证 | `build.py` 自检全过（26 页、78 文件）；`check_css.py` 全过（229 token、7 份 CSS 0 硬编码色、全部 `var()` 可解析）；`check_repo.py` **40/40**；`unittest` **22/22**；`p15_probe.js` **25/25**（原有视差位移 / HUD / 吸附 / 横移 / 亮色 / 移动端回归不变）；新增无头 Chromium `px_rich_probe.js`（工作区脚本，非交付物）**24/24**：四章激活与步骤同步（10 / 35 / 65 / 90%）、星点与功能小签点亮数（0 → 3 → 8 → 8）、文案区不压顶不出底、点击「02 八维」平滑滚到 39% 中心、悬浮星点浮出中文名气泡（宽 68px、height 25、opacity→1）、指针右下 / 左上让远层横移 ±2.3–2.7px 且光晕反向偏移、亮色四章无报错、reduced-motion 回退静态（高度 774、导语显示、章节与流星隐藏）、移动端 390×844 四章文案均在视口内且横向溢出 0；暗 / 亮 × 桌面 / 移动截图目检 |
| 产物体积 | `dist` **78 文件 / 2,978,315 字节（2.84 MB）**；`MBTI-16.exe` **10,344,448 字节（10.34 MB）**，SHA-256 `17D00E4A55468B209BD0A34FED91BFC1048C349B435327C3D5809FCBCD36E108`；`README.md` 同步（含滚动叙事行描述）、`promo-video/compositions/s7-facts.html` / `s8-end.html` 与 `promo-video/AGENTS.md` 同步 10.32 → 10.34 MB（成片 mp4 未重渲染，画面仍为旧数字）；`docs/agent-text-audit.md/.json` 重新生成 |

---

## 12.23 视差舞台「心灵剖面」去 AI 味重设计：雕版星图 / 观测手帖（2027-01-02）

| 项 | 值 |
|---|---|
| 用户诉求 | 「视差滚动这页看着ai味挺重啊 改改」 |
| 重设计方向 | 去掉第一版（e4aaf85）的发光球 / 渐变文字 / 胶囊标签 / 圆角卡片 / 英文小标题 / 流星；改以铜版星图与观测手帖为语汇：细线刻度、等高线、衬线排版、账页式分隔。全部仍在 `build/assets/css/scroll.css` 与 `build/build.py`，token 不改（仍 229）、颜色只引用既有 token |
| 天空与星盘 | `.px-sky` 删两团大径向青光，只留三段墨色渐变 + 极淡金地平辉光；删 `.px-shoot` 流星元素、样式与关键帧；星点微闪放慢至 10s（opacity .82→1）。`build.py` 新增 `import math` 与 `_px_astrolabe_svg()`（viewBox 400×400：同心圆 r192 / 156 / 120、r92 虚线圆、十字准线、72 根刻度每 15° 加长、`.px-astro-spin` 160s 顺转弧环 r142 带北向三角、`.px-astro-orbit` 90s 逆转椭圆轨道 rx150 ry54 rotate(-24) 带金色行星点、四角菱形星标、金色星核 r5.5 + 金环 r16）；`.px-halo svg` 用 `transform-box: view-box; transform-origin: 200px 200px`；位置 `top: 7%; right: 11%; width: clamp(250px, 29vw, 420px)`，颜色 `color-mix(accent-300 36%)`，亮色同源 |
| 山脊等高线 | `_px_ridge_svg` 在填充体后、松树 / 观星台之前插入 3 条同形等高线 `.px-contour`（translate y 22 / 50 / 84，opacity .42 / .3 / .2），内层建筑被同色填充覆盖不被线穿过；`.px-window` 去投影发光，脉冲 5.6s |
| 排版 | kicker 改纯中文「心灵剖面」（衬线、字距 .34em、金色、菱形前缀）；`.px-title` 衬线 `clamp(32px, 4.2vw, 56px)`、lh 1.14；第二行 `.px-line-accent` 改纯色 `--ds-gold-400`（去渐变文字）；章节眉题去掉英文：`01 · 表层` / `02 · 中层` / `03 · 深层` / `04 · 原型`，`.px-ch-t` 衬线 `clamp(21px, 1.9vw, 27px)` |
| 账页式章节 | 全部去卡片：`.px-steps` 文字标签栏（底细线，激活金色字 + `::after` 下划线 scaleX 0→1，0.45s）；`01` 四轴两列账页（max-width 500px，无框，行下细线，衬线字母 19px）；`02` 八功能 8 列账页（max-width 480px，上下 border + 列间 inset 细线，点亮 fn 色 + 6% 淡底）；`03` 两行对照表（max-width 500px，46px 标签列 + 4 列，槽位衬线 21px fn 色，阴影行 opacity .78 / .58）；`04` 角色单列目录（max-width 520px，细线分隔，`b::before` 5px 角色色菱形，`span` 等宽 11px，hover / focus 染角色色并浮出 `→`）；`build.py` 角色代号改空格连接 |
| 八维星点 | `.px-fn` 去胶囊边框 / 背景 / 浮动 / hover 光晕，改衬线小字 + 5px 旋转 45° 镂空菱形（点亮后填 `--fn-color` + 3px 16% 淡晕）；中文名改无底细线注记（border-top 1px fn 55%，衬线 11.5px，绝对定位）；错落仍用 nth-child margin，`.px-drift` top 14%（避开 kicker 与注记），`data-x=64 / data-k=34` |
| 移动端 / 降级 | ≤760px：各账页缩字号（标题 clamp(28, 8vw, 40)、轴字 16 / 10、fchip 12.5、stack 34px 标签列、role 13.5 / 9.5），星点一排 10.5px 隐藏注记，星盘 `right: 4%` `clamp(170px, 46vw, 240px)`；reduced-motion：隐藏章节、恢复导语、`.px-astro-spin / .px-astro-orbit / .px-stars-svg / .px-window` 停转、隐藏 `.px-hud` 与 `.px-cue`、舞台回落 `--px-h`；print 列表去掉 `.px-shoot` |
| 验证 | `build.py` 自检全过（26 页、78 文件）；`check_css.py` 全过（229 token、0 硬编码色）；`check_repo.py` **40/40**；`unittest` **22/22**；`p15_probe.js` **25/25**；`px_rich_probe.js`（工作区脚本，非交付物）**24/24**（reduced 断言改为检查 `.px-astro-spin` 停转；悬浮注记等待加长以适配无头低帧率）；暗 / 亮 p10–p90、星点悬浮、减少动效、移动端 p10 / p90 截图目检（工作区 `p15-shots/`） |
| 产物体积 | `dist` **78 文件 / 2,982,013 字节（2.84 MB）**；`MBTI-16.exe` **10,348,032 字节（10.35 MB）**，SHA-256 `335B9D7E5241BBC6C7DDDDE201A8EB950C02959881F0D9E41590A1BC7E928EB7`；`README.md` 同步 exe 字节与滚动叙事描述、`promo-video/compositions/s7-facts.html` / `s8-end.html` 与 `promo-video/AGENTS.md` 同步 10.34 → 10.35 MB（成片 mp4 未重渲染）；`docs/design-system.md` §15 重写；`docs/agent-text-audit.md/.json` 重新生成 |

---

## 13. 一句话交接

**两条腿都能走：网页版双击 `dist/index.html` 就是完整成品；桌面版双击 `MBTI-16.exe` 是同一个站点的单文件窗口（全盘只有这一个 exe，没有别的副本）。** 24 页（含荣格八维、三档八维测试：长版 96 / 精简版 48 / Caloz 30，以及 9 套 756 题的只读扩展题库页，暗色「心灵星图 / Psyche Atlas」与亮色「晨光纸页 / Morning Paper」双主题可顶栏切换并记忆）、页面间转场与加载反馈（P13 / D26：离场淡出 + 星盘遮罩 + 到达页引导遮罩 + 顶部加载条 + 题卡 / 结果卡 / 题库步进动画，`prefers-reduced-motion` / 无 JS / 修饰键 / 锚点 / 后退缓存全兼容）、零外部请求、答题 → 结果 → 导出 → 历史全链路打通，exe 的 7 项验收全过（§12.8）、P12 亮色主题与 D25 仿 macOS 标题栏（含圆角、隐藏右侧滚动条）已重建进 exe（10,425,344 字节，§12.13），P13 转场已随之重建（10,450,432 字节，§12.14），标题栏激活态判定修复后重建（10,454,016 字节，§12.15），首屏 Hero 呼吸字体（P14 / D27：`十六型 / 人格图谱` 栅格化为粒子点阵，参数照参考页滑杆截图 密度 4 / 流场 0 / 拖尾 0.42 / 斥力 1.0——静置干净点阵只有明暗呼吸，指针推开 + 弹簧聚回 + 点击脉冲金环 + 高速闪金，画布四边外扩 250px 金环不裁边，亮暗主题各读 token，reduced-motion / 无 JS / 打印回退普通文字）两轮修正后重建（**10,475,520 字节**，§12.16）；2026-12-26 全站性能优化（零第三方原生动效、CSS/JS 压缩、字体子集、星空 WebP 两档、延迟初始化）后重建（**9,807,872 字节**，§12.17，明细见 `docs/performance.md`），亮色背景填充 + 首页 27 卡统一 3D + 作者主页白名单外链后再重建（**9,867,776 字节**，§12.18）。唯一要记住的环境特例：**项目目录 `D:\AI\Deepseekharness\` 带沙箱 ACL，exe 在那儿双击会弹指引而不是直接开窗**——把 exe 拷到桌面 / 文档 / 任意普通目录就正常（R13）。剩下的是 P7 的 Lighthouse、三档断点逐页复核，以及 D25 里拖动 / 边缘缩放的手感人工确认。所有待办与风险见 §8、§9。2027-01-02 首页三段滚动叙事（P15：视差「心灵剖面」/ 整页吸附「四象星盘」/ 横向「八维星廊」，含 7 合 1 的 `scroll.css`）已落地并重建（**10,323,456 字节**，§12.19）；同日全局换色「墨青极夜 · 青瓷星辉 · 鎏金细线」（§12.20：暗 / 亮两套色板重写、`--ds-violet-*` → `--ds-accent-*`、星廊 8 卡统一）后重建（**10,322,944 字节**）；同日模块衔接过渡柔化（§12.21：视差舞台与星廊上下蒙版羽化、星廊去面板、滑屏光晕羽化、页脚软过渡）后重建（**10,324,480 字节**）；同日视差舞台「心灵剖面」升级为四层 MBTI 章节 + 八维星点 + 指针景深视差 + 常驻星空动态（§12.22）后重建（**10,344,448 字节**）；同日视差舞台去 AI 味重设计为「雕版星图 / 观测手帖」（§12.23：细线星盘 SVG、三圈等高线、衬线排版、账页式章节、菱形星点）后重建（**10,348,032 字节**），当前 `dist` 26 页 / 78 文件 / 2.84 MB。
