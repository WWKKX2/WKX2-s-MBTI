#!/usr/bin/env python3
"""agent 可见文本的审计仪：量出「哪些文字真正赚到了它的上下文窗口」。

    python build/agent_text_audit.py                      # 打印摘要
    python build/agent_text_audit.py --write              # 重写 docs/agent-text-audit.json / .md
    python build/agent_text_audit.py --baseline-zip PATH  # 用任务开始前的备份 zip 作为 before 快照

它做四件可复现的事：
  1. 统计每份 agent 可见文档的字符 / 字节 / token（cl100k_base；无 tiktoken 时用估算并标注）。
  2. 在「改动前」的备份快照上跑 build/check_repo.py 的全部规则 → 数出当时就存在、却没人发现的漂移。
  3. 在沙盒副本上重放 build/tests/test_check_repo.py 的变异清单 → 证明每条规则都能抓到违规。
  4. 为四个典型任务算「改前要读多少 token / 改后只读 AGENTS.md + 命令输出要多少 token」。
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import shutil
import subprocess
import sys
import tempfile
import time
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "build"))
import check_repo as cr  # noqa: E402

DEFAULT_ZIP = Path(r"D:\AI\Deepseekharness\_backups\WKX2s-MBTI_backup_20261226.zip")
PREFIX = "WKX2's MBTI/"

# 审计语料：仓库内 / 本机宣传片工程中「写给 agent 或会被 agent 当依据读」的文本。
CORPUS = [
    ("AGENTS.md", "instruction", "agent 入口（新建，机器校验命令与路径）"),
    ("promo-video/AGENTS.md", "instruction", "宣传片 agent 规则（原 8.2 KB 框架手册）"),
    ("promo-video/CLAUDE.md", "instruction", "Claude 入口（原与 AGENTS.md 近乎逐字重复）"),
    ("README.md", "user+agent", "功能 / 构建 / 仓库结构 / 数字"),
    ("docs/project.md", "spec+log", "决策 + 带日期实测台账 + 变更历史"),
    ("docs/design-system.md", "spec+log", "设计系统与各阶段实测记录"),
    ("docs/wireframe.md", "spec", "区块与线框"),
    ("docs/design-audit.md", "spec", "模板解剖（P2）"),
    ("docs/visual-assets.md", "spec", "视觉资产清单"),
    ("docs/brief.md", "spec", "需求原点"),
    ("promo-video/SPEC.md", "spec", "宣传片分镜与规格"),
    ("promo-video/STORYLINES.md", "spec", "三条候选故事线"),
    ("promo-video/REVIEW.md", "spec", "宣传片验收记录"),
    ("quiz/README.md", "reference", "题库来源 / 计分 / 许可"),
    ("quiz/jungian-functions/README.md", "reference", "八维题库整理说明"),
    ("quiz/问卷-中文版.md", "reference", "纸质问卷版"),
    ("build/assets/fonts/README.md", "reference", "字体来源与 OFL"),
    ("content/extraction-report.md", "reference", "抓取抽取报告"),
    ("NOTICE.md", "reference", "版权归属"),
]

# 一条规则取代了文档里的哪句话（用于报告；id 必须与 check_repo.RULES 一致）
REPLACES = {
    "data.types": "types.json 的 16 型 / 4 角色 / 8 板块结构约定（README 仓库结构、project.md §3）",
    "data.type_files": "「每型 8 个板块、正文块类型白名单、非空」的抽取与校验口径",
    "data.functions": "「8 功能 × 4 节、颜色 token 必须 --ds-fn-*」",
    "data.type_functions": "「16 型功能栈与阴影功能总表（理论推导）」——改为由四字母现场推导比对",
    "data.oejts": "「OEJTS 16 个正负号不能错位 / 常数与区间」纠错记录（§12.13）",
    "data.ipip50": "「IPIP-50 五因子正反向键计数、中点 30、范围 10–50」",
    "data.jungian8": "「8 功能 × 6 题（正反各 3）、权重 4/3/2/1、clamp(50+25·fit)」",
    "data.k2c_zh": "「Keys2Cognition 48 题中文对照齐全」",
    "data.question_bank": "「9 套 756 题；K2C 48 / Caloz 30 接入计分；Caloz 24 计分 + 4 对照 + 2 选择」",
    "score.oejts": "「全 5→INFP 20/32/20/28、全 1→ESTJ 28/16/28/20、全 3→ISFJ 24×4、示例→INTJ」黄金向量",
    "score.ipip50": "「全选 3 每因子 30 分（中点）」",
    "score.jungian8": "「全选 3 全型 50；Fi/Ne/Si/Te 极端向量 → ENFP 100 且四型并列」",
    "score.balance": "「三档每功能题数：精简 6 / 长版 12 / Caloz 6」",
    "css.tokens": "「229 个 --ds-* 变量、亮色只由 data-theme 切换、不用 prefers-color-scheme」",
    "css.hardcoded": "「tokens.css 之外 0 处硬编码颜色」",
    "css.closure": "「全部 var() 引用可解析（含注入/宿主白名单）」",
    "css.external": "「CSS 零外链、无 @import、相对路径」",
    "css.self_check": "「python build/check_css.py 退出码 0」",
    "dist.pages": "「共 26 个 HTML 页面」",
    "dist.clean": "「产出里没有 TODO / 示例 / 占位 / lorem」",
    "dist.offline": "「零外部请求：无外链、无绝对路径、运行时 JS 无网络 API」",
    "dist.links": "「零死链（1905→1953 条）」",
    "dist.nojs": "「无 JS 仍整页可读：每型 8 板块」",
    "dist.assets_mirror": "「dist 资源是 build/assets 的镜像」",
    "dist.js_syntax": "「运行时 JS 语法有效」（原先只靠浏览器手测）",
    "pack.policy": "「Go 静态单文件 + 仅回环随机端口；关闭只允许 Dispatch + Destroy，禁止 Terminate()」",
    "pack.titlebar": "「EDGE=10、三色交通灯 #ff5f57/#febc2e/#28c840、激活态与 sync 命令契约」",
    "pack.exe": "「exe ≤ 12 MB 体积预算」",
    "pack.dist_sync": "「pack/dist 每次从 dist /MIR，exe 内嵌的是最新站点」",
    "repo.gitignore": "「归档 / 加工产物 / exe / 宣传片工程不入库」",
    "repo.ci": "「CI 必须跑 build.py、check_css.py、check_repo.py、unittest 并检查 dist 漂移」",
    "docs.agents": "「AGENTS.md 只写能被解析验证的命令与路径，≤ 3000 字符」",
    "docs.promo_pointer": "「框架手册交给已安装的 skill，promo AGENTS ≤ 1500 字符、CLAUDE 只做指针」",
    "docs.readme_facts": "「README 数字必须与实测一致（页数 / token / 文件数 / exe 字节 / 题库 / 正文块）」",
    "docs.local_links": "「文档内本地链接不失效」",
    "promo.structure": "「37.5 s / 1920×1080 / 8 场景首尾相接 / 确定性无随机与时间 API / 素材存在」",
    "promo.facts": "「画面数字与实测一致：exe MB、9 套 756 题、96·48·30、26 页」",
    "promo.artifact": "「成片 ≥ 40 MB」",
    "pair.contract": "「配对功能页与 5 种结构形态、非打分承诺」（原设计意图仅散见于规划文本）",
    "dist.local_data": "「续答/摘抄/收藏跨页 localStorage 键名一致、导入备份格式与隐私说明一致」",
    "promo.no_sensitive": "",
}
REPLACES.pop("promo.no_sensitive")

# 典型任务在改动前 / 改动后必须读的文本（用来量上下文开销）
TASK_PACKS = {
    "新会话入门（先读什么）": {
        "before": ["README.md", "docs/project.md"],
        "after_files": ["AGENTS.md"],
        "after_outputs": ["facts", "list"],
    },
    "改样式 / 设计 token": {
        "before": ["README.md", "docs/design-system.md", "docs/project.md"],
        "after_files": ["AGENTS.md"],
        "after_outputs": ["list_css", "facts"],
    },
    "改计分 / 题库 / 八维数据": {
        "before": ["README.md", "quiz/README.md", "quiz/jungian-functions/README.md", "docs/project.md"],
        "after_files": ["AGENTS.md"],
        "after_outputs": ["facts", "list_data_score"],
    },
    "改宣传片（promo-video）": {
        "before": ["promo-video/AGENTS.md", "promo-video/CLAUDE.md", "promo-video/SPEC.md",
                   "promo-video/STORYLINES.md", "promo-video/REVIEW.md"],
        "after_files": ["promo-video/AGENTS.md"],
        "after_outputs": ["list_promo"],
    },
}


# ── token 计量 ──────────────────────────────────────────────────────────────
class Counter:
    def __init__(self):
        try:
            import tiktoken
            self.enc = tiktoken.get_encoding("cl100k_base")
            self.name = "tiktoken/cl100k_base"
            self.exact = True
        except Exception:
            self.enc = None
            self.name = "estimate(ascii/4 + cjk*0.7)"
            self.exact = False

    def n(self, text: str) -> int:
        if not text:
            return 0
        if self.enc is not None:
            return len(self.enc.encode(text, disallowed_special=()))
        ascii_n = sum(1 for c in text if ord(c) < 128)
        other = len(text) - ascii_n
        return int(math.ceil(ascii_n / 4 + other * 0.7))


def sha(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()[:16]


# ── before 快照 ─────────────────────────────────────────────────────────────
def load_baseline(zip_path: Path) -> dict[str, str]:
    out: dict[str, str] = {}
    with zipfile.ZipFile(zip_path) as z:
        names = set(z.namelist())
        for rel, _role, _note in CORPUS:
            arc = PREFIX + rel
            if arc in names:
                out[rel] = z.read(arc).decode("utf-8", errors="replace")
    return out


# ── 变异证明（复用 build/tests 的清单）────────────────────────────────────────
def mutation_proof() -> list[dict]:
    import importlib.util
    spec = importlib.util.spec_from_file_location("tcr", ROOT / "build/tests/test_check_repo.py")
    tcr = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(tcr)
    tmp = Path(tempfile.mkdtemp(prefix="mbti_audit_mut_"))
    sandbox = tmp / "repo"
    out = []
    try:
        shutil.copytree(ROOT, sandbox, ignore=tcr._ignore)
        for rid, label, apply in tcr.MUTATIONS:
            fn = tcr.RULES_BY_ID[rid]
            if cr._skip_reason(fn, sandbox):
                out.append({"id": rid, "mutation": label, "caught": None})
                continue
            sb = tcr.Sandbox(sandbox)
            try:
                apply(sb)
                try:
                    vio = fn(sandbox) or []
                except Exception as exc:
                    vio = ["exception %s" % exc]
            finally:
                sb.restore()
            out.append({"id": rid, "mutation": label, "caught": bool(vio)})
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    return out


# ── 在 before 快照上跑规则 ───────────────────────────────────────────────────
def rules_on_baseline(zip_path: Path) -> list[dict]:
    tmp = Path(tempfile.mkdtemp(prefix="mbti_audit_base_"))
    try:
        with zipfile.ZipFile(zip_path) as z:
            for info in z.infolist():
                if not info.is_dir() and info.filename.startswith(PREFIX):
                    info.filename = info.filename[len(PREFIX):]
                    z.extract(info, tmp / "repo")
        res = cr.run_rules(tmp / "repo")
        for r in res:
            r["violations"] = r["violations"][:6]
        return res
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def _cli_output(args: list[str]) -> str:
    r = subprocess.run([sys.executable] + args, cwd=str(ROOT), capture_output=True, text=True,
                       encoding="utf-8", errors="replace")
    return r.stdout


def _list_for(area_prefixes: list[str]) -> str:
    lines = []
    for fn in cr.RULES:
        m = fn._rule
        if any(m["id"] == p or m["id"].startswith(p + ".") or m["area"] == p for p in area_prefixes):
            lines.append("%-22s %-6s %s" % (m["id"], m["area"], m["title"]))
    return "\n".join(lines)


# ── 主流程 ──────────────────────────────────────────────────────────────────
def build_report(zip_path: Path | None) -> dict:
    ctr = Counter()
    facts = cr.facts(ROOT)

    before_text = load_baseline(zip_path) if zip_path and zip_path.exists() else {}
    rows = []
    for rel, role, note in CORPUS:
        b = before_text.get(rel, "")
        p = ROOT / rel
        a = p.read_text(encoding="utf-8") if p.exists() else ""
        rows.append({
            "file": rel, "role": role, "note": note,
            "before_tokens": ctr.n(b), "before_chars": len(b),
            "after_tokens": ctr.n(a), "after_chars": len(a),
            "existed_before": bool(b), "exists_after": bool(a),
        })
    base_rows = [r for r in rows if r["existed_before"]]
    sum_b = sum(r["before_tokens"] for r in base_rows)
    sum_a_same = sum(r["after_tokens"] for r in base_rows)

    # 旧式 AGENTS/CLAUDE 重复度
    dup = None
    if "promo-video/AGENTS.md" in before_text and "promo-video/CLAUDE.md" in before_text:
        a_lines = [ln.strip() for ln in before_text["promo-video/AGENTS.md"].splitlines() if ln.strip()]
        c_lines = [ln.strip() for ln in before_text["promo-video/CLAUDE.md"].splitlines() if ln.strip()]
        common = len(set(a_lines) & set(c_lines))
        dup = {"agents_lines": len(a_lines), "claude_lines": len(c_lines), "shared_unique_lines": common}

    # 规则变体证明
    t0 = time.time()
    muts = mutation_proof()
    mut_secs = round(time.time() - t0, 1)
    caught = [m for m in muts if m["caught"] is True]
    uncaught = [m for m in muts if m["caught"] is False]
    skipped_mut = [m for m in muts if m["caught"] is None]

    # before 快照上的规则结果
    base_rules = None
    if before_text:
        base_rules = rules_on_baseline(zip_path)

    # 上下文包
    facts_out = _cli_output(["build/check_repo.py", "--facts"])
    list_all = _cli_output(["build/check_repo.py", "--list"])
    packs = {}
    for name, pack in TASK_PACKS.items():
        b = sum(ctr.n(before_text.get(f, "")) for f in pack["before"]) if before_text else None
        a_files = sum(ctr.n((ROOT / f).read_text(encoding="utf-8")) for f in pack["after_files"] if (ROOT / f).exists())
        a_out = 0
        for o in pack["after_outputs"]:
            if o == "facts":
                a_out += ctr.n(facts_out)
            elif o == "list":
                a_out += ctr.n(list_all)
            elif o == "list_css":
                a_out += ctr.n(_list_for(["css"]))
            elif o == "list_data_score":
                a_out += ctr.n(_list_for(["data", "score"]))
            elif o == "list_promo":
                a_out += ctr.n(_list_for(["promo"]))
        packs[name] = {"before_tokens": b, "after_files_tokens": a_files, "after_output_tokens": a_out,
                       "after_tokens": a_files + a_out,
                       "after_inputs": pack["after_files"] + ["check_repo 输出:" + ",".join(pack["after_outputs"])]}

    # 文本中仍值得保留的（默认加载只有 AGENTS.md）
    rules = [{"id": fn._rule["id"], "area": fn._rule["area"], "title": fn._rule["title"],
              "optional": fn._rule["optional"], "replaces": REPLACES.get(fn._rule["id"], "")}
             for fn in cr.RULES]
    return {
        "generated": time.strftime("%Y-%m-%d %H:%M:%S"),
        "tokenizer": ctr.name, "tokenizer_exact": ctr.exact,
        "baseline_zip": str(zip_path) if zip_path else None,
        "facts": facts,
        "corpus": rows,
        "totals": {"before_tokens_same_files": sum_b, "after_tokens_same_files": sum_a_same,
                   "after_tokens_with_new_agents": sum(r["after_tokens"] for r in rows if r["exists_after"]),
                   "default_loaded_tokens": next(r["after_tokens"] for r in rows if r["file"] == "AGENTS.md")},
        "promo_agents_duplication": dup,
        "rules": rules,
        "mutation": {"total": len(muts), "caught": len(caught), "uncaught": uncaught, "skipped": skipped_mut,
                     "seconds": mut_secs, "results": muts},
        "baseline_rules": base_rules,
        "task_packs": packs,
        "outputs": {"facts_tokens": ctr.n(facts_out), "list_tokens": ctr.n(list_all)},
    }


def render_md(rep: dict) -> str:
    f = rep["facts"]
    L = []
    w = L.append
    w("# Agent 可见文本审计：哪些文字赚到了它的上下文窗口")
    w("")
    w("> 由 `python build/agent_text_audit.py --write` 生成（%s），原始数据见 `docs/agent-text-audit.json`。  " % rep["generated"])
    w("> token 计量：%s%s。" % (rep["tokenizer"], "" if rep["tokenizer_exact"] else "（估算）"))
    w("")
    w("## 一句话结论")
    w("")
    t = rep["totals"]
    m = rep["mutation"]
    w("默认进上下文的 agent 文本从 **不存在 AGENTS.md → 只能整读 README + 135 KB 的 project.md**，变成 **只读 1 份 %d token 的 `AGENTS.md`**；"
      "规则全部下放给 `build/check_repo.py` 的 %d 条可执行不变量，其中 %d/%d 条在沙盒里注入违规后被当场抓住（%s 秒）。"
      "数值类事实改由 `python build/check_repo.py --facts` 按需输出（%d token），不再抄进正文。"
      % (t["default_loaded_tokens"], len(rep["rules"]), m["caught"], m["total"], m["seconds"], rep["outputs"]["facts_tokens"]))
    w("")
    if rep["baseline_rules"] is not None:
        br = rep["baseline_rules"]
        bf = [r for r in br if r["status"] == "fail"]
        w("**新规则回放到改动前的备份快照上有 %d 条 FAIL**：%s。"
          "其中 `docs.readme_facts`、`promo.facts` 是文字里的数字当时已经和实物对不上（旧文本本身就错，见 3.2）；"
          "`docs.agents`、`docs.promo_pointer`、`repo.ci` 是缺契约（没有根 AGENTS.md、宣传片 AGENTS 是 8 KB 框架手册且与 CLAUDE.md 重复、CI 没跑这些检查）。"
          % (len(bf), "、".join("`%s`" % r["id"] for r in bf)))
        w("")

    w("## 1. 语料账本：改前 vs 改后")
    w("")
    w("| 文件 | 角色 | 改前 token | 改后 token | 说明 |")
    w("|---|---|---:|---:|---|")
    for r in rep["corpus"]:
        w("| `%s` | %s | %s | %d | %s |" % (r["file"], r["role"], ("%d" % r["before_tokens"]) if r["existed_before"] else "—（无）",
                                           r["after_tokens"], r["note"]))
    w("| **合计（改前已存在的 18 份）** | | **%d** | **%d** | 去掉可执行化/重复后的净变化 |" % (
        t["before_tokens_same_files"], t["after_tokens_same_files"]))
    w("")
    if rep["promo_agents_duplication"]:
        d = rep["promo_agents_duplication"]
        w("- `promo-video/AGENTS.md` 与 `CLAUDE.md` 原本几乎是同一份框架手册：%d 行 / %d 行，其中 %d 条非空行完全重复 → 现改为「一份项目规则 + 一行指针」。"
          % (d["agents_lines"], d["claude_lines"], d["shared_unique_lines"]))
    w("- 未纳入语料：`.workbuddy-ai/memory/*`、`16personalities_pages/`、`deepseek_harness/`（个人归档/记忆，不入库）、题库 `raw/` 原站题面与许可原文（数据/法务文本，非指令）。")
    w("")

    w("## 2. 从「文字」变成「代码 / 类型 / lint / 测试」的清单")
    w("")
    w("每条规则都是 `build/check_repo.py` 里一个返回违规列表的函数；`build/tests/test_check_repo.py: MUTATIONS` 为每条规则准备了至少一种「故意搞坏」的变异。")
    w("")
    w("| 规则 id | 区域 | 它取代的文档说法 | 变异测试 |")
    w("|---|---|---|---|")
    mut_by = {x["id"]: x for x in rep["mutation"]["results"]}
    for r in rep["rules"]:
        mm = mut_by.get(r["id"], {})
        mark = "✅ 抓到" if mm.get("caught") else ("跳过" if mm.get("caught") is None else "❌ 未抓到")
        w("| `%s` | %s | %s | %s：%s |" % (r["id"], r["area"], r["replaces"] or r["title"], mark, mm.get("mutation", "—")))
    w("")

    w("## 3. 经验证据")
    w("")
    w("### 3.1 变异测试：规则不是摆设")
    w("")
    w("在仓库的临时沙盒副本上，对每条规则执行其变异（改坏 JSON 字段 / 翻转系数 / 注入外链 / 删页面 / 篡改数字…），"
      "要求「未变异时 PASS、注入后 FAIL、还原后再 PASS」。本次本地结果：**%d/%d 条被抓住**，%d 条因缺可选依赖跳过，未抓到 %d 条，耗时 %s 秒。"
      % (m["caught"], m["total"], len(m["skipped"]), len(m["uncaught"]), m["seconds"]))
    w("")
    w("复现：`python -m unittest discover -s build/tests -v`（CI 同款步骤，见 `.github/workflows/ci.yml`）。")
    w("")
    if rep["baseline_rules"] is not None:
        w("### 3.2 回放到改动前快照：旧文本本来就有的错与缺口")
        w("")
        w("| 规则 | 改动前快照上的结果 | 抓到的问题 |")
        w("|---|---|---|")
        for r in rep["baseline_rules"]:
            if r["status"] == "fail":
                w("| `%s` | FAIL | %s |" % (r["id"], "；".join(x.replace("|", "/") for x in r["violations"][:4])))
        w("")
        w("具体到数字：旧 README 写「82 个文件 / 2.92 MB」（实测 83 个 / 2.97 MB）、目录注释写「225 个设计 token」（实测 229）；"
          "旧宣传片画面写「10.42 MB」（当前 exe 10,475,520 字节 = 10.48 MB）。这些都在本次被 lint 抓住并改正，此后由 CI 看守。")
        w("")
        w("另有 %d 条规则在旧快照上已经 PASS：它们守住的是既有事实（24 页、零外链、零死链、无硬编码颜色、Go 外壳策略等），"
          "只是此前靠人肉和零散脚本检查，现在收拢成同一入口。"
          % sum(1 for r in rep["baseline_rules"] if r["status"] == "pass"))
        w("")
    w("### 3.3 上下文成本：四个典型任务改前要读多少、改后要读多少")
    w("")
    w("| 任务 | 改前（整读这些文档） | 改后（AGENTS.md + 命令输出） | 省下 |")
    w("|---|---:|---:|---:|")
    for name, p in rep["task_packs"].items():
        if p["before_tokens"] is None:
            continue
        saved = p["before_tokens"] - p["after_tokens"]
        pct = (100.0 * saved / p["before_tokens"]) if p["before_tokens"] else 0
        w("| %s | %d token | %d token（文件 %d + 输出 %d） | **%d token（%.0f%%）** |" % (
            name, p["before_tokens"], p["after_tokens"], p["after_files_tokens"], p["after_output_tokens"], saved, pct))
    w("")
    w("「改后」的 token 里包含真实运行 `python build/check_repo.py --facts`（%d token）和 `--list` 的输出（全文 %d token，按区域过滤后更少）。"
      % (rep["outputs"]["facts_tokens"], rep["outputs"]["list_tokens"]))
    w("")
    w("### 3.4 哪些文字仍然值得占上下文（留下来的理由）")
    w("")
    w("留下来的只有两类，都可以被审计：")
    w("")
    w("1. **机器查不了的判断**：视觉意图（`docs/design-system.md` 的主题/配色依据）、需求原点（`docs/brief.md`）、宣传片故事线（`promo-video/SPEC.md` / `STORYLINES.md`）、"
      "决策与风险（`docs/project.md` 的决策表）。它们没有「正确与否」可断言，所以不再被默认加载，只在做对应改动时按需打开。")
    w("2. **会过期的事实**：页数 / token 数 / exe 字节 / 题量 / 画面里的数字。全部迁到 `--facts` 与 `docs.readme_facts`、`promo.facts` 两条 lint 之下："
      "改错了会 CI 变红，而不是悄悄错在文档里。")
    w("")
    w("默认加载的 `AGENTS.md` 自身也在规则之下：`docs.agents` 强制它 ≤ 3000 字符，且反引号里出现的每个 `*.py / *.md / *.bat / ...` 路径必须真实存在；"
      "`docs.promo_pointer` 强制 `promo-video/AGENTS.md` ≤ 1500 字符、`CLAUDE.md` 只是一行指针。")
    w("")
    w("## 4. 当前机器可测事实（`--facts` 摘要）")
    w("")
    w("| 指标 | 值 |")
    w("|---|---|")
    for k in ("pages", "dist_files", "dist_mb", "tokens", "css_files", "woff2", "svg", "types", "blocks",
              "bank_sets", "bank_items", "oejts_items", "ipip_items", "jungian8_items", "exe_bytes", "exe_mb"):
        w("| %s | %s |" % (k, f[k]))
    w("")
    w("> 注：`exe_sha256` 与分块统计在 JSON 里；本文件由脚本生成，不要手改个别数字——重跑 `--write`。")
    w("")
    return "\n".join(L) + "\n"


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--write", action="store_true", help="写入 docs/agent-text-audit.json / .md")
    ap.add_argument("--baseline-zip", default=str(DEFAULT_ZIP), help="改动前备份 zip 路径（用于 before 对比）")
    ap.add_argument("--no-baseline", action="store_true", help="跳过 zip 对比，仅量当前")
    ap.add_argument("--json", action="store_true", help="把 JSON 打到 stdout")
    args = ap.parse_args(argv)
    zp = None if args.no_baseline else Path(args.baseline_zip)
    if zp and not zp.exists():
        print("基线 zip 不存在：%s（继续，仅量当前）" % zp, file=sys.stderr)
        zp = None
    rep = build_report(zp)
    if args.json:
        print(json.dumps(rep, ensure_ascii=False, indent=2))
        return 0
    if args.write:
        out_json = ROOT / "docs/agent-text-audit.json"
        out_md = ROOT / "docs/agent-text-audit.md"
        out_json.write_text(json.dumps(rep, ensure_ascii=False, indent=2), encoding="utf-8")
        out_md.write_text(render_md(rep), encoding="utf-8")
        print("written:", out_json.name, out_md.name)
    t = rep["totals"]
    print("tokenizer:", rep["tokenizer"])
    print("corpus before/after tokens (same files):", t["before_tokens_same_files"], "->", t["after_tokens_same_files"])
    print("default loaded (AGENTS.md):", t["default_loaded_tokens"])
    m = rep["mutation"]
    print("mutations caught: %d/%d (uncaught=%d skipped=%d, %ss)" % (m["caught"], m["total"], len(m["uncaught"]), len(m["skipped"]), m["seconds"]))
    if rep["baseline_rules"] is not None:
        print("baseline snapshot rule failures:", [r["id"] for r in rep["baseline_rules"] if r["status"] == "fail"])
    for name, p in rep["task_packs"].items():
        if p["before_tokens"] is not None:
            print("  %-24s %6d -> %5d tokens" % (name, p["before_tokens"], p["after_tokens"]))
    return 0


if __name__ == "__main__":
    sys.exit(main())