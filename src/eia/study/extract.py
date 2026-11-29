"""第 2 步：逐处认出卡住的概念（docs/specs/study-gaps.md 第 4 节）。

几处拼成一批发。AI 给的原话去「我」那段里核对，对不上的丢掉这一处；
「让你懂的那句」去后面的 AI 回答里核对，对不上的只去掉这一句。
懂没懂不问 AI，由程序算（rank.py）。结果按对话存进 .eia/eia.db，对话没变就不重新发。
"""

from __future__ import annotations

import datetime as dt
import json
from collections.abc import Callable, Iterable
from dataclasses import asdict, dataclass, field
from pathlib import Path

from pydantic import BaseModel

from eia.chat.source import normalize
from eia.db import database
from eia.llm import Client, LLMOutputError
from eia.study.moments import ChatMoments, Moment
from eia.study.prompts import EXTRACT_SYSTEM

BATCH_CHARS = 12_000
MIN_QUOTE_CHARS = 2  # 去掉空白和符号后
CONCEPT_CHARS = 20
CLICK_CHARS = 100


class _Item(BaseModel):
    moment: str
    concept: str
    course: str = ""
    stuck: str = ""
    quote: str
    click: str = ""


class _Reply(BaseModel):
    items: list[_Item]


@dataclass(frozen=True)
class Found:
    """一处卡住的地方，核对过的。"""

    chat_id: str
    index: int  # 在对话里是第几条消息
    day: str | None  # ISO 日期
    concept: str
    course: str  # 空字符串：其他
    stuck: str
    quote: str
    click: str


@dataclass
class ExtractResult:
    found: dict[str, list[Found]] = field(default_factory=dict)  # 按对话 id
    dropped: int = 0  # 原话对不上、编号不对被丢掉的
    requests: int = 0
    skipped: list[ChatMoments] = field(default_factory=list)  # 回复格式不对、下次重试


@dataclass(frozen=True)
class _Unit:
    chat: ChatMoments
    moment: Moment


def cached(root: Path, keys: Iterable[str]) -> dict[str, list[Found]]:
    wanted = list(keys)
    found: dict[str, list[Found]] = {}
    with database(root) as conn:
        for start in range(0, len(wanted), 500):
            chunk = wanted[start : start + 500]
            marks = ",".join("?" * len(chunk))
            for row in conn.execute(
                f"SELECT key, data FROM study_moments WHERE key IN ({marks})", chunk
            ):
                found[row["key"]] = [_load(item) for item in json.loads(row["data"])]
    return found


def extract(
    root: Path,
    client: Client,
    chats: list[ChatMoments],
    courses: list[str],
    *,
    progress: Callable[[int, int], None] | None = None,
) -> ExtractResult:
    """分批发给模型；一个对话的所有片段都做完就存一次，中途出错时已完成的不丢。

    某一批的回复重试几次都不合格式：跳过这一批涉及的对话，接着做后面的。
    网络、key 这类错误照旧停下。
    """
    model = client.config.text.model
    batches = _batches(chats)
    remaining = {cm.chat.id: len(cm.moments) for cm in chats}
    result = ExtractResult()
    pending: dict[str, list[Found]] = {}
    failed: set[str] = set()
    for number, batch in enumerate(batches, start=1):
        if progress is not None:
            progress(number, len(batches))
        prompt, labels = _prompt(batch, courses)
        try:
            reply = client.complete_json(prompt, _Reply, system=EXTRACT_SYSTEM)
        except LLMOutputError:
            reply = _Reply(items=[])
            failed.update(unit.chat.chat.id for unit in batch)
        result.requests += 1
        for item in reply.items:
            unit = labels.get(item.moment.strip())
            checked = _check(item, unit, courses) if unit is not None else None
            if unit is None or checked is None:
                result.dropped += 1
                continue
            pending.setdefault(unit.chat.chat.id, []).append(checked)
        for unit in batch:
            chat_id = unit.chat.chat.id
            remaining[chat_id] -= 1
            if remaining[chat_id]:
                continue
            done = pending.pop(chat_id, [])
            if chat_id in failed:
                result.skipped.append(unit.chat)
                continue
            _save(root, unit.chat.key(model), chat_id, done)
            result.found[chat_id] = done
    return result


def _batches(chats: list[ChatMoments]) -> list[list[_Unit]]:
    batches: list[list[_Unit]] = []
    size = 0
    for cm in chats:
        for moment in cm.moments:
            if not batches or (batches[-1] and size + moment.chars > BATCH_CHARS):
                batches.append([])
                size = 0
            batches[-1].append(_Unit(cm, moment))
            size += moment.chars
    return batches


def _prompt(batch: list[_Unit], courses: list[str]) -> tuple[str, dict[str, _Unit]]:
    labels: dict[str, _Unit] = {}
    chat_labels: dict[str, str] = {}
    lines = [f"课程代码：{'、'.join(courses) or '无'}"]
    for unit in batch:
        chat = unit.chat.chat
        if chat.id not in chat_labels:
            chat_labels[chat.id] = f"C{len(chat_labels) + 1}"
            lines += ["", f"=== {chat_labels[chat.id]}：{chat.title}（{chat.platform}）"]
        label = f"M{len(labels) + 1}"
        labels[label] = unit
        moment = unit.moment
        day = moment.day.isoformat() if moment.day else "日期未知"
        lines.append(f"--- {label} · {day}")
        if moment.before:
            lines.append(f"[AI 前面说的] {moment.before}")
        lines.append(f"[我] {moment.own}")
        if moment.after:
            lines.append(f"[AI 后面说的] {moment.after}")
    return "\n".join(lines), labels


def _check(item: _Item, unit: _Unit, courses: list[str]) -> Found | None:
    concept = " ".join(item.concept.split())[:CONCEPT_CHARS]
    quote = " ".join(item.quote.split())
    key = normalize(quote)
    if len(normalize(concept)) < MIN_QUOTE_CHARS or len(key) < MIN_QUOTE_CHARS:
        return None
    if key not in normalize(unit.moment.own):
        return None
    click = " ".join(item.click.split())[:CLICK_CHARS]
    if click and normalize(click) not in normalize(unit.moment.after):
        click = ""
    course = unit.chat.course or (item.course.strip() if item.course.strip() in courses else "")
    return Found(
        chat_id=unit.chat.chat.id,
        index=unit.moment.index,
        day=unit.moment.day.isoformat() if unit.moment.day else None,
        concept=concept,
        course=course,
        stuck=item.stuck.strip(),
        quote=quote,
        click=click,
    )


def _save(root: Path, key: str, chat_id: str, found: list[Found]) -> None:
    saved = dt.datetime.now(dt.UTC).replace(microsecond=0).isoformat().replace("+00:00", "Z")
    data = json.dumps([asdict(f) for f in found], ensure_ascii=False)
    with database(root) as conn:
        conn.execute(
            "INSERT OR REPLACE INTO study_moments (key, chat_id, saved, data) VALUES (?, ?, ?, ?)",
            (key, chat_id, saved, data),
        )


def _load(item: dict[str, object]) -> Found:
    day = item.get("day")
    index = item.get("index")
    return Found(
        chat_id=str(item["chat_id"]),
        index=index if isinstance(index, int) else 0,
        day=str(day) if day else None,
        concept=str(item.get("concept") or ""),
        course=str(item.get("course") or ""),
        stuck=str(item.get("stuck") or ""),
        quote=str(item.get("quote") or ""),
        click=str(item.get("click") or ""),
    )
