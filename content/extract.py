#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""content/extract.py — 从 16personalities_pages 存档抽取「16 型 × 8 板块」结构化内容。

设计约束（项目文档 D2 / D9 / 硬约束）：
  * 零第三方依赖：只用标准库 html.parser 自己构树；
  * 只读 16personalities_pages/，任何情况下不写、不删、不移该目录；
  * 英文正文是唯一可信源；中文只取存档里真实存在的引言（pages_ch），
    板块中文名与中文要点来自 content/zh_overrides.json（本项目译文，非存档原文）。

输入
  16personalities_pages/pages/{slug}-{section}.html      8 个板块，at-work 命名为 {slug}s-at-work.html
  16personalities_pages/pages_ch/ch__{slug}-人格.html    中文引言
  content/zh_overrides.json                              板块中文名 + 128 条中文要点（译文）
输出
  content/types.json            16 型总表（角色/昵称/中英名/四维倾向/代号色）
  content/types/{slug}.json     每型详情（8 板块 blocks + 中文引言）
  content/extraction-report.md  抽取质量报告

用法
  python content/extract.py                 抽取 + 校验 + 写报告
  python content/extract.py --dump-leads    打印 128 条待译首句（code|section|sentence）
"""

import io
import json
import os
import re
import sys
from html.parser import HTMLParser

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
ARCHIVE = os.path.join(ROOT, "16personalities_pages")
PAGES_EN = os.path.join(ARCHIVE, "pages")
PAGES_ZH = os.path.join(ARCHIVE, "pages_ch")
OUT_TYPES = os.path.join(HERE, "types.json")
OUT_DIR = os.path.join(HERE, "types")
OVERRIDES = os.path.join(HERE, "zh_overrides.json")
REPORT = os.path.join(HERE, "extraction-report.md")

# ---------------------------------------------------------------- 板块定义
# 顺序即页面锚点顺序；file 里 {slug} 会被替换。存档里 at-work 的文件名是复数的 {slug}s-at-work。
SECTIONS = [
    {"key": "introduction", "title_en": "Introduction", "file": "{slug}-personality.html"},
    {"key": "strengths", "title_en": "Strengths & Weaknesses", "file": "{slug}-strengths-and-weaknesses.html"},
    {"key": "relationships", "title_en": "Romantic Relationships", "file": "{slug}-relationships-dating.html"},
    {"key": "friends", "title_en": "Friendships", "file": "{slug}-friends.html"},
    {"key": "parents", "title_en": "Parenthood", "file": "{slug}-parents.html"},
    {"key": "careers", "title_en": "Career Paths", "file": "{slug}-careers.html"},
    {"key": "work", "title_en": "Workplace Habits", "file": "{slug}s-at-work.html"},
    {"key": "conclusion", "title_en": "Conclusion", "file": "{slug}-conclusion.html"},
]

TYPES = ["INTJ", "INTP", "ENTJ", "ENTP", "INFJ", "INFP", "ENFJ", "ENFP",
         "ISTJ", "ISFJ", "ESTJ", "ESFJ", "ISTP", "ISFP", "ESTP", "ESFP"]

# 角色代号色直接取视觉基准 MBTI人格网站模板.html 里的 --role-* 令牌（D13 是唯一视觉依据）。
ROLE_COLOR = {
    "analysts": "#88619a",
    "diplomats": "#33a474",
    "sentinels": "#4298b4",
    "explorers": "#e4ae3a",
}
ROLE_NAME_EN = {"analysts": "Analysts", "diplomats": "Diplomats",
                "sentinels": "Sentinels", "explorers": "Explorers"}
ROLE_NAME_ZH = {"analysts": "分析家", "diplomats": "外交家",
                "sentinels": "守护者", "explorers": "探险家"}
ROLES = ["analysts", "diplomats", "sentinels", "explorers"]

# 维度：字母 → 轴
AXIS_OF = {"E": "EI", "I": "EI", "N": "SN", "S": "SN",
           "T": "TF", "F": "TF", "J": "JP", "P": "JP"}
AXIS_NAME_ZH = {"EI": "能量方向", "SN": "信息获取", "TF": "决策方式", "JP": "生活方式"}
AXIS_NAME_EN = {"EI": "Energy", "SN": "Mind", "TF": "Nature", "JP": "Tactics"}

# 促销/导航噪声标记：命中即丢弃并计数（正常应为 0，出现就是提取边界失灵了）
NOISE_MARKERS = [
    "Take the test", "Log in", "Sign up", "Premium", "Upgrade",
    "NERIS Type Explorer", "Newsletter", "Subscribe", "Advertisement",
    "Explore This Type", "All tests", "Career Suite",
]

# 结语页（conclusion）特有的转化文案：16p 在这 16 页末尾写了自己的付费引导
# （"At 16Personalities, we've spent years…" / "Read on." / "This is not a trick"）。
# 这些段落不属于类型描述，整段丢弃，只留类型收束段落。
CONCLUSION_PROMO_MARKERS = [
    "What you have read so far",
    "At some point in reading",
    "In reading through this personality profile",
    "If you feel understood",
    "You felt understood",
    "you felt understood",
    "This is not a trick",
    "date-of-birth gimmick",
    "we did not spy",
    "we’ve made it our mission",
    "we've made it our mission",
    "our specialized",
    "research-based offerings",
    "At 16Personalities",
    "Read on.",
    "unlock your",
    "unlock their",
    "personal road map",
    "personal roadmap",
    "guides and tests we offer",
    "We can show you",
    "create your own path through life",
    "Chances are you’ve accepted",
    "Chances are, you’ve accepted",
    "This knowledge is only the beginning",
    "Are you ready to learn why",
    "Here’s the truth",
    "Years of research have given us",
    "we’ve studied how",
    "We’ve studied how",
    "our mission to help",
    "Because that’s the point",
    "led us to build",
    "Those misunderstandings end here",
]

VOID = {"br", "img", "hr", "input", "meta", "link", "source", "area",
        "base", "col", "embed", "param", "track", "wbr"}
# 存档里的插画/动画节点：一律不进内容层（D7 图片自制，禁复制 16p 素材）
DROP_TAGS = {"script", "style", "noscript", "animation", "img", "picture",
             "svg", "figure", "scene", "image", "video", "audio", "iframe"}


# ---------------------------------------------------------------- 构树
class Node:
    __slots__ = ("tag", "attrs", "children")

    def __init__(self, tag, attrs=None):
        self.tag = tag
        self.attrs = dict(attrs or [])
        self.children = []

    def cls(self):
        return self.attrs.get("class", "")

    def text(self):
        out = []

        def walk(n):
            for c in n.children:
                if isinstance(c, Node):
                    if c.tag in ("script", "style", "noscript"):
                        continue
                    walk(c)
                else:
                    out.append(c)
        walk(self)
        return " ".join("".join(out).split())


class TreeBuilder(HTMLParser):
    """容错构树：不依赖标签闭合，遇未知闭合标签跳过。"""

    def __init__(self):
        HTMLParser.__init__(self, convert_charrefs=True)
        self.root = Node("#root")
        self.stack = [self.root]

    def handle_starttag(self, tag, attrs):
        node = Node(tag, attrs)
        self.stack[-1].children.append(node)
        if tag not in VOID:
            self.stack.append(node)

    def handle_startendtag(self, tag, attrs):
        self.stack[-1].children.append(Node(tag, attrs))

    def handle_endtag(self, tag):
        for i in range(len(self.stack) - 1, 0, -1):
            if self.stack[i].tag == tag:
                del self.stack[i:]
                return

    def handle_data(self, data):
        self.stack[-1].children.append(data)


def parse(path):
    raw = io.open(path, encoding="utf-8", errors="replace").read()
    builder = TreeBuilder()
    builder.feed(raw)
    return builder.root, len(raw)


def walk_all(node):
    for child in node.children:
        if isinstance(child, Node):
            yield child
            for sub in walk_all(child):
                yield sub


def by_tag(node, tag):
    return [n for n in walk_all(node) if n.tag == tag]


def by_class(node, name):
    return [n for n in walk_all(node) if name in n.cls().split()]


def first_match(seq):
    return seq[0] if seq else None


# ---------------------------------------------------------------- 正文抽取
def collect_blocks(container, dropped, noise):
    """把 description__content 摊平成有序 block 列表；只保留有信息量的块。"""
    blocks = []

    def walk(node):
        for child in node.children:
            if not isinstance(child, Node):
                continue
            tag = child.tag
            classes = child.cls().split()

            if tag in DROP_TAGS:
                dropped[tag] = dropped.get(tag, 0) + 1
                continue

            if tag in ("h2", "h3"):
                text = child.text()
                if text:
                    blocks.append({"type": "h2", "text": text})
                continue

            if tag == "blockquote":
                quotes = [p.text() for p in by_tag(child, "p") if p.text()]
                authors = [f.text() for f in by_tag(child, "footer") if f.text()]
                if quotes:
                    blocks.append({
                        "type": "quote",
                        "text": " ".join(quotes),
                        "by": " ".join(authors) if authors else "",
                    })
                continue

            if "description-pullout" in classes:
                text = child.text()
                if text:
                    blocks.append({"type": "pullquote", "text": text})
                continue

            if tag in ("ul", "ol"):
                items = [li.text() for li in by_tag(child, "li")]
                items = [i for i in items if i]
                if items:
                    blocks.append({"type": "list", "ordered": tag == "ol", "items": items})
                continue

            if tag == "p":
                text = child.text()
                if text:
                    blocks.append({"type": "p", "text": text})
                continue

            if tag in ("div", "section", "span", "strong", "em", "b", "i", "a", "small"):
                walk(child)
                continue

            text = child.text()
            if text:
                blocks.append({"type": "p", "text": text})

    walk(container)

    # 噪声闸门：正文层里不应出现导航/促销文案
    kept = []
    for block in blocks:
        probe = block.get("text") or " ".join(block.get("items", []))
        hit = next((m for m in NOISE_MARKERS if m in probe), None)
        if hit:
            noise[hit] = noise.get(hit, 0) + 1
            continue
        kept.append(block)
    return kept


def strip_conclusion_promo(blocks):
    """结语页去转化文案。

    16p 常把「类型收束」和「付费引导」写在同一段里（如 "…lead to many misunderstandings.
    Those misunderstandings end here. What you have read so far…"），所以按句截断：
    只保留第一个转化句之前的整句；前缀太短（<120 字符）就整块丢弃。
    """
    kept, dropped = [], []

    def cut(text):
        sentences = split_sentences(text)
        prefix = []
        for sentence in sentences:
            if any(marker in sentence for marker in CONCLUSION_PROMO_MARKERS):
                break
            prefix.append(sentence)
        body = " ".join(prefix).strip()
        return body, len(prefix) < len(sentences)

    for block in blocks:
        kind = block["type"]
        if kind in ("p", "quote", "pullquote", "h2"):
            body, truncated = cut(block.get("text", ""))
            if body and (len(body) >= 120 or not truncated):
                if body != block.get("text"):
                    block = dict(block, text=body)
                kept.append(block)
            else:
                dropped.append({"text": block.get("text", "")[:120],
                                "why": "转化文案（整段或前缀不足 120 字符）"})
        elif kind == "list":
            items = []
            for item in block["items"]:
                body, truncated = cut(item)
                if body and (len(body) >= 120 or not truncated):
                    items.append(body)
            if items:
                kept.append(dict(block, items=items))
            else:
                dropped.append({"text": " | ".join(block["items"])[:120], "why": "转化文案"})
        else:
            kept.append(block)

    pruned = []
    for index, block in enumerate(kept):
        if block["type"] == "h2":
            rest = kept[index + 1:]
            stop = next((i for i, b in enumerate(rest) if b["type"] == "h2"), len(rest))
            segment = rest[:stop]
            if not any(b["type"] != "h2" for b in segment):
                dropped.append({"text": block["text"][:120], "why": "小标题下内容已全部删除"})
                continue
        pruned.append(block)
    return pruned, dropped


def blocks_text_len(blocks):
    total = 0
    for block in blocks:
        if block["type"] in ("p", "h2", "pullquote", "quote"):
            total += len(block.get("text", ""))
        elif block["type"] == "list":
            total += sum(len(i) for i in block["items"])
    return total


SENTENCE_RE = re.compile(r".+?(?:[.!?]+(?=\s|$)|$)", re.S)
BAD_LEAD_START = ("“", "”", '"', "'", "‘", "’", "「", "『", "(", "[", "–", "—")
LEAD_MIN = 40
LEAD_MAX = 420


def split_sentences(text):
    return [s.strip() for s in SENTENCE_RE.findall(" ".join(text.split())) if s.strip()]


def clip(text):
    if len(text) <= LEAD_MAX:
        return text
    return text[:LEAD_MAX].rsplit(" ", 1)[0].rstrip(",;:") + " …"


def pick_lead(texts):
    """取一句能当「要点」原文的句子：跳过以引号/破折号开头的引语和疑问句。"""
    sentences = []
    for text in texts:
        sentences.extend(split_sentences(text))
    for sentence in sentences:
        if (len(sentence) >= LEAD_MIN and not sentence.startswith(BAD_LEAD_START)
                and not sentence.endswith("?")):
            return clip(sentence)
    return clip(sentences[0]) if sentences else ""


def section_lead(blocks):
    """板块首句：优先段落，其次列表项，最后引用块。"""
    paragraphs = [b["text"] for b in blocks if b["type"] == "p" and b["text"].strip()]
    if paragraphs:
        return pick_lead(paragraphs)
    for block in blocks:
        if block["type"] == "list" and block["items"]:
            return pick_lead(block["items"])
    for block in blocks:
        if block["type"] in ("quote", "pullquote") and block["text"].strip():
            return pick_lead([block["text"]])
    return ""


# ---------------------------------------------------------------- 页头元数据
def parse_header(root):
    """从 sp-typeheader 里取昵称、类型码、标语、四个字母的中英标签。"""
    header = first_match(by_class(root, "sp-typeheader"))
    if header is None:
        return None
    info = first_match(by_class(header, "type-info")) or header
    heading = first_match(by_tag(info, "h1")) or first_match(by_tag(header, "h1"))

    role = ""
    for name in header.cls().split():
        if name in ROLE_COLOR:
            role = name

    letters = []
    letters_box = first_match(by_class(header, "letters"))
    if letters_box is not None:
        for strong in by_tag(letters_box, "strong"):
            words = strong.text().split()
            if len(words) >= 2 and len(words[0]) == 1:
                letters.append({"letter": words[0], "label": " ".join(words[1:])})

    # 标语：type-info 里去掉类型名/类型码/前后缀之后的整句描述
    tagline = ""
    if heading is not None:
        full = info.text()
        head_text = heading.text()
        idx = full.find(head_text)
        tail = full[idx + len(head_text):] if idx >= 0 else full
        for candidate in re.split(r"(?<=[.。!！?？])\s+", tail):
            candidate = candidate.strip()
            if len(candidate) > 12 and not re.match(r"^[A-Z]{4}-[AT] vs", candidate):
                tagline = candidate
                break

    return {
        "role": role,
        "heading": heading.text() if heading is not None else "",
        "tagline": tagline,
        "letters": letters,
    }


def parse_article(path):
    """返回 (板块标题, 导语段落, blocks, dropped 统计, noise 统计, 原始字节数)。"""
    root, raw_len = parse(path)
    article = None
    for node in by_class(root, "main"):
        if "description" in node.cls().split():
            article = node
            break
    if article is None:
        raise RuntimeError("找不到 article.main.description：%s" % path)

    title_node = first_match(by_class(article, "description__title")) or first_match(by_tag(article, "h1"))
    title = title_node.text() if title_node is not None else ""

    definition_node = first_match(by_class(article, "definition"))
    definition = definition_node.text() if definition_node is not None else ""

    container = first_match(by_class(article, "description__content"))
    if container is None:
        raise RuntimeError("找不到 description__content：%s" % path)

    dropped, noise = {}, {}
    blocks = collect_blocks(container, dropped, noise)
    return title, definition, blocks, dropped, noise, raw_len


def split_zh_intro(blocks):
    """中文引言按 h2 切段，保留原有顺序与段落；第一个 h2 之前的部分标为 lead。"""
    sections, current = [], None
    for block in blocks:
        if block["type"] == "h2":
            current = {"kind": "section", "heading": block["text"], "blocks": []}
            sections.append(current)
        else:
            if current is None:
                current = {"kind": "lead", "heading": "", "blocks": []}
                sections.append(current)
            current["blocks"].append(block)
    return [s for s in sections if s["blocks"] or s["heading"]]


# ---------------------------------------------------------------- 交叉校验源
def parse_for_ai_table():
    """for-ai.md 里那张 16 型官方表：Role / Type / Nickname / Traits / URL。"""
    path = os.path.join(ARCHIVE, "for-ai.md")
    if not os.path.exists(path):
        return {}
    table = {}
    for line in io.open(path, encoding="utf-8", errors="replace"):
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) < 4 or not re.match(r"^[A-Z]{4}$", cells[1] if len(cells) > 1 else ""):
            continue
        traits = [t.strip() for t in cells[3].split("/") if t.strip()]
        table[cells[1]] = {
            "role": cells[0].lower(),
            "nickname": cells[2],
            "traits": traits,
        }
    return table


# ---------------------------------------------------------------- 主流程
def main():
    if not os.path.isdir(PAGES_EN):
        sys.exit("存档目录不存在：%s" % PAGES_EN)

    overrides = {}
    if os.path.exists(OVERRIDES):
        overrides = json.load(io.open(OVERRIDES, encoding="utf-8"))
    zh_sections = overrides.get("sections", {})
    zh_leads = overrides.get("leads", {})

    dump_leads = "--dump-leads" in sys.argv

    type_rows = []
    type_details = {}
    stat_dropped = {}
    stat_noise = {}
    missing_zh_leads = []
    missing_zh_titles = []
    per_section_len = []
    conclusion_drops = {}

    for code in TYPES:
        slug = code.lower()
        meta = None
        sections_out = []
        for spec in SECTIONS:
            filename = spec["file"].format(slug=slug)
            path = os.path.join(PAGES_EN, filename)
            if not os.path.exists(path):
                sys.exit("缺少板块文件：%s" % path)
            title, definition, blocks, dropped, noise, raw_len = parse_article(path)

            if meta is None:
                meta = parse_header(parse(path)[0])
            if meta.get("role") not in ROLE_COLOR:
                sys.exit("%s 的角色识别失败：%r" % (code, meta.get("role")))

            for key, value in dropped.items():
                stat_dropped[key] = stat_dropped.get(key, 0) + value
            for key, value in noise.items():
                stat_noise[key] = stat_noise.get(key, 0) + value

            if spec["key"] == "conclusion":
                blocks, conc_dropped = strip_conclusion_promo(blocks)
                conclusion_drops[code] = conc_dropped

            lead_en = section_lead(blocks)
            zh_title = zh_sections.get(spec["key"], {}).get("title_zh", "")
            zh_lead = zh_leads.get(code, {}).get(spec["key"], "")
            if not zh_title:
                missing_zh_titles.append(spec["key"])
            if not zh_lead:
                missing_zh_leads.append("%s/%s" % (code, spec["key"]))

            if dump_leads:
                print("%s|%s|%s" % (code, spec["key"], lead_en))
                continue

            entry = {
                "key": spec["key"],
                "title_en": title or spec["title_en"],
                "title_zh": zh_title,
                "lead_en": lead_en,
                "lead_zh": zh_lead,
                "char_count": blocks_text_len(blocks),
                "source_file": "pages/" + filename,
                "source_bytes": raw_len,
                "blocks": blocks,
            }
            if definition:
                entry["definition_en"] = definition
            sections_out.append(entry)
            per_section_len.append((code, spec["key"], entry["char_count"], len(blocks)))

        if dump_leads:
            continue

        # 中文引言（存档原文）
        zh_path = os.path.join(PAGES_ZH, "ch__%s-人格.html" % slug)
        if not os.path.exists(zh_path):
            sys.exit("缺少中文引言：%s" % zh_path)
        zh_title, zh_definition, zh_blocks, zh_dropped, zh_noise, zh_bytes = parse_article(zh_path)
        for key, value in zh_dropped.items():
            stat_dropped["zh:" + key] = stat_dropped.get("zh:" + key, 0) + value
        zh_header = parse_header(parse(zh_path)[0])
        zh_letters = {item["letter"]: item["label"] for item in zh_header.get("letters", [])}

        intro_zh = {
            "name": zh_title,
            "tagline": zh_header.get("tagline", ""),
            "letters": zh_letters,
            "source_file": "pages_ch/ch__%s-人格.html" % slug,
            "source_bytes": zh_bytes,
            "char_count": blocks_text_len(zh_blocks),
            "sections": split_zh_intro(zh_blocks),
        }
        if zh_definition:
            intro_zh["definition"] = zh_definition

        letters_en = {item["letter"]: item["label"] for item in meta.get("letters", [])}
        if len(letters_en) != 4:
            sys.exit("%s 的四个字母解析失败：%r" % (code, meta.get("letters")))

        axes = {}
        letters_out = []
        for letter in code:
            axis = AXIS_OF[letter]
            axes[axis] = letter
            letters_out.append({
                "letter": letter,
                "axis": axis,
                "label_en": letters_en.get(letter, ""),
                "label_zh": zh_letters.get(letter, ""),
            })

        type_details[code] = {
            "code": code,
            "slug": slug,
            "role": meta["role"],
            "nickname_en": "",
            "tagline_en": meta.get("tagline", ""),
            "intro_zh": intro_zh,
            "sections": sections_out,
        }

        type_rows.append({
            "code": code,
            "slug": slug,
            "role": meta["role"],
            "role_name_en": ROLE_NAME_EN[meta["role"]],
            "role_name_zh": ROLE_NAME_ZH[meta["role"]],
            "color": ROLE_COLOR[meta["role"]],
            "nickname_en": "",
            "name_zh": intro_zh["name"],
            "tagline_en": meta.get("tagline", ""),
            "tagline_zh": intro_zh["tagline"],
            "axes": axes,
            "letters": letters_out,
            "heading_en": meta.get("heading", ""),
        })

    if dump_leads:
        return

    # 昵称：页头 h1 形如「Architect INTJ Personality」，取 INTJ 之前的部分
    for row in type_rows:
        heading = row.pop("heading_en", "")
        nickname = heading.replace(row["code"], "").replace("Personality", "").replace("人格", "").strip()
        row["nickname_en"] = nickname
        type_details[row["code"]]["nickname_en"] = nickname

    # 与 for-ai.md 官方表交叉校验
    official = parse_for_ai_table()
    mismatches = []
    for row in type_rows:
        ref = official.get(row["code"])
        if not ref:
            mismatches.append("%s 未在 for-ai.md 表中" % row["code"])
            continue
        if ref["nickname"] != row["nickname_en"]:
            mismatches.append("%s 昵称 %r ≠ 官方 %r" % (row["code"], row["nickname_en"], ref["nickname"]))
        if ref["role"] != row["role"]:
            mismatches.append("%s 角色 %r ≠ 官方 %r" % (row["code"], row["role"], ref["role"]))
        official_traits = [t.lower() for t in ref["traits"]]
        mine = [l["label_en"].lower() for l in row["letters"]]
        if official_traits != mine:
            mismatches.append("%s 四维 %r ≠ 官方 %r" % (row["code"], mine, official_traits))

    # 写盘
    os.makedirs(OUT_DIR, exist_ok=True)
    for code, detail in type_details.items():
        target = os.path.join(OUT_DIR, detail["slug"] + ".json")
        io.open(target, "w", encoding="utf-8", newline="\n").write(
            json.dumps(detail, ensure_ascii=False, indent=2) + "\n")

    types_doc = {
        "schema_version": 1,
        "generated_by": "content/extract.py",
        "content_source": "16personalities_pages（NERIS Analytics Limited 站点存档，非官方衍生）",
        "notes": {
            "zh": "中文仅限：类型名/标语（存档中文站原文）、四段引言（存档原文）、板块中文名与中文要点（content/zh_overrides.json，本项目译文）。正文一律英文原文。",
            "assets": "存档里的插画与动画节点在抽取阶段全部丢弃，站点图形一律自制。",
        },
        "axis_meta": [
            {"key": axis, "name_en": AXIS_NAME_EN[axis], "name_zh": AXIS_NAME_ZH[axis]}
            for axis in ("EI", "SN", "TF", "JP")
        ],
        "roles": [
            {"key": role, "name_en": ROLE_NAME_EN[role], "name_zh": ROLE_NAME_ZH[role],
             "color": ROLE_COLOR[role]}
            for role in ROLES
        ],
        "sections": [
            {"key": spec["key"], "title_en": spec["title_en"],
             "title_zh": zh_sections.get(spec["key"], {}).get("title_zh", "")}
            for spec in SECTIONS
        ],
        "types": type_rows,
    }
    io.open(OUT_TYPES, "w", encoding="utf-8", newline="\n").write(
        json.dumps(types_doc, ensure_ascii=False, indent=2) + "\n")

    write_report(type_rows, per_section_len, stat_dropped, stat_noise,
                 missing_zh_leads, missing_zh_titles, mismatches, type_details,
                 conclusion_drops)
    print("抽取完成：%d 型 × %d 板块 = %d 板块" %
          (len(type_rows), len(SECTIONS), len(type_rows) * len(SECTIONS)))
    print("输出：types.json、types/*.json（%d 个）、extraction-report.md" % len(type_details))
    if mismatches:
        print("交叉校验差异 %d 条（详见报告）" % len(mismatches))


def write_report(type_rows, per_section_len, stat_dropped, stat_noise,
                 missing_zh_leads, missing_zh_titles, mismatches, type_details,
                 conclusion_drops):
    total_blocks = sum(len(s["blocks"]) for d in type_details.values() for s in d["sections"])
    total_chars = sum(s["char_count"] for d in type_details.values() for s in d["sections"])
    zh_chars = sum(d["intro_zh"]["char_count"] for d in type_details.values())
    min_zh = min(d["intro_zh"]["char_count"] for d in type_details.values())
    max_zh = max(d["intro_zh"]["char_count"] for d in type_details.values())

    lines = []
    lines.append("# 内容抽取质量报告")
    lines.append("")
    lines.append("> 由 `content/extract.py` 自动生成，勿手改。数据源：`16personalities_pages/`（只读）。")
    lines.append("")
    lines.append("## 1. 总量")
    lines.append("")
    lines.append("| 指标 | 值 |")
    lines.append("|---|---|")
    lines.append("| 类型数 | %d |" % len(type_rows))
    lines.append("| 板块数 | %d |" % (len(type_rows) * len(SECTIONS)))
    lines.append("| 内容块（p/h2/list/quote/pullquote） | %d |" % total_blocks)
    lines.append("| 英文正文字符合计 | %d |" % total_chars)
    lines.append("| 中文引文字符合计 | %d（单篇 %d–%d） |" % (zh_chars, min_zh, max_zh))
    lines.append("")
    lines.append("## 2. 每型 8 板块字符数（英文正文，不含小标题）")
    lines.append("")
    keys = [s["key"] for s in SECTIONS]
    lines.append("| 类型 | " + " | ".join(keys) + " | 合计 |")
    lines.append("|---" * (len(keys) + 2) + "|")
    for row in type_rows:
        detail = type_details[row["code"]]
        counts = {s["key"]: s["char_count"] for s in detail["sections"]}
        cells = [str(counts.get(k, 0)) for k in keys]
        lines.append("| %s | %s | %d |" % (row["code"], " | ".join(cells), sum(counts.values())))
    lines.append("")
    lines.append("## 3. 噪声剔除")
    lines.append("")
    lines.append("抽取只取 `article.main.description`，导航/侧栏/页脚天然在边界外。边界内被丢弃的节点：")
    lines.append("")
    if stat_dropped:
        lines.append("| 节点 | 丢弃次数 | 说明 |")
        lines.append("|---|---|---|")
        for key, value in sorted(stat_dropped.items(), key=lambda kv: -kv[1]):
            reason = "插画/动画（D7：不得复用 16p 素材）" if key.replace("zh:", "") in ("animation", "img", "figure", "picture", "scene", "image") else "脚本/样式等非正文"
            lines.append("| `%s` | %d | %s |" % (key, value, reason))
    else:
        lines.append("（无）")
    lines.append("")
    if stat_noise:
        lines.append("正文层命中促销/导航文案并被丢弃（`Premium` 命中的块就是 16p 的付费引导段，已随结语切除一并丢弃）：")
        lines.append("")
        for key, value in sorted(stat_noise.items(), key=lambda kv: -kv[1]):
            lines.append("- `%s`：%d 次" % (key, value))
    else:
        lines.append("**正文层促销/导航文案命中：0 次。**")
    lines.append("")
    lines.append("## 4. 结语页转化文案切除")
    lines.append("")
    lines.append("16p 在 16 个 `conclusion` 页末尾写了自己的付费引导（“At 16Personalities, we’ve spent years…”、"
                 "“This is not a trick…”、“Read on.”）。这些句子不是类型描述，按句截断：保留标记之前的整句，"
                 "前缀不足 120 字符则整块丢弃，只留类型收束段落。")
    lines.append("")
    lines.append("| 类型 | 保留块 | 丢弃块 | 丢弃内容（截断） |")
    lines.append("|---|---|---|---|")
    for row in type_rows:
        code = row["code"]
        kept = [s for s in type_details[code]["sections"] if s["key"] == "conclusion"]
        kept_n = len(kept[0]["blocks"]) if kept else 0
        drops = conclusion_drops.get(code, [])
        preview = "；".join(d["text"][:48] for d in drops[:3])
        if len(drops) > 3:
            preview += " …（另 %d 段）" % (len(drops) - 3)
        lines.append("| %s | %d | %d | %s |" % (code, kept_n, len(drops), preview or "—"))
    lines.append("")
    lines.append("## 5. 校验项")
    lines.append("")

    def mark(ok):
        return "✅ 通过" if ok else "❌ 不通过"

    checks = []
    checks.append(("16 型 × 8 板块全部落位（128 个）",
                   len(type_details) == 16 and all(len(d["sections"]) == 8 for d in type_details.values())))
    checks.append(("每个板块 block 列表非空",
                   all(len(s["blocks"]) > 0 for d in type_details.values() for s in d["sections"])))
    empty_sections = ["%s/%s" % (row["code"], s["key"]) for row in type_rows
                      for s in type_details[row["code"]]["sections"]
                      if s["char_count"] < 1200 and s["key"] != "conclusion"]
    checks.append(("无异常短板块（<1200 字符，不含结语）：%d 个" % len(empty_sections), not empty_sections))
    short_conclusion = ["%s(%d)" % (row["code"], s["char_count"]) for row in type_rows
                        for s in type_details[row["code"]]["sections"]
                        if s["key"] == "conclusion" and s["char_count"] < 200]
    checks.append(("结语板块切除后仍 ≥200 字符：%d 个不达标" % len(short_conclusion),
                   not short_conclusion))
    residue = []
    for d in type_details.values():
        for s in d["sections"]:
            if s["key"] != "conclusion":
                continue
            blob = " ".join(b.get("text", "") or " ".join(b.get("items", [])) for b in s["blocks"])
            if any(m in blob for m in CONCLUSION_PROMO_MARKERS):
                residue.append(d["code"])
    checks.append(("结语板块残留转化文案：%d 处" % len(residue), not residue))
    checks.append(("板块标题与存档 h1 一致（8 个固定标题）",
                   all(s["title_en"] == spec["title_en"]
                       for d in type_details.values()
                       for s, spec in zip(d["sections"], SECTIONS))))
    checks.append(("中文引言 16 篇齐全且各含 ≥3 个中文小标题",
                   all(len(d["intro_zh"]["sections"]) >= 3 for d in type_details.values())))
    checks.append(("板块中文名齐全（%d/%d）" % (len(SECTIONS) - len(set(missing_zh_titles)), len(SECTIONS)),
                   not missing_zh_titles))
    checks.append(("中文要点齐全（%d/128 条）" % (128 - len(missing_zh_leads)), not missing_zh_leads))
    checks.append(("与 for-ai.md 官方表交叉校验（角色/昵称/四维）：差异 %d 条" % len(mismatches),
                   not mismatches))
    final_noise = []
    for detail in type_details.values():
        for section in detail["sections"]:
            blob = " ".join(b.get("text", "") or " ".join(b.get("items", [])) for b in section["blocks"])
            for marker in NOISE_MARKERS:
                if marker in blob:
                    final_noise.append("%s/%s:%s" % (detail["code"], section["key"], marker))
    checks.append(("最终正文内残留促销/导航标记：%d 处" % len(final_noise), not final_noise))
    zh_leak = [s["key"] for d in type_details.values() for s in d["sections"]
               if re.search(r"[\u4e00-\u9fff]", " ".join(
                   b.get("text", "") or " ".join(b.get("items", [])) for b in s["blocks"]))]
    checks.append(("英文板块内无中文残留：%d 处" % len(zh_leak), not zh_leak))

    for name, ok in checks:
        lines.append("- %s %s" % (mark(ok), name))
    lines.append("")

    if mismatches:
        lines.append("### 交叉校验差异明细")
        lines.append("")
        for item in mismatches:
            lines.append("- %s" % item)
        lines.append("")

    if missing_zh_leads:
        lines.append("### 缺失的中文要点")
        lines.append("")
        for item in missing_zh_leads:
            lines.append("- %s" % item)
        lines.append("")

    if empty_sections:
        lines.append("### 异常短板块明细")
        lines.append("")
        for item in empty_sections:
            lines.append("- %s" % item)
        lines.append("")

    lines.append("## 6. 已知限制")
    lines.append("")
    lines.append("1. **中文只到「板块名 + 一句要点 + 四段引言」**（D10-a）：8 个板块中文名与 128 条中文要点是"
                 "本项目译文（`content/zh_overrides.json`），存档中文站只有引言页，没有这些中文原文；"
                 "引言、类型名、标语是存档原文。")
    lines.append("2. **子标题保留英文**：128 个板块内共 %d 个 h2 子标题，属于正文层级，按 D10-a 不翻译。"
                 % sum(1 for d in type_details.values() for s in d["sections"]
                       for b in s["blocks"] if b["type"] == "h2"))
    lines.append("3. **强调与划线一并压平**：`<strong>/<em>` 只保留文字，不保留加粗斜体语义，避免正文层携带 16p 的排版主张。")
    lines.append("4. **插画与动画全部丢弃**：见第 3 节统计；站点图形按 D7 自制。")
    lines.append("5. **A/T 变体不单独成页**：存档 16 篇 A/T 对比文章是空壳（669 字符），不能支撑内容，"
                 "故本站只做 16 个四字母类型，身份维度仅在方法论页说明。")
    lines.append("")

    io.open(REPORT, "w", encoding="utf-8", newline="\n").write("\n".join(lines))


if __name__ == "__main__":
    main()
