# WKX2's MBTI · 十六型人格图谱

**把公开可读的 16 型人格资料，重做成一套能离线阅读、能答题、能量分、能导出报告的静态站点，并封成约 10 MB 的 Windows 单文件 exe。**

![License](https://img.shields.io/badge/license-MIT-blue.svg)
![Python](https://img.shields.io/badge/python-3.10%2B-3776AB.svg)
![Go](https://img.shields.io/badge/go-1.22%2B-00ADD8.svg)
![Runtime requests](https://img.shields.io/badge/运行时外部请求-0-success.svg)
![Pages](https://img.shields.io/badge/GitHub%20Pages-ready-2d5f9e.svg)

![WKX2's MBTI](docs/assets/hero.png)

> 在线版：<https://wwkkx2.github.io/WKX2-s-MBTI/>（Pages 由 Actions 自动发布 `dist/`）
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

一个**纯静态**的 MBTI 图鉴站：共 26 个 HTML 页面（首页 1 / 类型总览 1 / 类型详情 16 / 荣格八维 1 / 八维测试 1 / 扩展题库 1 / 配对实验室 1 / 本地档案室 1 / 测试 1 / 方法论 1 / 404 1），
不依赖后端、不请求 CDN、不写 Cookie，双击 `dist/index.html` 就能读完全部正文——把 JS 全禁掉也一样完整。

同一份 `dist/` 被 Go 的 `//go:embed` 打进 `MBTI-16.exe`，用 WebView2 起一个独立窗口，
断网、中文路径、含空格目录、端口被占这四种情况下都能正常启动。窗口外框由 Go 去掉了原生标题栏，
换成自绘的仿 macOS 标题栏：左上红黄绿「红绿灯」（悬停出 × / − / ⤢、失焦变灰）、居中标题、空白处拖动 / 双击最大化、
四边四角 10px 热区缩放（2026-12-26 由 5px 按用户反馈放大，更好瞄准），窗口四角为仿 macOS 圆角（半径 10px，随 DPI 缩放：Win11 走系统 DWM 抗锯齿圆角，Win10 走窗口区域裁剪，最大化时自动变直角），右侧页面滚动条也被隐藏（仿 macOS 覆盖式滚动条：不占宽度、不可见；滚轮 / 键盘 / 触控板滚动与顶部阅读进度条照常）。这套标题栏只在 exe 宿主注入，
静态站、GitHub Pages 与导出报告不受影响。

## 能做什么

| 能力 | 实现 |
|---|---|
| 16 型图鉴 | 每型 8 个板块（人格 / 优缺点 / 职场 / 恋爱 / 朋友 / 亲子 / 同事 / 总结），共 1264 个正文块、41 万字符 |
| 荣格八维 | Ni/Ne/Si/Se/Ti/Te/Fi/Fe 八种认知功能原创详解 + 四对姊妹功能 + 16 型功能栈与阴影功能总表；类型页与测试结果页同步展示功能栈（理论推导，非实测） |
| 八维自测 | 独立页面，三档共用 1–5 计分标尺：**长版 96 题**（原创 48 + Keys2Cognition CPA 48，中英对照）、**精简版 48 题**（原创，8 功能 × 6 题正反各 3）、**Caloz 原版 30 题**（英文原版，前 24 题两两对比计功能分，后 6 题记录不计分）；题序随机、作答不显示功能标签；输出八项功能原始分/相对均值与按功能栈加权（4/3/2/1）的 16 型拟合前三、匹配指数、并列提示、本机历史、单文件 HTML 报告 |
| 扩展题库 | `functions-bank.html` 收录工作区整理的 9 套原站题面（共 756 题），支持题库切换与题干搜索；Keys2Cognition 与 Michael Caloz 已接入八维测试，其余 7 套仅作题面阅读对照（未公开计分键，不猜标签、不自动计分） |
| 在线测试 | 简版 OEJTS 32 组双极题，或完整版 82 题（OEJTS 32 + IPIP-50 50 句陈述题，附加情绪稳定性参考分）；每次开始随机打乱题序，一题一屏，本机 JS 计分，不出网 |
| 结果导出 | 单文件 HTML 报告 + 1080×1350 PNG 分享卡片（十六型测试，均含认知功能栈）；八维自测三档均可导出单文件 HTML 报告（文件名带题量，如 `MBTI-八维-ENFP-96题-报告.html`）；全部在浏览器 Blob 里生成 |
| 测试历史 | `localStorage` 保留最近 20 条快照（`wkx2mbti.history.v1` 十六型、`wkx2mbti.jungian8.v1` 八维，记录带 `mode` 区分 48/96/Caloz；回看用当时快照，不随改版走样；旧版无 `mode` 的 48 题记录按精简版回看），可单删 / 清空 |
| 断点续答与键盘 | `test.html` 与 `functions-test.html` 作答中实时把档位、随机题序、已选答案与当前题号写入本机暂存键（`wkx2mbti.resume.type.v1` / `wkx2mbti.resume.jungian.v1`）；中途关窗或刷新后重新打开会出现「继续上次作答」恢复卡，题序与勾选状态严格还原，正常出结果自动清除；答题页支持 `1–9` 直选可见选项、`←` / `→` 翻上一题 / 下一题，开始卡与结果卡下键盘不越界触发 |
| 段落摘抄 | 16 个类型详情页的中文导读块与 8 个板块中文要点外附「☆ 摘抄」一键收藏；正文任意文字（含英文原文）用鼠标选中后会弹出「☆ 摘抄选中内容」浮动条；全部摘抄写入本机 `wkx2mbti.clips.v1`，在档案室可按关键词 / 类型 / 板块筛选、写自动保存的个人备注、导出 Markdown，点「回到原文」精确滚回对应段落并高亮（英文摘抄自动展开英文正文；在类型页内部点目录锚点不会误退中文速览） |
| 配对实验室 | `pair.html`：任意两型（16 × 16 = 256 组合，全部在浏览器本地重算）按四字母对照与阳面功能栈（主导 / 辅助 / 第三 / 劣势）推导结构报告，可切换 4 种语境（亲密关系 / 友谊相处 / 职场协作 / 职业方向）查看存档中文导读原文与 8 板块中文要点，另有「逐段并排对照」视图；不输出「配对成功率 / 适配百分比」这类伪数字，只给可核对的计数与原文引文；可导出配对 HTML 报告与 1080×1350 PNG 卡片、收藏组合；默认组合 INTJ × ENFP 由构建期预渲染，无 JS 也能读 |
| 本地档案室 | `archive.html`：汇总本机十六型四维趋势图、八维雷达图与历次均值增减、段落摘抄与备注、收藏的配对组合；JSON 全量备份与导入恢复（带 schema 校验）；数据全部留在浏览器 `localStorage`，不出网 |
| 断网可用 | 字体、图形、底图与全部动效脚本本地化，运行时外部请求 **0** 条 |
| 功能交叉与沟通提示 | `pair.html` 报告含 4×4 阳面功能交叉矩阵（同频 / 同根异向 / 异质三态）、主导互通与优势补位配对、每条都标注触发依据（basis）的沟通提示，以及存档中文要点译文与英文金句出处；URL hash（如 `pair.html#a=INFJ&b=ENTP&ctx=careers`）可直接分享指定组合与语境；Python 参考模型（`build/pair_model.py`）与浏览器 JS 逐字段对账一致 |
| 无 JS 可读 | 正文为服务端预渲染 HTML，脚本只负责动效与交互 |
| 单文件 exe | Go 静态二进制 + WebView2，10.35 MB（10,348,032 字节），冷启动约 120–158 ms，关窗即退，单实例锁；无原生标题栏，左上角仿 macOS 红绿灯标题栏 + 圆角边框 |
| 首屏呼吸标题 | 首页「十六型 / 人格图谱」两行大标题由 canvas 粒子点阵拼成（按真实字形栅格化，点间距 ≈2px、点半径 ≈0.7px）：参数照参考页滑杆（密度 4 / 流场 0 / 拖尾 0.42 / 斥力 1.0）——静置时干净的点阵只有整体明暗在约 10s 呼吸，指针靠近按距离推开笔画、离开沿弹簧聚回字形，点击释放一次径向脉冲 + 扩散金环、高速粒子闪金；画布四边比标题外扩 250px（小屏 150px），金环与飞出的粒子完整可见不被裁；配色从亮暗主题 token 读取，`prefers-reduced-motion` / 无 JS / 打印自动回退为普通文字 |
| 亮暗主题 | 默认暗色「心灵星图」，顶栏太阳 / 月亮按钮切换亮色「晨光纸页」；支持 View Transitions 的浏览器从按钮中心圆形揭示过渡，其余直接切换；偏好写入 `localStorage`（`wkx2mbti.theme`），`<head>` 内联脚本先设 `data-theme` 防闪烁，不跟随系统 |
| 页面转场 · 加载反馈 | 多页静态站上的连续转场：点击站内链接旧页淡出失焦 → 星盘加载遮罩合上（标注目的地，如「正在前往 · 十六型人格」）→ 到达页引导遮罩自动揭开 + 新页渐清；顶部 2px 加载条按真实加载进度推进；测试题卡步进、开始卡 / 结果卡、题库 tab 切换均有轻入场。`prefers-reduced-motion` 下不拦截点击、不播任何动画；修饰键 / 新标签 / 下载 / 同页锚点原样放行；无 JS 仍整页可读 |
| 滚动叙事（首页三段） | ① **视差「心灵剖面」**（雕版星图 / 观测手帖气质）：240vh 钉住舞台（sticky 100svh），四层山脊（远 / 中 / 近 / 前，各带独立视差系数）叠三圈同形等高线、松林与观星台，星点、星座虚线、观星台随滚动错位；右上是细线星盘（同心圆、72 根刻度、反向旋转椭圆轨道与金色行星点、旋转弧环与北向三角），天空只留极淡金色地平辉光，不再有发光球、流星与玻璃胶囊；四层 MBTI 章节以账页式排版（细线分隔、无卡片）随进度淡入切换（`01 · 表层` 四字母对轴 → `02 · 中层` 八维功能 → `03 · 深层` INTJ 阳面四席与阴影四位对照表 → `04 · 原型` 四象角色目录行），衬线排版 + 金色纯色标题，顶部 4 枚文字式步骤标签（激活金色下划线）可点击平滑跳到对应章；空中 8 个八维星点是菱形标记 + 衬线代号，随第二章进度逐颗点亮成各自功能色并浮出细线中文注记、点击进 `functions.html#fn-*` 详解，与正文八枚功能账页同步；指针在舞台内移动时叠一层按深度缩放的景深视差（帧间隔指数缓动），星盘刻度环与轨道常驻慢转、星核与窗灯呼吸，右上 HUD 实时显示深度环与四层位移读数（px），减少动效时 HUD 随舞台一并隐藏；② **整页滚动吸附「四象星盘」**：原「十六型图谱」升级为 4 屏整页滑屏（分析家 / 外交家 / 守护者 / 探险家），桌面端 `scroll-snap-type: y proximity` 轻吸附对齐屏首，右侧固定圆点胶囊按 `IntersectionObserver` 高亮当前屏、点击平滑滚到对应屏，每屏描边大号 + 角色色星环 + 4 张类型卡错峰入场；③ **横向滚动「荣格八维星廊」**：八维横幅升级为钉住舞台的横向轨道（intro 卡 + 8 张功能卡 + 收尾 CTA 卡，8 张统一同款玻璃卡），垂直滚动换算为 `translate3d` 横移，底部编号 01–08 与进度条联动，键盘 Tab 聚焦屏幕外卡片会自动滚入视口。三段共用既有的单条 passive scroll → rAF 调度，静止即停表；小屏（<980px 吸附、<761px 横移）、`prefers-reduced-motion` 退化为静态版式或原生横滑，无 JS 完整可读，打印样式隐藏舞台装饰并把视差舞台还原为导语段落 |

设计语言照用户提供的暗色模板重建，并深化为「心灵星图 / Psyche Atlas」深度心理学主题；2026-12-19 追加亮色「晨光纸页 / Morning Paper」（`light.css` + `[data-theme="light"]` token 覆盖）：229 个 `--ds-*` 设计变量、8 个本地 woff2 字体（按站点实际用字做子集化，235 KB → 96 KB）、
27 个自制几何 SVG（16 型图形 + 8 个八维功能图形 + 品牌标 / favicon / 星云，全部 `currentColor`，不引用任何第三方插画）。动效全部原生实现（零第三方运行时）：IntersectionObserver 入场、单 rAF 指针交互（3D 倾斜 / 磁吸 / 视差）、Canvas 星点与呼吸粒子标题、首页三段滚动叙事（视差 / 滚动吸附 / 横向星廊，见上表；新增 `scroll.css` 一份样式与 `site.js` 末尾的 P15 模块，与顶栏 / 进度条 / Hero 共用同一条 scroll → rAF 钩子），`prefers-reduced-motion` / 无 JS / 打印三路降级。
亮色「晨光纸页」背景叠加纸面点阵与坐标细格、内联星座连线与方点星标、左右同心星环及 `multiply` 细纸纹（纯静态 CSS / SVG，零运行时开销、亮色 token 保持 229 个不变）；首页所有卡片（Hero 预览窗、4 张特色卡、16 张类型卡（已迁入四象星盘滑屏）、4 张理论速查卡、演示题卡，共 26 张 `[data-tilt]`）统一使用同一套倾角、抬升、眩光与 rAF 补间，并在入场结束后清理 `transform` 过渡避免滞后。页眉、移动菜单与页脚提供作者主页链接 `https://wwkkx2.github.io`（仅用户点击时在新标签页打开的 `<a href>` 导航；页面加载仍然 0 外部资源请求，`dist.offline` 白名单只放行这一条精确 `<a href>` 并拒绝同域资源引用）。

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
python build/build.py          # content/*.json + quiz/*.json → dist/，跑完自动 8 项自检
python build/check_css.py      # 设计 token 自检：变量闭包 / 对比度 / 字号阶梯
python build/check_repo.py     # 不变量总检（数据 schema / 计分黄金向量 / dist / exe 策略 / 文档数字）
python -m unittest discover -s build/tests   # 变异测试：逐条注入违规，证明每条规则真的会报错
```

`python build/check_repo.py --facts` 输出仓库当前实测数字（页数 / token / exe 字节 / 题库题数），是文档数字的唯一真值。
`build.py` 构建资源阶段会把 7 份 CSS 合并压缩为单文件 `assets/css/app.min.css`、把 6 个运行时 JS 去注释压缩，字体子集化由 `build/subset_fonts.py` 完成（需 `fonttools` + `brotli`，生成物已入库，日常构建无需安装）。

连 exe 一起重建（Windows，需 Python 3.10+ 与 Go 1.22+）：

```bat
build.bat
```

`build.bat` 五步：建站 → `robocopy dist pack\dist /MIR` → `go-winres make`（可选：生成图标 / 版本号 / manifest 资源，并同步到 `pack\` 供 Go 嵌入）→
`go build -H=windowsgui -s -w` → 打印产物体积。Go 用便携版或 PATH 里的都行，
`D:\Dev\Go` 这类作者本机路径只作为优先探测项，找不到会自动回落到 `PATH`。

## 仓库结构

```
WKX2-s-MBTI/
├─ build/                    构建期代码与站点源资产
│  ├─ build.py               JSON + 模板 → 26 页 HTML，含死链/无JS/八维/三档八维测试/扩展题库/配对实验室自检
│  ├─ check_css.py           设计 token 自检
│  ├─ check_repo.py          仓库不变量规则（40 条，--list / --facts / --json）
│  ├─ tests/                 check_repo 的测试 + 变异证明
│  ├─ make_assets.py         16 型 + 8 个八维功能几何 SVG + 品牌标 + favicon
│  ├─ make_ico.py            exe 图标（多尺寸 ico）
│  ├─ make_starfield.py      星空底图调色压缩（PNG → 1600 / 800 两档 WebP）
│  ├─ minify.py              CSS / JS 压缩器（纯标准库，供 build.py 打包产物）
│  ├─ subset_fonts.py        woff2 字体子集化（fonttools，原始字体存 assets/preview/fonts-full）
│  ├─ pair_model.py          配对实验室参考模型：256 组合的结构推导（阳面功能栈 / 共有功能 / 主导互通），build.py 与测试共用
│  └─ assets/                css / js（零第三方运行时：site · quiz · jungian-quiz · jungian-bank · pair · archive） / fonts（子集 woff2） / svg / img
├─ content/                  结构化内容
│  ├─ types.json             16 型总表：代号 / 别名 / 角色色 / 四维倾向
│  ├─ types/*.json           每型 8 板块正文（16 份）
│  ├─ functions.json         荣格八维：8 个功能的原创详解（4 感知 / 4 判断）
│  ├─ type_functions.json    16 型功能栈：阳面 4 位 + 阴影 4 位 + 每型解读
│  ├─ zh_overrides.json      中文标题 / 引言 / 要点覆盖
│  └─ extract.py             从抓取存档抽取 → 上述 JSON（需自备存档，见下）
├─ quiz/                     题库与计分
│  ├─ oejts_items.json       32 题中英对照 + 维度归属 + 计分系数
│  ├─ ipip50_items.json      50 题 IPIP-50（完整版用）：英文原题 + 官方中文译本 + 计分键 + 四维映射
│  ├─ jungian8_items.json    48 题八维自评（本项目原创）：8 功能 × 6 题（正反各 3）+ 计分与拟合规则
│  ├─ jungian_k2c_zh.json    Keys2Cognition 48 题的中文对照（长版 96 题用）
│  ├─ jungian-functions/     工作区整理的原站题库：9 套 756 题（question-bank.json + raw/ + 阅读页）；其中 K2C 48 题、Caloz 30 题接入八维测试，9 套全部收入扩展题库页；版权归原平台，非 MIT
│  ├─ mini_ipip_items.json   20 题 Mini-IPIP（大五交叉校验，未接入网站）
│  ├─ 问卷-中文版.md          可直接照做的版本
│  └─ score.py               计分脚本，无第三方依赖
├─ pack/                     Go 外壳
│  ├─ main.go                WebView2 窗口 + 内置 HTTP 服务 + 单实例锁
│  ├─ titlebar.go            仿 macOS 标题栏：窗口子类化、工作区最大化、窗口命令与原生拖拽循环
│  ├─ titlebar_inject.js     注入 exe 宿主的标题栏 CSS / DOM / JS（红绿灯与缩放热区）
│  ├─ winres/                图标、版本号、manifest
│  └─ dist/                  构建时从 ../dist 镜像（.gitignore）
├─ dist/                     构建产物：26 页 + 资源，78 个文件 / 2.84 MB（跟随仓库，Pages 直接发布它）
├─ docs/                     文档
│  ├─ project.md             项目文档：决策表 / 带日期的历史台账（快照，不是当前真值）
│  ├─ design-system.md       229 个设计 token 与「心灵星图 / 晨光纸页」双主题层说明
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
| 动效 | 原生 rAF + IntersectionObserver + CSS 转场（`transitions.css` · `scroll.css`） | 零第三方库（已移除 116 KB 的 GSAP / ScrollTrigger）：入场观察器、3D 倾斜 / 磁吸 / 视差共用一个按需启停的 rAF 循环，静止即停表；首页视差 / 滚动吸附 / 横向星廊三段滚动叙事通过 `scrollHooks` 挂进同一条 passive scroll → rAF；页面间转场、加载条、题卡 / 结果卡步进走 CSS 关键帧 + `site.js` 点击委托；`prefers-reduced-motion` 与不支持时整体降级 |
| 构建优化 | 纯标准库压缩 + 字体子集 + WebP 重压 | CSS 7 合 1 压缩、JS 去注释压缩、woff2 子集化、星空底图 1600 / 800 两档 CSS 背景（亮色主题不下载底图）；改动前后对比见 [docs/performance.md](docs/performance.md) |
| 外壳 | Go 1.22+、`jchv/go-webview2` | 静态二进制 + `//go:embed`，无需 C 编译器 |
| CI/CD | GitHub Actions | push 校验 dist 与源码同步；dist 变更自动发布 Pages |

## 内容来源与许可边界

- **代码 / 样式 / 自制 SVG**：MIT，见 [LICENSE](LICENSE)。
- **16 型正文与中文引言**：抽取自 16Personalities 公开页面，版权归 NERIS Analytics Limited，
  **不在 MIT 范围内**，仅作个人非商业的学习整理；未使用其 logo、插画与动画。
- **荣格八维文案、功能图形与自编题目**：`content/functions.json`、`content/type_functions.json`、`quiz/jungian8_items.json`、`quiz/jungian_k2c_zh.json` 与 `build/assets/js/jungian-quiz.js` 的原创部分、`build/assets/js/jungian-bank.js` 为本项目原创（依据 C. G. Jung《心理类型》与通行功能栈 / 阴影功能模型），随代码一同按 MIT 发布；自编 48 题与拟合公式未经独立信效度检验。
- **第三方八维题本**（`quiz/jungian-functions/`，9 套 756 题）：题目文本版权归各原作者 / 平台所有（Sakinorva、Michael Caloz、Mistype Investigator、Dario Nardi / Radiance House、IDR Labs、才储 APESK、MBTI.Studio 等），**不属于本项目 MIT 许可**，仅作个人非商业学习整理与离线自测；现已随站点分发：K2C 48 题用于长版 96 题（中文对照为本项目翻译）、Caloz 30 题用于 Caloz 模式、全部 9 套收入扩展题库页。各原站计分算法、常模与解读未收录；本站计分只是按题面标签做的探索性换算，不是原站官方结果。若公开分发或商用，请自行确认各站条款。
- **OEJTS 1.2 题项**：CC BY-NC-SA 4.0，**不得商用**，衍生作品沿用同许可。
- **IPIP-50 / Mini-IPIP（IPIP）**：公有领域；IPIP-50 中文采用 IPIP 官网收录的 Sih-Ci Jhu 繁体译本（仅繁转简，措辞未改）。
- 完整版的「OEJTS + IPIP 等权合成」与四维映射由本站定义，未经独立信效度验证，详见方法论页。
- 字体 OFL 1.1、Go 与 WebView2 的许可：明细见 [NOTICE.md](NOTICE.md)。站点运行时不包含任何第三方 JavaScript。

> 抓取存档 `16personalities_pages/`（25 MB / 334 文件）**不随仓库分发**。
> 想从零重建 `content/` 的话，按 `content/extract.py` 里的路径约定自行准备该目录。

**本项目是个人项目，与 Myers & Briggs Foundation、The Myers-Briggs Company、NERIS Analytics Limited 均无隶属关系。**
测试结果仅供自我观察，不构成心理学评估或医学诊断。

## 已知限制

- 首屏粒子标题用它自己的 2D 画布逐帧绘制（桌面约 5000 颗可见粒子、上限 6000，画布四边比标题外扩 250px / 小屏 150px），只在标题进入视口且页面在前台时运行；物理按真实时间推进（低帧率自动拆子步），静置且无交互时跳过物理循环、缓存 Path2D 以约 25fps 只重绘呼吸，交互 / 聚回时回到 60fps；高分屏（dpr 2）下约 2300×1400 的画布开销未在低端设备实测。流场拨到 0 后静置时粒子不漂移、只有明暗在呼吸，想让粒子缓慢流动可把 `site.js` 里 `CFG.flow` 改为大于 0。亮色主题下粒子改为深墨色，观感比暗色更素。
- 默认暗色，可点顶栏按钮切到亮色「晨光纸页」并用 `localStorage` 记忆；不自动跟随系统 `prefers-color-scheme`。导出的离线 HTML 报告仍为暗色单主题。
- 中文只覆盖标题、引言与要点，正文保留英文原文——这是存档里中文内容的实际覆盖度决定的。
- 测试为 OEJTS / IPIP-50 自报式量表，OEJTS 原作者声明不作可靠性保证；完整版合成分也没有经过独立验证，结果页已注明。
- 荣格八维功能栈是由四字母类型按通行理论推导的对应关系，不是八维实测结果；OEJTS / IPIP-50 只测四维，测不出八维，页面与报告均已注明。独立八维测试提供 48 / 96 / 30 三档：精简版 48 题与加权公式由本站自编；长版 96 题加入 Keys2Cognition 48 题（英文原题 + 中文对照）；Caloz 30 题为英文原版。三档都未做信效度、重测信度或常模检验，匹配指数不是概率，仅作自我探索参考。
- 第三方八维题库中其余 7 套（Sakinorva 256 / 96、Mistype 80、IDR Labs 48、才储 92、荣格斯 72 / 34）的原站未随题面提供逐题功能标签或计分键，扩展题库页只做只读题面浏览与搜索，不猜标签、不自动计分。该目录版权归原平台，公开分发前请确认来源条款。
- `file://` 下 Chrome 系浏览器可能限制部分字体加载，建议用 `start.cmd` 或 exe。
- Lighthouse 尚未在 CI 中跑（离线 `file://` 场景不可测，需起本地 HTTP 服务）。
- 三档断点（375 / 768 / 1440）只做过 360 px 容器溢出检查，未逐页复核。

---

<sub>English: A fully offline, single-file-distributable MBTI type atlas (26 static pages) with a built-in quiz (quick 32-item OEJTS, or full 82-item OEJTS + IPIP-50, shuffled per attempt), a Jungian 8-function test in three modes (96-item long form = 48 original + 48 Keys2Cognition CPA with Chinese glosses; 48-item original short form; 30-item Michael Caloz original), a searchable 9-set / 756-item extended question bank page (only K2C and Caloz are scored; the other 7 sets are read-only because their scoring keys are not bundled), weighted stack fit to 16 types, local history with legacy v1 compatibility, HTML report export, automatic resume and keyboard shortcuts, bookmarkable paragraph clips with back-to-source highlighting and personal notes, a pair lab for 256 type pairs with 4x4 function matrix and side-by-side comparison, and a local archive page with JSON backup/restore, a Jungian eight cognitive functions module, and a Go + WebView2 Windows shell. No backend, no CDN, zero runtime network requests. Content © 16Personalities; OEJTS items under CC BY-NC-SA 4.0 — non-commercial use only; IPIP items are public domain; third-party Jungian question texts (Sakinorva, Michael Caloz, Keys2Cognition / Radiance House, IDR Labs, APESK, MBTI.Studio, Mistype Investigator) remain © their authors, personal non-commercial use only; original Jungian function texts, 48 short-form items and matching formula are original to this project. Code MIT.</sub>
