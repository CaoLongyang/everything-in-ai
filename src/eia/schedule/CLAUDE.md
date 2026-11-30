# src/eia/schedule/ 的说明

从根目录 `CLAUDE.md` 挪过来的；Claude Code 改这个目录下的文件时会自动读到。跨模块的规则还在根目录。

**schedule/**（`docs/specs/scheduler.md`，实现决定见 ADR 0005）
- `runs.py`：`eia run <job>`，加锁（`.eia/locks/`）、写运行记录（`.eia/runs/<job>.jsonl`，最近 200 条）。新任务加到 `JOBS`。
- `windows.py`：用 XML 调 `schtasks` 登记到 `\eia\`，`pythonw -m eia run ...` 不弹窗。测试里 `schtasks` 用假的 runner，绝不真的登记。
