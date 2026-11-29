"""第 3 步：合并同一个概念的不同叫法（docs/specs/study-gaps.md 第 2 节）。

每门课一次请求，只发概念名。程序核对：AI 漏掉的名字自己成一组；
AI 写的、下面没有的名字丢掉；一个名字放进了几组，只算第一组。
"""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass, field

from pydantic import BaseModel

from eia.chat.source import normalize
from eia.llm import Client, LLMOutputError
from eia.study.prompts import MERGE_SYSTEM

NAME_CHARS = 20


class _Group(BaseModel):
    name: str = ""
    members: list[str]


class _Reply(BaseModel):
    groups: list[_Group]


@dataclass
class MergeResult:
    # （课程, 原名）→ 合并后的名字
    canonical: dict[tuple[str, str], str] = field(default_factory=dict)
    invented: int = 0  # AI 写的、不在名单里的名字
    requests: int = 0


def merge(client: Client, names: Iterable[tuple[str, str]]) -> MergeResult:
    """names：（课程, 概念名）。叫法只差空格、大小写的先在本机合并；剩下一个名字的课不发。"""
    by_course: dict[str, dict[str, str]] = {}  # 课程 → 归一后的名字 → 第一次见到的写法
    result = MergeResult()
    for course, name in names:
        first = by_course.setdefault(course, {}).setdefault(_key(name), name)
        result.canonical[(course, name)] = first
    for course, spelled in sorted(by_course.items()):
        if len(spelled) < 2:
            continue
        listed = sorted(spelled.values())
        prompt = f"课程：{course or '其他'}\n\n" + "\n".join(listed)
        result.requests += 1
        try:
            reply = client.complete_json(prompt, _Reply, system=MERGE_SYSTEM)
        except LLMOutputError:
            continue  # 合并失败不要紧：每个名字自己成一组
        mapping: dict[str, str] = {}
        for group in reply.groups:
            members = [spelled[_key(m)] for m in group.members if _key(m) in spelled]
            result.invented += sum(1 for m in group.members if _key(m) not in spelled)
            members = [m for m in members if m not in mapping]
            if not members:
                continue
            name = " ".join(group.name.split())[:NAME_CHARS]
            if len(normalize(name)) < 2:
                name = members[0]
            for member in members:
                mapping[member] = name
        for key, value in list(result.canonical.items()):
            if key[0] == course:
                result.canonical[key] = mapping.get(value, value)
    return result


def _key(name: str) -> str:
    return normalize(name).lower()
