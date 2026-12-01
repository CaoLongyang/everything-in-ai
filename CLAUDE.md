# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

先读 `AGENTS.md`（必读文件清单和硬性规则），本文件只补充命令和架构。

## 项目是什么

`eia`（everything-in-ai）：把 AI 对话导入成纯 Markdown 的个人知识库（vault），用 Obsidian 浏览。
进度见 `tasks/todo.md`，范围见 `docs/ROADMAP.md`。
所有文档、命令输出、报错信息都是中文，新代码保持一致。

## 命令

必须用项目自带的 `.venv`（系统 Python 缺 click / PyYAML，测试收集阶段就会失败）：

```powershell
.venv\Scripts\Activate.ps1
pip install -e ".[dev]"           # 首次
python scripts\check.py           # 全套检查，最后一行必须是 ALL PASSED（交付前必跑并贴输出）
```

## 测试编号机制（容易踩坑）

`acceptance_report.py` 解析 `docs/TEST-PLAN.md` 里形如 `| F4-02 | ... |` 的表格行，再用正则 `test_F(\d+)_(\d+)_`
匹配 junit 里的测试名。后果：

- 测试名里出现 `docs/TEST-PLAN.md` 没登记的编号 → 检查失败（"没有登记的测试编号"）。新功能先在 docs/TEST-PLAN.md 加行。
- 任一已登记编号的测试失败或被 skip → 检查失败。
- 测试数据用合成样例（如 `tests/chat/conftest.py` 构造的 ChatGPT zip），绝不使用 `exports/` 里的真实对话。

## 架构

核心是 `src/eia/schema/`（数据契约）、`src/eia/chat/`（导入）、`src/eia/llm/`（AI 服务接入）和 `src/eia/headlines/`（新闻雷达），由 `src/eia/cli.py`（click）串起来；`src/eia/app/` 是 `eia app` 打开的本机网页（原来的试用台）。
**每个模块的说明在它自己目录的 `CLAUDE.md`**（`src/eia/<模块>/CLAUDE.md`、`extension/CLAUDE.md`），改那个目录的文件时会读到。

跨模块都要守的：
- 文件 IO 只走 `schema/io.py`：修改已有文件**不重新序列化 YAML**（ADR 0001）；新建用 `create_new`，写用 `atomic_write`。
- 改 `config.yaml` 的某一段统一用 `schema/configedit.py`（保留注释、先备份）。
- 调 AI 只写 `from eia import llm`；只有 `llm/_anthropic.py` / `llm/_openai.py` 能 `import anthropic` / `import openai`（F9-06 测试强制）。
- numpy、feedparser 只在函数里导入（可选依赖 `[news]`），`import eia.cli` 不能拉进它们，有测试守着。
- Markdown 是内容的唯一来源；机器用的数据在 `.eia/eia.db`（`with database(root) as conn:`），不要再新增 `.eia/` 下的散文件，加表。
- 会把内容发给 AI 的命令都要 `--yes` 才发。
- **界面上显示的中文要包进 `tr()`**（`from eia.i18n import tr`；网页里也是 `tr()`），英文写进 `src/eia/i18n/en.json`，缺了 `tests/test_i18n.py` 会失败（`scripts/i18n_keys.py --stub` 列出缺的）。模块顶层的常量用 `mark()` 登记、显示时再 `tr()`；拿来比对、存进文件的数据不翻（docs/specs/i18n.md、ADR 0016）。
- **`extension/` 是浏览器插件的源头**，改完要同步到 `CaoLongyang/ai-chat-sync`；改 `chat/` 的导入规则时，`extension/lib/convert.js` 也要跟着改。

## 改规格的方式

已批准的 spec 不直接改，在旁边写 `docs/specs/<name>.delta-<主题>.md`；实现中做出的偏离 spec 的决定记到 `docs/adr/`。
版本内不扩范围，新想法进 `docs/ROADMAP.md` 的 Backlog。
