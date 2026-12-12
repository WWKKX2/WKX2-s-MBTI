#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
MBTI 测试题库 · 计分脚本
支持：
  1) OEJTS 1.2（32 题，四个对立维度 -> 四字母类型），计分公式照抄官方 PDF 第 3 页
  2) Mini-IPIP（20 题，大五人格），用于交叉校验

用法：
  python score.py answers.sample.json
  python score.py answers.json --json      # 输出机器可读结果

答案文件格式（UTF-8 JSON）：
  {
    "oejts":     {"Q1": 3, "Q2": 5, ... },   # 取值 1-5，1=完全左边，5=完全右边
    "mini_ipip": {"M1": 4, "M2": 2, ... }    # 取值 1-5，1=非常不准确，5=非常准确
  }
缺项会报错并指出缺哪几题；多出的键会被忽略。
"""

import argparse
import json
import sys
from pathlib import Path

BASE = Path(__file__).resolve().parent

# 每个维度的官方常数项，见 OEJTS 1.2 PDF 第 3 页
CONSTANTS = {"EI": 30, "SN": 12, "TF": 30, "JP": 18}
HIGH_POLE = {"EI": "E", "SN": "N", "TF": "T", "JP": "P"}
LOW_POLE = {"EI": "I", "SN": "S", "TF": "F", "JP": "J"}
AXIS_ZH = {"EI": "能量方向", "SN": "信息获取", "TF": "决策方式", "JP": "生活方式"}
MIDPOINT = 24
SPAN = 32  # 8..40

FACTOR_ZH = {
    "E": "外向性 Extraversion",
    "A": "宜人性 Agreeableness",
    "C": "尽责性 Conscientiousness",
    "N": "神经质 Neuroticism",
    "O": "开放性 Intellect/Imagination",
}


def load_json(name):
    with open(BASE / name, encoding="utf-8") as f:
        return json.load(f)


def check_range(answers, prefix, expected_ids):
    missing = [i for i in expected_ids if i not in answers]
    if missing:
        raise SystemExit(f"[{prefix}] 缺少 {len(missing)} 题：{', '.join(missing)}")
    bad = [f"{k}={v}" for k, v in answers.items() if k in expected_ids and not (isinstance(v, int) and 1 <= v <= 5)]
    if bad:
        raise SystemExit(f"[{prefix}] 答案必须是 1-5 的整数，问题项：{', '.join(bad)}")


def score_oejts(items_spec, answers):
    items = items_spec["items"]
    check_range(answers, "OEJTS", [it["id"] for it in items])

    raw = {axis: CONSTANTS[axis] for axis in CONSTANTS}
    for it in items:
        raw[it["axis"]] += it["coefficient"] * answers[it["id"]]

    letters, detail = [], []
    for axis in ("EI", "SN", "TF", "JP"):
        r = raw[axis]
        high = r > MIDPOINT
        letter = HIGH_POLE[axis] if high else LOW_POLE[axis]
        letters.append(letter)
        high_pct = (r - 8) / SPAN * 100
        favored = HIGH_POLE[axis] if high else LOW_POLE[axis]
        other = LOW_POLE[axis] if high else HIGH_POLE[axis]
        favored_pct = high_pct if high else 100 - high_pct
        detail.append({
            "axis": axis,
            "axis_zh": AXIS_ZH[axis],
            "raw": r,
            "letter": letter,
            "favored": favored,
            "favored_pct": round(favored_pct, 1),
            "other": other,
            "other_pct": round(100 - favored_pct, 1),
            "near_midpoint": abs(r - MIDPOINT) <= 2,
        })
    return "".join(letters), raw, detail


def score_mini_ipip(items_spec, answers):
    items = items_spec["items"]
    check_range(answers, "Mini-IPIP", [it["id"] for it in items])

    totals = {f: 0 for f in ("E", "A", "C", "N", "O")}
    for it in items:
        v = answers[it["id"]]
        totals[it["factor"]] += (6 - v) if it["keyed"] == "-" else v

    out = []
    for f, total in totals.items():
        out.append({
            "factor": f,
            "factor_zh": FACTOR_ZH[f],
            "total": total,
            "mean": round(total / 4, 2),
            "band": "偏高" if total >= 15 else ("偏低" if total <= 9 else "居中"),
            "reverse_items": [it["id"] for it in items if it["factor"] == f and it["keyed"] == "-"],
        })
    return totals, out


def render(text_type, raw, detail, mini_totals, mini_detail):
    lines = []
    lines.append("=" * 52)
    lines.append("OEJTS 1.2 结果")
    lines.append("=" * 52)
    lines.append(f"类型：{text_type}")
    lines.append("")
    lines.append(f"{'维度':<8}{'原始分':<8}{'区间':<14}{'判定'}")
    for d in detail:
        rng = f"{d['other']} {d['other_pct']}% / {d['favored']} {d['favored_pct']}%"
        flag = "  ← 贴近中点，此字母不稳" if d["near_midpoint"] else ""
        lines.append(f"{d['axis']}({d['axis_zh']})  {d['raw']:<8}{rng:<24}{d['letter']}{flag}")
    lines.append("")
    lines.append("说明：原始分 8-40，中点 24；>24 判为高分端字母，<=24 判为低分端字母。")
    unstable = [d for d in detail if d["near_midpoint"]]
    if unstable:
        lines.append("提醒：以下维度距中点不超过 2 分，换个心情重测很可能换字母 —— "
                     + "、".join(d["axis"] for d in unstable))
    lines.append("")

    if mini_totals is not None:
        lines.append("=" * 52)
        lines.append("Mini-IPIP 大五人格（交叉校验）")
        lines.append("=" * 52)
        for d in mini_detail:
            lines.append(f"{d['factor']} {d['factor_zh']:<28}{d['total']:>3}/20  （均值 {d['mean']}，{d['band']}）")
        lines.append("")
        lines.append("对照关系（粗略，不是等式）：")
        lines.append("  E/I  ≈ 外向性 E            S/N ≈ 开放性 O（负相关方向）")
        lines.append("  T/F  ≈ 宜人性 A 的反向      J/P ≈ 尽责性 C")
        lines.append("  A/T（16personalities 第五维）≈ 神经质 N 的反向")
        lines.append("")

    lines.append("-" * 52)
    lines.append("结果用于自我观察，不是诊断，也不能用于招聘、临床等决策。")
    return "\n".join(lines)


def main():
    ap = argparse.ArgumentParser(description="OEJTS 1.2 + Mini-IPIP 计分")
    ap.add_argument("answers", help="答案 JSON 文件路径")
    ap.add_argument("--json", action="store_true", dest="as_json", help="输出 JSON 而不是文本报告")
    args = ap.parse_args()

    with open(args.answers, encoding="utf-8") as f:
        data = json.load(f)

    oejts_spec = load_json("oejts_items.json")
    mini_spec = load_json("mini_ipip_items.json")

    if "oejts" not in data:
        raise SystemExit("答案文件里没有 oejts 段（键名必须是 oejts）")
    text_type, raw, detail = score_oejts(oejts_spec, data["oejts"])

    mini_totals = mini_detail = None
    if data.get("mini_ipip"):
        mini_totals, mini_detail = score_mini_ipip(mini_spec, data["mini_ipip"])

    if args.as_json:
        print(json.dumps({
            "type": text_type,
            "oejts": {"raw": raw, "axes": detail},
            "mini_ipip": mini_detail,
        }, ensure_ascii=False, indent=2))
    else:
        print(render(text_type, raw, detail, mini_totals, mini_detail))


if __name__ == "__main__":
    sys.exit(main())
