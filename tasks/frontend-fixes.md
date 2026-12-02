# 网页前端修复清单（2026-12-02）

给 Claude Code：按顺序做。动手前先读 `AGENTS.md`、`CLAUDE.md`、`src/eia/app/CLAUDE.md`。
来源：2026-12-01 作者在网页里走了一遍「开始使用」，加上 AI 助手试用后列出的问题。

## 0. 先处理工作区里没提交的改动

`git status` 里有 5 个已修改的文件，是 2026-12-01 另一个 AI 助手改的，**还没提交**：

| 文件 | 改了什么 |
|---|---|
| `src/eia/app/page.html` | ① 开始使用第 3 步的 AI 卡片 class 从 `card` 改成 `choice`，加上 `white-space: normal`（卡片是 `<button>`，全局 `button { white-space: nowrap }` 害得说明文字出框）；同时解决了 `.card` 定义两次的冲突（第 76 行是分节样式「上面一条粗线」，原来第 235 行的卡片样式把它覆盖了，管理页每一节都变成了带框的盒子）② `showTab` 加了第三个参数 `push`：点击切换页面用 `pushState`，启动时和 `hashchange` 里用 `replaceState`，并监听 `hashchange`（原来后退键和手动改 `#` 都不起作用）③ `loadProfiles` 出错时 `#profileView` 也显示错误，并把 `profilesLoaded` 重置为 false（原来没打开知识库时「我」页面一直显示「加载中……」） |
| `src/eia/app/server.py` | 第 63 行提示文字「请先填写 vault 路径」改成「请先打开知识库（在「管理 → 知识库」里选）」 |
| `src/eia/i18n/en.json` | 同上这条的英文 |
| `tests/app/test_server.py` | 第 98 行的断言跟着改成「请先打开知识库」 |
| `scripts/playground.py` | 文档字符串前面加 `r`，消掉 `\S` 的 SyntaxWarning |

另有一个未跟踪的新文件 `docs/specs/onboarding.delta-reorder.md`（草稿，见第 3 节）。

要做的：
1. 看一遍 `git diff`，用 `python scripts\check.py` 跑全套检查，确认最后一行是 ALL PASSED。另一个环境（Linux + Python 3.11）已经跑过：ruff、mypy 通过，pytest 687 个通过。
2. 开 `eia app`，用浏览器逐项确认：
   - 开始使用第 3 步，「本机 Ollama」卡片的说明文字不再出框。
   - 「管理」各节不再是带框的盒子。
   - 点「我」「找」后按浏览器的后退键，能回到上一页；手动把地址改成 `#find` 能跳过去。
   - 没打开知识库时，「我」页面显示提示，不再一直「加载中」。
   - 顶栏不折行（a839c43 已经修了，再确认一遍；窗口宽 800、1280 和手机宽都要看）。
3. 提交前先告诉作者要提交什么（AGENTS.md 的规定）。

## 1. 不用等 delta 批准，可以直接做的

### 1.1「我的兴趣」页布局（作者反馈第 7 条）

0 号改动去掉 `.card` 冲突以后，先打开「管理 → 兴趣清单」看看。如果还是一条一条竖着排、横向空着一大片，就改成两栏：左边是方向标签（`#dirBubbles`），右边是话题详情（`#topicPanels`）。980px 以下恢复成一栏。改之前先截图给作者看。

### 1.2 重新生成网上演示

`docs/demo/index.html` 是从 `page.html` 生成的，用 `python scripts\build_demo.py` 重新生成，让 0 号的改动也进到演示里。

## 2. 跟 delta 一起做（先等第 3 节批准）

delta 文件 `docs/specs/onboarding.delta-reorder.md` 里已经写了这几条的做法。新增的验收编号（F26-11 到 F26-15，以及改过的 F26-05、F26-07）**先登记进 `docs/TEST-PLAN.md`**，再写测试，最后写代码。

| 作者反馈 | delta 里的章节 | 要点 |
|---|---|---|
| 第 1 条：选文件夹要用 Windows 自带的窗口 | 改动第 6 节 | 新增后端动作 `setup_pick_folder`：子进程里跑 tkinter `askdirectory`，窗口置顶；弹不出来就退回现在的页面列表。用假的弹窗替换来测 |
| 第 5 条：新闻流挪出开始使用 | 改动第 1、2、4、5 节 | 开始使用从 7 步变成 5 步（时区并进第 1 步、导入挪到第 2 步）；默认新闻源由 `default_keys(按时区猜的地区)` 写入；设置里加「新闻源」管理（点选标签、输入网站地址后自动发现 RSS、先试抓再保存）；`catalog.yaml` 每组加 `tags`，兴趣保存后在本机比对文字来推荐，用户点了才加 |
| 第 6 条：导入看不到进度、没提插件 | 改动第 3 节 | 用 `XMLHttpRequest` 显示上传进度；后端返回新导入、更新、跳过的个数；可以连着拖好几个包；加上浏览器插件的说明和链接 |
| 第 8 条：没说文件存在哪 | 改动第 7 节 | 设置顶部加「文件存在哪」，每一项带「打开文件夹」按钮。后端只接受知识库里面的子文件夹（F26-15） |

## 3. 动手前要作者定的（delta 末尾「还要作者定的」）

delta 现在是草稿。下面三条要作者回答，然后把 Status 改成「已批准」，才能做第 2 节：

1. 时区并进第 1 步，可以吗？推荐：可以。导入时文件名里的日期按时区算，所以时区必须在导入之前定好。
2. 已经有知识库、但没有 `headlines` 段的，要不要自动写入默认新闻源？推荐：不自动写，在「今天」页给一个按钮，用户点了才写（CONSTRAINTS.md：不自动修改用户已有的文件）。
3. 哪几组新闻源默认打开？推荐：国际新闻、科技、AI，加上按时区猜出的地区组；中文地区再加中文热榜。开发者、财经、科学要不要也默认打开，由作者定。

## 4. 进 Backlog（不在这次做）

把下面两条写进 `docs/ROADMAP.md` 的 Backlog：
- OPML 批量导入新闻源。
- 网站没有 RSS 时，抓网页正文当新闻源。

## 5. 收尾

- `python scripts\check.py`，把实际输出贴给作者。
- 偏离 delta 的决定记进 `docs/adr/`。
- 改了 `extension/` 的话，要同步到 `CaoLongyang/ai-chat-sync`（这次应该不会改到）。
