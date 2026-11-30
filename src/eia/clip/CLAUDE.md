# src/eia/clip/ 的说明

从根目录 `CLAUDE.md` 挪过来的；Claude Code 改这个目录下的文件时会自动读到。跨模块的规则还在根目录。

**clip/**（`docs/specs/web-clip.md`）
- `template.py`：`eia clip template` 按 vault 时区生成 Obsidian Web Clipper 的模板 JSON。插件没有随机数、不能转 UTC，
  所以 id 后缀用 Unix 秒数换字母，UTC 时间靠 `date_modify`（只返回日期）+ 两轮字面替换拼出来；只支持整小时时差。
- 测试用 `tests/clip/clipper_sim.py` 按插件源码的规则渲染模板，不运行真插件；改模板写法要先看规格第 3.1 节的插件行为。
