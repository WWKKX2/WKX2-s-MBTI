# 荣格八维测试题库合集（9 套 · 756 题）

把网上 7 个平台的 9 套荣格八维（cognitive functions）测试题整理成**统一 JSON + 单文件离线阅读页**，用于交叉对照与自测。

- **9 套 / 756 题**：Sakinorva 256 与 96、Michael Caloz 30、Mistype Investigator 80、Keys2Cognition 48、IDR Labs 48、才储 92、荣格斯专业版 72、荣格斯标准版 34
- **一个 HTML 读完**：双击即可打开，左侧切题库、按题干搜索、可显示 Caloz / Keys2Cognition 的功能标签
- **结构化数据**：`data/question-bank.json` 统一格式，`raw/` 保留各站原始抓取 JSON，`scripts/` 可一键重建
- **只收题，不算分**：各站计分算法与解释以原站为准，这里不提供自动计分，也没有伪造“权威分数”

> 抓取日期：2026-12-19。题干版权归各原作者 / 平台所有，**不在本项目 MIT 许可范围内**，仅作个人非商业学习整理，详见文末「版权与许可」。

---

## 一、文件清单

```
quiz/jungian-functions/
├─ 荣格八维题库合集.html     单文件离线阅读页（内嵌全部数据，约 130 KB）
├─ data/
│  └─ question-bank.json     统一题库：9 套测试 + 756 道题
├─ raw/                      各站抓取后清洗出的原始 JSON（build_data.py 的输入）
│  ├─ sakinorva256.items.json    Sakinorva 域测试 256 题
│  ├─ sakinorva96.items.json     Sakinorva 经典版 96 题
│  ├─ caloz_clean.json           Michael Caloz 29 屏原始结构
│  ├─ mistype.json               Mistype Investigator 80 题
│  ├─ k2c.json                   Keys2Cognition 48 题（含功能代码）
│  ├─ idrlabs_TEST.json          IDR Labs 页面内嵌 TEST.questions
│  ├─ apesk.json                 才储 92 题
│  ├─ mbti_sheet.json            荣格斯专业版 72 题（官方 API 原样）
│  └─ mbti_sheet_std.json        荣格斯标准版 34 题（官方 API 原样）
├─ scripts/
│  ├─ build_data.py           raw/*.json → data/question-bank.json
│  ├─ build_html.py           data + template.html → 荣格八维题库合集.html
│  └─ template.html           阅读页模板（CSS / JS 全内联，原生 JS）
└─ README.md
```

---

## 二、九套题库一览

| # | id | 测试 | 题量 | 语言 | 作答形式 | 来源 |
|---|---|---|---|---:|---|---|
| 01 | `sakinorva256` | Sakinorva 认知功能域测试 | 256 | 官方简体中文 | 5 级：不同意 ↔ 同意 | <https://sakinorva.net/test/function_bunya?lang=zh> |
| 02 | `sakinorva96` | Sakinorva 认知功能测试 | 96 | 官方简体中文 | 5 级：不同意 ↔ 同意 | <https://sakinorva.net/functions?lang=zh-hans> |
| 03 | `caloz` | Michael Caloz 认知功能测试 | 30 | 英文原版 | 二选一（5 档倾向）；2 道多选一 | <https://www.michaelcaloz.com/personality/> |
| 04 | `mistype` | Mistype Investigator CF Test v1 | 80 | 英文原版 | 左右对立陈述，连续滑块 −2 ~ +2 | <https://mistypeinvestigator.com/test/v1> |
| 05 | `k2c` | Keys2Cognition 认知人格评估（CPA） | 48 | 英文原版 | 5 级：Not Me → Exactly Me | <https://keys2cognition.com/explore.htm> |
| 06 | `idrlabs` | IDR Labs 认知功能测试 | 48 | 官方简体中文 | 5 档滑块（−1 ~ 3）：不同意 ↔ 同意 | <https://www.idrlabs.com/cn/cognitive-function/test.php> |
| 07 | `apesk` | 才储 荣格八维自我认知功能测试 | 92 | 简体中文 | 5 级：完全不符合我 → 完全符合我 | <https://www.apesk.com/jungtest/> |
| 08 | `jungus72` | 荣格斯 认知功能测试 · 专业版 | 72 | 简体中文 | 5 级：非常不同意 → 非常同意 | <https://mbti.studio/test> |
| 09 | `jungus34` | 荣格斯 认知功能测试 · 标准版 | 34 | 简体中文 | 5 级：非常不同意 → 非常同意 | <https://mbti.studio/test> |

合计 **9 套 / 756 题**，来自 7 个平台：Sakinorva 含 256 与 96 两套，荣格斯含专业版与标准版两套互不重复的题本，其余 5 个平台各一套。

各套速记：

- **Sakinorva 256（功能域）**：把每个功能拆成潜在域 / 活跃域 / 能力域 / 价值域分别计分，支持浏览器 Cookie 断点续答。
- **Sakinorva 96**：同时用 Grant/Brownsword、功能轴、Myers、Myers 字母四种算法给出类型。
- **Michael Caloz 30**：20 题核心功能对比 + 4 题定向 + 1 题四选一（类型家族）+ 1 题八选一（压力状态下表现）+ 4 题传统四维；正式测试中 A/B 顺序会随机打乱、逐屏呈现（共 29 屏）。
- **Mistype Investigator 80**：每题一对对立陈述，原站为连续滑块（步进 0.05）；答完会强制回看全部作答。
- **Keys2Cognition 48**：8 个过程各 6 题，有公开的开发报告（Dario Nardi, 2006）。
- **IDR Labs 48**：报告给出 Jung / Myers / von Franz 等 8 个功能分数。
- **才储 92**：国内流传最广的中文八维题之一，场景偏国内职场日常。
- **荣格斯 72 / 34**：原荣格斯团队维护的 MBTI.Studio 题本，专业版 72 题与标准版 34 题没有重复题目。

---

## 三、统一数据结构（`data/question-bank.json`）

```jsonc
{
  "title": "荣格八维测试题库合集",
  "generated": "2026-12-19",
  "total": 756,
  "tests": [
    {
      "id": "caloz",
      "name": "Michael Caloz 认知功能测试",
      "en": "The Michael Caloz Cognitive Functions Test",
      "count": 30,
      "lang": "英文（原版）",
      "author": "Michael Caloz",
      "url": "https://www.michaelcaloz.com/personality/",
      "tags": ["二选一", "类型家族题", "区分易混类型"],
      "scale": ["坚决选 A", "略偏 A", "中立 / 两者皆可", "略偏 B", "坚决选 B"],
      "desc": "…",
      "revealable": true,          // 是否含可显示/隐藏的功能代码
      "blocks": [ … ],             // 仅 caloz：分区标题
      "items": [ … ]
    }
  ]
}
```

每套测试共 `count` 道题，`items[]` 有 4 种形态：

| 形态 | 适用测试 | 字段 |
|---|---|---|
| 陈述题 | sakinorva256 / sakinorva96 / idrlabs / apesk / jungus72 / jungus34 / k2c | `no`, `text`；k2c 另有 `trait`（该题测量的功能，如 `Se`）；idrlabs 另有站点内部 `id` |
| 双极滑块题 | mistype | `no`, `header`（题目引导语）, `left`（左端陈述）, `right`（右端陈述） |
| 二选一 | caloz `kind: "pair"` | `no`, `block`, `q`（题干，部分题有）, `A` / `B` = `{text, trait?}` |
| 多选一 | caloz `kind: "choice"` | `no`, `block`, `name`, `opts[]` = `{label, text, trait?}` |

说明：

- `trait` 是抓取自原站源码的功能代码（如 `Te`、`Ni`），原站作答时并不展示。阅读页默认隐藏，打开「显示功能标签（会剧透）」才显示。
- `scale` 是阅读页展示的作答刻度。Mistype 原站为连续滑块（−2 ~ +2），这里按 5 个锚点（最左 / 偏左 / 居中 / 偏右 / 最右）示意，未改变题目文本。
- 荣格斯两套已按站点内部题号 `qid` 从 1 重新排序；`raw/mbti_sheet*.json` 保留接口返回原序（每次请求会打乱）。

---

## 四、使用与重建

**直接看题**：双击 `荣格八维题库合集.html`。单文件自包含，CSS / JS / 数据全部内联，不依赖本地服务器；联网时会加载思源系 Web 字体，断网自动回退到系统字体（微软雅黑 / 宋体等），不影响阅读与搜索。

**页面上能做什么**：

- 左侧 9 套测试切换（移动端为横向滑动标签）
- 顶部搜索框过滤当前题库题干（简单子串匹配，不区分大小写）
- Caloz / Keys2Cognition 右上角开关显示功能标签
- 浏览器打印（已写打印样式，隐藏侧栏与顶栏）

**重建**（Python 3.10+，仅标准库）：

```bash
cd quiz/jungian-functions
python scripts/build_data.py     # raw/*.json → data/question-bank.json
python scripts/build_html.py     # data + template → 荣格八维题库合集.html
```

`scripts/build_data.py` 的路径以脚本自身位置为基准，换目录后无需改路径。

---

## 五、抓取与清洗备注

| 测试 | 抓取方式 | 清洗要点 |
|---|---|---|
| sakinorva256 / 96 | 请求中文页面 HTML，解析 `div.item > div.mondai > p` | HTML 实体反转义，按 `#n` 重排为 1–N；96 题与 256 题均逐题校验编号连续、无重复 |
| caloz | 下载页面引用的 `sliders.min.js`，在 Node 中取出 `questions=[…]` 数组 | 去 HTML 标签、`<span class='example'>` 转「【例】」、保留选项的 `optionATrait`；拆分 `finalFunctionComparison` / `4waycomparison` / `8waycomparison` / `traditional` 为 30 道独立题 |
| mistype | 请求 HTML，按 `test.v1.questionN.header/.left/.right` 解析 80 题 | 校验 80 题三字段齐全；原页滑块 `min=-2 max=2 step=0.05` |
| k2c | 请求 `explore.htm`，解析 `.assessment-question` | 从 radio 的 `value` 前两位取功能代码（每功能 6 题，共 8×6=48） |
| idrlabs | 直连超时后经只读公共代理拿到中文页面 HTML | 提取内嵌 `var TEST = {"questions":[…]}`，48 题；原页滑块 `min=-1 max=3 step=1` |
| apesk | 请求中文页面 HTML，解析 `div.question-row` | 取 `<legend>` 为题干、radio `title` 去重为 5 级选项；校验 1–92 连续 |
| jungus72 / 34 | 调站点前端使用的公开接口 `GET https://mbti.studio/api/v1/sheet?code=Jungus&lang=zh`（标准版为 `code=Standard`） | 按 `qid` 升序还原，仅保留 `qid` 与 `title`；选项统一 5 级（非常不同意 → 非常同意） |

**没有抓的**：Sakinorva 的 256 题页面不公开每题对应的功能或四域归属，因此该套没有 `trait` 标注（也不应臆造）；各站结果页的计分逻辑、常模与解读文字未抓取。

---

## 六、版权与许可（务必看）

- 本目录下的**题目文本、题干、选项描述版权归各原作者 / 平台所有**（Sakinorva、Michael Caloz、mistype.investigator、Dario Nardi / Radiance House、IDRlabs、才储 APESK、MBTI.Studio 等），**不属于本仓库的 MIT 许可**。
- 抓取内容仅作**个人、非商业的学习整理与离线自测**；如需公开分发、商用或二次发布，请先确认各站服务条款并取得授权，或从公开仓库中移除本目录（可把 `quiz/jungian-functions/` 加入 `.gitignore`）。
- Keys2Cognition CPA 的名称与量表为 Radiance House 所有；MBTI® 为 The Myers & Briggs Foundation 的注册商标——本项目与上述机构均无隶属关系。
- 这些多数是爱好者自制或商业机构自制的公开题本，重测信度有限；除 CPA 有公开开发报告外，不能当作心理测量学意义上的“权威诊断”。结果仅供自我观察，不构成心理学评估或医学诊断。