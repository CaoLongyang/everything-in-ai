# everything-in-ai (eia)

[中文](README.md) · **English**

**Turn everything you've discussed with ChatGPT, Claude and Gemini into a searchable knowledge base of your own.**

You've probably talked to AI hundreds or thousands of times: questions you asked, decisions you made, ideas you worked through. They're scattered across three websites, hard to search, impossible to take with you, and the AI still doesn't know who you are.
eia brings those conversations back to your own computer and uses them for the things below.

**See it first: [open the demo](https://caolongyang.github.io/everything-in-ai/demo/en/)** (nothing to install, all the data is made up).

## What it does

### 1. All three chat histories in one place, one search away

- Each conversation becomes a Markdown file, sorted by platform, readable in [Obsidian](https://obsidian.md) or any text editor.
- Full-text search: search "visa" and you get what you asked ChatGPT six months ago and Claude last month.
- With the browser extension, conversations that changed are synced every day, no more manual exports.
- Tags and notes you add to a conversation survive re-imports.

### 2. A profile of who you are

The AI reads **only what you said** (not the AI's answers) and writes two parts:

- **Memory**: experiences, current situation, relationships, timeline.
- **Persona**: how you think, how you talk, how you treat people.

Every conclusion has a small number; click it to see your own words and a link to the conversation. Quotes are checked against your conversations by the program, and anything that doesn't match is dropped. If a line isn't you, tick it and the next version avoids it.
The profile ends with an "About me" section you can paste into any AI so it knows you from the start.

> **You in one line:** asks why until it makes sense · builds first, polishes later · doesn't like being rushed
>
> - Lists options in a table and compares them two or three times before deciding [3]
> - Starts new things with a working example, then goes back to the theory [7]
>
> (made-up example)

For things your chats don't cover, "Chat" asks you one question at a time, like a friend would, and your answers go into the next profile.

### 3. Daily news, only what's worth reading

- **Big stories**: from dozens of sources, only events at least 3 independent outlets are covering. Five a day, and for each one the AI writes three sentences: what happened, why it matters, and what it means for you. When a story develops, the update is attached to the same item instead of showing up again under a new headline.
- **Picked for you**: a few articles matched to your interests (taken from your profile by default). "Useful / Not useful" and "More / Less like this" make it better over time.

> **[Science] Probe lands on the far side of the moon** · 5 outlets · new development
>
> - What happened: the probe landed as planned and the first photos are back.
> - Why it matters: it's the first sample from that region, and it could help tell…
> - What it means for you: you've been asking about beginner space books, and this mission is exactly the kind they describe…
>
> (made-up example)

### 4. Interest dashboard

What you've been reading: the weight of each interest direction, which ones grew or faded over the last 12 weeks, and mismatches like "you say you care about X but never open X news". All computed on your computer.

### 5. More

- **Web clipping**: a template for Obsidian Web Clipper, so clipped pages land in your vault.
- **Daily runs**: every morning it fetches news, picks by interest and updates the dashboard.
- **Learning gaps**: finds concepts you got stuck on repeatedly, and where exactly you got stuck.

## What it connects to

| For | Supported |
|---|---|
| Conversations | ChatGPT, Claude (official exports), Gemini (exported by the extension); the browser extension syncs all three daily |
| AI service (profiles, naming, the three sentences) | DeepSeek, Claude, OpenAI, Qwen, Kimi and any OpenAI-compatible API; or local Ollama, so nothing leaves your computer |
| Embedding model (grouping news, scoring by interest) | Recommended: bge-m3 on local Ollama, free; or any OpenAI-compatible embedding API; without one, news is grouped by wording |
| News | Any RSS; Google News searches from your interests; Hacker News; Chinese hot lists (Zhihu, Weibo, Douyin, Toutiao, Bilibili). 69 tested sources built in: world, tech, AI, finance, regions and more |
| Reading and organizing | Obsidian (open the vault directly), Obsidian Web Clipper, or any Markdown editor |
| Systems | Windows, macOS, Linux (one-click daily runs are Windows-only for now) |

## Where your data lives

- In one folder on your computer, as plain Markdown files. If you stop using eia, the files still open.
- Without an AI configured, no AI is ever called. Anything that sends content to an AI first tells you what and how many characters, and only sends after you confirm. Code, errors and attachments are never sent.
- Cost: a full profile of about 1,400 conversations with DeepSeek cost about 4 CNY (about 0.55 USD). After that, only new and changed conversations are sent.
- Details: see "Privacy" at the end.

## Install in two steps

**1. Copy one line and press Enter.**

Windows: open PowerShell (search "PowerShell" in the Start menu) and paste:

```powershell
powershell -c "irm https://raw.githubusercontent.com/CaoLongyang/everything-in-ai/main/install.ps1 | iex"
```

macOS / Linux: open Terminal and paste:

```bash
curl -LsSf https://raw.githubusercontent.com/CaoLongyang/everything-in-ai/main/install.sh | sh
```

It installs what it needs by itself (no separate Python or git), puts an "eia" icon on your desktop and opens the eia page. The first time takes a minute or two to download.

**2. Follow “Get started” on the page.** Choose a vault folder and time zone, import a ChatGPT, Claude, or Gemini export, then search for something you remember saying. You can skip the import if you don't have an export yet. Set up AI, embeddings, and scheduled runs later in Manage.

The page opens in English if your browser is in English; switch any time with **English / 中文** at the top right (it's saved in the vault's `config.yaml` as `language: en`).

After that, **double-click "eia" on your desktop** whenever you want it. The page only runs on your own computer (`127.0.0.1`), nobody else can reach it, and closing that window stops eia.

To upgrade, run the same line again.

**What's still in Chinese:** headings inside files eia writes into your vault (profile chapters, the dashboard note, config comments), what the AI writes, and command help (`--help`). These are being translated next.

---

## Command line

Everything on the page has a command. After installing, `eia` works in any terminal; `eia app` opens the page. Command output follows the vault's `language`; without a vault, set `EIA_LANG=en`.

```bash
eia init ~/Documents/my-vault                 # create a vault (folder structure + config.yaml)
eia validate                                  # check file formats, report only

eia import chatgpt ~/Downloads/xxxx.zip --dry-run   # ChatGPT: Settings → Data controls → Export data
eia import claude ~/Downloads/conversations-000.zip  # Claude: Settings → Privacy → Export data
eia import gemini ~/Downloads/gemini_chats_2026-11-25.zip   # exported by the browser extension
eia chats stats                               # conversations per platform, how much you said

eia llm show                                  # parsed AI config; keys only show whether they're set
eia llm test                                  # one tiny request to check the connection

eia headlines catalog                         # built-in recommended sources
eia headlines check                           # test each source
eia headlines run                             # write big stories to inbox/headlines/

eia interests draft --yes                     # name your interests from your conversations
eia interests accept                          # save them to config.yaml (old config backed up)
eia digest run                                # score recent stories against your interests
eia dashboard                                 # interest dashboard note (local, no AI)

eia profile run                               # step 1: what would be sent, sends nothing
eia profile run --yes                         # step 2: send and write profile/<date> 画像.md
eia profile chat                              # chat: one question at a time
eia search "quantum computing"                # full-text search
eia schedule install headlines --at 08:00     # daily run (Windows Task Scheduler)
```

Re-importing is safe: only conversations with new messages are updated, and your tags, extra fields and notes below the `eia:conversation:end` marker are kept.

### Sync ChatGPT, Claude and Gemini daily (browser extension)

The `extension/` folder is a browser extension that sends conversations that changed on ChatGPT, Claude and Gemini to eia on your computer, once a day. It's also published separately as [ai-chat-sync](https://github.com/CaoLongyang/ai-chat-sync), which works without eia and just saves Markdown files to Downloads.

1. Let eia receive in the background: `eia sync autostart --vault <your vault>`, then `eia sync token --vault <your vault>` for the password.
2. In Chrome or Edge, open `chrome://extensions`, turn on "Developer mode", click "Load unpacked" and choose the `extension` folder.
3. Extension icon → Settings → "Where to save": "Send to eia", enter the password (port 27771 by default) → Save → "Sync now".

The extension calls the sites' own interfaces from the tabs you're already signed in to; your sign-in is never stored or sent, and content only goes to `127.0.0.1`. These interfaces aren't public and may break when a site changes; nothing gets damaged when that happens. Requests are at least 2 seconds apart, once a day; the platforms' terms discourage automated access, so the risk isn't zero (see `docs/adr/0010-chat-sync-site-api.md`).

### Which model for the profile

Any text model you can configure works. What's sent, the profile's structure, quote checking and evidence counting are done by the program, so every model gives the same skeleton; the difference is what fills it. In a side-by-side test on the same 272 conversations, DeepSeek (`deepseek-v4-flash`) took minutes and wrote specific, personal points; `qwen3:8b` on a laptop with 8 GB of VRAM took about 113 minutes and mostly wrote generic labels that would fit anyone, and missed many facts. Recommendation: use a hosted model for the profile (DeepSeek is cheap enough) and keep local models for embeddings (bge-m3 works very well locally).

## Privacy: what leaves your computer

| Situation | What is sent | To whom |
|---|---|---|
| Import, validate, search, reading conversations, clip template, dashboard | Nothing | — |
| The `eia app` page | The page only runs on `127.0.0.1`; "Download" for the embedding model is done by your own Ollama | Ollama's model registry |
| One-line install | Downloads uv and eia's code | astral.sh, GitHub, PyPI |
| News radar | Only downloads news feeds (none of your data); with `interest_search` on, interest keywords are sent as search terms | News sites, Google |
| Embedding model | News titles; the interest draft sends **what you said** | Your embedding service. The interest draft refuses to run unless it's local (e.g. Ollama) |
| `interests draft --yes`, `interests learn --yes` | A few excerpts per interest / the interest list and your ratings | Your text model. Without `--yes` it only tells you what would be sent |
| `profile run --yes` | **What you wrote** in range, your notes, AI answers you pasted back (up to 500 characters each), conversation titles and dates; your interview answers. No code, errors, attachments or AI answers | Your text model. Without `--yes` it only tells you how much |
| `profile chat` | Each round: the profile's conclusions, interview settings, earlier interview answers and **what you say in this chat** | Your text model, after you confirm |
| `eia llm test` | One tiny test request | Your text model |
| Sync extension | Conversations returned by the ChatGPT, Claude and Gemini web interfaces | Only eia on your own computer (`127.0.0.1`) |

Keys are only read from environment variables or the vault's `.env`, and never written to logs or output. eia never runs git push for you and never deletes your files.

## Development

```bash
git clone https://github.com/CaoLongyang/everything-in-ai.git
cd everything-in-ai
python3 -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\Activate.ps1
pip install -e ".[dev]"
python scripts/playground.py       # same as eia app, for development
python scripts/check.py            # ruff, mypy, pytest, acceptance report; ends with ALL PASSED
```

Interface text: Chinese is the source and the key; English lives in `src/eia/i18n/en.json`. `python scripts/i18n_keys.py` lists missing translations, and the tests fail if any are missing. The docs (`docs/`) are in Chinese.
