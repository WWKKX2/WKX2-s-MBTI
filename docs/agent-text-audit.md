# Agent 可见文本审计：哪些文字赚到了它的上下文窗口

> 由 `python build/agent_text_audit.py --write` 生成（2027-01-02 14:07:12），原始数据见 `docs/agent-text-audit.json`。  
> token 计量：estimate(ascii/4 + cjk*0.7)（估算）。

## 一句话结论

默认进上下文的 agent 文本从 **不存在 AGENTS.md → 只能整读 README + 135 KB 的 project.md**，变成 **只读 1 份 448 token 的 `AGENTS.md`**；规则全部下放给 `build/check_repo.py` 的 40 条可执行不变量，其中 40/40 条在沙盒里注入违规后被当场抓住（4.2 秒）。数值类事实改由 `python build/check_repo.py --facts` 按需输出（129 token），不再抄进正文。

**新规则回放到改动前的备份快照上有 12 条 FAIL**：`css.hardcoded`、`css.external`、`dist.pages`、`dist.assets_mirror`、`dist.js_syntax`、`repo.ci`、`docs.agents`、`docs.promo_pointer`、`docs.readme_facts`、`promo.facts`、`pair.contract`、`dist.local_data`。其中 `docs.readme_facts`、`promo.facts` 是文字里的数字当时已经和实物对不上（旧文本本身就错，见 3.2）；`docs.agents`、`docs.promo_pointer`、`repo.ci` 是缺契约（没有根 AGENTS.md、宣传片 AGENTS 是 8 KB 框架手册且与 CLAUDE.md 重复、CI 没跑这些检查）。

## 1. 语料账本：改前 vs 改后

| 文件 | 角色 | 改前 token | 改后 token | 说明 |
|---|---|---:|---:|---|
| `AGENTS.md` | instruction | —（无） | 448 | agent 入口（新建，机器校验命令与路径） |
| `promo-video/AGENTS.md` | instruction | 2067 | 250 | 宣传片 agent 规则（原 8.2 KB 框架手册） |
| `promo-video/CLAUDE.md` | instruction | 2066 | 30 | Claude 入口（原与 AGENTS.md 近乎逐字重复） |
| `README.md` | user+agent | 4413 | 6154 | 功能 / 构建 / 仓库结构 / 数字 |
| `docs/project.md` | spec+log | 32617 | 37192 | 决策 + 带日期实测台账 + 变更历史 |
| `docs/design-system.md` | spec+log | 3709 | 4972 | 设计系统与各阶段实测记录 |
| `docs/wireframe.md` | spec | 11511 | 11511 | 区块与线框 |
| `docs/design-audit.md` | spec | 6241 | 6241 | 模板解剖（P2） |
| `docs/visual-assets.md` | spec | 1436 | 1436 | 视觉资产清单 |
| `docs/brief.md` | spec | 1355 | 1355 | 需求原点 |
| `promo-video/SPEC.md` | spec | 1358 | 1358 | 宣传片分镜与规格 |
| `promo-video/STORYLINES.md` | spec | 681 | 681 | 三条候选故事线 |
| `promo-video/REVIEW.md` | spec | 2217 | 2217 | 宣传片验收记录 |
| `quiz/README.md` | reference | 1555 | 1555 | 题库来源 / 计分 / 许可 |
| `quiz/jungian-functions/README.md` | reference | 2606 | 2606 | 八维题库整理说明 |
| `quiz/问卷-中文版.md` | reference | 1165 | 1165 | 纸质问卷版 |
| `build/assets/fonts/README.md` | reference | 688 | 949 | 字体来源与 OFL |
| `content/extraction-report.md` | reference | 1803 | 1803 | 抓取抽取报告 |
| `NOTICE.md` | reference | 983 | 1045 | 版权归属 |
| **合计（改前已存在的 18 份）** | | **78471** | **82520** | 去掉可执行化/重复后的净变化 |

- `promo-video/AGENTS.md` 与 `CLAUDE.md` 原本几乎是同一份框架手册：91 行 / 91 行，其中 82 条非空行完全重复 → 现改为「一份项目规则 + 一行指针」。
- 未纳入语料：`.workbuddy-ai/memory/*`、`16personalities_pages/`、`deepseek_harness/`（个人归档/记忆，不入库）、题库 `raw/` 原站题面与许可原文（数据/法务文本，非指令）。

## 2. 从「文字」变成「代码 / 类型 / lint / 测试」的清单

每条规则都是 `build/check_repo.py` 里一个返回违规列表的函数；`build/tests/test_check_repo.py: MUTATIONS` 为每条规则准备了至少一种「故意搞坏」的变异。

| 规则 id | 区域 | 它取代的文档说法 | 变异测试 |
|---|---|---|---|
| `data.types` | data | types.json 的 16 型 / 4 角色 / 8 板块结构约定（README 仓库结构、project.md §3） | ✅ 抓到：删掉最后一个类型 |
| `data.type_files` | data | 「每型 8 个板块、正文块类型白名单、非空」的抽取与校验口径 | ✅ 抓到：INTJ 少一个板块 |
| `data.functions` | data | 「8 功能 × 4 节、颜色 token 必须 --ds-fn-*」 | ✅ 抓到：Ni 颜色 token 写错 |
| `data.type_functions` | data | 「16 型功能栈与阴影功能总表（理论推导）」——改为由四字母现场推导比对 | ✅ 抓到：INTJ 辅助功能 Te 改成 Ti |
| `data.oejts` | data | 「OEJTS 16 个正负号不能错位 / 常数与区间」纠错记录（§12.13） | ✅ 抓到：Q1 系数 +1 改 -1 |
| `data.ipip50` | data | 「IPIP-50 五因子正反向键计数、中点 30、范围 10–50」 | ✅ 抓到：P1 正反向键 + 改 - |
| `data.jungian8` | data | 「8 功能 × 6 题（正反各 3）、权重 4/3/2/1、clamp(50+25·fit)」 | ✅ 抓到：J01 dir 1 改 -1 |
| `data.k2c_zh` | data | 「Keys2Cognition 48 题中文对照齐全」 | ✅ 抓到：删掉第 48 条中文对照 |
| `data.question_bank` | data | 「9 套 756 题；K2C 48 / Caloz 30 接入计分；Caloz 24 计分 + 4 对照 + 2 选择」 | ✅ 抓到：题库少一道题 |
| `score.oejts` | score | 「全 5→INFP 20/32/20/28、全 1→ESTJ 28/16/28/20、全 3→ISFJ 24×4、示例→INTJ」黄金向量 | ✅ 抓到：score.py 的 EI 常数 30→29 |
| `score.ipip50` | score | 「全选 3 每因子 30 分（中点）」 | ✅ 抓到：IPIP-50 中点 30→31 |
| `score.jungian8` | score | 「全选 3 全型 50；Fi/Ne/Si/Te 极端向量 → ENFP 100 且四型并列」 | ✅ 抓到：主导权重 4→3 |
| `score.balance` | score | 「三档每功能题数：精简 6 / 长版 12 / Caloz 6」 | ✅ 抓到：K2C 一题标签改成 Ni（分布失衡） |
| `css.tokens` | css | 「229 个 --ds-* 变量、亮色只由 data-theme 切换、不用 prefers-color-scheme」 | ✅ 抓到：删掉 --ds-z-veil 定义 |
| `css.hardcoded` | css | 「tokens.css 之外 0 处硬编码颜色」 | ✅ 抓到：light.css 硬编码 #abcdef |
| `css.closure` | css | 「全部 var() 引用可解析（含注入/宿主白名单）」 | ✅ 抓到：light.css 引用不存在的变量 |
| `css.external` | css | 「CSS 零外链、无 @import、相对路径」 | ✅ 抓到：transitions.css 加 @import |
| `css.self_check` | css | 「python build/check_css.py 退出码 0」 | ✅ 抓到：fonts.css 引用不存在的字体文件 |
| `dist.pages` | dist | 「共 26 个 HTML 页面」 | ✅ 抓到：删掉 dist/404.html |
| `dist.clean` | dist | 「产出里没有 TODO / 示例 / 占位 / lorem」 | ✅ 抓到：dist/method.html 塞入 TODO |
| `dist.offline` | dist | 「零外部请求：无外链、无绝对路径、运行时 JS 无网络 API」 | ✅ 抓到：dist/index.html 加外链 |
| `dist.links` | dist | 「零死链（1905→1953 条）」 | ✅ 抓到：dist/method.html 加死链 |
| `dist.nojs` | dist | 「无 JS 仍整页可读：每型 8 板块」 | ✅ 抓到：INTJ 详情页少一个板块 |
| `dist.assets_mirror` | dist | 「dist 资源是 build/assets 的镜像」 | ✅ 抓到：dist/assets/css 多出源 light.css（未打包产物） |
| `dist.js_syntax` | dist | 「运行时 JS 语法有效」（原先只靠浏览器手测） | ✅ 抓到：quiz.js 语法损坏 |
| `pack.policy` | pack | 「Go 静态单文件 + 仅回环随机端口；关闭只允许 Dispatch + Destroy，禁止 Terminate()」 | ✅ 抓到：main.go 里调用 Terminate() |
| `pack.titlebar` | pack | 「EDGE=10、三色交通灯 #ff5f57/#febc2e/#28c840、激活态与 sync 命令契约」 | ✅ 抓到：EDGE 10→5 |
| `pack.exe` | pack | 「exe ≤ 12 MB 体积预算」 | ✅ 抓到：exe 膨胀到 13 MB |
| `pack.dist_sync` | pack | 「pack/dist 每次从 dist /MIR，exe 内嵌的是最新站点」 | ✅ 抓到：pack/dist 落后于 dist |
| `repo.gitignore` | repo | 「归档 / 加工产物 / exe / 宣传片工程不入库」 | ✅ 抓到：.gitignore 去掉 /deepseek_harness/ |
| `repo.ci` | repo | 「CI 必须跑 build.py、check_css.py、check_repo.py、unittest 并检查 dist 漂移」 | ✅ 抓到：ci.yml 去掉 check_repo 步骤 |
| `docs.agents` | docs | 「AGENTS.md 只写能被解析验证的命令与路径，≤ 3000 字符」 | ✅ 抓到：AGENTS.md 引用不存在的脚本 |
| `docs.promo_pointer` | docs | 「框架手册交给已安装的 skill，promo AGENTS ≤ 1500 字符、CLAUDE 只做指针」 | ✅ 抓到：promo-video/AGENTS.md 膨胀 1600 字 |
| `docs.readme_facts` | docs | 「README 数字必须与实测一致（页数 / token / 文件数 / exe 字节 / 题库 / 正文块）」 | ✅ 抓到：README 把 229 个 token 写成 225 |
| `docs.local_links` | docs | 「文档内本地链接不失效」 | ✅ 抓到：README 的 LICENSE 链接失效 |
| `promo.structure` | promo | 「37.5 s / 1920×1080 / 8 场景首尾相接 / 确定性无随机与时间 API / 素材存在」 | ✅ 抓到：s1 场景混入 Math.random |
| `promo.facts` | promo | 「画面数字与实测一致：exe MB、9 套 756 题、96·48·30、26 页」 | ✅ 抓到：s8 把 26 页离线站点写成 25 页 |
| `promo.artifact` | promo | 「成片 ≥ 40 MB」 | ✅ 抓到：成片被截成 1 字节 |
| `pair.contract` | pair | 「配对功能页与 5 种结构形态、非打分承诺」（原设计意图仅散见于规划文本） | ✅ 抓到：把主导互通形态分支错分为双轨并行 |
| `dist.local_data` | localdata | 「续答/摘抄/收藏跨页 localStorage 键名一致、导入备份格式与隐私说明一致」 | ✅ 抓到：压缩后的档案备份 schema 版本被改坏 |

## 3. 经验证据

### 3.1 变异测试：规则不是摆设

在仓库的临时沙盒副本上，对每条规则执行其变异（改坏 JSON 字段 / 翻转系数 / 注入外链 / 删页面 / 篡改数字…），要求「未变异时 PASS、注入后 FAIL、还原后再 PASS」。本次本地结果：**40/40 条被抓住**，0 条因缺可选依赖跳过，未抓到 0 条，耗时 4.2 秒。

复现：`python -m unittest discover -s build/tests -v`（CI 同款步骤，见 `.github/workflows/ci.yml`）。

### 3.2 回放到改动前快照：旧文本本来就有的错与缺口

| 规则 | 改动前快照上的结果 | 抓到的问题 |
|---|---|---|
| `css.hardcoded` | FAIL | 缺 CSS 文件 scroll.css |
| `css.external` | FAIL | 缺 build/assets/css/scroll.css |
| `dist.pages` | FAIL | 缺页面：['archive.html', 'pair.html']；HTML 数 24（应 26） |
| `dist.assets_mirror` | FAIL | dist/assets/css 应只有 app.min.css，实际 ['components.css', 'light.css', 'theme.css', 'tokens.css', 'transitions.css', 'typography.css']；dist/assets/js 应只有 ['archive.js', 'jungian-bank.js', 'jungian-quiz.js', 'pair.js', 'quiz.js', 'site.js']，实际 ['jungian-bank.js', 'jungian-quiz.js', 'quiz.js', 'site.js']；dist/assets/js/jungian-bank.js 未压缩（2320 ≥ 源 2320）；dist/assets/js/jungian-bank.js 仍含块注释 |
| `dist.js_syntax` | FAIL | 缺 JS 文件：['build/assets/js/pair.js', 'build/assets/js/archive.js', 'dist/assets/js/pair.js', 'dist/assets/js/archive.js'] |
| `repo.ci` | FAIL | ci.yml 缺步骤：['python build/check_repo.py', 'unittest'] |
| `docs.agents` | FAIL | 缺根目录 AGENTS.md |
| `docs.promo_pointer` | FAIL | promo-video/AGENTS.md 8228 字符，超出 1500 预算（框架手册交给已安装的 skill）；promo-video/AGENTS.md 未指向 ../build/check_repo.py；promo-video/CLAUDE.md 必须是指向 AGENTS.md 的指针（≤3 行、≤240 字符） |
| `docs.readme_facts` | FAIL | README.md 缺与实测一致的事实串：'83 个文件 / 2.97 MB' |
| `promo.facts` | FAIL | s7-facts.html 写的 10.42 MB ≠ 当前 exe 10.48 MB；s8-end.html 写的 10.42 MB ≠ 当前 exe 10.48 MB；s7-facts.html 缺 '10.48 MB'；s8-end.html 事实行应为 'MBTI-16.exe · 10.48 MB · 24 页离线站点 · 0 外部请求' |
| `pair.contract` | FAIL | 缺配对功能文件：build/pair_model.py；缺配对功能文件：build/assets/js/pair.js；缺配对功能文件：dist/pair.html |
| `dist.local_data` | FAIL | 缺文件：build/assets/js/pair.js |

具体到数字：旧 README 写「82 个文件 / 2.92 MB」（实测 83 个 / 2.97 MB）、目录注释写「225 个设计 token」（实测 229）；旧宣传片画面写「10.42 MB」（当前 exe 10,475,520 字节 = 10.48 MB）。这些都在本次被 lint 抓住并改正，此后由 CI 看守。

另有 28 条规则在旧快照上已经 PASS：它们守住的是既有事实（24 页、零外链、零死链、无硬编码颜色、Go 外壳策略等），只是此前靠人肉和零散脚本检查，现在收拢成同一入口。

### 3.3 上下文成本：四个典型任务改前要读多少、改后要读多少

| 任务 | 改前（整读这些文档） | 改后（AGENTS.md + 命令输出） | 省下 |
|---|---:|---:|---:|
| 新会话入门（先读什么） | 37030 token | 1704 token（文件 448 + 输出 1256） | **35326 token（95%）** |
| 改样式 / 设计 token | 40739 token | 704 token（文件 448 + 输出 256） | **40035 token（98%）** |
| 改计分 / 题库 / 八维数据 | 41191 token | 924 token（文件 448 + 输出 476） | **40267 token（98%）** |
| 改宣传片（promo-video） | 8389 token | 341 token（文件 250 + 输出 91） | **8048 token（96%）** |

「改后」的 token 里包含真实运行 `python build/check_repo.py --facts`（129 token）和 `--list` 的输出（全文 1127 token，按区域过滤后更少）。

### 3.4 哪些文字仍然值得占上下文（留下来的理由）

留下来的只有两类，都可以被审计：

1. **机器查不了的判断**：视觉意图（`docs/design-system.md` 的主题/配色依据）、需求原点（`docs/brief.md`）、宣传片故事线（`promo-video/SPEC.md` / `STORYLINES.md`）、决策与风险（`docs/project.md` 的决策表）。它们没有「正确与否」可断言，所以不再被默认加载，只在做对应改动时按需打开。
2. **会过期的事实**：页数 / token 数 / exe 字节 / 题量 / 画面里的数字。全部迁到 `--facts` 与 `docs.readme_facts`、`promo.facts` 两条 lint 之下：改错了会 CI 变红，而不是悄悄错在文档里。

默认加载的 `AGENTS.md` 自身也在规则之下：`docs.agents` 强制它 ≤ 3000 字符，且反引号里出现的每个 `*.py / *.md / *.bat / ...` 路径必须真实存在；`docs.promo_pointer` 强制 `promo-video/AGENTS.md` ≤ 1500 字符、`CLAUDE.md` 只是一行指针。

## 4. 当前机器可测事实（`--facts` 摘要）

| 指标 | 值 |
|---|---|
| pages | 26 |
| dist_files | 78 |
| dist_mb | 2.82 |
| tokens | 229 |
| css_files | 7 |
| woff2 | 8 |
| svg | 27 |
| types | 16 |
| blocks | 1264 |
| bank_sets | 9 |
| bank_items | 756 |
| oejts_items | 32 |
| ipip_items | 50 |
| jungian8_items | 48 |
| exe_bytes | 10322944 |
| exe_mb | 10.32 |

> 注：`exe_sha256` 与分块统计在 JSON 里；本文件由脚本生成，不要手改个别数字——重跑 `--write`。

