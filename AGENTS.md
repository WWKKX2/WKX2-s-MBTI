# AGENTS.md · WKX2's MBTI

纯静态离线 MBTI / 荣格八维图鉴站（Python 标准库构建）+ Go / WebView2 单文件 Windows exe。
规则不写在正文里，全部可执行：改完先跑下面命令，失败即违规。

## 命令

- 建站：`python build/build.py`（生成 `dist/`，内置自检）
- 设计 token：`python build/check_css.py`
- 不变量总检：`python build/check_repo.py`（`--list` 列规则、`--facts` 看实测数字、`--json` 机器可读）
- 规则变异证明：`python -m unittest discover -s build/tests`
- 文本审计（重算本套结论）：`python build/agent_text_audit.py --write` → 重写 `docs/agent-text-audit.md`
- 重建 exe：`build.bat`（建站 → 镜像到 `pack/dist` → `go build -H=windowsgui`）

## 改动落点

- 文案 / 题库 / 八维数据：`content/`、`quiz/`；结构约束在 `data.*`、`score.*` 规则
- 样式：`build/assets/css/`（颜色只允许在 `build/assets/css/tokens.css` 定义）；约束在 `css.*`
- 页面与产物：只改 `build/` 与 `content/`，`dist/` 一律由 `python build/build.py` 重新生成
- 资源打包：`build/build.py` 用 `build/minify.py` 把 6 份 CSS 合成压缩为 `dist/assets/css/app.min.css`、压缩 4 个运行时 JS；`dist/assets` 不是 `build/assets` 的原样镜像（由 `dist.assets_mirror` 看守）；字体子集用 `build/subset_fonts.py`（原始字体在 `build/assets/preview/fonts-full/`）
- 数字不要抄进文档：`python build/check_repo.py --facts` 是唯一真值；`README.md` 的关键数字由 docs.readme_facts 看守
- 宣传片（本地工程、不入库）：`promo-video/AGENTS.md`

## 机器查不了、值得占上下文的部分

- 视觉意图与设计依据：`docs/design-system.md`
- 决策与风险：`docs/project.md`（带日期的历史台账按需查阅，不作当前真值）