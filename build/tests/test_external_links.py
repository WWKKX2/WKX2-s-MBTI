#!/usr/bin/env python3
"""外链白名单测试：只允许 <a href> 指向作者主页 wwkkx2.github.io，资源引用和仿冒域名一律拒绝。"""
from __future__ import annotations

import importlib.util
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
_spec = importlib.util.spec_from_file_location("check_repo_ext_test", ROOT / "build" / "check_repo.py")
cr = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(cr)


def run_case(html: str) -> tuple[list[str], list[str]]:
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        (root / "dist").mkdir()
        (root / "dist" / "index.html").write_text(html, encoding="utf-8")
        (root / "dist" / "method.html").write_text("<p>ok</p>", encoding="utf-8")
        return cr.check_dist_offline(root), cr.check_dist_links(root)


class ExternalAllowlistTest(unittest.TestCase):
    def test_author_anchor_allowed_and_not_treated_as_dead_relative_link(self):
        off, links = run_case('<a href="https://wwkkx2.github.io" target="_blank" rel="noopener noreferrer">主页</a>')
        self.assertEqual(off, [])
        self.assertEqual(links, [])

    def test_whitelisted_origin_cannot_serve_resources(self):
        # 即使是作者域名，也禁止拿它当样式表、脚本、图片、iframe 地址加载
        for snippet in (
            '<link rel="stylesheet" href="https://wwkkx2.github.io/app.css">',
            '<script src="https://wwkkx2.github.io/x.js"></script>',
            '<img src="https://wwkkx2.github.io/logo.png" alt="">',
            '<iframe src="https://wwkkx2.github.io/"></iframe>',
            '<a data-href="https://evil.example" href="https://wwkkx2.github.io.evil.com/">x</a>',
        ):
            off, _ = run_case(snippet)
            self.assertTrue(off, "应拒绝：" + snippet)

    def test_lookalike_domains_and_other_https_anchors_rejected(self):
        for u in (
            "https://wwkkx2.github.io.evil.com/",
            "https://evilwwkkx2.github.io/",
            "http://wwkkx2.github.io/",
            "https://github.com/WWKKX2",
            "//wwkkx2.github.io/",
        ):
            off, links = run_case(f'<a href="{u}">x</a>')
            self.assertTrue(off, "应拒绝非精确白名单：" + u)

    def test_data_href_not_mistaken_for_href(self):
        off, links = run_case('<a data-href="https://example.com/x" href="method.html">x</a>')
        self.assertEqual(off, [])
        self.assertEqual(links, [])


if __name__ == "__main__":
    unittest.main()