# 插件上架 Edge 加载项商店：要准备的东西

规格：`docs/specs/onboarding.md` 第 5 节。2026-12-01 作者决定**先上架 Edge**（开发者账号免费）；同一个 zip 以后也能传到 Chrome 应用商店（要 5 美元）。
eia 这边的材料都在这个文件夹里；**注册账号、提交审核由作者本人做**。

## 作者要做的

1. 打包：`.venv\Scripts\python scripts\pack_extension.py`，得到 `build/ai-chat-sync-<版本>.zip`（自带图标，不改 `extension/`）和 `build/store-logo-300.png`（商店页的图标）。
2. 注册 [Microsoft 合作伙伴中心](https://partner.microsoft.com/dashboard/microsoftedge/overview) 的 Edge 开发者账号：用微软账号登录，填开发者名称和联系邮箱，免费。
3. 「Create new extension」→ 上传 zip。
4. **Availability（可见性）**：选 Public（所有人能搜到）；地区选全部。
5. **Properties（属性）**：
   - 类别：Productivity（工作效率）
   - Privacy policy（隐私政策）：选「需要」，网址填 `https://github.com/CaoLongyang/everything-in-ai/blob/main/docs/store/privacy.md`
   - 网站：`https://github.com/CaoLongyang/ai-chat-sync`；支持联系方式：GitHub 的 issues 页
   - Mature content：否
6. **Store listings（商店页）**：语言先加「中文（简体）」和「English」，每种语言填下面「商店介绍」那一节的文字；
   商店图标上传 `store-logo-300.png`；截图见下面。
7. **Submit（提交）**：「Notes for certification（给审核的说明）」把下面那一节原样贴进去。
8. 等审核（一般几个工作日）。被拒的话把理由贴给 AI 助手；实在过不了就继续用「开发者模式 → 加载解压缩的扩展」，README 里写着。
9. 上架以后把商店链接告诉 AI 助手，写进 README 和网页「开始使用」第 7 步。

截图（至少 1 张，1280×800 或 640×400，最多 6 张）：插件弹窗的「设置」页和「现在同步」之后的结果页各一张。
用一个**没有真实对话**的测试账号截，或者截完把标题打码。

## 给审核的说明（Notes for certification，原样贴）

> This extension saves the user's own ChatGPT, Claude and Gemini conversations to the user's computer. To test: sign in to any of chatgpt.com, claude.ai or gemini.google.com with your own account, open the extension popup, keep the default "Files" mode under Settings and click "Sync now". Updated conversations appear as Markdown files in Downloads/ai-chat-sync/. The optional "eia" mode sends them to an app on 127.0.0.1 only. No data is sent to the developer or any third party. No remote code is loaded. Source: https://github.com/CaoLongyang/ai-chat-sync

## 商店介绍

**名称**：AI 对话同步 / AI Chat Sync

**一句话（132 字以内）**

- 中文：每天把 ChatGPT、Claude、Gemini 上更新过的对话存成 Markdown 文件，内容不出你的电脑。
- English: Saves your updated ChatGPT, Claude and Gemini conversations as Markdown files every day. Nothing leaves your computer.

**详细说明（中文）**

> 你和 AI 聊过的东西散在三个网站上，导出很麻烦、格式也不一样。这个插件每天一次，在你已经登录的 ChatGPT、Claude、Gemini 网页里取回**更新过的**对话，存成 Markdown 文件放进「下载」文件夹；也可以发给你电脑上的 eia 知识库（只发到 127.0.0.1）。
>
> - 不需要账号、不收集任何数据、没有服务器。
> - 不保存、不外传你的登录信息：请求是在你自己的网页里发的，和网页刷新时取的数据一样。
> - 请求之间至少隔 2 秒、每天一次，尽量不给网站添负担。
> - 开源：https://github.com/CaoLongyang/ai-chat-sync
>
> 注意：这些网站没有公开这些接口，改版后可能暂时失效，失效时插件图标会显示「!」，不会写坏文件。

**Detailed description (English)**

> Your AI conversations are scattered across three sites, and exporting them is slow and inconsistent. Once a day, this extension fetches the conversations that changed in the ChatGPT, Claude and Gemini tabs you are already signed in to, and saves them as Markdown files in your Downloads folder — or sends them to the eia knowledge base on your own computer (127.0.0.1 only).
>
> - No account, no data collection, no server.
> - Your sign-in is never stored or sent anywhere: requests run inside your own tab, the same data the page loads itself.
> - At least 2 seconds between requests, once a day.
> - Open source: https://github.com/CaoLongyang/ai-chat-sync
>
> These sites do not publish these interfaces; a redesign may break syncing for a while. When that happens the icon shows "!" and no files are damaged.

**类别**：工作效率（Productivity）　**语言**：中文（简体）、English

## 单一用途（Chrome 商店要填；Edge 不用）

把用户自己在 ChatGPT、Claude、Gemini 上的对话保存到用户自己的电脑上。

Save the user's own ChatGPT, Claude and Gemini conversations to the user's own computer.

## 每个权限为什么要（审核问到时用；Chrome 商店要逐条填）

| 权限 | 理由（填进后台，英文） |
|---|---|
| `alarms` | Runs the daily sync once a day and retries hourly after a failure. |
| `storage` | Remembers the user's settings (where to save, the local eia port and token) and which conversations were already saved, so unchanged ones are not fetched again. |
| `scripting` | Runs the fetch inside the user's own signed-in ChatGPT / Claude / Gemini tab, so the user's sign-in never leaves the page. |
| `downloads` | Saves each conversation as a Markdown file in the user's Downloads folder (when "save as files" is chosen). |
| `downloads.ui` | Hides the download bar while saving many files at once during a sync, and restores it afterwards. |
| `https://chatgpt.com/*`、`https://claude.ai/*`、`https://gemini.google.com/*` | The three sites whose conversations the user asked to save. |
| `http://127.0.0.1/*` | Sends conversations to the eia app running on the user's own computer (when "send to eia" is chosen). Never any other address. |

**远程代码**：没有。所有代码都在包里，不从网上加载脚本。（Remote code: No.）

## 隐私问卷（Chrome 商店的 Data usage；Edge 只要隐私政策网址）

- 收集哪些用户数据：**都不收集**。插件读取的对话内容只写进用户自己的电脑（「下载」文件夹或 127.0.0.1 上的 eia），开发者收不到任何东西。
- 勾选三条承诺：不出售给第三方；不用于和单一用途无关的事；不用于判断信用、放贷。
