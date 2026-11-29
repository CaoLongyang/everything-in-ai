"""学习弱点清单（docs/specs/study-gaps.md，F20）。"""

from __future__ import annotations

import datetime as dt
import re
from pathlib import Path

import pytest
from click.testing import CliRunner, Result

from eia.chat.reader import ReadChat
from eia.cli import main
from eia.db import database
from eia.llm import LLMError
from eia.schema.io import read_document
from eia.schema.validate import validate_vault
from eia.study import document as document_mod
from eia.study import extract as extract_mod
from eia.study import moments as moments_mod
from eia.study import run as run_mod
from eia.study.document import KNOWN_BOX, NOT_YET_BOX
from eia.study.extract import Found
from eia.study.rank import Mark, build

from .conftest import (
    FAKE_COURSE,
    FAKE_QUOTE,
    LONG_AFTER,
    LONG_BEFORE,
    NOW,
    OWN_LONG,
    PASTED_AI,
    FakeModel,
    add_chat,
    conv,
    day,
)


def _cli(vault: Path, *args: str) -> Result:
    return CliRunner().invoke(main, ["study", "gaps", "--vault", str(vault), *args])


def _run(vault: Path, now: dt.datetime = NOW) -> run_mod.Result:
    return run_mod.run_gaps(vault, run_mod.plan_gaps(vault), now=now)


def _lists(vault: Path) -> list[Path]:
    return sorted((vault / "profile").glob("学习弱点*.md"))


def _text(result: run_mod.Result) -> str:
    return result.path.read_text(encoding="utf-8")


def _line(text: str, name: str) -> str:
    return next(line for line in text.splitlines() if f"**{name}**" in line)


def _section(text: str, heading: str) -> str:
    """从某个标题到下一个同级或更高级的标题。"""
    level = heading.split(" ")[0]
    start = text.index(heading + "\n")
    rest = text[start + len(heading) :]
    stop = re.search(rf"^#{{1,{len(level)}}} ", rest, flags=re.MULTILINE)
    return rest[: stop.start()] if stop else rest


# ---------- F20-01 不确认就不发 ----------


def test_F20_01_nothing_is_sent_without_yes(vault: Path, model: FakeModel) -> None:
    result = _cli(vault)
    assert result.exit_code == 0, result.output
    assert "4 个对话里有 7 处" in result.output, result.output
    assert "deepseek-v4-flash（https://api.deepseek.com）" in result.output
    assert "什么都没有发出" in result.output
    assert model.calls == [] and _lists(vault) == []


def test_F20_01_announced_numbers_match_what_is_sent(vault: Path, model: FakeModel) -> None:
    plan = run_mod.plan_gaps(vault)
    assert f"{plan.send_chars} 字发给" in _cli(vault).output
    run_mod.run_gaps(vault, plan, now=NOW)
    sent = "\n".join(model.extract_prompts)
    for cm in plan.to_send:
        for moment in cm.moments:
            assert moment.own in sent and moment.before in sent and moment.after in sent
    assert "课程代码：CSC1002、CSC1003" in sent


def test_F20_01_bad_ranges(vault: Path, model: FakeModel) -> None:
    result = _cli(vault, "--since", "2026-12-01", "--until", "2026-11-01")
    assert result.exit_code == 1 and "晚于结束日期" in result.output
    result = _cli(vault, "--since", "2020-01-01", "--until", "2020-02-01")
    assert result.exit_code == 1 and "没有找到" in result.output
    assert model.calls == []


def test_F20_01_cli_runs_with_yes(vault: Path, model: FakeModel) -> None:
    result = _cli(vault, "--yes")
    assert result.exit_code == 0, result.output
    assert "已写清单  profile/学习弱点 " in result.output
    assert "其中反复卡住的 1 个" in result.output


# ---------- F20-02 只看我写的，片段按长度截断 ----------


def test_F20_02_only_my_own_words_count(vault: Path, model: FakeModel) -> None:
    plan = run_mod.plan_gaps(vault)
    owns = [m.own for cm in plan.chats for m in cm.moments]
    assert not any("好的" == o or PASTED_AI in o for o in owns)  # 贴回的 AI 回答、代码不算
    assert "今天天气不错" not in "".join(owns)
    titles = {cm.chat.title for cm in plan.chats}
    assert titles == {"CSC1003 Cache 复习", "缓存问题", "CSC1002复习 Java", "朋友"}


def test_F20_02_snippets_are_cut(vault: Path) -> None:
    plan = run_mod.plan_gaps(vault)
    first = next(cm for cm in plan.chats if cm.chat.title.startswith("CSC1003")).moments[0]
    assert first.own == OWN_LONG[: moments_mod.OWN_CHARS]
    assert first.before == ("先讲一下 cache。" + LONG_BEFORE)[-moments_mod.BEFORE_CHARS :]
    assert first.before.endswith("这是前面回答的结尾")
    assert first.after == LONG_AFTER[: moments_mod.AFTER_CHARS]


def test_F20_02_range_is_by_message_day(vault: Path) -> None:
    plan = run_mod.plan_gaps(vault, since=dt.date(2026, 11, 1))
    assert {cm.chat.title for cm in plan.chats} == {"缓存问题", "CSC1002复习 Java"}


# ---------- F20-03 原话核对、课程以标题为准 ----------


def test_F20_03_made_up_quotes_and_moments_are_dropped(vault: Path, model: FakeModel) -> None:
    result = _run(vault)
    # 每处一句编的原话；每批一个不存在的编号
    assert result.dropped == 6 + len(model.extract_prompts)
    text = _text(result)
    assert FAKE_QUOTE not in text and "不存在" not in text
    assert "为什么我朋友不回我" not in text  # 不是在学东西


def test_F20_03_course_from_title_wins(vault: Path, model: FakeModel) -> None:
    text = _text(_run(vault))
    java = _section(text, "## CSC1002")
    assert "**static 方法**" in java and "**构造函数**" in java
    assert FAKE_COURSE not in text
    assert "**cache 的 set index**" in _section(text, "## CSC1003")


def test_F20_03_click_must_come_from_the_next_reply() -> None:
    from eia.study.extract import _check, _Item, _Unit
    from eia.study.moments import ChatMoments, Moment

    chat = ChatMoments(_chat("t"), (Moment(0, None, "什么意思呀", "前", "后面的解释在这里"),))
    unit = _Unit(chat, chat.moments[0])
    kept = _check(
        _Item(moment="M1", concept="概念", quote="什么意思", click="解释在这里"), unit, []
    )
    lost = _check(_Item(moment="M1", concept="概念", quote="什么意思", click="编的解释"), unit, [])
    assert kept is not None and kept.click == "解释在这里"
    assert lost is not None and lost.click == ""
    short = _check(_Item(moment="M1", concept="x", quote="什么意思"), unit, [])
    assert short is None  # 概念名太短


def _chat(title: str) -> ReadChat:
    return ReadChat(
        id="c", path=Path("c.md"), title=title, platform="x", tags=(), updated=None, messages=()
    )


# ---------- F20-04 合并概念 ----------


def test_F20_04_merge_keeps_every_name_and_drops_invented(vault: Path, model: FakeModel) -> None:
    text = _text(_run(vault))
    assert "**cache 的 set index**" in text
    assert "**set index**" not in text and "**cache 的组索引**" not in text
    assert "编出来的概念" not in text
    assert "**static 方法**" in text and "**构造函数**" in text  # AI 漏掉的自己成一组
    sent = "\n".join(model.merge_prompts)
    assert "课程：CSC1003" in sent and "set index" in sent
    assert "课程：CSC1002" in sent


def test_F20_04_spelling_only_differences_merge_locally(vault: Path, model: FakeModel) -> None:
    from eia import llm
    from eia.study.merge import merge

    result = merge(llm.get_client(vault), [("A", "Set Index"), ("A", "set  index")])
    assert result.canonical[("A", "set  index")] == "Set Index" and result.requests == 0
    assert model.calls == []  # 只剩一个名字的课不用发


# ---------- F20-05 懂没懂由程序算；勾选在下一版挪动 ----------


def test_F20_05_status_and_rounds(vault: Path, model: FakeModel) -> None:
    text = _text(_run(vault))
    repeated = _section(text, "### 反复卡住")
    assert "**cache 的 set index** · 卡了 4 次 · 2 个对话 · 最近 2026-11-20" in repeated
    java = _section(text, "## CSC1002")
    assert "### 懂了（2 个）" in java and "### 反复卡住" not in java
    assert _line(text, "static 方法").startswith(f"- [ ] {NOT_YET_BOX}｜")


def test_F20_05_same_chat_or_close_days_is_not_repeated() -> None:
    def hit(chat: str, when: str) -> Found:
        return Found(chat, 0, when, "x 概念", "A", "", "q", "")

    close = build([hit("a", "2026-01-01"), hit("b", "2026-01-03")], {}, {})
    same = build([hit("a", "2026-01-01"), hit("a", "2026-03-01")], {}, {})
    apart = build([hit("a", "2026-01-01"), hit("b", "2026-01-04")], {}, {})
    assert close[0].status == "understood" and same[0].status == "understood"
    assert same[0].rounds == 2
    assert apart[0].status == "repeated"


def test_F20_05_marks_move_items_next_time(vault: Path, model: FakeModel) -> None:
    first = _run(vault)
    text = _text(first)
    text = text.replace(
        f"- [ ] {KNOWN_BOX}｜**cache 的 set index**", f"- [x] {KNOWN_BOX}｜**cache 的 set index**"
    )
    text = text.replace(
        f"- [ ] {NOT_YET_BOX}｜**static 方法**", f"- [x] {NOT_YET_BOX}｜**static 方法**"
    )
    first.path.write_text(text, encoding="utf-8")

    second = _text(_run(vault, NOW + dt.timedelta(days=1)))
    known = _line(second, "cache 的 set index")
    assert known.startswith(f"- [ ] {NOT_YET_BOX}｜") and "你 2026-11-29 说会了" in known
    not_yet = _line(second, "static 方法")
    assert not_yet.startswith(f"- [ ] {KNOWN_BOX}｜") and "你说其实没懂" in not_yet

    third = _text(_run(vault, NOW + dt.timedelta(days=2)))  # 没再勾：照样记得
    assert "你 2026-11-29 说会了" in _line(third, "cache 的 set index")
    assert "你说其实没懂" in _line(third, "static 方法")

    add_chat(
        vault,
        conv("cache3", "又是缓存", day(2026, 12, 5), [("u", "set index 还是不懂"), ("a", "好")]),
    )
    fourth = _text(_run(vault, NOW + dt.timedelta(days=8)))
    again = _line(fourth, "cache 的 set index")
    assert again.startswith(f"- [ ] {KNOWN_BOX}｜") and "你上次说会了" in again


def test_F20_05_marks_parse_old_lines(tmp_path: Path) -> None:
    assert document_mod.read_marks(None, None) == {}
    marks = document_mod.read_marks(_list_file(tmp_path), dt.UTC)
    assert marks["a"] == Mark("known", dt.date(2026, 11, 29))
    assert marks["b"] == Mark("notyet")
    assert marks["c"] == Mark("known", dt.date(2026, 10, 1))
    assert marks["d"] == Mark("notyet")
    assert "e" not in marks


def _list_file(tmp_path: Path) -> Path:
    path = tmp_path / "list.md"
    path.write_text(
        "---\nschema: 1\nid: note-20261129-abcdef\ntype: note\ntitle: x\n"
        "created: 2026-11-29T02:00:00Z\nstatus: inbox\ntags: []\nsource: eia-study\n---\n\n"
        f"- [x] {KNOWN_BOX}｜**A** · 卡了 2 次\n"
        f"- [ ] {KNOWN_BOX}｜**B** · 卡了 2 次 · 你说其实没懂\n"
        f"- [ ] {NOT_YET_BOX}｜**C** · 2026-01-01 · 你 2026-10-01 说会了\n"
        f"- [X] {NOT_YET_BOX}｜**D** · 2026-01-01\n"
        f"- [ ] {NOT_YET_BOX}｜**E** · 2026-01-01\n",
        encoding="utf-8",
    )
    return path


# ---------- F20-06 文件格式 ----------


def test_F20_06_file_format_and_validate(vault: Path, model: FakeModel) -> None:
    result = _run(vault)
    assert result.path == vault / "profile" / "学习弱点 2026-11-29.md"
    meta = read_document(result.path).meta
    assert meta["type"] == "note" and meta["source"] == "eia-study"
    assert validate_vault(vault).errors == []
    text = _text(result)
    assert text.index("## CSC1003") < text.index("## CSC1002")  # 有反复卡住的课在前
    assert "3 个对话里 6 处" in text
    repeated = _section(text, "### 反复卡住")
    assert len(re.findall(r"^  - 「", repeated, flags=re.MULTILINE)) == document_mod.QUOTES
    assert "  - 卡在：" in repeated and "[[" in repeated
    java = _section(text, "## CSC1002")
    assert "让你懂的那句（AI 的解释）：「构造函数在 new」" in java
    second = _run(vault)
    assert second.path.name == "学习弱点 2026-11-29 2.md"


def test_F20_06_long_lists_are_cut(
    vault: Path, model: FakeModel, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(document_mod, "SHOWN", 1)
    text = _text(_run(vault))
    assert "- 还有 1 个" in _section(text, "## CSC1002")


def test_F20_06_other_course_last_and_profile_unaffected(vault: Path, model: FakeModel) -> None:
    add_chat(
        vault, conv("misc", "杂题", day(2026, 9, 1), [("u", "递归为什么会栈溢出"), ("a", "因为")])
    )
    text = _text(_run(vault))
    assert text.index("## 其他") > text.index("## CSC1002")
    from eia.profile.document import latest_profile

    assert latest_profile(vault) is None  # 清单不是 profile 类型，不会被当成画像


# ---------- F20-07 缓存、出错 ----------


def test_F20_07_unchanged_chats_are_not_sent_again(
    vault: Path, model: FakeModel, monkeypatch: pytest.MonkeyPatch
) -> None:
    _run(vault)
    sent = len(model.extract_prompts)
    plan = run_mod.plan_gaps(vault)
    assert plan.to_send == [] and "不用再发" in _cli(vault).output
    run_mod.run_gaps(vault, plan, now=NOW)
    assert len(model.extract_prompts) == sent
    monkeypatch.setattr(moments_mod, "PROMPT_VERSION", "study-test")
    assert len(run_mod.plan_gaps(vault).to_send) == 4


def test_F20_07_errors_write_nothing_and_resume(
    vault: Path, model: FakeModel, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(extract_mod, "BATCH_CHARS", 10)
    model.fail_on_extract = 3
    with pytest.raises(LLMError):
        _run(vault)
    assert _lists(vault) == []
    with database(vault) as conn:
        assert conn.execute("SELECT COUNT(*) FROM study_moments").fetchone()[0] >= 1
    model.fail_on_extract = None
    plan = run_mod.plan_gaps(vault)
    assert 0 < len(plan.to_send) < 4
    run_mod.run_gaps(vault, plan, now=NOW)
    assert len(_lists(vault)) == 1


def test_F20_07_garbled_reply_skips_chat(
    vault: Path, model: FakeModel, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(extract_mod, "BATCH_CHARS", 10)  # 每处一批：只有坏的那个对话跳过
    model.garble = "缓存问题"
    result = _run(vault)
    assert result.skipped == ["缓存问题"]
    assert "另有 1 个对话这次没认成" in _text(result)
    assert len(run_mod.plan_gaps(vault).to_send) == 1
