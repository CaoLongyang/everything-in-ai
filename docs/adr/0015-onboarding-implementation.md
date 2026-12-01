# ADR 0015：上手门槛（一行安装、网页里配置）——实现时定下的事

日期：2026-12-01　状态：已采纳
相关：`docs/specs/onboarding.md`（F26-01 至 F26-10）

1. **试用台转正，代码挪进 `src/eia/app/`**：`server.py`（原 `scripts/playground.py`，git mv 保留历史）、`page.html`（原 `scripts/playground.html`，作为包数据随 eia 安装）、`setup.py`（「开始使用」每一步的逻辑）、`shortcut.py`（桌面上的 eia）。`scripts/playground.py` 只剩一行转给 `eia app`。原来的冒烟测试挪到 `tests/app/test_server.py`，另加 `tests/app/test_actions.py` 把每个网页操作跑一遍（登记定时任务、打开资源管理器、下载模型换成假的，不联网），挪进来以后服务端代码要算覆盖率。
2. **令牌的请求头名字不改**（还是 `X-Playground-Token`），少改一处、旧页面缓存也不会坏；只在本机用，名字不影响安全。
3. **「下载」文件夹代替项目的 `exports/`**：网页上「最近的 zip」以前列项目根目录的 `exports/`，装好的 eia 没有项目目录，改成列「下载」文件夹最新的 10 个 zip（只看名字和大小）。
4. **拖进页面的导出包走单独的 `/upload`**：普通请求限 1 MB，导出包可能几百 MB。上传也要令牌和 Host 检查，只收 `.zip`、最大 4 GB，先存进系统临时文件夹（不在知识库里），导完连文件夹一起删。
5. **认哪家的导出包按内容，不按文件名**：ChatGPT 和 Claude 都有 `conversations.json`，看开头 256 KB 里是 `"mapping"`（ChatGPT）还是 `"chat_messages"`（Claude）；没有 `conversations.json`、里面的 json 有 `"messages"` 的是 Gemini 插件导出。认不出就不导入。
6. **选「先不用 AI」就删掉整个 `llm` 段**（先备份），向量模型也一起去掉：向量模型挂在 `llm` 段下面，没有文本模型时配不了。页面上说清楚：不想花钱可以选「本机 Ollama」。新闻这时按用词归组（`cluster: lexical`）。
7. **下载向量模型用 Ollama 自己的接口**（`POST 127.0.0.1:11434/api/pull`，边下边报进度），不调命令行；只有用户点了「下载」才发。下载在后台线程里，页面每 1.5 秒问一次进度。
8. **时区**：依次看环境变量 `TZ`、`/etc/localtime` 指向哪、Windows 的 `tzutil /g`（常见的 22 个 Windows 时区名对到 IANA 名），都不行就按现在的时差在常见时区里挑第一个。马来西亚的 Windows 时区名也是「Singapore Standard Time」，所以会猜成新加坡，下拉框能改。
9. **地区表放在 `headlines/regions.py`**，「开始使用」和新闻配置共用：`interest_search.country` 没写时按 vault 的时区猜，猜不出才用美国版（原来写死在模板里的 `MY` 去掉）。这改变了 F11-01 的一条断言（模板不再是 `MY`），测试跟着改了。
10. **新闻源只能从推荐源目录里勾**，页面用短名字（rss 用地址，其他用类型，热榜带平台名）；目录外的名字忽略。已有的 `headlines` 段里页面不管的设置（门槛、每天几条、三句话、newsnow 地址）保留。
11. **剪藏模板支持不是整小时的时差**：UTC 日期用 `date_modify:"-330 minutes"`；时间换的是「小时:分钟」整体（1440 组字面替换），整小时的时区还是原来的写法。`offset_hours` 改成可以是小数。原来测「+5:30 报错」的 F16-03 测试改成只测夏令时提示，+5:30、+5:45 的新测试编在 F26-09。插件里的实际效果要手动剪一次确认（M-W1 的做法）。
12. **桌面上的 eia**：Windows 放 `eia.cmd`（桌面和开始菜单各一个，开头 `chcp 65001` 免得中文路径乱码），macOS 放 `eia.command`，Linux 放 `.desktop` 并打印命令。同名文件不是 eia 放的就不碰（文件里带 `eia-shortcut` 标记）。
13. **安装脚本**：`install.ps1` / `install.sh` 放仓库根目录，`EIA_PACKAGE` 环境变量能换装哪个包（测试用）。`install.sh` 用假的 curl / uv / eia 真跑一遍；`install.ps1` 只做静态检查（每条命令前都有一句 `Write-Host`），因为测试要在三个系统上都跑。
14. **插件上架不改 `extension/`**：商店要的图标在打包时现画（`scripts/pack_extension.py`，纯 Python 写 PNG），写进 zip 的 `icons/` 和 manifest；`extension/` 是 ai-chat-sync 的源头，改了要同步过去，这次不动。材料在 `docs/store/`。
15. **画像提示词**只改了汇总那几步（「关于我」「给 AI 的说明」），第 2 步的提示词没动，所以不用改 `PROMPT_VERSION`，已有的观察缓存照用。
