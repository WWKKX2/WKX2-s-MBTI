# -*- coding: utf-8 -*-
"""把 data/question-bank.json 内嵌进 scripts/template.html，生成单文件离线阅读器。

用法（在 quiz/jungian-functions 目录下）：
    python scripts/build_data.py     # raw/*.json -> data/question-bank.json（可选）
    python scripts/build_html.py     # data/question-bank.json + template -> 荣格八维题库合集.html
"""
import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "data", "question-bank.json")
TEMPLATE = os.path.join(ROOT, "scripts", "template.html")
OUTPUT = os.path.join(ROOT, "荣格八维题库合集.html")
PLACEHOLDER = "__BANK_DATA__"


def main():
    with open(DATA, encoding="utf-8") as f:
        data = json.load(f)
    with open(TEMPLATE, encoding="utf-8") as f:
        tpl = f.read()
    if PLACEHOLDER not in tpl:
        raise SystemExit("template.html 中找不到占位符 " + PLACEHOLDER)
    payload = json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    html = tpl.replace(PLACEHOLDER, payload)
    with open(OUTPUT, "w", encoding="utf-8", newline="\n") as f:
        f.write(html)
    print("written:", OUTPUT)
    print("tests:", len(data["tests"]), "questions:", data["total"], "bytes:", len(html.encode("utf-8")))


if __name__ == "__main__":
    main()