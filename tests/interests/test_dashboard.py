"""F25-01 至 F25-06：兴趣看板（docs/specs/dashboard.md）。"""

from __future__ import annotations

import datetime as dt
import json
from pathlib import Path

import pytest
from click.testing import CliRunner

from eia.cli import main
from eia.db import database
from eia.headlines import dashboard, rank
from eia.headlines.dashboard import FADING, GROWING, NEW, STEADY
from eia.headlines.reading import GAP_SOURCE
from eia.headlines.writer import write_groups
from eia.interests import feedback as feedback_mod
from eia.schema.io import read_document
from eia.schema.validate import validate_vault

from .conftest import NOW, FakeModel, item, set_interests

UTC = dt.UTC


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


def _file(root: Path) -> Path:
    found = dashboard.find(root)
    assert found is not None
    return found


# ---------- F25-01 文件 ----------


def test_F25_01_creates_and_keeps_notes(headlines: Path) -> None:
    result = dashboard.write_dashboard(headlines, now=NOW)
    assert result.created and result.path == "notes/兴趣看板.md" and not result.skipped
    assert not [i for i in validate_vault(headlines).errors if "兴趣看板" in i.path]
    path = _file(headlines)
    raw = path.read_text(encoding="utf-8")
    raw = raw.replace("tags: []", "tags:\n- 我的标签\nmine: 自己加的")
    path.write_text(raw + "\n我自己的笔记\n", encoding="utf-8")
    rank.record(headlines, _ids(headlines)["汽车驾照新规"], "汽车", "like", now=NOW)
    result = dashboard.write_dashboard(headlines, now=NOW + dt.timedelta(hours=1))
    assert not result.created and not result.skipped
    text = path.read_text(encoding="utf-8")
    assert "我自己的笔记" in text and text.count(dashboard.START) == 1
    meta = read_document(path).meta
    assert meta["tags"] == ["我的标签"] and meta["mine"] == "自己加的"

    renamed = path.rename(path.with_name("改了名字.md"))  # 按 source 认
    assert dashboard.write_dashboard(headlines, now=NOW).path == "notes/改了名字.md"
    renamed.rename(path)
    path.write_text(path.read_text(encoding="utf-8").replace(dashboard.END, ""), encoding="utf-8")
    broken = path.read_bytes()
    assert "标记缺失" in dashboard.write_dashboard(headlines, now=NOW).skipped
    assert path.read_bytes() == broken
    path.write_text("---\nsource: eia-dashboard\ntitle: [坏\n---\n", encoding="utf-8")
    broken = path.read_bytes()
    out = CliRunner().invoke(main, ["dashboard", "--vault", str(headlines)])
    assert out.exit_code == 0, out.output
    assert "跳过" in out.output and path.read_bytes() == broken


def test_F25_01_cli_creates(headlines: Path) -> None:
    out = CliRunner().invoke(main, ["dashboard", "--vault", str(headlines)])
    assert out.exit_code == 0, out.output
    assert "新建  notes/兴趣看板.md" in out.output


# ---------- F25-02 这一周、兴趣分布 ----------


def test_F25_02_week_and_weights(headlines: Path) -> None:
    ids = _ids(headlines)
    car, java = ids["汽车驾照新规"], ids["java 编程新版本"]
    rank.note_seen(headlines, [(car, "汽车"), (java, "编程")], now=NOW, tz=UTC)
    rank.record(headlines, car, "汽车", "open", now=NOW)
    rank.record(headlines, car, "汽车", "read", now=NOW, seconds=300)
    rank.record(headlines, car, "汽车", "like", now=NOW)
    rank.record(headlines, java, "编程", "hide", now=NOW)
    feedback_mod.rate(headlines, "https://p.example/1", title="挑的", relevant=True, now=NOW)
    later = NOW + dt.timedelta(hours=1)
    board = dashboard.build(headlines, now=later)
    week = board.week
    assert (week.seen, week.opened, week.read_seconds, week.rated, week.useful) == (
        2,
        1,
        300,
        1,
        1,
    )
    weights, _ = rank.current_weights(
        rank.read_events(headlines), rank.starts(rank_interests(headlines)), later
    )
    car_weight = next(w for w in weights if w.direction == "汽车")
    first = board.weights[0]
    assert first.direction == "汽车" and first.value == car_weight.value
    assert board.weights[-1].direction == "编程" and board.weights[-1].hidden
    assert board.active["汽车"] == 2  # 点开、多看；读了不算主动动作
    text = dashboard.render(board)
    assert "| 编程 | 0（不看这类） |" in text
    assert f"| 汽车 | {car_weight.value:.2f} | " in text
    assert "看到 2 条大事，点开 1 条（读了约 5 分钟）" in text
    assert f"其余 {board.untouched} 个方向还没动过" in text


def rank_interests(root: Path) -> list[object]:
    from eia.interests.layers import digest_interests

    return list(digest_interests(root, required=False, save=False))


# ---------- F25-03 最近 12 周 ----------


def test_F25_03_weeks_and_labels(headlines: Path) -> None:
    now = NOW + dt.timedelta(days=84)
    begin = now - dt.timedelta(days=84)

    def at(week: int, n: int = 0) -> dt.datetime:
        return begin + dt.timedelta(days=7 * week + 1, hours=n)

    for week in (0, 5, 9, 10, 10, 11):
        rank.record(headlines, f"a{week}{at(week)}", "科技", "like", now=at(week))
    for week in range(12):
        rank.record(headlines, f"b{week}", "科学", "open", now=at(week))
    rank.record(headlines, "c", "历史", "share", now=at(10))
    rank.record(headlines, "d", "宗教信仰", "like", now=at(2))
    rank.record(headlines, "e", "宗教信仰", "read", now=at(11), seconds=999)  # 读了不算
    board = dashboard.build(headlines, now=now)
    trends = {t.direction: t for t in board.trends}
    assert trends["科技"].weeks == [1, 0, 0, 0, 0, 1, 0, 0, 0, 1, 2, 1]
    assert trends["科技"].label == GROWING
    assert trends["科学"].label == STEADY
    assert trends["历史"].label == f"{NEW}（第 11 周起）"
    assert trends["宗教信仰"].label == FADING
    assert dashboard.spark([1, 0, 2, 8, 4]) == "▁·▂█▄"
    assert dashboard.spark([0, 0]) == "··"
    assert len(board.weeks) == 12 and board.weeks[0] == begin.date().isoformat()
    assert "| 科技 | ▄····▄···▄█▄ | 越来越多 |" in dashboard.render(board)


# ---------- F25-04 每天挑的、评价、兴趣清单、对不上 ----------


def test_F25_04_daily_ratings_history_gaps(headlines: Path) -> None:
    ids = _ids(headlines)
    car, java = ids["汽车驾照新规"], ids["java 编程新版本"]
    with database(headlines) as conn:
        conn.executemany(
            "INSERT INTO daily (day, key, slot, reason) VALUES (?, ?, ?, ?)",
            [
                ("2026-11-22", car, 0, "推荐"),
                ("2026-11-22", java, 1, "换口味"),
                ("2026-11-21", "gone", 0, "推荐"),  # 文件没了：跳过
                ("2026-11-01", car, 0, "推荐"),  # 7 天以前：不列
            ],
        )
        conn.executemany(
            "INSERT INTO interest_history (saved, source, interests) VALUES (?, ?, ?)",
            [
                (
                    "2026-11-20T00:00:00Z",
                    "layers",
                    json.dumps([{"name": "汽车", "topics": [{"name": "汽车生活"}]}]),
                ),
                (
                    "2026-11-20T01:00:00Z",
                    "layers",
                    json.dumps([{"name": "汽车", "topics": [{"name": "汽车生活"}]}]),
                ),
                (
                    "2026-11-21T00:00:00Z",
                    "suggest",
                    json.dumps([{"name": "汽车", "topics": [{"name": "航天"}]}]),
                ),
            ],
        )
        conn.executemany(
            "INSERT INTO profile_gaps (aspect, text, profile, created) VALUES (?, ?, ?, ?)",
            [("now", f"对不上 {n}", GAP_SOURCE, "2026-11-20") for n in range(4)]
            + [("now", "画像自己的", "画像-v4.md", "2026-11-20")],
        )
    rank.note_seen(headlines, [(car, "汽车"), (java, "编程")], now=NOW, tz=UTC)
    rank.record(headlines, car, "汽车", "open", now=NOW)
    for n in range(3):
        feedback_mod.rate(
            headlines,
            f"https://p.example/{n}",
            title=f"挑{n}",
            interest="汽车生活",
            relevant=n < 2,
            now=NOW,
        )
    board = dashboard.build(headlines, now=NOW + dt.timedelta(hours=1))
    assert [day for day, _ in board.daily] == ["2026-11-22"]
    first, second = board.daily[0][1]
    assert (first.title, first.direction, first.opened) == ("汽车驾照新规", "汽车", True)
    assert (second.reason, second.opened) == ("换口味", False)
    assert [(r.interest, r.useful, r.useless) for r in board.rated] == [("汽车生活", 2, 1)]
    assert board.suggested is None  # 不满 30 条
    assert [(c.source, c.added, c.removed, c.first) for c in board.changes] == [
        ("从画像更新", ["航天"], ["汽车生活"], False),
        ("选兴趣", ["汽车生活"], [], True),
    ]
    assert board.gaps == ["对不上 3", "对不上 2", "对不上 1"]
    text = dashboard.render(board)
    assert f"[[{first.file.removesuffix('.md')}|汽车驾照新规]]（汽车 · 点开了）" in text
    assert "换口味 · 没点开" in text
    assert "满 30 条以后给建议门槛" in text
    assert "从画像更新：加了「航天」，去掉了「汽车生活」" in text


def test_F25_04_suggests_threshold_after_30(headlines: Path) -> None:
    for n in range(30):
        feedback_mod.rate(
            headlines,
            f"https://p.example/{n}",
            title=f"汽车驾照{n}",
            interest="汽车生活",
            relevant=True,
            now=NOW,
        )
    board = dashboard.build(headlines, now=NOW)
    assert board.rated_total == 30 and board.suggested is not None
    assert f"建议门槛 {board.suggested:.2f}" in dashboard.render(board)


# ---------- F25-05 空 vault、不用文本模型 ----------


def test_F25_05_empty_vault(vault: Path, model: FakeModel) -> None:
    result = dashboard.write_dashboard(vault, now=NOW)
    assert result.created
    text = _file(vault).read_text(encoding="utf-8")
    for line in (
        "这一周还没有看新闻的记录。",
        "最近 12 周还没有主动动作。",
        "还没有每天挑的。",
        "还没有评价。",
        "还没有发现对不上的地方。",
    ):
        assert line in text
    assert model.prompts == []  # 没有调用文本模型
    data = dashboard.as_json(dashboard.build(vault, now=NOW))
    assert data["trends"] == [] and data["daily"] == []


# ---------- F25-06 定时任务 ----------


def test_F25_06_daily_job_updates(headlines: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    from eia.schedule import runs

    assert runs._dashboard(headlines, now=NOW) == ""
    assert dashboard.find(headlines) is not None

    def broken(*_args: object, **_kwargs: object) -> None:
        raise RuntimeError("坏了")

    monkeypatch.setattr("eia.headlines.dashboard.write_dashboard", broken)
    assert "兴趣看板没更新" in runs._dashboard(headlines, now=NOW)
