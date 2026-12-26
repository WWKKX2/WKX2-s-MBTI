#!/usr/bin/env python3
"""build/minify.py 的语义安全测试：压缩不能改变 CSS 分词或 JS 的 ASI。"""
from __future__ import annotations

import importlib.util
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
_spec = importlib.util.spec_from_file_location("minify_under_test", ROOT / "build" / "minify.py")
m = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(m)


class MinifyCSSTest(unittest.TestCase):
    def test_keeps_media_query_and_selector_whitespace(self):
        src = (
            "@media (max-width: 999px) and (min-width: 768px) { .a :hover { color: red; } }\n"
            ".b:not(.c) .d { margin: 0; }\n"
            "calc(100% - 4px);\n"
        )
        out = m.minify_css(src)
        self.assertIn("and (min-width:768px)", out)
        self.assertNotIn("and(", out)
        self.assertIn(".a :hover", out)
        self.assertIn(":not(.c) .d", out)
        self.assertIn("calc(100% - 4px)", out)

    def test_strips_comments_and_trailing_semicolon(self):
        out = m.minify_css("/* 注释 */\n.a { color: red; margin: 0; }\n")
        self.assertEqual(out.strip(), ".a{color:red;margin:0}")

    def test_preserves_strings(self):
        out = m.minify_css('.a::after { content: "a  b ; }"; }')
        self.assertIn('content:"a  b ; }"', out)


class MinifyJSTest(unittest.TestCase):
    def test_keeps_line_breaks_for_asi(self):
        src = "function f() {\n  return\n  1\n}\n"
        out = m.minify_js(src)
        self.assertIn("return\n1", out)

    def test_keeps_literals_and_regex(self):
        src = "const s = 'a // b /* c */';\nconst r = /\\/\\*/g;\nconst t = `x\n  y`;\n"
        out = m.minify_js(src)
        self.assertIn("'a // b /* c */'", out)
        self.assertIn("/\\/\\*/g", out)
        self.assertIn("`x\n  y`", out)

    def test_strips_comments_but_not_newlines(self):
        src = "// 行注释\nconst a = 1; /* 块\n注释 */\nconst b = 2;\n"
        out = m.minify_js(src)
        self.assertNotIn("注释", out)
        self.assertEqual(out.count("\n"), 2)
        self.assertIn("const a = 1;", out)


if __name__ == "__main__":
    unittest.main()