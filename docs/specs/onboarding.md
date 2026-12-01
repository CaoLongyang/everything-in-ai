# Spec: 上手门槛（V2-18）

Status: 草稿 2026-12-01，等作者批准（第 8 节）　版本：V2
目标（tasks/todo.md V2-18）：新用户 10 分钟内用起来。

「用起来」的意思：从什么都没装，到 **在 Obsidian 里看到第一批大事，并且导入了一个 AI 对话导出包**。
不包括画像（要几分钟到几十分钟、要花钱，属于用起来以后的事）。

## 1. 试装记录（2026-12-01，Windows 11，照 README 从头装）

由 AI 助手在一个空文件夹里照 README 一步步做，不用作者电脑上已有的环境。**不是真的新用户**：已经知道 Python、git、
虚拟环境是什么；真的新用户卡得只会更多（见第 8 节第 6 条）。

| 步骤 | 用时 | 卡住的地方 |
|---|---|---|
| 装 Python、git | （已装，没算） | README 要求 Python 3.11+ 和 git。很多人没有 git；不知道「Add python.exe to PATH」是什么 |
| `git clone` | 2 秒 | — |
| `py -m venv` + `pip install -e ".[llm,news]"` | **约 2.5 分钟** | 要懂虚拟环境；`Activate.ps1` 可能被系统拦住，要改执行策略；**以后每开一个终端都要先激活**，忘了就是「找不到 eia」 |
| `eia init` | 1 秒 | 顺利 |
| `eia llm show` | — | 报「config.yaml 里没有 llm 配置」。要自己打开 YAML、去掉一段注释的 `#`、对齐缩进、选 provider，key 另写进 `.env` |
| `eia headlines run --dry-run` | — | 报「config.yaml 里没有 headlines 配置」。同样要手动去掉一大段 `#`；默认的搜索地区写死 `country: MY` |
| 向量模型 | （没装，没算） | 要另装 Ollama、自己记得 `ollama pull bge-m3`（约 1.2 GB）；没装时新闻雷达直接报错，不提示可以改用 `lexical` |
| 导入对话 | — | 要先知道去哪里申请导出、等邮件。这一步慢在平台，不在 eia |

**结论**：命令本身都能跑，卡在三处——**安装**（虚拟环境、每次激活）、**手改 YAML**（llm、headlines 两段都要去注释）、
**向量模型**（另装软件、没有提示）。光这三处，一个会用电脑但不写代码的人 10 分钟内基本过不去。

另外 README 有 325 行，开头列了 6 件能做的事，没有一句话说清「这是什么、为什么要用」。

## 2. 一句话定位（A）

README 第一屏只讲一件事，其他功能往下放。候选（第 8 节第 2 条）：

1. **「把你和 ChatGPT、Claude、Gemini 聊过的所有东西，变成一个你自己的、能搜能读的知识库。」**（推荐：最具体，每个用 AI 的人都有这批对话）
2. 「你的 AI 对话 + 你关注的新闻，存在你自己电脑上的一个 Markdown 文件夹里。」
3. 「让 AI 读懂你：从你的聊天记录生成画像，每天按你的兴趣挑新闻。」

第一屏下面紧接着「三步用起来」（安装 → `eia setup` → 打开 Obsidian），完整命令挪到后面的「所有命令」。

## 3. 一条命令安装（B）

不再要求懂虚拟环境、不再每次激活。用 [uv](https://docs.astral.sh/uv/) 把 eia 装成一个全局命令（它自己管 Python 和隔离环境）：

```powershell
# Windows
powershell -c "irm https://astral.sh/uv/install.ps1 | iex"
uv tool install "everything-in-ai[llm,news] @ https://github.com/CaoLongyang/everything-in-ai/archive/refs/heads/main.zip"
```

```bash
# macOS / Linux
curl -LsSf https://astral.sh/uv/install.sh | sh
uv tool install "everything-in-ai[llm,news] @ https://github.com/CaoLongyang/everything-in-ai/archive/refs/heads/main.zip"
```

- 从 GitHub 的压缩包装，**不用装 git**（`git+https://` 的写法要本机有 git）；不用另装 Python（uv 会自己下一个）；装完任何终端里直接打 `eia`。
  升级：同一条命令加 `--reinstall`（`eia setup` 结束时会打印这条）。
- **2026-12-01 实测**（Windows，本机已有 uv 的下载缓存）：这条命令约 21 秒装好，`eia --help` 正常、中文不乱码。
  没有缓存时要多下载 Python 和依赖，估计 1–2 分钟；uv 自己的安装器会把 `eia` 所在的目录加进 PATH，要重开一次终端。
- 原来的 clone + venv 方式留在「改代码」一节，给要改代码的人。
- **先不发布到 PyPI**（第 8 节第 1 条）：发布是公开、删不干净的操作，要作者注册账号；uv 直接从 GitHub 装已经够用。
- 要测的：Windows、macOS、Linux 上用这条命令从零装，`eia --help` 能用；CI 加一项「用 uv tool install 从本仓库装」。

## 4. `eia setup`：一问一答（C）

装好后只要记住一条命令。一次问一个问题，都有默认值（直接回车），任何一步都能跳过，以后再跑 `eia setup` 能改。

| 顺序 | 问什么 | 默认 | 做什么 |
|---|---|---|---|
| 1 | 知识库放在哪 | 「文档」文件夹下的 `eia-vault` | 没有就 `eia init`；已经是 vault 就只改配置 |
| 2 | 时区 | 电脑的时区（显示出来让你确认） | 写 `timezone` |
| 3 | 用哪个 AI 服务 | 列出：DeepSeek（便宜，推荐）/ Claude / 其他 OpenAI 兼容 / 本机 Ollama / **先不用** | 写 `llm` 段；问 key（输入时不显示），写进 vault 的 `.env`；写完马上 `eia llm test`，告诉你通了没有 |
| 4 | 向量模型 | 检测本机 Ollama：有 bge-m3 → 直接用；有 Ollama 没模型 → 问要不要现在下载（约 1.2 GB）；没 Ollama → 给下载链接，这次先用 `lexical` | 写 `llm.embed` 和 `headlines.cluster` |
| 5 | 关心哪里的新闻 | 按时区猜一个地区（如 Asia/Shanghai → 中国），列出来让你改 | 写 `headlines`：从 `catalog.yaml` 挑这个地区的源 + 国际源 + 科技源；`interest_search.country` 用这个地区 |
| 6 | 每天自动跑 | Windows：问要不要登记每天 8:00；macOS / Linux：打印要加进 crontab 的那一行 | Windows 调 `eia schedule install` |
| 7 | 导入对话 | 问有没有导出包；有就拖进来（粘贴路径），自动认是哪家 | 调对应的 `eia import`；没有就告诉你去哪申请 |
| 最后 | — | — | 跑一次新闻雷达，告诉你「用 Obsidian 打开这个文件夹」，并列出下一步可以做的（画像、兴趣、插件） |

- **改已有配置只用 `schema/configedit.py`**（保留注释、先备份），和其他命令一样。
- key 只写进 `.env`，不回显、不写日志。
- 测试：用 click 的 `input=` 喂答案，跑完每种选择（含全部跳过）后 `eia validate` 0 错误、`eia llm show` 解析正确；
  已有的 vault 再跑一遍，用户自己写的注释和其他配置不丢。

## 5. 插件上架 Chrome 应用商店（D）

现在要「开发者模式 → 加载已解压的扩展程序」，对一般人太难。上架要作者本人做的事：注册 Chrome 开发者账号（一次性 5 美元）、
提交审核。**eia 这边准备好材料**：

- 打包脚本：从 `extension/` 生成上架用的 zip（去掉测试文件）。
- 商店页文字（中英文）、截图说明、隐私说明（数据只发到 `127.0.0.1` 或存进「下载」文件夹，不收集任何东西）。
- 权限说明：每个权限为什么要（审核会问）。

审核可能因为「请求网站接口」被拒；被拒就继续用开发者模式，README 写清楚（第 8 节第 4 条）。

## 6. 只按作者情况写的地方（E）

2026-11-30 查出来的清单，这个版本改哪些：

| 地方 | 现在 | 改成 | 这次做吗 |
|---|---|---|---|
| 新闻搜索地区 | 模板写死 `country: MY` | `eia setup` 问；模板里留空 = 按时区猜 | ✅ |
| 模板里的示例源 | 偏东南亚（CNA 等） | 国际 + 中文 + 科技三组，地区源由 setup 加 | ✅ |
| 兴趣提示词的例子 | 「马来西亚本地……Malaysia public holidays」 | 换成不带地区的例子 | ✅ |
| 画像偏学生 | 「学校、专业、年级」「学业与职业」 | 提示词改成「如果是学生……；在工作的写职业、行业」，章节名「学业与职业」不变 | ✅ |
| 剪藏模板时差 | 只支持整小时（印度 +5:30、尼泊尔 +5:45 不行） | 支持半小时、45 分钟 | ✅ |
| 定时运行 | 只有 Windows | macOS / Linux 打印 crontab 一行（不自动改 crontab） | ✅（只打印） |
| 插件同步开机启动 | 只有 Windows | 同上，打印 macOS / Linux 的做法 | ✅（只打印） |
| 学习弱点的课程代码 | 只认「3–4 个字母 + 4 位数字」 | 不改（这个功能先停着，见 V2-14） | ❌ |
| 归组相似度 0.68、兴趣分数线 0.45 | 只用作者一个人的数据调过 | 不改；README 写明可以用 `eia digest calibrate` 自己定 | ❌ |

## 7. 验收（批准后登记到 docs/TEST-PLAN.md，F26）

| 编号 | 内容 |
|---|---|
| F26-01 | `eia setup` 全部回车：建好 vault、时区是电脑的、不配 AI，`eia validate` 0 错误 |
| F26-02 | 选 DeepSeek 并输入 key：`llm` 段写对、key 只在 `.env`、输出里没有 key；已有 vault 再跑，用户的注释和其他配置保留，有备份 |
| F26-03 | 向量模型：有 bge-m3 / 有 Ollama 没模型 / 没 Ollama 三种情况各自写对（`embed` 或 `lexical`），不确认不下载 |
| F26-04 | 地区：按时区猜对默认值；写进的源都在 `catalog.yaml` 里、`interest_search.country` 是选的地区 |
| F26-05 | 定时：Windows 调登记（替换成假的 schtasks）；其他系统只打印 crontab 一行，不改任何东西 |
| F26-06 | 导入：粘贴一个导出包路径，认出平台并导入；认不出时说清楚、不导入 |
| F26-07 | 剪藏模板支持 +5:30、+5:45 时区；`schedule install` 在非 Windows 上打印 crontab 一行 |
| F26-08 | 提示词里不再有作者所在地区的例子；画像提示词不假定是学生 |
| F26-09 | 手动：一个没用过 eia 的人照新 README 从零装，10 分钟内在 Obsidian 里看到大事并导入一个对话包；记下用时和卡住的地方 |

## 8. 等作者定

1. 怎么装？**推荐：先用 uv 从 GitHub 装，不发布到 PyPI。** 一条命令、不用 git、不用懂虚拟环境（已实测能装）；PyPI 要注册账号、发布了删不干净，等有人用了再说。
2. 一句话定位用哪句？**推荐第 1 句**：「把你和 ChatGPT、Claude、Gemini 聊过的所有东西，变成一个你自己的、能搜能读的知识库。」也可以自己写。
3. `eia setup` 按第 4 节那七步问，可以吗？**推荐：可以。** 尤其第 4 步：发现有 Ollama 没模型时，问过你才下载 1.2 GB。
4. 插件上架：**推荐：eia 准备好材料，你注册账号、提交审核。** 被拒就继续用开发者模式。要不要这次就做，还是等前面几项做完？
5. 第 6 节「这次做吗」那一列，同意吗？**推荐：照表上的做。**
6. 第 7 节 F26-09 要找一个真的新用户试装。**推荐：你找一个朋友或同学**（最好不写代码），我把要记的东西列成一张表给他。没人的话，我再用一台干净的虚拟机自己装一次，但这不算数。
