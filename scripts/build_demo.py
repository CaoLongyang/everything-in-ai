"""生成网上的只读演示：和 eia app 一样的网页，里面全是虚构的数据。

用法：
    .venv\\Scripts\\python scripts\\build_demo.py [--out docs/demo]

生成两份：中文 `docs/demo/index.html`、英文 `docs/demo/en/index.html`（docs/specs/i18n.md 3.6），
页头的「English / 中文」在两份之间跳。两份页面共用 app.css 和 app.js，各自带虚构数据。

做法：在临时文件夹建一个装满**虚构数据**的知识库（对话、大事、为你挑的、画像、看板），
让真的 eia 去算（向量用按关键词给的假模型，不联网、不调用任何 AI），把网页每个操作的结果存下来，
塞进网页里。打开演示时网页不连 eia，直接读这些结果；改东西的按钮都提示「装好以后在你自己电脑上做」。

不读你的知识库、不用任何真实对话。改了网页（src/eia/app/page.html）以后重新跑一遍。
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import math
import re
import tempfile
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yaml

from eia import i18n, llm
from eia.app import server
from eia.chat.importer import import_conversations
from eia.chat.model import Conversation, Message
from eia.headlines import brief as brief_mod
from eia.headlines import dashboard, rank
from eia.headlines.feeds import Item
from eia.headlines.rank import DIRECTION_WORDS
from eia.headlines.store import save_items
from eia.headlines.writer import write_groups
from eia.interests import feedback
from eia.interests.config import Direction, Interest
from eia.interests.layers import save as save_layers
from eia.llm._base import Reply
from eia.llm.config import load_llm_config
from eia.profile.document import ChatLink, write_profile
from eia.profile.extract import Observation, Quote
from eia.profile.synth import Point, Profile, Subsection, _empty_chapters
from eia.schema.io import atomic_write, update_frontmatter
from eia.schema.vault import CONFIG_NAME, init_vault

ROOT = Path(__file__).resolve().parent.parent
TZ = dt.timezone(dt.timedelta(hours=8))
NOW = dt.datetime.now(dt.UTC).replace(microsecond=0)
INSTALL = "https://github.com/CaoLongyang/everything-in-ai"

# ---------- 假的向量模型：按关键词给向量，同一方向的文字很像 ----------

EXTRA_WORDS = {
    "跑步": "跑步 马拉松 配速 running marathon",
    "航天": "航天 探测器 月球 火箭 rocket moon",
    "基金": "指数基金 定投 ETF index fund",
}
WORDS = {
    **{k: v.split() for k, v in DIRECTION_WORDS.items()},
    **{k: v.split() for k, v in EXTRA_WORDS.items()},
}


def vector(text: str) -> list[float]:
    lowered = text.lower()
    out = [float(sum(lowered.count(w.lower()) for w in words)) for words in WORDS.values()]
    out.append(0.2)
    norm = math.sqrt(sum(x * x for x in out)) or 1.0
    return [x / norm for x in out]


class FakeModel:
    def embed(self, texts: list[str]) -> list[list[float]]:
        return [vector(t) for t in texts]

    def complete(self, prompt: str, system: str | None, json_schema: Any) -> Reply:
        raise RuntimeError("演示数据不调用文本模型")


def use_fake_model() -> None:
    def client(vault: Path | None = None) -> llm.Client:
        config = load_llm_config(vault or Path("."), require_key=False)
        return llm.Client(config, lambda endpoint, timeout: FakeModel(), sleep=lambda _s: None)

    llm.get_client = client  # 和测试里一样，换成假的模型（这个脚本不过 mypy）


# ---------- 两种语言的虚构内容 ----------


@dataclass(frozen=True)
class Content:
    language: str
    shown_vault: str
    readonly: str
    search_only: str
    ai_reply: str
    title_prefix: str
    bar: str  # 页头下面那条提示（HTML）
    # (平台, 标题, 几天前, 「我」说的话)
    chats: list[tuple[str, str, int, list[str]]]
    # (标题, 哪几家, 摘要)。标题里带上方向的关键词，假的向量模型才归得对
    headlines: list[tuple[str, list[str], str]]
    briefs: dict[int, tuple[str, str, str]]
    # (方向, 兴趣名, 关键词)；前三个是「已保存」，第四个只在建议里
    interests: list[tuple[str, str, str]]
    ratings: list[tuple[bool, str | None]]
    labels: list[str]
    # 画像要点：(小节, 要点, 语气, 种类, [(第几个对话, 观察, 原话)])
    points: list[tuple[str, str, str, str, list[tuple[int, str, str]]]]
    hobby_sections: list[tuple[str, str, str, str, int, str, str]]
    system_prompt: str
    guidelines: list[str]
    searches: tuple[str, ...]


ZH = Content(
    language="zh",
    shown_vault="~/Documents/eia-演示",
    readonly=(
        "这是演示，数据都是虚构的，不能改。"
        "装好 eia 以后，在你自己的电脑上就能用（见 README「怎么装」）。"
    ),
    search_only="演示里只能搜这几个词：",
    ai_reply="（演示里 AI 的回答省略了）",
    title_prefix="演示 · ",
    bar=(
        "这是 <b>eia 的演示</b>：里面的对话、新闻、画像都是虚构的，按钮点了不会改任何东西。"
        f'<a href="{INSTALL}#怎么装两步" target="_blank" rel="noopener">怎么装到自己电脑上 →</a>'
    ),
    chats=[
        (
            "chatgpt",
            "Python 读取 CSV 报错",
            3,
            ["pandas 读 csv 一直说编码不对，怎么办", "改成 utf-8-sig 就好了，为什么？"],
        ),
        (
            "claude",
            "指数基金定投怎么开始",
            6,
            ["每个月拿 1000 块定投指数基金，选哪种比较稳", "费率差 0.5% 长期影响有多大"],
        ),
        (
            "gemini",
            "第一次跑半程马拉松的计划",
            9,
            ["十二周后要跑半马，现在 5 公里配速 6 分半", "膝盖外侧有点疼要不要停跑"],
        ),
        (
            "chatgpt",
            "周末去杭州两天怎么安排",
            12,
            ["周末两天去杭州，不想太赶，帮我排一下", "西湖附近有没有安静一点的住处"],
        ),
        (
            "claude",
            "读《人类简史》的笔记",
            15,
            ["这本书说农业革命是史上最大的骗局，我不太同意", "帮我找找反驳这个观点的书"],
        ),
        (
            "chatgpt",
            "做决定前列一张表",
            20,
            ["换不换工作我列了一张表，你帮我看看漏了什么", "我好像总是比较三轮才敢定"],
        ),
        (
            "gemini",
            "航天入门书推荐",
            24,
            ["想了解火箭和登月，有没有入门一点的书", "为什么月球背面的通信这么难"],
        ),
        (
            "claude",
            "用 AI 写代码的工作流",
            30,
            ["我现在让 AI 先写测试再写代码，这样靠谱吗", "大模型生成的代码要怎么审"],
        ),
        (
            "chatgpt",
            "英语口语每天练什么",
            40,
            ["每天 20 分钟练口语，跟读和自己说哪个好", "录下来听自己的发音好尴尬"],
        ),
        (
            "gemini",
            "家里老人用智能手机",
            55,
            ["教我爸用手机视频通话，有没有简单的办法", "字体调大以后他终于愿意用了"],
        ),
    ],
    headlines=[
        (
            "OpenAI 发布新的大模型，写代码和审代码都更强",
            ["Reuters", "The Verge", "TechCrunch", "BBC"],
            "新的大模型在写代码和审代码的测试里表现更好，开发者可以在编辑器里直接用。",
        ),
        (
            "探测器在月球背面着陆，第一批太空照片传回",
            ["BBC", "Reuters", "The Guardian", "DW", "NPR"],
            "探测器按计划在月球背面着陆，第一批照片已经通过中继卫星传回。",
        ),
        (
            "央行维持利率不变，暗示明年降息，基金应声上涨",
            ["Reuters", "CNBC", "BBC"],
            "央行维持利率不变，暗示明年可能降息，债券和指数基金应声上涨。",
        ),
        (
            "城市马拉松比赛刷新纪录，报名人数连续三年新高",
            ["BBC Sport", "The Guardian", "Reuters"],
            "城市马拉松刷新赛会纪录，报名人数连续三年创新高。",
        ),
        (
            "新一代手机芯片续航提升两成，明年初上市",
            ["The Verge", "Engadget", "Ars Technica"],
            "新一代手机芯片能耗降低两成，首批机型明年初上市。",
        ),
        (
            "气候峰会第二天，各国外交磋商仍未谈拢减排目标",
            ["BBC", "Al Jazeera", "DW", "The Guardian"],
            "峰会第二天，各方在减排目标上仍未谈拢。",
        ),
        (
            "开源项目贡献者创新高，开发者用工具写代码成主流",
            ["GitHub Blog", "InfoQ", "The Verge"],
            "开源项目今年的贡献者人数创新高，辅助写代码的工具用的人越来越多。",
        ),
        (
            "假期旅游高峰将至，多家航空公司加开航班",
            ["Reuters", "BBC", "CNA"],
            "假期出行高峰将至，多家航空公司加开航班。",
        ),
        (
            "卫生部门建议入冬前接种新版流感疫苗",
            ["BBC", "Reuters", "NPR"],
            "卫生部门建议入冬前接种新版流感疫苗。",
        ),
        (
            "畅销作家的新小说登上书籍销售榜首",
            ["The Guardian", "NPR", "BBC"],
            "畅销书作家的新小说上市一周登上榜首。",
        ),
    ],
    briefs={
        0: (
            "新的大模型在写代码、审代码的测试里更好了，能直接在编辑器里用。",
            "写代码的方式在变：越来越多的人先让 AI 写初稿，自己负责审。",
            "你最近在问「让 AI 先写测试再写代码靠不靠谱」，这次更新正好是在审代码上变强了。",
        ),
        1: (
            "探测器在月球背面着陆，照片经中继卫星传回。",
            "月球背面和地球直接通信不了，这次证明中继方案可行。",
            "你在找航天入门书，也问过「为什么月球背面通信这么难」，这条就是答案的实际例子。",
        ),
        2: (
            "央行这次不调利率，但暗示明年可能降。",
            "降息预期会影响存款利息和基金收益。",
            "你在考虑每月定投指数基金，利率往下走时，债基和宽基一般会先涨。",
        ),
        3: (
            "城市马拉松刷新了赛会纪录，报名人数连续三年创新高。",
            "参加的人越来越多，热门比赛越来越难报上名。",
            "你在准备十二周后的半马，可以提早看一下想跑的比赛什么时候开放报名。",
        ),
        4: (
            "新一代手机芯片能耗降低两成，明年初上市。",
            "续航是很多人换手机的头号原因。",
            "和你的兴趣关系不大。",
        ),
        5: (
            "峰会进入第二天，各国在减排目标上还没谈拢。",
            "目标定不下来，各国明年的减排政策都会跟着拖。",
            "和你的兴趣关系不大。",
        ),
        6: (
            "开源项目今年的贡献者创了新高，很多人用工具辅助写代码。",
            "写代码的门槛在降低，开源项目的维护方式也在变。",
            "你在用 AI 写代码，也在想怎么审 AI 写的代码，开源社区正在讨论同样的问题。",
        ),
        7: (
            "假期出行高峰快到了，多家航空公司加开航班。",
            "热门线路的票会比平时更早卖完。",
            "你上个月在排周末去杭州的行程，假期出门的话可以早点订。",
        ),
        8: (
            "卫生部门建议入冬前打新版流感疫苗。",
            "今年流行的毒株变了，旧疫苗的保护会弱一些。",
            "和你的兴趣关系不大。",
        ),
        9: (
            "一位畅销作家的新小说上市一周登上了榜首。",
            "这类书上榜通常会带动同类书的讨论。",
            "你最近在读《人类简史》，喜欢有争议的观点，可以看看书评里大家在争什么。",
        ),
    },
    interests=[
        ("AI", "AI 编程工具", "大模型 AI 写代码 LLM"),
        ("科学", "航天探索", "航天 探测器 月球 space NASA"),
        ("理财", "指数基金", "指数基金 定投 利率 funds investing"),
        ("体育", "跑步", "跑步 马拉松 running marathon"),
    ],
    ratings=[(True, "正好在想这个"), (True, None), (False, "太专业了")],
    labels=["追问到原理才停", "先做出来再说", "做决定要比三轮"],
    points=[
        (
            "about",
            "在一家公司做数据分析，平时用 Python 处理表格",
            "中性",
            "trait",
            [(0, "用 Python 工作", "pandas 读 csv 一直说编码不对")],
        ),
        (
            "now",
            "在准备十二周后的半程马拉松，现在 5 公里配速 6 分半",
            "中性",
            "state",
            [(2, "准备半马", "十二周后要跑半马")],
        ),
        (
            "now",
            "打算每月拿 1000 元定投指数基金",
            "中性",
            "state",
            [(1, "开始定投", "每个月拿 1000 块定投指数基金")],
        ),
        (
            "relations",
            "教父亲用手机视频通话，把字体调大以后他愿意用了",
            "中性",
            "trait",
            [(9, "教父亲用手机", "字体调大以后他终于愿意用了")],
        ),
        (
            "skills",
            "会用 Python 和 pandas 处理表格数据",
            "中性",
            "trait",
            [(0, "用 pandas", "pandas 读 csv 一直说编码不对")],
        ),
        (
            "skills",
            "用 AI 写代码时先让它写测试",
            "中性",
            "trait",
            [(7, "AI 先写测试", "我现在让 AI 先写测试再写代码")],
        ),
        (
            "decisions",
            "考虑换工作时，先列了一张表比较",
            "中性",
            "trait",
            [(5, "换工作列表", "换不换工作我列了一张表")],
        ),
        (
            "thinking",
            "做决定前把选项列成表，来回比两三轮才定",
            "长处",
            "trait",
            [
                (5, "比较三轮", "我好像总是比较三轮才敢定"),
                (1, "比较费率", "费率差 0.5% 长期影响有多大"),
            ],
        ),
        (
            "thinking",
            "答案能用了还要追问为什么",
            "长处",
            "trait",
            [
                (0, "追问原因", "改成 utf-8-sig 就好了，为什么？"),
                (6, "追问原理", "为什么月球背面的通信这么难"),
            ],
        ),
        (
            "doing",
            "学新东西先找能直接上手的办法，再回头看原理",
            "长处",
            "trait",
            [(8, "先练", "每天 20 分钟练口语"), (6, "入门书", "有没有入门一点的书")],
        ),
        (
            "emotions",
            "对自己的表现有点在意别人怎么看",
            "中性",
            "trait",
            [(8, "尴尬", "录下来听自己的发音好尴尬"), (4, "不同意", "我不太同意")],
        ),
    ],
    hobby_sections=[
        (
            "running",
            "跑步",
            "在练半马",
            "目标是十二周后跑完半程马拉松",
            2,
            "半马",
            "十二周后要跑半马",
        ),
        (
            "space",
            "航天",
            "入门中",
            "在找讲火箭和登月的入门书",
            6,
            "航天书",
            "想了解火箭和登月",
        ),
    ],
    system_prompt=(
        "我在用 Python 做一些数据处理，正在准备半程马拉松，也在学理财。"
        "我喜欢先拿到能用的办法，再弄清楚为什么。回答时请先给结论和能直接用的步骤，再解释原理。"
    ),
    guidelines=["我问为什么时，讲到原理为止，不要只给结论", "给建议时列出两三个选项和各自的代价"],
    searches=("马拉松", "基金", "为什么", "AI"),
)

EN = Content(
    language="en",
    shown_vault="~/Documents/eia-demo",
    readonly=(
        "This is a demo with made-up data, so nothing can be changed here. "
        'Install eia and it all works on your own computer (see "Install" in the README).'
    ),
    search_only="In the demo you can only search for: ",
    ai_reply="(The AI's answers are left out of the demo)",
    title_prefix="Demo · ",
    bar=(
        "This is an <b>eia demo</b>: the conversations, news and profile are all made up, "
        "and the buttons don't change anything."
        f'<a href="{INSTALL}/blob/main/README.en.md#install-in-two-steps" target="_blank" '
        'rel="noopener">Install it on your computer →</a>'
    ),
    chats=[
        (
            "chatgpt",
            "Python error reading a CSV",
            3,
            [
                "pandas keeps saying the encoding is wrong when I read this csv, what do I do",
                "Switching to utf-8-sig fixed it, but why?",
            ],
        ),
        (
            "claude",
            "Getting started with index funds",
            6,
            [
                "I want to put 300 a month into an index fund, which kind is safest",
                "How much does a 0.5% fee difference matter over 20 years",
            ],
        ),
        (
            "gemini",
            "Plan for my first half marathon",
            9,
            [
                "Half marathon in twelve weeks, my 5k pace is 6:30 per km right now",
                "The outside of my knee hurts a bit, should I stop running",
            ],
        ),
        (
            "chatgpt",
            "Two days in Lisbon for the weekend",
            12,
            [
                "Two days in Lisbon this weekend, I don't want to rush, plan it for me",
                "Any quiet places to stay near the old town",
            ],
        ),
        (
            "claude",
            "Notes on Sapiens",
            15,
            [
                "The book says the agricultural revolution was history's biggest fraud, "
                "I'm not sure I agree",
                "Find me some books that argue against this",
            ],
        ),
        (
            "chatgpt",
            "Making a table before deciding",
            20,
            [
                "I made a table on whether to change jobs, what did I miss",
                "I always seem to compare things three times before I decide",
            ],
        ),
        (
            "gemini",
            "Beginner books on space",
            24,
            [
                "I want to learn about rockets and moon landings, any beginner books",
                "Why is it so hard to communicate with the far side of the moon",
            ],
        ),
        (
            "claude",
            "A workflow for coding with AI",
            30,
            [
                "I have the AI write tests first and then the code, is that sensible",
                "How should I review code an LLM wrote",
            ],
        ),
        (
            "chatgpt",
            "Daily Spanish speaking practice",
            40,
            [
                "20 minutes of speaking practice a day, shadowing or talking on my own",
                "Listening to recordings of my own pronunciation is so awkward",
            ],
        ),
        (
            "gemini",
            "Helping my dad with his smartphone",
            55,
            [
                "Teaching my dad to video call on his phone, any simple way",
                "After making the font bigger he finally wants to use it",
            ],
        ),
    ],
    headlines=[
        (
            "OpenAI releases a new AI model that is better at writing and reviewing code",
            ["Reuters", "The Verge", "TechCrunch", "BBC"],
            "The new model does better on code writing and code review tests, "
            "and developers can use it right inside their editor.",
        ),
        (
            "Probe lands on the far side of the moon, first space photos sent back",
            ["BBC", "Reuters", "The Guardian", "DW", "NPR"],
            "The probe landed on the far side of the moon as planned; the first photos "
            "came back through a relay satellite.",
        ),
        (
            "Central bank holds interest rates, hints at cuts next year; funds rise",
            ["Reuters", "CNBC", "BBC"],
            "The central bank kept interest rates on hold and hinted at cuts next year; "
            "bonds and index funds rose.",
        ),
        (
            "City marathon breaks its record as running sign-ups hit a high for the third year",
            ["BBC Sport", "The Guardian", "Reuters"],
            "The city marathon, the year's biggest sports event, set a course record, and "
            "sign-ups reached a new high for the third year running.",
        ),
        (
            "Next-generation smartphone chip brings 20% longer battery life",
            ["The Verge", "Engadget", "Ars Technica"],
            "The new smartphone chip uses 20% less power; the first phones arrive early next year.",
        ),
        (
            "Climate summit day two: diplomacy still stuck on emission targets",
            ["BBC", "Al Jazeera", "DW", "The Guardian"],
            "On the summit's second day, countries still disagree on emission targets.",
        ),
        (
            "Open source contributors hit a record as developers code with AI tools",
            ["GitHub Blog", "InfoQ", "The Verge"],
            "Open source projects had more contributors than ever this year, and more "
            "developers write code with AI tools.",
        ),
        (
            "Holiday travel peak approaching, airlines add flights",
            ["Reuters", "BBC", "CNA"],
            "With the holiday travel peak approaching, several airlines are adding flights.",
        ),
        (
            "Health officials recommend the new flu vaccine before winter",
            ["BBC", "Reuters", "NPR"],
            "Health officials recommend getting the updated flu vaccine before winter.",
        ),
        (
            "Bestselling author's new novel tops the book charts",
            ["The Guardian", "NPR", "BBC"],
            "A bestselling author's new novel reached the top of the charts in its first week.",
        ),
    ],
    briefs={
        0: (
            "A new model writes and reviews code better, and works right inside the editor.",
            "How people code is changing: more of them let AI write the first draft and "
            "review it themselves.",
            "You recently asked whether having AI write tests before code is sensible; "
            "this update got better at exactly the reviewing part.",
        ),
        1: (
            "A probe landed on the far side of the moon; photos came back via a relay satellite.",
            "The far side can't talk to Earth directly, and this shows the relay approach works.",
            "You were looking for beginner space books and asked why the far side is hard to "
            "reach, this is a real example of the answer.",
        ),
        2: (
            "The central bank left rates alone but hinted it may cut next year.",
            "Expected cuts affect savings interest and fund returns.",
            "You're thinking about a monthly index fund plan; when rates fall, bond and "
            "broad index funds usually rise first.",
        ),
        3: (
            "The city marathon set a course record, with sign-ups up for the third year.",
            "More people are running, so popular races are getting harder to enter.",
            "You're training for a half marathon in twelve weeks; check early when the race "
            "you want opens registration.",
        ),
        4: (
            "A new smartphone chip uses 20% less power and ships early next year.",
            "Battery life is a top reason people change phones.",
            "Not much to do with your interests.",
        ),
        5: (
            "On day two of the summit, countries still haven't agreed on emission targets.",
            "Without targets, next year's climate policies will be delayed too.",
            "Not much to do with your interests.",
        ),
        6: (
            "Open source had record contributors this year, many coding with AI tools.",
            "Coding is getting easier to start, and how projects are maintained is changing.",
            "You code with AI and wonder how to review its code; the open source community "
            "is discussing the same question.",
        ),
        7: (
            "The holiday travel peak is near and airlines are adding flights.",
            "Tickets on popular routes will sell out earlier than usual.",
            "You were planning a weekend in Lisbon last month; book early if you travel "
            "over the holidays.",
        ),
        8: (
            "Health officials advise the new flu vaccine before winter.",
            "This year's strains changed, so last year's vaccine protects less.",
            "Not much to do with your interests.",
        ),
        9: (
            "A bestselling author's new novel hit number one in its first week.",
            "Books like this usually spark debate about similar titles.",
            "You're reading Sapiens and enjoy contested ideas; the reviews show what people "
            "are arguing about.",
        ),
    },
    interests=[
        ("AI", "AI coding tools", "AI model LLM code writing"),
        ("科学", "Space exploration", "space probe moon rocket NASA"),
        ("理财", "Index funds", "index fund interest rates funds investing"),
        ("体育", "Running", "running marathon race"),
    ],
    ratings=[(True, "Exactly what I was wondering about"), (True, None), (False, "Too technical")],
    labels=[
        "asks why until it makes sense",
        "builds first, polishes later",
        "compares three times",
    ],
    points=[
        (
            "about",
            "Works as a data analyst and handles spreadsheets with Python",
            "中性",
            "trait",
            [(0, "works with Python", "pandas keeps saying the encoding is wrong")],
        ),
        (
            "now",
            "Training for a half marathon in twelve weeks; 5k pace is 6:30 per km",
            "中性",
            "state",
            [(2, "training for a half", "Half marathon in twelve weeks")],
        ),
        (
            "now",
            "Planning to put 300 a month into an index fund",
            "中性",
            "state",
            [(1, "starting a fund plan", "put 300 a month into an index fund")],
        ),
        (
            "relations",
            "Taught their dad to video call; bigger fonts got him to use it",
            "中性",
            "trait",
            [(9, "helping dad", "After making the font bigger he finally wants to use it")],
        ),
        (
            "skills",
            "Handles table data with Python and pandas",
            "中性",
            "trait",
            [(0, "uses pandas", "pandas keeps saying the encoding is wrong")],
        ),
        (
            "skills",
            "Has AI write tests first when coding with it",
            "中性",
            "trait",
            [(7, "tests first", "I have the AI write tests first and then the code")],
        ),
        (
            "decisions",
            "Made a comparison table when thinking about changing jobs",
            "中性",
            "trait",
            [(5, "job table", "I made a table on whether to change jobs")],
        ),
        (
            "thinking",
            "Lists options in a table and compares them two or three times before deciding",
            "长处",
            "trait",
            [
                (5, "compares three times", "compare things three times before I decide"),
                (1, "compares fees", "How much does a 0.5% fee difference matter"),
            ],
        ),
        (
            "thinking",
            "Keeps asking why even after the answer works",
            "长处",
            "trait",
            [
                (0, "asks why", "Switching to utf-8-sig fixed it, but why?"),
                (6, "asks how", "Why is it so hard to communicate with the far side"),
            ],
        ),
        (
            "doing",
            "Starts new things with something hands-on, then goes back to the theory",
            "长处",
            "trait",
            [
                (8, "practice first", "20 minutes of speaking practice a day"),
                (6, "beginner books", "any beginner books"),
            ],
        ),
        (
            "emotions",
            "Cares a little about how others see their performance",
            "中性",
            "trait",
            [
                (8, "awkward", "my own pronunciation is so awkward"),
                (4, "disagrees", "I'm not sure I agree"),
            ],
        ),
    ],
    hobby_sections=[
        (
            "running",
            "Running",
            "training for a half",
            "Aims to finish a half marathon in twelve weeks",
            2,
            "half marathon",
            "Half marathon in twelve weeks",
        ),
        (
            "space",
            "Space",
            "just starting",
            "Looking for beginner books on rockets and moon landings",
            6,
            "space books",
            "I want to learn about rockets and moon landings",
        ),
    ],
    system_prompt=(
        "I do some data work in Python, I'm training for a half marathon and learning about "
        "investing. I like getting something that works first and then understanding why. "
        "Please give the conclusion and steps I can use right away first, then explain the why."
    ),
    guidelines=[
        "When I ask why, go all the way to the underlying reason, not just the conclusion",
        "When giving advice, list two or three options with their trade-offs",
    ],
    searches=("marathon", "fund", "why", "AI"),
)
CONTENTS = (ZH, EN)


def conversations(c: Content) -> list[Conversation]:
    found = []
    for n, (platform, title, days, mine) in enumerate(c.chats):
        start = NOW - dt.timedelta(days=days, hours=n)
        messages: list[Message] = []
        for i, text in enumerate(mine):
            messages.append(Message("user", start + dt.timedelta(minutes=4 * i), text))
            messages.append(
                Message("assistant", start + dt.timedelta(minutes=4 * i + 1), c.ai_reply)
            )
        found.append(
            Conversation(
                platform, f"demo-{n}", title, start, messages[-1].time, None, tuple(messages), True
            )
        )
    return found


def items(c: Content) -> list[list[Item]]:
    groups = []
    for n, (title, publishers, summary) in enumerate(c.headlines):
        group = []
        for m, publisher in enumerate(publishers):
            group.append(
                Item(
                    url=f"https://news.example/{n}-{m}",
                    title=title,
                    summary=summary,
                    publisher=publisher,
                    published=NOW - dt.timedelta(hours=2 + n + m),
                    feed_url=f"https://news.example/{publisher}",
                )
            )
        groups.append(group)
    return groups


def profile_points(c: Content, chat_ids: list[str]) -> Profile:
    profile = Profile(labels=list(c.labels), chapters=_empty_chapters())

    def obs(i: int, text: str, quote: str) -> Observation:
        day = (NOW - dt.timedelta(days=c.chats[i][2])).date().isoformat()
        return Observation(chat_ids[i], "cognition", "stated", text, (Quote(quote, "own", day),))

    by_key = {s.key: s for chapter in profile.chapters for s in chapter.subsections}
    for key, text, tone, kind, evidence in c.points:
        point = Point(text, "高", tuple(obs(*e) for e in evidence), kind=kind, tone=tone)
        by_key[key].points.append(point)
    interests = next(chapter for chapter in profile.chapters if chapter.key == "interests")
    interests.subsections = [
        Subsection(
            key,
            title,
            label=label,
            points=[Point(text, "高", (obs(i, what, quote),), kind="trait", tone="中性")],
        )
        for key, title, label, text, i, what, quote in c.hobby_sections
    ]
    profile.system_prompt = c.system_prompt
    profile.guidelines = list(c.guidelines)
    return profile


# ---------- 搭知识库 ----------


def build_vault(root: Path, c: Content) -> None:
    init_vault(root)
    data = yaml.safe_load((root / CONFIG_NAME).read_text(encoding="utf-8")) or {}
    data["timezone"] = "Asia/Shanghai"
    data["language"] = c.language
    data["llm"] = {
        "provider": "openai_compatible",
        "model": "deepseek-v4-flash",
        "api_base": "https://api.deepseek.com",
        "embed": {
            "provider": "openai_compatible",
            "model": "bge-m3",
            "api_base": "http://127.0.0.1:11434/v1",
        },
    }
    data["headlines"] = {
        "min_sources": 3,
        "cluster": "embed",
        "daily": 5,
        "feeds": [{"publisher": "BBC", "url": "https://feeds.bbci.co.uk/news/world/rss.xml"}],
    }
    (root / CONFIG_NAME).write_text(
        yaml.safe_dump(data, allow_unicode=True, sort_keys=False), encoding="utf-8"
    )
    import_conversations(root, conversations(c))

    directions = [
        Direction(d, "", (Interest(name, words, direction=d),)) for d, name, words in c.interests
    ]
    save_layers(root, directions[:3], source="accept")
    save_layers(root, directions, source="suggest")

    groups = items(c)
    save_items(root, [g[0] for g in groups])  # 为你挑的：每件事只留一篇，不然会按媒体重复出现
    write_groups(root, groups, now=NOW, tz=TZ, dry_run=False)

    # 看新闻的记录：最近 12 周有起有落，看板才有东西看
    def number(headline: rank.Ranked) -> int:
        """大事文件对应第几条新闻（按来源链接认，标题可能被换成别家的）。"""
        for source in headline.sources:
            match = re.match(r"https://news\.example/(\d+)-", source["url"])
            if match:
                return int(match.group(1))
        return -1

    loaded = rank.load_headlines(root)
    by_number = {number(h): h for h in loaded}
    plan = [
        ("AI", 0, (1, 2, 3, 5, 6, 8, 9, 10, 11)),
        ("科学", 1, (7, 8, 9, 10, 11)),
        ("理财", 2, (0, 1, 2, 3, 4, 5, 10)),
        ("国际", 5, (0, 1, 2, 3)),
        ("体育", 3, (11,)),
    ]
    for direction, index, weeks in plan:
        key = by_number[index].id
        for week in weeks:
            when = NOW - dt.timedelta(weeks=12 - week, hours=-3)
            rank.record(root, f"{key}-{week}", direction, "open", now=when)
            if week % 2:
                rank.record(root, f"{key}-{week}", direction, "read", now=when, seconds=240)
            if week % 3 == 0:
                rank.record(root, f"{key}-{week}", direction, "like", now=when)
    rank.record(root, by_number[6].id, "编程", "share", now=NOW - dt.timedelta(days=2))
    rank.record(root, by_number[8].id, "健康", "dislike", now=NOW - dt.timedelta(days=1))
    ranking = rank.rank(root, now=NOW)
    shown = [(h.id, g.direction) for g in ranking.groups for h in g.items]
    rank.note_seen(root, shown, now=NOW, tz=TZ)  # 网页上看过这些（看板的「每天挑的」要用方向）
    for headline in ranking.daily:
        n = number(headline)
        if n not in c.briefs:
            continue
        what, why, you = c.briefs[n]
        path = root / "inbox" / "headlines" / headline.file
        text = path.read_text(encoding="utf-8")
        text = update_frontmatter(text, {"briefed": NOW})
        atomic_write(path, brief_mod.place_brief(text, path, brief_mod.Brief(what, why, you)))

    for m, (relevant, why) in enumerate(c.ratings):
        item = groups[[0, 2, 4][m]][0]
        feedback.rate(
            root,
            item.url,
            title=item.title,
            publisher=item.publisher,
            interest=[c.interests[0][1], c.interests[2][1], c.interests[0][1]][m],
            relevant=relevant,
            why=why,
            now=NOW,
        )

    chat_ids = [f"demo-{n}" for n in range(len(c.chats))]
    links = {}
    for path in sorted((root / "chats").rglob("*.md")):
        meta = yaml.safe_load(path.read_text(encoding="utf-8").split("---")[1])
        links[str(meta["conversation_id"])] = ChatLink(str(meta["title"]), path.stem)
    write_profile(
        root,
        profile_points(c, chat_ids),
        [],
        links=links,
        period=((NOW - dt.timedelta(days=90)).date(), NOW.date()),
        chats=len(c.chats),
        model="deepseek-v4-flash",
        now=NOW,
        tz=TZ,
    )
    dashboard.write_dashboard(root, now=NOW)


# ---------- 存下网页每个操作的结果 ----------

BY_PATH = ("file", "conversation", "profile")
QUIET = {"headlines_event": {"ok": True}, "headlines_seen": {"ok": True, "skipped": []}}


def capture(root: Path, c: Content) -> dict[str, Any]:
    params = {"vault": str(root)}
    plain = [
        "info",
        "headlines_list",
        "digest_picks",
        "profiles",
        "dashboard",
        "files",
        "conversations",
        "chats_stats",
        "config_get",
        "setup_state",
        "archive_overview",
        "sync_overview",
        "interests_layers_get",
        "db_status",
        "llm_show",
        "sources_get",
        "vault_folders",
    ]
    out: dict[str, Any] = {name: server.ACTIONS[name](dict(params)) for name in plain}
    out["chats_dump"] = server.ACTIONS["chats_dump"]({**params, "only_me": True})
    keyed: dict[str, dict[str, Any]] = {name: {} for name in BY_PATH}
    for f in out["files"]["files"]:
        keyed["file"][f["path"]] = server.ACTIONS["file"]({**params, "path": f["path"]})
    for chat in out["conversations"]["conversations"]:
        keyed["conversation"][chat["path"]] = server.ACTIONS["conversation"](
            {**params, "path": chat["path"]}
        )
    for p in out["profiles"]["profiles"]:
        keyed["profile"][p["path"]] = server.ACTIONS["profile"]({**params, "path": p["path"]})
    keyed["search"] = {q: server.ACTIONS["search"]({**params, "q": q}) for q in c.searches}
    return {"plain": out, "keyed": keyed, "quiet": QUIET}


def scrub(text: str, root: Path, shown: str) -> str:
    """把临时文件夹和本机用户目录换成看得懂的假路径。"""
    for raw in {str(root), root.as_posix(), str(root).replace("\\", "\\\\")}:
        text = text.replace(raw, shown)
    home = str(Path.home())
    for raw in {home, Path.home().as_posix(), home.replace("\\", "\\\\")}:
        text = text.replace(raw, "~")
    return text


SHIM = """<script>
window.EIA_LANG = __LANG__;
window.EIA_DEMO = (() => {
  const DATA = __DATA__;
  const READONLY = __READONLY__;
  const SEARCH_ONLY = __SEARCH_ONLY__;
  const KEYS = { file: "path", conversation: "path", profile: "path", search: "q" };
  return {
    readonly: READONLY,
    vault: __VAULT__,
    switchLanguage() { location.href = __OTHER__; },
    async call(action, params) {
      if (DATA.quiet[action]) return DATA.quiet[action];
      if (KEYS[action]) {
        const hit = DATA.keyed[action][String(params[KEYS[action]] || "")];
        if (hit) return hit;
        const words = Object.keys(DATA.keyed.search).join(", ");
        if (action === "search") return { error: SEARCH_ONLY + words };
      }
      if (DATA.plain[action]) return DATA.plain[action];
      return { error: READONLY };
    },
  };
})();
try { localStorage.setItem("eia.setupDone", "1"); } catch {}
</script>
<div class="demo-bar">__BAR__</div>
<style>
.demo-bar { background: var(--accent); color: var(--accent-ink); padding: 8px 16px;
  font-size: 14px; text-align: center; }
.demo-bar a { color: inherit; text-decoration: underline; margin-left: 8px; }
</style>
"""


def build_one(out_dir: Path, c: Content, other: str, page: str, assets: str) -> Path:
    with tempfile.TemporaryDirectory(prefix="eia-demo-") as folder:
        # GitHub 的 Windows 机器上临时文件夹是 8.3 短名字（C:\Users\RUNNER~1\...），
        # 有的代码 resolve() 后变成长名字，替换不掉；一开始就用长名字
        root = Path(folder).resolve() / "vault"
        i18n.use(c.language)
        try:
            build_vault(root, c)
            data = capture(root, c)
        finally:
            i18n.use(None)
        text = scrub(json.dumps(data, ensure_ascii=False, default=str), root, c.shown_vault)
    page = page.replace("__ASSETS__", assets)
    shim = (
        SHIM.replace("__DATA__", text.replace("</", "<\\/"))
        .replace("__LANG__", json.dumps(c.language))
        .replace("__READONLY__", json.dumps(c.readonly, ensure_ascii=False))
        .replace("__SEARCH_ONLY__", json.dumps(c.search_only, ensure_ascii=False))
        .replace("__OTHER__", json.dumps(other))
        .replace("__VAULT__", json.dumps(c.shown_vault))
        .replace("__BAR__", c.bar)
    )
    page = re.sub(r"<body([^>]*)>", lambda m: m.group(0) + "\n" + shim, page, count=1)
    page = page.replace("<title>", "<title>" + c.title_prefix, 1)
    out_dir.mkdir(parents=True, exist_ok=True)
    target = out_dir / "index.html"
    atomic_write(target, page)
    return target


def shared_page(out_dir: Path) -> str:
    """Write the common stylesheet and script once, then return the HTML shell."""
    page = server.PAGE.read_text(encoding="utf-8")
    style = re.search(r"<style>\n(.*?)</style>", page, re.S)
    script = re.search(r"<script>\n(.*?)</script>", page, re.S)
    if style is None or script is None:
        raise ValueError("The app page must contain its inline style and script")
    out_dir.mkdir(parents=True, exist_ok=True)
    atomic_write(out_dir / "app.css", style[1])
    atomic_write(
        out_dir / "app.js",
        script[1]
        .replace("__TOKEN__", "demo")
        .replace("__DEFAULT_VAULT__", "window.EIA_DEMO.vault")
        .replace("__LANGUAGE__", "null")
        .replace("__EN__", json.dumps(i18n.catalog("en"), ensure_ascii=False)),
    )
    return page.replace(style[0], '<link rel="stylesheet" href="__ASSETS__app.css">', 1).replace(
        script[0], '<script src="__ASSETS__app.js"></script>', 1
    )


def build(out_dir: Path) -> list[Path]:
    """中文放在 out_dir，英文放在 out_dir/en；返回两个文件。"""
    use_fake_model()
    page = shared_page(out_dir)
    targets = [
        build_one(out_dir, ZH, "en/", page, ""),
        build_one(out_dir / "en", EN, "../", page, "../"),
    ]
    (out_dir.parent / ".nojekyll").write_text("", encoding="utf-8")
    return targets


def main() -> None:
    parser = argparse.ArgumentParser(description="生成网上的只读演示（中文和英文）")
    parser.add_argument("--out", default=str(ROOT / "docs" / "demo"))
    args = parser.parse_args()
    for target in build(Path(args.out)):
        print(f"已生成  {target}（{target.stat().st_size // 1024} KB）")


if __name__ == "__main__":
    main()
