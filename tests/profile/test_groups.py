"""F18-44 至 F18-49：记忆只写事实、人格按七组、还不清楚的地方单独存
（docs/specs/profile.delta-persona-groups.md）。"""

from __future__ import annotations

import datetime as dt
from pathlib import Path

from eia.profile import chat as chat_mod
from eia.profile import gaps as gaps_mod
from eia.profile import interview
from eia.profile import supplement as supplement_mod

from .conftest import NOW, FakeModel
from .test_profile import _cli, _run, sub

GROUP_TITLES = (
    "价值观",
    "怎么想、怎么做决定",
    "情绪和压力",
    "和人相处",
    "亲密关系",
    "做事和承诺",
    "看自己、看世界",
)


# ---------- F18-44 记忆只写事实 ----------


def test_F18_44_memory_drops_trait_sentences(vault: Path) -> None:
    result = _cli(vault, "--yes")
    assert result.exit_code == 0, result.output
    assert "描述人的句子、被去掉的 1 条（记忆只写事实）" in result.output
    text = next((vault / "profile").glob("*画像.md")).read_text(encoding="utf-8")
    assert "你喜欢先把环境配好再写代码" not in text
    assert "### 技能与项目\n\n（材料里没有）" in text


# ---------- F18-45 人格按七组 ----------


def test_F18_45_persona_has_seven_groups(vault: Path) -> None:
    result = _run(vault)
    text = result.path.read_text(encoding="utf-8")
    groups = text[text.index("\n## 第 3 层　七个方面\n") : text.index("\n## 你可能没意识到的你\n")]
    positions = [groups.index(f"\n### {title}\n") for title in GROUP_TITLES]
    assert positions == sorted(positions)
    assert "### 亲密关系\n\n这方面材料还很少。" in groups  # 没证据不猜
    assert [p.text for p in sub(result, "people").points] == [
        "相处0",
        "相处1",
        "相处2",
    ]  # 最多 3 条
    for old in ("### 长处", "### 思考方式", "### 决策模式", "第 4 层", "### 情绪\n"):
        assert old not in text


# ---------- F18-46 人格不复述记忆 ----------


def test_F18_46_persona_does_not_retell_memory(vault: Path) -> None:
    result = _run(vault)
    assert "你在找房子这件事" not in result.path.read_text(encoding="utf-8")
    assert "- [ ] 你在找房子（截至" in result.path.read_text(encoding="utf-8")
    assert result.profile.persona_repeats == 1


# ---------- F18-47 还不清楚的地方单独存 ----------


def test_F18_47_gaps_are_stored_not_written(vault: Path) -> None:
    result = _run(vault)
    text = result.path.read_text(encoding="utf-8")
    assert "## 未解问题" not in text
    [line] = [x for x in text.splitlines() if x.startswith("> 这些方面材料还很少：")]
    assert "亲密关系" in line and "求学" not in line and "？" not in line
    stored = [(g.aspect, g.text) for g in gaps_mod.all_gaps(vault)]
    assert stored == [
        ("school", "为什么选现在的专业"),  # 重复的、问句、提到没答的、不认识的方面都没存
        ("work", "毕业后想去哪个行业"),
        ("people", "和家里人平时多久联系一次"),
    ]
    assert result.gaps == 3
    _run(vault, now=NOW + dt.timedelta(hours=1))  # 再生成一次：一样的不再存
    assert len(gaps_mod.all_gaps(vault)) == 3
    output = _cli_gaps(vault)
    assert (
        "共 3 处，还没问过的 3 处" in output and "- [求学] 为什么选现在的专业｜还没问过" in output
    )


def _cli_gaps(vault: Path) -> str:
    from click.testing import CliRunner

    from eia.cli import main

    result = CliRunner().invoke(main, ["profile", "gaps", "--vault", str(vault)])
    assert result.exit_code == 0, result.output
    return result.output


# ---------- F18-48 聊聊和访谈带上，带过一次就不再带 ----------


def test_F18_48_ask_and_chat_use_gaps_once(vault: Path, model: FakeModel) -> None:
    _run(vault)
    plan = supplement_mod.plan_ask(vault, now=NOW)
    assert "## 画像里还不清楚的地方" in plan.text and "为什么选现在的专业" in plan.text
    supplement_mod.run_ask(vault, plan, now=NOW)
    assert all(g.asked for g in gaps_mod.all_gaps(vault))
    assert "为什么选现在的专业" not in supplement_mod.plan_ask(vault, now=NOW).text
    assert "问过了（" in _cli_gaps(vault)

    _run(vault, now=NOW + dt.timedelta(hours=1))
    gaps_mod.save(vault, [("now", "最近一个月最常做的事")], profile="x", now=NOW)
    session = chat_mod.plan_chat(vault, now=NOW)
    assert "最近一个月最常做的事" in session.plan.text
    session.start()
    assert all(g.asked for g in gaps_mod.all_gaps(vault))


# ---------- F18-50 人格每条至少 2 个对话 ----------


def test_F18_50_persona_needs_two_conversations(vault: Path) -> None:
    result = _run(vault)
    text = result.path.read_text(encoding="utf-8")
    assert "只有一个对话的推断" not in text and "只有一个对话的猜测" not in text
    persona = [
        p
        for c in result.profile.chapters
        if c.part == "persona"
        for s in c.subsections
        for p in s.points
    ]
    assert persona and all(p.chats >= 2 for p in persona)
    about = [p for p in sub(result, "about").points if p.chats == 1]
    assert about  # 记忆里一个对话的事实照写


# ---------- F18-49 不想聊的不存、不问为什么 ----------


def test_F18_49_declined_topics_are_never_stored() -> None:
    settings = interview.Settings(avoid=["专业", "成长与家庭"])
    skipped = interview.Asked("2026-11-26 第 1 题", "毕业后想去哪个行业？", "work", "")
    undecided = interview.Asked("2026-11-26 第 2 题", "以后想住哪座城市？", "now", "还没想好")
    rounds = [interview.Round(Path("访谈.md"), "2026-11-26", (skipped, undecided))]
    raw = [
        ("school", "为什么选现在的专业"),  # 不想聊的词
        ("family", "小时候住在哪"),  # 不想聊的方面
        ("work", "毕业后想去哪个行业"),  # 跳过的题
        ("now", "以后想住哪座城市"),  # 说还没想好的题
        ("turns", "转学的原因你说不想回答"),  # 提到没答
        ("values", "信仰是怎么来的？"),  # 问句
        ("people", "和家里人平时多久联系一次"),
    ]
    assert gaps_mod.keep(raw, settings, rounds) == [("people", "和家里人平时多久联系一次")]


def test_F18_49_chat_never_asks_why_not() -> None:
    said = chat_mod._trim("好，那我们聊点别的。你为什么不想聊这个。最近在忙什么。")
    assert said == "好，那我们聊点别的。最近在忙什么。"
