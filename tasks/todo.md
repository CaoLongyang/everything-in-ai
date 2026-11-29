# V2 任务清单

**V2 于 2026-11-26 开始。** 范围见 `docs/ROADMAP.md` 的 V2 表。主线按 ①→⑤ 的顺序做（后一项用到前一项的结果），支线和主线之间没有依赖，可以穿插着做。

每一项的流程：写规格 → 作者批准 → 在 TEST-PLAN 登记编号 → 写测试 → 写代码 → `check.py` ALL PASSED → 真实数据试跑 / 手动验收 → 更新本表。

| # | 任务 | 依赖 | 验收标准 | 状态 |
|---|---|---|---|---|
| V2-1 | ① `chat-reader` 区分粘贴内容（标出文字来源） | — | F17-01 至 F17-06 | ✅ 2026-11-26（只标来源、不判断态度；兴趣草稿每条消息分量一样；规格 `docs/specs/chat-reader.delta-paste.md`） |
| V2-2 | ② `profile` 个人画像 | V2-1 | F18-01 至 F18-13；作者读画像后满意 | 🔄 2026-11-26：DeepSeek 跑了最近 3 个月三版（第 3 版按细分章节 + 脚注排版）；坏批次跳过；本机 qwen3:8b 对比在跑。2026-11-26 第二轮改进完成（访谈 eia profile ask 和「我的补充」、少说空话、「截至」和「过时」、想做的清单，F18-14 至 F18-19，规格 profile.delta-v2b.md）。2026-11-27：作者答完访谈，用全部 1,417 个对话跑了正式版（DeepSeek，约 3.78 元）；访谈个性化完成（访谈设置、追问、跳过两轮自动不问、七个方面，F18-21 至 F18-26，规格 profile.delta-interview.md）。2026-11-27 至 28：访谈深度（默认轻松为主加一两个深的、「还没想好」30 天后再问，F18-27 至 F18-29）；聊聊 `eia profile chat` 和试用台网页（一次一个问题、每答一题存成访谈文件、不尬聊，F18-30 至 F18-35，规格 profile.delta-chat.md、profile.delta-chat-tone.md）。还要做：作者读正式版画像、用聊聊或新访谈答一轮，满意后 V2-2 才算完成 |
| V2-3 | ③ 兴趣分层 + 气泡选择界面；`min_score` 校准 | V2-2 | — | ⬜ |
| V2-4 | ④ 闭环：评价和知识库内容反向调节兴趣过滤 | V2-3 | — | ⬜ |
| V2-5 | ⑤ 兴趣看板 dashboard | V2-3 | — | ⬜ |
| V2-6 | ⑥ `takeout-import`（schema 新增 `activity` 类型，单独 spec） | — | — | ⬜ |
| V2-7 | ⑦ `activity-import`（TikTok、B 站） | V2-6 的 `activity` 类型 | — | ⬜ |
| V2-8 | ⑧ `interest-bootstrap`（结果可以接到 V2-3） | V2-6 / V2-7 | — | ⬜ |
| V2-9 | ⑨ 导入便利：`eia import <文件夹>` 自动识别平台、监视导出目录 | V2-6 / V2-7 | — | ⬜ |
| V2-10 | ⑩ AI 自动打标签 / 摘要（默认关闭） | — | — | ⬜ |
| V2-11 | ⑪ 新闻雷达 AI 中文标题（默认关闭） | — | — | ⬜ |
| V2-12 | ⑫ `chat-sync` 浏览器插件每天同步 ChatGPT、Claude、Gemini（走网站接口） | docs/specs/chat-sync.md、chat-sync.delta-gemini.md | F19-01 至 F19-12 | ✅ 2026-11-27：ChatGPT、Claude 作者实测通过（新建 34、更新 4）；2026-11-29 作者说三家都测过、没有问题 |
| V2-13 | ⑬ `knowledge-index`（Khoj） | — | — | ⬜ |
| V2-14 | ⑭ `study-gaps` 学习弱点清单（2026-11-29 加入） | chat-reader.delta-paste.md | F20-01 至 F20-07；M-S1 | 🔄 2026-11-29 代码完成（`eia study gaps`），等真实数据试跑和 M-S1 |

试用台（`scripts/playground.*`，开发工具，不是产品功能）：

- 2026-11-26 前端重构为「今天 · 我 · 找 · 管理」：新人引导、全局搜索、画像总览（一章一行，点开看要点和原话）、编辑式极简风格（衬线标题、细线分区、一个橙色强调色），跟随系统深浅色。端口被占用时自动换一个。
- 设计图里还没做的（做之前先写规格）：「这周你在聊什么」（现在用「最近的对话」代替）、想做的清单、后台任务进度条。放到 V2 后面：网页上直接勾「不像我」、和上一版画像比较。

待查：

- ✅ 2026-11-26 Gemini 对话的标题是一整段代码：插件没有标题时用第一句话当标题。导入时改为只留第一行、截到 80 字（`docs/specs/chat-import.delta-title.md`，F8-09）；已有的 5 个文件等那些对话有新消息、重新导入时才会变短。
- 写 `profile` 规格时：作者的对话大多是课程、作业、编程，情感、价值观类材料少，证据不足时写「未解问题」不下结论；见证稿、生活记录、自己的笔记这类少量个人材料分量要更重（2026-11-26 讨论）。

# V0 任务清单

**V0 已于 2026-11-20 完成。** Claude 导入挪到 V1。

状态：✅ 完成　🔄 进行中　⏳ 等待　⬜ 未开始

| # | 任务 | 验收标准 | 状态 |
|---|---|---|---|
| T1 | 检查脚本 `scripts/check.py`、`check.ps1`，验收报告生成器 | 运行后生成 `reports/acceptance.md`，按编号列出结果 | ✅ |
| T2 | 数据模型、frontmatter 读写、id 和文件名规则 | F7-01 至 F7-04 | ✅ |
| T3 | `eia init` | F1-01 至 F1-03 | ✅ |
| T4 | `eia validate` | F2-01 至 F2-11 | ✅ |
| T5 | `eia new` | F3-01 至 F3-05 | ✅ |
| T6 | 写 `docs/specs/chat-import.md` | 作者 批准 | ✅ ChatGPT 部分 2026-11-18 批准 |
| T7 | 导入 Claude 对话 | — | ➡️ 挪到 V1 |
| T8 | 导入 ChatGPT 对话 | F4-01 至 F4-10 | ✅ |
| T9 | 重复导入，保留手动标签 | F6-01 至 F6-06 | ✅ |
| T10 | Windows 实机跑 `check.py`；手动验收 | `ALL PASSED`；M-01 至 M-04 | ✅ 2026-11-18 |
| T11 | 文档与实现对齐；补错误分支测试 | 文档无矛盾；覆盖率 ≥ 95% | ✅ 2026-11-20（覆盖率 98%） |

# V1 任务清单

**V1 已于 2026-11-25 完成。**

| # | 任务 | 验收标准 | 状态 |
|---|---|---|---|
| V1-1 | 导入 Claude 对话（含 `--include-thinking`） | F5-01 至 F5-09；真实导出试导 | ✅ 2026-11-20 |
| V1-2 | 导入 Gemini 对话 | F8-01 至 F8-08 | ✅ 2026-11-25（新版插件导出带真实时间；真实导出试导：439 个对话 0 跳过、validate 0 错误、读回逐条一致、重复导入全部未变） |
| V1-3 | GitHub 仓库：LICENSE、三系统 CI | CI 绿灯 | ✅ 2026-11-20（8 项全部通过；修了一个非中文 Windows 控制台崩溃的 bug） |
| V1-4 | `llm-adapter` | F9-01 至 F9-07 | ✅ 2026-11-21（方案 A：两家官方 SDK；实现决定见 ADR 0003；2026-11-21 DeepSeek 实测通过） |
| V1-5 | `chat-reader`：`eia chats dump` / `stats` | F10-01 至 F10-07 | ✅ 2026-11-21（笔记算「我」的话；粘贴内容的区分挪到 V2） |
| V1-6 | `headline-radar`：`eia headlines run` / `check` | F11-01 至 F11-08 | ✅ 2026-11-21（默认 embed + 本地 bge-m3，相似度 0.68 用真实数据校准；实现决定见 ADR 0004） |
| V1-7 | 定时运行：`eia run` / `eia schedule` | F12-01 至 F12-06 | ✅ 2026-11-21（先只做 Windows；作者电脑上已真实登记，每天 8:00；实现决定见 ADR 0005） |
| V1-8 | 兴趣草稿 + 按兴趣过滤 + 评价（取代 feed-digest / config-sync） | F13-01 至 F13-09 | ✅ 代码完成 2026-11-21；`min_score` 校准挪到 V2（2026-11-24 作者决定：草稿多为作业和琐事，等 `profile` 和兴趣分层产出更好的兴趣再校准；数据见 ADR 0006 第 9 条） |
| V1-9 | SQLite 数据库 + 全文搜索（`eia db` / `eia search`） | F14-01 至 F14-08 | ✅ 2026-11-21（作者两个 vault 已迁移；实现决定见 ADR 0007） |
| V1-10 | 新闻源扩展：Google News 搜索（含按兴趣自动搜）、Hacker News、中文热榜、推荐源目录 | F15-01 至 F15-09 | ✅ 2026-11-21（Reddit 挪到 Backlog；实现决定见 ADR 0008） |
| V1-11 | `web-clip`：Obsidian Web Clipper 模板，剪藏落进 `inbox/clips/` 并通过 validate | F16-01 至 F16-05；M-W1 | ✅ 2026-11-25（方案 A，默认 `clip` 标签；M-W1 实测 3 篇：B 站视频、英文 Reddit 帖子、英文维基百科，时间一致、validate 0 错误；「没有作者的页面」没测到，维基百科也带了作者） |
| V1-12 | 面向其他用户的安装和使用文档（ROADMAP「可分发」后半） | README 覆盖三系统安装、V1 全部命令、数据外发说明 | ✅ 2026-11-25（macOS / Linux 定时用 cron 手动配置，`eia schedule` 仍只支持 Windows） |

## V2 验证记录

- 2026-11-29 Windows：`check.py` ALL PASSED（543 个测试，168 条验收通过，6 条未实现都是插件的 `node --test` 项，覆盖率 96%）。

- 2026-11-26 Windows：`check.py` ALL PASSED（472 个测试，123 条验收通过，覆盖率 98%，`chat/source.py` 100%）。test-vault 只读试跑 `eia chats stats` / `dump --own-only`：约 7 秒；运行前后文件哈希不变。按来源字数：ChatGPT 来自 AI 1.2 万、报错 1.5 万；Gemini 来自 AI 60.9 万（占「我」的字数 30%）、报错 3.6 万；Claude 附件占位 409 字，与规格第 8 节的统计一致。

## 已确认

- 2026-11-20：GitHub 仓库 https://github.com/CaoLongyang/everything-in-ai ，公开，MIT（版权人 CaoLongyang）。AI 助手可直接提交和推送，每次推送前告诉作者。

## 验证记录

- 2026-11-25 Windows：`check.py` ALL PASSED（446 个测试，117 条验收通过，覆盖率 98%）。Gemini 真实导出导入 test-vault：439 个对话 0 跳过，读回与导出逐条一致，重复导入全部「未变」。
- 2026-11-25 手动验收 M-W1（作者）：剪 3 篇均落在 `inbox/clips/`，`created` 与实际时间一致。作者在 Obsidian 里把 `type` 改成 `clip-test` 导致 3 个错误，改回 `clip` 后 0 错误（`type` 只能是固定的 6 种，想做标记用 `tags`）。

- 2026-11-21 Windows：`check.py` ALL PASSED（244 个测试，57 条验收通过，覆盖率 98%，`eia/llm/` 全部 100%）。全部是模拟返回，没有真的调用 AI。
- 2026-11-21 真实调用（DeepSeek，`openai_compatible`，`deepseek-v4-flash`）：`eia llm test` 成功（约 3 秒）；`pytest -m live` 文本与 JSON 输出通过，向量未配置跳过。Claude 后端和向量尚未实测。
- 2026-11-21 Windows：`check.py` ALL PASSED（261 个测试，64 条验收通过，覆盖率 98%）。真实 vault 只读试跑 `eia chats stats` / `dump`：974 个对话，0 个跳过，「我」的消息 4,895 条 + 1 段笔记；运行前后所有文件哈希不变。
- 2026-11-21 新闻雷达真实运行（测试 vault，13 个推荐源，本地 Ollama bge-m3）：13/13 源可用，窗口内 276 篇 → 10 条大事，人工看过每组都是同一件事；`eia validate` 0 错误；第二次运行全部「未变」，4.7 秒。

- 2026-11-18 Windows 实机：`check.py` ALL PASSED（39 条验收通过）；真实导出导入近千个对话，跳过 1 个空对话；重复导入全部「未变」。
- 2026-11-18 手动验收（ChatGPT，作者）：M-01 Obsidian 正常显示 ✅；M-02 全局搜索可用 ✅；M-03 标签重新导入后仍在 ✅；M-04 数量与平台大致一致 ✅。
- 2026-11-18 手动验收发现 bug：Obsidian 清空标签后写成 `tags:`（空值），被误报为错误。已加测试 F2-12 并修复；Windows 重跑 ALL PASSED（120 个测试，40 条验收通过，覆盖率 95%），test-vault 全部文件 0 错误。

- 2026-11-18 用真实 ChatGPT 导出做只读解析（不写文件、不输出内容）：近千个对话、约一万条消息全部解析成功；1 个对话没有可导入的消息，会被跳过；图片占位和语音都正确识别；没有需要转义的行。

- 2026-11-16 Windows（Python 3.13.1）实机运行 `check.py`：ruff、mypy 零错误，92 个测试全部通过，覆盖率 97%。
