# src/eia/db/ 的说明

从根目录 `CLAUDE.md` 挪过来的；Claude Code 改这个目录下的文件时会自动读到。跨模块的规则还在根目录。

**db/**（`docs/specs/storage.md`，实现决定见 ADR 0007）
- 原则：Markdown 是内容的唯一来源；机器用的数据在 `.eia/eia.db`，随时可删掉用 `eia db rebuild` 重建。评价例外地同时导出到 `interests/feedback.jsonl`。
- 一律用 `with database(root) as conn:`；预览传 `readonly=True`（不写任何文件）。改表结构：`schema.py` 的 `SCHEMA_VERSION` + `MIGRATIONS`。
- `index.py`：`sync` 增量索引 Markdown（比较修改时间和大小）；`search` 全文搜索（3 字以上 FTS5 trigram，更短的 LIKE）。
- `legacy.py`：旧版本散文件的一次性导入（导入后移到 `.eia/old/`）。不要再新增 `.eia/` 下的散文件，加表。
