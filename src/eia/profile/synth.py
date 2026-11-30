"""第 3 步：把观察汇总成画像（docs/specs/profile.delta-split.md 第 1–7 节）。

画像分「记忆」和「人格」两部分，分 4 次请求：记忆前半、记忆后半、人格，最后根据人格和
「关于我」里不含个人信息的要点写「给 AI 的说明」。后面的请求看得到前面写过的要点（不含个人信息）。

只发观察和原话，不发整段对话。程序负责：引用不存在的观察编号就丢掉、一条证据都没有的要点改成未解问题；
对话数、天数、日期按证据算；硬规则和「你没意识到的你」的证据门槛；时间线的年份要在证据里查得到；
证据重合的要点只留一条；未解问题去重；人格和「给 AI 的说明」里的个人信息换掉。
"""

from __future__ import annotations

import re
from collections.abc import Sequence
from dataclasses import dataclass, field
from typing import Literal

from pydantic import BaseModel

from eia.chat.source import normalize
from eia.interests.config import normalize_direction
from eia.llm import Client
from eia.privacy import first_person, scrub
from eia.profile.extract import Observation
from eia.profile.prompts import (
    CATEGORIES,
    PART_AI,
    PART_MEMORY_A,
    PART_MEMORY_B,
    PART_MEMORY_C,
    PART_PERSONA,
)

SYNTH_CHARS = 120_000  # 一次汇总最多发这么多字的观察（约 8 万 token）；超过时按月均匀挑
QUOTE_CHARS = 60
MAX_LABELS = 5
MAX_EXAMPLES = 5
MIN_EXAMPLE_CHARS = 6  # 太短的原话（「礼貌」）看不出说话方式，不当示例
INTEREST = "interest"

Confidence = Literal["高", "中", "低"]
Part = Literal["memory", "persona"]
Tone = Literal["长处", "短处", "中性"]
_KIND_NAMES = {"stated": "说过", "inferred": "推断", "excerpt": "原话"}

MEMORY: Part = "memory"
PERSONA: Part = "persona"
PART_TITLES = {MEMORY: "第一部分　记忆", PERSONA: "第二部分　人格"}

# 章：(key, 标题, 属于哪部分, 固定的小节 (key, 标题))。兴趣的小节由 AI 定；
# 小节标题为空的章只有一个小节，不显示小节标题
CHAPTERS: tuple[tuple[str, str, Part, tuple[tuple[str, str], ...]], ...] = (
    ("about", "关于我", MEMORY, (("about", ""),)),
    ("now", "近况", MEMORY, (("now", ""),)),
    ("relations", "关系", MEMORY, (("relations", ""),)),
    (
        "career",
        "学业与职业",
        MEMORY,
        (("education", "教育"), ("goals", "职业目标"), ("skills", "技能与项目")),
    ),
    ("interests", "兴趣", MEMORY, ()),
    ("wishes", "想做的清单", MEMORY, (("wishes", ""),)),
    ("decisions", "决策记录", MEMORY, (("decisions", ""),)),
    ("timeline", "时间线", MEMORY, (("timeline", ""),)),
    ("rules", "第 0 层　硬规则", PERSONA, (("rules", ""),)),
    ("identity", "第 1 层　身份", PERSONA, (("identity", ""),)),
    ("voice", "第 2 层　说话方式", PERSONA, (("voice", ""),)),
    # 作者给的 20 条性格清单归成的七组（profile.delta-persona-groups.md 第 2 节）
    (
        "groups",
        "第 3 层　七个方面",
        PERSONA,
        (
            ("values", "价值观"),
            ("thinking", "怎么想、怎么做决定"),
            ("emotions", "情绪和压力"),
            ("people", "和人相处"),
            ("intimacy", "亲密关系"),
            ("doing", "做事和承诺"),
            ("outlook", "看自己、看世界"),
        ),
    ),
    ("hidden", "你可能没意识到的你", PERSONA, (("hidden", ""),)),
)
_REQUESTS = (
    (PART_MEMORY_A, ("about", "now", "relations", "career")),
    (PART_MEMORY_B, ("interests",)),  # 兴趣单独一次：和后三章放一起时 AI 常把后三章空着
    (PART_MEMORY_C, ("wishes", "decisions", "timeline")),
    (PART_PERSONA, ("rules", "identity", "voice", "groups", "hidden")),
)
DATED = ("decisions", "timeline")  # 这两章的要点按 when 排，前面写时间
TIMELINE = "timeline"
DECISIONS = "decisions"
WISHES = "wishes"
WISH_STATUSES = ("在做", "在想", "放下了")
HIDDEN = "hidden"
# 人格（含「你可能没意识到的你」）每条至少几个不同对话（profile.delta-persona-groups.md 第 8 节）
PERSONA_MIN_CHATS = 2
RULES = "rules"
RULES_MIN_CHATS = 3  # 硬规则至少几个不同对话（profile.delta-split.md 第 8 节第 3 条）
MAX_RULES = 7
ABOUT = "about"
VOICE = "voice"
GROUPS = "groups"
GROUP_KEYS = ("values", "thinking", "emotions", "people", "intimacy", "doing", "outlook")
GROUP_MAX = 3  # 七组每组最多几条
_RULE_FALLBACKS = GROUP_KEYS
# 记忆只写事实：出现这些描述人的说法就丢掉（profile.delta-persona-groups.md 第 1 节）
TRAIT_WORDS = ("你似乎", "看起来", "你习惯", "你总是", "你几乎总是", "你喜欢", "你倾向", "你往往")
MAX_GAPS = 12
OVERLAP = 0.5  # 两条要点的证据重合超过较多那条的一半，算同一件事
SIMILAR_TEXT = 0.5  # 两句话按字的二元组重合到这个程度算重复（还不清楚的地方、人格和记忆之间）
_YEAR = re.compile(r"(?<!\d)((?:19|20)\d{2})(?:[-./年](\d{1,2}))?")


class _Point(BaseModel):
    text: str
    confidence: Confidence
    evidence: list[str]
    kind: Literal["state", "trait"] = "trait"  # 状态（会结束的事）还是特点
    status: str = ""  # 只有想做的清单用：在做 / 在想 / 放下了
    when: str = ""  # 只有决策和时间线用：事情发生的时间
    private: bool = False  # 只有「关于我」用：含个人信息
    tone: Tone = "中性"  # 只有人格用
    fallback: str = ""  # 只有硬规则用：证据不够时放进哪个小节
    reading: bool = (
        False  # 只有人格用：这条也用到了长期阅读记录（profile.delta-reading.md 第 4 节）
    )


class _Sub(BaseModel):
    key: str
    title: str = ""
    label: str = ""
    summary: str = ""
    points: list[_Point] = []
    examples: list[str] = []  # 只有说话方式用：观察编号
    # 只有兴趣用：挑新闻用的方向、说明、关键词、会不会有新闻（interest-digest.delta-auto 第 1 节）
    direction: str = ""
    news_description: str = ""
    search: list[str] = []
    news: bool = True


class _Gap(BaseModel):
    aspect: str = ""
    text: str = ""


class _Reply(BaseModel):
    labels: list[str] = []
    subsections: list[_Sub]
    gaps: list[_Gap] = []
    private_terms: list[str] = []


class _Instructions(BaseModel):
    system_prompt: str
    guidelines: list[str] = []


@dataclass(frozen=True)
class Rejected:
    """你在上一版里勾掉的结论：「不像我」，或者原因以「过时」开头的「已经变了」。"""

    text: str
    why: str = ""
    outdated: bool = False


@dataclass(frozen=True)
class Point:
    text: str
    confidence: Confidence
    evidence: tuple[Observation, ...]
    kind: Literal["state", "trait"] = "trait"
    status: str = ""
    when: str = ""  # 核对过的发生时间（2025-09、2025、从小）；空的就用「提到」的日期
    private: bool = False
    tone: Tone = "中性"
    reading: bool = False  # 人格条目也用到了长期阅读记录：证据后面标「＋长期阅读记录」

    @property
    def last_day(self) -> str | None:
        return max(self._days, default=None)

    @property
    def chats(self) -> int:
        return len({o.chat_id for o in self.evidence})

    @property
    def days(self) -> int:
        return len(self._days)

    @property
    def first_day(self) -> str | None:
        return min(self._days, default=None)

    @property
    def early(self) -> bool:
        """「从小」「高中」这类没有年份的时间：放进时间线的「早年」。"""
        return bool(self.when) and _YEAR.search(self.when) is None

    @property
    def sort_key(self) -> str:
        if self.when and not self.early:
            return self.when
        return self.first_day or ""

    @property
    def _days(self) -> set[str]:
        return set().union(*(o.days for o in self.evidence))


@dataclass
class Subsection:
    key: str
    title: str
    label: str = ""
    summary: str = ""
    points: list[Point] = field(default_factory=list)
    examples: list[str] = field(default_factory=list)  # 说话方式的示例原话，程序从观察里取
    news: NewsUse | None = None  # 只有兴趣有：挑新闻怎么用它


@dataclass(frozen=True)
class NewsUse:
    """一个兴趣拿来挑新闻时用的东西，写进画像正文那一行「挑新闻用」。"""

    direction: str
    description: str
    search: tuple[str, ...] = ()
    news: bool = True


@dataclass
class Chapter:
    key: str
    title: str
    part: Part
    subsections: list[Subsection]


@dataclass
class Profile:
    labels: list[str]
    chapters: list[Chapter]
    # 还不清楚的地方（方面, 说明）：不写进画像，存进数据库给聊聊用（persona-groups 第 3 节）
    gaps: list[tuple[str, str]] = field(default_factory=list)
    system_prompt: str = ""
    guidelines: list[str] = field(default_factory=list)
    omitted: int = 0  # 超过 SYNTH_CHARS 没发出去的观察
    own_rules: list[str] = field(default_factory=list)  # 你在「我的补充」里自己写的硬规则
    private_terms: list[str] = field(default_factory=list)  # 只用来过滤，不写进文件
    duplicates: int = 0  # 证据重合、被去掉的要点
    unsupported: int = 0  # 没有证据、或证据不够又没处放的要点，丢掉
    memory_traits: int = 0  # 记忆里写成描述人的句子、被丢掉的要点
    persona_repeats: int = 0  # 人格里和记忆字面很像、被丢掉的要点
    reading: list[str] = field(default_factory=list)  # 长期阅读记录的统计句，只发给人格那次请求

    @property
    def thin(self) -> list[str]:
        """人格七组里一条都没有的组：画像末尾列出「这些方面材料还很少」。"""
        return [
            s.title for c in self.chapters if c.key == GROUPS for s in c.subsections if not s.points
        ]

    @property
    def points(self) -> int:
        return sum(len(s.points) for c in self.chapters for s in c.subsections)

    @property
    def tones(self) -> tuple[int, int]:
        """人格部分的（长处, 短处）条数。"""
        persona = [
            p for c in self.chapters if c.part == PERSONA for s in c.subsections for p in s.points
        ]
        return sum(p.tone == "长处" for p in persona), sum(p.tone == "短处" for p in persona)

    @property
    def lopsided(self) -> bool:
        """短处比长处多一倍以上（profile.delta-split.md 第 5 节）：只提示，不拦。"""
        strong, weak = self.tones
        return weak > 0 and weak >= 2 * strong


def synthesize(
    client: Client,
    observations: Sequence[Observation],
    rejected: Sequence[Rejected],
    *,
    titles: dict[str, str],
    own_rules: Sequence[str] = (),
    reading: Sequence[str] = (),
) -> Profile:
    numbered, omitted = _fit(list(observations), titles)
    by_id = {f"O{i}": obs for i, (obs, _) in enumerate(numbered, start=1)}
    base = "\n".join([*(line for _, line in numbered), *_rejected_lines(rejected)])
    profile = Profile(
        labels=[],
        chapters=_empty_chapters(),
        omitted=omitted,
        own_rules=list(own_rules),
        reading=[line.strip() for line in reading if line.strip()],
    )
    chapters = {c.key: c for c in profile.chapters}
    gaps: list[tuple[str, str]] = []
    for system, keys in _REQUESTS:
        if not numbered:
            continue
        prompt = base + _written(profile)
        if system == PART_PERSONA and profile.reading:
            prompt += _reading_block(profile.reading)
        reply = client.complete_json(prompt, _Reply, system=system)
        if system == PART_PERSONA:
            profile.labels = _labels(reply.labels)
        if system == PART_MEMORY_A:
            profile.private_terms = [t.strip() for t in reply.private_terms if t.strip()]
        gaps.extend((g.aspect.strip(), g.text.strip()) for g in reply.gaps if g.text.strip())
        for sub in reply.subsections:
            _fill(sub, [chapters[k] for k in keys], by_id, profile)
    for dated in chapters[DECISIONS].subsections:
        dated.points.sort(key=lambda p: p.sort_key)
    for dated in chapters[TIMELINE].subsections:
        dated.points.sort(key=lambda p: (not p.early, p.sort_key))  # 「早年」在前，按 AI 给的顺序
    profile.duplicates = _dedupe(profile)
    profile.persona_repeats = _drop_retold(profile)
    for group in chapters[GROUPS].subsections:  # 去重之后再限量：被去掉的不占名额
        group.points = group.points[:GROUP_MAX]
    profile.gaps = _distinct_gaps(gaps)[:MAX_GAPS]
    _scrub_persona(profile)
    if profile.points or profile.own_rules:
        instructions = client.complete_json(summary_text(profile), _Instructions, system=PART_AI)
        terms = profile.private_terms
        profile.system_prompt = scrub(instructions.system_prompt.strip(), terms)
        profile.guidelines = [
            first_person(scrub(g.strip(), terms)) for g in instructions.guidelines if g.strip()
        ]
    return profile


def _reading_block(lines: Sequence[str]) -> str:
    """只有统计句，不带新闻标题（profile.delta-reading.md 第 4、7 节）。"""
    return "\n\n".join(
        [
            "",
            "【长期阅读记录】程序统计的看新闻记录，只是辅助：它只能加强已经有对话证据（观察编号）的条目，"
            "不能单独写出一条；用到它的条目把 reading 设为 true。",
            "\n".join(f"- {line}" for line in lines),
        ]
    )


def summary_text(profile: Profile) -> str:
    """第 4 次请求发的内容：人格的结论，加「关于我」里不含个人信息的要点；不带观察和原话。"""
    lines = ["核心标签：" + " · ".join(profile.labels)]
    about = [p for c in profile.chapters if c.key == ABOUT for s in c.subsections for p in s.points]
    public = [p for p in about if not p.private]
    if public:
        lines += ["\n## 关于我（基本信息）", *(f"- {p.text}" for p in public)]
    if profile.own_rules:
        lines += ["\n## TA自己写的硬规则", *(f"- {r}" for r in profile.own_rules)]
    for chapter in profile.chapters:
        if chapter.part != PERSONA:
            continue
        lines.append(f"\n## {chapter.title}")
        for sub in chapter.subsections:
            if not sub.points:
                continue
            head = " ".join(part for part in (sub.title, sub.label and f"【{sub.label}】") if part)
            if head or sub.summary:
                lines.append(f"### {head} {sub.summary}".rstrip())
            lines.extend(f"- {p.text}" for p in sub.points)
    return "\n".join(lines)


def _rejected_lines(rejected: Sequence[Rejected]) -> list[str]:
    lines: list[str] = []
    wrong = [r for r in rejected if not r.outdated]
    changed = [r for r in rejected if r.outdated]
    if wrong:
        lines.append("\nTA说过不像TA的结论（不要再这样写）：")
        lines.extend(f"- {r.text}" + (f"（原因：{r.why}）" if r.why else "") for r in wrong)
    if changed:
        lines.append(
            "\nTA说过已经过时的状态（当时没错，现在变了）：写进 timeline 当作过去的事，"
            "括号里是TA说的现在的情况，写进相应的小节："
        )
        lines.extend(f"- {r.text}" + (f"（现在：{r.why}）" if r.why else "") for r in changed)
    return lines


def _written(profile: Profile) -> str:
    """前面的请求已经写好的要点（不含个人信息），附在后面请求的末尾，免得重复。"""
    texts = [
        p.text for c in profile.chapters for s in c.subsections for p in s.points if not p.private
    ]
    if not texts:
        return ""
    head = "\n\n已经写过的要点（这些事实不要再写；人格里说到时只说模式，不复述事实）："
    return head + "".join(f"\n- {t}" for t in texts)


def _empty_chapters() -> list[Chapter]:
    return [
        Chapter(key, title, part, [Subsection(k, t) for k, t in subs])
        for key, title, part, subs in CHAPTERS
    ]


def _labels(raw: list[str]) -> list[str]:
    return list(dict.fromkeys(label.strip() for label in raw if label.strip()))[:MAX_LABELS]


def _fill(
    sub: _Sub, chapters: list[Chapter], by_id: dict[str, Observation], profile: Profile
) -> None:
    key = sub.key.strip()
    target: Subsection | None = None
    if key == INTEREST:
        interests = next((c for c in chapters if c.key == "interests"), None)
        if interests is None or not sub.title.strip():
            return  # 没有标题的兴趣不知道放哪
        target = Subsection(INTEREST, sub.title.strip())
        target.news = NewsUse(
            normalize_direction(sub.direction),
            " ".join(sub.news_description.split()),
            tuple(dict.fromkeys(t.strip() for t in sub.search if t.strip()))[:3],
            sub.news,
        )
        interests.subsections.append(target)
    else:
        target = _find(chapters, key)
    if target is None:
        return  # 不是这次请求该写的小节
    target.label = target.label or sub.label.strip()
    target.summary = target.summary or sub.summary.strip()
    if key == VOICE:
        target.examples = _examples(sub.examples, by_id)
    persona = any(c.part == PERSONA for c in chapters)
    for point in sub.points:
        text = point.text.strip()
        if not text:
            continue
        evidence = tuple(
            dict.fromkeys(by_id[e.strip()] for e in point.evidence if e.strip() in by_id)
        )
        if not evidence:
            profile.unsupported += 1
            continue
        if not persona and any(word in text for word in TRAIT_WORDS):
            profile.memory_traits += 1  # 记忆只写事实，描述人的句子属于人格
            continue
        chats = len({o.chat_id for o in evidence})
        place: Subsection | None = target
        if persona and chats < PERSONA_MIN_CHATS:
            # 人格说的是「你是这样的人」，一个对话撑不起（2026-11-30 作者：没有就不写）
            profile.unsupported += 1
            continue
        if key == RULES and (chats < RULES_MIN_CHATS or len(target.points) >= MAX_RULES):
            fallback = point.fallback.strip()
            place = _find(chapters, fallback) if fallback in _RULE_FALLBACKS else None
        if place is None:
            profile.unsupported += 1  # 证据不够当硬规则，又没说放哪
            continue
        status = ""
        if key == WISHES:
            status = point.status.strip() if point.status.strip() in WISH_STATUSES else "在想"
        when = _when(point.when, evidence, early_ok=key == TIMELINE) if key in DATED else ""
        place.points.append(
            Point(
                text,
                point.confidence,
                evidence,
                "trait" if persona else point.kind,
                status,
                when,
                point.private and key == ABOUT,
                point.tone if persona else "中性",
                point.reading and persona and bool(profile.reading),
            )
        )


def _find(chapters: list[Chapter], key: str) -> Subsection | None:
    return next((s for c in chapters for s in c.subsections if s.key == key), None)


def _examples(ids: list[str], by_id: dict[str, Observation]) -> list[str]:
    """说话方式的示例：程序从观察里取核对过的、你自己写的原话，不用 AI 写的句子。"""
    found: list[str] = []
    for raw in ids:
        obs = by_id.get(raw.strip())
        quote = next((q for q in obs.quotes if q.kind != "ai"), None) if obs else None
        if quote is not None and len(normalize(quote.text)) >= MIN_EXAMPLE_CHARS:
            found.append(" ".join(quote.text.split()))
    return list(dict.fromkeys(found))[:MAX_EXAMPLES]


def _when(raw: str, evidence: tuple[Observation, ...], *, early_ok: bool) -> str:
    """事情发生的时间（profile.delta-split.md 第 4 节）。

    有年份的：年份要在证据的原话或观察里出现过（2025、25 年都算），否则不用。
    没有年份的（从小、高中）：时间线照写，决策记录不用。不用的时候显示「提到」的日期。
    """
    raw = " ".join(raw.split())
    if not raw:
        return ""
    match = _YEAR.search(raw)
    if match is None:
        return raw if early_ok else ""
    year = match[1]
    said = " ".join([o.text for o in evidence] + [q.text for o in evidence for q in o.quotes])
    if year not in said and f"{year[2:]}年" not in said.replace(" ", ""):
        return ""
    month = match[2]
    return f"{year}-{int(month):02d}" if month and 1 <= int(month) <= 12 else year


def _dedupe(profile: Profile) -> int:
    """证据重合超过一半的要点只留先写的（按章的顺序）。

    「重合」按证据多的那条算：一条证据很多的硬规则不会把只引用其中一条的要点当成重复。
    只在同一部分里比，不和同一小节的比：记忆里的事实和人格里的模式本来就可能用同一段话做证据。
    想做的清单只是名字、「你可能没意识到的你」本来就是综合别处的证据，都不比；
    决策记录和时间线是按时间排的另一种看法，只和彼此比，重合时留决策。
    """
    dropped = 0
    kept: list[tuple[Part, str, str, set[int]]] = []  # 部分、章、小节、证据
    order = sorted(profile.chapters, key=lambda c: (c.part, c.key == TIMELINE))
    for chapter in order:
        if chapter.key in (WISHES, HIDDEN):
            continue
        for sub in chapter.subsections:
            survivors: list[Point] = []
            for point in sub.points:
                ids = {id(o) for o in point.evidence}
                if any(
                    part == chapter.part
                    and sub_key != sub.key
                    and _comparable(chapter.key, chapter_key)
                    and len(ids & other) > OVERLAP * max(len(ids), len(other))
                    for part, chapter_key, sub_key, other in kept
                ):
                    dropped += 1
                    continue
                kept.append((chapter.part, chapter.key, sub.key, ids))
                survivors.append(point)
            sub.points = survivors
    return dropped


def _comparable(a: str, b: str) -> bool:
    return (a in DATED) == (b in DATED)


def _distinct_gaps(gaps: list[tuple[str, str]]) -> list[tuple[str, str]]:
    kept: list[tuple[tuple[str, str], set[str]]] = []
    for gap in gaps:
        grams = _bigrams(gap[1])
        if any(_similar(grams, other) for _, other in kept):
            continue
        kept.append((gap, grams))
    return [g for g, _ in kept]


def _drop_retold(profile: Profile) -> int:
    """人格的要点和记忆的某一条字面很像：是在复述记忆里的事，丢掉人格这条。"""
    memory = [  # 个人信息的要点不比：人格里出现的那些原词反正会被换掉
        _bigrams(p.text)
        for c in profile.chapters
        if c.part == MEMORY
        for s in c.subsections
        for p in s.points
        if not p.private
    ]
    dropped = 0
    for chapter in profile.chapters:
        if chapter.part != PERSONA:
            continue
        for sub in chapter.subsections:
            kept = [p for p in sub.points if not any(_similar(_bigrams(p.text), m) for m in memory)]
            dropped += len(sub.points) - len(kept)
            sub.points = kept
    return dropped


def _bigrams(text: str) -> set[str]:
    chars = [c for c in text if c.isalnum()]
    return {a + b for a, b in zip(chars, chars[1:], strict=False)}


def _similar(a: set[str], b: set[str]) -> bool:
    if not a or not b:
        return False
    return len(a & b) / len(a | b) >= SIMILAR_TEXT


def _scrub_persona(profile: Profile) -> None:
    """人格部分写进文件前换掉个人信息（profile.delta-split.md 第 2 节）。"""
    terms = profile.private_terms
    profile.labels = [scrub(label, terms) for label in profile.labels]
    for chapter in profile.chapters:
        if chapter.part != PERSONA:
            continue
        for sub in chapter.subsections:
            sub.label = scrub(sub.label, terms)
            sub.summary = scrub(sub.summary, terms)
            sub.examples = [scrub(e, terms) for e in sub.examples]
            sub.points = [
                Point(
                    scrub(p.text, terms),
                    p.confidence,
                    p.evidence,
                    p.kind,
                    p.status,
                    p.when,
                    p.private,
                    p.tone,
                    p.reading,
                )
                for p in sub.points
            ]


def _fit(
    observations: list[Observation], titles: dict[str, str]
) -> tuple[list[tuple[Observation, str]], int]:
    """编号并写成一行一条。

    总字数超过 SYNTH_CHARS 时按月轮流挑：每轮从每个月各挑一条（月内先挑最新的），
    直到装满，这样每个时期都有份，不会只剩最近几个月（docs/specs/profile.delta-sampling.md）。
    你主动补充的（访谈回答、「我的补充」）一律先放进去。
    """
    sizes = [len(_line("O0000", obs, titles)) for obs in observations]
    if sum(sizes) <= SYNTH_CHARS:
        picked = list(range(len(observations)))
    else:
        picked, size = [], 0
        mine = [i for i, o in enumerate(observations) if any(q.kind == "self" for q in o.quotes)]
        mine_set = set(mine)
        for i in mine:
            if size + sizes[i] <= SYNTH_CHARS:
                picked.append(i)
                size += sizes[i]
        months: dict[str, list[int]] = {}
        for i, obs in enumerate(observations):
            if i not in mine_set:
                months.setdefault(max(obs.days, default="")[:7] or "未知", []).append(i)
        queues = [
            sorted(items, key=lambda i: max(observations[i].days, default=""), reverse=True)
            for _, items in sorted(months.items())
        ]
        while any(queues):
            for queue in queues:
                if queue:
                    i = queue.pop(0)
                    if size + sizes[i] <= SYNTH_CHARS:
                        picked.append(i)
                        size += sizes[i]
    kept = sorted(
        (observations[i] for i in picked), key=lambda o: (max(o.days, default=""), o.chat_id)
    )
    numbered = [(obs, _line(f"O{i}", obs, titles)) for i, obs in enumerate(kept, start=1)]
    return numbered, len(observations) - len(kept)


def _line(label: str, obs: Observation, titles: dict[str, str]) -> str:
    quote = next((q for q in obs.quotes if q.kind != "ai"), obs.quotes[0] if obs.quotes else None)
    said = f"「{' '.join(quote.text.split())[:QUOTE_CHARS]}」" if quote else ""
    days = "、".join(sorted(obs.days)) or "日期未知"
    text = f"{obs.text}｜" if obs.text else ""
    kind = _KIND_NAMES[obs.kind]
    if any(q.kind == "self" for q in obs.quotes):
        kind += "·主动补充"  # 访谈回答和「我的补充」：TA最新、最可信的说法
    title = titles.get(obs.chat_id, "")
    return (
        f"[{label}] {CATEGORIES[obs.category]}｜（{kind}）{text}原话：{said}｜对话：{title}｜{days}"
    )
