# src/eia/profile/ 的说明

从根目录 `CLAUDE.md` 挪过来的；Claude Code 改这个目录下的文件时会自动读到。跨模块的规则还在根目录。

**profile/**（`docs/specs/profile.md`，实现决定见 ADR 0009）
- 四步：`material.py` 本机整理（只要 `own` / `ai` 段和笔记，`ai` 截到 500 字）→ `extract.py` 分批提取观察、**逐句核对原话**、按对话缓存到 `profile_observations` 表 → `synth.py` 分 5 次请求按 `CHAPTERS` 的结构汇总（第一部分「记忆」三次、第二部分「人格」一次、「给 AI 的说明」一次，见 profile.delta-split.md、profile.delta-persona-groups.md），证据编号由程序核对、对话数天数日期由程序算 → `document.py` 新建 `profile/<日期> 画像.md`，读上一版勾了「不像我」的条目（新旧格式都认）。
- 改第 2 步的提示词（`prompts.py` 的 `EXTRACT_SYSTEM`）且会改变观察结果时，要把 `PROMPT_VERSION` 加一，旧缓存才会作废；只改汇总的提示词不用。
- `chat.py`：聊聊（`eia profile chat` 和试用台共用 `ChatSession`），一次一个问题，每答一题整份重写 `访谈 <日期> 聊天.md`，格式和访谈文件一样，它的回应写成「（它：……）」放在问题下面（profile.delta-chat.md）。
- `supplement.py`：`eia profile ask` 出访谈问题（发结论、访谈设置、以前的问答）、建空的「我的补充」；`interview.py`：访谈设置（想聊 / 不想聊）、七个方面、追问、跳过两轮自动不问、深度（默认轻松为主加一两个深的，程序按数量把关、从浅到深排）、「还没想好」30 天后再问、AI 出的题由程序再过滤（profile.delta-interview.md、profile.delta-interview-depth.md、profile.delta-interview-mix.md）；`material.collect_self` 把访谈回答和「我的补充」当作第 2 步的材料。
- 测试用 `tests/profile/conftest.py` 的假模型：第 2 步故意编原话、引用不存在的对话，第 3 步故意引用不存在的观察编号。
