# src/eia/llm/ 的说明

从根目录 `CLAUDE.md` 挪过来的；Claude Code 改这个目录下的文件时会自动读到。跨模块的规则还在根目录。

**llm/**（规格 `docs/specs/llm-adapter.md` + `docs/specs/llm-adapter.delta-v1.md`，实现决定见 ADR 0003）
- 其他模块只写 `from eia import llm`，用 `llm.complete` / `complete_json` / `embed` 或 `llm.get_client(vault)`。
- `config.py`：解析 `config.yaml` 的 `llm` 段，key 从环境变量或 vault 的 `.env` 读。`client.py`：重试、JSON 校验、只记长度的日志。
- `_anthropic.py` / `_openai.py` 是仅有的两个能 `import anthropic` / `import openai` 的文件（F9-06 测试强制），只负责发一次请求并翻译错误。
- 测试全部模拟；`pytest -m live` 才会真的调用（默认不跑，需设置 `EIA_LIVE_VAULT`）。
