"""F22-01 至 F22-07：大事按兴趣方向归类、排版，方向权重随使用调整。

见 docs/specs/headline-radar.delta-rank.md。
"""

from __future__ import annotations

import datetime as dt
import json
from collections.abc import Callable
from pathlib import Path

import pytest
import yaml

from eia.db.ops import rebuild
from eia.headlines import rank
from eia.headlines.writer import write_groups
from eia.schema.vault import CONFIG_NAME

from .conftest import NOW, FakeModel, item, set_interests

# 假向量的维度：汽车、编程、信仰、选举、战争、「怪事」（哪个方向都没有的词），最后一维是常数
WORDS: tuple[tuple[str, ...], ...] = (
    ("汽车", "驾照", "car"),
    ("java", "编程", "代码"),
    ("信仰", "上帝", "神学"),
    ("选举", "election"),
    ("战争",),  # 不用 war：英文关键词里 software 也含 war
    ("怪事",),
)


class DirectionModel(FakeModel):
    def embed(self, texts: list[str]) -> list[list[float]]:
        self.embedded.extend(texts)
        return [
            [float(sum(t.lower().count(w) for w in words)) for words in WORDS] + [0.05]
            for t in texts
        ]


@pytest.fixture
def news(vault: Path, use_model: Callable[[FakeModel], None]) -> Path:
    use_model(DirectionModel())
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
    ]
    write_groups(vault, groups, now=NOW, tz=dt.UTC, dry_run=False)
    return vault


def _by_title(ranking: rank.Ranking) -> dict[str, rank.Ranked]:
    found = {h.title: h for g in ranking.groups for h in g.items}
    if ranking.explore:
        found[ranking.explore.title] = ranking.explore
    return found


def _ev(day: float, action: str, direction: str = "汽车", key: str = "k1") -> rank.Event:
    return rank.Event(NOW + dt.timedelta(days=day), key, direction, action)


# ---------- F22-01 归类 ----------


def test_F22_01_classify_by_direction(news: Path) -> None:
    ranking = rank.rank(news, now=NOW)
    assert ranking.classified
    found = {t: h.direction for t, h in _by_title(ranking).items()}
    assert found["汽车驾照新规"] == "汽车"
    assert found["教会 上帝 信仰"] == "宗教信仰"
    assert found["怪事 选举"] == "时事"  # 最像时事，但分数低于 0.35
    assert found["怪事 战争"] == "国际"  # 低于 0.35 时在时事、国际里挑更像的
    texts = rank.direction_texts([])
    assert texts["体育"].startswith("体育 ") and "football" in texts["体育"]

    data = yaml.safe_load((news / CONFIG_NAME).read_text(encoding="utf-8"))
    del data["llm"]["embed"]
    (news / CONFIG_NAME).write_text(yaml.safe_dump(data, allow_unicode=True), encoding="utf-8")
    plain = rank.rank(news, now=NOW)  # 没有向量模型：不归类、不报错，按家数排
    assert not plain.classified and plain.explore is None and "向量模型" in plain.note
    assert len(plain.groups) == 1 and len(plain.groups[0].items) == 5


def test_F22_01_topic_names_join_their_direction(news: Path) -> None:
    from eia.interests.config import Interest

    texts = rank.direction_texts([Interest("足球", direction="体育")])
    assert texts["体育"].endswith(" 足球")
    texts = rank.direction_texts([Interest("体育", direction="体育", topic=False)])
    assert not texts["体育"].endswith(" 体育")  # 只选了方向的不重复加


# ---------- F22-02 推荐分和排版 ----------


def test_F22_02_score_and_layout(news: Path) -> None:
    ranking = rank.rank(news, now=NOW)
    for headline in _by_title(ranking).values():
        assert headline.score == round(headline.weight * headline.similarity, 3)
        assert headline.interest == "汽车生活"
    first = ranking.groups[0]
    assert (first.direction, first.weight) == ("汽车", 1.0)  # 在用的方向起点 1.0，排最上面
    assert [h.title for h in first.items] == ["汽车驾照新规", "新车上市 汽车"]  # 组内按分
    assert first.items[0].score > first.items[1].score
    assert all(g.weight == 0.5 for g in ranking.groups[1:])  # 其他方向起点 0.5


# ---------- F22-03 动作怎么改权重 ----------


def test_F22_03_steps(news: Path) -> None:
    start = rank.starts([])
    assert start["汽车"] == 0.5
    start["汽车"] = 1.0
    events = [
        _ev(0, "open"),
        _ev(0.01, "open"),  # 同一条同一天只算一次
        _ev(0.02, "open", key="k2"),
        _ev(0.03, "like"),
        _ev(0.04, "dislike", direction="宗教信仰"),
    ]
    weights, applied = rank.replay(events, dict(start), NOW + dt.timedelta(days=0.05))
    assert [delta for _, delta in applied] == [0.05, 0.0, 0.05, 0.15, -0.15]
    assert weights["汽车"].value == pytest.approx(1.25, abs=1e-3)
    assert weights["宗教信仰"].value == pytest.approx(0.35, abs=1e-3)

    many = [_ev(n / 1000, "like", key=f"k{n}") for n in range(20)]
    weights, _ = rank.replay(many, dict(start), NOW + dt.timedelta(days=0.1))
    assert weights["汽车"].value == pytest.approx(2.0, abs=1e-2)  # 上限 2
    down = [_ev(n / 1000, "dislike", key=f"k{n}") for n in range(20)]
    weights, _ = rank.replay(down, dict(start), NOW + dt.timedelta(days=0.1))
    assert weights["汽车"].value == pytest.approx(0.0, abs=1e-2)  # 下限 0

    hide = [_ev(0, "like"), _ev(0.01, "hide"), _ev(0.02, "like")]
    weights, applied = rank.replay(hide, dict(start), NOW + dt.timedelta(days=0.03))
    assert weights["汽车"].hidden and weights["汽车"].value == 0.0
    assert applied[1][1] == pytest.approx(-1.15, abs=1e-3)
    weights, _ = rank.replay(
        [*hide, _ev(0.03, "restore")], dict(start), NOW + dt.timedelta(days=0.03)
    )
    assert not weights["汽车"].hidden and weights["汽车"].value == 1.0  # 恢复回起点


def test_F22_03_one_vote_per_item(news: Path) -> None:
    start = {**rank.starts([]), "汽车": 1.0}
    events = [
        _ev(0, "like"),
        _ev(0.01, "like"),  # 同一条再点多看：不算
        _ev(0.02, "dislike"),  # 改成少看：换掉上一票
        _ev(0.03, "dislike"),
        _ev(0.04, "share"),
        _ev(0.05, "share"),  # 复制同一条的链接也只算一次
    ]
    weights, applied = rank.replay(events, dict(start), NOW + dt.timedelta(days=0.06))
    assert [delta for _, delta in applied] == pytest.approx([0.15, 0, -0.3, 0, 0.15, 0], abs=1e-3)
    assert weights["汽车"].value == pytest.approx(1.0, abs=1e-2)

    key = rank.rank(news, now=NOW).groups[0].items[0].id
    direction = rank.rank(news, now=NOW).groups[0].direction
    for _ in range(3):
        rank.record(news, key, direction, "like", now=NOW)
    ranking = rank.rank(news, now=NOW)
    item = next(h for g in ranking.groups for h in g.items if h.id == key)
    assert item.vote == "like"  # 试用台据此把按钮标成已选


def test_F22_03_hidden_direction_sinks(news: Path) -> None:
    rank.record(news, "", "汽车", "hide", now=NOW)
    ranking = rank.rank(news, now=NOW)
    assert ranking.groups[-1].direction == "汽车" and ranking.groups[-1].hidden
    assert all(h.score == 0.0 for h in ranking.groups[-1].items)
    if ranking.explore:
        assert ranking.explore.direction != "汽车"


# ---------- F22-04 慢慢回落、能重算、能清空 ----------


def test_F22_04_decay_and_clear(news: Path) -> None:
    start = {**rank.starts([]), "汽车": 1.0}
    weights, _ = rank.replay([_ev(0, "like")], dict(start), NOW + dt.timedelta(days=10))
    assert weights["汽车"].value == pytest.approx(1.0 + 0.15 * 0.98**10, abs=1e-3)

    rank.record(news, "k1", "宗教信仰", "like", now=NOW)
    rank.record(news, "k2", "宗教信仰", "like", now=NOW)
    again = rank.rank(news, now=NOW)  # 从记录重新算，结果一样
    assert {w.direction: w.value for w in again.weights}["宗教信仰"] == pytest.approx(0.8)
    assert rank.rank(news, now=NOW).weights == again.weights

    assert rank.clear_events(news)
    assert (news / "interests" / "headline-events.bak.jsonl").is_file()  # 原记录留一份
    cleared = {w.direction: w.value for w in rank.rank(news, now=NOW).weights}
    assert cleared["宗教信仰"] == 0.5
    assert not rank.clear_events(news)


# ---------- F22-05 探索 ----------


def test_F22_05_explore(news: Path) -> None:
    ranking = rank.rank(news, now=NOW)
    assert ranking.explore is not None and ranking.explore.explore
    assert ranking.explore.direction != "汽车"  # 权重最高的方向不算「换口味」
    shown = [h.title for g in ranking.groups for h in g.items]
    assert ranking.explore.title not in shown  # 放在最上面，不在组里重复

    for direction in ("宗教信仰", "时事", "国际"):
        rank.record(news, "", direction, "hide", now=NOW)
    assert rank.rank(news, now=NOW).explore is None  # 只剩一个方向：不挑


# ---------- F22-06 面板数据 ----------


def test_F22_06_panel(news: Path) -> None:
    rank.record(news, "k0", "宗教信仰", "like", now=NOW - dt.timedelta(days=10))
    ranking = rank.rank(news, now=NOW)
    car = next(h for h in _by_title(ranking).values() if h.direction == "汽车")
    for n in range(12):
        key = car.id if n == 0 else f"k{n}"  # 同一条只算一票，换着点
        rank.record(news, key, "宗教信仰", "like", now=NOW - dt.timedelta(days=1, minutes=n))
    ranking = rank.rank(news, now=NOW)
    weights = {w.direction: w for w in ranking.weights}
    assert weights["宗教信仰"].change > 0 and weights["汽车"].change == 0.0
    assert ranking.weights[0].direction == "宗教信仰"  # 从高到低
    assert len(ranking.recent) == 10
    event, delta, title = ranking.recent[0]
    assert event.direction == "宗教信仰" and title == car.title and delta >= 0


# ---------- F22-07 动作记录 ----------


def test_F22_07_events_file(news: Path) -> None:
    rank.record(news, "k1", "汽车", "open", now=NOW)
    path = news / "interests" / "headline-events.jsonl"
    with path.open("a", encoding="utf-8") as handle:
        handle.write("坏的一行\n" + json.dumps({"time": "2026-11-21", "key": "x"}) + "\n")
    assert [e.action for e in rank.read_events(news)] == ["open"]
    line = json.loads(path.read_text(encoding="utf-8").splitlines()[0])
    assert line == {
        "time": "2026-11-22T01:00:00+00:00",
        "key": "k1",
        "direction": "汽车",
        "action": "open",
    }

    rebuild(news)  # 动作只在 vault 的文件里，删数据库重建不影响
    assert [e.action for e in rank.read_events(news)] == ["open"]

    with pytest.raises(rank.RankError, match="没有这个动作"):
        rank.record(news, "k1", "汽车", "clip")  # 剪藏从文件现算，不能写进记录
    with pytest.raises(rank.RankError, match="没有这个方向"):
        rank.record(news, "k1", "宠物", "like")
    with pytest.raises(rank.RankError, match="哪条大事"):
        rank.record(news, " ", "汽车", "like")
