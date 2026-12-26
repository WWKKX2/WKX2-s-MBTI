# -*- coding: utf-8 -*-
"""pair_model 的可执行单元测试：黄金组合、对称性、256×4 全组合不变量与禁用词零混入。"""
from __future__ import annotations

import json
import sys
import unittest
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "build"))

import pair_model as pm  # noqa: E402

FORBIDDEN = ["TODO", "FIXME", "示例", "占位", "待接入", "lorem"]


class TestPairModel(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.m = pm.load_model(ROOT)

    def test_golden_shapes(self):
        cases = [
            ("INTJ", "INTJ", "mirror_self"),
            ("INTJ", "ENTJ", "same_pool"),
            ("INTJ", "ESTP", "first_last_swap"),
            ("INTJ", "INFJ", "dom_bridge"),
            ("INTJ", "INTP", "dual_track"),
        ]
        for a, b, want in cases:
            with self.subTest(a=a, b=b):
                r = pm.analyze(self.m, a, b, "relationships")
                self.assertEqual(want, r["shape"]["key"])

    def test_mirror_self_invariants(self):
        for code in self.m["order"]:
            r = pm.analyze(self.m, code, code, "work")
            self.assertEqual(4, r["same_axes"])
            self.assertEqual(0, r["diff_axes"])
            self.assertEqual(4, r["shared_count"])
            self.assertEqual([], r["comp_links"])
            self.assertEqual("same_dom", r["dom_links"][0]["kind"])
            self.assertEqual(4, sum(1 for row in r["matrix"] for c in row if c["kind"] == "same"))

    def test_symmetry_of_counts(self):
        """交换 A/B 后，所有可核对计数与结构形态必须不变（视角文案允许互换）。"""
        for a in self.m["order"]:
            for b in self.m["order"]:
                r1 = pm.analyze(self.m, a, b, "relationships")
                r2 = pm.analyze(self.m, b, a, "relationships")
                self.assertEqual(r1["same_axes"], r2["same_axes"])
                self.assertEqual(r1["shared_count"], r2["shared_count"])
                self.assertEqual(r1["shape"]["key"], r2["shape"]["key"])
                self.assertEqual(r1["matrix_same_cells"], r2["matrix_same_cells"])
                self.assertEqual(r1["matrix_attitude_cells"], r2["matrix_attitude_cells"])
                self.assertEqual(len(r1["dom_links"]), len(r2["dom_links"]))
                self.assertEqual(len(r1["comp_links"]), len(r2["comp_links"]))

    def test_all_1024_combinations_partition_and_cleanliness(self):
        shape_counter = Counter()
        pos_cells = 0
        for a in self.m["order"]:
            for b in self.m["order"]:
                for ctx in ("relationships", "friends", "work", "careers"):
                    r = pm.analyze(self.m, a, b, ctx)
                    shape_counter[r["shape"]["key"]] += 1
                    self.assertIn(r["shape"]["key"], pm.SHAPE_KEYS)
                    self.assertEqual(4, r["same_axes"] + r["diff_axes"])
                    self.assertEqual(4, len(r["axis_rows"]))
                    self.assertEqual(4, len(r["stack_a"]))
                    self.assertEqual(4, len(r["stack_b"]))
                    self.assertEqual(4, len(r["matrix"]))
                    for row in r["matrix"]:
                        self.assertEqual(4, len(row))
                        for cell in row:
                            self.assertIn(cell["kind"], ("same", "attitude", "distinct"))
                    # 每个共有功能在两栈各出现一次，只交叉出一个同频格
                    self.assertEqual(r["matrix_same_cells"], r["shared_count"])
                    self.assertGreaterEqual(len(r["tips"]), 3)
                    self.assertLessEqual(len(r["tips"]), 7)
                    for t in r["tips"]:
                        self.assertTrue(t["basis"].strip() and t["text"].strip())
                    self.assertTrue(r["ex_a"]["lead_zh"].strip() and r["ex_b"]["lead_zh"].strip())
                    blob = json.dumps(r, ensure_ascii=False)
                    for w in FORBIDDEN:
                        self.assertNotIn(w, blob, "配对输出混入禁用词 %s（%s × %s）" % (w, a, b))
        # 每种语境恰好把 256 个有序对完整划分为 5 个互斥形态
        self.assertEqual(256 * 4, sum(shape_counter.values()))
        per_ctx = {k: v // 4 for k, v in shape_counter.items()}
        self.assertEqual(
            {"mirror_self": 16, "same_pool": 48, "first_last_swap": 16, "dom_bridge": 48, "dual_track": 128},
            per_ctx,
        )

    def test_stack_axis_consistency(self):
        """阳面栈同根异向（如 Ni/Ne）与四字母 SN/TF 维度的态度关系必须自洽。"""
        m = self.m
        for code in m["order"]:
            sa = m["tf"][code]["stack"]
            for fid in sa:
                f = m["functions"][fid]
                self.assertEqual(fid, f["id"])
                att = m["tf"][code]
                self.assertIn(fid, att["stack"] + att["shadow"])
                self.assertEqual(8, len(set(att["stack"] + att["shadow"])))

    def test_payload_and_static_html(self):
        payload = pm.build_payload(self.m)
        raw = json.dumps(payload, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
        self.assertLess(len(raw.encode("utf-8")), 450 * 1024, "pair-data 体积超出预算")
        self.assertNotIn("fetch(", raw)
        for w in FORBIDDEN:
            self.assertNotIn(w, raw)
        self.assertEqual(16, len(payload["types"]))
        r = pm.analyze(self.m, "INTJ", "ENFP", "relationships")
        h_rel = pm.render_rel_view(self.m, r, "")
        self.assertIn('data-view="rel"', h_rel)
        self.assertIn(r["ex_a"]["lead_zh"], h_rel)
        h_cmp = pm.render_compare_html(self.m, "INTJ", "ENFP")
        self.assertIn('data-view="compare"', h_cmp)
        for w in FORBIDDEN:
            self.assertNotIn(w, h_rel)
            self.assertNotIn(w, h_cmp)

    def test_bad_input_rejected(self):
        with self.assertRaises(ValueError):
            pm.analyze(self.m, "XXXX", "INTJ", "relationships")
        with self.assertRaises(ValueError):
            pm.analyze(self.m, "INTJ", "ENFP", "unknown_ctx")


if __name__ == "__main__":
    unittest.main()
