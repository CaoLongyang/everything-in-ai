"""试用页面 scripts/playground.py 的冒烟测试：安全检查和几个操作。"""

from __future__ import annotations

import importlib.util
import json
import threading
import urllib.error
import urllib.request
from collections.abc import Iterator
from http.server import ThreadingHTTPServer
from pathlib import Path
from types import ModuleType
from typing import Any

import pytest

from eia.schema.vault import init_vault

ROOT = Path(__file__).resolve().parent.parent


def _load() -> ModuleType:
    spec = importlib.util.spec_from_file_location("playground", ROOT / "scripts" / "playground.py")
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


playground = _load()


@pytest.fixture
def server(tmp_path: Path) -> Iterator[tuple[str, str, Path]]:
    vault = tmp_path / "vault"
    init_vault(vault)
    httpd = ThreadingHTTPServer(("127.0.0.1", 0), playground.make_handler("tok", 0, str(vault)))
    port = httpd.server_address[1]
    httpd.RequestHandlerClass = playground.make_handler("tok", port, str(vault))
    thread = threading.Thread(target=httpd.serve_forever, daemon=True)
    thread.start()
    yield f"http://127.0.0.1:{port}", "tok", vault
    httpd.shutdown()
    httpd.server_close()


def _post(base: str, payload: dict[str, Any], token: str | None, host: str | None = None) -> Any:
    headers = {"Content-Type": "application/json"}
    if token is not None:
        headers["X-Playground-Token"] = token
    if host is not None:
        headers["Host"] = host
    request = urllib.request.Request(
        base + "/api", data=json.dumps(payload).encode(), headers=headers, method="POST"
    )
    with urllib.request.urlopen(request, timeout=10) as response:
        return json.loads(response.read())


def test_page_is_served_with_token(server: tuple[str, str, Path]) -> None:
    base, _, vault = server
    with urllib.request.urlopen(base + "/", timeout=10) as response:
        html = response.read().decode("utf-8")
    assert 'const TOKEN = "tok"' in html and "__TOKEN__" not in html
    assert json.dumps(str(vault)) in html


@pytest.mark.parametrize(
    ("token", "host"), [(None, None), ("wrong", None), ("tok", "evil.example")]
)
def test_requests_without_token_or_from_other_hosts_are_refused(
    server: tuple[str, str, Path], token: str | None, host: str | None
) -> None:
    base, _, vault = server
    with pytest.raises(urllib.error.HTTPError) as info:
        _post(base, {"action": "init", "params": {"vault": str(vault / "x")}}, token, host)
    assert info.value.code == 403
    info.value.close()
    assert not (vault / "x").exists()


def test_actions(server: tuple[str, str, Path]) -> None:
    base, token, vault = server
    info = _post(base, {"action": "info", "params": {"vault": str(vault)}}, token)
    assert info["is_vault"] and "没有 llm 配置" in info["llm_error"]
    assert info["counts"] == {"chats": 0, "headlines": 0}

    checked = _post(base, {"action": "validate", "params": {"vault": str(vault)}}, token)
    assert checked["exit_code"] == 0 and checked["command"].startswith("eia validate")

    dump = _post(
        base, {"action": "chats_dump", "params": {"vault": str(vault), "only_me": True}}, token
    )
    assert dump["total"] == 0 and dump["records"] == []

    listed = _post(base, {"action": "headlines_list", "params": {"vault": str(vault)}}, token)
    assert not listed["classified"] and listed["groups"] == [
        {"direction": "", "weight": 0.0, "hidden": False, "items": []}
    ]
    assert listed["explore"] is None and listed["recent"] == []
    event = {"vault": str(vault), "key": "k1", "direction": "体育", "event": "like"}
    assert _post(base, {"action": "headlines_event", "params": event}, token) == {"ok": True}
    bad = {**event, "event": "clip"}  # 剪藏从文件现算，不能从试用台记
    assert (
        "没有这个动作" in _post(base, {"action": "headlines_event", "params": bad}, token)["error"]
    )
    listed = _post(base, {"action": "headlines_list", "params": {"vault": str(vault)}}, token)
    assert listed["recent"][0]["action"] == "like" and listed["recent"][0]["delta"] == 0.15
    clear = {"action": "headlines_events_clear", "params": {"vault": str(vault)}}
    assert _post(base, clear, token) == {"cleared": True}
    assert "请先填写" in _post(base, {"action": "validate", "params": {}}, token)["error"]
    assert "没有这个操作" in str(_bad(base, token))


def test_browse_files(server: tuple[str, str, Path]) -> None:
    base, token, vault = server
    note = vault / "notes" / "想法.md"
    note.write_text("---\ntitle: 我的想法\ntype: note\n---\n\n正文 **重点**\n", encoding="utf-8")
    (vault / "notes" / "坏的.md").write_bytes(b"no frontmatter\n")
    (vault / "secret.txt").write_text("不该被读到", encoding="utf-8")

    listed = _post(base, {"action": "files", "params": {"vault": str(vault)}}, token)["files"]
    by_path = {f["path"]: f for f in listed}
    assert by_path["notes/想法.md"]["title"] == "我的想法"
    assert by_path["notes/坏的.md"]["broken"] is True

    opened = _post(
        base, {"action": "file", "params": {"vault": str(vault), "path": "notes/想法.md"}}, token
    )
    assert opened["meta"]["title"] == "我的想法" and "**重点**" in opened["body"]
    broken = _post(
        base, {"action": "file", "params": {"vault": str(vault), "path": "notes/坏的.md"}}, token
    )
    assert broken["body"] == "no frontmatter\n" and "frontmatter" in broken["error"]

    outside = vault.parent / "outside.md"
    outside.write_text("---\ntitle: x\n---\n", encoding="utf-8")
    for path in ("../outside.md", str(outside), "secret.txt", "notes/没有.md"):
        result = _post(
            base, {"action": "file", "params": {"vault": str(vault), "path": path}}, token
        )
        assert result == {"error": "只能打开 vault 里的 .md 文件"}, path


def test_chat_viewer(server: tuple[str, str, Path]) -> None:
    import datetime as dt

    from eia.chat.importer import import_conversations
    from eia.chat.model import Conversation, Message

    base, token, vault = server
    t = dt.datetime(2026, 3, 1, 8, 0, tzinfo=dt.UTC)
    messages = (
        Message("user", t, "你好"),
        Message("assistant", t + dt.timedelta(minutes=1), "你好！", thinking="打个招呼"),
    )
    conversation = Conversation("claude", "c1", "打招呼", t, t, None, messages, thinking=True)
    import_conversations(vault, [conversation])

    listed = _post(base, {"action": "conversations", "params": {"vault": str(vault)}}, token)
    [item] = listed["conversations"]
    assert item["title"] == "打招呼" and item["platform"] == "claude" and item["messages"] == 2

    opened = _post(
        base,
        {"action": "conversation", "params": {"vault": str(vault), "path": item["path"]}},
        token,
    )
    assert [(m["role"], m["text"], m["thinking"]) for m in opened["messages"]] == [
        ("user", "你好", ""),
        ("assistant", "你好！", "打个招呼"),
    ]
    assert opened["messages"][0]["time"] is not None

    (vault / "chats" / "claude" / "坏.md").write_text(
        "---\ntype: chat\n---\n无标记\n", encoding="utf-8"
    )
    broken = _post(
        base,
        {"action": "conversation", "params": {"vault": str(vault), "path": "chats/claude/坏.md"}},
        token,
    )
    assert "这个对话读不了" in broken["error"]
    escape = _post(
        base, {"action": "conversation", "params": {"vault": str(vault), "path": "../x.md"}}, token
    )
    assert escape == {"error": "只能打开 vault 里的 .md 文件"}


def test_replace_section_keeps_everything_else() -> None:
    text = "# 注释\nschema: 1\nllm:\n  provider: old\n  model: x\n\n# 下一段\ntimezone:\n"
    new = playground.replace_section(text, "llm", {"provider": "anthropic", "model": "m"})
    assert (
        new == "# 注释\nschema: 1\nllm:\n  provider: anthropic\n  model: m\n\n# 下一段\ntimezone:\n"
    )
    assert (
        playground.replace_section(text, "llm", None)
        == "# 注释\nschema: 1\n\n# 下一段\ntimezone:\n"
    )
    appended = playground.replace_section("schema: 1\n", "headlines", {"min_sources": 3})
    assert appended == "schema: 1\n\nheadlines:\n  min_sources: 3\n"
    # 注释里的 "# llm:" 不算
    assert playground.replace_section("# llm:\n", "llm", None) == "# llm:\n"


def test_F15_07_settings_form_saves_every_source_kind(server: tuple[str, str, Path]) -> None:
    from eia.headlines.config import load_headlines_config
    from eia.llm.config import load_llm_config

    base, token, vault = server
    got = _post(base, {"action": "config_get", "params": {"vault": str(vault)}}, token)
    assert got["llm"] is None and got["headlines"] is None
    assert got["current_feeds"] == [] and got["env_names"] == []
    catalog = {g["name"]: g["sources"] for g in got["catalog"]}
    assert len(catalog["国际新闻"]) == 13 and all(
        not s["error"] for g in catalog.values() for s in g
    )
    assert got["check"]["llm"]["ok"] is False
    picked = [
        *[s["src"] for s in catalog["国际新闻"][:3]],
        next(s["src"] for s in catalog["中文热榜"] if s["src"]["platform"] == "zhihu"),
        next(s["src"] for s in catalog["科技"] if s["kind"] == "hackernews"),
        {"type": "google_news", "query": "Malaysia car", "lang": "en", "country": "MY", "x": 1},
    ]

    form = {
        "vault": str(vault),
        "llm": {
            "enabled": True,
            "provider": "openai_compatible",
            "model": "deepseek-v4-flash",
            "api_base": "https://api.deepseek.com",
            "api_key_env": "EIA_PLAY_KEY",
            "embed": {"enabled": True, "model": "bge-m3", "api_base": ""},
        },
        "headlines": {
            "enabled": True,
            "min_sources": "4",
            "window_hours": "24",
            "similarity": "",
            "cluster": "embed",
            "feeds": picked,
            "interest_search": {"enabled": True, "lang": "zh-CN", "country": "my"},
        },
    }
    saved = _post(base, {"action": "config_save_form", "params": form}, token)
    assert saved["saved"] and saved["check"]["headlines"] == {"ok": True}
    assert saved["check"]["llm"]["text_key_missing"] is True
    text = (vault / "config.yaml").read_text(encoding="utf-8")
    assert "# everything-in-ai vault 配置" in text  # 模板注释还在
    assert (vault / ".eia" / "config.yaml.bak").is_file()
    config = load_headlines_config(vault)
    assert config.min_sources == 4 and len(config.feeds) == 6 and config.similarity == 0.68
    assert [f.kind for f in config.feeds][3:] == ["hotlist", "hackernews", "google_news"]
    assert config.interest_search is not None and config.interest_search.country == "MY"
    assert "x: 1" not in text  # 不认识的键不写进配置
    again = _post(base, {"action": "config_get", "params": {"vault": str(vault)}}, token)
    assert [f["name"] for f in again["current_feeds"]][3:5] == ["知乎热榜", "Hacker News"]

    key = _post(
        base,
        {
            "action": "env_set_key",
            "params": {"vault": str(vault), "name": "EIA_PLAY_KEY", "value": "sk-x"},
        },
        token,
    )
    assert key == {"saved": True, "env_names": ["EIA_PLAY_KEY"], "gitignored": True}
    assert "sk-x" not in json.dumps(key)
    llm_config = load_llm_config(vault, environ={})
    assert llm_config.text.api_key == "sk-x"
    assert llm_config.embed is not None and llm_config.embed.api_base == "http://127.0.0.1:11434/v1"

    again = _post(
        base,
        {
            "action": "env_set_key",
            "params": {"vault": str(vault), "name": "EIA_PLAY_KEY", "value": "sk-y"},
        },
        token,
    )
    assert again["saved"]
    assert (vault / ".env").read_text(encoding="utf-8").count("EIA_PLAY_KEY=") == 1

    off = {**form, "llm": {"enabled": False}, "headlines": {"enabled": False}}
    _post(base, {"action": "config_save_form", "params": off}, token)
    text = (vault / "config.yaml").read_text(encoding="utf-8")
    assert "\nllm:" not in text and "\nheadlines:" not in text


@pytest.mark.parametrize(
    ("name", "value", "error"),
    [("BAD NAME", "x", "只能用字母"), ("OK", "", "不能为空"), ("OK", "a\nb", "换行")],
)
def test_env_key_validation(
    server: tuple[str, str, Path], name: str, value: str, error: str
) -> None:
    base, token, vault = server
    result = _post(
        base,
        {"action": "env_set_key", "params": {"vault": str(vault), "name": name, "value": value}},
        token,
    )
    assert error in result["error"]


def test_raw_config_save_rejects_broken_yaml(server: tuple[str, str, Path]) -> None:
    base, token, vault = server
    before = (vault / "config.yaml").read_bytes()
    for text, error in (("llm: [oops", "不是合法的 YAML"), ("- a\n- b\n", "最外层")):
        result = _post(
            base,
            {"action": "config_save_raw", "params": {"vault": str(vault), "text": text}},
            token,
        )
        assert error in result["error"]
        assert (vault / "config.yaml").read_bytes() == before
    ok = _post(
        base,
        {"action": "config_save_raw", "params": {"vault": str(vault), "text": "schema: 1\n"}},
        token,
    )
    assert ok["saved"] and (vault / "config.yaml").read_text(encoding="utf-8") == "schema: 1\n"


def _bad(base: str, token: str) -> str:
    try:
        _post(base, {"action": "rm_rf"}, token)
    except urllib.error.HTTPError as exc:
        with exc:
            return exc.read().decode("utf-8")
    return ""


def test_interest_actions(server: tuple[str, str, Path]) -> None:
    from eia.interests.config import load_interests
    from eia.interests.feedback import read_feedback

    base, token, vault = server
    got = _post(base, {"action": "interests_layers_get", "params": {"vault": str(vault)}}, token)
    assert not got["layered"] and len(got["directions"]) == 21  # 固定的大方向，全部没选
    assert not any(d["checked"] for d in got["directions"])
    directions = [
        {"name": "科技", "topics": [{"name": "芯片", "description": "半导体", "exclude": "手机"}]},
        {"name": "理财", "topics": []},  # 只选方向
        {"name": "", "topics": [{"name": "没名字的方向"}]},
    ]
    saved = _post(
        base,
        {
            "action": "interests_layers_save",
            "params": {"vault": str(vault), "directions": directions},
        },
        token,
    )
    assert saved == {"directions": 2, "topics": 1}
    assert [(i.direction, i.name, i.topic) for i in load_interests(vault)] == [
        ("科技", "芯片", True),
        ("理财", "理财", False),
    ]
    again = _post(base, {"action": "interests_layers_get", "params": {"vault": str(vault)}}, token)
    tech = next(d for d in again["directions"] if d["name"] == "科技")
    assert again["layered"] and tech["checked"] and tech["topics"][0]["checked"]
    none = _post(
        base,
        {"action": "interests_layers_save", "params": {"vault": str(vault), "directions": []}},
        token,
    )
    assert none == {"directions": 0, "topics": 0}  # 只用画像里的兴趣时，自己的清单可以是空的

    rated = _post(
        base,
        {
            "action": "digest_rate",
            "params": {
                "vault": str(vault),
                "url": "https://a/1",
                "title": "T",
                "relevant": False,
                "stars": "2",
                "why": "不看",
            },
        },
        token,
    )
    assert rated == {"saved": True, "title": "T"}
    [record] = read_feedback(vault)
    assert record.relevant is False and record.stars == 2 and record.why == "不看"
    empty = _post(
        base,
        {"action": "digest_rate", "params": {"vault": str(vault), "url": "https://a/2"}},
        token,
    )
    assert "至少要选" in empty["error"]
    picks = _post(base, {"action": "digest_picks", "params": {"vault": str(vault)}}, token)
    assert "error" in picks  # 没有配置向量模型


def test_conversation_shows_where_my_words_came_from(server: tuple[str, str, Path]) -> None:
    import datetime as dt

    from eia.chat.importer import import_conversations
    from eia.chat.model import Conversation, Message

    base, token, vault = server
    t = dt.datetime(2026, 3, 1, 8, 0, tzinfo=dt.UTC)
    reply = "这是 AI 之前说的一整句话，长度超过二十个字，用来测试贴回。"
    messages = (
        Message("user", t, "问一个问题"),
        Message("assistant", t + dt.timedelta(minutes=1), reply),
        Message("user", t + dt.timedelta(minutes=2), f"我没懂：\n\n{reply}"),
    )
    import_conversations(vault, [Conversation("chatgpt", "p1", "贴回", t, t, None, messages)])
    [item] = _post(base, {"action": "conversations", "params": {"vault": str(vault)}}, token)[
        "conversations"
    ]
    opened = _post(
        base,
        {"action": "conversation", "params": {"vault": str(vault), "path": item["path"]}},
        token,
    )
    parts = [m["parts"] for m in opened["messages"]]
    assert parts[1] is None  # AI 的消息没有分段
    assert [p["source"] for p in parts[2]] == ["own", "ai"] and parts[2][1]["text"] == reply

    dump = _post(
        base, {"action": "chats_dump", "params": {"vault": str(vault), "own_only": True}}, token
    )
    assert "--own-only" in dump["command"]
    assert [r["text"] for r in dump["records"]] == ["问一个问题", "我没懂："]


def test_profile_pages(server: tuple[str, str, Path]) -> None:
    base, token, vault = server
    assert _post(base, {"action": "profiles", "params": {"vault": str(vault)}}, token) == {
        "profiles": []
    }
    (vault / "profile").mkdir(exist_ok=True)
    for name, created, labels_line in (
        ("旧.md", "2026-11-25T00:00:00Z", "# 你：甲 · 乙"),
        ("新.md", "2026-11-26T00:00:00Z", "**一句话的你：** 丙 · 丁 · 戊"),
    ):
        (vault / "profile" / name).write_text(
            f"---\ntype: profile\ntitle: {name[0]}\ncreated: {created}\nperiod: x ~ y\nchats: 3\n"
            f"---\n\n{labels_line}\n\n- [ ] 要点[^1]\n\n## 证据\n\n"
            "[^1]: 把握高 · 1 个对话：「原话」\n",
            encoding="utf-8",
        )
    (vault / "profile" / "不是画像.md").write_text("---\ntype: note\n---\n", encoding="utf-8")
    listed = _post(base, {"action": "profiles", "params": {"vault": str(vault)}}, token)
    assert [(p["title"], p["labels"]) for p in listed["profiles"]] == [
        ("新", ["丙", "丁", "戊"]),
        ("旧", ["甲", "乙"]),
    ]
    info = _post(base, {"action": "info", "params": {"vault": str(vault)}}, token)
    assert info["profile"]["title"] == "新"

    opened = _post(
        base, {"action": "profile", "params": {"vault": str(vault), "path": "profile/新.md"}}, token
    )
    assert "[^1]: 把握高" in opened["body"] and opened["meta"]["chats"] == "3"
    for bad in ("chats/x.md", "../x.md", "profile/../config.yaml"):
        refused = _post(
            base, {"action": "profile", "params": {"vault": str(vault), "path": bad}}, token
        )
        assert refused == {"error": "只能打开 profile/ 里的画像"}

    plan = _post(base, {"action": "profile_plan", "params": {"vault": str(vault)}}, token)
    assert plan["command"].startswith("eia profile run") and "--yes" not in plan["command"]
    assert plan["exit_code"] == 1  # 测试 vault 里没有对话


def test_tools(server: tuple[str, str, Path]) -> None:
    base, token, vault = server
    status = _post(base, {"action": "db_status", "params": {"vault": str(vault)}}, token)
    assert status["exit_code"] == 0 and "表结构版本" in status["stdout"]
    rebuilt = _post(base, {"action": "db_rebuild", "params": {"vault": str(vault)}}, token)
    assert rebuilt["exit_code"] == 0 and rebuilt["command"].endswith("--yes")
    clip = _post(base, {"action": "clip_template", "params": {"vault": str(vault)}}, token)
    assert clip["exit_code"] == 0 and (vault / "eia-clipper.json").is_file()


def test_busy_port_falls_back_to_another() -> None:
    from http.server import ThreadingHTTPServer as Server

    taken = Server(("127.0.0.1", 0), playground.make_handler("tok", 0, ""))
    busy = taken.server_address[1]
    try:
        server = playground.bind("tok", busy, "")
        try:
            assert server.server_address[1] != busy
        finally:
            server.server_close()
    finally:
        taken.server_close()


def test_profile_ask_actions(server: tuple[str, str, Path]) -> None:
    base, token, vault = server
    plan = _post(base, {"action": "profile_ask_plan", "params": {"vault": str(vault)}}, token)
    assert plan["command"].startswith("eia profile ask") and "--yes" not in plan["command"]
    assert plan["exit_code"] == 1 and "还没有画像" in plan["stderr"] + plan["stdout"]


def test_F18_34_chat_actions_share_the_terminal_code(server: tuple[str, str, Path]) -> None:
    """网页的聊聊和 eia profile chat 用同一个 ChatSession；没有画像时说清楚，不发东西。"""
    base, token, vault = server
    plan = _post(base, {"action": "chat_plan", "params": {"vault": str(vault)}}, token)
    assert "还没有画像" in plan["error"]
    params = {"vault": str(vault), "session": "x"}
    gone = _post(base, {"action": "chat_answer", "params": params}, token)
    assert "已经结束" in gone["error"]
    page = urllib.request.urlopen(base + "/").read().decode("utf-8")
    assert 'id="chatBox"' in page and 'data-say="先到这"' in page
