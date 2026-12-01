"""生成网上的只读演示（docs/demo/index.html）：和 eia app 一样的网页，里面全是虚构的数据。

用法：
    .venv\\Scripts\\python scripts\\build_demo.py [--out docs/demo]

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
from pathlib import Path
from typing import Any

import yaml

from eia import llm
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
SHOWN_VAULT = "~/Documents/eia-演示"
READONLY = (
    "这是演示，数据都是虚构的，不能改。"
    "装好 eia 以后，在你自己的电脑上就能用（见 README「怎么装」）。"
)
NOW = dt.datetime.now(dt.UTC).replace(microsecond=0)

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


# ---------- 虚构的对话 ----------

CHATS: list[tuple[str, str, int, list[str]]] = [
    # (平台, 标题, 几天前, 「我」说的话)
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
]


def conversations() -> list[Conversation]:
    found = []
    for n, (platform, title, days, mine) in enumerate(CHATS):
        start = NOW - dt.timedelta(days=days, hours=n)
        messages: list[Message] = []
        for i, text in enumerate(mine):
            messages.append(Message("user", start + dt.timedelta(minutes=4 * i), text))
            messages.append(
                Message(
                    "assistant",
                    start + dt.timedelta(minutes=4 * i + 1),
                    "（演示里 AI 的回答省略了）",
                )
            )
        found.append(
            Conversation(
                platform, f"demo-{n}", title, start, messages[-1].time, None, tuple(messages), True
            )
        )
    return found


# ---------- 虚构的新闻 ----------

HEADLINES: list[tuple[str, list[str], str]] = [
    # (标题, 哪几家, 摘要)。标题里带上方向的关键词，假的向量模型才归得对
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
]


def items() -> list[list[Item]]:
    groups = []
    for n, (title, publishers, summary) in enumerate(HEADLINES):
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


BRIEFS = {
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
}


# ---------- 虚构的画像 ----------


def profile_points(chat_ids: list[str]) -> Profile:
    profile = Profile(
        labels=["追问到原理才停", "先做出来再说", "做决定要比三轮"], chapters=_empty_chapters()
    )

    def obs(i: int, text: str, quote: str) -> Observation:
        day = (NOW - dt.timedelta(days=CHATS[i][2])).date().isoformat()
        return Observation(chat_ids[i], "cognition", "stated", text, (Quote(quote, "own", day),))

    def point(text: str, *evidence: Observation, tone: str = "中性", kind: str = "trait") -> Point:
        return Point(text, "高", tuple(evidence), kind=kind, tone=tone)

    by_key = {s.key: s for c in profile.chapters for s in c.subsections}
    by_key["about"].points = [
        point(
            "在一家公司做数据分析，平时用 Python 处理表格",
            obs(0, "用 Python 工作", "pandas 读 csv 一直说编码不对"),
        ),
    ]
    interests = next(c for c in profile.chapters if c.key == "interests")
    interests.subsections = [
        Subsection(
            "running",
            "跑步",
            label="在练半马",
            points=[point("目标是十二周后跑完半程马拉松", obs(2, "半马", "十二周后要跑半马"))],
        ),
        Subsection(
            "space",
            "航天",
            label="入门中",
            points=[point("在找讲火箭和登月的入门书", obs(6, "航天书", "想了解火箭和登月"))],
        ),
    ]
    by_key["now"].points = [
        point(
            "在准备十二周后的半程马拉松，现在 5 公里配速 6 分半",
            obs(2, "准备半马", "十二周后要跑半马"),
            kind="state",
        ),
        point(
            "打算每月拿 1000 元定投指数基金",
            obs(1, "开始定投", "每个月拿 1000 块定投指数基金"),
            kind="state",
        ),
    ]
    by_key["relations"].points = [
        point(
            "教父亲用手机视频通话，把字体调大以后他愿意用了",
            obs(9, "教父亲用手机", "字体调大以后他终于愿意用了"),
        ),
    ]
    by_key["skills"].points = [
        point(
            "会用 Python 和 pandas 处理表格数据",
            obs(0, "用 pandas", "pandas 读 csv 一直说编码不对"),
        ),
        point("用 AI 写代码时先让它写测试", obs(7, "AI 先写测试", "我现在让 AI 先写测试再写代码")),
    ]
    by_key["decisions"].points = [
        point("考虑换工作时，先列了一张表比较", obs(5, "换工作列表", "换不换工作我列了一张表")),
    ]
    by_key["thinking"].points = [
        point(
            "做决定前把选项列成表，来回比两三轮才定",
            obs(5, "比较三轮", "我好像总是比较三轮才敢定"),
            obs(1, "比较费率", "费率差 0.5% 长期影响有多大"),
            tone="长处",
        ),
        point(
            "答案能用了还要追问为什么",
            obs(0, "追问原因", "改成 utf-8-sig 就好了，为什么？"),
            obs(6, "追问原理", "为什么月球背面的通信这么难"),
            tone="长处",
        ),
    ]
    by_key["doing"].points = [
        point(
            "学新东西先找能直接上手的办法，再回头看原理",
            obs(8, "先练", "每天 20 分钟练口语"),
            obs(6, "入门书", "有没有入门一点的书"),
            tone="长处",
        ),
    ]
    by_key["emotions"].points = [
        point(
            "对自己的表现有点在意别人怎么看",
            obs(8, "尴尬", "录下来听自己的发音好尴尬"),
            obs(4, "不同意", "我不太同意"),
            tone="中性",
        ),
    ]
    profile.system_prompt = (
        "我在用 Python 做一些数据处理，正在准备半程马拉松，也在学理财。"
        "我喜欢先拿到能用的办法，再弄清楚为什么。回答时请先给结论和能直接用的步骤，再解释原理。"
    )
    profile.guidelines = [
        "我问为什么时，讲到原理为止，不要只给结论",
        "给建议时列出两三个选项和各自的代价",
    ]
    return profile


# ---------- 搭知识库 ----------


def build_vault(root: Path) -> None:
    init_vault(root)
    data = yaml.safe_load((root / CONFIG_NAME).read_text(encoding="utf-8")) or {}
    data["timezone"] = "Asia/Shanghai"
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
    import_conversations(root, conversations())

    directions = [
        Direction("AI", "", (Interest("AI 编程工具", "大模型 AI 写代码 LLM", direction="AI"),)),
        Direction(
            "科学", "", (Interest("航天探索", "航天 探测器 月球 space NASA", direction="科学"),)
        ),
        Direction(
            "理财",
            "",
            (Interest("指数基金", "指数基金 定投 利率 funds investing", direction="理财"),),
        ),
        Direction(
            "体育", "", (Interest("跑步", "跑步 马拉松 running marathon", direction="体育"),)
        ),
    ]
    save_layers(root, directions[:3], source="accept")
    save_layers(root, directions, source="suggest")

    groups = items()
    save_items(root, [g[0] for g in groups])  # 为你挑的：每件事只留一篇，不然会按媒体重复出现
    write_groups(root, groups, now=NOW, tz=TZ, dry_run=False)

    # 看新闻的记录：最近 12 周有起有落，看板才有东西看
    def number(headline: rank.Ranked) -> int:
        """大事文件对应 HEADLINES 的第几条（按来源链接认，标题可能被换成别家的）。"""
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
    rank.note_seen(root, shown, now=NOW, tz=TZ)  # 试用台上看过这些（看板的「每天挑的」要用方向）
    for headline in ranking.daily:
        n = number(headline)
        if n not in BRIEFS:
            continue
        what, why, you = BRIEFS[n]
        path = root / "inbox" / "headlines" / headline.file
        text = path.read_text(encoding="utf-8")
        text = update_frontmatter(text, {"briefed": NOW})
        atomic_write(path, brief_mod.place_brief(text, path, brief_mod.Brief(what, why, you)))

    for m, (relevant, why) in enumerate(
        [(True, "正好在想这个"), (True, None), (False, "太专业了")]
    ):
        item = groups[[0, 2, 4][m]][0]
        feedback.rate(
            root,
            item.url,
            title=item.title,
            publisher=item.publisher,
            interest=["AI 编程工具", "指数基金", "AI 编程工具"][m],
            relevant=relevant,
            why=why,
            now=NOW,
        )

    chat_ids = [f"demo-{n}" for n in range(len(CHATS))]
    links = {}
    for path in sorted((root / "chats").rglob("*.md")):
        meta = yaml.safe_load(path.read_text(encoding="utf-8").split("---")[1])
        links[str(meta["conversation_id"])] = ChatLink(str(meta["title"]), path.stem)
    write_profile(
        root,
        profile_points(chat_ids),
        [],
        links=links,
        period=((NOW - dt.timedelta(days=90)).date(), NOW.date()),
        chats=len(CHATS),
        model="deepseek-v4-flash",
        now=NOW,
        tz=TZ,
    )
    dashboard.write_dashboard(root, now=NOW)


# ---------- 存下网页每个操作的结果 ----------

BY_PATH = ("file", "conversation", "profile")
SEARCHES = ("马拉松", "基金", "为什么", "AI")
QUIET = {"headlines_event": {"ok": True}, "headlines_seen": {"ok": True, "skipped": []}}


def capture(root: Path) -> dict[str, Any]:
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
        "interests_layers_get",
        "db_status",
        "llm_show",
    ]
    out: dict[str, Any] = {name: server.ACTIONS[name](dict(params)) for name in plain}
    out["chats_dump"] = server.ACTIONS["chats_dump"]({**params, "only_me": True})
    keyed: dict[str, dict[str, Any]] = {name: {} for name in BY_PATH}
    for f in out["files"]["files"]:
        keyed["file"][f["path"]] = server.ACTIONS["file"]({**params, "path": f["path"]})
    for c in out["conversations"]["conversations"]:
        keyed["conversation"][c["path"]] = server.ACTIONS["conversation"](
            {**params, "path": c["path"]}
        )
    for p in out["profiles"]["profiles"]:
        keyed["profile"][p["path"]] = server.ACTIONS["profile"]({**params, "path": p["path"]})
    keyed["search"] = {q: server.ACTIONS["search"]({**params, "q": q}) for q in SEARCHES}
    return {"plain": out, "keyed": keyed, "quiet": QUIET}


def scrub(text: str, root: Path) -> str:
    """把临时文件夹和本机用户目录换成看得懂的假路径。"""
    for raw in {str(root), root.as_posix(), str(root).replace("\\", "\\\\")}:
        text = text.replace(raw, SHOWN_VAULT)
    home = str(Path.home())
    for raw in {home, Path.home().as_posix(), home.replace("\\", "\\\\")}:
        text = text.replace(raw, "~")
    return text


SHIM = """<script>
window.EIA_DEMO = (() => {
  const DATA = __DATA__;
  const READONLY = __READONLY__;
  const KEYS = { file: "path", conversation: "path", profile: "path", search: "q" };
  return {
    readonly: READONLY,
    async call(action, params) {
      if (DATA.quiet[action]) return DATA.quiet[action];
      if (KEYS[action]) {
        const hit = DATA.keyed[action][String(params[KEYS[action]] || "")];
        if (hit) return hit;
        const words = Object.keys(DATA.keyed.search).join("、");
        if (action === "search") return { error: "演示里只能搜这几个词：" + words };
      }
      if (DATA.plain[action]) return DATA.plain[action];
      return { error: READONLY };
    },
  };
})();
try { localStorage.setItem("eia.setupDone", "1"); } catch {}
</script>
<div class="demo-bar">这是 <b>eia 的演示</b>：里面的对话、新闻、画像都是虚构的，
按钮点了不会改任何东西。
<a href="https://github.com/CaoLongyang/everything-in-ai#怎么装两步"
target="_blank" rel="noopener">怎么装到自己电脑上 →</a></div>
<style>
.demo-bar { background: var(--accent); color: var(--accent-ink); padding: 8px 16px;
  font-size: 14px; text-align: center; }
.demo-bar a { color: inherit; text-decoration: underline; margin-left: 8px; }
</style>
"""


def build(out_dir: Path) -> Path:
    use_fake_model()
    with tempfile.TemporaryDirectory(prefix="eia-demo-") as folder:
        root = Path(folder) / "vault"
        build_vault(root)
        data = capture(root)
        text = scrub(json.dumps(data, ensure_ascii=False, default=str), root)
    page = server.PAGE.read_text(encoding="utf-8")
    page = page.replace("__TOKEN__", "demo").replace("__DEFAULT_VAULT__", json.dumps(SHOWN_VAULT))
    shim = SHIM.replace("__DATA__", text.replace("</", "<\\/")).replace(
        "__READONLY__", json.dumps(READONLY)
    )
    page = re.sub(r"<body([^>]*)>", lambda m: m.group(0) + "\n" + shim, page, count=1)
    page = page.replace("<title>", "<title>演示 · ", 1)
    out_dir.mkdir(parents=True, exist_ok=True)
    target = out_dir / "index.html"
    target.write_text(page, encoding="utf-8")
    (out_dir.parent / ".nojekyll").write_text("", encoding="utf-8")
    return target


def main() -> None:
    parser = argparse.ArgumentParser(description="生成网上的只读演示")
    parser.add_argument("--out", default=str(ROOT / "docs" / "demo"))
    args = parser.parse_args()
    target = build(Path(args.out))
    print(f"已生成  {target}（{target.stat().st_size // 1024} KB）")


if __name__ == "__main__":
    main()
