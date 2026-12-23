const TOKEN = "demo";
const DEFAULT_VAULT = window.EIA_DEMO.vault;
const $ = (s) => document.querySelector(s);

// ---------- 界面语言（docs/specs/i18n.md）：中文原文当钥匙，英文由 eia app 塞进 EN ----------
const EN = window.EIA_EN || {"\n{low:.2f}–{top}：{count} 篇": "\n{low:.2f}–{top}: {count} stories", "\n看从哪一段开始大多是相关的，用 eia digest calibrate --set 那一段的下限 写进配置": "\nSee from which band most stories are relevant, then write that band's lower bound into the config with eia digest calibrate --set", "  api_key_env  （不需要 key）": "  api_key_env  (no key needed)", "  {started}  {mark}  {seconds} 秒  {summary}{detail}": "  {started}  {mark}  {seconds} s  {summary}{detail}", "  ⚠ vault 已经不存在，可以用 eia schedule remove 删掉": "  ⚠ the vault no longer exists; remove it with eia schedule remove", "  按来源：": "  By source: ", "  第 2 步：第 {n}/{total} 批": "  Step 2: batch {n}/{total}", "  还没有运行记录": "  no runs yet", " 以上": " and up", " 等": " and more", "AI": "AI", "AI 服务": "AI service", "AI 服务已配置": "AI service configured", "AI 服务已配置，但 key 还没设置": "AI service configured, but the key isn't set yet", "AI 服务：": "AI service: ", "AI 没写成：{exc}": "The AI couldn't write it: {exc}", "AI 没有给出任何建议，兴趣清单没有改动": "The AI made no suggestions; the interest list wasn't changed", "AI 读了你的": "What the AI understood after reading your", "AI 读了你的对话之后，对你的理解": "What the AI understood after reading your conversations", "AI、新闻源、配置文件": "AI, news sources, config file", "Anthropic 的模型": "Anthropic's models", "B站返回错误：{v}": "Bilibili returned an error: {v}", "Claude 不提供向量模型": "Claude doesn't provide embedding models", "Claude 可以留空": "Can be empty for Claude", "Claude 拒绝了请求（HTTP {status}）：{v}": "Claude rejected the request (HTTP {status}): {v}", "Claude 服务端错误（HTTP {status}）": "Claude server error (HTTP {status})", "Claude 限流（HTTP 429）": "Claude rate limit (HTTP 429)", "Content-Length 不对": "Bad Content-Length", "Gemini 网页：有一轮没有时间（网站的格式可能变了）": "Gemini web: a turn has no time (the site's format may have changed)", "Gemini 网页：每个对话应为一个对象": "Gemini web: each conversation should be an object", "Gemini 网页：缺少 turns（网站的格式可能变了）": "Gemini web: missing turns (the site's format may have changed)", "Gemini（浏览器插件导出）": "Gemini (exported by the browser extension)", "Google News 返回的不是 RSS": "Google News didn't return RSS", "Hacker News 返回的格式不认识（没有 hits）": "Hacker News returned an unknown format (no hits)", "Host 不对": "Wrong Host", "NewsNow 返回的格式不认识（没有 items）": "NewsNow returned an unknown format (no items)", "Obsidian 内部链接": "Obsidian internal link", "Ollama 在运行": "Ollama is running", "Ollama 在运行，但没有向量模型。": "Ollama is running without an embedding model.", "Ollama 没有开着（或没装）。打开 Ollama 后点“重新读取”。": "Ollama isn't running (or isn't installed). Open Ollama, then click \"Reload\".", "[向量]  未配置": "[embed]  not configured", "brief 标记缺失、重复或顺序不对": "brief markers are missing, duplicated or out of order", "chat 条目需要指定平台": "A chat entry needs a platform", "chats 文件夹": "chats folder", "config.yaml 里的 digest 应该是一组键值": "digest in config.yaml should be a set of key-value pairs", "config.yaml 里的 interests 应该是一个列表": "interests in config.yaml should be a list", "digest.min_score 应该在 0 到 1 之间": "digest.min_score should be between 0 and 1", "digest.per_interest 和 digest.max_items 至少是 1": "digest.per_interest and digest.max_items must be at least 1", "digest.{name} 应该是数字": "digest.{name} should be a number", "eia 已打开：{url}   （关掉这个窗口或按 Ctrl+C 就停止）": "eia is open: {url}   (close this window or press Ctrl+C to stop)", "eia 的所有东西都放在一个文件夹里（叫「知识库」，也就是 Obsidian 说的 vault）。填它的路径，点「打开」。": "Everything eia has lives in one folder (the \"vault\", as Obsidian calls it). Enter its path and click \"Open\".", "frontmatter 不是合法的 YAML：{exc}": "frontmatter is not valid YAML: {exc}", "frontmatter 必须是 键: 值 的形式": "frontmatter must be key: value pairs", "headline 标记缺失、重复或顺序不对": "headline markers are missing, duplicated or out of order", "headlines.brief 应该是 true 或 false": "headlines.brief should be true or false", "headlines.cluster「{cluster}」无法识别（可选：embed / lexical）": "headlines.cluster \"{cluster}\" is not recognized (choices: embed / lexical)", "headlines.daily 应该是 0 到 {MAX_DAILY} 的整数": "headlines.daily should be an integer from 0 to {MAX_DAILY}", "headlines.feeds 应该是一个列表": "headlines.feeds should be a list", "headlines.feeds 是空的：至少列出一个新闻源": "headlines.feeds is empty: list at least one news source", "headlines.interest_search 应该写成 enabled: true 这样的键值": "headlines.interest_search should be key-value pairs like enabled: true", "headlines.min_sources 应该是不小于 1 的整数": "headlines.min_sources should be an integer of at least 1", "headlines.newsnow 应该是 http(s) 地址": "headlines.newsnow should be an http(s) address", "headlines.similarity 应该在 0 到 1 之间": "headlines.similarity should be between 0 and 1", "headlines.window_hours 应该大于 0": "headlines.window_hours should be greater than 0", "headlines.{name} 应该是数字": "headlines.{name} should be a number", "inbox/headlines 文件夹": "inbox/headlines folder", "interests {where}缺少 name": "interests {where} has no name", "interests 第 {index} 项缺少 name": "interests item {index} has no name", "interests 第 {index} 项（{name}）的 topics 应该是一个列表": "topics of interests item {index} ({name}) should be a list", "items 应该是列表": "items should be a list", "key 不能为空，也不能有换行": "The key can't be empty or contain line breaks", "key 只显示有没有设置，永远不会显示内容。“连通测试”会发一个极短的请求。": "Keys only show whether they're set, never their content. \"Connection test\" sends a tiny request.", "key 放在哪个变量": "Which variable holds the key", "llm.embed.provider 不能是 anthropic：Claude 不提供向量模型。可以用 openai_compatible，例如本地 Ollama": "llm.embed.provider can't be anthropic: Claude doesn't provide embedding models. Use openai_compatible, e.g. local Ollama", "llm.{name} 应该是不小于 0 的数字": "llm.{name} should be a number of at least 0", "llm.{name} 应该是整数": "llm.{name} should be an integer", "openai_compatible（DeepSeek、OpenAI、通义、Kimi、Ollama……）": "openai_compatible (DeepSeek, OpenAI, Qwen, Kimi, Ollama…)", "platform 应该是字符串": "platform should be a string", "{0}（{1}）": "{0} ({1})", "{0}：上传中 {1}%": "{0}: uploading {1}%", "{0}：正在导入……": "{0}: importing…", "{0}：正在整理……": "{0}: sorting…", "{CONFIG_NAME} 无法读取：{exc}": "Can't read {CONFIG_NAME}: {exc}", "{CONFIG_NAME} 里没有 headlines 配置。不会访问任何新闻源（模板见 eia init 生成的注释）": "No headlines config in {CONFIG_NAME}. No news source will be contacted (see the comments generated by eia init for a template)", "{CONFIG_NAME} 里没有 llm 配置。不会使用任何 AI 服务": "No llm config in {CONFIG_NAME}. No AI service will be used", "{CONFIG_NAME} 里的 headlines 应该是一组键值": "headlines in {CONFIG_NAME} should be a set of key-value pairs", "{CONFIG_NAME} 里的 llm 应该是一组键值": "llm in {CONFIG_NAME} should be a set of key-value pairs", "{CONFIG_NAME} 里的 llm.embed 应该是一组键值": "llm.embed in {CONFIG_NAME} should be a set of key-value pairs", "{CONFIG_NAME} 里的 timezone「{name}」无法识别。请使用 Asia/Singapore 这样的名称；Windows 上还需要 pip install tzdata": "timezone \"{name}\" in {CONFIG_NAME} is not recognized. Use a name like Asia/Singapore; on Windows you also need pip install tzdata", "{ENV_FILE} 无法读取：{__name__}": "Can't read {ENV_FILE}: {__name__}", "{_name} 没有返回任何内容": "{_name} returned nothing", "{_name} 返回了 {n} 个向量，应为 {n2} 个": "{_name} returned {n} vectors, expected {n2}", "{at}：每条消息应为一个对象": "{at}: each message should be an object", "{concepts} 个概念，其中反复卡住的 {repeated} 个": "{concepts} concepts, {repeated} of them you got stuck on repeatedly", "{exc}。没有写入任何文件": "{exc}. No files were written", "{exc}。没有发出任何请求": "{exc}. No request was sent", "{exc}。没有访问任何新闻源": "{exc}. No news source was contacted", "{exc}（已尝试 {attempts} 次）": "{exc} (tried {attempts} times)", "{exc}（网站的格式可能变了）": "{exc} (the site's format may have changed)", "{exc}，文件未改动": "{exc}; the file was not changed", "{filename} 不是合法的 JSON：{exc}": "{filename} is not valid JSON: {exc}", "{filename}：应为对话列表": "{filename}: should be a list of conversations", "{folder} 里今天的清单太多了": "Too many lists today in {folder}", "{folder} 里今天的画像太多了": "Too many profiles today in {folder}", "{folder} 里今天的聊天太多了": "Too many chats today in {folder}", "{folder} 里今天的访谈太多了": "Too many interviews today in {folder}", "{job}  {vault}  下次 {next_run}  上次 {last_run}{warn}": "{job}  {vault}  next {next_run}  last {last_run}{warn}", "{job}：查不到定时任务（{exc}）": "{job}: scheduled task not found ({exc})", "{label} 中的 {name} 不是合法的 JSON：{exc}": "{name} in {label} is not valid JSON: {exc}", "{month} 还没有你在意的新闻，没有建文件": "No news you cared about in {month} yet, so no file was created", "{name} 不用 key": "{name} doesn't need a key", "{name} 中的 {CONVERSATIONS} 不是合法的 JSON：{exc}": "{CONVERSATIONS} in {name} is not valid JSON: {exc}", "{name} 中的 {CONVERSATIONS}：应为对话列表": "{CONVERSATIONS} in {name}: should be a list of conversations", "{name} 中的 {name2} 不是认识的 Gemini 对话。{_HINT}": "{name2} in {name} is not a Gemini conversation eia recognizes. {_HINT}", "{name} 像是 ChatGPT 或 Claude 的导出，请用 eia import chatgpt / claude": "{name} looks like a ChatGPT or Claude export, use eia import chatgpt / claude", "{name} 拒绝了请求（HTTP {status}）：{v}": "{name} rejected the request (HTTP {status}): {v}", "{name} 无法作为 zip 打开：{exc}": "{name} can't be opened as a zip: {exc}", "{name} 无法作为 zip 打开：{exc}。{_HINT}": "{name} can't be opened as a zip: {exc}. {_HINT}", "{name} 服务端错误（HTTP {status}）": "{name} server error (HTTP {status})", "{name} 看不出是 ChatGPT、Claude 还是 Gemini 的导出包，没有导入": "{name} doesn't look like a ChatGPT, Claude or Gemini export, so nothing was imported", "{name} 要填模型名（去服务商的文档里查）": "{name} needs a model name (check the provider's docs)", "{name} 里找不到 conversations.json。请确认这是 ChatGPT 的「导出数据」，不是记忆或其他导出": "No conversations.json in {name}. Make sure this is ChatGPT's \"Export data\", not a memory or other export", "{name} 里找不到 {CONVERSATIONS}。{_HINT}": "No {CONVERSATIONS} in {name}. {_HINT}", "{name} 里没有 Gemini 对话。{_HINT}": "No Gemini conversations in {name}. {_HINT}", "{name} 里的 digest 标记缺失或重复，没有改动它": "The digest markers in {name} are missing or duplicated, so it wasn't changed", "{name} 限流（HTTP 429）": "{name} rate limit (HTTP 429)", "{name}（中文）": "{name} (Chinese)", "{name}：{chats} 个对话，我的消息 {messages} 条、{chars} 字，{notes} 个对话写了笔记": "{name}: {chats} conversations, {messages} messages from me, {chars} characters, notes in {notes} conversations", "{n} 个错误，{n2} 个警告": "{n} errors, {n2} warnings", "{path} 还没有建出来": "{path} hasn't been created yet", "{prefix}{candidates} 篇候选，挑出 {n} 篇（因评价排除 {dropped_by_feedback}，因「不要」排除 {dropped_by_exclude}）{where}": "{prefix}{candidates} candidates, picked {n} (excluded {dropped_by_feedback} by your ratings, {dropped_by_exclude} by \"exclude\"){where}", "{prefix}{v}/{n} 个源可用；时间窗口内 {in_window} 篇报道，{groups} 组，{qualifying} 组达到门槛：\n新建 {n2}，更新 {n3}，未变 {unchanged}": "{prefix}{v}/{n} sources available; {in_window} stories in the time window, {groups} groups, {qualifying} groups reach the threshold:\nnew {n2}, updated {n3}, unchanged {unchanged}", "{prefix}读取 {total} 个对话：新建 {n}，更新 {n2}，未变 {unchanged}，跳过 {n3}": "{prefix}Read {total} conversations: new {n}, updated {n2}, unchanged {unchanged}, skipped {n3}", "{root} 不是一个 vault（找不到 {CONFIG_NAME}），请先运行 eia init": "{root} is not a vault (no {CONFIG_NAME} found). Run eia init first", "{root} 是一个文件，不是文件夹": "{root} is a file, not a folder", "{since} ~ {until} 之间没有你说过的话，换个时间范围试试（--since）": "Nothing you said between {since} ~ {until}; try another range (--since)", "{title} {n} 条": "{title} {n}", "{vault} 不是一个 vault": "{vault} is not a vault", "{vault} 不是一个 vault（找不到 config.yaml）": "{vault} is not a vault (no config.yaml found)", "{vault} 不是一个 vault（找不到 {CONFIG_NAME}），先在「概览」里新建": "{vault} is not a vault (no {CONFIG_NAME} found). Create one under \"Overview\" first", "{verb}  {path}（{count} 条）": "{verb}  {path} ({count} items)", "{v}  {job}  {seconds} 秒  {summary}{detail}": "{v}  {job}  {seconds} s  {summary}{detail}", "{v} {v2} 字": "{v} {v2} chars", "{where} 不是合法的时间：{value}": "{where} is not a valid time: {value}", "{where} 应为 ISO 时间字符串，实际是 {__name__}": "{where} should be an ISO time string, got {__name__}", "{where} 应该写成 url: ... publisher: ...": "{where} should be written as url: ... publisher: ...", "{where} 缺少 publisher（媒体名，同名的源只算一家）": "{where} has no publisher (the outlet's name; sources with the same name count as one)", "{where} 缺少 query（要搜的关键词）": "{where} has no query (the keywords to search)", "{where} 缺少 url，或者不是 http(s) 地址": "{where} has no url, or it isn't an http(s) address", "{where} 缺少时区：{value}": "{where} has no time zone: {value}", "{where}.extra_body 应该是一组键值，会原样传给服务商": "{where}.extra_body should be a set of key-value pairs; it's passed to the provider as is", "{where}.max_tokens 应该是正整数（单次回复最多多少 token）": "{where}.max_tokens should be a positive integer (max tokens per reply)", "{where}.provider「{provider}」无法识别（可选：{v}）": "{where}.provider \"{provider}\" is not recognized (choices: {v})", "{where}的 platform「{platform}」无法识别（可选：{choices}）": "platform \"{platform}\" of {where} is not recognized (choices: {choices})", "{where}的 type「{kind}」无法识别（可选：{v}）": "type \"{kind}\" of {where} is not recognized (choices: {v})", "{where}的 {name} 应该是不小于 0 的整数": "{name} of {where} should be an integer of at least 0", "{where}：chat_messages 应为列表": "{where}: chat_messages should be a list", "{where}：content 应为列表": "{where}: content should be a list", "{where}：content 应为文字": "{where}: content should be text", "{where}：current_node 指向不存在的消息": "{where}: current_node points to a message that doesn't exist", "{where}：mapping 应为对象": "{where}: mapping should be an object", "{where}：messages 应为列表": "{where}: messages should be a list", "{where}：找不到消息 {node_id}": "{where}: message {node_id} not found", "{where}：时间应为数字时间戳，实际是 {__name__}": "{where}: time should be a numeric timestamp, got {__name__}", "{where}：有消息到不了根（消息树里有循环）": "{where}: some messages can't reach the root (the tree has a loop)", "{where}：每个对话应为一个对象": "{where}: each conversation should be an object", "{where}：每条消息应为一个对象": "{where}: each message should be an object", "{where}：消息 {uuid} 的父节点指向不存在的消息": "{where}: the parent of message {uuid} doesn't exist", "{where}：消息 {uuid} 重复出现": "{where}: message {uuid} appears twice", "{where}：消息树有多个根": "{where}: the message tree has several roots", "{where}：消息树没有根（消息树里有循环）": "{where}: the message tree has no root (it has a loop)", "{where}：消息树里有循环": "{where}: the message tree has a loop", "{where}：缺少字段 chat_messages": "{where}: missing field chat_messages", "{where}：缺少字段 conversationId": "{where}: missing field conversationId", "{where}：缺少字段 sender": "{where}: missing field sender", "{where}：缺少字段 time": "{where}: missing field time", "{where}：缺少字段 {key}": "{where}: missing field {key}", "{where}：缺少对话 ID（conversation_id）": "{where}: missing conversation ID (conversation_id)", "{where}：这像是 ChatGPT 的导出，请用 eia import chatgpt": "{where}: this looks like a ChatGPT export, use eia import chatgpt", "· {0} 个对话": "· {0} conversations", "· {0} 条": "· {0}", "· {0} 秒": "· {0} s", "· 我 {0} 条 · {1} {2} 条": "· me {0} · {1} {2}", "· 知识库里有 {0} 个对话": "· {0} conversations in the vault", "▲ eia 生成的部分到此为止，下面是你自己的内容": "▲ End of the part generated by eia; your own content is below", "▼ 以下由 eia 生成，重新导入时会替换": "▼ Generated by eia below; replaced on re-import", "⬆ 上一层": "⬆ Up one level", "、": ", ", "、你以前写的 {0} 条访谈回答": ", {0} interview answers you wrote before", "、你以前写的 {answers} 条访谈回答": ", {answers} interview answers you wrote before", "。": ".", "。清空搜索框回到列表。": ". Clear the search box to go back to the list.", "。用插件补导出后再导入一次即可": ". Export them again with the extension, then import once more", "「{0}」": "\"{0}\"", "「{names}」连续两轮的问题你都没答，这次不问，并加进「访谈设置」的「不想聊」（删掉那一行就恢复）": "You skipped the questions about \"{names}\" two rounds in a row, so they won't be asked this time and were added to \"rather not talk about\" in the interview settings (delete that line to undo)", "「下载」文件夹里最近的 zip：": "Recent zips in your Downloads folder:", "「今天」页里看到的「为你挑的」只是预览；这里把它写进 inbox/digest/ 的当天文件，在 Obsidian 里也能看。": "\"Picked for you\" on the \"Today\" page is only a preview; this writes it into today's file in inbox/digest/ so you can see it in Obsidian too.", "「我想把复习计划改一下，每天只排两门课。」": "“I want to adjust my study plan and review only two subjects per day.”", "「读了」要带上读了多少秒": "\"read\" needs the number of seconds read", "一个兴趣都没选": "No interest selected", "一个方向都没选，没有改动配置": "No direction selected, so the config wasn't changed", "一份关于你的画像": "A profile of you", "一句话的你": "You in one line", "一次最多 20 MB": "20 MB at most per request", "三个平台的对话放在一起，一搜就能找回你半年前说过的话。": "Conversations from three platforms in one place; one search finds what you said six months ago.", "上一处": "Previous match", "上一步": "Back", "上传失败：": "Upload failed: ", "上传断了，请再拖一次": "The upload was interrupted, please drop it again", "上面的表单改的就是这个文件。也可以直接在这里改，或者用记事本打开。保存前会检查格式，旧文件备份在 .eia\\config.yaml.bak。": "The forms above edit this file. You can also edit it here or open it in Notepad. The format is checked before saving, and the old file is backed up at .eia\\config.yaml.bak.", "下一处": "Next match", "下一步": "Next", "下一步要把 {excerpt_count} 段摘录、共 {excerpt_chars} 字发给 {model}（{service}）起名。": "Next, {excerpt_count} excerpts ({excerpt_chars} characters) will be sent to {model} ({service}) to name them.", "下载失败：{exc}": "Download failed: {exc}", "下载好了": "Downloaded", "下载（{0}）": "Download ({0})", "不可用（SQLite 版本太低）": "unavailable (SQLite too old)", "不想填问卷的话，就像跟朋友聊天一样：它一次问一个问题，顺着你说的往下聊。每答一题就存进 profile 文件夹（「访谈 日期 聊天」），和访谈一样会用进画像。": "If you'd rather not fill in a questionnaire, just talk as you would with a friend: it asks one question at a time and follows what you say. Every answer is saved in the profile folder and used in the profile like an interview.", "不想每次都手动导出？装上 eia 的浏览器插件，它每天自动把更新过的对话同步过来。": "Don't want to export by hand every time? Install the eia browser extension and it syncs updated conversations every day.", "不想聊这个": "I'd rather not talk about this", "不接受网页发来的请求，只接受插件": "Requests from web pages are not accepted, only from the extension", "不是合法的 JSON": "Not valid JSON", "不是合法的 YAML，没有保存：{exc}": "Not valid YAML, not saved: {exc}", "不是能识别的 RSS / Atom，或者里面没有条目{detail}": "Not a recognizable RSS / Atom feed, or it has no entries{detail}", "不看": "hidden", "不看这类": "Hide this kind", "不能为空": "can't be empty", "不花钱、不出电脑，但写画像效果差很多": "Free and nothing leaves your computer, but profiles come out much worse", "不要": "No thanks", "不要笔记": "No notes", "不要：不想看的方向（可选）": "Exclude: directions you don't want (optional)", "不认识的平台：{platform!r}": "Unknown platform: {platform!r}", "不认识的平台：{platform!r}（只支持 {v}）": "Unknown platform: {platform!r} (only {v} are supported)", "不认识这个时区：{name}": "Unknown time zone: {name}", "专题": "Topic", "个对话之后，对你的理解": "conversations", "个源": "sources", "中国大陆": "Mainland China", "中文关键词用": "Chinese keywords use", "中文热榜": "Chinese hot lists", "为什么这样排？": "Why this order?", "为什么重要": "Why it matters", "为什么，例如：只关心芯片，不关心手机": "Why? e.g. only chips, not phones", "为你挑的": "Picked for you", "也可以在终端里运行：{command} app": "You can also run this in a terminal: {command} app", "今天": "Today", "今天值得看的": "Worth reading today", "今天挑中的都写过了，也没有新进展，不用发": "Today's picks are all written and have no new developments, nothing to send", "今天的 {0} 条": "Today's {0}", "从 {0} 导入了 {1} 个对话（更新 {2} 个，跳过 {3} 个）": "Imported {1} conversations from {0} ({2} updated, {3} skipped)", "从 {0} 篇里挑出 {1} 篇": "Picked {1} of {0}", "从对话生成兴趣草稿": "Generate an interest draft from conversations", "从左边选一个对话。": "Pick a conversation on the left.", "从左边选一个对话，这里会像聊天软件一样显示你和 AI 的每一条消息。": "Pick a conversation on the left and every message between you and the AI shows up here like a chat app.", "从左边选一个文件。": "Pick a file on the left.", "从左边选一个文件。这里显示的和 Obsidian 里看到的是同一个文件：上面是属性（frontmatter），下面是正文。只读。": "Pick a file on the left. This is the same file you see in Obsidian: properties (frontmatter) on top, body below. Read-only.", "从旧版本的数据文件迁移过：{text}（旧文件在 .eia/old/）": "Migrated from old data files: {text} (old files are in .eia/old/)", "从这天起": "From this day", "从这里开始": "Start here", "代码": "Code", "令牌不对，请刷新页面": "Wrong token, please refresh the page", "以上": "and up", "以后再说": "Later", "以后用 AI 的功能都走这里。选一个服务商会自动填好地址；模型名没预填的，去服务商文档里查。": "Every AI feature goes through here. Picking a provider fills in the address; if the model name isn't prefilled, check the provider's docs.", "会删掉 .eia/eia.db 再重建：报道、向量、运行记录、兴趣历史会丢，评价会从导出文件恢复。": "This deletes .eia/eia.db and rebuilds it: stories, vectors, run log and interest history are lost; ratings are restored from the export file.", "会把这条大事各家的标题、摘要，和画像「兴趣」里最像的几个要点发给 AI，写三句话。继续？": "This sends each outlet's headline and summary for this story, plus the closest points from your profile's \"Interests\", to the AI to write three sentences. Continue?", "体育": "Sports", "体育·足球": "Sports · Football", "你": "You", "你已经评价了 {rated} 条，到 {SUGGEST_MIN_RATED} 条以后会按评价建议门槛": "You've rated {rated} so far; after {SUGGEST_MIN_RATED}, a threshold will be suggested from your ratings", "你现在的 {0} 个兴趣是以前从对话里归纳的，放在「其他」下面，默认没选。保存新的清单之前，「为你挑的」还按它们挑。": "Your current {0} interests were worked out from your conversations earlier; they're under \"Other\" and unselected by default. Until you save a new list, \"Picked for you\" still uses them.", "你的数据都留在这台电脑上": "Your data stays on this computer", "你：": "You: ", "你：{labels}": "You: {labels}", "例如 C:\\Users\\你\\Documents\\my-vault": "e.g. C:\\Users\\you\\Documents\\my-vault", "例如 DEEPSEEK_API_KEY；本地 Ollama 留空": "e.g. DEEPSEEK_API_KEY; empty for local Ollama", "例如 deepseek-v4-flash": "e.g. deepseek-v4-flash", "例如：用一句话解释什么是 RSS": "e.g. explain RSS in one sentence", "便宜，中文好（推荐）": "Cheap, great at Chinese (recommended)", "保存": "Save", "保存 key": "Save key", "保存…": "Save…", "保存上面的设置": "Save the settings above", "保存后检查新闻源": "Check news sources after saving", "保存后测试 AI 连接": "Test the AI connection after saving", "保存这个文件": "Save this file", "做完之后你会有": "When you're done you'll have", "健康": "Health", "先到这": "That's enough", "先在 ChatGPT 等网站的设置里申请「导出数据」，收到压缩包后选中它就行，不用解压。": "Request \"Export data\" in the settings of ChatGPT and the others; when the zip arrives, just select it, no need to unzip.", "先填“key 放在哪个变量”": "Fill in \"which variable holds the key\" first", "先跳过": "Skip for now", "全部": "All", "全部平台": "All platforms", "共 {0} 条": "{0} in total", "共 {0} 条评价，建议门槛 {1}{2}。": "{0} ratings in total; suggested threshold {1}{2}.", "共 {0} 条评价，满 30 条以后给建议门槛{1}。": "{0} ratings in total; a threshold will be suggested after 30{1}.", "共 {0} 条评价，这次算不出建议门槛{1}。": "{0} ratings in total; no threshold could be suggested this time{1}.", "共 {chars} 字发给 {model}（{service}）出访谈问题。不发你的对话和原话。": "{chars} characters in total will be sent to {model} ({service}) to write interview questions. Your conversations and quotes are not sent.", "共 {n} 处，还没问过的 {n2} 处：": "{n} in total, {n2} not asked yet:", "共 {observations} 条观察；原话对不上、被丢掉的 {dropped} 条": "{observations} observations in total; {dropped} dropped because the quotes didn't match", "关闭思考模式（DeepSeek 等模型默认会先“思考”，更慢、更贵，还可能把回复挤掉）": "Turn off thinking mode (models like DeepSeek \"think\" first by default, which is slower, costs more and can crowd out the reply)", "关闭（Esc）": "Close (Esc)", "兴趣关键词会发给 Google": "interest keywords are sent to Google", "兴趣分布": "Interest distribution", "兴趣历史": "Interest history", "兴趣清单": "Interest list", "兴趣清单已更新，共 {n} 个方向：": "Interest list updated, {n} directions:", "兴趣清单已更新，共 {n} 项：": "Interest list updated, {n} items:", "兴趣清单的变化": "Changes to the interest list", "兴趣看板": "Interest dashboard", "兴趣简报": "Interest digest", "其中 {reused} 个对话以前分析过、内容没变，不用再发。": "{reused} of these conversations were analyzed before and haven't changed, so they won't be sent again.", "其中 {reused} 个对话以前认过、内容没变，不用再发。": "{reused} of these conversations were recognized before and haven't changed, so they won't be sent again.", "其他": "Other", "其他 / 只看国际新闻": "Other / international news only", "其余 {0} 个方向还没动过。": "The other {0} directions haven't changed yet.", "其余 {0} 条": "The other {0}", "内容超过 {v} MB，不像是新闻源": "The content is over {v} MB, it doesn't look like a news feed", "写好  {rel}": "Written  {rel}", "写画像需要 AI。可以用 DeepSeek（便宜），也可以用电脑本机的模型（不联网，但慢一些）。": "Profiles need AI. You can use DeepSeek (cheap) or a model on your own computer (offline, but slower).", "写着……": "Writing…", "写进 Obsidian": "Write to Obsidian", "写进今天的文件": "Write today's file", "决定「为你挑的」挑什么": "Decides what \"Picked for you\" picks", "出访谈问题": "Write interview questions", "出错了：{__name__}：{exc}": "Something went wrong: {__name__}: {exc}", "划走": "skipped", "创建": "Create", "删除": "Delete", "到": "to", "到「管理 → 兴趣清单」写下几个你关心的话题，或者让 AI 从你的对话里帮你归纳。": "Under \"Manage → Interest list\", write down a few topics you care about, or let the AI work them out from your conversations.", "到「管理 → 新闻雷达」里打开": "Turn it on in Manage → News radar", "到「设置」里选一个": "choose one in \"Settings\"", "到这天为止": "Up to this day", "刷新状态": "Refresh status", "剪下的网页会存到 {path}/。": "Clipped pages will be saved to {path}/.", "剪藏": "Clipped", "剪藏了": "clipped", "加": "Add", "加上": "Add", "加上（{0}）：": "Add ({0}): ", "加了": "added ", "加拿大": "Canada", "加方向": "Add direction", "加载中……": "Loading…", "勾上“只看我说的”，AI 的回答和思考过程一句都不会出现。笔记是你在对话文件里自己写的内容。": "With \"Only what I said\" ticked, not a single line of the AI's answers or thinking appears. Notes are what you wrote yourself in the conversation file.", "勾上想要的，再运行 eia interests accept --from suggest；也可以在试用台的兴趣清单里点选": "Tick the ones you want, then run eia interests accept --from suggest; or pick them in the app's interest list", "历史": "History", "原话对不上、被丢掉的 {dropped} 处": "{dropped} dropped because the quotes didn't match", "去掉了": "removed ", "去掉你贴回的 AI 回答、代码、报错和附件，只留你自己写的段落": "Drop AI answers you pasted back, code, errors and attachments; keep only paragraphs you wrote", "去掉（{0}）：": "Remove ({0}): ", "去生成": "Generate", "去管新闻源 →": "Manage news sources →", "发生了什么": "What happened", "发送": "Send", "取消自动运行": "Stop running daily", "变成一个了解你的知识库": "into a knowledge base that knows you", "口令不对：用 eia sync token 查看": "Wrong password: check it with eia sync token", "只回复 OK 两个字母。": "Reply with just the two letters OK.", "只在你的电脑上算": "computed only on your computer", "只找到 {n} 个有内容的对话，太少了，先导入一些对话": "Only {n} conversations with content were found, too few. Import some conversations first", "只接受本机的请求": "Only requests from this computer are accepted", "只支持 zh 和 en": "Only zh and en are supported", "只看我说的": "Only what I said", "只能打开 profile/ 里的画像": "Only profiles in profile/ can be opened", "只能打开 vault 里的 .md 文件": "Only .md files inside the vault can be opened", "只能打开知识库里面的文件夹": "Only folders inside the vault can be opened", "只能拖 zip 格式的导出包（最大 4 GB）": "Only zip exports can be dropped here (up to 4 GB)", "只要我自己写的": "Only what I wrote myself", "只选了方向": "direction only", "只问轻松的": "Only easy ones", "只预览，不写文件": "Preview only, write nothing", "可以先手动跑一次试试：eia run {job} --vault \"{v}\"": "You can try a manual run first: eia run {job} --vault \"{v}\"", "可用": "available", "可能已经有一个 eia sync serve 在运行": "maybe an eia sync serve is already running", "台湾": "Taiwan", "同一个模型返回了不同维度的向量": "The same model returned vectors of different sizes", "同步失败": "Sync failed", "同步成功，无更新": "Synced, no updates", "同步状态": "Sync status", "同步状态格式不对": "Invalid sync report", "向量": "Vectors", "向量模型": "Embedding model", "向量模型不在本机（{api_base}）。分析对话的第一步必须在本机做，否则你说过的所有话都会发出去。请把 llm.embed 配成本机 Ollama": "The embedding model isn't local ({api_base}). The first step of analyzing conversations must run on this computer, or everything you ever said would be sent out. Please set llm.embed to local Ollama", "向量模型已配置": "Embedding model configured", "向量模型要先在上一步选一个 AI 服务（不想花钱可以选「本机 Ollama」）": "The embedding model needs an AI service from the previous step first (for free, choose \"Local Ollama\")", "向量模型调用失败：{exc}。如果用的是本地 Ollama，请确认它已经启动": "The embedding model call failed: {exc}. If you use local Ollama, make sure it's running", "向量模型调用失败：{exc}。如果用的是本地 Ollama，请确认它已经启动。没有写入任何条目": "The embedding model call failed: {exc}. If you use local Ollama, make sure it's running. Nothing was written", "含学号等个人信息，分享前先看一遍": "contains personal details such as your student ID; check before sharing", "启用 AI 服务": "Enable an AI service", "启用新闻雷达": "Enable the news radar", "和「{0}」的相似度 {1}，越接近 1 越相关": "Similarity to \"{0}\" is {1}; the closer to 1, the more relevant", "和你以前写的 {answers} 条访谈回答": " and {answers} interview answers you wrote before", "和你兴趣的相似度": "similarity to your interests", "和你有什么关系": "What it means for you", "和别的小节重复、被去掉的 {v} 条": "{v} removed as duplicates of other sections", "哲学": "Philosophy", "商业": "Business", "因为「{0}」": "because of \"{0}\"", "因为你关注": "Because you follow", "国际": "World", "国际新闻": "World news", "在 Obsidian 中打开": "Open in Obsidian", "在 Obsidian 中打开这份画像": "Open this profile in Obsidian", "在 Obsidian 或试用页面里勾选、修改，然后运行 eia interests accept": "Tick and edit it in Obsidian or the app, then run eia interests accept", "在 Obsidian 里打开它，把回答写在「你的回答：」后面；下次生成画像时就会用上": "Open it in Obsidian and write your answers after \"Your answer:\"; the next profile will use them", "在 http://127.0.0.1:{port} 等插件发对话来，写进 {v}": "Waiting for the extension to send conversations at http://127.0.0.1:{port}, writing to {v}", "在上面或顶部的搜索框输入，回车。": "Type in the box above or at the top and press Enter.", "在你所有的对话、画像、新闻和笔记里找东西。": "Find anything in all your conversations, profiles, news and notes.", "在填写的路径创建目录结构和带注释的配置模板。已有文件不会被改动。": "Creates the folder structure and a commented config template at that path. Existing files are not changed.", "在所有对话里搜我说过的话": "Search what I said across all conversations", "在打分……": "Scoring…", "在报道 ·": " reporting ·", "在文件夹中显示": "Show in folder", "在本机把你说过的话按主题归组，不发出任何内容（第一次约 3 分钟）。": "Groups what you said by topic on this computer, nothing is sent (about 3 minutes the first time).", "在结果里搜索（标题或内容）": "Search within results (title or content)", "地区": "Region", "地址": "Address", "基督教": "Christianity", "填一个网站地址，例如 theverge.com": "Enter a website address, e.g. theverge.com", "复制不了": "Couldn't copy", "复制了链接": "copied the link", "复制失败，请手动选中复制": "Copy failed, please select and copy it by hand", "复制这段提示词": "Copy this prompt", "复制链接": "Copy link", "多个时间用逗号分开，例如 08:00,18:00": "Separate several times with commas, e.g. 08:00,18:00", "多像才算同一件事（0–1，空着用默认：向量 0.68 / 用词 0.35）": "How similar counts as the same story (0–1, empty = default: vectors 0.68 / words 0.35)", "多家媒体都在报道的大事，再加上按你的兴趣挑的几篇。": "Big stories many outlets are covering, plus a few picked for your interests.", "多看这类": "More like this", "多说几句（可选）": "Say more (optional)", "多长时间内的报道放在一起比（小时）": "Compare stories within how many hours", "多问深的": "More deep ones", "大事": "Stories", "大约 10 分钟。发送之前会先告诉你要发什么、发多少字，你点「确认」才会发。": "About 10 minutes. Before anything is sent you'll see what and how many characters, and nothing goes out until you click \"Confirm\".", "失败": "failed", "失败  {label}：{exc}": "Failed  {label}: {exc}", "失败  {where}  {error}": "Failed  {where}  {error}", "好，开始": "OK, let's start", "它：{said}": "It: {said}", "完成": "Finish", "完成。": "Done.", "完成：{path}": "Done: {path}", "宗教信仰": "Religion", "定一个挑选的门槛": "Set a threshold for picking", "家媒体": "outlets", "对话": "Conversations", "对话标记缺失、重复或顺序不对": "Conversation markers are missing, duplicated or out of order", "导入你的 AI 聊天记录": "Import your AI chat history", "导入和搜索无需连接 AI。AI 服务和新闻可以稍后在「管理」里设置。": "Import and search work without an AI service. Set up AI and news later in Manage.", "导入对话": "Import conversations", "导入对话、连接 AI、设置新闻和兴趣。一般设置好一次就不用常来。": "Import conversations, connect AI, set up news and interests. Usually you set it up once and rarely come back.", "导入思考过程（仅 Claude）": "Import thinking (Claude only)", "导入：插件设置 → 模板 → 导入，选这个文件；再在插件设置里把 vault 选成这个 vault。": "Import: plugin settings → Templates → Import, choose this file; then set the vault in the plugin settings to this vault.", "导出 zip 的路径": "Path of the export zip", "少看这类": "Less like this", "尚无同步报告": "No sync reports yet", "尚无成功记录": "No successful runs yet", "尚未设置本机同步": "Local sync is not set up", "就用这里": "Use this one", "展开": "Show more", "工具": "Tools", "已": " ", "已保存 {0} 个方向、{1} 个话题。旧配置已备份。": "Saved {0} directions and {1} topics. The old config was backed up.", "已保存。旧文件备份在": "Saved. The old file is backed up at", "已停止": "Stopped", "已写建议  {v}": "Suggestions written  {v}", "已写清单  {v}": "List written  {v}", "已写画像  {v}": "Profile written  {v}", "已写草稿  {v}（{n} 项）": "Draft written  {v} ({n} items)", "已写草稿  {v}：{n} 处建议修改": "Draft written  {v}: {n} suggested changes", "已写访谈  {v}：{count} 个问题": "Interview written  {v}: {count} questions", "已创建  {name}": "Created  {name}", "已创建  {path}": "Created  {path}", "已删除  {name}": "Removed  {name}", "已删除 {name}，后台的接收服务也停了": "Removed {name}, and the background receiver has stopped", "已在用": "in use", "已复制": "Copied", "已复制，贴给任何 AI 都行": "Copied, paste it into any AI", "已存  {v}；下次生成画像时会用上": "Saved  {v}; the next profile will use it", "已存 {0}，下次生成画像时会用上": "Saved {0}; the next profile will use it", "已存在，跳过  {name}": "Already exists, skipped  {name}", "已开 {0} / 共 {1}": "{0} of {1} on", "已把 digest.min_score 改成 {value:.3f}": "Set digest.min_score to {value:.3f}", "已放好  {path}": "Placed  {path}", "已生成  {path}（时区 {zone}，UTC{sign}{shown}）": "Generated  {path} (time zone {zone}, UTC{sign}{shown})", "已登记  {name}  每天 {at}（错过了开机后补跑；需要联网；不弹窗口）": "Registered  {name}  daily at {at} (catches up after boot if missed; needs internet; no window)", "已登记 {name}：以后登录 Windows 时自动在后台运行，现在也已经启动": "Registered {name}: it will run in the background whenever you sign in to Windows, and it has started now", "已登记，下次 {next_run}": "Registered, next run {next_run}", "已看过的报道": "Seen stories", "已经聊了不少了，想结束就点「先到这」": "We've talked quite a bit; click \"That's enough\" whenever you want to stop", "已经说的存在 {v}。": "What you said so far is saved in {v}.", "已经说的存在 {where}。": "What you said so far is saved in {where}.", "已记下  {title}": "Recorded  {title}", "已设置": "set", "已设置好": "all set", "平台只能是 chatgpt、claude 或 gemini": "Platform must be chatgpt, claude or gemini", "平台请求失败": "The platform request failed", "平台限制了同步频率": "The platform rate limited sync", "应该是一个 JSON 对象": "should be a JSON object", "建议里一项都没勾，没有改动配置": "Nothing is ticked in the suggestions, so the config wasn't changed", "开": "Turn on", "开发者": "Developers", "开始": "Start", "开始下载": "Starting download", "开始使用": "Get started", "开始吗？": "Start?", "开始日期 {since} 晚于结束日期 {until}": "The start date {since} is after the end date {until}", "开始检查": "Start check", "开始聊聊": "Start chatting", "当前显示的消息正文没有匹配。": "There are no matches in the messages currently shown.", "当前配置": "Current config", "影视": "Film & TV", "很多家媒体同时在报道的新闻，按你的兴趣方向分组": "News many outlets are covering at once, grouped by your interests", "怎么装 →": "How to install →", "思考过程": "Thinking", "恢复": "Restore", "恢复了": "restored", "想到什么说什么。Enter 发送，Shift+Enter 换行": "Say whatever comes to mind. Enter to send, Shift+Enter for a new line", "想聊什么、不想聊什么，在 profile/访谈设置.md 里改；下次出题会接着你的回答追问": "Change what you do or don't want to talk about in the interview settings file in profile/; the next questions will follow up on your answers", "成功": "OK", "成功  {label}：{v:.0f} 毫秒": "OK  {label}: {v:.0f} ms", "我": "Me", "我写的": "mine", "我的兴趣": "My interests", "我的笔记": "My notes", "我的笔记（写在对话文件里，重新导入不会动）": "My notes (written in the conversation file, kept on re-import)", "我说过的话": "What I said", "或者只筛选标题": "or just filter titles", "或者按关键词搜 Google News，例如 Malaysia car insurance": "Or search Google News by keyword, e.g. Malaysia car insurance", "所有东西都会放在这个文件夹里。已经有了就填它的路径；没有就新建一个空的。": "Everything will live in this folder. If you already have one, enter its path; otherwise create a new empty one.", "所有东西都在知识库这个文件夹里，都是普通的 Markdown 文件。": "Everything lives in the vault folder, as plain Markdown files.", "所有东西都放在这个文件夹里，是一堆普通的 Markdown 文件，Obsidian、记事本都能打开。已经有知识库就选它。": "Everything lives in this folder as plain Markdown files that Obsidian or any text editor can open. If you already have a vault, choose it.", "所有文件": "All files", "所有版本": "All versions", "打不开 {url}：{exc}": "Couldn't open {url}: {exc}", "打几颗星": "How many stars", "打开": "Open", "打开文件夹": "Open folder", "找": "Find", "找一找": "Find", "找不到最后一次并进来的报道，文件没改": "Couldn't find the last merged story; the file wasn't changed", "找不到能用的端口": "Couldn't find a free port", "找不到这个文件：{path}": "File not found: {path}", "找不到这条大事：{key}": "Story not found: {key}", "找到 {0} 个对话（{1} 秒）": "Found {0} conversations ({1} s)", "找到 {0} 条": "Found {0}", "找到了：{0}，最近 {1} 篇": "Found: {0}, {1} recent articles", "技术细节": "Details", "把 ChatGPT、Claude、Gemini 的对话放在一起。只要记得几个词，就能找到当时的原话，接着读完整段对话。": "Keep your ChatGPT, Claude, and Gemini conversations together. Search a few words to find the original message and read it in context.", "把 ChatGPT、Claude、Gemini 的导出包（zip，不用解压）": "Drop your ChatGPT, Claude or Gemini export (zip, no need to unzip)", "把今天挑的写成文件": "Write today's picks to a file", "把你和 AI 的聊天记录，": "Turn your chats with AI", "把兴趣清单和你的评价（报道标题、你写的理由）发给 AI，让它提修改建议。建议会出现在上面的清单里，你确认后才生效。": "Sends the interest list and your ratings (story titles and your reasons) to the AI for suggested changes. The suggestions appear in the list above and only apply once you confirm.", "把导出包拖到这里，或者": "Drop the export here, or", "把最后一次并进来的报道拆成单独的一条？": "Split the last merged story into its own item?", "把画像「兴趣」一章的结论发给 AI（不发对话原文、原话和「关于我」），让它归到大方向，补上挑新闻用的说明和搜索词。结果会出现在上面的话题里，标着「建议」，你点了才算。": "Sends the conclusions of the profile's \"Interests\" chapter to the AI (not the conversation text, quotes or \"About me\") to sort them into directions and add descriptions and search words for picking news. The results appear in the topics above marked \"suggested\", and only count once you click them.", "抓到的报道": "Fetched stories", "抓取新闻源 → 把讲同一件事的报道放在一起 → 至少几家不同媒体都在报的，写成一条「大事」。需要 Ollama 开着。": "Fetch news sources → put stories about the same event together → anything at least a few different outlets cover becomes a \"big story\". Needs Ollama running.", "报道数量和向量数量不一致": "The number of stories and vectors don't match", "报错": "Error", "拆开了": "split", "拖到下面的框里": " into the box below", "按你的 {rated} 条评价，建议门槛 {suggested:.2f}（高于它的那些里「没用」不超过三成）；只是建议，没有改配置": "Based on your {rated} ratings, the suggested threshold is {suggested:.2f} (at most 30% \"not useful\" above it); this is only a suggestion, the config wasn't changed", "按你的兴趣挑的，当天不变": "Picked for your interests, fixed for the day", "按你的兴趣清单，从最近的新闻里挑": "From recent news, based on your interest list", "按兴趣搜 Google News 的关键词：{v}": "Google News search keywords from your interests: {v}", "按兴趣搜新闻时搜哪里的；改了不会增删已开的源。": "Where to search when finding news by interest; changing it doesn't add or remove sources.", "按我的兴趣清单自动搜 Google News（每条兴趣搜一次；": "Search Google News automatically from my interest list (one search per interest; ", "换一个文件夹": "Choose another folder", "换一个知识库": "Switch vault", "换个话题": "Change the topic", "换换口味": "Something different", "推荐分 =": "Score =", "推荐是怎么算的": "How recommendations are scored", "推荐源目录里没有这一组：{name}": "The catalog has no group called {name}", "推荐源目录里没有这个源": "This source isn't in the catalog", "推荐源目录（{checked} 实测可用）。复制 {{...}} 那一段到 config.yaml 的 headlines.feeds 下。": "Recommended sources ({checked} tested). Copy the {{...}} part under headlines.feeds in config.yaml.", "提示  Gemini 的导出里没有思考过程，--include-thinking 没有效果": "Note  Gemini exports have no thinking process, --include-thinking has no effect", "提示  {note}": "Note  {note}", "提示：人格部分短处写得比长处多（长处 {strong} 条、短处 {weak} 条），可能是因为你跟 AI 聊的多是卡住的事；不像你的勾「不像我」": "Note: the Persona part lists more weaknesses than strengths ({strong} strengths, {weak} weaknesses), maybe because you mostly talk to AI when stuck; tick \"not me\" on anything that isn't you", "提醒  这个时区有夏令时，模板里的时差是写死的；换季后重新运行这个命令并再导入一次。": "Heads-up  this time zone has daylight saving time and the offset in the template is fixed; after the clocks change, run this command again and re-import.", "插件未能连接到 eia": "The extension could not connect to eia", "插件要填的口令：eia sync token；按 Ctrl+C 停止": "Password for the extension: eia sync token; press Ctrl+C to stop", "插件里端口填 {port}，口令填 eia sync token 显示的那串": "In the extension, set the port to {port} and the password to what eia sync token shows", "搜一句你说过的话": "Search something you said", "搜你说过的话、画像、新闻…… 回车搜索": "Search what you said, your profile, news… press Enter", "搜历史对话": "Search past conversations", "搜所有对话的内容，回车（全文搜索）": "Search the content of all conversations, press Enter (full text)", "搜索": "Search", "搜索「复习计划」 · ChatGPT": "Search for “study plan” · ChatGPT", "搜索中……": "Searching…", "搜索关键词：顿号分隔（空着就用名字搜）": "Search keywords: separated by commas (empty = search by name)", "搜索标题或路径": "Search titles or paths", "搜索结果": "Search results", "收起": "Collapse", "收起的方向（{0}）": "Hidden directions ({0})", "改": "edit", "改我的兴趣清单 →": "Edit my interest list →", "教育": "Education", "数据库 {v:.1f} MB，表结构版本 {schema_version}，全文搜索{v2}": "Database {v:.1f} MB, schema version {schema_version}, full-text search {v2}", "数据库在 .eia\\eia.db，存的是索引、报道、向量、评价和画像观察这些机器用的数据；Markdown 文件才是原件。重建会清掉报道、向量和画像观察，下次运行时重新抓、重新分析（画像会重新发送对话）。": "The database is at .eia\\eia.db and holds machine data: index, stories, vectors, ratings and profile observations; the Markdown files are the originals. Rebuilding clears stories, vectors and profile observations, which are fetched and analyzed again on the next run (profiles will send conversations again).", "数据库是新版本 eia 建的（表结构版本 {version}，这个程序只认识到 {SCHEMA_VERSION}）。请升级 eia；数据库没有被改动": "The database was created by a newer eia (schema version {version}; this program only knows up to {SCHEMA_VERSION}). Please upgrade eia; the database was not changed", "数据库状态": "Database status", "数据库需要升级，但现在是只读打开。去掉 --dry-run 运行一次即可": "The database needs an upgrade, but it's opened read-only. Run once without --dry-run", "文件不是 UTF-8 编码": "The file is not UTF-8 encoded", "文件名里的日期、每天几点跑都按它算，导入之前要定好。": "Dates in file names and the daily run time use it, so set it before importing.", "文件存在哪": "Where your files are", "文本": "text", "新加坡": "Singapore", "新加的源": "New source", "新增 {0} 个，更新 {1} 个": "{0} new, {1} updated", "新建": "Created", "新建  {path}": "New  {path}", "新建 chat 条目需要 --platform 和 --conversation-id": "A new chat entry needs --platform and --conversation-id", "新文件建不了：{skipped}": "Couldn't create the new file: {skipped}", "新知识库放在哪个文件夹，例如 C:\\Users\\你\\Documents\\my-vault": "Folder for the new vault, e.g. C:\\Users\\you\\Documents\\my-vault", "新记下 {gaps} 处还不清楚的地方，聊聊时会慢慢补（eia profile gaps 查看）": "Noted {gaps} unclear points; chats will fill them in over time (see eia profile gaps)", "新闻": "News", "新闻源": "News sources", "新闻雷达": "News radar", "新闻雷达已配置": "News radar configured", "新闻雷达的 AI 过滤": "AI filtering for the news radar", "新闻雷达：": "News radar: ", "方向权重": "direction weight", "方框里是一句话概括 → 点开一章看要点 → 点 [1] 这样的小数字看你的原话 → 觉得不像你，在 Obsidian 里勾上那条前面的方框；当时没错、只是现在变了的，勾上后原因写「过时：……」。": "The box is a one-line summary → open a chapter for its points → click a small number like [1] to see your own words → if something isn't you, tick the box in front of it in Obsidian; if it was right then but has changed, tick it and write the reason as \"outdated: …\".", "旅行": "Travel", "无": "none", "无时间": "no time", "无法安全地修改 frontmatter（结构过于特殊），文件未改动": "Can't safely change the frontmatter (its structure is too unusual); the file was not changed", "无法生成不重复的文件名，请重试": "Couldn't make a unique file name, please try again", "时事": "Current affairs", "时区的时差是 {offset}，不是整分钟，模板没法换算 UTC 时间": "The time zone offset is {offset}, not a whole number of minutes, so the template can't convert to UTC", "时区：": "Time zone: ", "时间「{value}」看不懂，请写成 08:00 这样的 24 小时制": "Can't understand the time \"{value}\"; write it in 24-hour form like 08:00", "时间必须是 UTC（以 Z 结尾），如 2026-11-15T10:00:00Z": "Times must be UTC (ending in Z), e.g. 2026-11-15T10:00:00Z", "时间未知": "unknown time", "星数": "Stars", "星数是 1 到 5": "Stars go from 1 to 5", "暂无完整的档案日期": "Archive dates are incomplete", "更新": "Updated", "更新  {path}": "Updated  {path}", "更新于": "Updated", "最上面「换换口味」那条来自你平时少看的方向（{0}，权重 {1}），免得越看越窄。": "The \"Something different\" item at the top comes from a direction you rarely read ({0}, weight {1}), so your feed doesn't get too narrow.", "最新的画像里没有「兴趣」一章。先运行 eia profile run --yes 生成画像": "The latest profile has no \"Interests\" chapter. Run eia profile run --yes to generate one first", "最早": "the beginning", "最近 12 周": "Last 12 weeks", "最近 12 周还没有主动动作。": "No active actions in the last 12 weeks.", "最近 7 天 {0} 篇。每篇和你兴趣的最高分：一半在 {1} 以下，九成在 {2} 以下。现在的门槛是 {3}。": "{0} stories in the last 7 days. Each story's best match with your interests: half are below {1}, 90% below {2}. The current threshold is {3}.", "最近 {days} 天 {items} 篇报道，每篇和你兴趣的最高分：中位数 {median:.2f}，p90 {p90:.2f}，p99 {p99:.2f}": "{items} stories in the last {days} days, each one's best match with your interests: median {median:.2f}, p90 {p90:.2f}, p99 {p99:.2f}", "最近 {days} 天没有报道。先运行 eia headlines run 抓取新闻": "No stories in the last {days} days. Run eia headlines run first to fetch news", "最近成功：{0}": "Last success: {0}", "最近报告：{0}": "Last report: {0}", "最近改了权重的": "Recent weight changes", "最近没有报道可以挑。先运行 eia headlines run 抓取新闻": "No recent stories to pick from. Run eia headlines run first to fetch news", "最近的新闻里，没有和你的兴趣足够相关的。": "Nothing in the recent news is close enough to your interests.", "月份要写成 2026-11 这样：{month}": "Month should look like 2026-11: {month}", "有 {n} 个对话这次没分析成（AI 的回复格式不对，重试也没用）：{names}。没算进这份画像，下次运行会重试": "{n} conversations couldn't be analyzed this time (the AI's reply was malformed, even after retrying): {names}. They're not in this profile and will be retried next run", "有 {n} 个对话这次没认成（AI 的回复格式不对，重试也没用）：{names}。没算进这份清单，下次运行会重试": "{n} conversations couldn't be recognized this time (the AI's reply was malformed, even after retrying): {names}. They're not in this list and will be retried next run", "有对话格式认不出": "Some conversation formats were not recognized", "有新进展": "New development", "有用": "Useful", "服务商：": "Provider: ", "服务地址": "Service address", "未设置": "not set", "本机 Ollama": "Local Ollama", "本机归组完成：{n} 组（只用了你说的话，没有发出任何内容）。": "Grouped locally: {n} groups (only your own words were used, nothing was sent).", "本机统计，没有用 AI；和 notes 里的「兴趣看板」是同一份数据": "Computed on this computer without AI; the same data as the interest dashboard note in notes", "权重 {0} · {1} 条": "weight {0} · {1} items", "权重 {0} × 和「{1}」相似 {2} =": "weight {0} × similarity to \"{1}\" {2} =", "权重高的方向排在上面。点开一条 +0.05，「多看这类」+0.15，「少看这类」−0.15（每条只算一次，可以改选），「不看这类」变成 0；很久不碰的方向每天往回落 2%。": "Directions with higher weight come first. Opening a story adds 0.05, \"More like this\" +0.15, \"Less like this\" −0.15 (once per story, you can change your choice), \"Hide this kind\" sets it to 0; directions you haven't touched for a long time drift back 2% a day.", "条": "items", "条 ›": "items ›", "条目索引": "Entry index", "来自 AI": "from AI", "查看同步状态": "View sync status", "查看同步设置说明": "View sync setup instructions", "查看虚构示例": "View an example", "查看配置": "Show config", "查询失败：{v}": "Query failed: {v}", "标签": "Tags", "标签必须是小写且不含空格，多个词用 - 连接": "Tags must be lowercase without spaces; join words with -", "标题不能为空": "The title can't be empty", "根据 {0} 的对话": "based on conversations from {0}", "根据你的兴趣，推荐开这几组：": "Based on your interests, we suggest turning on:", "根据评价改进兴趣": "Improve interests from your ratings", "格式检查": "Format check", "档案日期：{0} 至 {1}": "Archive dates: {0} to {1}", "检查了 {files_checked} 个文件：{summary}": "Checked {files_checked} files: {summary}", "检查新闻源能不能用": "Check whether the news sources work", "检查格式、数据库": "Check formats, database", "模型名": "Model name", "模型名要自己填": "Enter the model name yourself", "模型拒绝回答这个请求": "The model refused to answer this request", "模型输出 {attempts} 次都不合法：{problem}": "The model's output was invalid {attempts} times: {problem}", "欢迎使用 EIA": "Welcome to EIA", "正在下载 {0}：{1} {2}%": "Downloading {0}: {1} {2}%", "正在找……": "Looking…", "正常  {where}  0 条": "OK  {where}  0 items", "正常  {where}  {n} 条，最新一条 {age:.0f} 小时前{stale}": "OK  {where}  {n} items, newest {age:.0f} hours ago{stale}", "每一轮大约发 {chars} 字以上（模型不记得上一句，每次都要重新发）。": "Each round sends about {chars} characters or more (the model doesn't remember the last turn, so everything is sent again).", "每个平台有多少对话、你说了多少话。": "How many conversations each platform has and how much you said.", "每周的主动动作：点开、多看、有用、复制、剪藏、问了 AI。每行按自己最多的那周缩放，鼠标放上去看次数。": "Active actions per week: opened, more like this, useful, copied, clipped, asked AI. Each row is scaled to its own busiest week; hover to see the counts.", "每天": "Every day at", "每天挑出的新闻": "Daily news picks", "每天挑的（最近 7 天）": "Daily picks (last 7 days)", "每天自动运行": "Run daily", "每次生成都是一个新文件": "Each run creates a new file", "每组挑几段摘录发给 AI 起名字，发之前会告诉你发多少字。": "A few excerpts from each group are sent to the AI to name it; you'll see how many characters first.", "比如": "For example", "汽车": "Cars", "没写成：": "Not written: ", "没变": "no change", "没有匹配的对话。": "No matching conversations.", "没有匹配的文件。": "No matching files.", "没有可抓的源：headlines.feeds 是空的，按兴趣搜索也没有兴趣可搜（先确认兴趣清单）": "Nothing to fetch: headlines.feeds is empty and there are no interests to search (check your interest list first)", "没有开始，什么都没有发出。": "Not started; nothing was sent.", "没有找到": "Nothing found", "没有找到「{0}」。换个说法，或者少打几个字试试。": "Nothing found for \"{0}\". Try other words, or fewer of them.", "没有找到「没看懂」「什么意思」「为什么」这类话，换个时间范围试试": "Found nothing like \"don't get it\", \"what does this mean\" or \"why\"; try another range", "没有找到对话": "No conversations found", "没有找到这个 vault 的 {job} 定时任务": "No {job} scheduled task found for this vault", "没有消息。": "No messages.", "没有登记定时运行": "No scheduled run", "没有符合条件的消息。": "No matching messages.", "没有这个动作：{action}": "No such action: {action}", "没有这个地区：{region_code}": "No such region: {region_code}", "没有这个地址": "No such address", "没有这个操作": "No such action", "没有这个方向：{direction}": "No such direction: {direction}", "没有这个选项：{choice}": "No such option: {choice}", "没有这个页面": "No such page", "没有配置 llm.embed，不能生成向量": "llm.embed is not configured, so vectors can't be generated", "没有配置向量模型（新闻雷达默认需要）": "No embedding model configured (the news radar needs one by default)", "没点开": "not opened", "没用": "Not useful", "注意：.gitignore 里没有 .env": "Warning: .env is not in .gitignore", "测试": "test", "测试连接、问一句": "Test the connection, ask a question", "清空所有推荐记录？权重回到起点。（原记录会留一份备份）": "Clear all recommendation history? Weights go back to the start. (A backup of the old records is kept)", "清空推荐记录，回到起点": "Clear recommendation history and start over", "游戏": "Games", "源失败  {name}  {url}  {error}": "Source failed  {name}  {url}  {error}", "澳大利亚": "Australia", "点「有用」「没用」，以后会挑得更准。挑选在你的电脑上完成，不花钱。": "Click \"Useful\" or \"Not useful\" and future picks get better. Picking happens on your computer and costs nothing. ", "点一下开或关，马上保存（旧配置备份在 .eia\\config.yaml.bak）。同一家媒体的几个源只算一家。": "Click to turn on or off; saved right away (the old config is backed up in .eia\\config.yaml.bak). Several sources from one outlet count as one.", "点开": "Opened", "点开了": "opened", "点开看证据": "Click to see the evidence", "热榜是空的": "The hot list is empty", "环境变量 {key_env} 不存在或为空（{where}.api_key_env 指向它）。请设置这个环境变量，或写进 vault 根目录的 {ENV_FILE}": "Environment variable {key_env} doesn't exist or is empty ({where}.api_key_env points to it). Set it, or write it into {ENV_FILE} at the root of the vault", "环境变量名只能用字母、数字和下划线，例如 DEEPSEEK_API_KEY": "Environment variable names can only use letters, digits and underscores, e.g. DEEPSEEK_API_KEY", "现在": "now", "现在写": "Write now", "现在用来挑新闻的：": "Used to pick news now: ", "现在的状态": "Current status", "现在跑一次": "Run once now", "现在运行": "Run now", "理财": "Personal finance", "生成你的第一份画像": "Generate your first profile", "生成剪藏模板": "Generate the clipping template", "生成新的画像": "Generate a new profile", "用一句话解释什么是 RSS": "Explain RSS in one sentence", "用一组推荐的：国际新闻、科技、AI、科学，加上你所在地区的。以后在「管理 → 新闻雷达」里能改。": "Use a recommended set: world news, tech, AI, science, plus your region. You can change it later in Manage → News radar.", "用保存好的兴趣给最近 7 天的新闻打分，按分数分成几段，每段给你看几篇。从哪一段开始大多是你关心的，就点那一段的「从这里开始」。在你的电脑上算，不花钱。": "Scores the last 7 days of news against your saved interests, splits them into bands by score and shows you a few from each band. Click \"Start here\" on the band from which most stories are ones you care about. Computed on your computer, free.", "用向量模型（不勾就只能按用词相似度比，中英文同一件事会分成两条）": "Use an embedding model (otherwise only word overlap is compared, and the same story in Chinese and English becomes two)", "用哪个文件夹": "Which folder to use", "用推荐的一组": "Use the recommended set", "用记事本打开": "Open in Notepad", "用这个文件夹": "Use this folder", "画像": "Profile", "画像只看你跟 AI 的聊天，你的经历、成长、为什么做某个选择，往往是空的。让 AI 根据画像里空着的地方和你以前的回答出几个问题，你在 Obsidian 里回答（想聊什么、不想聊什么在 profile 文件夹的「访谈设置」里改）；已经变了的事（比如「已经搬家了」）写进 profile 文件夹里的「我的补充」。下次生成画像时都会用上。": "The profile only looks at your chats with AI, so your experiences, growth and why you made certain choices are often empty. Let the AI ask a few questions based on the empty spots in your profile and your earlier answers, and answer them in Obsidian (change what you do or don't want to talk about in \"Interview settings\" in the profile folder); write things that have changed (like \"I've moved\") in \"My additions\" in the profile folder. The next profile will use all of it.", "画像观察": "Profile observations", "画像里的兴趣会自动拿来挑新闻（标着「画像」，每次生成画像都会更新）。不想要哪个就点掉它；也可以自己点选别的方向和话题、点「改」改说明和关键词。保存前会先给你看改了什么。": "Interests from your profile are used to pick news automatically (marked \"Profile\" and updated each time a profile is generated). Click off any you don't want; you can also pick other directions and topics yourself, and click \"edit\" to change the description and keywords. You'll see what changed before saving.", "登记 / 更新": "Register / update", "登记到 Windows 的任务计划程序。到点时电脑关着，开机后会补跑；不会弹出窗口，也不需要管理员权限。": "Registers it with Windows Task Scheduler. If the computer is off at that time, it catches up after boot; no window pops up and no admin rights are needed.", "登记失败：{v}": "Registration failed: {v}", "登记好了，但启动失败：{v}": "Registered, but it failed to start: {v}", "直接调用": "Calls", "看全部 {0} 条 →": "See all {0} →", "看分段样例": "See band samples", "看到的大事": "Stories seen", "看我的画像 →": "See my profile →", "看看各家怎么报道": "See how each outlet covers it", "看看要发什么": "See what will be sent", "看看要发多少": "See how much will be sent", "看过后运行 eia interests accept 才会生效": "Nothing changes until you review it and run eia interests accept", "知乎、微博、抖音、头条经 NewsNow（第三方开源服务，可能断，地址可换成自己架的）；B站直接访问。": "Zhihu, Weibo, Douyin and Toutiao via NewsNow (a third-party open-source service that may go down; you can point it to your own); Bilibili is accessed directly.", "知识库": "Vault", "知识库共有 {0} 个对话": "{0} conversations in this vault", "知识库和同步状态": "Vault and sync status", "知识库在哪个文件夹": "Which folder is your vault", "知识库放在哪": "Where your vault lives", "知道了": "Got it", "确定把第 1 步列出的内容发给文本模型吗？": "Send what step 1 listed to the text model?", "确定重建数据库吗？抓到的报道、向量和画像观察都会清掉，下次运行时重新抓、重新分析。": "Rebuild the database? Fetched stories, vectors and profile observations will be cleared, then fetched and analyzed again on the next run.", "确认保存": "Confirm and save", "确认发送": "Confirm and send", "确认的话加上 --yes 再运行一次": "To confirm, run it again with --yes", "确认的话加上 --yes 再运行一次；不加就到此为止。": "To confirm, run it again with --yes; otherwise it stops here.", "确认的话加上 --yes 再运行一次；不加就到此为止，什么都没有发出。": "To confirm, run it again with --yes; otherwise it stops here and nothing is sent.", "科学": "Science", "科技": "Tech", "秒": "s", "空": "empty", "端口 {port} 用不了（{v}）：{why}。换一个端口（--port），插件设置里也改成同一个": "Port {port} is unavailable ({v}): {why}. Use another port (--port) and set the same one in the extension", "端口 {port} 用不了（被占用或被系统保留），换成了 {actual}": "Port {port} is unavailable (in use or reserved by the system), switched to {actual}", "笔记": "Note", "第 1 步": "Step 1", "第 1 步只在本机整理你说过的话，告诉你要发多少字、发给哪个服务，什么都不发。确认后第 2 步才发给你配置的文本模型，可能要几分钟。分析过、内容没变的对话不会重复发送。每次生成一个新文件，旧的不会被覆盖。": "Step 1 only sorts what you said on this computer and tells you how many characters will be sent and to which service; nothing is sent. Only after you confirm does step 2 send it to your configured text model, which can take a few minutes. Conversations already analyzed and unchanged aren't sent again. Each run creates a new file; old ones are never overwritten.", "第 1 步：本机归组": "Step 1: group locally", "第 1 步：看看要发多少": "Step 1: see how much will be sent", "第 2 步": "Step 2", "第 2 步要把 {n} 个对话、{send_chars} 字发给 {model}（{service}）；第 3 步只发第 2 步得到的观察和原话摘录。": "Step 2 sends {n} conversations, {send_chars} characters, to {model} ({service}); step 3 only sends the observations and quotes from step 2.", "第 2 步要把 {n} 个对话的片段、{send_chars} 字发给 {model}（{service}）。片段包括你卡住时说的话，和它前后 AI 回答的各 500 字；第 3 步只发概念名。": "Step 2 sends excerpts of {n} conversations, {send_chars} characters, to {model} ({service}). Excerpts include what you said when stuck and up to 500 characters of AI answer before and after; step 3 only sends concept names.", "第 2 步：确认发送并生成": "Step 2: confirm, send and generate", "第 2 步：确认发送并生成草稿": "Step 2: confirm, send and generate the draft", "第 {0} 处，共 {1} 处": "Match {0} of {1}", "第一次保存，{0} 个话题": "First save, {0} topics", "第一次看？这样读：": "First time? Read it like this: ", "等": " and more", "简体中文": "Simplified Chinese", "算不出 {until} 往前 {months} 个月的日期": "Can't compute the date {months} months before {until}", "管理": "Manage", "篇": "stories", "类型": "Type", "粘贴 API key（只写进这个 vault 的 .env，页面不会再显示它）": "Paste the API key (only written into this vault's .env; the page never shows it again)", "索引已更新：新增 {added}，修改 {changed}，删除 {removed}，未变 {unchanged}": "Index updated: added {added}, changed {changed}, removed {removed}, unchanged {unchanged}", "繁体中文": "Traditional Chinese", "约 1.2 GB": "about 1.2 GB", "统计": "Stats", "缓存里的原话来源不认识：{value!r}": "Unknown quote source in the cache: {value!r}", "缓存里的类别不认识：{value!r}": "Unknown category in the cache: {value!r}", "缓存里的观察类型不认识：{value!r}": "Unknown observation type in the cache: {value!r}", "编程": "Programming", "缺少 AI 功能需要的依赖（{name}）。请运行 pip install -e \".[llm]\"": "AI features need a missing dependency ({name}). Run pip install -e \".[llm]\"", "缺少 frontmatter（文件必须以 --- 开头的字段块开始）": "Missing frontmatter (the file must start with a block of fields between ---)", "缺少 frontmatter，无法修改字段": "Missing frontmatter, so fields can't be changed", "缺少 {where}.api_base：openai_compatible 必须写明发给哪个地址，例如 https://api.openai.com/v1、https://api.deepseek.com、http://127.0.0.1:11434/v1": "Missing {where}.api_base: openai_compatible needs the address to send to, e.g. https://api.openai.com/v1, https://api.deepseek.com, http://127.0.0.1:11434/v1", "缺少 {where}.api_key_env（key 所在的环境变量名，如 ANTHROPIC_API_KEY）": "Missing {where}.api_key_env (the environment variable that holds the key, e.g. ANTHROPIC_API_KEY)", "缺少 {where}.model（该服务里的模型名）": "Missing {where}.model (the model name at that service)", "缺少 {where}.provider（可选：{v}）": "Missing {where}.provider (choices: {v})", "缺少新闻雷达需要的依赖 feedparser。请运行 pip install -e \".[news]\"": "The news radar needs feedparser, which is missing. Run pip install -e \".[news]\"", "缺少是哪条大事": "Which story is missing", "网站地址或 RSS 地址，例如 theverge.com": "Website or RSS address, e.g. theverge.com", "美国": "United States", "美食": "Food", "聊天已经结束了": "The chat has ended", "聊天记录存成普通文件，用记事本都能打开。只有你点了「确认发送」，才会把内容发给 AI。": "Chats are saved as plain files that any text editor can open. Nothing is sent to an AI until you click \"Confirm and send\".", "聊聊": "Chat", "能搜索的聊天记录": "Searchable chat history", "自己加一个": "Add your own", "自己加一个方向": "Add a direction of your own", "自己加一个话题": "Add a topic of your own", "自己加的": "Added by you", "至少几家媒体在报才算大事": "At least how many outlets make a big story", "至少留一个新闻源": "Keep at least one news source", "至少要选「相关 / 不相关」、打几颗星或写一句理由中的一种": "Choose at least one of: relevant / not relevant, a star rating, or a reason", "至少选一个新闻源": "Pick at least one news source", "英国": "United Kingdom", "英文关键词自动用英文搜。搜哪个地区、开哪些新闻源，在「管理 → 新闻雷达 → 新闻源」里改。": "English keywords are searched in English. Change the region and news sources in Manage → News radar → News sources.", "范围 {since} ~ {until}：{n} 个对话，你的材料 {chars} 字（只有你写的、笔记和贴回的 AI 回答；代码、报错、附件不发）。": "Range {since} ~ {until}: {n} conversations, {chars} characters of your material (only what you wrote, your notes and AI answers you pasted back; code, errors and attachments are not sent).", "范围 {span}：{n} 个对话里有 {moments} 处「没看懂 / 什么意思 / 为什么」（只看你自己写的，贴回的 AI 回答、代码、报错不算）。": "Range {span}: {moments} moments of \"don't get it / what does this mean / why\" in {n} conversations (only your own words; pasted AI answers, code and errors don't count).", "草稿里一项都没勾，没有改动配置": "Nothing is ticked in the draft, so the config wasn't changed", "补上聊天里没有的": "Fill in what your chats don't show", "被 Windows 保留了（查看：netsh interface ipv4 show excludedportrange protocol=tcp）": "reserved by Windows (check with: netsh interface ipv4 show excludedportrange protocol=tcp)", "要保存的改动": "Changes to save", "要写 {n} 条，会发给文本模型的内容：": "{n} to write; this is what will be sent to the text model:", "要把「{stem}」的结论、访谈设置": "This sends the conclusions of \"{stem}\", the interview settings", "要把兴趣清单和 {feedback} 条评价（报道标题、你写的理由）共 {chars} 字发给 {model}（{service}）。": "The interest list and {feedback} ratings (story titles and your reasons), {chars} characters in total, will be sent to {model} ({service}).", "要把画像「兴趣」一章的结论（{topics} 个兴趣、{chars} 字；没有对话原文、证据原话和「关于我」）发给 {model}（{service}）。": "The conclusions of the profile's \"Interests\" chapter ({topics} interests, {chars} characters; no conversation text, quotes or \"About me\") will be sent to {model} ({service}).", "要点：{counts}": "Points: {counts}", "警告": "Warning", "让 AI 把画像里的兴趣整理好": "Let the AI organize the interests in your profile", "记下了": "Recorded", "记忆里写成「你喜欢……」「你总是……」这类描述人的句子、被去掉的 {memory_traits} 条（记忆只写事实）": "{memory_traits} removed from Memory for describing you as a person (\"you like…\", \"you always…\"); Memory only records facts", "设置": "Settings", "设置 AI": "Set up AI", "证据不够、被去掉的 {unsupported} 条": "{unsupported} removed for lack of evidence", "评价": "Ratings", "评价有用": "Rated useful", "试试搜索": "Try searching", "说明：这个话题的新闻会讲什么，带几个例子更准": "Description: what news on this topic is about; a few examples make it more accurate", "说的和看的对不上": "What you say vs. what you read", "请先打开知识库（在「管理 → 知识库」里选）": "Open a vault first (Manage → Vault)", "请填一个文件夹": "Please enter a folder", "请填写导出文件的路径": "Please enter the path of the export file", "请填写模型名": "Please enter the model name", "请填写要搜的关键词": "Please enter the keywords to search", "请求不对": "Bad request", "请输入问题": "Please type a question", "读不了这条大事：{exc}": "Couldn't read this story: {exc}", "读书": "Books", "读了": "read", "读了（分钟）": "Read (minutes)", "读取": "Load", "读官方导出的 zip，不用解压。先用“预览”看会新建多少，再真的导入。重复导入只更新，不会重复，你加的标签和笔记会保留。": "Reads the official export zip, no need to unzip. Use \"Preview\" first to see how many will be created, then import for real. Importing again only updates, never duplicates, and keeps the tags and notes you added.", "调用 Claude 出错：{__name__}：{v}": "Error calling Claude: {__name__}: {v}", "调用 {name} 出错：{__name__}：{v}": "Error calling {name}: {__name__}: {v}", "财经": "Finance", "贴回的 AI 回答": "AI answer pasted back", "跑步": "Running", "跳过  {path}  {reason}": "Skipped  {path}  {reason}", "跳过  {path}（已经有同名文件，不是 eia 放的）": "Skipped  {path} (a file with that name already exists and wasn't placed by eia)", "跳过  {rel}：{why}": "Skipped  {rel}: {why}", "跳过  {skipped}": "Skipped  {skipped}", "跳过  {v}  {reason}": "Skipped  {v}  {reason}", "跳过 {skipped_files} 个读不了的对话文件（用 eia chats dump 查看原因）": "Skipped {skipped_files} conversation files that couldn't be read (see why with eia chats dump)", "跳过 {skipped} 个读不了的对话文件（用 eia chats dump 查看原因）": "Skipped {skipped} conversation files that couldn't be read (see why with eia chats dump)", "跳过：": "Skipped: ", "轻松为主，加几个深一点的": "Mostly easy, plus a few deeper ones", "输入要找的词，回车。比如：链表、递归、搬家": "Type what you're looking for and press Enter. e.g. linked list, recursion, moving", "运行、每天自动运行": "Run, or run daily", "运行中……有的操作要几分钟，请别关掉页面。": "Running… some actions take a few minutes, please keep this page open.", "运行新闻雷达": "Run the news radar", "运行记录": "Run log", "返回搜索结果": "Back to search results", "返回的 JSON 格式不认识": "Unknown JSON format", "返回的不是 JSON：{__name__}": "Didn't return JSON: {__name__}", "还差一步：": "One more step: ", "还有 {0} 个，请用搜索缩小范围。": "{0} more, narrow it down with search.", "还没填 key": "no key yet", "还没想好": "Not sure yet", "还没打开知识库": "No vault open yet", "还没有": "Not yet", "还没有。点开大事、点「多看这类」「少看这类」，这里会记下来。": "Nothing yet. Open stories or click \"More like this\" / \"Less like this\" and it will be recorded here.", "还没有任何评价。先在今日兴趣里给几篇报道评价，再来提炼": "No ratings yet. Rate a few stories in today's picks first, then come back", "还没有保存过兴趣清单。": "The interest list hasn't been saved yet.", "还没有兴趣。生成一次画像，画像里的兴趣就会自动拿来挑新闻。": "No interests yet. Generate a profile once and its interests will be used to pick news automatically.", "还没有兴趣建议，先运行 eia interests suggest --yes": "No interest suggestions yet, run eia interests suggest --yes first", "还没有兴趣方向。": "No interest directions yet.", "还没有兴趣清单，所以还挑不了。": "No interest list yet, so nothing can be picked.", "还没有兴趣草稿，先运行 eia interests draft": "No interest draft yet, run eia interests draft first", "还没有兴趣：先生成画像（eia profile run --yes），画像里的兴趣会自动拿来挑新闻；也可以在试用台的兴趣清单里自己选": "No interests yet: generate a profile first (eia profile run --yes) and its interests will be used to pick news; or choose them yourself in the app's interest list", "还没有发现对不上的地方。": "No mismatches found yet.", "还没有同步过。装好插件、运行 eia sync serve 后，插件每天会同步一次": "Not synced yet. Once the extension is installed and eia sync serve is running, it syncs once a day", "还没有大事。到「管理 → 新闻雷达」运行一次，或者设置每天自动运行。": "No stories yet. Run it once under \"Manage → News radar\", or set it to run every day.", "还没有导入对话，以后在「管理 → 导入对话」里也能导。": "No conversations imported yet; you can do it later in Manage → Import conversations.", "还没有摘要": "No summary yet", "还没有每天挑的。": "No daily picks yet.", "还没有画像。": "No profile yet.", "还没有画像。先运行 eia profile run --yes 生成一份，再来出访谈问题": "No profile yet. Run eia profile run --yes to generate one, then come back for interview questions", "还没有画像。用右边的「生成新的画像」生成第一份：先看要发多少字，你确认后才发送。": "No profile yet. Use \"Generate a new profile\" on the right for your first one: you'll see how many characters will be sent, and nothing goes out until you confirm.", "还没有登记任何定时任务。用 eia schedule install headlines --vault <路径> 登记": "No scheduled tasks yet. Register one with eia schedule install headlines --vault <path>", "还没有知识库？新建一个": "No vault yet? Create one", "还没有记下还不清楚的地方。生成画像（eia profile run --yes）时会记下。": "No unclear points recorded yet. They're recorded when a profile is generated (eia profile run --yes).", "还没有评价。": "No ratings yet.", "还没设置": "not set up", "还没配新闻源": "No news sources yet", "还没配新闻源。可以先用一组推荐的：国际新闻、科技、AI、科学，加上你所在地区的。": "No news sources yet. You can start with a recommended set: world news, tech, AI, science, plus your region.", "还没配新闻源：先点「用推荐的一组」": "No news sources yet: click \"Use the recommended set\" first", "还没问过": "not asked yet", "这不是同一件事": "Not the same story", "这个 vault 的 .env 里已有的 key：": "Keys already in this vault's .env: ", "这个 vault 里还没有对话。去“导入”标签页导入一份导出文件。": "No conversations in this vault yet. Go to the \"Import\" tab to import an export file.", "这个对话已经存在：{name}": "This conversation already exists: {name}", "这个对话读不了：{exc}": "Couldn't read this conversation: {exc}", "这个文件夹还不是知识库（里面没有 config.yaml）。可以用下面的「新建」。": "This folder isn't a vault yet (there's no config.yaml in it). You can use \"Create\" below.", "这个服务不需要 key": "This service doesn't need a key", "这个源已经在用了": "This source is already in use", "这个系统还不支持自动启动（只做了 Windows）。可以把下面这条命令加进系统的开机启动：\n  {executable} -m eia sync serve --vault \"{v}\" --port {port}": "Autostart isn't supported on this system yet (only Windows). You can add this command to your system's startup:\n  {executable} -m eia sync serve --vault \"{v}\" --port {port}", "这个网站没有提供 RSS，没法自动抓。": "This site doesn't offer RSS, so it can't be fetched automatically.", "这些": "these", "这台电脑上的 SQLite 不支持全文搜索（需要 3.34 以上），搜索不可用": "SQLite on this computer doesn't support full-text search (needs 3.34 or later), so search is unavailable", "这条已经写过了，也没有新进展": "This one is already written and has no new developments", "这条没有按标题并过别的报道，不用拆": "This one hasn't merged other stories by title, nothing to split", "这次新的": "What's new", "这次没有回答任何问题，什么都没存。": "No questions were answered this time, so nothing was saved.", "这次聊天会把画像的结论、访谈设置": "This chat sends the profile's conclusions, the interview settings", "这次聊天已经结束了（或者试用台重启过），点「开始聊聊」重新开始": "This chat has ended (or the app restarted). Click \"Start chatting\" to begin again", "连不上 Claude 或超时：{v}": "Can't reach Claude or it timed out: {v}", "连不上 eia，看看它的窗口还开着没有": "can't reach eia; check that its window is still open", "连不上 eia：{0}。启动它的那个命令窗口还开着吗？": "Can't reach eia: {0}. Is the command window that started it still open?", "连不上 {name} 或超时：{v}": "Can't reach {name} or it timed out: {v}", "连不上：{reason}": "Can't connect: {reason}", "连接一个 AI 服务": "Connect an AI service", "连通测试": "Connection test", "追问到原理才停": "keeps asking until the principle is clear", "退出码": "exit code", "选一个文件夹当知识库": "Pick a folder as your vault", "选择文件": "choose a file", "选择文件夹": "Choose folder", "逐个检查 Markdown 文件的字段是否合规。只读，不改文件。": "Checks the fields of every Markdown file. Read-only, changes nothing.", "通义千问": "Qwen (Tongyi Qianwen)", "避开了你说过不像你的 {rejected} 条结论": "Avoided {rejected} conclusions you said weren't you", "那周：{0} 次": "that week: {0} times", "部分对话未同步": "Some conversations did not sync", "都不填 = 最近 3 个月": "Leave both empty = last 3 months", "配置文件": "Config file", "配置文件最外层必须是 键: 值 的形式，没有保存": "The top level of the config file must be key: value pairs; not saved", "重建数据库": "Rebuild database", "重新读取": "Reload", "错误": "Error", "长时间没有新报告时，请到浏览器插件查看当前状态。": "If reports stop appearing, check the browser extension for the current status.", "门槛应该在 0 到 1 之间": "The threshold should be between 0 and 1", "门槛改成了 {0}，下次挑新闻起生效。": "Threshold changed to {0}; it applies from the next pick.", "问了 AI": "asked AI", "问过了（{v}）": "asked ({v})", "问：{question}": "Q: {question}", "附件": "Attachment", "随便问一句": "Ask anything", "随时可以点下面的按钮换话题、跳过或结束。": "You can change the topic, skip or stop with the buttons below at any time.", "随时可以说「换个话题」「不想聊这个」「还没想好」「先到这」。": "You can say \"change the topic\", \"I'd rather not talk about this\", \"not sure yet\" or \"that's enough\" at any time.", "雷达用“向量模型”判断两篇报道讲的是不是同一件事。推荐本地 Ollama 的 bge-m3：不花钱、新闻不出电脑、中英文都能比。": "The radar uses an \"embedding model\" to tell whether two stories are about the same thing. Recommended: bge-m3 on local Ollama, free, news never leaves your computer, and it compares across Chinese and English.", "需要在 llm.embed 配置向量模型（例如本机 Ollama 的 bge-m3）": "An embedding model is needed in llm.embed (for example bge-m3 on local Ollama)", "需要在 llm.embed 配置向量模型（例如本机 Ollama 的 bge-m3）：{exc}": "An embedding model is needed in llm.embed (for example bge-m3 on local Ollama): {exc}", "需要重新登录": "Sign in again", "音乐": "Music", "项目 exports\\ 里的文件：": "Files in the project's exports\\: ", "预览（不写文件）": "Preview (writes nothing)", "香港": "Hong Kong", "马来西亚": "Malaysia", "高级（一般用不到）": "Advanced (rarely needed)", "（.env 已被 .gitignore 排除，不会进 Git）": " (.env is excluded by .gitignore and won't go into Git)", "（{0} {1}）": " ({0} {1})", "（{0}）": " ({0})", "（{n} 条，jsonl 输出已解析成下面的列表）": "({n} records; the jsonl output was parsed into the list below)", "（只显示名字）": " (names only)", "（只选方向）": " (direction only)", "（官方默认地址）": "(official default address)", "（已经聊了不少了，想结束就说「先到这」）": "(We've talked quite a bit; say \"that's enough\" whenever you want to stop)", "（改）": "(change)", "（最多显示 100 条）": " (showing at most 100)", "（未知平台）": "(unknown platform)", "（根目录）": "(root folder)", "（现在 {0}）": " (now {0})", "（跳过）": "(skipped)", "（配好本机向量模型后会按兴趣分组）": " (stories are grouped by interest once a local embedding model is set up)", "（预览，未写入）": "(preview, nothing written) ", "，": ", ", "，以及你这次说的话，发给 {0}（{1}）。不发你的聊天记录。每一轮大约发 {2} 字以上。深度：{3}（在「访谈设置」里改）。": ", and what you say this time, to {0} ({1}). Your chat history is not sent. Each round sends about {2} characters or more. Depth: {3} (change it in \"Interview settings\").", "，以及你这次说的话，发给 {model}（{service}）。不发你的聊天记录。": ", and what you say this time, to {model} ({service}). Your chat history is not sent.", "，会自动认出是哪家，可以一次拖几个。\n    还没有导出包：ChatGPT 在「设置 → 数据控制 → 导出数据」，Claude 在「设置 → 隐私 → 导出数据」，收到邮件后下载；Gemini 用浏览器插件导出。": "; eia recognizes which service each is from, and you can drop several at once.\n    No export yet: in ChatGPT go to Settings → Data controls → Export data, in Claude go to Settings → Privacy → Export data, then download it from the email; export Gemini with the browser extension.", "，可用的向量模型：": ", embedding models available: ", "，就是以后各模块用 AI 的方式。会花一点点钱。": " directly, the same way every module uses AI. Costs a tiny bit.", "，按「不要」排除了 {0} 篇": ", {0} excluded by \"exclude\"", "，按你的评价排除了 {0} 篇": ", {0} excluded by your ratings", "，显示前 {0} 条": ", showing the first {0}", "，每一句都附上你的原话，能核对。": ", and every line comes with your own words, so you can check it.", "，超过 7 天没更新": ", not updated for over 7 days", "，这 4 周主动动作 {0} 次": ", {0} active actions in these 4 weeks", "：": ": ", "：不看这类": ": hidden", "：勾「不像我」、加自己的笔记都在那里做。": ": tick \"not me\" and add your own notes there.", "：有用 {0}，没用": ": useful {0}, not useful", "：权重 {0}，7 天": ": weight {0}, 7 days", "；": "; ", "；少于 3 个字是逐条比对的": "; under 3 characters is matched one by one"};
const LANG = (() => {
  const vault = window.EIA_LANG || null;  // 默认知识库的 config.yaml 写了就听它的
  if (vault) return vault;
  const saved = store("eia.lang");
  if (saved === "zh" || saved === "en") return saved;
  return /^zh/i.test(navigator.language || "") ? "zh" : "en";
})();
document.documentElement.lang = LANG === "zh" ? "zh-CN" : "en";
function tr(text, ...args) {
  const t = LANG === "zh" ? text : (EN[text] ?? text);
  return args.length ? t.replace(/\{(\d+)\}/g, (m, i) => String(args[i] ?? m)) : t;
}
// 命令输出里的一句（钥匙和 Python 里的 tr() 一样）→ 正则；{名字} 换成通配，第一个通配可以取出来
function trRe(key) {
  const text = LANG === "zh" ? key : (EN[key] ?? key);
  const parts = text.split(/\{\w*(?:[:!][^{}]*)?\}/).map((x) => x.replace(/[.*+?^${}()|[\]\\]/g, "\\$&"));
  return new RegExp(parts.join("(\\S.*?)"));
}
const trKey = (text) => text;  // 只登记钥匙：值是程序里的数据（例如来源「画像」），显示时再 tr()
function translatePage(root = document.body) {
  if (LANG === "zh") return;
  const look = (v) => EN[v.replace(/\s+/g, " ").trim()];
  const walker = document.createTreeWalker(root, NodeFilter.SHOW_TEXT);
  for (let n = walker.nextNode(); n; n = walker.nextNode()) {
    if (n.parentElement && /^(SCRIPT|STYLE)$/.test(n.parentElement.tagName)) continue;
    const hit = look(n.nodeValue);
    if (hit) n.nodeValue = n.nodeValue.match(/^\s*/)[0] + hit + n.nodeValue.match(/\s*$/)[0];
  }
  for (const el of root.querySelectorAll("[placeholder],[title],[aria-label]"))
    for (const a of ["placeholder", "title", "aria-label"]) { const v = el.getAttribute(a); const hit = v && look(v); if (hit) el.setAttribute(a, hit); }
  const title = look(document.title); if (title) document.title = title;
}
translatePage();
async function switchLanguage() {
  const next = LANG === "zh" ? "en" : "zh";
  store("eia.lang", next);
  if (!window.EIA_DEMO) await api("set_language", { language: next });
  if (window.EIA_DEMO) { window.EIA_DEMO.switchLanguage(next); return; }
  location.reload();
}
const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));

function store(key, value) { try { if (value === undefined) return localStorage.getItem(key); localStorage.setItem(key, value); } catch { return null; } }
function recent() { try { return JSON.parse(store("eia.recent") || "[]"); } catch { return []; } }

async function api(action, params = {}) {
  if (window.EIA_DEMO) return window.EIA_DEMO.call(action, params);  // 网上的演示：数据是虚构的，见 scripts/build_demo.py
  const res = await fetch("/api", {
    method: "POST",
    headers: { "Content-Type": "application/json", "X-Playground-Token": TOKEN, "X-Eia-Lang": LANG },
    body: JSON.stringify({ action, params: { vault: $("#vault").value.trim(), ...params } }),
  });
  return res.json();
}

function terminal(target, r) {
  const box = document.querySelector(`[data-out="${target}"]`);
  if (!box) return;
  if (r.error) { box.innerHTML = `<div class="out fail"><pre><span class="err">${esc(r.error)}</span></pre></div>`; return; }
  const ok = r.exit_code === 0;
  const text = (r.stdout || "").trim() || (ok ? tr("完成。") : "");
  box.innerHTML = `<div class="out ${ok ? "good" : "fail"}"><pre>${esc(text)}${r.stderr ? `\n<span class="err">${esc(r.stderr.trim())}</span>` : ""}</pre>
    <details><summary>${tr("技术细节")}</summary><code>$ ${esc(r.command)}</code> · ${ok ? tr("成功") : `${tr("退出码")} ${r.exit_code}`} ${tr("· {0} 秒", r.seconds)}</details></div>`;
}

// ---------- 聊聊 ----------
let chatSession = "";
const DEPTH_NAMES = { light: tr("只问轻松的"), mixed: tr("轻松为主，加几个深一点的"), deep: tr("多问深的") };

function chatBubble(cls, html) {
  const log = $("#chatLog");
  log.hidden = false;
  log.insertAdjacentHTML("beforeend", `<div class="b ${cls}">${html}</div>`);
  log.scrollTop = log.scrollHeight;
}

function chatShow(r) {
  if (r.error) { chatBubble("note", esc(r.error)); return; }
  chatSession = r.session;
  if (r.question) {
    chatBubble("it", `${r.said ? esc(r.said) : ""}<span class="q">${esc(r.question)}</span>`);
    if (r.wrap_hint) chatBubble("note", tr("已经聊了不少了，想结束就点「先到这」"));
    $("#chatInput").hidden = false;
    $("#chatText").focus();
  } else {
    chatBubble("it", esc(r.said));
    chatBubble("note", r.saved ? `${tr("已存 {0}，下次生成画像时会用上", esc(r.saved))}` : tr("这次没有回答任何问题，什么都没存。"));
    $("#chatInput").hidden = true;
    chatSession = "";
    $("#chatPlanBtn").disabled = false;
  }
}

async function chatSay(text) {
  if (!chatSession) return;
  chatBubble("me", esc(text || tr("（跳过）")));
  $("#chatText").value = "";
  for (const b of document.querySelectorAll("#chatInput button")) b.disabled = true;
  try { chatShow(await api("chat_answer", { session: chatSession, text })); }
  finally { for (const b of document.querySelectorAll("#chatInput button")) b.disabled = false; }
}

$("#chatPlanBtn").addEventListener("click", async () => {
  const r = await api("chat_plan");
  if (r.error) { $("#chatConsent").hidden = false; $("#chatConsentText").textContent = r.error; $("#chatStartBtn").hidden = true; return; }
  $("#chatStartBtn").hidden = false;
  $("#chatConsentText").textContent = `${tr("这次聊天会把画像的结论、访谈设置")}${r.answers ? `${tr("、你以前写的 {0} 条访谈回答", r.answers)}` : ""}${tr("，以及你这次说的话，发给 {0}（{1}）。不发你的聊天记录。每一轮大约发 {2} 字以上。深度：{3}（在「访谈设置」里改）。", r.model, r.service, r.chars, DEPTH_NAMES[r.depth] || r.depth)}`;
  $("#chatConsent").hidden = false;
});

$("#chatStartBtn").addEventListener("click", async () => {
  $("#chatConsent").hidden = true;
  $("#chatPlanBtn").disabled = true;
  $("#chatLog").innerHTML = "";
  chatBubble("note", tr("随时可以点下面的按钮换话题、跳过或结束。"));
  chatShow(await api("chat_start"));
  if (!chatSession) $("#chatPlanBtn").disabled = false;
});

$("#chatSend").addEventListener("click", () => chatSay($("#chatText").value.trim()));
$("#chatText").addEventListener("keydown", (e) => {
  if (e.key === "Enter" && !e.shiftKey && !e.isComposing) { e.preventDefault(); chatSay($("#chatText").value.trim()); }
});
for (const b of document.querySelectorAll("[data-say]")) b.addEventListener("click", () => chatSay(b.dataset.say));

const params = {
  init: () => ({ vault: $("#initPath").value.trim() }),
  import: () => ({ platform: $("#impPlatform").value, path: $("#impPath").value.trim(), dry_run: $("#impDry").checked, include_thinking: $("#impThinking").checked }),
  chats_dump: () => ({ only_me: $("#onlyMe").checked, no_notes: $("#noNotes").checked, own_only: $("#ownOnly").checked, platform: $("#platform").value, since: $("#since").value, until: $("#until").value, q: $("#q").value, limit: 200 }),
  profile_plan: () => ({ since: $("#pfSince").value, until: $("#pfUntil").value }),
  profile_run: () => ({ since: $("#pfSince").value, until: $("#pfUntil").value }),
  headlines_run: () => ({ dry_run: $("#hlDry").checked }),
  schedule_install: () => ({ at: $("#schedAt").value }),
  llm_ask: () => ({ prompt: $("#prompt").value }),
};

const after = {
  chats_dump(r) {
    const list = $("#dumpList");
    if (r.error || !r.records) { list.innerHTML = ""; return; }
    if (!r.records.length) { list.innerHTML = `<div class="empty">${tr("没有符合条件的消息。")}</div>`; return; }
    const who = { user: tr("我"), assistant: "AI", note: tr("我的笔记") };
    list.innerHTML = `<p class="hint">${tr("共 {0} 条", r.total)}${r.total > r.records.length ? `${tr("，显示前 {0} 条", r.records.length)}` : ""}</p>` +
      r.records.map((m) => `<div class="msg ${m.role}"><div class="who">${who[m.role] || m.role} · ${esc(m.time ? m.time.slice(0, 16).replace("T", " ") : tr("无时间"))} · <span class="chip">${esc(m.platform)}</span>${esc(m.title)}</div><div class="text">${esc(m.text)}</div></div>`).join("");
  },
  headlines_run() { run("headlines_list"); refreshHome(); },
  profile_plan(r) { $("#pfRunBtn").disabled = !(r.exit_code === 0 && trRe("第 2 步要把 {n} 个对话、{send_chars} 字发给 {model}（{service}）；第 3 步只发第 2 步得到的观察和原话摘录。").test(r.stdout)); },
  profile_ask_plan(r) { $("#pfAskBtn").disabled = !(r.exit_code === 0 && trRe("共 {chars} 字发给 {model}（{service}）出访谈问题。不发你的对话和原话。").test(r.stdout)); },
  profile_ask(r) { $("#pfAskBtn").disabled = true; },
  profile_run(r) {
    $("#pfRunBtn").disabled = true;
    if (r.exit_code === 0) { const m = r.stdout.match(trRe("已写画像  {v}")); loadProfiles(m ? m[1] : ""); refreshHome(); }
  },
  schedule_install() { run("schedule_status"); },
  digest_picks(r) { drawPicks(r); },
  digest_run() { run("digest_picks"); },
  interests_plan(r) { $("#nameBtn").disabled = !(r.exit_code === 0 && trRe("下一步要把 {excerpt_count} 段摘录、共 {excerpt_chars} 字发给 {model}（{service}）起名。").test(r.stdout)); },
  interests_name(r) { $("#nameBtn").disabled = true; if (r.exit_code === 0) loadInterests(); },
  interests_learn_plan(r) { $("#learnBtn").disabled = !(r.exit_code === 0 && trRe("要把兴趣清单和 {feedback} 条评价（报道标题、你写的理由）共 {chars} 字发给 {model}（{service}）。").test(r.stdout)); },
  interests_suggest_plan(r) { $("#suggestBtn").disabled = !(r.exit_code === 0 && trRe("要把画像「兴趣」一章的结论（{topics} 个兴趣、{chars} 字；没有对话原文、证据原话和「关于我」）发给 {model}（{service}）。").test(r.stdout)); },
  interests_suggest(r) { $("#suggestBtn").disabled = true; if (r.exit_code === 0) loadInterests(); },
  interests_learn(r) { $("#learnBtn").disabled = true; if (r.exit_code === 0) loadInterests(); },
  schedule_remove() { run("schedule_status"); },
  schedule_run_now() { run("schedule_status"); run("headlines_list"); },
  import(r) { if (!$("#impDry").checked && r.exit_code === 0) { refreshHome(); loadArchive("#importArchive"); } },
  init(r) { if (r.exit_code === 0) { $("#vault").value = $("#initPath").value.trim(); useVault(); } },
  headlines_list(r) {
    if (r.error) { $("#hlList").innerHTML = `<div class="empty bad">${esc(r.error)}</div>`; return; }
    hlData = r;
    drawHeadlines();
  },
  llm_ask(r) {
    $("#answer").innerHTML = r.error ? `<div class="answer bad">${esc(r.error)}</div>` : `<div class="answer">${esc(r.answer)}</div><p class="hint">${r.seconds} ${tr("秒")}</p>`;
  },
};

async function run(action, button) {
  if (button) button.disabled = true;
  const out = document.querySelector(`[data-out="${action}"]`);
  if (out) out.innerHTML = `<div class="out"><span class="running">${tr("运行中……有的操作要几分钟，请别关掉页面。")}</span></div>`;
  try {
    const r = await api(action, params[action] ? params[action]() : {});
    if (r.command || r.error) terminal(action, r);
    if (after[action]) after[action](r);
  } catch (err) {
    if (out) out.innerHTML = `<div class="out fail"><pre class="err">${tr("连不上 eia：{0}。启动它的那个命令窗口还开着吗？", esc(err))}</pre></div>`;
  } finally { if (button) button.disabled = false; }
}

function stat(k, v, s = "", cls = "") { return `<div class="stat"><div class="k">${k}</div><div class="v ${cls}">${v}</div><div class="s">${s}</div></div>`; }

// ---------- 今天 ----------
let hlData = { classified: false, groups: [], explore: null, weights: [], recent: [], note: "", daily: [] }, hlExpanded = false;

async function refreshHome() {
  const vault = $("#vault").value.trim();
  $("#vaultName").textContent = vault ? vault.split(/[\\/]/).filter(Boolean).pop() : tr("还没打开知识库");
  const r = vault ? await api("info") : { is_vault: false };
  if (vault !== $("#vault").value.trim()) return;
  const ready = !r.error && r.is_vault;
  const chats = ready ? r.counts.chats : 0;
  const hasProfile = ready && !!r.profile;
  $("#youStrip").hidden = !hasProfile;
  if (hasProfile) $("#youLabels").textContent = r.profile.labels.join("  ·  ") || r.profile.title;

  const steps = [
    { done: ready, title: tr("选一个文件夹当知识库"), text: tr("所有东西都会放在这个文件夹里。已经有了就填它的路径；没有就新建一个空的。"), btn: tr("选择文件夹"), go: () => showManage("vault") },
    { done: chats > 0, title: tr("导入你的 AI 聊天记录"), text: tr("先在 ChatGPT 等网站的设置里申请「导出数据」，收到压缩包后选中它就行，不用解压。"), btn: tr("导入对话"), go: () => showManage("import") },
    { done: ready && !!(r.llm && r.llm.key), title: tr("连接一个 AI 服务"), text: tr("写画像需要 AI。可以用 DeepSeek（便宜），也可以用电脑本机的模型（不联网，但慢一些）。"), btn: tr("设置 AI"), go: () => showManage("settings") },
    { done: hasProfile, title: tr("生成你的第一份画像"), text: tr("大约 10 分钟。发送之前会先告诉你要发什么、发多少字，你点「确认」才会发。"), btn: tr("去生成"), go: () => showTab("me") },
  ];
  const now = steps.findIndex((x) => !x.done);

  const fresh = forceSetup || !ready || (chats === 0 && store("eia.setupDone:" + vault) !== "1" && !legacySetupComplete(vault));
  if (fresh && !setupStarted) { setupStarted = true; startSetup(); }
  $("#welcome").hidden = !fresh; $("#today").hidden = fresh;
  const banner = $("#nextStep");
  const next = !fresh && now >= 0 ? steps[now] : null;
  banner.hidden = !next || store("eia.hideBanner") === String(now);
  if (next) {
    banner.innerHTML = `<b>${tr("还差一步：")}${next.title}</b><span class="hint" style="margin:0">${next.text}</span><button class="primary" id="bannerGo">${next.btn}</button><button class="link x" id="bannerX">${tr("以后再说")}</button>`;
    $("#bannerGo").addEventListener("click", next.go);
    $("#bannerX").addEventListener("click", () => { store("eia.hideBanner", String(now)); banner.hidden = true; });
  }
  drawVault(r);
  const noNews = ready && !r.headlines;  // 已有知识库、还没配新闻源：点了才写（作者 2026-12-02 定）
  $("#newsSetup").hidden = !noNews;
  if (noNews) {
    $("#newsSetup").innerHTML = `<b>${tr("还没配新闻源")}</b><span class="hint" style="margin:0">${tr("用一组推荐的：国际新闻、科技、AI、科学，加上你所在地区的。以后在「管理 → 新闻雷达」里能改。")}</span><button class="primary" id="newsDefaults">${tr("用推荐的一组")}</button>`;
    $("#newsDefaults").addEventListener("click", async (e) => {
      const x = await api("sources_defaults");
      if (x.error) { e.target.textContent = x.error; return; }
      refreshHome();
    });
  }
  if (fresh) return;
  const d = new Date();
  $("#todayMeta").textContent = `${d.toLocaleDateString(LANG === "zh" ? "zh-CN" : "en-US", { month: "long", day: "numeric", weekday: "long" })} ${tr("· 知识库里有 {0} 个对话", chats)}`;
  run("headlines_list"); run("digest_picks");
}

const ACT_NAME = { split: tr("拆开了"), open: tr("点开了"), like: tr("多看这类"), dislike: tr("少看这类"), hide: tr("不看这类"), restore: tr("恢复了"), read: tr("读了"), skip: tr("划走"), share: tr("复制了链接"), clip: tr("剪藏了"), asked: tr("问了 AI") };

// 读了多久：点开原文后试用台切到后台，回来时算离开了多久；最多算 10 分钟，在后端截（profile.delta-reading.md 第 2 节）
let pendingRead = null;
function startRead(params) { pendingRead = { params, t0: Date.now(), left: false }; }
document.addEventListener("visibilitychange", () => {
  if (!pendingRead) return;
  if (document.hidden) { pendingRead.left = true; return; }
  if (!pendingRead.left) return;
  const { params, t0 } = pendingRead;
  pendingRead = null;
  api("headlines_event", { ...params, event: "read", seconds: Math.round((Date.now() - t0) / 1000) });
});
// 复制链接：复制成功才记一条 share
async function copyLink(btn, url, params) {
  try { await navigator.clipboard.writeText(url); } catch { btn.textContent = tr("复制不了"); return; }
  btn.textContent = tr("已复制"); btn.classList.add("on");
  api("headlines_event", { ...params, event: "share" });
}
// 出现过：看得见的条目每次打开试用台报一次，第 3 个不同的日子还没点过算划走（后端判断）
const seenSent = new Set();
function reportSeen(items) {
  const fresh = items.filter((x) => x.direction && !seenSent.has(x.key || x.url));
  fresh.forEach((x) => seenSent.add(x.key || x.url));
  if (fresh.length) api("headlines_seen", { items: fresh });
}
const fmt = (x) => (x || 0).toFixed(2);
const signed = (x) => (x > 0 ? "+" : x < 0 ? "−" : "±") + Math.abs(x || 0).toFixed(2);
const hlOpened = new Set(), hlGroupOpen = new Set();
let hlGroupInit = false;  // 第一次画时默认只展开权重最高的方向，之后记住你点开了哪些
let hlRestOpen = false;  // 「其余 n 条」默认收起

function hlBrief(e) {
  const b = e.brief || {};
  if (!b.what) return `<div class="brief none">${tr("还没有摘要")}<button data-brief="${esc(e.id)}">${tr("现在写")}</button></div>`;
  const line = (k, label) => (b[k] ? `<p><b>${label}</b>${tr("：")}${esc(b[k])}</p>` : "");
  // 「为什么重要」「和你有什么关系」默认收起，点「展开」才看（2026-12-02 作者定，ADR 0013 第 11 条）
  const more = line("why", tr("为什么重要")) + line("you", tr("和你有什么关系"));
  return `<div class="brief">${line("new", tr("这次新的"))}${line("what", tr("发生了什么"))}${more ? `<details class="brief-more"><summary>${tr("展开")}</summary>${more}</details>` : ""}</div>`;
}
function hlItem(e, n, full = false) {
  const why = hlData.classified && e.interest
    ? `<div class="why">${esc(tr(e.direction))} ${tr("权重 {0} × 和「{1}」相似 {2} =", fmt(e.weight), esc(e.interest), fmt(e.similarity))} ${fmt(e.score)}</div>` : "";
  const tags = (e.explore ? `<span class="tag explore">${tr("换换口味")}</span>` : "") + (e.daily === "新进展" ? `<span class="tag progress">${tr("有新进展")}</span>` : "") + (hlData.classified ? `<span class="tag">${esc(tr(e.direction))}</span>` : "");
  const split = e.merged ? `<button data-split="${esc(e.id)}" data-d="${esc(e.direction)}">${tr("这不是同一件事")}</button>` : "";
  const link = (e.sources[0] || {}).url || "";
  const share = link ? `<button data-share="${esc(link)}" data-k="${esc(e.id)}" data-d="${esc(e.direction)}">${tr("复制链接")}</button>` : "";
  const acts = hlData.classified ? `<div class="quiet-acts"><button data-ev="like" data-k="${esc(e.id)}" data-d="${esc(e.direction)}"${e.vote === "like" ? ' class="on" disabled' : ""}>${tr("多看这类")}</button><button data-ev="dislike" data-k="${esc(e.id)}" data-d="${esc(e.direction)}"${e.vote === "dislike" ? ' class="on no" disabled' : ""}>${tr("少看这类")}</button>${share}${split}</div>` : "";
  return `<div class="hl"><div class="n">${String(n).padStart(2, "0")}</div><div><h4>${tags}${esc(e.title)}</h4>
      ${full ? hlBrief(e) : ""}<div class="m"><b>${e.count} ${tr("家媒体")}</b>${tr("在报道 ·")} ${esc(e.sources.slice(0, 3).map((x) => x.publisher).join(tr("、")))}${e.sources.length > 3 ? tr(" 等") : ""} · ${esc((e.created || "").slice(0, 10))}</div>${why}${acts}</div>
      <details data-k="${esc(e.id)}" data-d="${esc(e.direction)}"><summary>${tr("看看各家怎么报道")}</summary><ul>${e.sources.map((x) => `<li><b>${esc(x.publisher)}</b> · <a href="${esc(x.url)}" target="_blank" rel="noopener noreferrer">${esc(x.title)}</a></li>`).join("")}</ul></details></div>`;
}

function drawHeadlines() {
  const box = $("#hlList"), more = $("#hlMore");
  const total = hlData.groups.reduce((n, g) => n + g.items.length, 0) + (hlData.explore ? 1 : 0);
  $("#whyBtn").hidden = !hlData.classified;
  if (!hlData.classified) closeWhy();
  if (!total) { box.innerHTML = `<div class="empty">${tr("还没有大事。到「管理 → 新闻雷达」运行一次，或者设置每天自动运行。")}</div>`; more.hidden = true; return; }
  if (!hlData.classified) {
    const all = hlData.groups.flatMap((g) => g.items);
    const shown = hlExpanded ? all : all.slice(0, 5);
    box.innerHTML = (hlData.note ? `<p class="hint">${esc(hlData.note)}${tr("（配好本机向量模型后会按兴趣分组）")}</p>` : "") + shown.map((e, i) => hlItem(e, i + 1)).join("");
    more.hidden = all.length <= 5;
    more.textContent = hlExpanded ? tr("收起") : `${tr("看全部 {0} 条 →", all.length)}`;
  } else {
    more.hidden = true;
    let n = 0, html = "";
    const daily = hlData.daily || [], picked = new Set(daily.map((e) => e.id));
    const restOf = (g) => ({ ...g, items: g.items.filter((e) => !picked.has(e.id)) });
    if (daily.length) html += `<div class="daily"><div class="gh"><h4>${tr("今天的 {0} 条", daily.length)}</h4><span class="w">${tr("按你的兴趣挑的，当天不变")}</span></div>${daily.map((e) => hlItem(e, ++n, true)).join("")}</div>`;
    let rest = "";
    if (hlData.explore && !picked.has(hlData.explore.id)) rest += hlItem(hlData.explore, ++n);
    const groups = hlData.groups.map(restOf).filter((g) => g.items.length);
    const open = groups.filter((g) => !g.hidden), hidden = groups.filter((g) => g.hidden);
    if (!hlGroupInit && open.length) { hlGroupOpen.add(open[0].direction); hlGroupInit = true; }
    for (const g of open) {
      rest += `<details class="hl-group" data-g="${esc(g.direction)}" ${hlGroupOpen.has(g.direction) ? "open" : ""}><summary class="gh"><h4>${esc(tr(g.direction))}</h4><span class="w">${tr("权重 {0} · {1} 条", fmt(g.weight), g.items.length)}</span><button class="link" data-ev="hide" data-d="${esc(g.direction)}">${tr("不看这类")}</button></summary>
        ${g.items.map((e) => hlItem(e, ++n)).join("")}</details>`;
    }
    if (hidden.length) rest += `<details class="hl-group"><summary>${tr("收起的方向（{0}）", hidden.length)}</summary>${hidden.map((g) => `<div class="hl-group"><div class="gh"><h4>${esc(tr(g.direction))}</h4><span class="w">${g.items.length} ${tr("条")}</span><button class="link" data-ev="restore" data-d="${esc(g.direction)}">${tr("恢复")}</button></div>${g.items.map((e) => hlItem(e, ++n)).join("")}</div>`).join("")}</details>`;
    const restCount = groups.reduce((k, g) => k + g.items.length, 0) + (hlData.explore && !picked.has(hlData.explore.id) ? 1 : 0);
    if (!daily.length) html += rest;
    else if (restCount) html += `<details class="hl-rest" ${hlRestOpen ? "open" : ""}><summary>${tr("其余 {0} 条", restCount)}</summary>${rest}</details>`;
    box.innerHTML = html;
  }
  // preventDefault：「不看这类」在方向标题里，点它不要顺带展开 / 收起这个方向
  box.querySelectorAll("[data-ev]").forEach((b) => b.addEventListener("click", (ev) => { ev.preventDefault(); hlEvent(b.dataset.ev, b.dataset.k || "", b.dataset.d); }));
  const groupItems = (d) => ((hlData.groups.find((g) => g.direction === d) || {}).items || []).map((e) => ({ key: e.id, direction: e.direction }));
  const restBox = box.querySelector(".hl-rest");
  if (restBox) restBox.addEventListener("toggle", () => { hlRestOpen = restBox.open; if (hlRestOpen) reportSeen([...hlGroupOpen].flatMap(groupItems)); });
  box.querySelectorAll("[data-brief]").forEach((b) => b.addEventListener("click", async () => {
    if (!confirm(tr("会把这条大事各家的标题、摘要，和画像「兴趣」里最像的几个要点发给 AI，写三句话。继续？"))) return;
    b.disabled = true; b.textContent = tr("写着……");
    const r = await api("headlines_brief", { key: b.dataset.brief });
    if (r.error) { alert(r.error); b.disabled = false; b.textContent = tr("现在写"); return; }
    run("headlines_list");
  }));
  box.querySelectorAll("[data-split]").forEach((b) => b.addEventListener("click", async () => {
    if (!confirm(tr("把最后一次并进来的报道拆成单独的一条？"))) return;
    const r = await api("headlines_split", { key: b.dataset.split, direction: b.dataset.d });
    if (r.error) { alert(r.error); return; }
    run("headlines_list");
  }));
  box.querySelectorAll("details[data-g]").forEach((el) => el.addEventListener("toggle", () => {
    if (el.open) { hlGroupOpen.add(el.dataset.g); reportSeen(groupItems(el.dataset.g)); } else hlGroupOpen.delete(el.dataset.g);
  }));
  box.querySelectorAll("[data-share]").forEach((b) => b.addEventListener("click", (ev) => {
    ev.preventDefault();
    copyLink(b, b.dataset.share, { key: b.dataset.k, direction: b.dataset.d });
  }));
  if (hlData.classified) {
    const daily = hlData.daily || [];
    const visible = daily.map((e) => ({ key: e.id, direction: e.direction }));
    if (!daily.length || hlRestOpen) visible.push(...[...hlGroupOpen].flatMap(groupItems));
    if (hlData.explore && (!daily.length || hlRestOpen)) visible.push({ key: hlData.explore.id, direction: hlData.explore.direction });
    reportSeen(visible);
  }
  box.querySelectorAll("[data-more]").forEach((b) => b.addEventListener("click", () => {
    const d = b.dataset.more;
    if (hlGroupOpen.has(d)) hlGroupOpen.delete(d); else hlGroupOpen.add(d);
    drawHeadlines();
  }));
  box.querySelectorAll("details[data-k]").forEach((el) => {
    const opened = () => {
      if (!hlData.classified || hlOpened.has(el.dataset.k)) return;
      hlOpened.add(el.dataset.k);
      hlEvent("open", el.dataset.k, el.dataset.d, false);
    };
    el.addEventListener("toggle", () => { if (el.open) opened(); });
    el.querySelectorAll("a").forEach((a) => a.addEventListener("click", () => {
      opened();
      if (hlData.classified) startRead({ key: el.dataset.k, direction: el.dataset.d });
    }));
  });
  drawWhy();
}

function drawWhy() {
  if (!hlData.classified) return;
  const shown = hlData.weights.filter((w) => !w.hidden);
  const max = Math.max(2, ...shown.map((w) => w.value));
  $("#whyBars").innerHTML = shown.map((w) => `<div class="wbar"><span>${esc(tr(w.direction))}</span><div class="track"><div class="fill" style="width:${(100 * w.value / max).toFixed(1)}%"></div></div>
      <span class="c ${w.change > 0 ? "up" : ""}">${fmt(w.value)}${Math.abs(w.change) >= 0.005 ? (w.change > 0 ? " ↑" : " ↓") + Math.abs(w.change).toFixed(2) : ""}</span></div>`).join("");
  $("#whyRecent").innerHTML = hlData.recent.length
    ? hlData.recent.map((r) => `<div>${esc(r.time.slice(5, 10))} ${ACT_NAME[r.action] || esc(r.action)}${r.title ? tr("「{0}」", esc(r.title.slice(0, 30))) : ""}${tr("（{0} {1}）", esc(tr(r.direction)), signed(r.delta))}</div>`).join("")
    : `<div>${tr("还没有。点开大事、点「多看这类」「少看这类」，这里会记下来。")}</div>`;
  $("#whyExplore").textContent = hlData.explore
    ? `${tr("最上面「换换口味」那条来自你平时少看的方向（{0}，权重 {1}），免得越看越窄。", hlData.explore.direction, fmt(hlData.explore.weight))}`
    : "";
}

// redraw = false：点开看报道时不重画（不然刚展开的又收起来了），下次刷新再体现
async function hlEvent(event, key, direction, redraw = true) {
  const r = await api("headlines_event", { event, key, direction });
  if (r.error) { alert(r.error); return; }
  if (redraw) run("headlines_list");
}
$("#hlMore").addEventListener("click", () => { hlExpanded = !hlExpanded; drawHeadlines(); });
$("#hlClear").addEventListener("click", async () => {
  if (!confirm(tr("清空所有推荐记录？权重回到起点。（原记录会留一份备份）"))) return;
  await api("headlines_events_clear");
  run("headlines_list");
});

// 「为什么这样排？」浮层：贴在按钮下面，点外面、按 Esc、点 × 都会关
function placeWhy() {
  const pop = $("#whyBlock"), r = $("#whyBtn").getBoundingClientRect();
  const w = pop.offsetWidth, h = pop.offsetHeight;
  const left = Math.max(16, Math.min(r.right - w, window.innerWidth - w - 16));
  const below = r.bottom + 8;
  const top = below + h > window.innerHeight - 16 ? Math.max(76, window.innerHeight - h - 16) : below;
  pop.style.left = left + "px"; pop.style.top = top + "px";
}
function openWhy() { $("#whyBlock").hidden = false; $("#whyBtn").setAttribute("aria-expanded", "true"); placeWhy(); }
function closeWhy() { $("#whyBlock").hidden = true; $("#whyBtn").setAttribute("aria-expanded", "false"); }
$("#whyBtn").addEventListener("click", (ev) => { ev.stopPropagation(); if ($("#whyBlock").hidden) openWhy(); else closeWhy(); });
$("#whyClose").addEventListener("click", closeWhy);
document.addEventListener("click", (ev) => {
  if (!$("#whyBlock").hidden && ev.target.isConnected && !$("#whyBlock").contains(ev.target)) closeWhy();
});
document.addEventListener("keydown", (ev) => { if (ev.key === "Escape" && !$("#whyBlock").hidden) closeWhy(); });
window.addEventListener("resize", () => { if (!$("#whyBlock").hidden) placeWhy(); });
window.addEventListener("scroll", () => { if (!$("#whyBlock").hidden) placeWhy(); }, { passive: true });

function drawVault(r) {
  const box = $("#overview");
  if (!$("#vault").value.trim()) { box.innerHTML = ""; return; }
  if (r.error) { box.innerHTML = `<div class="empty bad">${esc(r.error)}</div>`; return; }
  if (!r.is_vault) { box.innerHTML = `<div class="empty warn">${tr("这个文件夹还不是知识库（里面没有 config.yaml）。可以用下面的「新建」。")}</div>`; return; }
  const llm = r.llm ? stat(tr("AI 服务"), esc(r.llm.text.split(" · ").pop()), r.llm.key ? tr("已设置好") : tr("还没填 key"), r.llm.key ? "" : "warn") : stat(tr("AI 服务"), tr("还没设置"), tr("到「设置」里选一个"), "warn");
  const hl = r.headlines ? stat(tr("新闻雷达"), `${r.headlines.feeds} ${tr("个源")}`, `${r.headlines.publishers} ${tr("家媒体")}`) : stat(tr("新闻雷达"), tr("还没设置"), tr("到「管理 → 新闻雷达」里打开"), "warn");
  box.innerHTML = stat(tr("对话"), r.counts.chats, tr("chats 文件夹")) + stat(tr("大事"), r.counts.headlines, tr("inbox/headlines 文件夹")) + llm + hl;
}

async function loadSyncOverview() {
  const box = $("#syncOverview"), vault = $("#vault").value.trim();
  box.textContent = tr("加载中……");
  const response = await api("sync_overview");
  if (vault !== $("#vault").value.trim()) return;
  if (response.error) { box.textContent = response.error; return; }
  const labels = {
    login: tr("需要重新登录"), limited: tr("平台限制了同步频率"), format: tr("有对话格式认不出"),
    eia: tr("插件未能连接到 eia"), site: tr("平台请求失败"), partial: tr("部分对话未同步"),
  };
  const date = (value) => new Date(value).toLocaleString(LANG === "zh" ? "zh-CN" : "en-US");
  box.innerHTML = Object.entries(AI_NAME).map(([key, name]) => {
    const record = response.platforms[key];
    if (!record) return `<div class="sync-record"><b>${name}</b> · ${response.configured ? tr("尚无同步报告") : tr("尚未设置本机同步")}</div>`;
    const result = record.result === "ok"
      ? (record.created || record.updated ? tr("新增 {0} 个，更新 {1} 个", record.created, record.updated) : tr("同步成功，无更新"))
      : (labels[record.result] || tr("同步失败"));
    return `<div class="sync-record"><b>${name}</b> · ${esc(result)}
      <div class="hint">${tr("最近报告：{0}", esc(date(record.attempted)))} · ${record.last_success ? tr("最近成功：{0}", esc(date(record.last_success))) : tr("尚无成功记录")}</div></div>`;
  }).join("") + `<p class="hint">${tr("长时间没有新报告时，请到浏览器插件查看当前状态。")}</p>`;
}

async function loadArchive(selector) {
  const box = $(selector), vault = $("#vault").value.trim();
  if (!box) return 0;
  const data = await api("archive_overview");
  if (!box.isConnected || vault !== $("#vault").value.trim()) return 0;
  if (data.error) { box.textContent = data.error; return 0; }
  if (!data.total) { box.textContent = ""; return 0; }
  const platforms = Object.entries(data.platforms).map(([key, count]) =>
    `<span class="chip">${esc(AI_NAME[key] || tr("其他"))} ${count}</span>`).join("");
  const dates = data.first && data.last ? tr("档案日期：{0} 至 {1}", esc(data.first), esc(data.last)) : tr("暂无完整的档案日期");
  box.innerHTML = `<div class="tip"><b>${tr("知识库共有 {0} 个对话", data.total)}</b>
    <div class="row">${platforms}</div><div>${dates}</div></div>`;
  return data.total;
}

// ---------- 我（画像） ----------
let profilesLoaded = false, currentProfile = "";
if (store("eia.meTip") === "closed") $("#meTip").hidden = true;
$("#meTipClose").addEventListener("click", () => { $("#meTip").hidden = true; store("eia.meTip", "closed"); });

async function loadProfiles(open = "") {
  const r = await api("profiles");
  profilesLoaded = true;
  const box = $("#profileList");
  if (r.error) { box.innerHTML = `<div class="empty bad">${esc(r.error)}</div>`; $("#profileView").innerHTML = `<div class="empty">${esc(r.error)}</div>`; profilesLoaded = false; return; }
  if (!r.profiles.length) {
    box.innerHTML = `<div class="empty">${tr("还没有画像。")}</div>`;
    $("#profileView").innerHTML = `<div class="empty">${tr("还没有画像。用右边的「生成新的画像」生成第一份：先看要发多少字，你确认后才发送。")}</div>`;
    $("#meLabels").innerHTML = ""; $("#meMeta").textContent = "";
    return;
  }
  box.innerHTML = r.profiles.map((p) => `<button data-p="${esc(p.path)}"><span class="t">${esc(p.title)}</span><span class="p">${esc(p.period || "")}${p.chats ? ` ${tr("· {0} 个对话", p.chats)}` : ""}${p.model ? ` · ${esc(p.model)}` : ""}</span></button>`).join("");
  box.querySelectorAll("button").forEach((b) => b.addEventListener("click", () => openProfile(b.dataset.p)));
  openProfile(open || currentProfile || r.profiles[0].path);
}

function splitFootnotes(body) {
  const notes = {};
  const kept = [];
  let inEvidence = false;
  for (const line of body.replace(/\r\n/g, "\n").split("\n")) {
    if (/^## /.test(line)) inEvidence = line.trim() === "## 证据";
    const note = line.match(/^\[\^(\d+)\]:\s*(.*)$/);
    if (note) { notes[note[1]] = note[2]; continue; }
    if (!inEvidence) kept.push(line);
  }
  return { text: kept.join("\n"), notes };
}

// 按「## 」切成章；每章取第一个小节的标签和说明当一句话概括
function splitChapters(text) {
  const chapters = [];
  let cur = null;
  for (const line of text.split("\n")) {
    const h = line.match(/^## (.*)$/);
    if (h) { cur = { title: h[1].trim(), lines: [] }; chapters.push(cur); continue; }
    if (cur && !/^# /.test(line)) cur.lines.push(line); // 「# 第一部分　记忆」这类分部分的标题不算进上一章
  }
  return chapters.map((c) => {
    const body = c.lines.join("\n").replace(/\n---\s*$/, "").trim();
    const intro = body.match(/^> \*\*([^*]+)\*\*(?: —— (.*))?$/m);
    const plain = body.split("\n").find((l) => l.trim() && !/^(#|>|-|\[|`|（)/.test(l.trim()));
    const m = c.title.match(/^(\d{2})\s+(.*)$/);
    return {
      no: m ? m[1] : "", name: m ? m[2] : c.title, label: intro ? intro[1] : "",
      summary: (intro && intro[2]) || (plain || "").replace(/\*\*/g, ""),
      count: (body.match(/^- \[[ xX]\] /gm) || []).length, body,
    };
  });
}

async function openProfile(path) {
  currentProfile = path;
  $("#profileList").querySelectorAll("button").forEach((b) => b.classList.toggle("on", b.dataset.p === path));
  const view = $("#profileView");
  view.innerHTML = `<div class="empty">${tr("加载中……")}</div>`;
  const r = await api("profile", { path });
  if (r.error) { view.innerHTML = `<div class="empty bad">${esc(r.error)}</div>`; return; }
  const { text, notes } = splitFootnotes(r.body);
  let labels = [];
  const clean = text.replace(/^(?:\*\*一句话的你：\*\*|# 你：)\s*(.*)$/m, (m, l) => { labels = l.split("·").map((x) => x.trim()).filter(Boolean); return ""; });
  const chapters = splitChapters(clean).filter((c) => c.name !== "目录" && c.name !== "证据");
  $("#meSub").textContent = `${tr("AI 读了你的")} ${r.meta.chats || tr("这些")} ${tr("个对话之后，对你的理解")}`;
  $("#meMeta").textContent = [r.meta.title, r.meta.period && `${tr("根据 {0} 的对话", r.meta.period)}`, r.meta.model, tr("含学号等个人信息，分享前先看一遍")].filter(Boolean).join(" · ");
  $("#meLabels").innerHTML = labels.length ? `<div class="hint" style="width:100%;margin:0">${tr("一句话的你")}</div>` + labels.map((l) => `<span class="tag">${esc(l)}</span>`).join("") : "";
  view.innerHTML = chapters.map((c, i) => `<div class="ch" data-i="${i}"><button>
      <span class="no">${esc(c.no || String(i + 1).padStart(2, "0"))}</span><span class="nm">${esc(c.name)}</span>
      ${c.label ? `<span class="tag sm">${esc(c.label)}</span>` : "<span></span>"}<span class="sum">${esc(c.summary)}</span>
      <span class="cnt">${c.count ? `${c.count} ${tr("条 ›")}` : "›"}</span></button><div class="body" hidden></div></div>`).join("") +
    `<p class="hint" style="margin-top:20px"><a href="obsidian://open?path=${encodeURIComponent(r.absolute)}">${tr("在 Obsidian 中打开这份画像")}</a>${tr("：勾「不像我」、加自己的笔记都在那里做。")}</p>`;
  view.querySelectorAll(".ch").forEach((row) => {
    const c = chapters[+row.dataset.i];
    row.querySelector("button").addEventListener("click", () => {
      const body = row.querySelector(".body");
      if (body.hidden && !body.innerHTML) {
        body.innerHTML = `<div class="md">${renderMarkdown(c.body)}</div>`;
        bindFootnotes(body, notes);
        const code = body.querySelector("pre code");
        if (code && /给 AI/.test(c.name)) {
          const copy = document.createElement("button");
          copy.className = "primary"; copy.textContent = tr("复制这段提示词");
          copy.addEventListener("click", async () => {
            try { await navigator.clipboard.writeText(code.textContent); copy.textContent = tr("已复制，贴给任何 AI 都行"); }
            catch { copy.textContent = tr("复制失败，请手动选中复制"); }
          });
          code.parentElement.after(copy);
        }
      }
      body.hidden = !body.hidden;
      row.classList.toggle("open", !body.hidden);
    });
  });
  view.querySelector(".ch button")?.click();  // 默认展开第一章
}

// 点 [1] 这样的小数字：在那一条下面展开证据和原话
function bindFootnotes(root, notes) {
  root.querySelectorAll("sup.fn").forEach((sup) => sup.addEventListener("click", () => {
    const host = sup.closest("li") || sup.parentElement;
    const open = host.querySelector(`.fn-box[data-fn="${sup.dataset.fn}"]`);
    if (open) { open.remove(); sup.classList.remove("on"); return; }
    const note = notes[sup.dataset.fn];
    if (!note) return;
    const [head, ...rest] = note.split("：");
    const items = rest.join("：").split("；").filter(Boolean);
    const div = document.createElement("div");
    div.className = "fn-box"; div.dataset.fn = sup.dataset.fn;
    div.innerHTML = `<div class="fn-head">${inline(head)}</div><ul>${items.map((x) => `<li>${inline(x)}</li>`).join("")}</ul>`;
    host.appendChild(div); sup.classList.add("on");
  }));
}

function useVault() {
  const v = $("#vault").value.trim();
  if (v !== activeVault) {
    activeVault = v;
    setupStarted = false;
    setupDraft = 0;
  }
  if (v) { store("eia.vault", v); const list = [v, ...recent().filter((x) => x !== v)].slice(0, 8); store("eia.recent", JSON.stringify(list)); fillRecent(); }
  allFiles = []; currentFile = ""; folderFilter = "";
  $("#note").innerHTML = `<div class="empty">${tr("从左边选一个文件。")}</div>`;
  allConvs = []; currentConv = ""; convPlatform = ""; lastConv = null;
  conversationRequest++; searchVisit = null;
  $("#hits").textContent = ""; $("#fq").value = ""; $("#gq").value = ""; $("#fullQ").value = "";
  $("#conv").innerHTML = `<div class="empty">${tr("从左边选一个对话。")}</div>`;
  profilesLoaded = false; currentProfile = ""; hlData = { classified: false, groups: [], explore: null, weights: [], recent: [], note: "" };
  for (const id of ["dumpList", "answer"]) $("#" + id).innerHTML = "";
  document.querySelectorAll("[data-out]").forEach((el) => (el.innerHTML = ""));
  refreshHome();
  const on = document.querySelector("section.tab.on")?.id.slice(4);
  if (on === "me") loadProfiles();
  if (on === "find" || on === "manage") showSub(on, store("eia." + on));
}

function fillRecent() { $("#recent").innerHTML = recent().map((v) => `<option value="${esc(v)}">`).join(""); }

async function loadExports() {
  const r = await api("exports");
  const box = $("#exportChips");
  if (!r.files || !r.files.length) { box.innerHTML = ""; return; }
  box.innerHTML = `<span class="hint">${tr("项目 exports\\ 里的文件：")}</span>` + r.files.map((f) => `<button data-path="${esc(f.path)}">${esc(f.name)} <span class="chip">${f.mb} MB</span></button>`).join("");
  box.querySelectorAll("button").forEach((b) => b.addEventListener("click", () => {
    $("#impPath").value = b.dataset.path;
    if (/^conversations-\d+\.zip$/.test(b.textContent.trim().split(" ")[0])) $("#impPlatform").value = "claude";
    syncThinking();
  }));
}

// ---------- 文件浏览 ----------
let allFiles = [], folderFilter = "", currentFile = "";

async function loadFiles() {
  const r = await api("files");
  if (r.error) { $("#fileList").innerHTML = `<div class="empty bad">${esc(r.error)}</div>`; $("#fileFolders").innerHTML = ""; return; }
  allFiles = r.files;
  const top = [...new Set(allFiles.map((f) => f.folder.split("/").slice(0, 2).join("/")))].sort();
  $("#fileFolders").innerHTML = [`<button data-f="" class="${folderFilter ? "" : "on"}">${tr("全部")} ${allFiles.length}</button>`,
    ...top.map((d) => `<button data-f="${esc(d)}" class="${folderFilter === d ? "on" : ""}">${esc(d)} ${allFiles.filter((f) => f.folder.startsWith(d)).length}</button>`)].join("");
  $("#fileFolders").querySelectorAll("button").forEach((b) => b.addEventListener("click", () => { folderFilter = b.dataset.f; loadFilesView(); $("#fileFolders").querySelectorAll("button").forEach((x) => x.classList.toggle("on", x === b)); }));
  loadFilesView();
}

function loadFilesView() {
  const q = $("#fileQ").value.trim().toLowerCase();
  const shown = allFiles.filter((f) => (!folderFilter || f.folder.startsWith(folderFilter)) && (!q || f.title.toLowerCase().includes(q) || f.path.toLowerCase().includes(q)))
    .sort((a, b) => (b.updated || "").localeCompare(a.updated || ""));
  const list = shown.slice(0, 300);
  $("#fileList").innerHTML = (list.length ? "" : `<div class="empty">${tr("没有匹配的文件。")}</div>`) +
    list.map((f) => `<button data-p="${esc(f.path)}" class="${f.path === currentFile ? "on" : ""}"><span class="t">${f.broken ? "⚠ " : ""}${esc(f.title)}</span><span class="p">${esc(f.path)}</span></button>`).join("") +
    (shown.length > list.length ? `<div class="empty">${tr("还有 {0} 个，请用搜索缩小范围。", shown.length - list.length)}</div>` : "");
  $("#fileList").querySelectorAll("button").forEach((b) => b.addEventListener("click", () => openFile(b.dataset.p)));
}

async function openFile(path) {
  currentFile = path;
  $("#fileList").querySelectorAll("button").forEach((b) => b.classList.toggle("on", b.dataset.p === path));
  const r = await api("file", { path });
  const note = $("#note");
  if (r.error && !r.body) { note.innerHTML = `<div class="empty bad">${esc(r.error)}</div>`; return; }
  const props = Object.entries(r.meta).map(([k, v]) => `<tr><td>${esc(k)}</td><td>${propValue(v)}</td></tr>`).join("");
  note.innerHTML = `<div class="row" style="justify-content:space-between"><div class="path">${esc(r.path)}</div>
      <a href="obsidian://open?path=${encodeURIComponent(r.absolute)}"><button class="primary">${tr("在 Obsidian 中打开")}</button></a></div>
    <h2 style="margin:6px 0 0">${esc(r.meta.title || r.path)}</h2>
    ${r.error ? `<p class="bad">${esc(r.error)}</p>` : ""}
    ${props ? `<table class="props">${props}</table>` : ""}
    <div class="md">${renderMarkdown(r.body)}</div>`;
  note.scrollIntoView({ block: "start", behavior: "smooth" });
}

function propValue(v) {
  if (Array.isArray(v)) {
    if (!v.length) return `<span class="chip">${tr("空")}</span>`;
    if (v.every((x) => typeof x !== "object")) return v.map((x) => `<span class="chip">${esc(x)}</span>`).join("");
    return v.map((x) => `<div>${esc(typeof x === "object" ? Object.entries(x).map(([a, b]) => `${a}: ${b}`).join(" · ") : x)}</div>`).join("");
  }
  if (v && typeof v === "object") return esc(JSON.stringify(v));
  return esc(v);
}

// 够看就行的 Markdown 渲染：先全部转义，再处理常见语法。不执行任何 HTML。
function inline(s) {
  return esc(s)
    .replace(/`([^`]+)`/g, "<code>$1</code>")
    .replace(/\*\*([^*]+)\*\*/g, "<b>$1</b>")
    .replace(/(^|[^*])\*([^*\s][^*]*)\*/g, "$1<i>$2</i>")
    .replace(/\[([^\]]+)\]\((https?:\/\/[^)\s]+)\)/g, '<a href="$2" target="_blank" rel="noopener noreferrer">$1</a>')
    .replace(/\[\[([^\]|]+)(?:\|([^\]]+))?\]\]/g, (m, a, b) => `<a class="wiki" title="${tr("Obsidian 内部链接")}">${b || a}</a>`)
    .replace(/\[\^(\d+)\]/g, `<sup class="fn" data-fn="$1" title="${tr("点开看证据")}">$1</sup>`);
}

// 列表项开头的 [ ] / [x]：画像里勾上表示「不像我」
function listItem(raw) {
  const task = raw.match(/^\[( |x|X)\] (.*)$/);
  if (!task) return `<li>${inline(raw)}</li>`;
  const done = task[1] !== " ";
  return `<li class="task${done ? " done" : ""}"><span class="box">${done ? "✕" : ""}</span><span>${inline(task[2])}</span></li>`;
}

function renderMarkdown(text) {
  const lines = text.replace(/\r\n/g, "\n").split("\n");
  const out = [];
  let i = 0;
  while (i < lines.length) {
    const line = lines[i];
    if (/^```/.test(line)) {
      const code = []; i++;
      while (i < lines.length && !/^```/.test(lines[i])) code.push(lines[i++]);
      i++; out.push(`<pre><code>${esc(code.join("\n"))}</code></pre>`); continue;
    }
    if (/^<!--.*-->\s*$/.test(line)) {
      const m = line.match(/eia:(\w+):(start|end)/);
      if (m) out.push(`<div class="marker">${m[2] === "start" ? tr("▼ 以下由 eia 生成，重新导入时会替换") : tr("▲ eia 生成的部分到此为止，下面是你自己的内容")}</div>`);
      i++; continue;
    }
    const heading = line.match(/^(#{1,4}) (.*)$/);
    if (heading) { out.push(`<h${heading[1].length}>${inline(heading[2])}</h${heading[1].length}>`); i++; continue; }
    if (/^>/.test(line)) {
      const quoted = [];
      while (i < lines.length && /^>/.test(lines[i])) quoted.push(lines[i++].replace(/^> ?/, ""));
      const callout = quoted[0].match(/^\[!(\w+)\]([+-]?)\s*(.*)$/);
      if (callout) {
        const inner = renderMarkdown(quoted.slice(1).join("\n"));
        out.push(`<details${callout[2] === "-" ? "" : " open"}><summary>${inline(callout[3] || callout[1])}</summary>${inner}</details>`);
      } else out.push(`<blockquote>${renderMarkdown(quoted.join("\n"))}</blockquote>`);
      continue;
    }
    if (/^\s*[-*] /.test(line)) {
      const items = [];
      while (i < lines.length && /^\s*[-*] /.test(lines[i])) items.push(listItem(lines[i++].replace(/^\s*[-*] /, "")));
      out.push(`<ul>${items.join("")}</ul>`); continue;
    }
    if (/^(---|\*\*\*)\s*$/.test(line)) { out.push("<hr>"); i++; continue; }
    if (!line.trim()) { i++; continue; }
    const para = [];
    while (i < lines.length && lines[i].trim() && !/^(#{1,4} |>|```|<!--|\s*[-*] )/.test(lines[i])) para.push(lines[i++]);
    out.push(`<p>${inline(para.join("\n")).replace(/^\\(?=###|&lt;!--)/gm, "")}</p>`);
  }
  return out.join("");
}

$("#fileQ").addEventListener("input", loadFilesView);

// ---------- 聊天记录 ----------
let allConvs = [], convPlatform = "", currentConv = "", onlyMeView = false, lastConv = null;
let conversationRequest = 0, searchVisit = null, matchGroups = [], activeMatch = 0;
const AI_NAME = { chatgpt: "ChatGPT", claude: "Claude", gemini: "Gemini" };

async function loadConvs() {
  const vault = $("#vault").value.trim();
  const r = await api("conversations");
  if (vault !== $("#vault").value.trim()) return;
  if (r.error) { $("#convList").innerHTML = `<div class="empty bad">${esc(r.error)}</div>`; $("#convPlatforms").innerHTML = ""; return; }
  allConvs = r.conversations;
  const platforms = [...new Set(allConvs.map((c) => c.platform))].sort();
  $("#convPlatforms").innerHTML = [`<button data-p="" class="on">${tr("全部")} ${allConvs.length}</button>`,
    ...platforms.map((p) => `<button data-p="${esc(p)}">${esc(AI_NAME[p] || p)} ${allConvs.filter((c) => c.platform === p).length}</button>`)].join("");
  $("#convPlatforms").querySelectorAll("button").forEach((b) => b.addEventListener("click", () => {
    convPlatform = b.dataset.p; $("#convPlatforms").querySelectorAll("button").forEach((x) => x.classList.toggle("on", x === b)); convView();
  }));
  if (!allConvs.length) { $("#convList").innerHTML = `<div class="empty">${tr("这个 vault 里还没有对话。去“导入”标签页导入一份导出文件。")}</div>`; return; }
  if (!$("#fullQ").value.trim()) convView();
}

function convView() {
  const q = $("#convQ").value.trim().toLowerCase();
  const shown = allConvs.filter((c) => (!convPlatform || c.platform === convPlatform) && (!q || c.title.toLowerCase().includes(q)));
  const list = shown.slice(0, 300);
  $("#convList").innerHTML = (list.length ? "" : `<div class="empty">${tr("没有匹配的对话。")}</div>`) +
    list.map((c) => `<button data-p="${esc(c.path)}" class="${c.path === currentConv ? "on" : ""}"><span class="t">${esc(c.title)}</span><span class="p">${esc(AI_NAME[c.platform] || c.platform)} · ${esc(c.updated.slice(0, 10))}${c.messages ? ` ${tr("· {0} 条", c.messages)}` : ""}</span></button>`).join("") +
    (shown.length > list.length ? `<div class="empty">${tr("还有 {0} 个，请用搜索缩小范围。", shown.length - list.length)}</div>` : "");
  $("#convList").querySelectorAll("button").forEach((b) => b.addEventListener("click", () => openConv(b.dataset.p)));
}

async function openConv(path, visit = null) {
  const request = ++conversationRequest;
  searchVisit = visit;
  if (visit) onlyMeView = false;
  currentConv = path;
  $("#convList").querySelectorAll("button").forEach((b) => b.classList.toggle("on", b.dataset.p === path));
  $("#conv").innerHTML = `<div class="empty">${tr("加载中……")}</div>`;
  const r = await api("conversation", { path });
  if (request !== conversationRequest) return;
  if (r.error) {
    $("#conv").textContent = r.error;
    if (visit) addSearchReturn($("#conv"));
    return;
  }
  lastConv = r;
  drawConv();
  if (matchGroups.length) focusMatch(activeMatch);
  else $("#conv").scrollIntoView({ block: "start" });
}

function drawConv() {
  const r = lastConv; if (!r) return;
  const ai = AI_NAME[r.platform] || r.platform;
  const msgs = r.messages.filter((m) => !onlyMeView || m.role === "user");
  const mine = r.messages.filter((m) => m.role === "user").length;
  $("#conv").innerHTML = `<div class="chat-head"><div><h2 style="margin:0">${esc(r.title)}</h2>
      <div class="path">${esc(ai)} ${tr("· 我 {0} 条 · {1} {2} 条", mine, esc(ai), r.messages.length - mine)} ${r.tags.map((t) => `<span class="chip">#${esc(t)}</span>`).join("")}</div></div>
      <div class="row"><label class="check"><input type="checkbox" id="onlyMeView" ${onlyMeView ? "checked" : ""}> ${tr("只看我说的")}</label>
      <a href="obsidian://open?path=${encodeURIComponent(r.absolute)}"><button>${tr("在 Obsidian 中打开")}</button></a></div></div>
    <div class="turns">${msgs.map((m) => `<div class="turn ${m.role}"><div class="who">${m.role === "user" ? tr("我") : esc(ai)} · ${esc(m.time || tr("时间未知"))}</div>
      ${m.thinking && !onlyMeView ? `<details><summary>${tr("思考过程")}</summary><div class="md">${renderMarkdown(m.thinking)}</div></details>` : ""}
      <div class="turn-text">${messageBody(m)}</div></div>`).join("") || `<div class="empty">${tr("没有消息。")}</div>`}</div>
    ${r.notes ? `<div class="notes-box"><div class="who">${tr("我的笔记（写在对话文件里，重新导入不会动）")}</div><div class="md">${renderMarkdown(r.notes)}</div></div>` : ""}`;
  $("#onlyMeView").addEventListener("change", (e) => { onlyMeView = e.target.checked; drawConv(); });
  matchGroups = [];
  if (searchVisit) drawMatches();
}

function literalPattern(query) {
  return new RegExp(query.trim().split(/\s+/).map((part) =>
    part.replace(/[.*+?^$(){}|[\]\\]/g, "\\$&")).join("\\s+"), "giu");
}

function markMessage(element, pattern) {
  const walker = document.createTreeWalker(element, NodeFilter.SHOW_TEXT);
  const ranges = [];
  let text = "", node, previousBlock;
  while ((node = walker.nextNode())) {
    if (node.parentElement.closest(".part-tag, .marker")) continue;
    const block = node.parentElement.closest("p, pre, li, h1, h2, h3, h4, summary, .md");
    if (previousBlock !== undefined && previousBlock !== block) text += "\n";
    previousBlock = block;
    const start = text.length;
    text += node.data;
    ranges.push({ node, start, end: text.length });
  }
  const matches = [...text.matchAll(pattern)];
  const groups = matches.map(() => []);
  let cursor = matches.length - 1;
  for (const { node: source, start, end } of ranges.reverse()) {
    while (cursor >= 0 && matches[cursor].index >= end) cursor--;
    for (let i = cursor; i >= 0 && matches[i].index + matches[i][0].length > start; i--) {
      const from = Math.max(start, matches[i].index), to = Math.min(end, matches[i].index + matches[i][0].length);
      if (to <= from) continue;
      source.splitText(to - start);
      const matched = source.splitText(from - start);
      const mark = document.createElement("mark");
      matched.replaceWith(mark);
      mark.appendChild(matched);
      groups[i].unshift(mark);
    }
  }
  return { text, groups: groups.filter((group) => group.length) };
}

function addSearchReturn(container) {
  const button = document.createElement("button");
  button.className = "link";
  button.textContent = tr("返回搜索结果");
  button.addEventListener("click", () => history.back());
  container.appendChild(button);
}

function drawMatches() {
  const pattern = literalPattern(searchVisit.query);
  const snippet = searchVisit.snippet.replace(/[\u3010\u3011\u2026]/g, "").trim().replace(/\s+/g, " ").toLowerCase();
  let preferred = -1;
  for (const message of $("#conv").querySelectorAll(".turn-text")) {
    const { text, groups } = markMessage(message, pattern);
    if (preferred < 0 && snippet && groups.length && text.replace(/\s+/g, " ").toLowerCase().includes(snippet)) preferred = matchGroups.length;
    matchGroups.push(...groups);
  }
  const bar = document.createElement("div");
  bar.className = "row match-tools";
  addSearchReturn(bar);
  bar.insertAdjacentHTML("beforeend", matchGroups.length
    ? `<button id="matchPrev">${tr("上一处")}</button><button id="matchNext">${tr("下一处")}</button><span class="hint" id="matchCount" aria-live="polite"></span>`
    : `<span class="hint">${tr("当前显示的消息正文没有匹配。")}</span>`);
  $("#conv").prepend(bar);
  if (!matchGroups.length) return;
  $("#matchPrev").addEventListener("click", () => focusMatch(activeMatch - 1));
  $("#matchNext").addEventListener("click", () => focusMatch(activeMatch + 1));
  setMatch(Math.max(preferred, 0));
}

function setMatch(index) {
  activeMatch = (index + matchGroups.length) % matchGroups.length;
  $("#conv").querySelectorAll(".match-current").forEach((mark) => mark.classList.remove("match-current"));
  for (const mark of matchGroups[activeMatch]) mark.classList.add("match-current");
  $("#matchCount").textContent = tr("第 {0} 处，共 {1} 处", activeMatch + 1, matchGroups.length);
  $("#matchPrev").disabled = $("#matchNext").disabled = matchGroups.length < 2;
}

function focusMatch(index) {
  setMatch(index);
  const mark = matchGroups[activeMatch][0];
  for (let details = mark.closest("details"); details; details = details.parentElement.closest("details")) details.open = true;
  mark.scrollIntoView({ block: "center", behavior: "instant" });
}

// 「我」的消息：不是我写的段（贴回的 AI 回答、代码、报错、附件）用浅色框和标签标出来
const SOURCE_NAME = { ai: tr("贴回的 AI 回答"), code: tr("代码"), error: tr("报错"), attachment: tr("附件") };
function messageBody(m) {
  if (!m.parts || m.parts.every((p) => p.source === "own")) return `<div class="md">${renderMarkdown(m.text)}</div>`;
  return m.parts.map((p) => p.source === "own"
    ? `<div class="md">${renderMarkdown(p.text)}</div>`
    : `<div class="part src-${p.source}"><span class="part-tag">${SOURCE_NAME[p.source] || p.source}</span><div class="md">${renderMarkdown(p.text)}</div></div>`).join("");
}

$("#convQ").addEventListener("input", convView);

async function fullSearch() {
  const q = $("#fullQ").value.trim();
  const vault = $("#vault").value.trim();
  if (!q) { convView(); return; }
  $("#convList").innerHTML = `<div class="empty">${tr("搜索中……")}</div>`;
  const r = await api("search", { q, type: "chat" });
  if (q !== $("#fullQ").value.trim() || vault !== $("#vault").value.trim()) return;
  if (r.error) { $("#convList").innerHTML = `<div class="empty bad">${esc(r.error)}</div>`; return; }
  const mark = (s) => esc(s).replace(/【/g, "<b class=\"ok\">").replace(/】/g, "</b>");
  $("#convList").innerHTML = `<div class="empty">${tr("找到 {0} 个对话（{1} 秒）", r.hits.length, r.seconds)}${q.length < 3 ? tr("；少于 3 个字是逐条比对的") : ""}${tr("。清空搜索框回到列表。")}</div>` +
    r.hits.map((h) => `<button data-p="${esc(h.path)}"><span class="t">${esc(h.title)}</span><span class="p">${mark(h.snippet)}</span></button>`).join("");
  $("#convList").querySelectorAll("button").forEach((b, i) => b.addEventListener("click", () => visitSearchHit(r.hits[i], q, "chats")));
}
$("#fullQ").addEventListener("keydown", (e) => { if (e.key === "Enter") fullSearch(); });
$("#fullQ").addEventListener("input", () => { if (!$("#fullQ").value.trim()) convView(); });

// ---------- 兴趣 ----------

function drawPicks(r) {
  const box = $("#picks");
  if (r.error) {
    // 后端的报错是给命令行看的；没有兴趣清单这种常见情况，换成新人看得懂的话
    box.innerHTML = r.no_interests
      ? `<div class="empty">${tr("还没有兴趣清单，所以还挑不了。")}</div><p class="hint">${tr("到「管理 → 兴趣清单」写下几个你关心的话题，或者让 AI 从你的对话里帮你归纳。")}</p>`
      : `<div class="empty">${esc(r.error)}</div>`;
    return;
  }
  if (!r.picks.length) { box.innerHTML = `<div class="empty">${tr("最近的新闻里，没有和你的兴趣足够相关的。")}</div>`; return; }
  box.innerHTML = r.picks.map((p, i) => `<div class="pick" data-i="${i}">
      <div class="t"><a href="${esc(p.url)}" target="_blank" rel="noopener noreferrer">${esc(p.title)}</a></div>
      ${typeof p.score === "number" ? `<div class="score" title="${tr("和「{0}」的相似度 {1}，越接近 1 越相关", esc(p.interest), p.score.toFixed(2))}"><div class="track"><div class="fill" style="width:${Math.max(0, Math.min(100, 100 * p.score)).toFixed(0)}%"></div></div><span>${p.score.toFixed(2)}</span></div>` : ""}
      <div class="m">${tr("因为你关注")} <b>${esc(p.interest)}</b> · ${esc(p.publisher)} · ${esc(p.published.slice(5, 10))}</div>
      <div class="rate">
        <button data-v="yes" class="${p.relevant === true ? "on" : ""}">${tr("有用")}</button>
        <button data-v="no" class="${p.relevant === false ? "on no" : ""}">${tr("没用")}</button>
        ${p.direction ? `<button data-v="share">${tr("复制链接")}</button>` : ""}
        <span class="hint" style="margin:0" data-state></span>
      </div>
      <details><summary>${tr("多说几句（可选）")}</summary><div class="row">
        <select title="${tr("打几颗星")}"><option value="">${tr("星数")}</option>${[1, 2, 3, 4, 5].map((n) => `<option ${p.stars === n ? "selected" : ""}>${n}</option>`).join("")}</select>
        <input type="text" placeholder="${tr("为什么，例如：只关心芯片，不关心手机")}" value="${esc(p.why || "")}">
        <button data-v="save">${tr("保存")}</button></div></details></div>`).join("") +
    `<p class="hint" style="margin-top:12px">${tr("从 {0} 篇里挑出 {1} 篇", r.candidates, r.picks.length)}${r.dropped_feedback ? `${tr("，按你的评价排除了 {0} 篇", r.dropped_feedback)}` : ""}${r.dropped_exclude ? `${tr("，按「不要」排除了 {0} 篇", r.dropped_exclude)}` : ""}${tr("。")}</p>`;
  box.querySelectorAll(".pick").forEach((row) => {
    const p = r.picks[row.dataset.i];
    let relevant = p.relevant;
    const yes = row.querySelector('[data-v="yes"]'), no = row.querySelector('[data-v="no"]');
    const save = async () => {
      const stars = row.querySelector("select").value, why = row.querySelector("input").value.trim();
      const res = await api("digest_rate", { url: p.url, title: p.title, publisher: p.publisher, interest: p.interest, relevant, stars, why });
      row.querySelector("[data-state]").innerHTML = res.error ? `<span class="bad">${esc(res.error)}</span>` : `<span class="ok">${tr("记下了")}</span>`;
    };
    yes.addEventListener("click", () => { relevant = relevant === true ? null : true; yes.classList.toggle("on", relevant === true); no.classList.remove("on", "no"); save(); });
    no.addEventListener("click", () => { relevant = relevant === false ? null : false; no.classList.toggle("on", relevant === false); no.classList.toggle("no", relevant === false); yes.classList.remove("on"); save(); });
    row.querySelector('[data-v="save"]').addEventListener("click", save);
    if (!p.direction) return;
    const which = { url: p.url, title: p.title, direction: p.direction };
    row.querySelector(".t a").addEventListener("click", () => {
      api("headlines_event", { ...which, event: "open" });
      startRead(which);
    });
    const share = row.querySelector('[data-v="share"]');
    share.addEventListener("click", () => copyLink(share, p.url, which));
  });
  reportSeen(r.picks.filter((p) => p.direction).map((p) => ({ url: p.url, direction: p.direction })));
}

// 兴趣分两层：先选大方向的气泡，再展开选具体话题（docs/specs/interest-digest.delta-layers.md 第 3 节）
let dirs = [], savedTopics = new Set(), editing = null;

async function loadInterests() {
  const r = await api("interests_layers_get");
  if (r.error) { $("#dirBubbles").innerHTML = `<div class="empty bad">${esc(r.error)}</div>`; return; }
  dirs = r.directions.map((d) => ({ ...d, topics: d.topics.map((t) => ({ ...t })) }));
  savedTopics = new Set(dirs.flatMap((d) => d.topics.filter((t) => t.checked).map((t) => `${d.name} / ${t.name}`)));
  for (const d of dirs) if (d.topics.some((t) => t.checked && t.source === "画像")) d.checked = true;
  $("#inUse").innerHTML = r.in_use.length
    ? `<p><b>${tr("现在用来挑新闻的：")}</b>${r.in_use.map((g) => tr("{0}（{1}）", esc(tr(g.direction)), g.topics.map((t) => esc(t.name) + (t.source === "画像" ? `<small class="src">${tr("画像")}</small>` : "")).join(tr("、")))).join(tr("；"))}</p>`
    : `<p class="hint">${tr("还没有兴趣。生成一次画像，画像里的兴趣就会自动拿来挑新闻。")}</p>`;
  $("#legacyNote").innerHTML = !r.layered && savedTopics.size
    ? `<p class="hint">${tr("你现在的 {0} 个兴趣是以前从对话里归纳的，放在「其他」下面，默认没选。保存新的清单之前，「为你挑的」还按它们挑。", savedTopics.size)}</p>` : "";
  editing = null;
  drawBubbles();
}

function topicCount(d) { return d.topics.filter((t) => t.checked).length; }

function drawBubbles() {
  $("#dirBubbles").innerHTML = dirs.map((d, i) => `<button class="bubble ${d.checked ? "on" : ""}" data-i="${i}">${esc(tr(d.name))}${topicCount(d) ? ` <small>${topicCount(d)}</small>` : ""}</button>`).join("");
  $("#dirBubbles").querySelectorAll(".bubble").forEach((b) => b.addEventListener("click", () => {
    const d = dirs[b.dataset.i]; d.checked = !d.checked; drawBubbles();
  }));
  $("#topicPanels").innerHTML = dirs.map((d, i) => d.checked ? `<div class="tpanel" data-i="${i}">
      <h3>${esc(tr(d.name))}</h3>
      <div class="bubbles">${d.topics.map((t, j) => (t.news || t.checked) ? `<span class="tb"><button class="bubble sm ${t.checked ? "on" : ""}" data-j="${j}">${esc(t.name)}</button><button class="link" data-edit="${j}">${tr("改")}</button>${t.source ? `<small class="src">${esc(t.source)}</small>` : ""}</span>` : "").join("")}
        <span class="tb"><input type="text" class="newTopic" placeholder="${tr("自己加一个话题")}"><button data-add="1">${tr("加")}</button></span></div>
      ${editing && editing[0] === i ? editor(d.topics[editing[1]]) : ""}
    </div>` : "").join("");
  $("#topicPanels").querySelectorAll(".tpanel").forEach((panel) => {
    const d = dirs[panel.dataset.i];
    panel.querySelectorAll("[data-j]").forEach((b) => b.addEventListener("click", () => { const t = d.topics[b.dataset.j]; t.checked = !t.checked; drawBubbles(); }));
    panel.querySelectorAll("[data-edit]").forEach((b) => b.addEventListener("click", () => {
      const key = [+panel.dataset.i, +b.dataset.edit];
      editing = editing && editing[0] === key[0] && editing[1] === key[1] ? null : key; drawBubbles();
    }));
    panel.querySelector("[data-add]").addEventListener("click", () => {
      const name = panel.querySelector(".newTopic").value.trim();
      if (!name || d.topics.some((t) => t.name === name)) return;
      d.topics.push({ name, description: "", exclude: "", search: "", source: "自己加", checked: true, news: true });
      drawBubbles();
    });
    panel.querySelectorAll(".tedit input").forEach((inp) => inp.addEventListener("input", () => { d.topics[editing[1]][inp.dataset.k] = inp.value; }));
  });
}

function editor(t) {
  return `<div class="tedit">
    <input type="text" data-k="description" value="${esc(t.description || "")}" placeholder="${tr("说明：这个话题的新闻会讲什么，带几个例子更准")}">
    <input type="text" data-k="search" value="${esc(t.search || "")}" placeholder="${tr("搜索关键词：顿号分隔（空着就用名字搜）")}">
    <input type="text" data-k="exclude" value="${esc(t.exclude || "")}" placeholder="${tr("不要：不想看的方向（可选）")}"></div>`;
}

// 画像来的兴趣不写进你的清单：点掉的记成「不用来挑新闻」，其余的自动在用
function chosenDirections() {
  return dirs.filter((d) => {
    if (!d.checked) return false;
    const own = d.topics.some((t) => t.checked && t.source !== "画像");
    const fromProfile = d.topics.some((t) => t.checked && t.source === "画像");
    return own || !fromProfile; // 只因为画像里的兴趣才亮着的方向，不当成「只选了方向」存
  }).map((d) => ({
    name: d.name, description: d.description,
    topics: d.topics.filter((t) => t.checked && t.source !== "画像").map((t) => ({ name: t.name, description: t.description, exclude: t.exclude, search: t.search })),
  }));
}
function skippedProfile() { return dirs.flatMap((d) => d.topics.filter((t) => t.source === "画像" && t.news && (!t.checked || !d.checked)).map((t) => t.name)); }

$("#addDir").addEventListener("click", () => {
  const name = $("#newDir").value.trim();
  if (!name || dirs.some((d) => d.name === name)) return;
  dirs.splice(Math.max(dirs.length - 1, 0), 0, { name, description: "", checked: true, topics: [] });
  $("#newDir").value = ""; drawBubbles();
});

$("#previewInterests").addEventListener("click", () => {
  const chosen = chosenDirections();
  const after = new Set([...chosen.flatMap((d) => d.topics.length ? d.topics.map((t) => `${d.name} / ${t.name}`) : [`${d.name}${tr("（只选方向）")}`]),
    ...dirs.flatMap((d) => d.checked ? d.topics.filter((t) => t.checked && t.source === "画像").map((t) => `${d.name} / ${t.name}`) : [])]);
  const added = [...after].filter((x) => !savedTopics.has(x)), removed = [...savedTopics].filter((x) => !after.has(x));
  const profileOn = dirs.some((d) => d.checked && d.topics.some((t) => t.checked && t.source === "画像"));
  if (!chosen.length && !profileOn) { $("#interestResult").innerHTML = `<div class="term"><span class="err">${tr("一个兴趣都没选")}</span></div>`; return; }
  $("#interestResult").innerHTML = `<div class="answer"><b>${tr("要保存的改动")}</b>
      <p>${tr("加上（{0}）：", added.length)}${added.map(esc).join(tr("；")) || tr("无")}</p>
      <p>${tr("去掉（{0}）：", removed.length)}${removed.map(esc).join(tr("；")) || tr("无")}</p>
      <button class="primary" id="confirmInterests">${tr("确认保存")}</button></div>`;
  $("#confirmInterests").addEventListener("click", async () => {
    const r = await api("interests_layers_save", { directions: chosen, skip: skippedProfile() });
    $("#interestResult").innerHTML = r.error ? `<div class="term"><span class="err">${esc(r.error)}</span></div>` : `<div class="answer">${tr("已保存 {0} 个方向、{1} 个话题。旧配置已备份。", r.directions, r.topics)}</div>`;
    if (!r.error) { loadInterests(); run("digest_picks"); }
  });
});

$("#calibrateBtn").addEventListener("click", async () => {
  const out = $("#calibrateOut");
  out.innerHTML = `<div class="empty">${tr("在打分……")}</div>`;
  const r = await api("digest_calibrate", { days: 7 });
  if (r.error) { out.innerHTML = `<div class="empty bad">${esc(r.error)}</div>`; return; }
  out.innerHTML = `<p class="hint">${tr("最近 7 天 {0} 篇。每篇和你兴趣的最高分：一半在 {1} 以下，九成在 {2} 以下。现在的门槛是 {3}。", r.items, r.median.toFixed(2), r.p90.toFixed(2), r.current.toFixed(2))}</p>` +
    r.bands.map((b, i) => `<div class="band"><div class="row"><b>${b.low.toFixed(2)}${b.high === null ? tr(" 以上") : "–" + b.high.toFixed(2)}</b><span class="hint" style="margin:0">${b.count} ${tr("篇")}</span>
        ${b.count ? `<button data-i="${i}">${tr("从这里开始")}</button>` : ""}</div>
        ${b.samples.map((p) => `<div class="m">${p.score.toFixed(2)} · <a href="${esc(p.url)}" target="_blank" rel="noopener noreferrer">${esc(p.title)}</a> · ${esc(p.interest)}</div>`).join("")}</div>`).join("") +
    `<div id="calibrateResult"></div>`;
  out.querySelectorAll(".band button").forEach((b) => b.addEventListener("click", async () => {
    const low = r.bands[b.dataset.i].low;
    const res = await api("digest_set_min", { value: low });
    $("#calibrateResult").innerHTML = res.error ? `<div class="term"><span class="err">${esc(res.error)}</span></div>` : `<div class="answer">${tr("门槛改成了 {0}，下次挑新闻起生效。", low.toFixed(2))}</div>`;
  }));
});

// ---------- 设置 ----------
let cfg = null;

function statusLine(ok, text) { return `<div class="status-line"><b class="${ok ? "ok" : "warn"}">${ok ? "✓" : "!"}</b> ${text}</div>`; }

function drawStatus(check, envNames) {
  const l = check.llm, h = check.headlines;
  $("#cfgStatus").innerHTML = `<h2>${tr("现在的状态")}</h2>` +
    (l.ok ? statusLine(!l.text_key_missing, l.text_key_missing ? tr("AI 服务已配置，但 key 还没设置") : tr("AI 服务已配置")) : statusLine(false, tr("AI 服务：") + esc(l.error))) +
    (l.ok ? statusLine(l.has_embed, l.has_embed ? tr("向量模型已配置") : tr("没有配置向量模型（新闻雷达默认需要）")) : "") +
    (h.ok ? statusLine(true, tr("新闻雷达已配置")) : statusLine(false, tr("新闻雷达：") + esc(h.error))) +
    `<p class="hint">${tr("这个 vault 的 .env 里已有的 key：")}${envNames.length ? envNames.map((n) => `<span class="chip">${esc(n)}</span>`).join("") : tr("无")}${tr("（只显示名字）")}</p>`;
}

async function loadSettings() {
  const r = await api("config_get");
  if (r.error) { $("#cfgStatus").innerHTML = `<div class="empty bad">${esc(r.error)}</div>`; return; }
  cfg = r;
  drawStatus(r.check, r.env_names);
  $("#cfgText").value = r.text; $("#cfgPath").textContent = r.path;
  $("#presetChips").innerHTML = `<span class="hint">${tr("服务商：")}</span>` + r.presets.map((p, i) => `<button data-i="${i}">${esc(p.name)}</button>`).join("");
  $("#presetChips").querySelectorAll("button").forEach((b) => b.addEventListener("click", () => {
    const p = r.presets[b.dataset.i];
    $("#llmProvider").value = p.provider; $("#llmModel").value = p.model; $("#llmBase").value = p.api_base; $("#llmKeyEnv").value = p.api_key_env;
    $("#llmNoThinking").checked = !!p.no_thinking;
    if (!p.model) $("#llmModel").focus();
    keyState();
  }));
  const l = r.llm || {}, e = l.embed || null, h = r.headlines || {};
  $("#llmOn").checked = !!r.llm;
  $("#llmProvider").value = l.provider || "openai_compatible"; $("#llmModel").value = l.model || "";
  $("#llmBase").value = l.api_base || ""; $("#llmKeyEnv").value = l.api_key_env || "";
  $("#llmNoThinking").checked = !!(l.extra_body && l.extra_body.thinking && l.extra_body.thinking.type === "disabled");
  $("#embOn").checked = r.headlines ? (h.cluster || "embed") === "embed" : true;
  $("#embModel").value = e ? e.model || "" : "bge-m3"; $("#embBase").value = e ? e.api_base || "" : "http://127.0.0.1:11434/v1";
  $("#hlOn").checked = !!r.headlines;
  $("#hlMin").value = h.min_sources || 3; $("#hlWindow").value = h.window_hours || 36; $("#hlSim").value = h.similarity ?? "";
  const is = h.interest_search || {};
  $("#isOn").checked = !!is.enabled; $("#isLang").value = is.lang || "zh-CN";
  syncForms(); keyState(); loadOllama(); loadWhere();
}

function syncForms() {
  $("#llmForm").classList.toggle("disabled", !$("#llmOn").checked);
  $("#embForm").classList.toggle("disabled", !$("#embOn").checked);
  $(".isearch").classList.toggle("disabled", !$("#hlOn").checked);
}

function keyState() {
  const name = $("#llmKeyEnv").value.trim();
  $("#keyState").innerHTML = !name ? tr("这个服务不需要 key") : cfg && cfg.env_names.includes(name) ? `<span class="ok">${esc(name)} ${tr("已设置")}</span>` : `<span class="warn">${esc(name)} ${tr("还没设置")}</span>`;
}

let ollamaTimer;
async function loadOllama() {
  clearTimeout(ollamaTimer);
  if (!$("#manage-settings").classList.contains("on") || !$("#tab-manage").classList.contains("on")) return;
  const r = await api("setup_ollama");
  const box = $("#ollamaDownload");
  if (r.error) { $("#ollamaState").textContent = r.error; box.textContent = ""; return; }
  $("#ollamaModels").innerHTML = r.models.map((name) => `<option value="${esc(name.replace(/:latest$/, ""))}">`).join("");
  const emb = r.embedding_models;
  $("#ollamaState").innerHTML = !r.running ? `<span class="warn">${tr("Ollama 没有开着（或没装）。打开 Ollama 后点“重新读取”。")}</span>`
    : emb.length ? `<span class="ok">${tr("Ollama 在运行")}</span>${tr("，可用的向量模型：")}${emb.map((n) => `<span class="chip">${esc(n)}</span>`).join("")}`
    : `<span class="warn">${tr("Ollama 在运行，但没有向量模型。")}</span>`;
  if (!r.running || r.has_embed) { box.textContent = ""; return; }
  if (r.pull.state === "running") {
    const pct = r.pull.total ? Math.round(r.pull.completed * 100 / r.pull.total) : 0;
    box.textContent = tr("正在下载 {0}：{1} {2}%", r.model, r.pull.message, pct);
    ollamaTimer = setTimeout(loadOllama, 1500);
    return;
  }
  const button = document.createElement("button");
  button.textContent = tr("下载（{0}）", r.size);
  button.addEventListener("click", async () => {
    button.disabled = true;
    const result = await api("setup_pull");
    if (result.error) { box.textContent = result.error; return; }
    await loadOllama();
  });
  box.replaceChildren(button);
  if (r.pull.state === "failed") box.append(r.pull.message);
}

function formPayload() {
  const embedOn = $("#embOn").checked;
  return {
    llm: { enabled: $("#llmOn").checked, no_thinking: $("#llmNoThinking").checked, provider: $("#llmProvider").value, model: $("#llmModel").value, api_base: $("#llmBase").value, api_key_env: $("#llmKeyEnv").value,
      embed: { enabled: embedOn, model: $("#embModel").value, api_base: $("#embBase").value } },
    headlines: { enabled: $("#hlOn").checked, min_sources: $("#hlMin").value, window_hours: $("#hlWindow").value, similarity: $("#hlSim").value,
      cluster: embedOn ? "embed" : "lexical",
      interest_search: { enabled: $("#isOn").checked, lang: $("#isLang").value } },
  };
}

function saved(box, r) {
  if (r.error) { box.innerHTML = `<div class="term"><span class="err">${esc(r.error)}</span></div>`; return false; }
  box.innerHTML = `<div class="answer">${tr("已保存。旧文件备份在")} ${esc(r.backup)}</div>`;
  return true;
}

async function saveForm() {
  if ($("#llmOn").checked && !$("#llmModel").value.trim()) { $("#saveResult").innerHTML = `<div class="term"><span class="err">${tr("请填写模型名")}</span></div>`; return false; }
  const r = await api("config_save_form", formPayload());
  const ok = saved($("#saveResult"), r);
  if (ok) { await loadSettings(); refreshHome(); }
  return ok;
}

$("#saveForm").addEventListener("click", saveForm);
document.querySelectorAll("[data-goto]").forEach((b) => b.addEventListener("click", async () => {
  if (!(await saveForm())) return;
  const action = b.dataset.goto;
    showManage(action === "llm_test" ? "ai" : "news");
  run(action, document.querySelector(`[data-run="${action}"]`));
}));
$("#saveKey").addEventListener("click", async () => {
  const name = $("#llmKeyEnv").value.trim(), value = $("#llmKey").value.trim();
  if (!name) { $("#keyState").innerHTML = `<span class="warn">${tr("先填“key 放在哪个变量”")}</span>`; return; }
  const r = await api("env_set_key", { name, value });
  $("#llmKey").value = "";
  if (r.error) { $("#keyState").innerHTML = `<span class="bad">${esc(r.error)}</span>`; return; }
  cfg.env_names = r.env_names; keyState();
  $("#keyState").innerHTML += r.gitignored ? tr("（.env 已被 .gitignore 排除，不会进 Git）") : `<span class="bad">${tr("注意：.gitignore 里没有 .env")}</span>`;
  loadSettings();
});
$("#gotoSources").addEventListener("click", () => showManage("news"));
$("#saveRaw").addEventListener("click", async () => {
  const r = await api("config_save_raw", { text: $("#cfgText").value });
  if (saved($("#rawResult"), r)) { loadSettings(); refreshHome(); }
});
$("#openCfg").addEventListener("click", () => api("open_config"));
$("#revealCfg").addEventListener("click", () => api("open_config", { reveal: true }));
$("#reloadCfg").addEventListener("click", loadSettings);
for (const id of ["llmOn", "embOn", "hlOn"]) $("#" + id).addEventListener("change", syncForms);
$("#llmKeyEnv").addEventListener("input", keyState);

function syncThinking() { $("#thinkWrap").style.display = $("#impPlatform").value === "claude" ? "" : "none"; }

const CONFIRM = {
  db_rebuild: tr("确定重建数据库吗？抓到的报道、向量和画像观察都会清掉，下次运行时重新抓、重新分析。"),
  profile_run: tr("确定把第 1 步列出的内容发给文本模型吗？"),
};
document.querySelectorAll("[data-run]").forEach((b) => b.addEventListener("click", () => {
  if (CONFIRM[b.dataset.run] && !confirm(CONFIRM[b.dataset.run])) return;
  run(b.dataset.run, b);
}));
// ---------- 导航：今天 · 我 · 找 · 管理 ----------
// ---------- 兴趣看板（docs/specs/dashboard.md） ----------
let dashLoaded = false;
function dashChange(x) {
  if (Math.abs(x) < 0.005) return "";
  return x > 0 ? ` ↑${x.toFixed(2)}` : ` ↓${(-x).toFixed(2)}`;
}
async function loadDashboard() {
  dashLoaded = true;
  const box = $("#dashView");
  const r = await api("dashboard");
  if (r.error) { box.innerHTML = `<div class="empty">${esc(r.error)}</div>`; return; }
  const none = (s) => `<div class="empty">${s}</div>`;
  const w = r.week;
  const tiles = [
    [w.seen, tr("看到的大事")], [w.opened, tr("点开")], [Math.round(w.read_seconds / 60), tr("读了（分钟）")],
    [w.clips, tr("剪藏")], [w.asked, tr("问了 AI")], [`${w.useful}/${w.rated}`, tr("评价有用")],
  ].map(([n, k]) => `<div><b>${esc(String(n))}</b><span>${k}</span></div>`).join("");

  const max = Math.max(2, ...r.weights.map((x) => x.value));
  const weights = r.weights.map((x) => {
    const pct = x.hidden ? 0 : (x.value / max) * 100;
    const ch = dashChange(x.change);
    const tip = x.hidden ? `${x.direction}${tr("：不看这类")}`
      : `${x.direction}${tr("：权重 {0}，7 天", x.value.toFixed(2))}${ch || tr("没变")}${tr("，这 4 周主动动作 {0} 次", r.active[x.direction] || 0)}`;
    const bar = pct ? `<rect class="dz-bar" x="0" y="6" width="${pct.toFixed(2)}" height="10" rx="2"></rect>` : "";
    return `<div class="dash-row"><span>${esc(tr(x.direction))}</span>
      <svg viewBox="0 0 100 22" preserveAspectRatio="none"><title>${esc(tip)}</title>
      <rect class="dz-track" x="0" y="6" width="100" height="10" rx="2"></rect>${bar}</svg>
      <span class="num">${x.hidden ? tr("不看") : x.value.toFixed(2) + ch}</span></div>`;
  }).join("") + (r.untouched ? `<p class="hint">${tr("其余 {0} 个方向还没动过。", r.untouched)}</p>` : "");

  const trends = r.trends.map((t) => {
    const top = Math.max(...t.weeks, 1), n = t.weeks.length;
    const pts = t.weeks.map((v, i) => [((i + 0.5) / n) * 100, 20 - (v / top) * 17]);
    const line = pts.map((p) => p.map((v) => v.toFixed(2)).join(",")).join(" ");
    const last = pts[pts.length - 1];
    const hits = t.weeks.map((v, i) => `<rect class="dz-hit" x="${(i / n) * 100}" y="0" width="${100 / n}" height="22"><title>${esc(r.weeks[i])} ${tr("那周：{0} 次", v)}</title></rect>`).join("");
    return `<div class="dash-row trend"><span>${esc(tr(t.direction))}</span>
      <svg viewBox="0 0 100 22" preserveAspectRatio="none"><polygon class="dz-area" points="${pts[0][0]},20 ${line} ${last[0]},20"></polygon>
      <polyline class="dz-line" points="${line}" vector-effect="non-scaling-stroke"></polyline>${hits}</svg>
      <span class="lbl">${esc(t.label)}</span></div>`;
  }).join("");

  const rmax = Math.max(1, ...r.rated.map((x) => x.useful + x.useless));
  const rated = r.rated.map((x) => {
    const u = (x.useful / rmax) * 100, b = (x.useless / rmax) * 100;
    const good = u ? `<rect class="dz-bar" x="0" y="6" width="${u.toFixed(2)}" height="10" rx="2"></rect>` : "";
    const bad = b ? `<rect class="dz-bar dz-off" x="${(u ? u + 0.6 : 0).toFixed(2)}" y="6" width="${b.toFixed(2)}" height="10" rx="2"></rect>` : "";
    return `<div class="dash-row"><span>${esc(x.interest)}</span>
      <svg viewBox="0 0 100 22" preserveAspectRatio="none"><title>${esc(x.interest)}${tr("：有用 {0}，没用", x.useful)} ${x.useless}</title>${good}${bad}</svg>
      <span class="num">${Math.round(x.rate * 100)}%</span></div>`;
  }).join("");
  const now = r.min_score != null ? `${tr("（现在 {0}）", r.min_score.toFixed(2))}` : "";
  const threshold = r.rated_total < 30 ? `${tr("共 {0} 条评价，满 30 条以后给建议门槛{1}。", r.rated_total, now)}`
    : r.suggested == null ? `${tr("共 {0} 条评价，这次算不出建议门槛{1}。", r.rated_total, now)}`
    : `${tr("共 {0} 条评价，建议门槛 {1}{2}。", r.rated_total, r.suggested.toFixed(2), now)}`;

  const daily = r.daily.map((d) => `<li>${esc(d.day.slice(5))} ` + d.items.map((i) => {
    const notes = [i.direction, i.reason === "推荐" ? "" : i.reason, i.opened ? tr("点开了") : tr("没点开")].filter(Boolean);
    return `${esc(i.title)}<span class="hint" style="margin:0">${tr("（{0}）", notes.map(esc).join(" · "))}</span>`;
  }).join(tr("、")) + "</li>").join("");
  const quote = (names) => names.map((n) => tr("「{0}」", esc(n))).join(tr("、"));
  const changes = r.changes.map((c) => {
    const what = c.first ? `${tr("第一次保存，{0} 个话题", c.added.length)}`
      : [c.added.length ? tr("加了") + quote(c.added) : "", c.removed.length ? tr("去掉了") + quote(c.removed) : ""].filter(Boolean).join(tr("，"));
    return `<li>${esc(c.saved)} ${esc(tr(c.source))}${tr("：")}${what}</li>`;
  }).join("");

  box.innerHTML = `<div class="dash-tiles">${tiles}</div>
    <h4>${tr("兴趣分布")}</h4>${weights || none(tr("还没有兴趣方向。"))}
    <h4>${tr("最近 12 周")}</h4>${r.trends.length ? `<div class="axis"><span>${esc(r.weeks[0])}</span><span>${tr("现在")}</span></div>${trends}<p class="hint">${tr("每周的主动动作：点开、多看、有用、复制、剪藏、问了 AI。每行按自己最多的那周缩放，鼠标放上去看次数。")}</p>` : none(tr("最近 12 周还没有主动动作。"))}
    <h4>${tr("评价")}</h4>${r.rated.length ? `<div class="legend"><span><i style="background:var(--accent)"></i>${tr("有用")}</span><span><i style="background:var(--faint)"></i>${tr("没用")}</span></div>${rated}<p class="hint">${threshold}</p>` : none(tr("还没有评价。"))}
    <h4>${tr("每天挑的（最近 7 天）")}</h4>${daily ? `<ul>${daily}</ul>` : none(tr("还没有每天挑的。"))}
    <h4>${tr("兴趣清单的变化")}</h4>${changes ? `<ul>${changes}</ul>` : none(tr("还没有保存过兴趣清单。"))}
    <h4>${tr("说的和看的对不上")}</h4>${r.gaps.length ? `<ul>${r.gaps.map((g) => `<li>${esc(g)}</li>`).join("")}</ul>` : none(tr("还没有发现对不上的地方。"))}
    <p class="hint">${tr("更新于")} ${esc(r.updated)}</p>`;
}
document.addEventListener("click", async (e) => {
  if (e.target.id !== "dashWrite") return;
  const r = await api("dashboard_write");
  e.target.textContent = r.error ? tr("没写成：") + r.error : r.skipped ? tr("跳过：") + r.skipped : `${tr("已")}${r.created ? tr("新建") : tr("更新")} ${r.path}`;
});

// ---------- 设置：文件存在哪（onboarding.delta-reorder.md 第 7 节） ----------
async function loadWhere() {
  const box = $("#whereBox");
  const r = await api("vault_folders");
  if (r.error) { box.innerHTML = `<div class="empty bad">${esc(r.error)}</div>`; return; }
  box.innerHTML = r.folders.map((f) => `<div class="where"><b>${esc(f.label)}</b><code>${esc(f.path)}</code>${f.exists ? `<button data-open="${esc(f.name)}">${f.name === "vault" ? tr("打开文件夹") : tr("打开")}</button>` : `<span class="hint" style="margin:0">${tr("还没有")}</span>`}</div>`).join("")
    + `<div class="row"><button class="link" id="whereSwitch">${tr("换一个知识库")}</button><span class="hint" id="whereOut"></span></div>`;
  box.querySelectorAll("[data-open]").forEach((b) => b.addEventListener("click", async () => {
    const x = await api("open_folder", { name: b.dataset.open });
    $("#whereOut").textContent = x.error || "";
  }));
  $("#whereSwitch").addEventListener("click", () => showManage("vault"));
}

// ---------- 管理 → 新闻雷达 → 新闻源（onboarding.delta-reorder.md 第 4、5 节） ----------
async function loadSources() {
  const box = $("#srcBox");
  const r = await api("sources_get");
  if (r.error) { box.innerHTML = `<div class="empty bad">${esc(r.error)}</div>`; return; }
  if (!r.enabled) {
    box.innerHTML = `<p class="hint">${tr("还没配新闻源。可以先用一组推荐的：国际新闻、科技、AI、科学，加上你所在地区的。")}</p>
      <div class="row"><button class="primary" id="srcDefaults">${tr("用推荐的一组")}</button></div><div id="srcOut"></div>`;
    $("#srcDefaults").addEventListener("click", async () => { const x = await api("sources_defaults"); if (x.error) return srcSay(x.error); loadSources(); refreshHome(); });
    return;
  }
  const rec = r.recommended.length ? `<div class="src-rec"><b>${tr("根据你的兴趣，推荐开这几组：")}</b><div>${r.recommended.map((g) => `<span class="tb"><button class="bubble sm" data-rec-on="${esc(g.key)}">${tr("开")} ${esc(g.name)}</button><small class="src">${tr("因为「{0}」", esc(g.because))}</small><button class="link" data-rec-x="${esc(g.key)}">${tr("不要")}</button></span>`).join("")}</div></div>` : "";
  const groups = r.groups.map((g) => `<div class="src-group"><div class="fgroup">${esc(g.name)} <span class="hint">${tr("已开 {0} / 共 {1}", g.on, g.total)}</span></div>${g.note ? `<p class="hint" style="margin:0">${esc(g.note)}</p>` : ""}
    <div class="bubbles">${g.sources.map((x) => `<button class="bubble sm ${x.on ? "on" : ""}" title="${esc(x.detail)}" data-src="${esc(x.key)}" data-on="${x.on ? 1 : 0}">${esc(x.label)}</button>`).join("")}</div></div>`).join("");
  const others = r.others.length ? `<div class="fgroup">${tr("自己加的")}</div>${r.others.map((o) => `<div class="where"><b>${esc(o.name)}</b><code>${esc(o.detail)}</code><button data-src="${esc(o.key)}" data-on="1">${tr("删除")}</button></div>`).join("")}` : "";
  box.innerHTML = rec + `<div class="row"><label>${tr("地区")}<select id="srcRegion">${r.regions.map((x) => `<option value="${esc(x.code)}" ${x.code === r.region ? "selected" : ""}>${esc(x.name)}</option>`).join("")}</select></label>
      <span class="hint">${tr("按兴趣搜新闻时搜哪里的；改了不会增删已开的源。")}</span></div>
    <p class="hint">${tr("点一下开或关，马上保存（旧配置备份在 .eia\\config.yaml.bak）。同一家媒体的几个源只算一家。")}</p>${groups}${others}
    <h4>${tr("自己加一个")}</h4>
    <div class="row"><input type="text" id="srcUrl" placeholder="${tr("网站地址或 RSS 地址，例如 theverge.com")}" spellcheck="false"><button id="srcFind">${tr("找一找")}</button></div>
    <div class="row"><input type="text" id="srcQuery" placeholder="${tr("或者按关键词搜 Google News，例如 Malaysia car insurance")}" spellcheck="false"><button id="srcAddQuery">${tr("加上")}</button></div>
    <div id="srcOut"></div>`;
  const after = async (x) => { if (x.error) return srcSay(x.error); loadSources(); };
  box.querySelectorAll("[data-src]").forEach((b) => b.addEventListener("click", async () => after(await api("sources_toggle", { key: b.dataset.src, on: b.dataset.on !== "1" }))));
  box.querySelectorAll("[data-rec-on]").forEach((b) => b.addEventListener("click", async () => after(await api("sources_toggle", { group: b.dataset.recOn, on: true }))));
  box.querySelectorAll("[data-rec-x]").forEach((b) => b.addEventListener("click", async () => after(await api("sources_dismiss", { group: b.dataset.recX }))));
  $("#srcRegion").addEventListener("change", async (e) => after(await api("sources_region", { region: e.target.value })));
  $("#srcAddQuery").addEventListener("click", async () => after(await api("sources_add", { query: $("#srcQuery").value })));
  const find = async () => {
    srcSay(tr("正在找……"), true);
    const f = await api("sources_discover", { url: $("#srcUrl").value });
    if (f.error) return srcSay(f.error);
    $("#srcOut").innerHTML = `<div class="src-found"><b>${tr("找到了：{0}，最近 {1} 篇", esc(f.title), f.count)}</b><div class="hint" style="margin:0">${esc(f.url)}</div>
      <ul>${f.titles.map((t) => `<li>${esc(t)}</li>`).join("")}</ul><div class="row"><button class="primary" id="srcAdd">${tr("加上")}</button></div></div>`;
    $("#srcAdd").addEventListener("click", async () => after(await api("sources_add", { url: f.url, publisher: f.title })));
  };
  $("#srcFind").addEventListener("click", find);
  $("#srcUrl").addEventListener("keydown", (e) => { if (e.key === "Enter") find(); });
}
function srcSay(text, ok = false) { $("#srcOut").innerHTML = `<div class="out ${ok ? "good" : "fail"}"><pre>${esc(text)}</pre></div>`; }

// ---------- 开始使用（docs/specs/onboarding.delta-first-search.md） ----------
const SETUP_STEPS = [tr("知识库放在哪"), tr("导入对话"), tr("试试搜索")];
// 浏览器插件的安装说明（以后上架了换成商店链接）
const PLUGIN_URL = LANG === "en"
  ? "https://github.com/CaoLongyang/everything-in-ai/blob/main/README.en.md#sync-chatgpt-claude-and-gemini-daily-browser-extension"
  : "https://github.com/CaoLongyang/everything-in-ai#%E6%AF%8F%E5%A4%A9%E8%87%AA%E5%8A%A8%E5%90%8C%E6%AD%A5-chatgptclaudegemini%E6%B5%8F%E8%A7%88%E5%99%A8%E6%8F%92%E4%BB%B6";
let setupState = null, setupStep = 0, setupStarted = false, setupDraft = 0, activeVault = "";
const legacySetupVault = store("eia.vault");
let forceSetup = location.hash === "#setup";
function legacySetupComplete(vault) { return legacySetupVault === vault && store("eia.setupDone") === "1"; }

function setupShell(body, actions) {
  // 做完的步可以点，跳回那一步；还没做到的不能点
  const dots = SETUP_STEPS.map((name, i) => `<span class="${i < setupStep ? "done" : i === setupStep ? "now" : ""}" title="${esc(name)}"${i < setupStep ? ` data-goto-step="${i}"` : ""}>${i < setupStep ? "✓" : i + 1}</span>`).join("");
  $("#setupBox").innerHTML = `<div class="setup-dots">${dots}</div>
    <h3>${setupStep + 1}. ${esc(SETUP_STEPS[setupStep])}</h3>${body}
    <div class="row setup-actions">${actions}${setupStep > 0 ? `<button class="link" id="setupBack">${tr("上一步")}</button>` : ""}</div>
    <div id="setupOut"></div>`;
  const back = $("#setupBack");
  if (back) back.addEventListener("click", () => goSetup(setupStep - 1));
  document.querySelectorAll("#setupBox [data-goto-step]").forEach((d) => d.addEventListener("click", () => {
    if (!$("#setupBox .setup-actions button:disabled")) goSetup(+d.dataset.gotoStep);
  }));
}
function setupSay(text, ok = true) { $("#setupOut").innerHTML = `<div class="out ${ok ? "good" : "fail"}"><pre>${esc(text)}</pre></div>`; }
async function setupCall(action, params = {}) {
  const r = await api(action, params);
  if (r.error) { setupSay(r.error, false); return null; }
  return r;
}
function goSetup(step) {
  setupStep = Math.max(0, Math.min(step, SETUP_STEPS.length - 1));
  store("eia.setupStep", String(setupStep));
  [setupVault, setupImport, setupDone][setupStep]();
}
async function startSetup() {
  const vault = $("#vault").value.trim();
  const response = await api("setup_state");
  if (vault !== $("#vault").value.trim()) return;
  setupState = response;
  if (setupState.error) { $("#setupBox").innerHTML = `<div class="empty">${esc(setupState.error)}</div>`; return; }
  const saved = parseInt(store("eia.setupStep") || "1", 10);
  goSetup(setupState.vault ? (forceSetup ? 0 : saved === 2 ? 2 : 1) : 0);
}

function setupVault() {
  const current = $("#vault").value.trim() || setupState.default_vault;
  let zone = (setupState.vault && setupState.vault.timezone) || setupState.timezone;
  setupShell(`<p class="hint">${tr("所有东西都放在这个文件夹里，是一堆普通的 Markdown 文件，Obsidian、记事本都能打开。已经有知识库就选它。")}</p>
    <div class="row"><input type="text" id="setupPath" value="${esc(current)}" spellcheck="false" style="flex:1 1 320px"></div>
    <div class="row"><button class="link" id="setupBrowse">${tr("换一个文件夹")}</button></div><div id="setupFolders"></div>
    <p class="hint setup-tz">${tr("时区：")}<b id="setupTzName">${esc(zone)}</b> <button class="link" id="setupTzEdit">${tr("（改）")}</button> ${tr("文件名里的日期、每天几点跑都按它算，导入之前要定好。")}</p>
    <div class="row" id="setupTzRow" hidden><select id="setupTz">${setupState.timezones.map((z) => `<option ${z === zone ? "selected" : ""}>${esc(z)}</option>`).join("")}</select></div>`,
    `<button class="primary" id="setupOk">${tr("用这个文件夹")}</button>`);
  $("#setupTzEdit").addEventListener("click", () => { $("#setupTzRow").hidden = false; $("#setupTz").focus(); });
  $("#setupTz").addEventListener("change", (e) => { zone = e.target.value; $("#setupTzName").textContent = zone; });
  $("#setupBrowse").addEventListener("click", async () => {
    // 先用系统自带的选文件夹窗口；弹不出来就用页面里的列表（第 6 节）
    const picked = window.EIA_DEMO ? { fallback: true } : await api("setup_pick_folder", { path: $("#setupPath").value });
    if (picked.error || picked.fallback) return browseFolders($("#setupPath").value);
    if (picked.path) $("#setupPath").value = picked.path;
  });
  $("#setupOk").addEventListener("click", async () => {
    const r = await setupCall("setup_vault", { path: $("#setupPath").value, timezone: zone });
    if (!r) return;
    if (activeVault !== r.path) setupDraft = 0;
    activeVault = r.path;
    $("#vault").value = r.path;
    useVault();
    setupState = await api("setup_state");
    goSetup(1);
  });
}
async function browseFolders(path) {
  const r = await api("setup_folders", { path });
  if (r.error) return;
  $("#setupFolders").innerHTML = `<div class="folders"><div class="hint" style="margin:0">${esc(r.path)}</div>
    ${r.parent ? `<button data-dir="${esc(r.parent)}">${tr("⬆ 上一层")}</button>` : ""}
    <button data-use="${esc(r.path)}" class="primary">${tr("就用这里")}</button>
    ${r.folders.map((f) => `<button data-dir="${esc(f.path)}">📁 ${esc(f.name)}${f.vault ? ` <span class="chip">${tr("知识库")}</span>` : ""}</button>`).join("")}</div>`;
  $("#setupFolders").querySelectorAll("[data-dir]").forEach((b) => b.addEventListener("click", () => browseFolders(b.dataset.dir)));
  $("#setupFolders").querySelectorAll("[data-use]").forEach((b) => b.addEventListener("click", () => {
    const sep = b.dataset.use.includes("\\") ? "\\" : "/";
    const chosen = b.dataset.use;
    $("#setupPath").value = /eia-vault$/.test(chosen) ? chosen : chosen.replace(/[\\/]$/, "") + sep + "eia-vault";
    $("#setupFolders").innerHTML = "";
  }));
}

async function setupImport() {
  const vault = $("#vault").value.trim();
  const r = await api("exports");
  if (setupStep !== 1 || $("#vault").value.trim() !== vault) return;
  setupShell(`<p class="hint">${tr("把 ChatGPT、Claude、Gemini 的导出包（zip，不用解压）")}<b>${tr("拖到下面的框里")}</b>${tr("，会自动认出是哪家，可以一次拖几个。\n    还没有导出包：ChatGPT 在「设置 → 数据控制 → 导出数据」，Claude 在「设置 → 隐私 → 导出数据」，收到邮件后下载；Gemini 用浏览器插件导出。")}</p>
    <div class="drop" id="setupDrop">${tr("把导出包拖到这里，或者")} <label class="link"><input type="file" id="setupFile" accept=".zip" multiple hidden>${tr("选择文件")}</label></div>
    ${(r.files || []).length ? `<p class="hint">${tr("「下载」文件夹里最近的 zip：")}</p><div class="row">${r.files.map((f) => `<button data-zip="${esc(f.path)}">${esc(f.name)} <span class="chip">${f.mb} MB</span></button>`).join("")}</div>` : ""}
    <div class="setup-results" id="setupResults"></div>
    <div id="setupArchive" aria-live="polite"></div>
    <p class="hint">${tr("不想每次都手动导出？装上 eia 的浏览器插件，它每天自动把更新过的对话同步过来。")} <a href="${PLUGIN_URL}" target="_blank" rel="noopener">${tr("怎么装 →")}</a></p>`,
    `<button class="primary" id="setupSearchNow" hidden>${tr("搜一句你说过的话")}</button><button id="setupOk" hidden>${tr("下一步")}</button><button class="link" id="setupSkip">${tr("先跳过")}</button>`);
  const results = $("#setupResults");
  const search = $("#setupSearchNow"), skip = $("#setupSkip"), next = $("#setupOk");
  let pending = 0, queue = Promise.resolve();
  async function updateArchive() {
    const count = await loadArchive("#setupArchive");
    if (!results.isConnected) return;
    search.hidden = count === 0 && setupDraft === 0;
    skip.hidden = !search.hidden;
    next.hidden = search.hidden;
  }
  function enqueue(task) {
    pending++;
    const nav = $("#setupBox").querySelectorAll(".setup-actions button");
    nav.forEach((button) => { button.disabled = true; });
    queue = queue.then(async () => {
      if (results.isConnected && $("#vault").value.trim() === vault) await task();
    }).catch((error) => {
      show(line(""), { error: String(error) });
    }).finally(async () => {
      if (--pending === 0 && results.isConnected) {
        await updateArchive();
        if (!pending) nav.forEach((button) => { button.disabled = false; });
      }
    });
  }
  const line = (text) => { const div = document.createElement("div"); div.className = "out"; div.innerHTML = `<pre>${esc(text)}</pre>`; results.appendChild(div); return div; };
  const show = (div, res) => {
    if (!results.isConnected || $("#vault").value.trim() !== vault) return;
    if (res.error) { div.className = "out fail"; div.innerHTML = `<pre>${esc(res.error)}</pre>`; return; }
    setupDraft = Math.max(setupDraft, res.created + res.updated + (res.unchanged || 0));
    div.className = "out good";
    div.innerHTML = `<pre>${esc(tr("从 {0} 导入了 {1} 个对话（更新 {2} 个，跳过 {3} 个）", res.platform, res.created, res.updated, res.skipped))}</pre>`
      + (res.detail ? `<details><summary>${tr("技术细节")}</summary><pre>${esc(res.detail)}</pre></details>` : "");
  };
  results.closest("#setupBox").querySelectorAll("[data-zip]").forEach((b) => b.addEventListener("click", () => enqueue(async () => {
    const div = line(tr("{0}：正在导入……", b.dataset.zip.split(/[\\/]/).pop()));
    show(div, await api("setup_import", { path: b.dataset.zip }));
  })));
  // 用 XMLHttpRequest 才拿得到上传进度（fetch 拿不到）
  const uploadOne = (file) => new Promise((resolve) => {
    const div = line(tr("{0}：上传中 {1}%", file.name, 0));
    if (window.EIA_DEMO) { show(div, { error: window.EIA_DEMO.readonly }); resolve(); return; }
    const xhr = new XMLHttpRequest();
    xhr.open("POST", `/upload?name=${encodeURIComponent(file.name)}&vault=${encodeURIComponent($("#vault").value.trim())}`);
    xhr.setRequestHeader("X-Playground-Token", TOKEN);
    xhr.setRequestHeader("X-Eia-Lang", LANG);
    xhr.upload.onprogress = (e) => { if (e.lengthComputable) div.innerHTML = `<pre>${esc(tr("{0}：上传中 {1}%", file.name, Math.round((e.loaded / e.total) * 100)))}</pre>`; };
    xhr.upload.onload = () => { div.innerHTML = `<pre>${esc(tr("{0}：正在整理……", file.name))}</pre>`; };
    xhr.onload = () => {
      let res;
      try { res = JSON.parse(xhr.responseText); } catch { res = { error: `${tr("上传失败：")}HTTP ${xhr.status}` }; }
      show(div, res); resolve();
    };
    xhr.onerror = () => { show(div, { error: `${tr("上传失败：")}${tr("连不上 eia，看看它的窗口还开着没有")}` }); resolve(); };
    xhr.send(file);
  });
  const uploadAll = (files) => files.forEach((file) => enqueue(() => uploadOne(file)));
  const drop = $("#setupDrop");
  drop.addEventListener("dragover", (e) => { e.preventDefault(); drop.classList.add("over"); });
  drop.addEventListener("dragleave", () => drop.classList.remove("over"));
  drop.addEventListener("drop", (e) => { e.preventDefault(); drop.classList.remove("over"); uploadAll([...e.dataTransfer.files]); });
  $("#setupFile").addEventListener("change", (e) => { uploadAll([...e.target.files]); e.target.value = ""; });
  next.addEventListener("click", () => goSetup(2));
  $("#setupSkip").addEventListener("click", () => goSetup(2));
  search.addEventListener("click", () => finishSetup("find"));
  updateArchive();
}

async function setupDone() {
  setupShell(`<div id="setupFinalArchive" aria-live="polite"></div>
    <p class="hint">${tr("导入和搜索无需连接 AI。AI 服务和新闻可以稍后在「管理」里设置。")}</p>
    <p id="setupNoChats" class="hint" hidden>${tr("还没有导入对话，以后在「管理 → 导入对话」里也能导。")}</p>`,
    `<button class="primary" id="setupFind" hidden>${tr("搜一句你说过的话")}</button><button id="setupHome">${tr("完成")}</button>`);
  const search = $("#setupFind"), empty = $("#setupNoChats");
  search.addEventListener("click", () => finishSetup("find"));
  $("#setupHome").addEventListener("click", () => finishSetup("home"));
  const chats = await loadArchive("#setupFinalArchive");
  if (!search.isConnected) return;
  search.hidden = chats === 0 && setupDraft === 0;
  empty.hidden = !search.hidden;
}

function finishSetup(target) {
  forceSetup = false;
  store("eia.setupDone:" + $("#vault").value.trim(), "1");
  store("eia.setupStep", "1");
  if (target === "find") {
    showTab("find", "results");
    $("#fq").focus();
  } else showTab("home");
  refreshHome();
}

const loaded = {};
function showTab(tab, sub = "", push = true) {
  if (!document.getElementById("tab-" + tab)) tab = "home";
  document.querySelectorAll("#tabs button").forEach((b) => b.classList.toggle("on", b.dataset.tab === tab));
  document.querySelectorAll("section.tab").forEach((x) => x.classList.toggle("on", x.id === "tab-" + tab));
  document.body.classList.toggle("on-me", tab === "me");
  if (location.hash.slice(1) !== tab) history[push ? "pushState" : "replaceState"](null, "", "#" + tab);
  if (tab === "me" && !profilesLoaded) loadProfiles();
  if (tab === "me" && !dashLoaded) loadDashboard();
  if (tab === "find" || tab === "manage") showSub(tab, sub || store("eia." + tab));
  window.scrollTo({ top: 0 });
}
function showSub(group, sub) {
  const nav = $(`#${group}Nav`);
  if (!sub || !nav.querySelector(`[data-sub="${sub}"]`)) sub = nav.querySelector(group === "find" ? '[data-sub="chats"]' : "button").dataset.sub;
  nav.querySelectorAll("button").forEach((b) => b.classList.toggle("on", b.dataset.sub === sub));
  document.querySelectorAll(`#tab-${group} .sub`).forEach((x) => x.classList.toggle("on", x.id === `${group}-${sub}`));
  store("eia." + group, sub);
  const key = group + "-" + sub;
  if (key === "find-chats" && !allConvs.length && !$("#fullQ").value.trim()) loadConvs();
  if (key === "find-files" && !allFiles.length) loadFiles();
  if (key === "manage-vault") loadSyncOverview();
  if (key === "manage-import") { loadExports(); loadArchive("#importArchive"); }
  if (key === "manage-news" && !loaded.sched) { loaded.sched = true; run("schedule_status"); }
  if (key === "manage-news") loadSources();
  if (key === "manage-interests") loadInterests();
  if (key === "manage-settings") loadSettings();
}
function showManage(sub) { showTab("manage", sub); }
$("#tabs").addEventListener("click", (e) => { const b = e.target.closest("button"); if (b) showTab(b.dataset.tab); });
$("#findNav").addEventListener("click", (e) => { const b = e.target.closest("button"); if (b) showSub("find", b.dataset.sub); });
$("#manageNav").addEventListener("click", (e) => { const b = e.target.closest("button"); if (b) showSub("manage", b.dataset.sub); });
document.querySelector(".brand").addEventListener("click", (e) => { e.preventDefault(); showTab("home"); });
$("#vaultPill").addEventListener("click", () => showManage("vault"));
function openArchiveSearch() {
  showTab("find", "chats");
  $("#fullQ").focus();
}
function openSyncOverview() {
  showManage("vault");
  $("#syncHeading").focus({ preventScroll: true });
  $("#syncHeading").scrollIntoView({ block: "start", behavior: "instant" });
}
$("#todayFind").addEventListener("click", openArchiveSearch);
$("#todaySync").addEventListener("click", openSyncOverview);
$("#refreshSync").addEventListener("click", loadSyncOverview);
$("#syncHelp").href = PLUGIN_URL;
$("#youMore").addEventListener("click", () => showTab("me"));
document.addEventListener("click", (e) => {
  const t = e.target.closest("[data-goto-tab],[data-goto-manage]");
  if (!t) return;
  if (t.dataset.gotoTab) showTab(t.dataset.gotoTab); else showManage(t.dataset.gotoManage);
});

// 全局搜索：对话、画像、大事、笔记一起搜，按类型分组
const TYPE_NAME = { chat: tr("对话"), profile: tr("画像"), headline: tr("大事"), digest: tr("兴趣简报"), clip: tr("剪藏"), note: tr("笔记"), topic: tr("专题") };
async function globalSearch(q) {
  q = q.trim();
  if (!q) return;
  $("#fq").value = q; $("#gq").value = q;
  showTab("find", "results");
  const box = $("#hits");
  const vault = $("#vault").value.trim();
  box.innerHTML = `<div class="empty">${tr("搜索中……")}</div>`;
  const r = await api("search", { q });
  if (q !== $("#fq").value.trim() || vault !== $("#vault").value.trim()) return;
  if (r.error) { box.innerHTML = `<div class="empty bad">${esc(r.error)}</div>`; return; }
  if (!r.hits.length) { box.innerHTML = `<div class="empty">${tr("没有找到「{0}」。换个说法，或者少打几个字试试。", esc(q))}</div>`; return; }
  const mark = (x) => esc(x).replace(/【/g, "<b>").replace(/】/g, "</b>");
  const groups = {};
  for (const h of r.hits) (groups[h.type || "other"] ||= []).push(h);
  box.innerHTML = `<p class="hint">${tr("找到 {0} 条", r.hits.length)}${r.hits.length >= 100 ? tr("（最多显示 100 条）") : ""}</p>` +
    Object.entries(groups).map(([type, hits]) => `<div class="hit-group"><div class="sec-head"><h3>${esc(TYPE_NAME[type] || tr("其他"))}</h3><span>${hits.length} ${tr("条")}</span></div>` +
      hits.map((h) => `<button data-p="${esc(h.path)}" data-type="${esc(type)}"><div class="t">${esc(h.title || h.path)}</div><div class="p">${mark(h.snippet)}</div></button>`).join("") + `</div>`).join("");
  const byPath = new Map(r.hits.map((hit) => [hit.path, hit]));
  box.querySelectorAll("button[data-p]").forEach((b) => b.addEventListener("click", () => {
    if (b.dataset.type === "chat") visitSearchHit(byPath.get(b.dataset.p), q, "results");
    else openHit(b.dataset.p, b.dataset.type);
  }));
}
function visitSearchHit(hit, query, from) {
  const vault = $("#vault").value.trim();
  const returnTo = { from, scroll: window.scrollY, list: $("#convList").scrollTop, vault };
  history.replaceState({ ...history.state, matchReturn: returnTo }, "");
  const visit = { path: hit.path, snippet: hit.snippet, query, vault };
  history.pushState({ matchVisit: visit }, "");
  showSub("find", "chats");
  openConv(hit.path, visit);
}
window.addEventListener("popstate", (e) => {
  const vault = $("#vault").value.trim();
  if (location.hash !== "#find") return;
  const visit = e.state?.matchVisit, target = e.state?.matchReturn;
  if (visit?.vault === vault) {
    showTab("find", "chats", false);
    openConv(visit.path, visit);
  } else if (target?.vault === vault) {
    conversationRequest++;
    searchVisit = null;
    $("#conv").querySelector(".match-tools")?.remove();
    $("#conv").querySelectorAll("mark").forEach((mark) => mark.replaceWith(...mark.childNodes));
    if (target.from === "chats") $("#conv").textContent = tr("从左边选一个对话。");
    showTab("find", target.from, false);
    requestAnimationFrame(() => {
      $("#convList").scrollTop = target.list;
      window.scrollTo({ top: target.scroll, behavior: "instant" });
    });
  }
});
function openHit(path, type) {
  if (type === "chat") { showSub("find", "chats"); openConv(path); return; }
  if (type === "profile") { showTab("me"); if (profilesLoaded) openProfile(path); else loadProfiles(path); return; }
  showSub("find", "files"); openFile(path);
}
$("#gq").addEventListener("keydown", (e) => { if (e.key === "Enter") globalSearch($("#gq").value); });
$("#fq").addEventListener("keydown", (e) => { if (e.key === "Enter") globalSearch($("#fq").value); });
$("#fqGo").addEventListener("click", () => globalSearch($("#fq").value));
$("#useVault").addEventListener("click", useVault);
$("#langBtn").textContent = LANG === "zh" ? "English" : "中文";
$("#langBtn").addEventListener("click", switchLanguage);
$("#vault").addEventListener("keydown", (e) => { if (e.key === "Enter") useVault(); });
$("#q").addEventListener("keydown", (e) => { if (e.key === "Enter") run("chats_dump"); });
$("#impPlatform").addEventListener("change", syncThinking);

// 地址后面加 #setup：重新走一遍开始使用
if (location.hash === "#setup") { store("eia.setupDone", "0"); store("eia.setupStep", "0"); history.replaceState(null, "", "#home"); }
// 启动时用 --vault 指定了就用它；没指定才用上次打开的
$("#vault").value = DEFAULT_VAULT || store("eia.vault") || recent()[0] || "";
activeVault = $("#vault").value.trim();
if (DEFAULT_VAULT) { const list = [DEFAULT_VAULT, ...recent().filter((x) => x !== DEFAULT_VAULT)].slice(0, 8); store("eia.recent", JSON.stringify(list)); }
$("#vault").addEventListener("change", () => store("eia.vault", $("#vault").value.trim()));
fillRecent(); syncThinking();
showTab(location.hash.slice(1) || "home", "", false);  // 地址后面加 #me、#find 这样可以直接打开某一页
// 后退、前进、手动改地址后面的 #：跟着换页（不再往历史里加一条）
window.addEventListener("hashchange", () => showTab(location.hash.slice(1) || "home", "", false));
refreshHome();
