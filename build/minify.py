# -*- coding: utf-8 -*-
"""构建期压缩器（标准库，零依赖）：CSS 与 JS 的安全折叠。

用法（build.py 会直接 import）：
    from minify import minify_css, minify_js

设计原则：只做「不改变语义」的删减，不做变量重命名 / 死代码消除等激进变换。
  · CSS：去注释、折叠空白；只在不会改变分词的位置删空白（`{};,` 两侧、`)` 前、
        `:` 与 `(` 之后），保留 `and (` / `not (` / `.a :hover` / `:not(.a) .b` 的分词空格，
        去掉块尾分号。
  · JS ：词法级扫描（字符串 / 模板字符串 / 正则字面量 / 行注释 / 块注释），
         删注释、去缩进、压空行，**保留所有换行**——自动分号插入（ASI）语义不变。
"""
from __future__ import annotations

import re

# ── CSS ─────────────────────────────────────────────────────────────────────

_CSS_DROP_AROUND = set("{};,()")


def minify_css(src: str) -> str:
    out: list[str] = []
    i, n = 0, len(src)
    while i < n:
        c = src[i]
        if c == "/" and i + 1 < n and src[i + 1] == "*":
            j = src.find("*/", i + 2)
            i = n if j < 0 else j + 2
            continue
        if c in "\"'":
            q = c
            j = i + 1
            while j < n:
                if src[j] == "\\":
                    j += 2
                    continue
                if src[j] == q:
                    j += 1
                    break
                j += 1
            out.append(src[i:j])
            i = j
            continue
        if c.isspace():
            j = i + 1
            while j < n and src[j].isspace():
                j += 1
            prev = ""
            for seg in reversed(out):
                if seg:
                    prev = seg[-1]
                    break
            nxt = src[j] if j < n else ""
            # 不能删 `(` 前 / `:` 前的空白：`@media (a) and (b)`、`.a :hover` 都靠它分词
            # 也不能删 `)` 后的空白：`:not(.a) .b` 的后代关系会丢
            drop = (not prev or not nxt or prev in "{};," or nxt in "{};,)"
                    or prev in ":(")
            # `a :hover` 这类后代 + 伪类的空格必须保留（nxt == ':' 已保）
            if not drop and out and out[-1] == " ":
                drop = True
            if not drop:
                out.append(" ")
            i = j
            continue
        out.append(c)
        i += 1
    s = "".join(out)
    # 块尾多余分号（不碰字符串：此时字符串还在，逐字符判断引号）
    res: list[str] = []
    i, n = 0, len(s)
    quote = ""
    while i < n:
        c = s[i]
        if quote:
            res.append(c)
            if c == "\\" and i + 1 < n:
                res.append(s[i + 1])
                i += 2
                continue
            if c == quote:
                quote = ""
            i += 1
            continue
        if c in "\"'":
            quote = c
            res.append(c)
            i += 1
            continue
        if c == ";" and i + 1 < n and s[i + 1] == "}":
            i += 1
            continue
        res.append(c)
        i += 1
    return "".join(res).strip() + "\n"


# ── JS ──────────────────────────────────────────────────────────────────────

_JS_REGEX_AFTER_PUNCT = set("(,=:[!&|?{};+-*%^~<>")
_JS_REGEX_AFTER_WORD = {
    "return", "typeof", "instanceof", "in", "of", "new", "delete", "void",
    "throw", "case", "do", "else", "yield", "await",
}
_IDENT = set("abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789_$")


def minify_js(src: str) -> str:
    """删注释、去行首行尾缩进、合并空行；保留换行与所有字面量。"""
    out: list[str] = []
    # 上下文栈：'code'（普通代码，遇 } 可能有模板闭合）或 'tpl'（模板字符串内）
    stack: list[list] = [["code", 0]]  # [kind, brace_depth]
    prev = ""            # 上一个有效 token 的类别：词 / 标点 / 'str' / 'num'
    prev_word = ""
    i, n = 0, len(src)

    def emit_text(s: str) -> None:
        # 写入字面量/普通 token，顺手记录前一个字符
        out.append(s)

    def last_char() -> str:
        for seg in reversed(out):
            if seg:
                return seg[-1]
        return ""

    while i < n:
        ctx = stack[-1]
        c = src[i]

        if ctx[0] == "tpl":
            # 模板字符串内容：原样照抄，直到 ` 或 ${
            j = i
            while j < n:
                ch = src[j]
                if ch == "\\":
                    j += 2
                    continue
                if ch == "`":
                    j += 1
                    stack.pop()
                    prev = "str"
                    prev_word = ""
                    break
                if ch == "$" and j + 1 < n and src[j + 1] == "{":
                    j += 2
                    stack.append(["code", 0])
                    prev = "{"
                    prev_word = ""
                    break
                j += 1
            out.append(src[i:j])
            i = j
            continue

        # —— 普通代码上下文 ——
        if c.isspace():
            j = i + 1
            while j < n and src[j].isspace():
                j += 1
            ws = src[i:j]
            if "\n" in ws:
                # 去掉已有行尾空格，只留一个换行（连续空行压掉）
                if out and out[-1].endswith(" "):
                    out[-1] = out[-1].rstrip(" ")
                if out and last_char() != "\n":
                    out.append("\n")
            else:
                if out and last_char() not in ("", "\n", " "):
                    out.append(" ")
            i = j
            continue

        if c == "/" and i + 1 < n and src[i + 1] == "/":
            j = src.find("\n", i + 2)
            i = n if j < 0 else j
            continue

        if c == "/" and i + 1 < n and src[i + 1] == "*":
            j = src.find("*/", i + 2)
            end = n if j < 0 else j + 2
            has_nl = "\n" in src[i:end]
            nxt = src[end] if end < n else ""
            prevc = last_char()
            if has_nl:
                if out and out[-1].endswith(" "):
                    out[-1] = out[-1].rstrip(" ")
                if out and prevc != "\n":
                    out.append("\n")
            elif prevc and nxt and prevc in _IDENT and nxt in _IDENT:
                out.append(" ")
            i = end
            continue

        if c in "\"'":
            q = c
            j = i + 1
            while j < n:
                if src[j] == "\\":
                    j += 2
                    continue
                if src[j] == q:
                    j += 1
                    break
                j += 1
            out.append(src[i:j])
            prev = "str"
            prev_word = ""
            i = j
            continue

        if c == "`":
            out.append(c)
            i += 1
            stack.append(["tpl", 0])
            continue

        if c == "/":
            # 正则字面量还是除号？看上一个有效 token
            is_regex = (prev == "" or prev in _JS_REGEX_AFTER_PUNCT or
                        (prev == "word" and prev_word in _JS_REGEX_AFTER_WORD))
            if is_regex:
                j = i + 1
                in_cls = False
                while j < n:
                    ch = src[j]
                    if ch == "\\":
                        j += 2
                        continue
                    if ch == "[":
                        in_cls = True
                    elif ch == "]":
                        in_cls = False
                    elif ch == "/" and not in_cls:
                        j += 1
                        while j < n and src[j].isalpha():
                            j += 1
                        break
                    elif ch == "\n":
                        break
                    j += 1
                out.append(src[i:j])
                prev = "regex"
                prev_word = ""
                i = j
                continue

        if c.isalpha() or c in "_$":
            j = i + 1
            while j < n and src[j] in _IDENT:
                j += 1
            word = src[i:j]
            out.append(word)
            prev = "word"
            prev_word = word
            i = j
            continue

        if c.isdigit():
            j = i + 1
            while j < n and (src[j] in _IDENT or src[j] == "."):
                j += 1
            out.append(src[i:j])
            prev = "num"
            prev_word = ""
            i = j
            continue

        # 标点 / 运算符
        if c == "{":
            ctx[1] += 1
        elif c == "}":
            ctx[1] -= 1
            if ctx[1] <= 0 and len(stack) > 1:
                stack.pop()
                # 回到模板字符串继续抄
        out.append(c)
        prev = c
        prev_word = ""
        i += 1

    # 不再对整段文本做行裁剪：模板字符串里的换行与缩进是语义的一部分。
    return "".join(out).strip() + "\n"


def minify_html_indent(src: str) -> str:
    """仅把每行行首缩进收成 0，不动行内内容（不改变空白语义，纯省字节）。"""
    return re.sub(r"(?m)^[ \t]+", "", src)