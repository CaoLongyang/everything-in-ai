"""F23-01 至 F23-04、F23-06、F23-07、F23-09、F23-10：看新闻的记录。

规格见 docs/specs/profile.delta-reading.md。

F23-05 和 F23-06 里跟画像一起跑的部分在 tests/profile/test_reading_profile.py。
"""

from __future__ import annotations

import datetime as dt
import json
from pathlib import Path

import pytest
import yaml
from click.testing import CliRunner

from eia.chat.importer import import_conversations
from eia.chat.model import Conversation, Message
from eia.cli import main
from eia.headlines import rank, reading
from eia.headlines.reading import Report, Signal
from eia.headlines.writer import write_groups
from eia.interests import digest as digest_mod
from eia.interests import feedback as feedback_mod
from eia.profile.document import render_body
from eia.profile.synth import Profile, _empty_chapters
from eia.schema.io import read_document
from eia.schema.vault import CONFIG_NAME

from .conftest import NOW, FakeModel, item, set_interests, stock_items

UTC = dt.UTC


def _ev(
    when: dt.datetime,
    action: str,
    direction: str = "汽车",
    key: str = "k1",
    seconds: int | None = None,
) -> rank.Event:
    return rank.Event(when, key, direction, action, seconds)


def _sig(when: dt.datetime, action: str, direction: str) -> Signal:
    return Signal(when, direction, action, f"{direction}-{when.isoformat()}")


@pytest.fixture
def headlines(vault: Path) -> Path:
    set_interests(
        vault, [{"name": "汽车", "topics": [{"name": "汽车生活", "description": "驾照"}]}]
    )
    groups = [
        [item(1, "汽车驾照新规", publisher="甲"), item(2, "汽车驾照新规出台", publisher="乙")],
        [
            item(3, "java 编程新版本", publisher="甲"),
            item(4, "java 编程新版本发布", publisher="乙"),
        ],
    ]
    write_groups(vault, groups, now=NOW, tz=UTC, dry_run=False)
    return vault


def _ids(root: Path) -> dict[str, str]:
    return {h.title: h.id for h in rank.load_headlines(root)}


# ---------- F23-01 新动作 ----------


def test_F23_01_new_actions_are_recorded(vault: Path) -> None:
    rank.record(vault, "k1", "汽车", "read", now=NOW, seconds=700)
    rank.record(
        vault, "k1", "汽车", "share", now=NOW, title="  标题  一 ", url="https://a.example/1"
    )
    rank.record(vault, "k2", "汽车", "skip", now=NOW)
    events = rank.read_events(vault)
    assert [(e.action, e.seconds) for e in events] == [
        ("read", 600),
        ("share", None),
        ("skip", None),
    ]
    assert (events[1].title, events[1].url) == ("标题 一", "https://a.example/1")
    first = json.loads((vault / rank.EVENTS).read_text(encoding="utf-8").splitlines()[0])
    assert first["seconds"] == 600 and "title" not in first  # 空的不写
    with pytest.raises(rank.RankError, match="读了多少秒"):
        rank.record(vault, "k1", "汽车", "read")


def test_F23_01_read_and_skip_count_once(vault: Path) -> None:
    start = rank.starts([])
    events = [
        _ev(NOW, "read", seconds=30),  # 不到 60 秒
        _ev(NOW + dt.timedelta(minutes=1), "read", seconds=90),
        _ev(NOW + dt.timedelta(minutes=2), "read", seconds=200),  # 同一条第二次
        _ev(NOW + dt.timedelta(minutes=3), "skip", key="k2"),
        _ev(NOW + dt.timedelta(minutes=4), "skip", key="k2"),
        _ev(NOW + dt.timedelta(minutes=5), "share"),
    ]
    _, applied = rank.replay(events, dict(start), NOW + dt.timedelta(minutes=6))
    assert [delta for _, delta in applied] == [0.0, 0.05, 0.0, -0.01, 0.0, 0.15]


def test_F23_01_skip_after_three_days_unseen(vault: Path) -> None:
    rank.record(vault, "opened", "汽车", "open", now=NOW)
    for day in range(3):
        when = NOW + dt.timedelta(days=day)
        found = rank.note_seen(
            vault, [("h1", "汽车"), ("opened", "汽车"), ("bad", "宠物")], now=when, tz=UTC
        )
        rank.note_seen(vault, [("h1", "汽车")], now=when, tz=UTC)  # 同一天再报一次不算第二天
        assert [e.key for e in found] == (["h1"] if day == 2 else [])
    assert rank.note_seen(vault, [("h1", "汽车")], now=NOW + dt.timedelta(days=5), tz=UTC) == []
    assert [e.action for e in rank.read_events(vault)] == ["open", "skip"]


# ---------- F23-02 剪藏和问了 AI ----------


def _clip(root: Path, title: str, when: dt.datetime) -> None:
    folder = root / "inbox" / "clips"
    folder.mkdir(parents=True, exist_ok=True)
    meta = {"schema": 1, "id": "clip-1", "type": "clip", "title": title, "created": when}
    meta["url"] = "https://clip.example/1"
    text = "---\n" + yaml.safe_dump(meta, allow_unicode=True) + "---\n\n正文\n"
    (folder / "剪藏.md").write_text(text, encoding="utf-8")


def _ask(root: Path, text: str, when: dt.datetime) -> None:
    messages = (Message("user", when, text), Message("assistant", when, "回答"))
    conv = Conversation("claude", f"ask{when.day}", "提问", when, when, None, messages, True)
    import_conversations(root, [conv])


def test_F23_02_clips_and_asked(headlines: Path) -> None:
    car = _ids(headlines)["汽车驾照新规"]
    rank.record(headlines, car, "汽车", "open", now=NOW)
    _clip(headlines, "汽车 驾照 选购", NOW)
    _ask(headlines, "考驾照要注意什么，汽车保险怎么买", NOW + dt.timedelta(days=2))
    _ask(headlines, "汽车驾照的事过了很久又问", NOW + dt.timedelta(days=9))  # 超过 7 天
    events = rank.read_events(headlines)
    found = reading.derived_events(headlines, events, rank.load_headlines(headlines), [])
    assert sorted((e.action, e.direction) for e in found) == [("asked", "汽车"), ("clip", "汽车")]
    asked = next(e for e in found if e.action == "asked")
    assert asked.key == car and asked.time.date() == (NOW + dt.timedelta(days=2)).date()

    ranking = rank.rank(headlines, now=NOW + dt.timedelta(days=3))
    weight = next(w for w in ranking.weights if w.direction == "汽车")
    assert weight.value == pytest.approx(1.0 + 0.05 + 0.2 + 0.2, abs=0.02)  # 都算进权重

    data = yaml.safe_load((headlines / CONFIG_NAME).read_text(encoding="utf-8"))
    del data["llm"]["embed"]
    (headlines / CONFIG_NAME).write_text(yaml.safe_dump(data, allow_unicode=True), encoding="utf-8")
    assert reading.derived_events(headlines, events, rank.load_headlines(headlines), []) == []


# ---------- F23-03 最近在看的 ----------


def test_F23_03_recent_section(vault: Path) -> None:
    for n in range(8):
        rank.record(vault, f"car{n}", "汽车", "like", now=NOW - dt.timedelta(days=n))
    rank.record(vault, "old", "编程", "like", now=NOW - dt.timedelta(days=40))  # 超过 4 周
    few = reading.report(vault, now=NOW)
    assert few.active == 8 and not few.enough
    assert reading.render_recent(few)[-2] == reading.FEW  # 不到 10 次只写一句

    rank.record(vault, "car8", "汽车", "share", now=NOW)
    feedback_mod.rate(
        vault, "https://x.example/1", title="一篇", relevant=True, why="想看芯片", now=NOW
    )
    result = reading.report(vault, now=NOW)
    assert result.enough and [s.direction for s in result.stats] == ["汽车", "其他"]
    lines = reading.render_recent(result)
    text = "\n".join(lines)
    assert lines[0] == reading.RECENT_HEADING and "最近 4 周" in text and "没有发给 AI" in text
    assert "| 汽车 | 8 | 1 | 0 |" in text and "编程" not in text  # 只列有动作的方向
    assert "- 想看芯片" in text

    profile = Profile(labels=[], chapters=_empty_chapters())
    body = render_body(profile, [], links={}, span="x", chats=0, recent=lines)
    chapter = body.split("## 兴趣", 1)[1].split("\n## ", 1)[0]
    assert reading.RECENT_HEADING in chapter and "（材料里没有）" not in chapter


# ---------- F23-04 长期 ----------


def _month(year: int, month: int, direction: str, count: int) -> list[Signal]:
    return [
        _sig(dt.datetime(year, month, 2 + n, tzinfo=UTC), "like", direction) for n in range(count)
    ]


def test_F23_04_long_term(vault: Path) -> None:
    now = dt.datetime(2026, 11, 15, tzinfo=UTC)
    signals = [
        *_month(2026, 7, "科学", 10),
        *_month(2026, 8, "科学", 3),  # 不够 10 次：不算，也不打断
        *_month(2026, 9, "科学", 10),
        *_month(2026, 10, "科学", 10),
        *_month(2026, 11, "科学", 10),  # 这个月没过完：不算
        *_month(2026, 9, "体育", 1),
    ]
    found = reading.long_terms(sorted(signals, key=lambda s: s.time), [], {}, now, UTC)
    assert found == [reading.LongTerm("科学", 3, "常看")]
    assert found[0].line == "长期阅读记录：连续 3 个月常看科学类"

    two = [s for s in signals if s.time.month != 7]
    assert reading.long_terms(two, [], {}, now, UTC) == []  # 只有两个月够数

    crowded = [s for d in ("历史", "哲学", "读书") for s in _month(2026, 9, d, 12)]
    broken = sorted([*signals, *crowded], key=lambda s: s.time)  # 9 月科学掉出前 3：打断
    assert all(lt.direction != "科学" for lt in reading.long_terms(broken, [], {}, now, UTC))

    hidden = [_ev(dt.datetime(2026, 7, 1, tzinfo=UTC), "hide", "体育", key="")]
    found = reading.long_terms(sorted(signals, key=lambda s: s.time), hidden, {}, now, UTC)
    assert reading.LongTerm("体育", 3, "不看") in found


# ---------- F23-06 对不上 ----------


def test_F23_06_gaps(vault: Path) -> None:
    stat = reading.DirectionStat
    from collections import Counter

    result = Report(
        stats=[stat("天文", Counter(like=12), 1.0, 0.0), stat("汽车", Counter(like=3), 1.0, 0.0)],
        long_terms=[reading.LongTerm("历史", 4, "常看"), reading.LongTerm("体育", 3, "不看")],
        unseen={"摄影": 12, "汽车": 3},
    )
    found = reading.find_gaps(
        result, [("汽车生活", "汽车", True), ("拍照", "摄影", True), ("散步", "健康", False)]
    )
    assert found == [
        ("now", "最近常看天文类新闻，但画像的兴趣里没有这一类"),
        ("now", "兴趣里写了拍照，但这类新闻最近一直没点开"),
        ("now", "长期在看历史类新闻，但聊天里找不到相关的话"),
    ]
    assert not any(t.endswith(("？", "吗")) or any(c.isdigit() for c in t) for _, t in found)
    result.stats = [stat("天文", Counter(like=5), 1.0, 0.0)]  # 主动动作不到 10 次：不判断最近的
    assert [t for _, t in reading.find_gaps(result, [])][0].startswith("长期在看历史")


def test_F23_06_unseen_counts_only_untouched_directions(vault: Path) -> None:
    for day in range(2):
        rank.note_seen(
            vault,
            [(f"a{n}", "科学") for n in range(6)] + [("b", "汽车")],
            now=NOW - dt.timedelta(days=day),
            tz=UTC,
        )
    rank.record(vault, "b", "汽车", "open", now=NOW)
    assert reading.report(vault, now=NOW).unseen == {"科学": 6}


# ---------- F23-07 为你挑的用方向权重 ----------

LAYERED = [
    {"name": "科技", "topics": [{"name": "Java 编程", "description": "java 代码和编程语言"}]},
    {"name": "宗教信仰", "description": "上帝、信仰和神学", "topics": []},
]


def test_F23_07_picks_ordered_by_weight(vault: Path) -> None:
    set_interests(vault, LAYERED, min_score=0.3)
    stock_items(vault, [item(1, "java 编程 代码 新版本"), item(2, "关于上帝和信仰的讨论")])
    plain = digest_mod.run_digest(vault, now=NOW, dry_run=True)
    assert [p.interest for p in plain.picks] == ["Java 编程", "宗教信仰"]  # 相似度高的在前
    assert plain.picks[0].score > plain.picks[1].score

    rank.record(vault, "", "科技", "hide", now=NOW - dt.timedelta(hours=1))
    for n in range(3):
        rank.record(vault, f"f{n}", "宗教信仰", "like", now=NOW - dt.timedelta(hours=1))
    weighted = digest_mod.run_digest(vault, now=NOW, dry_run=True)
    assert [p.interest for p in weighted.picks] == ["宗教信仰", "Java 编程"]  # 收起的方向也照挑
    assert weighted.picks[1].weight == 0.0 and weighted.picks[1].score == plain.picks[0].score
    assert weighted.picks[0].rank == round(weighted.picks[0].weight * weighted.picks[0].score, 3)


def test_F23_07_calibrate_suggests_after_30_ratings(
    vault: Path, model: FakeModel, monkeypatch: pytest.MonkeyPatch
) -> None:
    set_interests(vault, LAYERED)
    stock_items(vault, [item(1, "java 编程 代码 新版本")])
    for n in range(29):
        relevant = n < 19
        title = f"java 代码 {n}" if relevant else f"手机 iphone {n}"
        feedback_mod.rate(vault, f"https://y.example/{n}", title=title, relevant=relevant)
    few = digest_mod.calibrate(vault, now=NOW)
    assert few.rated == 29 and few.suggested is None  # 不到 30 条不建议
    feedback_mod.rate(vault, "https://y.example/29", title="手机 iphone 29", relevant=False)
    result = digest_mod.calibrate(vault, now=NOW)
    # 「没用」的都是手机，和兴趣几乎不像（同分）：门槛压在它们上面会剩三成多没用，
    # 只能定到 java 那一档
    java = max(s.score for b in result.bands for s in b.samples)
    assert result.rated == 30 and result.suggested == round(java, 2)

    monkeypatch.setattr(digest_mod, "calibrate", lambda root, days, now=None: result)
    out = CliRunner().invoke(main, ["digest", "calibrate", "--vault", str(vault)])
    assert out.exit_code == 0, out.output
    assert f"按你的 30 条评价，建议门槛 {result.suggested:.2f}" in out.output
    monkeypatch.setattr(digest_mod, "calibrate", lambda root, days, now=None: few)
    out = CliRunner().invoke(main, ["digest", "calibrate", "--vault", str(vault)])
    assert "你已经评价了 29 条，到 30 条以后会按评价建议门槛" in out.output


# ---------- F23-09、F23-10 我在意的新闻 ----------


def _liked_file(root: Path) -> Path:
    return root / "notes" / "我在意的新闻 2026-11.md"


def test_F23_09_liked_list(headlines: Path) -> None:
    ids = _ids(headlines)
    car, java = ids["汽车驾照新规"], ids["java 编程新版本"]
    rank.record(headlines, car, "汽车", "like", now=NOW)
    rank.record(headlines, car, "汽车", "share", now=NOW + dt.timedelta(hours=1))
    rank.record(headlines, java, "编程", "like", now=NOW)
    rank.record(headlines, java, "编程", "dislike", now=NOW + dt.timedelta(hours=2))  # 后来少看
    rank.record(headlines, "gone", "汽车", "like", now=NOW)  # 对不上标题
    rank.record(headlines, car, "汽车", "open", now=NOW)  # 只是点开不收
    url = "https://pick.example/1"
    rank.record(
        headlines, "p", "汽车", "share", now=NOW + dt.timedelta(days=1), title="挑的", url=url
    )
    feedback_mod.rate(
        headlines,
        "https://pick.example/2",
        title="有用的",
        interest="汽车生活",
        relevant=True,
        why="写得清楚",
        now=NOW + dt.timedelta(days=2),
    )
    feedback_mod.rate(
        headlines,
        "https://pick.example/3",
        title="上个月的",
        relevant=True,
        now=NOW - dt.timedelta(days=30),
    )
    result = reading.write_liked(headlines, month="2026-11", now=NOW + dt.timedelta(days=3))
    assert result.created and result.count == 3
    text = _liked_file(headlines).read_text(encoding="utf-8")
    lines = [line for line in text.splitlines() if line.startswith("- ")]
    assert lines == [
        "- 2026-11-24 · [有用的](https://pick.example/2) · 汽车 · 有用 —— 写得清楚",
        "- 2026-11-23 · [挑的](https://pick.example/1) · 汽车 · 复制",
        "- 2026-11-22 · [汽车驾照新规](https://news.example/1?utm_source=rss) · 汽车 · 多看、复制",
    ]
    meta = read_document(_liked_file(headlines)).meta
    assert (meta["type"], meta["source"], meta["month"]) == ("note", "eia-reading", "2026-11")

    assert reading.write_liked(headlines, month="2026-09", now=NOW).path is None  # 没有就不建
    assert not (headlines / "notes" / "我在意的新闻 2026-09.md").exists()


def test_F23_10_update_keeps_notes(headlines: Path) -> None:
    car = _ids(headlines)["汽车驾照新规"]
    rank.record(headlines, car, "汽车", "like", now=NOW)
    reading.write_liked(headlines, month="2026-11", now=NOW)
    path = _liked_file(headlines)
    raw = path.read_text(encoding="utf-8")
    raw = raw.replace("tags: []", "tags:\n- 我的标签\nmine: 自己加的")
    path.write_text(raw + "\n我自己的笔记\n", encoding="utf-8")
    rank.record(headlines, "p", "汽车", "share", now=NOW, title="新的一条", url="https://n.example")
    result = reading.write_liked(headlines, month="2026-11", now=NOW + dt.timedelta(hours=1))
    assert not result.created and result.count == 2 and not result.skipped
    text = path.read_text(encoding="utf-8")
    assert "新的一条" in text and "我自己的笔记" in text
    meta = read_document(path).meta
    assert meta["tags"] == ["我的标签"] and meta["mine"] == "自己加的"

    path.write_text(text.replace(reading.LIKED_END, ""), encoding="utf-8")
    broken = path.read_bytes()
    result = reading.write_liked(headlines, month="2026-11", now=NOW)
    assert "标记缺失" in result.skipped and path.read_bytes() == broken
    path.write_text("---\ntitle: [坏\n---\n", encoding="utf-8")
    broken = path.read_bytes()
    assert "YAML" in reading.write_liked(headlines, month="2026-11", now=NOW).skipped
    assert path.read_bytes() == broken

    with pytest.raises(reading.ReadingError, match="2026-11 这样"):
        reading.write_liked(headlines, month="2026-13")
    path.unlink()
    out = CliRunner().invoke(
        main, ["headlines", "liked", "--vault", str(headlines), "--month", "2026-11"]
    )
    assert out.exit_code == 0 and "新建  notes/我在意的新闻 2026-11.md（2 条）" in out.output
    out = CliRunner().invoke(
        main, ["headlines", "liked", "--vault", str(headlines), "--month", "2026-09"]
    )
    assert out.exit_code == 0 and "2026-09 还没有你在意的新闻" in out.output


def test_F23_10_daily_job_updates_liked(headlines: Path) -> None:
    from eia.schedule import runs

    assert runs._liked(headlines, now=NOW) == ""  # 这个月一条都没有：不建文件，也不说
    rank.record(headlines, _ids(headlines)["汽车驾照新规"], "汽车", "like", now=NOW)
    assert runs._liked(headlines, now=NOW) == "；我在意的新闻 1 条"
    assert _liked_file(headlines).exists()
