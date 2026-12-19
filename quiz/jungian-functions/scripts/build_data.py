# -*- coding: utf-8 -*-
"""把 raw/ 下抓取到的各站原始数据整理成统一的题库 JSON。"""
import json, os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW = os.path.join(ROOT, "raw")
OUT = os.path.join(ROOT, "data", "question-bank.json")


def load(name):
    with open(os.path.join(RAW, name), encoding="utf-8") as f:
        return json.load(f)


tests = []

# 1. Sakinorva 256 -----------------------------------------------------------
sak256 = load("sakinorva256.items.json")
tests.append({
    "id": "sakinorva256",
    "name": "Sakinorva 认知功能域测试",
    "en": "Sakinorva Cognitive Function Domain Test",
    "count": 256,
    "lang": "简体中文（官方翻译）",
    "author": "Sakinorva",
    "url": "https://sakinorva.net/test/function_bunya?lang=zh",
    "tags": ["最长", "四域拆分", "支持断点续答"],
    "scale": ["不同意", "偏不同意", "无偏向", "偏同意", "同意"],
    "desc": "把八项功能拆成潜在域、活跃域、能力域、价值域分别计分，是目前题量最大的免费八维测试；可把进度存在浏览器 Cookie 里分次完成。",
    "items": [{"no": q["no"], "text": q["text"]} for q in sak256],
})

# 2. Sakinorva 96 ------------------------------------------------------------
sak96 = load("sakinorva96.items.json")
tests.append({
    "id": "sakinorva96",
    "name": "Sakinorva 认知功能测试",
    "en": "Sakinorva Cognitive Function Test (Grant/Brownsword, Myers)",
    "count": 96,
    "lang": "简体中文（官方翻译）",
    "author": "Sakinorva",
    "url": "https://sakinorva.net/functions?lang=zh-hans",
    "tags": ["经典款", "四种算法"],
    "scale": ["不同意", "偏不同意", "无偏向", "偏同意", "同意"],
    "desc": "同时用 Grant/Brownsword 模型、功能轴模型、Myers 模型、Myers 字母四种方式计算类型，可以看四种判定是否互相印证。",
    "items": [{"no": q["no"], "text": q["text"]} for q in sak96],
})

# 3. Michael Caloz -----------------------------------------------------------
caloz = load("caloz_clean.json")
caloz_items = []
n = 0
for sc in caloz["screens"]:
    t = sc["type"]
    if t == "comparison":
        n += 1
        caloz_items.append({"no": n, "kind": "pair", "block": "A", "A": sc["A"], "B": sc["B"]})
    elif t == "finalFunctionComparison":
        for p in sc["pairs"]:
            n += 1
            caloz_items.append({"no": n, "kind": "pair", "block": "B", "q": p["q"], "A": p["A"], "B": p["B"]})
    elif t == "4waycomparison":
        n += 1
        caloz_items.append({"no": n, "kind": "choice", "block": "C", "name": sc["name"], "opts": sc["opts"]})
    elif t == "8waycomparison":
        n += 1
        caloz_items.append({"no": n, "kind": "choice", "block": "D", "name": sc["name"], "opts": sc["opts"]})
    elif t == "traditional":
        for p in sc["pairs"]:
            n += 1
            caloz_items.append({"no": n, "kind": "pair", "block": "E", "q": p["q"], "A": p["A"], "B": p["B"]})

tests.append({
    "id": "caloz",
    "name": "Michael Caloz 认知功能测试",
    "en": "The Michael Caloz Cognitive Functions Test",
    "count": len(caloz_items),
    "lang": "英文（原版）",
    "author": "Michael Caloz",
    "url": "https://www.michaelcaloz.com/personality/",
    "tags": ["二选一", "类型家族题", "区分易混类型"],
    "revealable": True,
    "scale": ["坚决选 A", "略偏 A", "中立 / 两者皆可", "略偏 B", "坚决选 B"],
    "blocks": [
        {"key": "A", "title": "第一部分 · 功能两两对比", "note": "第 1–20 题，每组 5 题，比较 Te/Ti、Fe/Fi、Se/Si、Ne/Ni。"},
        {"key": "B", "title": "第二部分 · 能量与决策定向", "note": "第 21–24 题，比较 Fe/Te、Fi/Ti、Ne/Se、Ni/Si。"},
        {"key": "C", "title": "第三部分 · 类型家族（四选一）", "note": "第 25 题，从四种类型家族中选出最像你的一种。"},
        {"key": "D", "title": "第四部分 · 压力状态下的表现（八选一）", "note": "第 26 题，从八组劣势功能描述中选出最像你的一组。"},
        {"key": "E", "title": "第五部分 · 传统四维（二选一）", "note": "第 27–30 题，分别对应 E/I、T/F、S/N、J/P。"}
    ],
    "desc": "20 题核心功能对比 + 4 题功能定向 + 1 题四选一（类型家族）+ 1 题八选一（压力下的劣势功能表现）+ 4 题传统四维；官网标注约 15–20 分钟。选项顺序在正式测试中会被随机打乱。",
    "items": caloz_items,
})

# 4. Mistype Investigator ----------------------------------------------------
mis = load("mistype.json")
tests.append({
    "id": "mistype",
    "name": "Mistype Investigator 认知功能测试",
    "en": "mistype.investigator — Cognitive Functions Test (v1)",
    "count": 80,
    "lang": "英文（原版）",
    "author": "mistype.investigator",
    "url": "https://mistypeinvestigator.com/test/v1",
    "tags": ["双极滑块", "答完可回看排序"],
    "scale": ["最左（-2）", "偏左（-1）", "居中（0）", "偏右（+1）", "最右（+2）"],
    "desc": "每题给出左右两段对立的陈述，用连续滑块（-2 到 +2）表态；答完全部 80 题后页面会把你的选择从一端排到另一端，方便检查是否有前后矛盾。",
    "items": mis,
})

# 5. Keys2Cognition ----------------------------------------------------------
k2c = load("k2c.json")
tests.append({
    "id": "k2c",
    "name": "Keys2Cognition 认知人格评估（CPA）",
    "en": "Interstrength Cognitive Assessment / Keys 2 Cognition",
    "count": 48,
    "lang": "英文（原版）",
    "author": "Dario Nardi, PhD（Radiance House）",
    "url": "https://keys2cognition.com/explore.htm",
    "tags": ["学术背景", "每功能 6 题", "偏好/使用/熟练度"],
    "scale": ["Not Me", "Little Me", "Somewhat Me", "Mostly Me", "Exactly Me"],
    "desc": "按 8 个过程（每项 6 题）评估偏好与使用程度，结果给出认知画像。其开发报告公开可查，样本超过 26 万人。",
    "revealable": True,
    "items": [{"no": q["no"], "text": q["text"], "trait": q["code"]} for q in k2c],
})

# 6. IDR Labs ----------------------------------------------------------------
idr = load("idrlabs_TEST.json")["questions"]
tests.append({
    "id": "idrlabs",
    "name": "IDR Labs 认知功能测试",
    "en": "IDRlabs Cognitive Function Test",
    "count": len(idr),
    "lang": "简体中文（官方本地化）",
    "author": "IDRlabs（中文版经 Jennifer Schulz 博士审阅）",
    "url": "https://www.idrlabs.com/cn/cognitive-function/test.php",
    "tags": ["题量适中", "八功能分数"],
    "scale": ["不同意（-1）", "（0）", "（1）", "（2）", "同意（3）"],
    "desc": "48 题滑块量表，报告给出经 Jung、Myers、Briggs、von Franz、van der Hoop 等人理论发展的 8 个功能分数。",
    "items": [{"no": i + 1, "text": q["text"], "id": q["id"]} for i, q in enumerate(idr)],
})

# 7. 才储 APESK --------------------------------------------------------------
apesk = load("apesk.json")
tests.append({
    "id": "apesk",
    "name": "才储 荣格八维自我认知功能测试",
    "en": "APESK Jungian Cognitive Function Test",
    "count": len(apesk),
    "lang": "简体中文",
    "author": "才储 APESK",
    "url": "https://www.apesk.com/jungtest/",
    "tags": ["中文原题", "本土场景"],
    "scale": ["完全不符合我", "不太符合我", "有些符合我", "比较符合我", "完全符合我"],
    "desc": "国内流传最广的中文八维测试之一，题干围绕国内职场与人际日常场景编写，报告带东亚文化语境下的正负描述。",
    "items": [{"no": q["no"], "text": q["text"]} for q in apesk],
})

# 8/9. 荣格斯 MBTI.Studio ----------------------------------------------------
def mb(code):
    d = load(code)
    return d["sheet"], sorted(d["questions"], key=lambda x: x["qid"])


sheet, qs = mb("mbti_sheet.json")
tests.append({
    "id": "jungus72",
    "name": "荣格斯 荣格认知功能测试 · 专业版",
    "en": "Jungus / MBTI.Studio Cognitive Function Test — Pro",
    "count": len(qs),
    "lang": "简体中文",
    "author": "MBTI.Studio（原荣格斯核心团队）",
    "url": "https://mbti.studio/test",
    "tags": ["中文原题", "官方标注约 15 分钟"],
    "scale": [a["label"] for a in qs[0]["answers"]],
    "desc": "官方说明：逐项测量八项认知功能的偏好与使用倾向，再映射到最接近的三种十六型；部分题目需要停下来想一想。已按站点内部题号（qid）还原顺序。",
    "items": [{"no": q["qid"], "text": q["title"]} for q in qs],
})

sheet, qs = mb("mbti_sheet_std.json")
tests.append({
    "id": "jungus34",
    "name": "荣格斯 荣格认知功能测试 · 标准版",
    "en": "Jungus / MBTI.Studio Cognitive Function Test — Standard",
    "count": len(qs),
    "lang": "简体中文",
    "author": "MBTI.Studio（原荣格斯核心团队）",
    "url": "https://mbti.studio/test",
    "tags": ["中文原题", "官方标注约 8 分钟"],
    "scale": [a["label"] for a in qs[0]["answers"]],
    "desc": "专业版的精简题本（34 题），与 72 题版没有重复题目，适合快速复测。已按站点内部题号（qid）还原顺序。",
    "items": [{"no": q["qid"], "text": q["title"]} for q in qs],
})

data = {
    "title": "荣格八维测试题库合集",
    "generated": "2026-12-19",
    "total": sum(t["count"] for t in tests),
    "tests": tests,
}
os.makedirs(os.path.dirname(OUT), exist_ok=True)
with open(OUT, "w", encoding="utf-8", newline="\n") as f:
    json.dump(data, f, ensure_ascii=False, indent=1)
for t in tests:
    print(f'{t["id"]:14s} {t["count"]:4d}  {t["name"]}')
print("TOTAL", data["total"])