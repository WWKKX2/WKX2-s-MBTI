#!/usr/bin/env python3
"""build/check_repo.py 的测试：真实仓库全绿 + 每条规则都做过「变异测试」。

变异测试用来证明规则不是摆设：在临时沙盒副本里故意制造一种违规，规则必须报错；
随后还原。没有变异用例的规则会被 test_every_rule_has_a_mutation 判失败。

    python -m unittest discover -s build/tests -v
"""
from __future__ import annotations

import importlib.util
import json
import re
import shutil
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
_spec = importlib.util.spec_from_file_location("check_repo_under_test", ROOT / "build" / "check_repo.py")
cr = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(cr)
RULES_BY_ID = {fn._rule["id"]: fn for fn in cr.RULES}

# 沙盒不复制的大目录（与规则无关的缓存 / 归档 / 渲染中间物）
SKIP_DIRS = {".git", "16personalities_pages", "deepseek_harness", "__pycache__"}
SKIP_PROMO = {".hyperframes", ".thumbnails", ".waveform-cache", "tools", "renders"}


def _ignore(src: str, names: list[str]) -> set[str]:
    here = Path(src).resolve()
    out = set()
    for n in names:
        if here == ROOT and n in SKIP_DIRS:
            out.add(n)
        if here == ROOT / "promo-video" and n in SKIP_PROMO:
            out.add(n)
    return out


class Sandbox:
    """记录第一次触碰前的字节，restore() 无损还原。"""

    def __init__(self, root: Path):
        self.root = root
        self.saved: dict[str, bytes | None] = {}

    def _keep(self, rel: str):
        if rel not in self.saved:
            p = self.root / rel
            self.saved[rel] = p.read_bytes() if p.exists() else None

    def read(self, rel: str) -> str:
        return (self.root / rel).read_text(encoding="utf-8")

    def write(self, rel: str, text: str):
        self._keep(rel)
        (self.root / rel).write_text(text, encoding="utf-8")

    def write_bytes(self, rel: str, data: bytes):
        self._keep(rel)
        (self.root / rel).write_bytes(data)

    def replace(self, rel: str, old: str, new: str, count: int = 1):
        self._keep(rel)
        p = self.root / rel
        t = p.read_text(encoding="utf-8")
        if old not in t:
            raise AssertionError("变异目标不存在：%s 里找不到 %r" % (rel, old))
        p.write_text(t.replace(old, new, count), encoding="utf-8")

    def sub(self, rel: str, pattern: str, repl: str, count: int = 1):
        self._keep(rel)
        p = self.root / rel
        t = p.read_text(encoding="utf-8")
        new_t, n = re.subn(pattern, repl, t, count=count)
        if n == 0:
            raise AssertionError("变异正则没命中：%s %s" % (rel, pattern))
        p.write_text(new_t, encoding="utf-8")

    def edit_json(self, rel: str, fn):
        self._keep(rel)
        p = self.root / rel
        d = json.loads(p.read_text(encoding="utf-8"))
        r = fn(d)
        if r is not None:
            d = r
        p.write_text(json.dumps(d, ensure_ascii=False, indent=2), encoding="utf-8")

    def delete(self, rel: str):
        self._keep(rel)
        (self.root / rel).unlink()

    def restore(self):
        for rel, data in self.saved.items():
            p = self.root / rel
            if data is None:
                if p.exists():
                    p.unlink()
            else:
                p.write_bytes(data)
        self.saved.clear()


# ── 变异清单：每条规则至少一个 ──────────────────────────────────────────────
def _bank_set(d, sid):
    return next(t for t in d["tests"] if t["id"] == sid)


MUTATIONS = [
    ("data.types", "删掉最后一个类型", lambda m: m.edit_json("content/types.json", lambda d: d["types"].pop())),
    ("data.type_files", "INTJ 少一个板块", lambda m: m.edit_json("content/types/intj.json", lambda d: d["sections"].pop())),
    ("data.functions", "Ni 颜色 token 写错", lambda m: m.edit_json(
        "content/functions.json", lambda d: d["functions"][0].__setitem__("color_token", "--ds-fn-xx"))),
    ("data.type_functions", "INTJ 辅助功能 Te 改成 Ti", lambda m: m.edit_json(
        "content/type_functions.json", lambda d: d["types"]["INTJ"].__setitem__("stack", ["Ni", "Ti", "Fi", "Se"]))),
    ("data.oejts", "Q1 系数 +1 改 -1", lambda m: m.edit_json(
        "quiz/oejts_items.json", lambda d: next(i for i in d["items"] if i["id"] == "Q1").__setitem__("coefficient", -1))),
    ("data.ipip50", "P1 正反向键 + 改 -", lambda m: m.edit_json(
        "quiz/ipip50_items.json", lambda d: d["items"][0].__setitem__("keyed", "-"))),
    ("data.jungian8", "J01 dir 1 改 -1", lambda m: m.edit_json(
        "quiz/jungian8_items.json", lambda d: d["items"][0].__setitem__("dir", -1))),
    ("data.k2c_zh", "删掉第 48 条中文对照", lambda m: m.edit_json(
        "quiz/jungian_k2c_zh.json", lambda d: d["translations"].pop("48"))),
    ("data.question_bank", "题库少一道题", lambda m: m.edit_json(
        "quiz/jungian-functions/data/question-bank.json", lambda d: _bank_set(d, "sakinorva256")["items"].pop())),
    ("score.oejts", "score.py 的 EI 常数 30→29", lambda m: m.replace("quiz/score.py", '"EI": 30', '"EI": 29')),
    ("score.ipip50", "IPIP-50 中点 30→31", lambda m: m.edit_json(
        "quiz/ipip50_items.json", lambda d: d["scoring"].__setitem__("midpoint", 31))),
    ("score.jungian8", "主导权重 4→3", lambda m: m.edit_json(
        "quiz/jungian8_items.json", lambda d: d["scoring"]["stack_weights"].__setitem__("dominant", 3))),
    ("score.balance", "K2C 一题标签改成 Ni（分布失衡）", lambda m: m.edit_json(
        "quiz/jungian-functions/data/question-bank.json",
        lambda d: next(i for i in _bank_set(d, "k2c")["items"] if i["trait"] == "Se").__setitem__("trait", "Ni"))),
    ("css.tokens", "删掉 --ds-z-veil 定义", lambda m: m.sub("build/assets/css/tokens.css", r"--ds-z-veil\s*:[^;]*;", "")),
    ("css.hardcoded", "light.css 硬编码 #abcdef", lambda m: m.write(
        "build/assets/css/light.css", m.read("build/assets/css/light.css") + "\n.__audit_probe{color:#abcdef;}\n")),
    ("css.closure", "light.css 引用不存在的变量", lambda m: m.write(
        "build/assets/css/light.css", m.read("build/assets/css/light.css") + "\n.__audit_probe{width:var(--ds-audit-missing);}\n")),
    ("css.external", "transitions.css 加 @import", lambda m: m.write(
        "build/assets/css/transitions.css", m.read("build/assets/css/transitions.css") + '\n@import "x.css";\n')),
    ("css.self_check", "fonts.css 引用不存在的字体文件", lambda m: m.write(
        "build/assets/fonts/fonts.css", m.read("build/assets/fonts/fonts.css") + "\n@font-face{font-family:X;src:url(nope.woff2)}\n")),
    ("dist.pages", "删掉 dist/404.html", lambda m: m.delete("dist/404.html")),
    ("dist.clean", "dist/method.html 塞入 TODO", lambda m: m.write(
        "dist/method.html", m.read("dist/method.html") + "\n<!-- TODO -->\n")),
    ("dist.offline", "dist/index.html 加外链", lambda m: m.replace(
        "dist/index.html", "</body>", '<a href="https://example.com/x">x</a></body>')),
    ("dist.links", "dist/method.html 加死链", lambda m: m.replace(
        "dist/method.html", "</body>", '<a href="no-such-page.html">x</a></body>')),
    ("dist.nojs", "INTJ 详情页少一个板块", lambda m: m.replace(
        "dist/type/intj.html", '<section class="sec"', '<section class="sec-broken"')),
    ("dist.assets_mirror", "dist/assets/css 多出源 light.css（未打包产物）", lambda m: m.write(
        "dist/assets/css/light.css", "/* 未被 app.min.css 打包的残留源文件 */\n")),
    ("dist.js_syntax", "quiz.js 语法损坏", lambda m: m.write(
        "build/assets/js/quiz.js", m.read("build/assets/js/quiz.js") + "\nfunction auditBroken( {\n")),
    ("pack.policy", "main.go 里调用 Terminate()", lambda m: m.write(
        "pack/main.go", m.read("pack/main.go") + "\nfunc _auditProbe(w *webview.Window) { w.Terminate() }\n")),
    ("pack.titlebar", "EDGE 10→5", lambda m: m.replace("pack/titlebar_inject.js", "var EDGE = 10;", "var EDGE = 5;")),
    ("pack.exe", "exe 膨胀到 13 MB", lambda m: m.write_bytes(
        "MBTI-16.exe", (m.root / "MBTI-16.exe").read_bytes() + b"\0" * (3 * 1024 * 1024))),
    ("pack.dist_sync", "pack/dist 落后于 dist", lambda m: m.write(
        "pack/dist/index.html", m.read("pack/dist/index.html") + "\n")),
    ("repo.gitignore", ".gitignore 去掉 /deepseek_harness/", lambda m: m.write(
        ".gitignore", "\n".join(ln for ln in m.read(".gitignore").splitlines() if ln.strip() != "/deepseek_harness/") + "\n")),
    ("repo.ci", "ci.yml 去掉 check_repo 步骤", lambda m: m.write(
        ".github/workflows/ci.yml",
        "\n".join(ln for ln in m.read(".github/workflows/ci.yml").splitlines() if "check_repo.py" not in ln) + "\n")),
    ("docs.agents", "AGENTS.md 引用不存在的脚本", lambda m: m.replace(
        "AGENTS.md", "build/check_repo.py", "build/check_repo_missing.py")),
    ("docs.promo_pointer", "promo-video/AGENTS.md 膨胀 1600 字", lambda m: m.write(
        "promo-video/AGENTS.md", m.read("promo-video/AGENTS.md") + "\n" + "框" * 1600 + "\n")),
    ("docs.readme_facts", "README 把 229 个 token 写成 225", lambda m: m.replace("README.md", "229 个 `--ds-*`", "225 个 `--ds-*`")),
    ("docs.local_links", "README 的 LICENSE 链接失效", lambda m: m.replace("README.md", "](LICENSE)", "](LICENSE-MISSING)")),
    ("promo.structure", "s1 场景混入 Math.random", lambda m: m.write(
        "promo-video/compositions/s1-home.html", m.read("promo-video/compositions/s1-home.html") + "\n<script>Math.random();</script>\n")),
    ("promo.facts", "s8 把 26 页离线站点写成 25 页", lambda m: m.replace(
        "promo-video/compositions/s8-end.html", "26 页离线站点", "25 页离线站点")),
    ("promo.artifact", "成片被截成 1 字节", lambda m: m.write_bytes("promo-video/WKX2-MBTI-promo.mp4", b"x")),
    ("pair.contract", "把主导互通形态分支错分为双轨并行", lambda m: m.replace(
        "build/pair_model.py", 'shape_key = "dom_bridge"', 'shape_key = "dual_track"')),
    ("dist.local_data", "压缩后的档案备份 schema 版本被改坏", lambda m: m.replace(
        "dist/assets/js/archive.js", "wkx2mbti.backup.v1", "wkx2mbti.backup.v0")),
]


class TestRepoRules(unittest.TestCase):
    """真实仓库上：规则全过、事实可读、变异清单覆盖每条规则。"""

    def test_all_rules_pass(self):
        results = cr.run_rules(ROOT)
        failed = [r for r in results if r["status"] == "fail"]
        detail = "\n".join("[%s] %s\n  %s" % (r["id"], r["title"], "\n  ".join(r["violations"])) for r in failed)
        self.assertEqual([], failed, "以下规则未通过：\n" + detail)
        skipped = {r["id"] for r in results if r["status"] == "skip"}
        allowed = {fn._rule["id"] for fn in cr.RULES if fn._rule["optional"] or fn._rule["needs"]}
        # CI 里没有入库的 exe / pack/dist / promo-video，也未必装 node：只允许这些规则 SKIP
        self.assertTrue(skipped <= allowed, "出现非预期 SKIP：%s" % sorted(skipped - allowed))

    def test_every_rule_has_a_mutation(self):
        missing = sorted(set(RULES_BY_ID) - {m[0] for m in MUTATIONS})
        self.assertEqual([], missing, "这些规则没有变异证明：%s" % missing)
        unknown = sorted({m[0] for m in MUTATIONS} - set(RULES_BY_ID))
        self.assertEqual([], unknown, "变异清单里有不存在的规则：%s" % unknown)

    def test_facts_are_measurable(self):
        f = cr.facts(ROOT)
        self.assertEqual(26, f["pages"])
        self.assertEqual(16, f["types"])
        self.assertEqual(229, f["tokens"])
        self.assertEqual(9, f["bank_sets"])
        self.assertEqual(756, f["bank_items"])
        self.assertEqual(1264, f["blocks"])
        self.assertEqual(f["bank_items"], sum(t["count"] for t in json.loads(
            (ROOT / "quiz/jungian-functions/data/question-bank.json").read_text(encoding="utf-8"))["tests"]))

    def test_derive_stack_reference(self):
        # 文档/常识里最容易写错的几个类型，直接钉死
        self.assertEqual(["Ni", "Te", "Fi", "Se"], cr.derive_stack("INTJ")[0])
        self.assertEqual(["Ne", "Ti", "Fe", "Si"], cr.derive_stack("INTJ")[1])
        self.assertEqual(["Te", "Si", "Ne", "Fi"], cr.derive_stack("ESTJ")[0])
        self.assertEqual(["Ne", "Fi", "Te", "Si"], cr.derive_stack("ENFP")[0])
        self.assertEqual(["Si", "Te", "Fi", "Ne"], cr.derive_stack("ISTJ")[0])


class TestMutationProof(unittest.TestCase):
    """在沙盒副本上逐条注入违规：基准必须 PASS，注入后同一规则必须 FAIL（= 规则非空转）。"""

    sandbox: Path

    @classmethod
    def setUpClass(cls):
        cls._tmp = tempfile.mkdtemp(prefix="mbti_mutation_")
        cls.sandbox = Path(cls._tmp) / "repo"
        shutil.copytree(ROOT, cls.sandbox, ignore=_ignore)

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls._tmp, ignore_errors=True)

    def _violations(self, rid: str):
        try:
            return RULES_BY_ID[rid](self.sandbox) or []
        except Exception as exc:  # 规则异常同样算抓到变异
            return ["exception: %s: %s" % (type(exc).__name__, exc)]

    def test_mutations_are_all_caught(self):
        proven = []
        for rid, label, apply in MUTATIONS:
            with self.subTest(rule=rid, mutation=label):
                fn = RULES_BY_ID[rid]
                reason = cr._skip_reason(fn, self.sandbox)
                if reason:
                    # 可选依赖不在场（例如 CI 里没有 exe / promo-video）：该条变异无法在沙盒执行
                    self.assertTrue(fn._rule["optional"] or fn._rule["needs"], reason)
                    continue
                self.assertEqual([], self._violations(rid), "基准（未变异）应通过：%s" % rid)
                sb = Sandbox(self.sandbox)
                try:
                    apply(sb)
                    vio = self._violations(rid)
                finally:
                    sb.restore()
                self.assertTrue(vio, "注入违规 [%s] 后规则 %s 仍然通过 —— 规则空转" % (label, rid))
                self.assertEqual([], self._violations(rid), "还原后应重新通过：%s" % rid)
                proven.append(rid)
        self.assertEqual(len(proven), len(set(proven)), "同一条规则不应被重复计入")


if __name__ == "__main__":
    unittest.main(verbosity=2)