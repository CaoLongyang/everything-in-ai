"""第 1 步：本机找出卡住的时刻（docs/specs/study-gaps.md 第 3 节）。不联网，不改文件。

只看「我写的」段：贴回的 AI 回答、代码、报错里的「为什么」不算。
每处带上前一条 AI 回答的末尾和后一条 AI 回答的开头。
"""

from __future__ import annotations

import datetime as dt
import hashlib
import re
from dataclasses import dataclass
from pathlib import Path

from eia.chat.reader import ReadChat, ReadMessage, Skipped, iter_chats
from eia.chat.source import label_chat, text_of
from eia.study.prompts import PROMPT_VERSION

OWN_CHARS = 500
BEFORE_CHARS = 500  # 前面 AI 回答的末尾
AFTER_CHARS = 500  # 后面 AI 回答的开头

STUCK = re.compile(
    r"没看懂|看不懂|没懂|不懂|不理解|不明白|没明白|没听懂|什么意思|啥意思|为什么|为啥|怎么算|还是不"
    r"|don'?t (?:understand|get)|what does .{1,40} mean|\bwhy\b|confused",
    re.IGNORECASE,
)
COURSE = re.compile(r"(?<![A-Za-z0-9])([A-Z]{3,4}\s?\d{4})(?![0-9])")  # 中文紧挨着也认


@dataclass(frozen=True)
class Moment:
    index: int  # 在 chat.messages 里的位置
    day: dt.date | None
    own: str
    before: str
    after: str

    @property
    def chars(self) -> int:
        return len(self.own) + len(self.before) + len(self.after)


@dataclass(frozen=True)
class ChatMoments:
    chat: ReadChat
    moments: tuple[Moment, ...]

    @property
    def chars(self) -> int:
        return sum(m.chars for m in self.moments)

    @property
    def course(self) -> str | None:
        """标题里写了课程代码就用它。"""
        return course_code(self.chat.title)

    def key(self, model: str) -> str:
        """缓存用：片段、提示词版本、模型任何一个变了，就要重新认。"""
        digest = hashlib.sha256()
        for part in (PROMPT_VERSION, model, self.chat.id, self.chat.title):
            digest.update(part.encode("utf-8") + b"\0")
        for m in self.moments:
            day = m.day.isoformat() if m.day else ""
            for part in (str(m.index), day, m.own, m.before, m.after):
                digest.update(part.encode("utf-8") + b"\0")
        return digest.hexdigest()


def course_code(text: str) -> str | None:
    match = COURSE.search(text)
    return match[1].replace(" ", "") if match else None


def collect(
    root: Path, tz: dt.tzinfo | None, since: dt.date | None, until: dt.date | None
) -> tuple[list[ChatMoments], int]:
    """范围内每个有卡住时刻的对话一份。返回（对话，读不了的对话文件数）。"""
    found: list[ChatMoments] = []
    skipped = 0
    for chat in iter_chats(root, tz):
        if isinstance(chat, Skipped):
            skipped += 1
            continue
        moments = find_moments(chat, tz, since, until)
        if moments:
            found.append(ChatMoments(chat, moments))
    return found, skipped


def find_moments(
    chat: ReadChat, tz: dt.tzinfo | None, since: dt.date | None, until: dt.date | None
) -> tuple[Moment, ...]:
    moments: list[Moment] = []
    messages = chat.messages
    for index, (message, parts) in enumerate(zip(messages, label_chat(chat), strict=True)):
        if parts is None or message.role != "user":
            continue
        day = message.time.astimezone(tz).date() if message.time is not None else None
        if (since is not None or until is not None) and day is None:
            continue
        if day is not None and (
            (since is not None and day < since) or (until is not None and day > until)
        ):
            continue
        own = text_of(parts, sources=("own",))
        if not STUCK.search(own):
            continue
        before = _neighbour(messages, index, -1)
        after = _neighbour(messages, index, 1)
        moments.append(
            Moment(index, day, own[:OWN_CHARS], before[-BEFORE_CHARS:], after[:AFTER_CHARS])
        )
    return tuple(moments)


def _neighbour(messages: tuple[ReadMessage, ...], index: int, step: int) -> str:
    """紧挨着的 AI 回答；中间隔着别的「我」的消息就不算。"""
    at = index + step
    if 0 <= at < len(messages) and messages[at].role == "assistant":
        return messages[at].text.strip()
    return ""


def known_courses(chats: list[ChatMoments]) -> list[str]:
    """对话标题里出现过的课程代码，给 AI 选课用。"""
    return sorted({c for c in (cm.course for cm in chats) if c})
