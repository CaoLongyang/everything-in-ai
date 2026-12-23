"""eia 网页（src/eia/app/server.py）的每个操作都在小知识库上跑一遍：不报意外的错、返回能显示的结果。

会改系统的（登记定时任务、打开资源管理器、下载模型）都换成假的；不联网。
"""

from __future__ import annotations

import datetime as dt
import urllib.error
from pathlib import Path
from typing import Any

import pytest

from eia.app import server
from eia.chat.importer import import_conversations
from eia.chat.model import Conversation, Message
from eia.schema.vault import VaultError, init_vault

T = dt.datetime(2026, 11, 20, 8, 0, tzinfo=dt.UTC)


def test_F28_02_archive_counts_and_dates(tmp_path: Path) -> None:
    root = tmp_path / "archive"
    init_vault(root)
    params = {"vault": str(root)}
    overview = server.ACTIONS["archive_overview"]
    empty = overview(params)
    assert empty == {"total": 0, "platforms": {}, "first": None, "last": None}
    for n, platform in enumerate(("chatgpt", "claude", "chatgpt")):
        date = T + dt.timedelta(days=n)
        import_conversations(
            root,
            [
                Conversation(
                    platform,
                    str(n),
                    "虚构对话",
                    date,
                    date,
                    None,
                    (Message("user", date, "虚构原话"),),
                    True,
                )
            ],
        )
    assert overview(params) == {
        "total": 3,
        "platforms": {"chatgpt": 2, "claude": 1},
        "first": "2026-11-20",
        "last": "2026-11-22",
    }


# 要额外参数的操作：给一组合理的参数
EXTRA: dict[str, dict[str, Any]] = {
    "import": {"platform": "chatgpt", "path": "missing.zip", "dry_run": True},
    "chats_dump": {"only_me": True, "own_only": True, "q": "驾照"},
    "llm_ask": {"prompt": "你好"},
    "headlines_event": {"key": "k1", "direction": "汽车", "event": "open"},
    "headlines_seen": {"keys": [{"key": "k1", "direction": "汽车"}]},
    "headlines_split": {"key": "nope", "direction": "汽车"},
    "search": {"q": "驾照"},
    "file": {"path": "notes/想法.md"},
    "conversation": {"path": "chats/claude"},
    "profile": {"path": "profile/nope.md"},
    "chat_answer": {"session": "nope", "text": "你好"},
    "config_save_raw": {"text": "schema: 1\ntimezone: UTC\n"},
    "config_save_form": {
        "llm": {
            "enabled": True,
            "provider": "openai_compatible",
            "model": "m",
            "api_base": "http://127.0.0.1:1/v1",
            "no_thinking": True,
            "embed": {"enabled": True, "model": "bge-m3"},
        },
        "headlines": {
            "enabled": True,
            "feeds": [{"publisher": "BBC", "url": "https://feeds.bbci.co.uk/news/world/rss.xml"}],
            "interest_search": {"enabled": True, "country": "gb"},
        },
    },
    "env_set_key": {"name": "TEST_KEY", "value": "secret"},
    "set_language": {"language": "zh"},
    "interests_layers_save": {"directions": [{"name": "汽车", "topics": [{"name": "汽车生活"}]}]},
    "digest_set_min": {"value": 0.5},
    "digest_rate": {"url": "https://p.example/1", "title": "挑的", "relevant": True, "why": "好"},
    "setup_vault": {"path": "PLACEHOLDER", "timezone": "Asia/Shanghai"},
    "setup_timezone": {"timezone": "Asia/Shanghai"},
    "setup_ai": {"choice": "ollama", "model": "qwen3:8b"},
    "setup_embed": {"use": False},
    "sources_toggle": {"group": "科技", "on": True},
    "sources_region": {"region": "MY"},
    "sources_discover": {"url": "example.test"},
    "sources_add": {"url": "https://example.test/rss", "publisher": "例子"},
    "sources_dismiss": {"group": "跑步"},
    "setup_import": {"path": "missing.zip"},
}


def _chat() -> Conversation:
    messages = (
        Message("user", T, "考驾照要多久，汽车保险怎么买"),
        Message("assistant", T + dt.timedelta(minutes=1), "一般一两个月"),
    )
    return Conversation("claude", "c1", "买车问题", T, T, None, messages, True)


@pytest.fixture
def root(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    vault = tmp_path / "vault"
    init_vault(vault)
    import_conversations(vault, [_chat()])
    (vault / "notes" / "想法.md").write_text(
        "---\ntitle: 我的想法\ntype: note\n---\n\n正文\n", encoding="utf-8"
    )

    def offline(*_args: object, **_kwargs: object) -> None:
        raise urllib.error.URLError("测试里不联网")

    monkeypatch.setattr("urllib.request.urlopen", offline)
    monkeypatch.setattr("eia.app.setup.start_pull", lambda *a, **k: server_pull())
    return vault


def server_pull() -> Any:
    from eia.app.setup import Pull

    return Pull("running", 0, 0, "假的")


def _call(name: str, params: dict[str, Any]) -> dict[str, Any]:
    try:
        result = server.ACTIONS[name](params)
    except (ValueError, OSError, VaultError) as exc:  # 和网页一样：这些是给用户看的报错
        return {"error": str(exc)}
    assert isinstance(result, dict), name
    return result


def test_every_action_runs(root: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    recorded: list[tuple[str, ...]] = []
    real_cli = server.run_cli

    def cli(*args: str) -> dict[str, Any]:
        if args[0] == "schedule" and args[1] != "status":
            recorded.append(args)  # 不真的登记
            return {"exit_code": 0, "stdout": "", "stderr": "", "command": "", "seconds": 0}
        return real_cli(*args)

    monkeypatch.setattr(server, "run_cli", cli)
    EXTRA["setup_vault"]["path"] = str(tmp_path / "new-vault")
    # 会打开资源管理器、弹出系统窗口的，下面单独测
    skip = {"open_config", "open_folder", "setup_pick_folder"}
    results: dict[str, dict[str, Any]] = {}
    for name in sorted(server.ACTIONS):
        if name in skip:
            continue
        results[name] = _call(name, {"vault": str(root), **EXTRA.get(name, {})})
    assert results["info"]["is_vault"]
    chats = results["conversations"]["conversations"]
    assert len(chats) == 1
    shown = _call("conversation", {"vault": str(root), "path": chats[0]["path"]})
    assert "error" not in shown
    assert results["config_get"]["presets"][0]["id"] == "deepseek"
    assert results["setup_state"]["vault"]["chats"] == 1
    assert results["env_set_key"]["saved"]
    assert "secret" not in str(results["env_set_key"])
    assert {r[1] for r in recorded} <= {"install", "remove", "run"}
    first = _call("setup_state", {})  # 第一次打开：还没有知识库
    assert first["vault"] is None and first["default_vault"].endswith("eia-vault")
    # 没有填知识库时：每个操作都给出能看懂的报错，不崩
    for name in sorted(server.ACTIONS):
        if name in skip or name.startswith("setup_") or name == "exports":
            continue
        _call(name, {})


def test_open_config_uses_system_program(root: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    import os
    import subprocess

    launched: list[Any] = []
    monkeypatch.setattr(subprocess, "Popen", lambda args: launched.append(args))
    monkeypatch.setattr(os, "startfile", launched.append, raising=False)
    assert _call("open_config", {"vault": str(root)})["opened"].endswith("config.yaml")
    assert _call("open_config", {"vault": str(root), "reveal": True})["opened"]
    assert len(launched) == 2


def test_open_folder_and_picker_are_faked(root: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    from eia.app import setup

    opened: list[Path] = []
    monkeypatch.setattr(setup, "open_folder", lambda path: opened.append(path))
    assert _call("open_folder", {"vault": str(root), "name": "chats"})["opened"]
    assert opened == [(root / "chats").resolve()]
    assert "只能打开" in _call("open_folder", {"vault": str(root), "name": "/"})["error"]
    monkeypatch.setattr(setup, "_run_picker", lambda start: (_ for _ in ()).throw(OSError("x")))
    assert _call("setup_pick_folder", {"path": str(root)}) == {"fallback": True}
