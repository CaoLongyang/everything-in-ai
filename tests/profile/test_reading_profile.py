"""F23-03、F23-05、F23-06 跟画像一起跑的部分：看新闻的记录写进画像（profile.delta-reading.md）。"""

from __future__ import annotations

import datetime as dt
from pathlib import Path
from typing import Any

import pytest

from eia.headlines import rank, reading
from eia.profile import gaps as gaps_mod
from eia.profile.prompts import PART_MEMORY_A, PART_PERSONA

from . import conftest
from .conftest import NOW, FakeModel
from .test_profile import _run, sub

SECRET_TITLE = "这条新闻的标题不应该被发送"


def _likes(root: Path, year: int, month: int, count: int, direction: str = "科学") -> None:
    for n in range(count):
        when = dt.datetime(year, month, 2 + n, 3, tzinfo=dt.UTC)
        key = f"{direction}{year}{month}{n}"
        rank.record(
            root, key, direction, "like", now=when, title=SECRET_TITLE, url="https://x.example"
        )


def _with_reading(reply: Any, key: str, text: str) -> Any:
    def wrapped(ids: list[str], n: int) -> dict[str, Any]:
        data: dict[str, Any] = reply(ids, n)
        for section in data["subsections"]:
            if section["key"] == key:
                for point in section["points"]:
                    if point["text"] == text:
                        point["reading"] = True
        return data

    return wrapped


@pytest.fixture
def reader(vault: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    for month in (8, 9, 10):
        _likes(vault, 2026, month, 10)
    _likes(vault, 2026, 11, 12)  # 最近 4 周
    replies = conftest.PART_REPLIES
    monkeypatch.setitem(
        replies, PART_PERSONA, _with_reading(replies[PART_PERSONA], "values", "你看重信仰")
    )
    first = replies[PART_MEMORY_A](["O1"], 0)["subsections"][0]
    monkeypatch.setitem(
        replies,
        PART_MEMORY_A,
        _with_reading(replies[PART_MEMORY_A], first["key"], first["points"][0]["text"]),
    )
    return vault


# ---------- F23-03 兴趣一章最后的「最近在看的」 ----------


def test_F23_03_recent_section_in_profile(reader: Path) -> None:
    result = _run(reader)
    text = result.path.read_text(encoding="utf-8")
    interests = text.split("## 兴趣", 1)[1].split("\n## ", 1)[0]
    assert reading.RECENT_HEADING in interests and "| 科学 | 12 |" in interests


def test_F23_03_no_records_no_section(vault: Path) -> None:
    text = _run(vault).path.read_text(encoding="utf-8")
    assert reading.RECENT_HEADING not in text  # 没用过新闻的人不写这一节


# ---------- F23-05 长期阅读记录只加强人格 ----------


def test_F23_05_long_term_only_strengthens_persona(reader: Path, model: FakeModel) -> None:
    result = _run(reader)
    line = "长期阅读记录：连续 3 个月常看科学类"
    persona = [p for s, p in model.calls if s == PART_PERSONA]
    assert persona and all(line in p for p in persona)
    others = [p for s, p in model.calls if s != PART_PERSONA]
    assert not any(line in p for p in others)  # 只发给人格那次
    assert not any(SECRET_TITLE in p for _, p in model.calls)  # 不发新闻标题

    [values] = sub(result, "values").points
    assert values.reading and values.chats >= 2
    memory = [
        p
        for c in result.profile.chapters
        if c.part != "persona"
        for s in c.subsections
        for p in s.points
    ]
    assert not any(p.reading for p in memory)  # 记忆里的标记程序去掉
    text = result.path.read_text(encoding="utf-8")
    assert text.count("＋长期阅读记录") == 1


def test_F23_05_no_long_term_no_mark(
    vault: Path, model: FakeModel, monkeypatch: pytest.MonkeyPatch
) -> None:
    replies = conftest.PART_REPLIES
    monkeypatch.setitem(
        replies, PART_PERSONA, _with_reading(replies[PART_PERSONA], "values", "你看重信仰")
    )
    result = _run(vault)  # 没有长期记录：AI 标了也不算
    assert not sub(result, "values").points[0].reading
    assert not any("长期阅读记录" in p for _, p in model.calls)


# ---------- F23-06 对不上的写进 profile_gaps ----------


def test_F23_06_gaps_from_reading(reader: Path) -> None:
    _run(reader)
    found = [
        (g.text, g.profile) for g in gaps_mod.all_gaps(reader) if g.profile == reading.GAP_SOURCE
    ]
    assert found == [
        ("最近常看科学类新闻，但画像的兴趣里没有这一类", reading.GAP_SOURCE),
        ("长期在看科学类新闻，但聊天里找不到相关的话", reading.GAP_SOURCE),
    ]
    _run(reader, NOW + dt.timedelta(hours=1))
    again = [g for g in gaps_mod.all_gaps(reader) if g.profile == reading.GAP_SOURCE]
    assert len(again) == 2  # 不重复写
