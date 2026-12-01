# AI 对话同步（AI Chat Sync）隐私说明 / Privacy Policy

最后更新：2026-12-01

## 中文

AI 对话同步是一个开源浏览器插件（https://github.com/CaoLongyang/ai-chat-sync ），作用是把你自己在 ChatGPT、Claude、Gemini 上的对话保存到你自己的电脑上。

- **开发者收不到任何数据。** 插件没有服务器，不做统计，不上报错误，不含广告和第三方代码。
- **对话内容只写到你的电脑上**：存成 Markdown 文件放进「下载」文件夹，或者发给你电脑上运行的 eia（地址只能是 `127.0.0.1`）。
- **不保存、不外传登录信息。** 插件在你已经登录的网页里请求网站自己的接口，用的是网页本来就有的登录状态。ChatGPT 要先在那个网页里取一次会话令牌，只在那个网页里用来请求 ChatGPT，不保存、不发到别处；插件不读取 cookie。
- **插件在本机保存的东西**（浏览器的扩展存储里）：你的设置（存到哪里、eia 的端口和口令）、哪些对话已经存过（对话的编号、更新时间、存成的文件名，文件名里有对话标题）、每个网站上次同步的时间和结果，用来避免重复下载。卸载插件就全部删除。
- 插件只访问 `chatgpt.com`、`claude.ai`、`gemini.google.com` 和 `127.0.0.1`。

有问题请在 GitHub 上提 issue。

## English

AI Chat Sync is an open-source browser extension (https://github.com/CaoLongyang/ai-chat-sync ) that saves your own ChatGPT, Claude and Gemini conversations to your own computer.

- **The developer receives no data.** There is no server, no analytics, no error reporting, no ads, no third-party code.
- **Conversation content is written only to your computer**: as Markdown files in your Downloads folder, or sent to the eia app on your own computer (address must be `127.0.0.1`).
- **Your sign-in is never stored or sent.** The extension runs requests inside the tab you are already signed in to, using the page's own session. For ChatGPT it first fetches the session token inside that tab and uses it only there, to call ChatGPT; it is never stored or sent elsewhere. The extension does not read cookies.
- **What the extension keeps locally** (in the browser's extension storage): your settings (where to save, the eia port and token), which conversations were already saved (IDs, update times and saved file names, which contain the conversation titles), and when each site was last synced, to avoid downloading them again. Removing the extension deletes all of it.
- The extension only accesses `chatgpt.com`, `claude.ai`, `gemini.google.com` and `127.0.0.1`.

Questions: please open an issue on GitHub.
