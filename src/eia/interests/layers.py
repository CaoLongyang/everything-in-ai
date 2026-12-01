"""兴趣分两层：大方向和具体话题；候选、保存、AI 补说明。

见 docs/specs/interest-digest.delta-layers.md。

候选有四种来源，全部默认不勾（已经是两层写法时，现在存着的那些勾着）：
固定的大方向、最新画像「兴趣」一章的小节、现在的兴趣清单、`suggest` 让 AI 补好说明的话题。
"""

from __future__ import annotations

import datetime as dt
import re
from collections.abc import Sequence
from dataclasses import dataclass, field, replace
from pathlib import Path

from pydantic import BaseModel

from eia import llm
from eia.db import history
from eia.i18n import tr
from eia.interests.config import (
    DIRECTIONS,
    OTHER,
    Direction,
    Interest,
    InterestsError,
    is_layered,
    load_digest_config,
    load_directions,
    normalize_direction,
    split_terms,
)
from eia.interests.prompts import SUGGEST_SYSTEM
from eia.privacy import scrub
from eia.profile.document import NEWS_MARK, NO_NEWS
from eia.schema.configedit import update_section
from eia.schema.ids import new_id
from eia.schema.io import FrontmatterError, atomic_write, read_document, render_document
from eia.schema.model import SCHEMA_VERSION, EntryType, Status

SUGGEST = Path("interests") / "suggest.md"
INTEREST_CHAPTER = "## 兴趣"
NOT_NEWS_HEADING = "## 看起来不太会有新闻的（默认不显示）"
DESCRIPTION_CHARS = 120
SAME_TOPIC = 0.75  # 画像兴趣和保存的话题向量相似度到这里算同一件事（ADR 0006 第 23 条）

_FOOTNOTE = re.compile(r"\[\^\d+\]")
_POINT = re.compile(r"^- \[[ xX]\] (.+)$")
_ITEM = re.compile(r"^- \[([ xX])\] \*\*(.+?)\*\*\s*[：:]?\s*(.*)$")
_SEARCH = re.compile(r"^\s+- 搜索[：:]\s*(.*)$")
_EXCLUDE = re.compile(r"^\s+- 不要[：:]\s*(.*)$")


@dataclass
class Candidate:
    """选择界面上的一个话题气泡。"""

    interest: Interest
    source: str  # 画像 / 现在的 / 建议
    checked: bool = False
    news: bool = True


@dataclass
class DirectionChoice:
    """选择界面上的一个大方向气泡和它下面的话题。"""

    name: str
    description: str = ""
    checked: bool = False
    topics: list[Candidate] = field(default_factory=list)


# ---------- 候选 ----------


def candidates(root: Path) -> list[DirectionChoice]:
    """固定的大方向在前，再是现有清单和建议里出现的其他方向；最后是「其他」。"""
    layered = is_layered(root)
    found: dict[str, DirectionChoice] = {name: DirectionChoice(name) for name in DIRECTIONS}

    def add(direction: str, candidate: Candidate) -> None:
        choice = found.setdefault(direction, DirectionChoice(direction))
        if candidate.interest.name not in {c.interest.name for c in choice.topics}:
            choice.topics.append(candidate)

    for direction in load_directions(root):
        choice = found.setdefault(direction.name, DirectionChoice(direction.name))
        choice.description = choice.description or direction.description
        choice.checked = choice.checked or layered
        for topic in direction.topics:
            add(direction.name, Candidate(topic, "现在的", checked=layered))
    for name, interest, news in read_suggest(root):
        add(name, Candidate(interest, "建议", news=news))
    skip = set(load_digest_config(root).skip)
    for interest, known in profile_topics(root):
        used = bool(known) and interest.name not in skip  # 有新闻、没被点掉的，挑新闻时自动在用
        add(interest.direction, Candidate(interest, "画像", checked=used, news=known is not False))
    other = found.pop(OTHER, None)
    ordered = list(found.values())
    return [*ordered, other] if other else ordered


def profile_topics(root: Path) -> list[tuple[Interest, bool | None]]:
    """最新一份画像「兴趣」一章里的每个小节当一个话题，带上会不会有新闻。

    有「挑新闻用」那一行的（interest-digest.delta-auto.md 第 1 节）用它的方向、说明、关键词；
    旧画像没有这一行：说明取自小节的要点，放进「其他」，有没有新闻不知道（None）。
    """
    from eia.profile.document import latest_profile

    path = latest_profile(root)
    if path is None:
        return []
    found: list[tuple[Interest, bool | None]] = []
    title, points, use = "", list[str](), ""
    for line in [*_interest_chapter(path).split("\n"), "### "]:
        if line.startswith("### "):
            if title:
                found.append(_profile_topic(title, points, use))
            title, points, use = line[4:].strip(), [], ""
            continue
        if line.startswith(NEWS_MARK) and title:
            use = line.removeprefix(NEWS_MARK).strip()
            continue
        match = _POINT.match(line.strip())
        if match and title:
            points.append(_FOOTNOTE.sub("", match.group(1)).strip())
    return found


def interest_points(root: Path) -> list[str]:
    """最新画像「兴趣」一章的每个要点，前面带小节名（headline-radar.delta-brief.md 第 3 节）。"""
    from eia.profile.document import latest_profile

    path = latest_profile(root)
    if path is None:
        return []
    found: list[str] = []
    title = ""
    for line in _interest_chapter(path).splitlines():
        if line.startswith("### "):
            title = line[4:].strip()
            continue
        match = _POINT.match(line.strip())
        if match:
            text = _FOOTNOTE.sub("", match.group(1)).strip()
            found.append(f"{title}：{text}" if title else text)
    return found


def _profile_topic(title: str, points: list[str], use: str) -> tuple[Interest, bool | None]:
    if not use:
        return Interest(title, "；".join(points)[:DESCRIPTION_CHARS], direction=OTHER), None
    if use.startswith(NO_NEWS):
        return Interest(title, "；".join(points)[:DESCRIPTION_CHARS], direction=OTHER), False
    direction, description = OTHER, ""
    search: tuple[str, ...] = ()
    for part in (p.strip() for p in use.split(" · ")):
        if part.startswith("方向 "):
            direction = normalize_direction(part.removeprefix("方向 "))
        elif part.startswith("关键词 "):
            search = split_terms(part.removeprefix("关键词 "))
        else:
            description = part
    description = description or "；".join(points)[:DESCRIPTION_CHARS]
    return Interest(title, description, search=search, direction=direction), True


def digest_interests(
    root: Path,
    *,
    required: bool = True,
    client: llm.Client | None = None,
    save: bool = True,
) -> list[Interest]:
    """挑新闻用的兴趣：你保存的，加上最新画像里会有新闻、没被点掉的。

    见 interest-digest.delta-auto.md 第 2 节。

    和保存的同名、或者意思差不多（向量相似度 ≥ SAME_TOPIC）的画像兴趣不用，以你保存的为准。
    没配向量模型或者连不上时只按名字去重。
    """
    from eia.interests.config import load_digest_config, load_interests

    saved = load_interests(root)
    names = {i.name for i in saved}
    skip = set(load_digest_config(root).skip)
    auto = [
        interest
        for interest, news in profile_topics(root)
        if news and interest.name not in names and interest.name not in skip
    ]
    found = saved + _drop_similar(root, auto, saved, client, save=save)
    if not found and required:
        raise InterestsError(
            tr(
                "还没有兴趣：先生成画像（eia profile run --yes），画像里的兴趣会自动拿来挑新闻；"
                "也可以在试用台的兴趣清单里自己选"
            )
        )
    return found


def _drop_similar(
    root: Path,
    auto: list[Interest],
    saved: list[Interest],
    client: llm.Client | None,
    *,
    save: bool,
) -> list[Interest]:
    if not auto or not saved:
        return auto
    from eia.interests.vectors import embed_client, embed_texts

    try:
        import numpy as np

        client = client or embed_client(root)
        vectors = embed_texts(root, client, [i.text for i in [*auto, *saved]], save=save)
    except (ImportError, InterestsError, llm.LLMError):
        return auto
    matrix = np.asarray(vectors, dtype=float)
    matrix = matrix / np.clip(np.linalg.norm(matrix, axis=1, keepdims=True), 1e-12, None)
    sims = matrix[: len(auto)] @ matrix[len(auto) :].T
    return [i for row, i in enumerate(auto) if float(sims[row].max()) < SAME_TOPIC]


def set_skip(root: Path, names: Sequence[str]) -> None:
    """只改 digest.skip（画像里不用来挑新闻的兴趣），digest 段的其他设置不变。"""
    from eia.interests.config import load_digest_section

    section = load_digest_section(root)
    cleaned = list(dict.fromkeys(n.strip() for n in names if n.strip()))
    if cleaned:
        section["skip"] = cleaned
    else:
        section.pop("skip", None)
    update_section(root, "digest", section)


def _interest_chapter(path: Path) -> str:
    """画像里「## 兴趣」到下一个「## 」或「# 」之间的正文。"""
    try:
        body = read_document(path).body.replace("\r\n", "\n")
    except FrontmatterError:
        return ""
    start = body.find(f"\n{INTEREST_CHAPTER}\n")
    if start < 0:
        return ""
    rest = body[start + 1 + len(INTEREST_CHAPTER) :]
    ends = [i for i in (rest.find("\n## "), rest.find("\n# ")) if i >= 0]
    return rest[: min(ends)] if ends else rest


# ---------- 保存 ----------


def save(
    root: Path, chosen: Sequence[Direction], *, source: str = "layers", allow_empty: bool = False
) -> list[Direction]:
    """写进 config.yaml 的 interests 段（整段替换，保留其他内容和注释，先备份）。"""
    kept: list[Direction] = []
    names: set[str] = set()
    for direction in chosen:
        if not direction.name.strip() or direction.name in {d.name for d in kept}:
            continue
        topics = tuple(t for t in direction.topics if t.name.strip() and t.name not in names)
        names.update(t.name for t in topics)
        kept.append(Direction(direction.name.strip(), direction.description.strip(), topics))
    if not kept and not allow_empty:
        raise InterestsError(tr("一个方向都没选，没有改动配置"))
    data = [d.as_config() for d in kept]
    update_section(root, "interests", data)
    history.record(root, data, source)
    return kept


def group(interests: Sequence[Interest]) -> list[Direction]:
    """一条条兴趣按大方向归回两层，方向按第一次出现的顺序。"""
    found: dict[str, list[Interest]] = {}
    for interest in interests:
        found.setdefault(interest.direction or OTHER, []).append(interest)
    return [Direction(name, "", tuple(topics)) for name, topics in found.items()]


# ---------- AI 补说明和搜索词 ----------


@dataclass
class SuggestPlan:
    text: str
    topics: int
    model: str
    service: str

    @property
    def chars(self) -> int:
        return len(self.text)


class _Suggested(BaseModel):
    name: str
    direction: str = ""
    description: str = ""
    search: list[str] = []
    news: bool = True


class _Suggestions(BaseModel):
    topics: list[_Suggested]


def plan_suggest(root: Path) -> SuggestPlan:
    """要发的只有画像「兴趣」一章的结论：没有对话原文、证据原话、「关于我」。"""
    from eia.profile.document import latest_profile

    path = latest_profile(root)
    chapter = _interest_chapter(path) if path else ""
    if not chapter.strip():
        raise InterestsError(
            tr("最新的画像里没有「兴趣」一章。先运行 eia profile run --yes 生成画像")
        )
    lines = [
        scrub(_FOOTNOTE.sub("", line)).rstrip()
        for line in chapter.split("\n")
        if not line.startswith("[^")
    ]
    text = "\n".join(
        [
            "可选的大方向：" + "、".join(DIRECTIONS),
            "",
            "## 画像里的兴趣",
            *[line for line in lines if line.strip()],
        ]
    )
    config = llm.get_client(root).config.text
    topics = sum(1 for line in lines if line.startswith("### "))
    return SuggestPlan(text, topics, config.model, config.api_base or config.provider)


def run_suggest(root: Path, plan: SuggestPlan, *, now: dt.datetime | None = None) -> Path:
    reply = llm.get_client(root).complete_json(plan.text, _Suggestions, system=SUGGEST_SYSTEM)
    found: list[tuple[str, Interest, bool]] = []
    for item in reply.topics:
        name = " ".join(item.name.split())
        if not name:
            continue
        direction = normalize_direction(item.direction)
        interest = Interest(
            name,
            " ".join(item.description.split()),
            search=split_terms(item.search),
            direction=direction,
        )
        found.append((direction, interest, item.news))
    current = [(d.name, t) for d in load_directions(root) for t in d.topics]
    return write_suggest(root, found, current, now=now)


def write_suggest(
    root: Path,
    found: Sequence[tuple[str, Interest, bool]],
    current: Sequence[tuple[str, Interest]],
    *,
    now: dt.datetime | None = None,
) -> Path:
    """interests/suggest.md：按大方向列，全部不勾；现在的兴趣也列上（标「现在的」）。"""
    now = (now or dt.datetime.now(dt.UTC)).replace(microsecond=0)
    lines = [
        "# 兴趣建议",
        "",
        "> 勾上想要的，再运行 `eia interests accept --from suggest`"
        "（或在试用台点「保存」）才会生效。",
        "> 只勾大方向、不选话题也行：在「大方向」一节勾。",
        "",
        "## 大方向",
        "",
        *(f"- [ ] **{name}**" for name in DIRECTIONS),
        "",
    ]
    news = [(d, i) for d, i, n in found if n]
    by_direction: dict[str, list[tuple[Interest, str]]] = {}
    for direction, interest in news:
        by_direction.setdefault(direction, []).append((interest, ""))
    for direction, interest in current:
        by_direction.setdefault(direction, []).append((interest, "（现在的）"))
    for direction, items in by_direction.items():
        lines += [f"## {direction}", ""]
        for interest, tag in items:
            lines += _item_lines(interest, tag)
        lines.append("")
    quiet = [i for _, i, n in found if not n]
    if quiet:
        lines += [NOT_NEWS_HEADING, ""]
        for interest in quiet:
            lines += _item_lines(interest, "")
        lines.append("")
    meta = {
        "schema": SCHEMA_VERSION,
        "id": new_id(EntryType.note.value, now),
        "type": EntryType.note.value,
        "title": "兴趣建议",
        "created": now,
        "status": Status.inbox.value,
        "tags": [],
        "source": "eia-interests",
    }
    path = root / SUGGEST
    path.parent.mkdir(parents=True, exist_ok=True)
    atomic_write(path, render_document(meta, "\n".join(lines)))
    return path


def _item_lines(interest: Interest, tag: str) -> list[str]:
    return [
        f"- [ ] **{interest.name}**：{interest.description}{tag}",
        f"  - 搜索：{'、'.join(interest.search)}",
        f"  - 不要：{interest.exclude}",
    ]


def read_suggest(root: Path) -> list[tuple[str, Interest, bool]]:
    """（方向, 话题, 有没有新闻），不管勾没勾；「大方向」一节不算话题。"""
    return [(d, i, n) for d, i, n, _ in _parse_suggest(root) if i.topic]


def _parse_suggest(root: Path) -> list[tuple[str, Interest, bool, bool]]:
    path = root / SUGGEST
    if not path.is_file():
        return []
    try:
        body = read_document(path).body
    except FrontmatterError:
        return []
    found: list[tuple[str, Interest, bool, bool]] = []
    heading = ""
    for line in body.replace("\r\n", "\n").split("\n"):
        if line.startswith("## "):
            heading = line[3:].strip()
            continue
        match = _ITEM.match(line)
        if match:
            name = match.group(2).strip()
            description = re.sub(r"（现在的）\s*$", "", match.group(3)).strip()
            checked = match.group(1) != " "
            if heading == "大方向":
                found.append((name, Interest(name, direction=name, topic=False), True, checked))
            else:
                quiet = heading == NOT_NEWS_HEADING[3:]
                direction = OTHER if quiet else heading or OTHER
                found.append(
                    (
                        direction,
                        Interest(name, description, direction=direction),
                        not quiet,
                        checked,
                    )
                )
            continue
        if not found:
            continue
        direction, last, news, checked = found[-1]
        search = _SEARCH.match(line)
        exclude = _EXCLUDE.match(line)
        if search:
            last = replace(last, search=split_terms(search.group(1)))
        elif exclude:
            last = replace(last, exclude=exclude.group(1).strip())
        found[-1] = (direction, last, news, checked)
    return found


def accept_suggest(root: Path) -> list[Direction]:
    """把 suggest.md 里勾上的写进 config.yaml：勾了的大方向、勾了的话题（连同它的方向）。"""
    if not (root / SUGGEST).is_file():
        raise InterestsError(tr("还没有兴趣建议，先运行 eia interests suggest --yes"))
    chosen: dict[str, list[Interest]] = {}
    for direction, interest, _, checked in _parse_suggest(root):
        if not checked:
            continue
        topics = chosen.setdefault(direction, [])
        if interest.topic:
            topics.append(interest)
    if not chosen:
        raise InterestsError(tr("建议里一项都没勾，没有改动配置"))
    return save(
        root, [Direction(name, "", tuple(t)) for name, t in chosen.items()], source="suggest"
    )
