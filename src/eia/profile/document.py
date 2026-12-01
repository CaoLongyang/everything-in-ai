"""第 4 步：写画像文件；读上一版里你标了「不像我」的结论（docs/specs/profile.md 第 5、7 节）。

结构见 docs/specs/profile.delta-split.md 第 1 节：记忆、人格两部分，加「给 AI 的说明」。

每次新建一个文件，不覆盖旧版本，也不改你已有的画像。
"""

from __future__ import annotations

import datetime as dt
import re
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path

from eia.i18n import tr
from eia.profile.extract import Observation
from eia.profile.synth import (
    ABOUT,
    DATED,
    GROUPS,
    PART_TITLES,
    RULES,
    TIMELINE,
    VOICE,
    WISHES,
    Chapter,
    NewsUse,
    Point,
    Profile,
    Rejected,
)
from eia.schema.ids import new_id
from eia.schema.io import FrontmatterError, create_new, read_document, render_document
from eia.schema.model import SCHEMA_VERSION, EntryType, Status
from eia.schema.validate import iter_markdown
from eia.schema.vault import dir_for

QUOTE_CHARS = 100
ALIAS_CHARS = 30  # 链接显示的对话标题；Gemini 常拿第一句话当标题，很长
EVIDENCE_SHOWN = 8
EMPTY = "（材料里没有）"
REJECT_BOX = "不像我"
REJECTED_HEADING = "## 你说过不像你的"
CHANGED_HEADING = "## 你说过已经变了的"
PRIVATE_NOTE = (
    "> 下面几条含个人信息，只留在这个文件里：「给 AI 的说明」不用它们，访谈和聊聊也不发。"
)
OWN_RULE = "（你自己写的）"
INTERESTS = "interests"
READING_MARK = (
    "；＋长期阅读记录"  # 人格条目也用到了长期阅读记录（profile.delta-reading.md 第 4 节）
)
EXAMPLES_HEADING = "**示例原话**"
EXAMPLE_MARK = "- 「"  # 示例原话的行：访谈和聊聊只发结论，不发这些
AI_HEADING = "## 给 AI 的说明"
THIN = "这方面材料还很少。"
THIN_LINE = "这些方面材料还很少："
OUTDATED = "过时"  # 勾掉一条、原因以它开头：当时没错，现在变了（profile.delta-v2b.md 第 3.2 节）
# 第一、二版：「- [x] 不像我｜结论（把握：…）原因」
_CHECKED = re.compile(r"^- \[[xX]\] " + REJECT_BOX + r"｜(?P<text>.+?)（把握：[^）]*）(?P<why>.*)$")
# 现在：「- [x] **时间** 结论[^3] 原因」，时间只有决策记录和时间线有
# （2025-09、从小、（2025-01 提到））；
# 想做的清单是「- [x] **名字** · 状态 …」，名字后面跟着「·」，不算时间
_CHECKED_NOTE = re.compile(
    r"^- \[[xX]\] (?:\*\*(?P<day>[^*]+)\*\* (?!·))?"
    r"(?P<text>.+?)\[\^\d+\](?P<why>.*)$"
)
_CARRIED = re.compile(r"^- (?P<text>.+?)(?:——原因：(?P<why>.*))?$")


@dataclass(frozen=True)
class ChatLink:
    title: str
    stem: str  # 对话文件名去掉 .md，用来写 [[链接]]


def latest_profile(root: Path) -> Path | None:
    """最新一份画像（按 created）。读不了的文件跳过。"""
    best: tuple[str, Path] | None = None
    for path in iter_markdown(root):
        try:
            meta = read_document(path).meta
        except FrontmatterError:
            continue
        if meta.get("type") != EntryType.profile.value:
            continue
        created = str(meta.get("created") or "")
        if best is None or created > best[0]:
            best = (created, path)
    return best[1] if best else None


def read_rejected(path: Path | None) -> list[Rejected]:
    """勾了「不像我」的结论，加上那份画像里已经带过来的「你说过不像你的」。"""
    if path is None:
        return []
    found: dict[str, Rejected] = {}
    carried_kind: bool | None = None  # 在哪一节：None 不是带过来的；False 不像我；True 已经变了
    for line in read_document(path).body.replace("\r\n", "\n").split("\n"):
        if line.startswith("## "):
            heading = line.strip()
            carried_kind = (
                False
                if heading == REJECTED_HEADING
                else True
                if heading == CHANGED_HEADING
                else None
            )
            continue
        match = _CHECKED.match(line.strip())
        if match is not None:
            text = match["text"].strip()
            found[text] = _rejected(text, match["why"])
            continue
        noted = _CHECKED_NOTE.match(line.strip())
        if noted is not None:
            text = noted["text"].strip().replace("**", "")
            text = f"{noted['day']}｜{text}" if noted["day"] else text
            found[text] = _rejected(text, noted["why"])
            continue
        carried = _CARRIED.match(line.strip()) if carried_kind is not None else None
        if carried is not None:
            text = carried["text"].strip()
            why = (carried["why"] or "").strip()
            found.setdefault(text, Rejected(text, why, outdated=bool(carried_kind)))
    return list(found.values())


def write_profile(
    root: Path,
    profile: Profile,
    rejected: Sequence[Rejected],
    *,
    links: dict[str, ChatLink],
    period: tuple[dt.date, dt.date],
    chats: int,
    model: str,
    now: dt.datetime,
    tz: dt.tzinfo | None,
    skipped: int = 0,
    recent: Sequence[str] = (),
) -> Path:
    folder = root / dir_for(EntryType.profile.value)
    folder.mkdir(parents=True, exist_ok=True)
    day = now.astimezone(tz).date().isoformat()
    span = f"{period[0].isoformat()} ~ {period[1].isoformat()}"
    for number in range(1, 1000):
        title = f"{day} 画像" if number == 1 else f"{day} 画像 {number}"
        path = folder / f"{title}.md"
        if path.exists():
            continue
        meta = {
            "schema": SCHEMA_VERSION,
            "id": new_id(EntryType.profile.value, now),
            "type": EntryType.profile.value,
            "title": title,
            "created": now.replace(microsecond=0),
            "status": Status.inbox.value,
            "tags": [],
            "source": "eia-profile",
            "period": span,
            "chats": chats,
            "model": model,
        }
        body = render_body(
            profile, rejected, links=links, span=span, chats=chats, skipped=skipped, recent=recent
        )
        try:
            create_new(path, render_document(meta, body))
        except FileExistsError:
            continue
        return path
    raise FileExistsError(tr("{folder} 里今天的画像太多了", folder=folder))


def render_body(
    profile: Profile,
    rejected: Sequence[Rejected],
    *,
    links: dict[str, ChatLink],
    span: str,
    chats: int,
    skipped: int = 0,
    recent: Sequence[str] = (),
) -> str:
    """recent：兴趣一章最后程序写的「最近在看的」（profile.delta-reading.md 第 3 节）。

    没有阅读记录时是空的。
    """
    notes: list[str] = []  # 文末的证据脚注
    strong, weak = profile.tones
    out = [
        "# 个人画像",
        "",
        f"> 根据 {chats} 个对话（{span}）生成。写「你似乎……」的是 AI 的推断，不是你说过的话。",
        "> 每条后面的小数字是证据，在文末。觉得哪条不像你，勾上它前面的方框，后面可以写原因；"
        "下次生成时会避开。",
        "> 这份画像包含你的个人信息（学号、住址等），只在「关于我」里；"
        "第二部分和「给 AI 的说明」不含这些。分享或同步到网上之前先看一遍。",
        *(
            [
                f"> 另有 {skipped} 个对话这次没分析成（AI 的回复格式不对），"
                "没算进这份画像；下次生成时会重试。"
            ]
            if skipped
            else []
        ),
        *(
            [
                f"> 这一版短处写得比长处多（长处 {strong} 条、短处 {weak} 条），"
                "可能是因为你跟 AI 聊的多是卡住、要帮忙的事。"
            ]
            if profile.lopsided
            else []
        ),
        "",
        "**一句话的你：** " + (" · ".join(profile.labels) or "（还没有）"),
        "",
        "## 目录",
        "",
    ]
    for part, title in PART_TITLES.items():
        names = "、".join(
            c.title for c in profile.chapters if c.part == part and _has_content(c, profile)
        )
        out.append(f"- **{title}**：{names or EMPTY}")
    out += ["- **给 AI 的说明**：系统提示词、分析与对话准则", ""]
    if profile.omitted:
        out += [f"> 观察太多，按时间均匀挑了一部分，有 {profile.omitted} 条没有参与汇总。", ""]
    part_shown = ""
    for chapter in profile.chapters:
        out += ["---", ""]
        if chapter.part != part_shown:
            part_shown = chapter.part
            out += [f"# {PART_TITLES[chapter.part]}", ""]
        out += [f"## {chapter.title}", ""]
        if chapter.key == INTERESTS and recent and not chapter.subsections:
            out += [*recent]  # 只有程序统计的时候，不再写「（还没有）」
        else:
            out += _chapter(chapter, profile, links, notes)
            if chapter.key == INTERESTS:
                out += [*recent]
    out += ["---", "", AI_HEADING, "", "### 系统提示词", ""]
    if profile.system_prompt:
        out += ["> 可以直接复制给 ChatGPT、Claude 等 AI，让它一开始就了解你。", ""]
        out += ["````text", profile.system_prompt.replace("````", "```"), "````", ""]
    else:
        out += [EMPTY, ""]
    out += ["### 分析与对话准则", ""]
    out += [f"- {_one_line(g)}" for g in profile.guidelines] or [EMPTY]
    out.append("")
    thin = _thin(profile)
    if thin:
        out += ["---", "", f"> {THIN_LINE}{'、'.join(thin)}（聊聊时会慢慢补）", ""]
    wrong = [r for r in rejected if not r.outdated]
    changed = [r for r in rejected if r.outdated]
    if wrong:
        out += [REJECTED_HEADING, "", "> 下次生成时也会避开这些。想撤回，删掉那一行就行。", ""]
        out += [f"- {r.text}" + (f"——原因：{r.why}" if r.why else "") for r in wrong]
        out.append("")
    if changed:
        out += [
            CHANGED_HEADING,
            "",
            "> 当时没错、现在变了的。下次生成时写进时间线当作过去的事。",
            "",
        ]
        out += [f"- {r.text}" + (f"——原因：{r.why}" if r.why else "") for r in changed]
        out.append("")
    if notes:
        out += ["---", "", "## 证据", "", *notes, ""]
    return "\n".join(out)


NEWS_MARK = "> 挑新闻用："
NO_NEWS = "不太会有新闻，不用来挑"


def news_line(use: NewsUse) -> str:
    """兴趣小节里「挑新闻用」那一行（interest-digest.delta-auto.md 第 1 节），你读得到。"""
    if not use.news:
        return NEWS_MARK + NO_NEWS
    parts = [f"方向 {_one_line(use.direction)}"]
    if use.search:
        parts.append("关键词 " + "、".join(_one_line(t) for t in use.search))
    if use.description:
        parts.append(_one_line(use.description))
    return NEWS_MARK + " · ".join(parts)


def _thin(profile: Profile) -> list[str]:
    """材料还很少的方面：人格七组里空着的组。只写名字，不写问句。

    不按「还不清楚的地方」涉及的方面列：一个方面有一处不清楚，不等于这方面材料少。
    """
    return list(dict.fromkeys(profile.thin))


def _has_content(chapter: Chapter, profile: Profile) -> bool:
    if chapter.key == RULES and profile.own_rules:
        return True
    return any(s.points for s in chapter.subsections)


def _chapter(
    chapter: Chapter, profile: Profile, links: dict[str, ChatLink], notes: list[str]
) -> list[str]:
    out: list[str] = []
    if not chapter.subsections:
        return [EMPTY, ""]
    dated = chapter.key in DATED
    for sub in chapter.subsections:
        if sub.title:
            out += [f"### {_one_line(sub.title)}", ""]
        if chapter.key == GROUPS and not sub.points:
            out += [THIN, ""]
            continue
        own = [f"- {_one_line(r)}{OWN_RULE}" for r in profile.own_rules] if sub.key == RULES else []
        if not sub.points and not own:
            out += [EMPTY, ""]
            continue
        intro = " —— ".join(
            part
            for part in (sub.label and f"**{_one_line(sub.label)}**", _one_line(sub.summary))
            if part
        )
        if intro:
            out += [f"> {intro}", ""]
        if sub.news is not None:
            out += [news_line(sub.news), ""]
        out += own
        public = [p for p in sub.points if not p.private]
        private = [p for p in sub.points if p.private] if sub.key == ABOUT else []
        early = [p for p in public if p.early] if chapter.key == TIMELINE else []
        if early:
            out += ["**早年**", ""]
            out += [_point(p, links, notes, dated=True) for p in early]
            out += ["", "**按时间**", ""]
            public = [p for p in public if not p.early]
        out += [_point(p, links, notes, dated=dated, wish=chapter.key == WISHES) for p in public]
        if private:
            out += ["", PRIVATE_NOTE, ""]
            out += [_point(p, links, notes, dated=False) for p in private]
        if sub.key == VOICE and sub.examples:
            out += ["", EXAMPLES_HEADING, ""]
            out += [f"{EXAMPLE_MARK}{_one_line(e)}」" for e in sub.examples]
        out.append("")
    return out


def _point(
    point: Point, links: dict[str, ChatLink], notes: list[str], *, dated: bool, wish: bool = False
) -> str:
    """正文一行；证据作为脚注加到 notes。"""
    number = len(notes) + 1
    count = f"{point.chats} 个对话" + (f"、{point.days} 天" if point.days else "")
    shown = [_evidence(obs, links) for obs in point.evidence[:EVIDENCE_SHOWN]]
    if len(point.evidence) > EVIDENCE_SHOWN:
        shown.append(f"……还有 {len(point.evidence) - EVIDENCE_SHOWN} 条")
    reading = READING_MARK if point.reading else ""
    notes.append(f"[^{number}]: 把握{point.confidence} · {count}：" + "；".join(shown) + reading)
    text = _one_line(point.text)
    if wish:
        first, last = _month_day(point.first_day), _month_day(point.last_day)
        return f"- [ ] **{text}** · {point.status} · 首次 {first} · 最近 {last}[^{number}]"
    when = f"**{_when(point)}** " if dated else ""
    as_of = f"（截至 {point.last_day[:7]}）" if point.kind == "state" and point.last_day else ""
    return f"- [ ] {when}{text}{as_of}[^{number}]"


def _when(point: Point) -> str:
    """事情发生的时间；核对不过的写成「提到」的月份（profile.delta-split.md 第 4 节）。"""
    if point.when:
        return _one_line(point.when).replace("*", "")
    return f"（{point.first_day[:7]} 提到）" if point.first_day else "日期未知"


def _month_day(day: str | None) -> str:
    return day[5:] if day else "日期未知"


def _rejected(text: str, why: str) -> Rejected:
    reason = _why(why)
    if reason.startswith(OUTDATED):
        return Rejected(
            text, reason.removeprefix(OUTDATED).lstrip("：:，, ").strip(), outdated=True
        )
    return Rejected(text, reason)


def _evidence(obs: Observation, links: dict[str, ChatLink]) -> str:
    own = next((q for q in obs.quotes if q.kind != "ai"), obs.quotes[0])
    quote = _one_line(own.text)
    quote = quote if len(quote) <= QUOTE_CHARS else quote[:QUOTE_CHARS] + "…"
    link = links.get(obs.chat_id)
    alias = _one_line(link.title).replace("|", "｜") if link else ""
    alias = alias if len(alias) <= ALIAS_CHARS else alias[:ALIAS_CHARS] + "…"
    where = f"[[{link.stem}|{alias}]]" if link else "（对话文件找不到了）"
    pasted = "；同时贴回了 AI 的一段话" if any(q.kind == "ai" for q in obs.quotes) else ""
    return f"「{quote}」—— {where}{pasted}"


def _one_line(text: str) -> str:
    return " ".join(text.replace("[[", "[ [").replace("]]", "] ]").split())


def _why(text: str) -> str:
    return text.strip().removeprefix("原因").lstrip("：:，, ").strip()
