# src/eia/interests/ 的说明

从根目录 `CLAUDE.md` 挪过来的；Claude Code 改这个目录下的文件时会自动读到。跨模块的规则还在根目录。

**interests/**（`docs/specs/interest-digest.md`，实现决定见 ADR 0006；部分代码改写自 Horizon，见 `THIRD_PARTY_NOTICES.md`）
- `draft.py`：`interests draft` 两步。第 1 步按对话在本机归组（向量模型必须在本机），第 2 步要 `--yes` 才把摘录发给文本模型起名；`accept` 把草稿里勾上的写进 `config.yaml`。
- `digest.py`：`digest run` 本机打分（复用雷达的报道向量），按兴趣限量（`select.py`），写当天的 `inbox/digest/` 条目；评价（`feedback.py`）和 `exclude` 影响打分；`learn.py` 根据评价提出修改建议（也要 `--yes`）。
- 定时任务 `headlines` 跑完雷达后，有兴趣清单就接着跑 `digest`。
- 改 `config.yaml` 的某一段统一用 `schema/configedit.py`（保留注释、先备份）。
