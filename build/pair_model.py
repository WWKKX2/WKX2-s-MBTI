#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""双人配对与并排对照的结构推导参考模型（纯标准库）。

定位与边界：
  · 所有结论都由类型四字母、Grant/Brownsword 阳面功能栈（type_functions.json）
    与存档原文导语/金句（types/*.json、zh_overrides.json）确定性推导。
  · 不输出「配对成功率 / 适配百分比」这类无法证伪的数字；只给出可核对的计数
    （同向维度数、共有阳面功能数、主导互通与劣势补位关系对数）与原文引文。
  · build/build.py 用本模块预渲染 pair.html 的默认组合；前端 pair.js 用同一套
    规则在本地实时重算；测试要求 Python 与 JS 输出一致。

view 模式：
  · rel     —— 关系视角（四字母对照 + 功能栈动力学 + 沟通提示 + 当前语境存档对照）
  · compare —— 逐段并排对照（中文导读原文逐段并排 + 8 板块中文要点并排）
"""
from __future__ import annotations

import html
import json
from pathlib import Path

AXIS_ORDER = ["EI", "SN", "TF", "JP"]
STACK_KEYS = ["dominant", "auxiliary", "tertiary", "inferior"]
STACK_POS_SHORT = ["主导", "辅助", "第三", "劣势"]
SHAPE_KEYS = ["mirror_self", "same_pool", "first_last_swap", "dom_bridge", "dual_track"]

CONTEXTS = [
    {"key": "relationships", "name_zh": "亲密关系", "name_en": "Romantic Relationships",
     "short": "亲密", "intro": "把各自的节奏、表达与情感需求摆在台面上看"},
    {"key": "friends", "name_zh": "友谊相处", "name_en": "Friendship",
     "short": "友谊", "intro": "看友情里的亲近方式、相处密度与边界感"},
    {"key": "work", "name_zh": "职场协作", "name_en": "Work Habits",
     "short": "职场", "intro": "看协作分工、决策节奏、反馈与执行习惯"},
    {"key": "careers", "name_zh": "职业方向", "name_en": "Career Paths",
     "short": "职业", "intro": "对照彼此看重的工作环境、动机与路径偏好"},
]
CONTEXT_BY_KEY = {c["key"]: c for c in CONTEXTS}

SHAPE_META = {
    "mirror_self": ("同型镜像", "两人四字母与阳面功能栈完全一致，天然容易理解彼此的思路与节奏，但盲点和压力反应也高度重叠。"),
    "same_pool": ("同组阳面栈 · 顺序重排", "双方前四位由同一组四个功能组成，只是使用优先级与熟练顺序不同：你视为主角的，可能是对方的配角。"),
    "first_last_swap": ("首尾互换 · 主导对劣势", "A 的主导恰好是 B 的劣势、B 的主导也恰好是 A 的劣势：一方毫不费力的能力正是另一方最吃力的地方。"),
    "dom_bridge": ("主导互通 · 同核或呼应", "双方共享主导功能，或一方的主导思维落在另一方前两位的能力区里——存在天然的「听懂彼此在说什么」的桥梁。"),
    "dual_track": ("双轨并行 · 各有主航道", "双方的主导路径不在彼此前两位内，各自用不同的方式切入世界；理解差异比追求一致更省力。"),
}


def esc(s) -> str:
    return html.escape(str(s), quote=False)


def attr(s) -> str:
    return html.escape(str(s), quote=True)


def load_model(root: Path) -> dict:
    content = Path(root) / "content"
    tdoc = json.loads((content / "types.json").read_text(encoding="utf-8"))
    zh = json.loads((content / "zh_overrides.json").read_text(encoding="utf-8"))
    tfunc = json.loads((content / "type_functions.json").read_text(encoding="utf-8"))
    fdoc = json.loads((content / "functions.json").read_text(encoding="utf-8"))
    types = {t["code"]: t for t in tdoc["types"]}
    docs = {}
    for t in tdoc["types"]:
        docs[t["code"]] = json.loads((content / "types" / (t["slug"] + ".json")).read_text(encoding="utf-8"))
    return {
        "root": Path(root),
        "order": [t["code"] for t in tdoc["types"]],
        "types": types,
        "docs": docs,
        "roles": tdoc["roles"],
        "axis_meta": {a["key"]: a for a in tdoc["axis_meta"]},
        "sections_meta": {s["key"]: s for s in tdoc["sections"]},
        "section_order": [s["key"] for s in tdoc["sections"]],
        "zh_leads": zh.get("leads", {}),
        "tf": tfunc["types"],
        "positions": tfunc["positions"],
        "functions": {f["id"]: f for f in fdoc["functions"]},
        "fn_order": [f["id"] for f in fdoc["functions"]],
        "fn_groups": {g["key"]: g["name_zh"] for g in fdoc.get("groups", [])},
        "fn_attitudes": {a["key"]: a["name_zh"] for a in fdoc.get("attitudes", [])},
    }


def lead_of(m: dict, code: str, ctx: str) -> str:
    sec = next(s for s in m["docs"][code]["sections"] if s["key"] == ctx)
    return m["zh_leads"].get(code, {}).get(ctx, sec.get("lead_zh", ""))


def excerpt(m: dict, code: str, ctx: str) -> dict:
    doc = m["docs"][code]
    sec = next(s for s in doc["sections"] if s["key"] == ctx)
    pq = next((b for b in sec["blocks"] if b.get("type") == "pullquote"), None)
    if pq is None:
        pq = next((b for b in sec["blocks"] if b.get("type") == "quote"), None)
    en_open = next((b["text"] for b in sec["blocks"] if b.get("type") == "p"), "")
    quote = None
    if pq is not None:
        quote = {"text": pq["text"], "by": pq.get("by", ""), "kind": pq["type"]}
    return {
        "title_zh": sec["title_zh"],
        "title_en": sec["title_en"],
        "lead_zh": lead_of(m, code, ctx),
        "quote": quote,
        "en_open": en_open,
        "source_file": sec.get("source_file", ""),
    }


def intro_blocks(m: dict, code: str) -> list:
    out = []
    for s in m["docs"][code]["intro_zh"]["sections"]:
        paras = [b["text"] for b in s["blocks"] if b.get("type") == "p"]
        quotes = [{"text": b["text"], "by": b.get("by", ""), "kind": b["type"]}
                  for b in s["blocks"] if b.get("type") in ("quote", "pullquote")]
        if not paras and not quotes:
            continue
        heading = s.get("heading") or ("引言" if s.get("kind") == "lead" else "")
        out.append({"heading": heading, "kind": s.get("kind", "section"), "paras": paras, "quotes": quotes})
    return out


def _fn_name(m: dict, fid: str) -> str:
    return m["functions"][fid]["name_zh"]


def _label_of_letter(t: dict, letter: str) -> str:
    for item in t.get("letters", []):
        if item.get("letter") == letter:
            return item.get("label_zh", "")
    return letter


def analyze(m: dict, a_code: str, b_code: str, ctx: str) -> dict:
    """对 (A, B, 语境) 做确定性结构分析。非对称字段（视角/文案里的 A、B）随顺序交换而互换。"""
    if a_code not in m["types"] or b_code not in m["types"]:
        raise ValueError("未知类型代码：%r, %r" % (a_code, b_code))
    if ctx not in CONTEXT_BY_KEY:
        raise ValueError("未知语境：%r" % ctx)

    ta, tb = m["types"][a_code], m["types"][b_code]
    sa = list(m["tf"][a_code]["stack"])
    sb = list(m["tf"][b_code]["stack"])
    pos_zh_full = [p["name_zh"] for p in m["positions"][:4]]

    axis_rows = []
    for ak in AXIS_ORDER:
        la, lb = ta["axes"][ak], tb["axes"][ak]
        axis_rows.append({
            "axis": ak,
            "name_zh": m["axis_meta"][ak]["name_zh"],
            "name_en": m["axis_meta"][ak]["name_en"],
            "a_letter": la, "b_letter": lb,
            "a_label": _label_of_letter(ta, la),
            "b_label": _label_of_letter(tb, lb),
            "same": la == lb,
        })
    same_axes = sum(1 for r in axis_rows if r["same"])

    matrix = []
    same_count = 0
    attitude_count = 0
    for i in range(4):
        row = []
        for j in range(4):
            fa, fb = sa[i], sb[j]
            if fa == fb:
                kind, label = "same", "同频"
                same_count += 1
            elif fa[0] == fb[0]:
                kind, label = "attitude", "同根异向"
                attitude_count += 1
            else:
                kind, label = "distinct", "异质"
            row.append({"fa": fa, "fb": fb, "kind": kind, "label": label})
        matrix.append(row)

    shared = []
    for i, fa in enumerate(sa):
        if fa in sb:
            j = sb.index(fa)
            shared.append({"fn": fa, "name_zh": _fn_name(m, fa), "ia": i, "ib": j,
                           "pos_a": STACK_POS_SHORT[i], "pos_b": STACK_POS_SHORT[j]})

    # 同位置但内外倾相反（如 A 主导 Ni、B 主导 Ne）
    same_pos_flip = []
    for i in range(4):
        if sa[i] != sb[i] and sa[i][0] == sb[i][0]:
            same_pos_flip.append({"pos": STACK_POS_SHORT[i], "fa": sa[i], "fb": sb[i]})

    dom_links = []
    if sa[0] == sb[0]:
        dom_links.append({
            "kind": "same_dom", "fn": sa[0],
            "text": "双方主导功能都是 %s（%s）——接收与处理世界的第一反应相同。" % (sa[0], _fn_name(m, sa[0])),
        })
    else:
        if sa[0] in sb[:2]:
            j = sb.index(sa[0])
            dom_links.append({
                "kind": "a_dom_in_b", "fn": sa[0], "pos_b": j,
                "text": "A 的主导 %s（%s）是 B 的%s功能——B 能自然理解并使用 A 最在意的思路。" % (
                    sa[0], _fn_name(m, sa[0]), STACK_POS_SHORT[j]),
            })
        if sb[0] in sa[:2]:
            i = sa.index(sb[0])
            dom_links.append({
                "kind": "b_dom_in_a", "fn": sb[0], "pos_a": i,
                "text": "B 的主导 %s（%s）是 A 的%s功能——A 能自然接住 B 看世界的方式。" % (
                    sb[0], _fn_name(m, sb[0]), STACK_POS_SHORT[i]),
            })

    comp_links = []
    for weak_side, other_side, ws, os_ in (("a", "b", sa, sb), ("b", "a", sb, sa)):
        wf = ws[3]
        if wf in os_[:2]:
            j = os_.index(wf)
            weak_name = "A" if weak_side == "a" else "B"
            strong_name = "B" if weak_side == "a" else "A"
            comp_links.append({
                "weak_side": weak_side, "strong_side": other_side, "fn": wf, "strong_pos": j,
                "text": "%s 的劣势 %s（%s，最不熟练的一环）恰好在 %s 的%s位置。" % (
                    weak_name, wf, _fn_name(m, wf), strong_name, STACK_POS_SHORT[j]),
            })

    tertiary_same = sa[2] == sb[2]

    if a_code == b_code:
        shape_key = "mirror_self"
    elif set(sa) == set(sb):
        shape_key = "same_pool"
    elif sa[0] == sb[3] and sb[0] == sa[3]:
        shape_key = "first_last_swap"
    elif dom_links:
        shape_key = "dom_bridge"
    else:
        shape_key = "dual_track"
    shape_label, shape_desc = SHAPE_META[shape_key]

    # 规则触发的沟通提示：每条都写明触发依据（basis）
    tips = []
    diff_map = {
        "EI": (
            "先约定表达与回应的时间差：一方可以先在讨论中理清思路，另一方有权说「我想一下，晚点回你」；"
            "重要话题提前把背景发出来，不把当场沉默当成拒绝或赞同。"
        ),
        "SN": (
            "把「大图景」和「具体步骤」分两轮说：先对齐这件事为什么值得做、最终要去哪，再列出看得见的例子、"
            "时间节点和验收标准，避免一方嫌对方空、另一方嫌对方碎。"
        ),
        "TF": (
            "反馈分两层给：先点明对方投入的心思或这件事对人的影响，再讨论逻辑漏洞与取舍标准；"
            "分歧针对事不对人，把「这个方案有问题」和「你不重视我」分开。"
        ),
        "JP": (
            "把「必须锁死的事」和「可以临时变的事」分开约定：先写明截止时间、负责人和不可挪动的节点，"
            "其余部分允许保留弹性，不用临时变化去否定整体计划。"
        ),
    }
    ctx_extra = {
        "relationships": {
            "EI": " 约会或深聊后给内向一方留一点独处回血的时间，不是冷淡。",
            "TF": " 争执当下先问一句「你现在更想让我听你说，还是一起想办法」，往往能少走很多弯路。",
            "JP": " 纪念日、出行预算这类事提前对齐，临时起意的小惊喜留给可协商的部分。",
            "SN": " 把「你从来都不……」换成最近一次具体发生的事和当时的感受。",
        },
        "friends": {
            "EI": " 维系友情不必用同样的聊天频率衡量：提前约固定活动比等临时消息更稳。",
            "SN": " 分享日常时一方爱讲具体经历、一方爱聊联想和脑洞，轮流当听众即可。",
            "TF": " 朋友吐槽时先分清对方要共鸣还是要建议，再决定怎么接话。",
            "JP": " 约见面给明确时间和地点，同时允许对方提前一两天微调。",
        },
        "work": {
            "EI": " 会议前发议程，会后留书面补充窗口，避免决策只发生在反应快的人嘴里。",
            "SN": " 立项文档同时写「目标与非目标」和「里程碑清单」，评审时对照同一页纸说话。",
            "TF": " 评审方案时把事实依据、风险优先级和人的承受度分开列，不用语气强弱代替论证。",
            "JP": " 用短迭代 + 明确交付边界兼顾确定性：锁死本次验收范围，新想法进下一批清单。",
        },
        "careers": {
            "EI": " 选岗位时除了职位名称，也看每天是独立深做为主还是高频跨团队沟通为主。",
            "SN": " 评估职业机会时同时核对「三年后的成长曲线」和「明天上班具体做什么活」。",
            "TF": " 谈职业选择时把薪酬逻辑、成长空间与个人价值感都摆上桌面，不必强迫自己只用一个标准。",
            "JP": " 一方适合先把路径规划清楚，另一方适合先小成本试做再决定，用「试行期 + 复盘日」折中。",
        },
    }

    for r in axis_rows:
        if r["same"]:
            continue
        ak = r["axis"]
        basis = "%s（%s）不同：A 偏 %s · %s，B 偏 %s · %s" % (
            r["name_zh"], ak, r["a_letter"], r["a_label"], r["b_letter"], r["b_label"])
        tips.append({"basis": basis, "text": diff_map[ak] + ctx_extra[ctx].get(ak, "")})

    if same_axes == 4:
        tips.append({
            "basis": "四个字母倾向全部相同（同向 4 / 4）",
            "text": "相似的默认设置让沟通很省力，但最容易掉进的坑是「以为对方不用说也懂」。"
                    "遇到重要决定，把各自默认的期待讲出来核对一遍。",
        })

    if comp_links:
        c = comp_links[0]
        tips.append({
            "basis": "优势补位：" + c["text"],
            "text": "分工时可以顺水推舟：让更擅长那一环的人多承担对应环节的主导，另一方负责核对与兜底；"
                    "但「互补」不是长期单向包办，疲惫时要明说。",
        })

    if dom_links and not (a_code == b_code):
        tips.append({
            "basis": "主导互通：双方共享 %s 的高频使用区" % dom_links[0]["fn"],
            "text": "遇到意见僵持时，从双方都熟悉、位置靠前的这个功能切入（比如先谈共同认定的目标或事实），"
                    "比直接争对错更容易找到共同语言。",
        })

    if len(shared) >= 2 and len(tips) < 6:
        shared_names = "、".join("%s（%s）" % (s["fn"], s["name_zh"]) for s in shared[:3])
        tips.append({
            "basis": "阳面共有 %d 个功能：%s" % (len(shared), "、".join(s["fn"] for s in shared)),
            "text": "你们共有 %s 这些前四位心理习惯——合作或深聊时从这些双方都自然使用的思维方式切入，磨合成本更低。" % shared_names,
        })

    if same_pos_flip:
        fl = same_pos_flip[0]
        tips.append({
            "basis": "同位置内外倾相反：%s位置 A 为 %s、B 为 %s" % (fl["pos"], fl["fa"], fl["fb"]),
            "text": "同样处在「%s」的位置，A 更习惯往内收（%s 先在自己心里推演/对照），B 更习惯往外放（%s 先在外部试探/验证）。"
                    "一方还在酝酿时另一方已经动手试了，给彼此留出节奏差。" % (fl["pos"], fl["fa"], fl["fb"]),
        })

    # 保底：哪怕信息高度重合，也补足到 3 条互不重复的有依据提示
    extra_pool = []
    if shared:
        s0 = shared[0]
        extra_pool.append({
            "basis": "首位共有阳面功能：%s（A 的%s / B 的%s）" % (s0["fn"], s0["pos_a"], s0["pos_b"]),
            "text": "%s（%s）在双方栈里都很靠前，可以直接用它的语言沟通（%s）。各自位置靠后的环节（A 的劣势 %s、B 的劣势 %s）"
                    "则提前说清谁来补位、怎么提醒。" % (
                        s0["fn"], s0["name_zh"], m["functions"][s0["fn"]]["tagline"], sa[3], sb[3]),
        })
    extra_pool.append({
        "basis": "语境落点：%s（存档 %s）" % (CONTEXT_BY_KEY[ctx]["name_zh"], CONTEXT_BY_KEY[ctx]["name_en"]),
        "text": "把下方存档原文对照里的中文要点当作聊天提纲，各自指出「哪一句最像我、哪一句最不像我」，"
                "比按标签互相归类更能校准真实差异。",
    })
    extra_pool.append({
        "basis": "压力边界：劣势功能 A %s / B %s" % (sa[3], sb[3]),
        "text": "状态好时的优势合作不能外推到高压时刻：双方都累的时候，优先减少临时变更与模糊指令，"
                "把分工和下一步动作写短、写具体，等状态恢复再讨论分歧本身。",
    })
    seen_basis = {t["basis"] for t in tips}
    for cand in extra_pool:
        if len(tips) >= 3:
            break
        if cand["basis"] not in seen_basis:
            tips.append(cand)
            seen_basis.add(cand["basis"])

    return {
        "a": a_code, "b": b_code, "ctx": ctx,
        "same_axes": same_axes, "diff_axes": 4 - same_axes,
        "axis_rows": axis_rows,
        "stack_a": sa, "stack_b": sb,
        "pos_short": list(STACK_POS_SHORT), "pos_zh": pos_zh_full,
        "matrix": matrix,
        "matrix_same_cells": same_count, "matrix_attitude_cells": attitude_count,
        "shared": shared, "shared_count": len(shared),
        "same_pos_flip": same_pos_flip,
        "dom_links": dom_links, "comp_links": comp_links,
        "tertiary_same": tertiary_same,
        "shape": {"key": shape_key, "label": shape_label, "desc": shape_desc},
        "tips": tips[:7],
        "ex_a": excerpt(m, a_code, ctx),
        "ex_b": excerpt(m, b_code, ctx),
        "summary_a": m["tf"][a_code]["summary_zh"],
        "summary_b": m["tf"][b_code]["summary_zh"],
    }


def build_payload(m: dict) -> dict:
    fns = {}
    for fid in m["fn_order"]:
        f = m["functions"][fid]
        fns[fid] = {
            "id": fid, "slug": f["slug"], "name_zh": f["name_zh"], "name_en": f["name_en"],
            "short_zh": f["short_zh"], "group": f["group"], "attitude": f["attitude"],
            "color_token": f["color_token"], "tagline": f["tagline"],
        }
    types = {}
    for code in m["order"]:
        t = m["types"][code]
        tf = m["tf"][code]
        labels = {it["letter"]: it["label_zh"] for it in t.get("letters", [])}
        types[code] = {
            "code": code, "slug": t["slug"], "name_zh": t["name_zh"], "nickname_en": t["nickname_en"],
            "role": t["role"], "role_name_zh": t["role_name_zh"], "tagline": t["tagline_zh"],
            "axes": t["axes"], "labels": labels,
            "stack": tf["stack"], "shadow": tf["shadow"],
            "summary_zh": tf["summary_zh"], "fit_zh": tf.get("fit_zh", {}),
            "intro": intro_blocks(m, code),
            "leads": {k: lead_of(m, code, k) for k in m["section_order"]},
            "ctx": {c["key"]: excerpt(m, code, c["key"]) for c in CONTEXTS},
        }
    return {
        "default": {"a": "INTJ", "b": "ENFP", "ctx": "relationships"},
        "order": m["order"],
        "roles": [{"key": r["key"], "name_zh": r["name_zh"], "name_en": r["name_en"], "color": r["color"]} for r in m["roles"]],
        "axis_meta": {k: {"name_zh": v["name_zh"], "name_en": v["name_en"]} for k, v in m["axis_meta"].items()},
        "contexts": CONTEXTS,
        "pos_short": list(STACK_POS_SHORT),
        "sections": [{"key": k, "title_zh": m["sections_meta"][k]["title_zh"]} for k in m["section_order"]],
        "functions": fns,
        "types": types,
    }


# ── 服务端预渲染 HTML（与 pair.js 的 DOM 结构与类名保持一致）─────────────────

def _fn_badge(m: dict, fid: str, pos_label: str = "", link: bool = True) -> str:
    f = m["functions"][fid]
    inner = (f'<i>{esc(pos_label)}</i>' if pos_label else "") + f'<b>{esc(fid)}</b><em>{esc(f["name_zh"])}</em>'
    cls = "rs-item p-fn-badge"
    st = f"--fn-color: var({attr(f['color_token'])})"
    if link:
        return f'<a class="{cls}" style="{st}" href="functions.html#fn-{attr(f["slug"])}">{inner}</a>'
    return f'<span class="{cls}" style="{st}">{inner}</span>'


def render_rel_view(m: dict, r: dict, root: str = "") -> str:
    ta, tb = m["types"][r["a"]], m["types"][r["b"]]
    ctx_obj = CONTEXT_BY_KEY[r["ctx"]]
    rel_a = f'{root}type/{attr(ta["slug"])}.html#s-{attr(r["ctx"])}'
    rel_b = f'{root}type/{attr(tb["slug"])}.html#s-{attr(r["ctx"])}'

    axis_html = "".join(
        f'<div class="p-axis-row{" is-same" if row["same"] else " is-diff"}">'
        f'<div class="p-axis-pole"><b>{esc(row["a_letter"])}</b><span>{esc(row["a_label"])}</span></div>'
        f'<div class="p-axis-mid"><span class="p-axis-tag">{"同向" if row["same"] else "不同"}</span>'
        f'<em>{esc(row["name_zh"])}</em></div>'
        f'<div class="p-axis-pole is-right"><b>{esc(row["b_letter"])}</b><span>{esc(row["b_label"])}</span></div></div>'
        for row in r["axis_rows"]
    )

    stack_a = "".join(_fn_badge(m, fid, r["pos_short"][i]) for i, fid in enumerate(r["stack_a"]))
    stack_b = "".join(_fn_badge(m, fid, r["pos_short"][i]) for i, fid in enumerate(r["stack_b"]))

    # 4×4 交叉矩阵
    head_cells = "".join(
        f'<th scope="col"><span>{esc(r["pos_short"][j])}</span><b>{esc(r["stack_b"][j])}</b></th>' for j in range(4))
    body_rows = ""
    for i in range(4):
        cells = "".join(
            f'<td data-kind="{c["kind"]}" title="{attr(c["label"] + "：A " + r["pos_short"][i] + " " + c["fa"] + " ／ B " + r["pos_short"][j] + " " + c["fb"])}">'
            f'<span class="p-mk">{esc(c["label"])}</span></td>'
            for j, c in enumerate(r["matrix"][i])
        )
        body_rows += f'<tr><th scope="row"><span>{esc(r["pos_short"][i])}</span><b>{esc(r["stack_a"][i])}</b></th>{cells}</tr>'

    links_a = [f'<li>{esc(x["text"])}</li>' for x in r["dom_links"]]
    links_b = [f'<li>{esc(x["text"])}</li>' for x in r["comp_links"]]
    if r["tertiary_same"] and r["a"] != r["b"]:
        links_b.append(f'<li>双方第三功能同为 {esc(r["stack_a"][2])}（{esc(_fn_name(m, r["stack_a"][2]))}）——放松与安全感场景里有共同的乐趣语言。</li>')
    links_html = "".join(f'<ul class="p-link-list">{"".join(g)}</ul>' for g in (links_a, links_b) if g) or \
        '<p class="p-muted">这组配对的阳面前四位没有直接的主导互通或劣势-优势补位关系，属于各自走各自主航道的组合。</p>'

    tips_html = "".join(
        f'<li class="p-tip"><div class="p-tip-basis"><span>触发依据</span>{esc(t["basis"])}</div><p>{esc(t["text"])}</p></li>'
        for t in r["tips"]
    )

    def quote_card(ex: dict, t: dict, href: str, side_name: str) -> str:
        q = ex["quote"]
        qhtml = ""
        if q:
            by = f'<footer>—— {esc(q["by"])}</footer>' if q.get("by") else ""
            qhtml = f'<blockquote class="p-quote">{esc(q["text"])}{by}</blockquote>'
        en = f'<details class="p-en-details"><summary>英文存档首段原文</summary><p lang="en">{esc(ex["en_open"])}</p></details>' if ex["en_open"] else ""
        return (
            f'<article class="p-quote-card card" style="--card-accent: var(--type-{attr(t["slug"])})">'
            f'<div class="p-quote-head"><span class="p-side-tag">{esc(side_name)}</span>'
            f'<a class="p-code-link" href="{root}type/{attr(t["slug"])}.html">{esc(t["code"])} · {esc(t["name_zh"])}</a></div>'
            f'<h3>{esc(ex["title_zh"])}<span class="en">{esc(ex["title_en"])}</span></h3>'
            f'<p class="p-lead-zh">{esc(ex["lead_zh"])}</p>'
            f'{qhtml}{en}'
            f'<div class="p-quote-foot"><span class="p-src">来源：{esc(ex["source_file"])}（中文要点为本项目译文）</span>'
            f'<a class="p-more-link" href="{href}">读完整「{esc(ex["title_zh"])}」板块 →</a></div></article>'
        )

    return (
        '<div class="p-rel-view" data-view="rel">'
        f'<section class="p-verdict card" data-tilt style="--card-accent: var(--type-{attr(ta["slug"])})">'
          '<div class="p-verdict-top"><span class="p-shape-badge">结构形态 · 非打分</span>'
          f'<span class="p-count-line">四字母同向 {r["same_axes"]} / 分歧 {r["diff_axes"]} · 阳面共有功能 {r["shared_count"]} 个 · '
          f'主导互通 {len(r["dom_links"])} 条 · 优势补位 {len(r["comp_links"])} 组</span></div>'
          f'<h2 class="p-shape-title">{esc(r["shape"]["label"])}</h2>'
          f'<p class="p-shape-desc">{esc(r["shape"]["desc"])}</p>'
        '</section>'

        '<div class="p-two-col">'
          '<section class="card p-panel"><div class="p-panel-head"><h3>四字母倾向对照</h3>'
          f'<span class="p-panel-sub">同向 {r["same_axes"]} / 4</span></div>'
          f'<div class="p-axis-list">{axis_html}</div></section>'

          '<section class="card p-panel"><div class="p-panel-head"><h3>阳面功能栈并排</h3>'
          '<span class="p-panel-sub">主导 → 辅助 → 第三 → 劣势</span></div>'
          f'<div class="p-stack-line"><div class="p-stack-who">{esc(r["a"])}</div><div class="p-stack-items">{stack_a}</div></div>'
          f'<p class="p-stack-summary">{esc(r["summary_a"])}</p>'
          f'<div class="p-stack-line"><div class="p-stack-who is-b">{esc(r["b"])}</div><div class="p-stack-items">{stack_b}</div></div>'
          f'<p class="p-stack-summary">{esc(r["summary_b"])}</p>'
          f'{links_html}'
          '</section>'
        '</div>'

        '<section class="card p-panel p-matrix-panel">'
          '<div class="p-panel-head"><h3>阳面 4×4 功能交叉矩阵</h3>'
          '<span class="p-panel-sub">同频 = 同一功能同一态度 · 同根异向 = 同一心理过程内外倾相反 · 异质 = 不同心理过程</span></div>'
          f'<div class="p-matrix-grid"><div class="p-matrix-side">A：{esc(r["a"])}（行）</div>'
          f'<div class="table-scroll"><table class="p-matrix"><thead><tr><th scope="col"><span>B ↓</span></th>{head_cells}</tr></thead>'
          f'<tbody>{body_rows}</tbody></table></div><div class="p-matrix-legend">'
          '<span><i data-kind="same"></i>同频</span><span><i data-kind="attitude"></i>同根异向</span>'
          '<span><i data-kind="distinct"></i>异质</span></div></div>'
        '</section>'

        f'<section class="p-section-block"><div class="section-head"><h2>沟通与相处提示</h2>'
        f'<p class="p-head-note">语境：{esc(ctx_obj["name_zh"])} · 每条提示都标明由哪条字母差异或功能栈关系触发，可按实际相处核对，不是固定结论</p></div>'
        f'<ol class="p-tips-list">{tips_html}</ol></section>'

        '<section class="p-section-block">'
          f'<div class="section-head"><h2>存档原文怎么说「{esc(ctx_obj["name_zh"])}」</h2>'
          '<p class="p-head-note">中文要点为本项目译文，英文引文逐字取自 16personalities 存档；点击卡片底部链接进入该型完整板块</p></div>'
          '<div class="p-two-col p-quote-grid">'
          + quote_card(r["ex_a"], ta, rel_a, "A 方视角")
          + quote_card(r["ex_b"], tb, rel_b, "B 方视角")
          + '</div></section>'
        '</div>'
    )


def render_compare_html(m: dict, a_code: str, b_code: str) -> str:
    """逐段并排对照：中文导读原文 + 8 板块中文要点（全部来自项目真实存档/译文）。"""
    ta, tb = m["types"][a_code], m["types"][b_code]
    ia, ib = intro_blocks(m, a_code), intro_blocks(m, b_code)
    n = max(len(ia), len(ib))
    intro_rows = []
    for i in range(n):
        left = ""
        if i < len(ia):
            s = ia[i]
            paras = "".join(f"<p>{esc(p)}</p>" for p in s["paras"])
            quotes = "".join(
                f'<blockquote class="p-mini-quote">{esc(q["text"])}'
                + (f'<footer>—— {esc(q["by"])}</footer>' if q["by"] else "") + "</blockquote>"
                for q in s["quotes"]
            )
            left = (f'<div class="p-cmp-item"><h4>{esc(s["heading"])}</h4>{quotes}{paras}</div>')
        else:
            left = '<div class="p-cmp-item is-empty"></div>'
        right = ""
        if i < len(ib):
            s = ib[i]
            paras = "".join(f"<p>{esc(p)}</p>" for p in s["paras"])
            quotes = "".join(
                f'<blockquote class="p-mini-quote">{esc(q["text"])}'
                + (f'<footer>—— {esc(q["by"])}</footer>' if q["by"] else "") + "</blockquote>"
                for q in s["quotes"]
            )
            right = (f'<div class="p-cmp-item"><h4>{esc(s["heading"])}</h4>{quotes}{paras}</div>')
        else:
            right = '<div class="p-cmp-item is-empty"></div>'
        intro_rows.append(f'<div class="p-cmp-row">{left}{right}</div>')

    lead_rows = []
    for sk in m["section_order"]:
        title_zh = m["sections_meta"][sk]["title_zh"]
        la = lead_of(m, a_code, sk)
        lb = lead_of(m, b_code, sk)
        lead_rows.append(
            f'<div class="p-lead-row"><div class="p-lead-sec">{esc(title_zh)}</div>'
            f'<div class="p-lead-cell"><p>{esc(la)}</p>'
            f'<a href="type/{attr(ta["slug"])}.html#s-{attr(sk)}">去 {esc(a_code)} 读全文 →</a></div>'
            f'<div class="p-lead-cell"><p>{esc(lb)}</p>'
            f'<a href="type/{attr(tb["slug"])}.html#s-{attr(sk)}">去 {esc(b_code)} 读全文 →</a></div></div>'
        )

    return (
        '<div class="p-compare-view" data-view="compare">'
        '<section class="card p-panel">'
          f'<div class="p-panel-head"><h3>中文导读原文 · 逐段并排</h3>'
          f'<span class="p-panel-sub">左：{esc(a_code)} {esc(ta["name_zh"])} ｜ 右：{esc(b_code)} {esc(tb["name_zh"])}（存档中文站原文）</span></div>'
          '<div class="p-cmp-cols-head"><span>左 · ' + esc(a_code) + '</span><span>右 · ' + esc(b_code) + '</span></div>'
          f'<div class="p-cmp-list">{"".join(intro_rows)}</div>'
        '</section>'
        '<section class="card p-panel" style="margin-top:var(--ds-space-5)">'
          '<div class="p-panel-head"><h3>8 个板块中文要点并排</h3>'
          '<span class="p-panel-sub">本项目译文 · 每栏附对应完整板块跳转</span></div>'
          f'<div class="p-lead-table">{lead_rows}</div>'
        '</section>'
        '</div>'
    )
