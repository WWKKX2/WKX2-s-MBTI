# 内容抽取质量报告

> 由 `content/extract.py` 自动生成，勿手改。数据源：`16personalities_pages/`（只读）。

## 1. 总量

| 指标 | 值 |
|---|---|
| 类型数 | 16 |
| 板块数 | 128 |
| 内容块（p/h2/list/quote/pullquote） | 1264 |
| 英文正文字符合计 | 410151 |
| 中文引文字符合计 | 18921（单篇 889–1800） |

## 2. 每型 8 板块字符数（英文正文，不含小标题）

| 类型 | introduction | strengths | relationships | friends | parents | careers | work | conclusion | 合计 |
|---|---|---|---|---|---|---|---|---|---|
| INTJ | 6091 | 3828 | 4341 | 4127 | 3817 | 4727 | 4789 | 276 | 31996 |
| INTP | 5051 | 3334 | 4871 | 3255 | 4619 | 5171 | 4700 | 271 | 31272 |
| ENTJ | 3991 | 3393 | 3594 | 2774 | 2942 | 2801 | 4310 | 284 | 24089 |
| ENTP | 4185 | 3639 | 3155 | 4137 | 2580 | 3641 | 4212 | 281 | 25830 |
| INFJ | 4274 | 3217 | 3519 | 3789 | 4002 | 4923 | 4686 | 369 | 28779 |
| INFP | 3987 | 4764 | 5032 | 3803 | 4149 | 3526 | 4093 | 727 | 30081 |
| ENFJ | 3918 | 3228 | 4255 | 3832 | 3833 | 3561 | 3238 | 239 | 26104 |
| ENFP | 3515 | 3944 | 4790 | 3869 | 3817 | 3959 | 4653 | 656 | 29203 |
| ISTJ | 3693 | 3710 | 3364 | 2724 | 2715 | 3432 | 4474 | 757 | 24869 |
| ISFJ | 4214 | 3543 | 4061 | 3833 | 3290 | 4007 | 4212 | 247 | 27407 |
| ESTJ | 2657 | 3924 | 3098 | 3438 | 2671 | 2892 | 3460 | 701 | 22841 |
| ESFJ | 3676 | 2953 | 3126 | 2566 | 3092 | 2285 | 2956 | 710 | 21364 |
| ISTP | 4320 | 3202 | 2616 | 2518 | 2406 | 3091 | 2661 | 703 | 21517 |
| ISFP | 4066 | 2552 | 3126 | 2825 | 3071 | 2850 | 3009 | 668 | 22167 |
| ESTP | 3405 | 3202 | 2620 | 2501 | 2650 | 2827 | 3268 | 690 | 21163 |
| ESFP | 3814 | 3004 | 3176 | 2266 | 2090 | 3086 | 3350 | 683 | 21469 |

## 3. 噪声剔除

抽取只取 `article.main.description`，导航/侧栏/页脚天然在边界外。边界内被丢弃的节点：

| 节点 | 丢弃次数 | 说明 |
|---|---|---|
| `img` | 144 | 插画/动画（D7：不得复用 16p 素材） |
| `animation` | 144 | 插画/动画（D7：不得复用 16p 素材） |
| `zh:img` | 16 | 插画/动画（D7：不得复用 16p 素材） |
| `zh:animation` | 16 | 插画/动画（D7：不得复用 16p 素材） |

正文层命中促销/导航文案并被丢弃（`Premium` 命中的块就是 16p 的付费引导段，已随结语切除一并丢弃）：

- `Premium`：13 次

## 4. 结语页转化文案切除

16p 在 16 个 `conclusion` 页末尾写了自己的付费引导（“At 16Personalities, we’ve spent years…”、“This is not a trick…”、“Read on.”）。这些句子不是类型描述，按句截断：保留标记之前的整句，前缀不足 120 字符则整块丢弃，只留类型收束段落。

| 类型 | 保留块 | 丢弃块 | 丢弃内容（截断） |
|---|---|---|---|
| INTJ | 1 | 7 | Those misunderstandings end here. What you have ；In reading through this personality profile, you；Chances are you’ve accepted this as part of who  …（另 4 段） |
| INTP | 1 | 3 | What you have read so far is just an introductio；If you feel understood right now, it’s because y；That’s why we’ve made it our mission to help INT |
| ENTJ | 1 | 5 | At some point in reading through your results, y；Chances are, you’ve accepted that as part of who；This is no date-of-birth gimmick, and no, we did …（另 2 段） |
| ENTP | 1 | 5 | At some point in reading through your results, y；Chances are, you’ve accepted that as part of who；This is no date-of-birth gimmick, and no, we did …（另 2 段） |
| INFJ | 2 | 3 | What you have read so far is just an introductio；If you feel understood right now, it’s because y；That’s why we’ve made it our mission to help INF |
| INFP | 3 | 6 | What you have read so far is just an introductio；This is not a trick. You felt understood because；To do that, you need to have a plan, a personal  …（另 3 段） |
| ENFJ | 1 | 3 | What you have read so far is just an introductio；If you feel understood right now, it’s because y；That’s why we’ve made it our mission to help ENF |
| ENFP | 3 | 6 | What you have read so far is just an introductio；You felt understood because you were. At 16Perso；Here’s the truth: you’re not alone. Whatever cha …（另 3 段） |
| ISTJ | 2 | 4 | What you have read so far is just an introductio；This is not a trick. You felt understood because；But in order to do that, you need to have a plan …（另 1 段） |
| ISFJ | 1 | 3 | What you have read so far is just an introductio；If you feel understood right now, it’s because y；That’s why we’ve made it our mission to help ISF |
| ESTJ | 2 | 4 | What you have read so far is just an introductio；This is not a trick. You felt understood because；But in order to do that, you need to have a plan …（另 1 段） |
| ESFJ | 2 | 4 | What you have read so far is just an introductio；This is not a trick. You felt understood because；But in order to do that, you need to have a plan …（另 1 段） |
| ISTP | 2 | 4 | What you have read so far is just an introductio；This is not a trick. You felt understood because；But in order to do that, you need to have a plan …（另 1 段） |
| ISFP | 2 | 4 | What you have read so far is just an introductio；This is not a trick. You felt understood because；But in order to do that, you need to have a plan …（另 1 段） |
| ESTP | 2 | 4 | What you have read so far is just an introductio；This is not a trick. You felt understood because；But in order to do that, you need to have a plan …（另 1 段） |
| ESFP | 2 | 4 | What you have read so far is just an introductio；This is not a trick. You felt understood because；But in order to do that, you need to have a plan …（另 1 段） |

## 5. 校验项

- ✅ 通过 16 型 × 8 板块全部落位（128 个）
- ✅ 通过 每个板块 block 列表非空
- ✅ 通过 无异常短板块（<1200 字符，不含结语）：0 个
- ✅ 通过 结语板块切除后仍 ≥200 字符：0 个不达标
- ✅ 通过 结语板块残留转化文案：0 处
- ✅ 通过 板块标题与存档 h1 一致（8 个固定标题）
- ✅ 通过 中文引言 16 篇齐全且各含 ≥3 个中文小标题
- ✅ 通过 板块中文名齐全（8/8）
- ✅ 通过 中文要点齐全（128/128 条）
- ✅ 通过 与 for-ai.md 官方表交叉校验（角色/昵称/四维）：差异 0 条
- ✅ 通过 最终正文内残留促销/导航标记：0 处
- ✅ 通过 英文板块内无中文残留：0 处

## 6. 已知限制

1. **中文只到「板块名 + 一句要点 + 四段引言」**（D10-a）：8 个板块中文名与 128 条中文要点是本项目译文（`content/zh_overrides.json`），存档中文站只有引言页，没有这些中文原文；引言、类型名、标语是存档原文。
2. **子标题保留英文**：128 个板块内共 253 个 h2 子标题，属于正文层级，按 D10-a 不翻译。
3. **强调与划线一并压平**：`<strong>/<em>` 只保留文字，不保留加粗斜体语义，避免正文层携带 16p 的排版主张。
4. **插画与动画全部丢弃**：见第 3 节统计；站点图形按 D7 自制。
5. **A/T 变体不单独成页**：存档 16 篇 A/T 对比文章是空壳（669 字符），不能支撑内容，故本站只做 16 个四字母类型，身份维度仅在方法论页说明。
