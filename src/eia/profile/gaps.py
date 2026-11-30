"""画像里还不清楚的地方：不写进画像，存进 .eia/eia.db，聊聊和访谈出题时参考着慢慢补。

见 docs/specs/profile.delta-persona-groups.md 第 3、4 节。
写法是「哪里还不清楚」的说明，不是问句；你不想聊的、跳过的、说还没想好的，一条都不存，
也不提你没答这件事。
"""

from __future__ import annotations

import datetime as dt
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path

from eia.db import database
from eia.profile import interview

MAX_SENT = 5  # 一次带给聊聊或访谈的条数
# 提到你没答、不想聊的说法：这类一条都不存（不提你不想聊这件事）
_DECLINED = ("不想回答", "不想聊", "没回答", "没有回答", "不愿意", "跳过", "没答", "回避")
_QUESTION_ENDS = ("？", "?", "吗", "呢")


@dataclass(frozen=True)
class Gap:
    id: int
    aspect: str
    text: str
    profile: str
    created: str
    asked: str | None = None


def keep(
    raw: Sequence[tuple[str, str]],
    settings: interview.Settings,
    rounds: Sequence[interview.Round],
) -> list[tuple[str, str]]:
    """过滤 AI 给的（方面, 说明）：不认识的方面、问句、提到没答的、不想聊的、跳过和还没想好的题。"""
    avoided = settings.avoided_aspects
    words = [w for w in settings.avoided_words if w]
    declined = [
        interview.norm(q.question)
        for r in rounds
        for q in r.questions
        if not q.answer or q.undecided
    ]
    kept: list[tuple[str, str]] = []
    for aspect, text in raw:
        aspect, text = aspect.strip(), " ".join(text.split())
        plain = interview.norm(text)
        if (
            aspect not in interview.ASPECT_NAMES
            or aspect in avoided
            or not plain
            or text.rstrip("。.").endswith(_QUESTION_ENDS)
            or any(word in text for word in _DECLINED)
            or any(word in text for word in words)
            or any(interview.similar(plain, old) for old in declined)
            or any(interview.similar(plain, interview.norm(t)) for _, t in kept)
        ):
            continue
        kept.append((aspect, text))
    return kept


def save(root: Path, found: Sequence[tuple[str, str]], *, profile: str, now: dt.datetime) -> int:
    """存新的；和已经存着的很像就不再存。返回新存了几条。"""
    added = 0
    with database(root) as conn:
        old = [interview.norm(row[0]) for row in conn.execute("SELECT text FROM profile_gaps")]
        for aspect, text in found:
            plain = interview.norm(text)
            if any(interview.similar(plain, o) for o in old):
                continue
            conn.execute(
                "INSERT INTO profile_gaps (aspect, text, profile, created) VALUES (?, ?, ?, ?)",
                (aspect, text, profile, now.replace(microsecond=0).isoformat()),
            )
            old.append(plain)
            added += 1
    return added


def all_gaps(root: Path) -> list[Gap]:
    with database(root, readonly=True) as conn:
        rows = conn.execute(
            "SELECT id, aspect, text, profile, created, asked FROM profile_gaps ORDER BY id"
        ).fetchall()
    return [Gap(*row) for row in rows]


def pending(root: Path, settings: interview.Settings, limit: int = MAX_SENT) -> list[Gap]:
    """还没问过、现在也不在「不想聊」里的。"""
    avoided = settings.avoided_aspects
    words = [w for w in settings.avoided_words if w]
    return [
        g
        for g in all_gaps(root)
        if g.asked is None and g.aspect not in avoided and not any(w in g.text for w in words)
    ][:limit]


def mark_asked(root: Path, ids: Sequence[int], *, now: dt.datetime) -> None:
    if not ids:
        return
    with database(root) as conn:
        conn.executemany(
            "UPDATE profile_gaps SET asked = ? WHERE id = ?",
            [(now.replace(microsecond=0).isoformat(), i) for i in ids],
        )


def prompt_lines(found: Sequence[Gap]) -> list[str]:
    """加在聊聊和访谈发出的内容末尾：参考着出题，不照抄。"""
    if not found:
        return []
    return [
        "",
        "## 画像里还不清楚的地方（参考着出题，用你自己的问法；不要照抄，不要提TA以前没答过什么）",
        *(f"- {interview.ASPECT_NAMES[g.aspect]}：{g.text}" for g in found),
    ]
