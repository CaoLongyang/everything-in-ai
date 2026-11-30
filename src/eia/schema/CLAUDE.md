# src/eia/schema/ 的说明

从根目录 `CLAUDE.md` 挪过来的；Claude Code 改这个目录下的文件时会自动读到。跨模块的规则还在根目录。

**schema/**
- `model.py`：pydantic 模型。`Entry` 基类 + `ChatEntry` / `HeadlineEntry` / `DigestEntry` / `ProfileEntry`；`model_for(type)` 按 `type` 字段选模型。未知字段只警告。
- `io.py`：唯一的文件 IO 入口。关键设计（ADR 0001）：修改已有文件**不重新序列化 YAML**，`update_frontmatter` 只替换被改字段所在的行、新字段追加到末尾，写后重新解析校验；`atomic_write` 保证写失败不损坏原文件；`create_new` 用于新建（目标存在则 `FileExistsError`）。
- `vault.py`：目录布局（`TYPE_DIRS`，chat 进 `chats/<platform>/`）、`config.yaml`（时区）、`init_vault`。
- `ids.py` / `naming.py`：id 和文件名。chat 的 id 由 平台 + conversation_id 哈希决定（12 位后缀），其他条目随机 6 位；文件名日期按配置时区。
- `validate.py`：`validate_vault` 只读，检查 frontmatter、重复 id、重复对话、`.gitignore`。
