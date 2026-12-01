"""`eia study gaps`：把四步串起来（docs/specs/study-gaps.md 第 2、7 节）。

不加 --yes 只做第 1 步：告诉你要发多少，什么都不发。
"""

from __future__ import annotations

import datetime as dt
from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path

from eia import llm
from eia.i18n import tr
from eia.profile.document import ChatLink
from eia.schema.vault import load_config
from eia.study import extract as extract_mod
from eia.study.document import latest_list, read_marks, write_list
from eia.study.extract import Found
from eia.study.merge import merge
from eia.study.moments import ChatMoments, collect, known_courses
from eia.study.rank import build, order


class StudyError(Exception):
    """范围内没有卡住的地方，或者参数不对。"""


@dataclass
class Plan:
    since: dt.date | None
    until: dt.date | None
    chats: list[ChatMoments]
    cached: dict[str, list[Found]]  # 对话的 key → 已认出的
    courses: list[str]
    model: str
    service: str
    skipped_files: int = 0

    @property
    def moments(self) -> int:
        return sum(len(c.moments) for c in self.chats)

    @property
    def to_send(self) -> list[ChatMoments]:
        return [c for c in self.chats if c.key(self.model) not in self.cached]

    @property
    def send_chars(self) -> int:
        return sum(c.chars for c in self.to_send)


@dataclass
class Result:
    path: Path
    concepts: int
    repeated: int
    dropped: int
    requests: int
    skipped: list[str] = field(default_factory=list)  # 这次没认成的对话标题，下次重试


def plan_gaps(root: Path, *, since: dt.date | None = None, until: dt.date | None = None) -> Plan:
    if since is not None and until is not None and since > until:
        raise StudyError(tr("开始日期 {since} 晚于结束日期 {until}", since=since, until=until))
    tz = load_config(root).timezone
    chats, skipped = collect(root, tz, since, until)
    if not chats:
        raise StudyError(tr("没有找到「没看懂」「什么意思」「为什么」这类话，换个时间范围试试"))
    text = llm.get_client(root).config.text
    cached = extract_mod.cached(root, (c.key(text.model) for c in chats))
    return Plan(
        since,
        until,
        chats,
        cached,
        known_courses(chats),
        text.model,
        text.api_base or text.provider,
        skipped,
    )


def run_gaps(
    root: Path,
    plan: Plan,
    *,
    now: dt.datetime | None = None,
    progress: Callable[[int, int], None] | None = None,
) -> Result:
    """第 2–4 步。出错时不写文件；第 2 步已完成的对话留在缓存里。"""
    tz = load_config(root).timezone
    client = llm.get_client(root)
    extracted = extract_mod.extract(root, client, plan.to_send, plan.courses, progress=progress)
    found: list[Found] = []
    for cm in plan.chats:
        key = cm.key(plan.model)
        done = plan.cached.get(key)
        found.extend(done if done is not None else extracted.found.get(cm.chat.id, []))
    merged = merge(client, sorted({(f.course, f.concept) for f in found}))
    marks = read_marks(latest_list(root), tz)
    concepts = build(found, merged.canonical, marks)
    groups = order(concepts)
    days = sorted(f.day for f in found if f.day)
    start = plan.since.isoformat() if plan.since else (days[0] if days else "")
    end = plan.until.isoformat() if plan.until else (days[-1] if days else "")
    links = {c.chat.id: ChatLink(c.chat.title, c.chat.path.stem) for c in plan.chats}
    path = write_list(
        root,
        groups,
        links=links,
        chats=len({f.chat_id for f in found}),
        moments=len(found),
        span=f"{start} ~ {end}" if start else "日期未知",
        skipped=len(extracted.skipped),
        now=now or dt.datetime.now(dt.UTC),
        tz=tz,
    )
    return Result(
        path=path,
        concepts=len(concepts),
        repeated=sum(1 for c in concepts if c.status == "repeated"),
        dropped=extracted.dropped,
        requests=extracted.requests + merged.requests,
        skipped=[c.chat.title for c in extracted.skipped],
    )
