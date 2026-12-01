# src/eia/app/ 的说明

改这个目录下的文件时 Claude Code 会自动读到。跨模块的规则还在根目录。

**app/**（`docs/specs/onboarding.md`，实现决定见 ADR 0015）：`eia app` 打开的本机网页，2026-12-01 由试用台转正。
- `server.py`：只听 127.0.0.1，每个请求要令牌（`X-Playground-Token`）并检查 Host。`action_<名字>` 函数自动成为网页能调的操作，多数是用 `run_cli` 在本进程里跑一条 eia 命令；拖进来的导出包走 `/upload`（存临时文件夹，导完删）。
- `page.html`：整个网页（随包安装，见 pyproject 的 package-data）。第一次打开（没有知识库或还没导入对话）走「开始使用」七步。
- `setup.py`：「开始使用」每一步的逻辑（建知识库、时区、AI 服务和 `.env`、本机 Ollama、新闻地区和源、认导出包）。改配置只用 `schema/configedit.py`；key 不回传、不打印。
- `shortcut.py`：桌面上的 eia（`eia app --install-shortcut`，安装脚本会调）。
- 网上的演示 `docs/demo/index.html` 由 `scripts/build_demo.py` 用这个网页加虚构数据生成：**改了 `page.html` 要重新跑一遍**（`tests/test_build_demo.py` 会检查能生成）。演示模式下 `api()` 走 `window.EIA_DEMO`。
- 测试在 `tests/app/`：`test_server.py` 走 HTTP，`test_actions.py` 把每个操作跑一遍（会改系统的换成假的），`test_setup.py` 是 F26。新加操作时 `test_actions.py` 会自动跑到它，要参数的在 `EXTRA` 里加一组。
