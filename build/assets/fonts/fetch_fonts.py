#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""build/assets/fonts/fetch_fonts.py — 把模板的 4 个远程字族下载成站内本地 woff2。

为什么要这一步：模板唯一的远程依赖是
  https://miaoda.feishu.cn/fonts/css2?family=DM+Sans…&family=Host+Grotesk…&family=Fragment+Mono&family=Montserrat…
而项目硬约束 D6 禁止任何 CDN / 运行时网络请求（嵌进 exe 后更不可能联网）。
本脚本只在**构建期**跑一次，产物随站点走；站点运行时不发任何字体请求。

实测发现（2026-12-12）：CDN 对同一字族的多个字重返回**同一个文件**（SHA-256 相同），
说明发的是可变字体。所以磁盘上按「字族 × 子集」只存一份，@font-face 按字重分别声明、
共用同一个 src —— 既覆盖全部字重，又不多占一个字节。

只取 latin + latin-ext 两个子集：
  * 正文是英文，latin 覆盖 ASCII 与常用标点（含 – ’ “ ” …）；
  * latin-ext 补带变音符的拉丁字母，正文里确实出现（Marie Skłodowska-Curie 的 ł）；
  * 中文不下载（CJK 子集动辄数 MB），走系统栈 PingFang SC / Microsoft YaHei / Noto Sans SC。

用法（需要网络，仅构建期）：
  python build/assets/fonts/fetch_fonts.py
产出：
  build/assets/fonts/*.woff2           字体文件（按字族 × 子集去重）
  build/assets/fonts/fonts.css         本地 @font-face（相对路径、无外链）
  build/assets/fonts/fonts-manifest.json  来源、哈希、体积台账
"""

import hashlib
import io
import json
import os
import re
import sys
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
CSS_URL = ("https://miaoda.feishu.cn/fonts/css2"
           "?family=DM+Sans:wght@400;500;700"
           "&family=Host+Grotesk:wght@400;500;600"
           "&family=Fragment+Mono"
           "&family=Montserrat:wght@400;500;600"
           "&display=swap")
UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/120.0 Safari/537.36")

# 站点实际用到的字重：400 正文 / 500 标题与按钮 / 600 品牌字；
# 700 给正文里的加粗留位（英文正文原文有强调语义，渲染时可能用 <strong>）。
WANTED = {
    "DM Sans": [400, 500, 700],
    "Host Grotesk": [400, 500, 600],
    "Fragment Mono": [400],
    "Montserrat": [400, 500, 600, 700],
}
SUBSETS = ["latin", "latin-ext"]
SLUG = {
    "DM Sans": "dm-sans",
    "Host Grotesk": "host-grotesk",
    "Fragment Mono": "fragment-mono",
    "Montserrat": "montserrat",
}


def fetch(url):
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=40) as resp:
        return resp.read()


def parse_faces(css):
    """返回 [{family, weight, style, subset, url}]，subset 来自 @font-face 上方的 /* … */ 注释。"""
    faces = []
    for match in re.finditer(r"(?:/\*\s*([\w-]+)\s*\*/\s*)?@font-face\s*\{(.*?)\}", css, re.S):
        subset = match.group(1) or "latin"
        body = match.group(2)
        family = re.search(r"font-family:\s*'([^']+)'", body)
        weight = re.search(r"font-weight:\s*(\d+)", body)
        style = re.search(r"font-style:\s*(\w+)", body)
        url = re.search(r"url\((https?://[^)]+)\)", body)
        urange = re.search(r"unicode-range:\s*([^;]+);", body)
        if not (family and weight and url):
            continue
        faces.append({
            "family": family.group(1),
            "weight": int(weight.group(1)),
            "style": style.group(1) if style else "normal",
            "subset": subset,
            "url": url.group(1),
            "unicode_range": " ".join(urange.group(1).split()) if urange else "",
        })
    return faces


def main():
    print("拉取字体 CSS …")
    css = fetch(CSS_URL).decode("utf-8")
    faces = parse_faces(css)
    print("远程 @font-face 共 %d 条" % len(faces))

    # (family, subset) -> {weight: url}，按需过滤
    wanted = {}
    for face in faces:
        if face["family"] not in WANTED:
            continue
        if face["weight"] not in WANTED[face["family"]]:
            continue
        if face["subset"] not in SUBSETS or face["style"] != "normal":
            continue
        key = (face["family"], face["subset"])
        wanted.setdefault(key, {})[face["weight"]] = face

    saved = {}          # url -> (filename, bytes, sha)
    families = []       # 写 fonts.css 用
    for (family, subset) in sorted(wanted):
        weights = sorted(wanted[(family, subset)])
        first = wanted[(family, subset)][weights[0]]
        url = first["url"]
        if url in saved:
            filename, size, digest = saved[url]
        else:
            data = fetch(url)
            if data[:4] != b"wOF2":
                sys.exit("不是合法 woff2：%s" % url)
            filename = "%s-%s.woff2" % (SLUG[family], subset)
            io.open(os.path.join(HERE, filename), "wb").write(data)
            size = len(data)
            digest = hashlib.sha256(data).hexdigest()[:16]
            saved[url] = (filename, size, digest)
            print("  %-30s %7.1f KB  sha256:%s" % (filename, size / 1024, digest))
        families.append({"family": family, "subset": subset, "file": filename,
                         "weights": weights, "bytes": size, "sha256_16": digest,
                         "unicode_range": first["unicode_range"]})

    lines = [
        "/* 本地字体：由 build/assets/fonts/fetch_fonts.py 生成，勿手改。",
        "   DM Sans / Host Grotesk / Fragment Mono / Montserrat：SIL Open Font License 1.1。",
        "   同一字族各字重共用同一个可变字体文件；仅含 latin 与 latin-ext 子集，中文走系统栈。 */",
    ]
    for item in families:
        for weight in item["weights"]:
            lines.append("")
            lines.append("@font-face{")
            lines.append("  font-family:'%s';" % item["family"])
            lines.append("  font-style:normal;")
            lines.append("  font-weight:%d;" % weight)
            lines.append("  font-display:swap;")
            lines.append("  src:url('%s') format('woff2');" % item["file"])
            if item["unicode_range"]:
                lines.append("  unicode-range:%s;" % item["unicode_range"])
            lines.append("}")
    io.open(os.path.join(HERE, "fonts.css"), "w", encoding="utf-8", newline="\n").write(
        "\n".join(lines) + "\n")

    total = sum(v[1] for v in saved.values())
    print("\n磁盘 %d 个文件 / %.2f MB；@font-face %d 条"
          % (len(saved), total / 1024 / 1024, sum(len(f["weights"]) for f in families)))
    io.open(os.path.join(HERE, "fonts-manifest.json"), "w", encoding="utf-8", newline="\n").write(
        json.dumps({
            "css_source": CSS_URL,
            "note": "CDN 对同一字族的多个字重返回同一文件（可变字体），故按字族×子集去重",
            "families": families,
            "total_bytes": total,
        }, ensure_ascii=False, indent=2) + "\n")


if __name__ == "__main__":
    main()
