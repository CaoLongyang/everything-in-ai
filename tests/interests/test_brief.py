"""F24-01 至 F24-08：每天几条、每条三句话、同一件事跟着走。

规格见 docs/specs/headline-radar.delta-brief.md。新闻和画像都是虚构的。
"""

from __future__ import annotations

import datetime as dt
import json
import re
from collections.abc import Callable
from pathlib import Path
from typing import Any

import pytest
from click.testing import CliRunner

from eia.cli import main
from eia.headlines import brief, rank
from eia.headlines.feeds import Item
from eia.headlines.writer import write_groups
from eia.llm._base import Reply
from eia.llm.errors import LLMCallError
from eia.schedule import runs
from eia.schema.io import read_document, update_frontmatter
from eia.schema.vault import CONFIG_NAME

from .conftest import NOW, item, set_interests
from .test_rank import DirectionModel

PROFILE = """---
schema: 1
id: profile-20261120-abcdef
type: profile
title: 2026-11-20 画像
created: 2026-11-20T01:00:00Z
status: inbox
---

## 兴趣

### 汽车生活

- [ ] 你在考驾照，想买第一辆汽车[^1]

### Java 编程

- [ ] 你在学 java 代码[^2]

## 证据
"""

SECRET_CHAT = "考驾照要多久"  # 对话里的原话（tests/interests/conftest.py），不该发出去


class BriefModel(DirectionModel):
    """complete 按提示词里的 [id] 逐条回三句话；fail=True 时报错。"""

    def __init__(self, fail: bool = False) -> None:
        super().__init__()
        self.fail = fail
        self.round = 0

    def complete(self, prompt: str, system: str | None, json_schema: Any) -> Reply:
        self.prompts.append(prompt)
        if self.fail:
            raise LLMCallError("连不上")
        self.round += 1
        items = [
            {
                "id": key,
                "what": f"第{self.round}次写的事实",
                "why": "影响很多人。",
                "you": "这和你考驾照有关。",
                "new": "多了细则。",
            }
            for key in re.findall(r"^\[id\] (\S+)$", prompt, re.MULTILINE)
        ]
        return Reply(json.dumps({"items": items}, ensure_ascii=False))


def _at(n: int, title: str, publisher: str, when: dt.datetime) -> Item:
    return Item(
        url=f"https://news.example/{n}",
        title=title,
        summary=f"{title}的摘要",
        publisher=publisher,
        published=when,
        feed_url="https://news.example/rss",
    )


@pytest.fixture
def fake() -> BriefModel:
    return BriefModel()


@pytest.fixture
def news(vault: Path, use_model: Callable[[Any], None], fake: BriefModel) -> Path:
    use_model(fake)
    set_interests(
        vault,
        [{"name": "汽车", "topics": [{"name": "汽车生活", "description": "驾照 汽车"}]}],
    )
    groups = [
        [item(1, "汽车驾照新规", publisher="甲"), item(2, "汽车驾照新规出台", publisher="乙")],
        [item(3, "新车上市 汽车", publisher="甲"), item(4, "汽车 新车", publisher="乙")],
        [item(5, "教会 上帝 信仰", publisher="甲"), item(6, "信仰 神学", publisher="乙")],
        [item(7, "怪事 选举", publisher="甲"), item(8, "怪事 选举", publisher="乙")],
        [item(9, "怪事 战争", publisher="甲"), item(10, "怪事 战争", publisher="乙")],
        [item(11, "汽车 car 改装", publisher="甲"), item(12, "汽车 car 改装", publisher="乙")],
    ]
    write_groups(vault, groups, now=NOW, tz=dt.UTC, dry_run=False)
    (vault / "profile").mkdir(exist_ok=True)
    (vault / "profile" / "2026-11-20 画像.md").write_text(PROFILE, encoding="utf-8")
    return vault


def _ids(headlines: list[rank.Ranked]) -> list[str]:
    return [h.id for h in headlines]


def _file(root: Path, title: str) -> Path:
    found = [h for h in rank.load_headlines(root) if h.title == title]
    assert found, title
    return root / "inbox" / "headlines" / found[0].file


def _headlines_config(root: Path, **extra: Any) -> None:
    section = {"feeds": [{"publisher": "甲", "url": "https://news.example/rss"}], **extra}
    with (root / CONFIG_NAME).open("a", encoding="utf-8") as handle:
        handle.write("\nheadlines: " + json.dumps(section, ensure_ascii=False) + "\n")


# ---------- F24-01 每天挑 5 条 ----------


def test_F24_01_pick_five(news: Path) -> None:
    ranking = rank.rank(news, now=NOW)
    daily = ranking.daily
    assert len(daily) == 5
    per: dict[str, int] = {}
    for h in daily:
        per[h.direction] = per.get(h.direction, 0) + 1
    assert max(per.values()) <= 2 and per.get("汽车") == 2  # 汽车有 3 条，只挑 2 条
    assert ranking.explore is not None
    assert daily[0].id == ranking.explore.id and daily[0].daily == brief.EXPLORE
    assert all(h.daily == brief.PICK for h in daily[1:])
    scores = [h.score for h in daily[1:]]
    assert scores == sorted(scores, reverse=True)
    assert sum(len(g.items) for g in ranking.groups) == 5  # 组里照旧都在（试用台去掉挑中的）


def test_F24_01_hidden_and_zero(news: Path) -> None:
    rank.record(news, "", "汽车", "hide", now=NOW)
    assert all(h.direction != "汽车" for h in rank.rank(news, now=NOW).daily)


def test_F24_01_daily_zero(news: Path) -> None:
    _headlines_config(news, daily=0)
    assert rank.rank(news, now=NOW).daily == []


# ---------- F24-02 当天固定，挑过的除非有新进展不再挑 ----------


def test_F24_02_fixed_for_the_day(news: Path) -> None:
    first = _ids(rank.rank(news, now=NOW).daily)
    for _ in range(3):
        rank.record(news, first[-1], "汽车", "dislike", now=NOW)
    later = rank.rank(news, now=NOW + dt.timedelta(hours=3))
    assert _ids(later.daily) == first  # 推荐分变了，今天的照旧

    tomorrow = NOW + dt.timedelta(days=1)
    again = rank.rank(news, now=tomorrow).daily
    assert not set(_ids(again)) & set(first)  # 挑过的不再挑


def test_F24_02_progress_comes_back(news: Path) -> None:
    first = rank.rank(news, now=NOW).daily
    rank.rank(news, now=NOW + dt.timedelta(days=1))
    target = next(h for h in first if h.title == "汽车驾照新规")
    late = NOW + dt.timedelta(days=1, hours=12)
    one = [item(1, "汽车驾照新规", publisher="甲"), _at(31, "驾照新规细则", "丙", late)]
    write_groups(news, [one], now=late, tz=dt.UTC, dry_run=False)
    day3 = rank.rank(news, now=NOW + dt.timedelta(days=2)).daily
    assert target.id not in _ids(day3)  # 只多一家，不算新进展

    two = [*one, _at(32, "驾照新规细则公布", "丁", late)]
    write_groups(news, [two], now=late, tz=dt.UTC, dry_run=False)
    day4 = rank.rank(news, now=NOW + dt.timedelta(days=3)).daily
    back = [h for h in day4 if h.id == target.id]
    assert back and back[0].daily == brief.PROGRESS


# ---------- F24-03 三句话写进标记之间 ----------


def test_F24_03_written_between_marks(news: Path, fake: BriefModel) -> None:
    path = _file(news, "汽车驾照新规")
    raw = path.read_text(encoding="utf-8")
    raw = update_frontmatter(raw, {"my_field": "留着"}) + "\n我自己的笔记\n"
    path.write_text(raw, encoding="utf-8")

    plan = brief.plan(news, now=NOW)
    assert len(plan.targets) == 5
    result = brief.run(news, plan, now=NOW)
    assert len(result.written) == 5 and len(fake.prompts) == 1  # 一次请求写完

    text = path.read_text(encoding="utf-8")
    assert brief.BRIEF_START in text and brief.BRIEF_END in text
    assert text.index(brief.BRIEF_END) < text.index("<!-- eia:headline:start")
    assert "**发生了什么**：第1次写的事实" in text and "我自己的笔记" in text
    meta = read_document(path).meta
    assert meta["my_field"] == "留着" and meta["briefed"] == NOW
    shown = next(h for h in rank.rank(news, now=NOW).daily if h.title == "汽车驾照新规")
    assert shown.brief["what"] == "第1次写的事实" and not shown.brief.get("new")

    assert brief.plan(news, now=NOW + dt.timedelta(hours=1)).targets == []  # 写过、没新进展


def test_F24_03_broken_marks_skipped(news: Path) -> None:
    path = _file(news, "汽车驾照新规")
    path.write_text(path.read_text(encoding="utf-8") + "\n" + brief.BRIEF_START + "\n", "utf-8")
    before = path.read_text(encoding="utf-8")
    result = brief.run(news, brief.plan(news, now=NOW), now=NOW)
    assert any(rel.endswith(path.name) for rel, _ in result.skipped)
    assert path.read_text(encoding="utf-8") == before


# ---------- F24-04 发给 AI 的东西 ----------


def test_F24_04_only_titles_summaries_and_close_points(news: Path, fake: BriefModel) -> None:
    from eia.headlines.store import save_items

    save_items(news, [_at(1, "汽车驾照新规", "甲", NOW)])  # 暂存里有这篇的摘要
    plan = brief.plan(news, now=NOW)
    text = plan.text
    assert "汽车驾照新规" in text and "汽车驾照新规的摘要" in text
    assert "你在考驾照，想买第一辆汽车" in text  # 和汽车那几条最像的要点
    assert "你在学 java 代码" not in text  # 不像的要点不发
    assert SECRET_CHAT not in text and "证据" not in text  # 不发聊天原文
    for target in plan.targets:
        assert len(target.points) <= brief.POINTS
        assert all(len(p) <= brief.POINT_CHARS for p in target.points)

    brief.run(news, plan, now=NOW)
    odd = rank.load_headlines(news)
    by_title = {h.title: h for h in odd}
    picked = {h.title for h in rank.rank(news, now=NOW).daily}
    assert "怪事 选举" in picked or "怪事 战争" in picked
    for title in ("怪事 选举", "怪事 战争"):
        if title in picked:
            assert by_title[title].brief["you"] == brief.NO_RELATION  # 没发要点，不硬凑
    assert by_title["汽车驾照新规"].brief["you"] == "这和你考驾照有关。"


# ---------- F24-05 要同意才发 ----------


def test_F24_05_cli_needs_yes(news: Path, fake: BriefModel) -> None:
    runner = CliRunner()
    out = runner.invoke(main, ["headlines", "brief", "--vault", str(news)])
    assert out.exit_code == 0, out.output
    assert "--yes" in out.output and fake.prompts == []
    out = runner.invoke(main, ["headlines", "brief", "--vault", str(news), "--yes"])
    assert out.exit_code == 0, out.output
    assert "写好" in out.output and len(fake.prompts) == 1


def test_F24_05_schedule_only_when_on(
    news: Path, fake: BriefModel, use_model: Callable[[Any], None]
) -> None:
    assert runs._brief(news, now=NOW) == ""  # 没有 headlines 配置
    _headlines_config(news, brief=False)
    assert runs._brief(news, now=NOW) == "" and fake.prompts == []


def test_F24_05_schedule_writes_and_survives_errors(
    news: Path, use_model: Callable[[Any], None]
) -> None:
    _headlines_config(news, brief=True)
    use_model(BriefModel(fail=True))
    assert runs._brief(news, now=NOW).startswith("；三句话没写：")  # 不抛出，不算失败
    use_model(BriefModel())
    assert runs._brief(news, now=NOW) == "；三句话写了 5 条"


# ---------- F24-06 同一件事跟着走 ----------

FOLLOW_WORDS = (("驾照",), ("新车",), ("信仰",), ("选举",), ("战争",), ("改装",), ("地震",))


def follow_embed(texts: list[str]) -> list[list[float]]:
    return [[float(t.count(w[0])) for w in FOLLOW_WORDS] + [0.05] for t in texts]


def _count_files(root: Path) -> int:
    return len(rank.load_headlines(root))


def test_F24_06_follow_similar_within_7_days(news: Path) -> None:
    before = _count_files(news)
    later = NOW + dt.timedelta(days=2)
    group = [_at(41, "驾照 细则公布", "丙", later), _at(42, "驾照 细则", "丁", later)]
    result = write_groups(news, [group], now=later, tz=dt.UTC, dry_run=False, embed=follow_embed)
    assert result.created == [] and len(result.followed) == 1
    assert _count_files(news) == before
    meta = read_document(_file(news, "汽车驾照新规")).meta
    assert {s["publisher"] for s in meta["sources"]} == {"甲", "乙", "丙", "丁"}
    assert meta["merges"][-1]["urls"] == ["https://news.example/41", "https://news.example/42"]

    other = [_at(43, "地震", "丙", later), _at(44, "地震 救援", "丁", later)]
    result = write_groups(news, [other], now=later, tz=dt.UTC, dry_run=False, embed=follow_embed)
    assert len(result.created) == 1  # 不像的不并


def test_F24_06_not_after_7_days(news: Path) -> None:
    late = NOW + dt.timedelta(days=8)
    group = [_at(51, "驾照 细则公布", "丙", late), _at(52, "驾照 细则", "丁", late)]
    result = write_groups(news, [group], now=late, tz=dt.UTC, dry_run=False, embed=follow_embed)
    assert len(result.created) == 1 and result.followed == []

    plain = [_at(53, "驾照 又一条", "丙", NOW), _at(54, "驾照 又一条", "丁", NOW)]
    result = write_groups(news, [plain], now=NOW, tz=dt.UTC, dry_run=False)
    assert len(result.created) == 1  # 没给 embed（按用词归组）只按链接找


# ---------- F24-07 新进展才重写，旧的留在「之前」 ----------


def test_F24_07_rewrite_on_progress(news: Path, fake: BriefModel) -> None:
    path = _file(news, "汽车驾照新规")
    brief.run(news, brief.plan(news, now=NOW), now=NOW)
    key = next(h.id for h in rank.load_headlines(news) if h.title == "汽车驾照新规")

    n = 60
    for round_ in range(1, 5):
        when = NOW + dt.timedelta(hours=round_)
        one = [item(1, "汽车驾照新规"), _at(n, "驾照新规 进展", f"新媒体{n}", when)]
        write_groups(news, [one], now=when, tz=dt.UTC, dry_run=False)
        assert brief.plan(news, now=when, keys=[key]).targets == []  # 只多一家
        two = [*one, _at(n + 1, "驾照新规 进展", f"新媒体{n + 1}", when)]
        write_groups(news, [two], now=when, tz=dt.UTC, dry_run=False)
        n += 2
        plan = brief.plan(news, now=when, keys=[key])
        assert len(plan.targets) == 1 and "上次写的：" in plan.text
        brief.run(news, plan, now=when + dt.timedelta(minutes=30))

    found = brief.parse_brief(read_document(path).body)
    assert found is not None
    assert found.new == "多了细则。" and found.what == "第5次写的事实"
    assert [e.split(" ", 1)[1] for e in found.earlier] == [
        "第4次写的事实",
        "第3次写的事实",
        "第2次写的事实",
    ]  # 只留最近 3 次


# ---------- F24-08 这不是同一件事 ----------


def test_F24_08_split_last_merge(news: Path) -> None:
    later = NOW + dt.timedelta(days=1)
    group = [_at(71, "驾照 细则公布", "丙", later), _at(72, "驾照 细则", "丁", later)]
    write_groups(news, [group], now=later, tz=dt.UTC, dry_run=False, embed=follow_embed)
    key = next(h.id for h in rank.load_headlines(news) if h.title == "汽车驾照新规")

    created = brief.split(news, key, "汽车", now=later)
    old = read_document(_file(news, "汽车驾照新规")).meta
    assert {s["publisher"] for s in old["sources"]} == {"甲", "乙"} and old["merges"] == []
    new = read_document(news / created).meta
    assert {s["url"] for s in new["sources"]} == {
        "https://news.example/71",
        "https://news.example/72",
    }
    assert rank.read_events(news)[-1].action == rank.SPLIT

    again = [*group, _at(73, "驾照 细则 更多", "戊", later)]
    write_groups(news, [again], now=later, tz=dt.UTC, dry_run=False, embed=follow_embed)
    old = read_document(_file(news, "汽车驾照新规")).meta
    assert {s["publisher"] for s in old["sources"]} == {"甲", "乙"}  # 不再并回来
    assert len(read_document(news / created).meta["sources"]) == 3

    with pytest.raises(brief.BriefError):
        brief.split(news, key, "汽车", now=later)  # 没有并过别的了
