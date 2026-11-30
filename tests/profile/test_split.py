"""F18-36 至 F18-43：画像拆成「记忆」和「人格」（docs/specs/profile.delta-split.md）。"""

from __future__ import annotations

from pathlib import Path

from eia.privacy import HIDDEN, first_person, scrub
from eia.profile import document as document_mod
from eia.profile import interview
from eia.profile import supplement as supplement_mod
from eia.profile import synth as synth_mod
from eia.profile.document import read_rejected
from eia.profile.extract import Observation, Quote
from eia.profile.prompts import PROMPT_VERSION

from .conftest import NOW, OWN_JAVA, PRIVATE_POINT, SECRET_ID, SECRET_NAME, FakeModel
from .test_profile import _run, sub


def _section(text: str, heading: str) -> str:
    """从「## 标题」到下一个「## 」或「# 」之前。"""
    start = text.index(f"\n## {heading}\n")
    rest = text[start + 1 :]
    ends = [i for i in (rest.find("\n## ", 1), rest.find("\n# ", 1)) if i > 0]
    return rest[: min(ends)] if ends else rest


def _part(text: str, title: str) -> str:
    start = text.index(f"\n# {title}\n")
    end = text.find("\n## 给 AI 的说明\n", start)
    return text[start:end]


def _obs(chat: str, day: str, text: str = "", quote: str = "原话") -> Observation:
    return Observation(chat, "identity", "stated", text, (Quote(quote, "own", day),))


# ---------- F18-36 两部分的结构 ----------


def test_F18_36_memory_and_persona(vault: Path) -> None:
    result = _run(vault)
    text = result.path.read_text(encoding="utf-8")
    memory = text.index("\n# 第一部分　记忆\n")
    persona = text.index("\n# 第二部分　人格\n")
    assert memory < text.index("\n## 时间线\n") < persona < text.index("\n## 第 0 层　硬规则\n")
    assert text.index("\n## 你可能没意识到的你\n") < text.index("\n## 给 AI 的说明\n")
    for old in ("核心档案", "沟通偏好", "动机模式", "行为模式", "社交关系", "张力", "## 07"):
        assert old not in text
    assert "截至" not in _part(text, "第二部分　人格")  # AI 标成 state 的也当特点
    assert "截至" in _section(text, "关于我")
    counts = interview.coverage([], text)  # 访谈按新的章节名数
    assert counts["now"][1] == 2 and counts["turns"][1] >= 2


# ---------- F18-37 个人信息只留在「关于我」 ----------


def test_F18_37_private_points_stay_in_about(vault: Path, model: FakeModel) -> None:
    result = _run(vault)
    text = result.path.read_text(encoding="utf-8")
    assert text.count(PRIVATE_POINT) == 1 and PRIVATE_POINT in _section(text, "关于我")
    first, *later = model.synth_prompts
    assert len(later) == 3 and not any(PRIVATE_POINT in p for p in later)
    [ai] = model.ai_prompts
    assert SECRET_ID not in ai and SECRET_NAME not in ai
    after = text[text.index("\n# 第二部分　人格\n") :].split("\n## 证据\n")[0]
    for secret in (SECRET_NAME, SECRET_ID, "someone@example.com"):
        assert secret not in after
    assert "你是虚构的学生（已省略），学号 （已省略）" in after
    assert "- 我要求一步一步时摊开" in text and "- 其他人怎么说不重要" in text

    plan = supplement_mod.plan_ask(vault, now=NOW)  # 访谈和聊聊发的结论里也没有
    assert SECRET_ID not in plan.text and SECRET_NAME not in plan.text
    assert "你在找房子" in plan.text


def test_F18_37_scrub_rules() -> None:
    text = "学号 20230001，电话 +60 123-4567，邮箱 a.b@mail.com，2026-11-27 买了车，叫小明"
    assert scrub(text, ["小明", "x"]) == (
        f"学号 {HIDDEN}，电话 {HIDDEN}，邮箱 {HIDDEN}，2026-11-27 买了车，叫{HIDDEN}"
    )
    assert scrub("概率 0.1353352 怎么来的") == "概率 0.1353352 怎么来的"  # 小数不是个人信息
    assert first_person("他要求讲细，其他人和他们不管") == "我要求讲细，其他人和他们不管"


# ---------- F18-38 硬规则 ----------


def test_F18_38_hard_rules_need_three_chats(vault: Path) -> None:
    supplement = vault / "profile" / "我的补充.md"
    supplement.parent.mkdir(parents=True, exist_ok=True)
    supplement.write_text(
        "---\ntype: note\n---\n\n硬规则：我不在周日做作业\n- 硬规则: 不熬夜\n硬规则：\n",
        encoding="utf-8",
    )
    result = _run(vault)
    assert [p.text for p in sub(result, "rules").points] == ["你几乎总是先问为什么"]
    assert "两个对话的硬规则" in [p.text for p in sub(result, "thinking").points]
    assert "没处放的硬规则" not in result.path.read_text(encoding="utf-8")
    rules = _section(result.path.read_text(encoding="utf-8"), "第 0 层　硬规则")
    assert "- 我不在周日做作业（你自己写的）\n- 不熬夜（你自己写的）\n" in rules


def test_F18_38_at_most_seven_rules(vault: Path) -> None:
    evidence = sub(_run(vault), "rules").points[0].evidence
    by_id = {f"O{i}": obs for i, obs in enumerate(evidence, start=1)}
    chapters = synth_mod._empty_chapters()
    persona = [c for c in chapters if c.part == synth_mod.PERSONA]
    points = [
        synth_mod._Point(text=f"规则{i}", confidence="高", evidence=list(by_id), fallback="values")
        for i in range(9)
    ]
    questions: list[str] = []
    synth_mod._fill(synth_mod._Sub(key="rules", points=points), persona, by_id, questions)
    rules, values = synth_mod._find(persona, "rules"), synth_mod._find(persona, "values")
    assert rules is not None and values is not None
    assert len(rules.points) == 7
    assert [p.text for p in values.points] == ["规则7", "规则8"]


# ---------- F18-39 时间线和决策的日期 ----------


def test_F18_39_when_needs_the_year_in_evidence() -> None:
    said = (_obs("a", "2026-01-08", quote="我 2024 年 9 月来马来西亚的"),)
    short = (_obs("a", "2026-01-08", text="你说 24年开始学吉他"),)
    assert synth_mod._when("2024-9", said, early_ok=True) == "2024-09"
    assert synth_mod._when("2024", short, early_ok=False) == "2024"  # 「24年」也算
    assert synth_mod._when("2023-05", said, early_ok=True) == ""  # 证据里没有 2023
    assert synth_mod._when("2024-13", said, early_ok=True) == "2024"
    assert synth_mod._when("高中", said, early_ok=True) == "高中"
    assert synth_mod._when("高中", said, early_ok=False) == ""  # 决策记录没有「早年」
    assert synth_mod._when("  ", said, early_ok=True) == ""


def test_F18_39_timeline_has_early_years_first(vault: Path) -> None:
    result = _run(vault)
    timeline = _section(result.path.read_text(encoding="utf-8"), "时间线")
    early = timeline.index("**早年**")
    assert early < timeline.index("- [ ] **从小** 从小在海边长大[^")
    assert timeline.index("**按时间**") < timeline.index("- [ ] **（2026-11 提到）** 一件事[^")
    assert [p.text for p in sub(result, "timeline").points][0] == "从小在海边长大"


# ---------- F18-40 短处太多时提示 ----------


def test_F18_40_lopsided_only_warns(vault: Path) -> None:
    result = _run(vault)
    assert "短处写得比长处多" not in result.path.read_text(encoding="utf-8")
    profile = result.profile
    evidence = sub(result, "rules").points[0].evidence
    sub(result, "emotions").points += [
        synth_mod.Point(f"短处{i}", "中", evidence, tone="短处") for i in range(4)
    ]
    assert profile.lopsided and profile.tones == (2, 4)
    text = document_mod.render_body(profile, [], links={}, span="", chats=3)
    assert "> 这一版短处写得比长处多（长处 2 条、短处 4 条）" in text
    assert "短处0" in text  # 只提示，不删


# ---------- F18-41 去重 ----------


def test_F18_41_duplicates_and_questions(vault: Path) -> None:
    result = _run(vault)
    text = result.path.read_text(encoding="utf-8")
    assert "和关于我重复的要点" not in text  # 和「关于我」用同一条证据
    assert "和决策重复的事" not in text and "后来的决定" in text  # 时间线和决策重合，留决策
    assert "你读神学" in text  # 决策和兴趣用同一条证据不算重复
    assert "跨话题的同一种劲头" in text  # 「没意识到的你」不比
    assert result.profile.duplicates == 2
    different = [("school", "为什么选现在的专业"), ("now", "最喜欢哪本书"), ("now", "想住哪座城市")]
    again = ("school", "为什么选了现在的专业")
    assert synth_mod._distinct_gaps([*different, again]) == different


# ---------- F18-42 请求之间怎么传 ----------


def test_F18_42_later_requests_see_earlier_points(vault: Path, model: FakeModel) -> None:
    result = _run(vault)
    first, second, history, third = model.synth_prompts  # 兴趣、后三章分开请求
    assert "\n- 你读神学" in history and "\n- 你在找房子" in history
    assert "已经写过的要点" not in first
    assert "\n- 你在找房子" in second and "你读神学" not in second
    assert "\n- 你在找房子" in third and "\n- 你读神学" in third
    [ai] = model.ai_prompts
    assert "你几乎总是先问为什么" in ai and "关于我（基本信息）" in ai and "你在找房子" in ai
    assert "你读神学" not in ai and "[O" not in ai  # 不发记忆的其他部分和观察
    [example] = sub(result, "voice").examples  # O999 不存在，重复的只留一个
    assert example == OWN_JAVA[:20]  # 观察里核对过的原话，不是 AI 写的句子
    by_id = {
        "O1": _obs("a", "2026-11-01", quote="礼貌"),
        "O2": _obs("a", "2026-11-01", quote="先讲概念再给答案"),
    }
    assert synth_mod._examples(["O1", "O2"], by_id) == ["先讲概念再给答案"]  # 太短的不当示例


# ---------- F18-43 各版「不像我」都认、缓存不作废 ----------

SPLIT_FORMAT = """---
type: profile
---

## 想做的清单

- [x] **卡牌游戏** · 在做 · 首次 10-05 · 最近 11-10[^6] 不想做了

## 时间线

- [x] **从小** 从小在海边长大[^8] 不对
- [X] **（2026-11 提到）** 一件事[^9] 过时：已经结束了
"""


def test_F18_43_new_format_rejections_and_cache(tmp_path: Path) -> None:
    path = tmp_path / "画像.md"
    path.write_text(SPLIT_FORMAT, encoding="utf-8")
    found = [(r.text, r.why, r.outdated) for r in read_rejected(path)]
    assert found == [
        ("卡牌游戏 · 在做 · 首次 10-05 · 最近 11-10", "不想做了", False),
        ("从小｜从小在海边长大", "不对", False),
        ("（2026-11 提到）｜一件事", "已经结束了", True),
    ]
    assert PROMPT_VERSION == "1"  # 第 2 步没改，已有的观察缓存照用
