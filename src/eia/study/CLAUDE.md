# src/eia/study/ 的说明

从根目录 `CLAUDE.md` 挪过来的；Claude Code 改这个目录下的文件时会自动读到。跨模块的规则还在根目录。

**study/**（`docs/specs/study-gaps.md`）
- 学习弱点清单：`moments.py` 本机按规则在 `own` 段里找「没看懂 / 为什么」，带前后 AI 回答各 500 字 → `extract.py` 让 AI 给概念名、课程、卡在哪，原话由程序核对，按对话缓存到 `study_moments` 表（改提示词要加 `prompts.PROMPT_VERSION`）→ `merge.py` 每门课一次请求合并叫法 → `rank.py` 由程序判断「反复卡住」（隔 3 天以上在别的对话又卡）/「懂了」（没再继续问）→ `document.py` 写 `profile/学习弱点 <日期>.md`。
- 文件用 `note` 类型、`source: eia-study`，不能用 `profile` 类型（`latest_profile` 会把它当成画像）。
