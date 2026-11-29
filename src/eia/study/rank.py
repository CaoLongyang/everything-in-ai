"""第 4 步前半：按概念计数、判断「反复卡住 / 懂了」、排序（docs/specs/study-gaps.md 第 4、5 节）。

全由程序算，不用 AI 的结论：
- 隔了 3 天以上、在别的对话里又卡在同一个概念上 → 反复卡住
- 其他 → 懂了（没再继续问就算懂了）；同一个对话里卡了几处就是「卡了几轮」
你在上一版勾的方框（Mark）优先。
"""

from __future__ import annotations

import datetime as dt
from collections.abc import Iterable
from dataclasses import dataclass, field
from typing import Literal

from eia.chat.source import normalize
from eia.study.extract import Found

REPEAT_DAYS = 3
Status = Literal["repeated", "understood"]
MarkKind = Literal["known", "notyet"]

SAID_KNOWN_AGAIN = "你上次说会了"
SAID_NOT_YET = "你说其实没懂"


@dataclass(frozen=True)
class Mark:
    """你在上一版里的表态。known：说已经会了（since 是那天）；notyet：说其实没懂。"""

    kind: MarkKind
    since: dt.date | None = None


@dataclass
class Concept:
    course: str
    name: str
    hits: list[Found] = field(default_factory=list)
    status: Status = "understood"
    note: str = ""

    @property
    def chats(self) -> int:
        return len({h.chat_id for h in self.hits})

    @property
    def rounds(self) -> int:
        """同一个对话里最多卡了几处。"""
        counts: dict[str, int] = {}
        for hit in self.hits:
            counts[hit.chat_id] = counts.get(hit.chat_id, 0) + 1
        return max(counts.values(), default=0)

    @property
    def last(self) -> str:
        return max((h.day for h in self.hits if h.day), default="")

    def recent(self) -> list[Found]:
        """最近的在前；没有日期的放最后。"""
        return sorted(self.hits, key=lambda h: (h.day or "", h.index), reverse=True)


def mark_key(name: str) -> str:
    return normalize(name.replace("*", "")).lower()


def build(
    found: Iterable[Found], canonical: dict[tuple[str, str], str], marks: dict[str, Mark]
) -> list[Concept]:
    concepts: dict[tuple[str, str], Concept] = {}
    for hit in found:
        name = canonical.get((hit.course, hit.concept), hit.concept)
        concept = concepts.setdefault((hit.course, mark_key(name)), Concept(hit.course, name))
        concept.hits.append(hit)
    for concept in concepts.values():
        concept.status = "repeated" if _repeated(concept.hits) else "understood"
        mark = marks.get(mark_key(concept.name))
        if mark is not None:
            _apply(concept, mark)
    return list(concepts.values())


def _repeated(hits: list[Found]) -> bool:
    first: dict[str, dt.date] = {}  # 每个对话第一次卡住的那天
    for hit in hits:
        if hit.day is None:
            continue
        day = dt.date.fromisoformat(hit.day)
        if hit.chat_id not in first or day < first[hit.chat_id]:
            first[hit.chat_id] = day
    days = sorted(first.values())
    return len(days) >= 2 and (days[-1] - days[0]).days >= REPEAT_DAYS


def _apply(concept: Concept, mark: Mark) -> None:
    if mark.kind == "notyet":
        concept.status, concept.note = "repeated", SAID_NOT_YET
        return
    since = mark.since
    again = since is not None and any(
        h.day is not None and dt.date.fromisoformat(h.day) > since for h in concept.hits
    )
    if again:
        concept.status, concept.note = "repeated", SAID_KNOWN_AGAIN
    else:
        concept.status = "understood"
        concept.note = f"你 {since.isoformat()} 说会了" if since else "你说会了"


def order(concepts: list[Concept]) -> list[tuple[str, list[Concept], list[Concept]]]:
    """按课程分组：（课程, 反复卡住, 懂了）。课程按「反复卡住」的个数排，「其他」最后。"""
    courses: dict[str, tuple[list[Concept], list[Concept]]] = {}
    for concept in concepts:
        repeated, understood = courses.setdefault(concept.course, ([], []))
        (repeated if concept.status == "repeated" else understood).append(concept)
    out: list[tuple[str, list[Concept], list[Concept]]] = []
    for course, (repeated, understood) in courses.items():
        repeated.sort(key=lambda c: (len(c.hits), c.last), reverse=True)
        understood.sort(key=lambda c: (c.rounds, c.last), reverse=True)
        out.append((course, repeated, understood))
    out.sort(key=lambda g: (g[0] == "", -len(g[1]), -len(g[1]) - len(g[2]), g[0]))
    return out
