# extension/ 的说明

从根目录 `CLAUDE.md` 挪过来的；Claude Code 改这个目录下的文件时会自动读到。跨模块的规则还在根目录。

**extension/**（浏览器插件）
- 插件（纯 JavaScript、不用构建）每天在已登录的 ChatGPT / Claude / Gemini 网页里请求网站自己的接口，把**原始对话 JSON** 发给本机的 `eia sync serve`（只听 127.0.0.1，要 `X-Eia-Token` 口令，口令在 `meta` 表）。
- 插件的测试在 `extension/` 里 `node --test`，不在 `check.py` 里（F19-08、F19-09、F19-12 至 F19-15 在验收报告里显示「未实现」是正常的）。
- 插件也能不装 eia 单独用（`lib/convert.js` + `lib/local.js` 模拟 eia 的三个接口，存成文件，见 chat-sync.delta-standalone.md），单独开源在 `CaoLongyang/ai-chat-sync`；**本仓库的 `extension/` 是源头**，改完要同步过去。改 `chat/` 的导入规则时，`lib/convert.js` 也要跟着改。
