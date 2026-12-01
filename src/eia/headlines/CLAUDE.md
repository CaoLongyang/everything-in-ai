# src/eia/headlines/ 的说明

从根目录 `CLAUDE.md` 挪过来的；Claude Code 改这个目录下的文件时会自动读到。跨模块的规则还在根目录。

**headlines/**（`docs/specs/headline-radar.md`，实现决定见 ADR 0004）
- 源的类型（`docs/specs/headline-radar.delta-sources.md`）：rss、google_news、hackernews、hotlist（NewsNow / B站），都在 `config.py` 解析成 `Feed`（实际请求的地址 + 计数用的媒体名），`feeds.py` 按 `kind` 选解析函数；`run.all_feeds` 再加上按兴趣自动生成的 Google News 搜索。推荐源目录在 `catalog.yaml`，加新源先实测。
- 不冒充浏览器、不破解签名（所以没有 Reddit、小红书等，见 ADR 0008）。
- 流程在 `run.py`：`feeds.py` 抓取解析（全仓库唯一 `import feedparser` 的地方）→ `store.py` 暂存到 `.eia/headlines/`（报道 + 向量缓存，向量按模型名作废）→ `cluster.py` 归组（`embed` 用 `llm.embed` + numpy，`lexical` 按词重合）→ `writer.py` 达到 `min_sources` 家的组写成 `headline` 条目。
- `rank.py`（headline-radar.delta-rank.md）：大事按 21 个方向归类、推荐分 = 方向权重 × 相似度；动作记在 vault 的 `interests/headline-events.jsonl`，权重每次从记录重放算出来（不存）。新动作加到 `ACTIONS` 和 `STEPS`。
- `reading.py`（profile.delta-reading.md，实现决定见 ADR 0012）：剪藏和「问了 AI」从文件现算（`derived_events`，排序、为你挑的、统计都用）；画像兴趣一章的「最近在看的」、长期方向、对不上的地方、每月「我在意的新闻」（`notes/`，只改标记之间）。只有长期方向那一句会发给 AI，标题不发。
- `brief.py`（headline-radar.delta-brief.md，实现决定见 ADR 0013）：`choose` 每天挑几条（`daily` 表，当天固定，挑过的除非有新进展不再挑），排序时由 `rank.rank` 调用；三句话写在大事文件的 `eia:brief` 标记之间，frontmatter `briefed` 记时间；发给 AI 的只有标题、摘要和画像兴趣一章最像的要点。`writer.py` 链接找不到时按标题跟 7 天内的同一件事（只在 `cluster: embed` 时），并进来的记在 `merges`，`split_last` 拆最后一次；一篇报道只属于一个文件。
- `dashboard.py`（docs/specs/dashboard.md，实现决定见 ADR 0014）：兴趣看板，`build` 用 `reading.gather` 的同一套信号加 `daily` / `feedback` / `interest_history` / `profile_gaps` 表现算，`render` 写文字图进 `notes/兴趣看板.md` 的 `eia:dashboard` 标记之间，`as_json` 给试用台画图；不用文本模型、不存数据。
- numpy、feedparser 只在函数里导入（可选依赖 `[news]`），`import eia.cli` 不能拉进它们，有测试守着。
- 测试用 `tests/headlines/conftest.py` 的虚构 RSS 和按关键词给向量的假模型；网络通过替换 `urllib.request.urlopen` 或传入 `fetcher` 隔离。
