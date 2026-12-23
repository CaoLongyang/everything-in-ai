"""F26-01 至 F26-09：一行安装、网页里的「开始使用」（docs/specs/onboarding.md）。"""

from __future__ import annotations

import io
import json
import os
import shutil
import subprocess
import sys
import threading
import urllib.error
import urllib.request
import zipfile
from collections.abc import Iterator
from http.server import ThreadingHTTPServer
from pathlib import Path
from typing import Any

import pytest
import yaml

from eia.app import server, setup, shortcut
from eia.headlines.catalog import load_catalog
from eia.headlines.config import load_headlines_config
from eia.headlines.regions import REGION_BY_CODE, guess_region
from eia.llm.config import load_llm_config
from eia.schema.validate import validate_vault
from eia.schema.vault import CONFIG_NAME, init_vault

ROOT = Path(__file__).resolve().parents[2]
KEY = "sk-test-0123456789abcdef"


@pytest.fixture
def vault(tmp_path: Path) -> Path:
    return Path(setup.open_vault(str(tmp_path / "eia-vault")).path)


def _config(root: Path) -> dict[str, Any]:
    data = yaml.safe_load((root / CONFIG_NAME).read_text(encoding="utf-8"))
    assert isinstance(data, dict)
    return data


# ---------- F26-01 网页只在本机、网页文件随包安装 ----------


@pytest.fixture
def running(tmp_path: Path) -> Iterator[tuple[str, Path]]:
    root = tmp_path / "v"
    init_vault(root)
    httpd = ThreadingHTTPServer(("127.0.0.1", 0), server.make_handler("tok", 0, str(root)))
    port = httpd.server_address[1]
    httpd.RequestHandlerClass = server.make_handler("tok", port, str(root))
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{port}", root
    httpd.shutdown()
    httpd.server_close()


def _post(url: str, body: bytes, token: str | None, kind: str = "application/json") -> Any:
    headers = {"Content-Type": kind}
    if token is not None:
        headers["X-Playground-Token"] = token
    request = urllib.request.Request(url, data=body, headers=headers, method="POST")
    with urllib.request.urlopen(request, timeout=30) as response:
        return json.loads(response.read())


def test_F26_01_local_only_and_page_is_packaged(
    running: tuple[str, Path], monkeypatch: pytest.MonkeyPatch
) -> None:
    base, root = running
    assert server.PAGE.parent == Path(server.__file__).parent  # 不依赖 scripts/
    assert server.PAGE.name == "page.html" and server.PAGE.is_file()
    pyproject = (ROOT / "pyproject.toml").read_text(encoding="utf-8")
    assert '"eia.app" = ["page.html"]' in pyproject
    with urllib.request.urlopen(base + "/", timeout=10) as response:
        assert "开始使用" in response.read().decode("utf-8")
    with pytest.raises(urllib.error.HTTPError) as info:  # 没有令牌：上传也不收
        _post(base + "/upload?name=a.zip", b"x", None, "application/zip")
    assert info.value.code == 403
    info.value.close()

    seen: list[tuple[str, int]] = []

    class Fake:
        server_address = ("127.0.0.1", 9)

        def __init__(self, address: tuple[str, int], handler: Any) -> None:
            seen.append(address)

    monkeypatch.setattr(server, "LocalServer", Fake)
    server.bind("t", 8765, str(root))
    assert seen and all(host == "127.0.0.1" for host, _ in seen)


# ---------- F26-02 全部跳过 ----------


def test_F26_02_skip_everything(tmp_path: Path) -> None:
    home = tmp_path / "home"
    (home / "Documents").mkdir(parents=True)
    assert setup.default_vault(home) == home / "Documents" / "eia-vault"
    assert setup.default_vault(tmp_path / "nohome") == tmp_path / "nohome" / "eia-vault"
    first = setup.open_vault(f'"{home / "Documents" / "eia-vault"}"')  # 粘贴时带了引号也行
    assert first.created
    root = Path(first.path)
    zone = setup.guess_timezone(environ={"TZ": "Asia/Kolkata"})
    setup.set_timezone(root, zone)
    assert _config(root)["timezone"] == "Asia/Kolkata"
    assert "# 文件名里的日期按这个时区计算" in (root / CONFIG_NAME).read_text(encoding="utf-8")
    assert not validate_vault(root).errors
    assert not setup.open_vault(str(root)).created  # 再选一次：直接用
    with pytest.raises(setup.SetupError, match="不认识"):
        setup.set_timezone(root, "Mars/Base")
    with pytest.raises(setup.SetupError, match="填一个文件夹"):
        setup.open_vault("  ")
    (tmp_path / "file.txt").write_text("x", encoding="utf-8")
    with pytest.raises(setup.SetupError, match="是一个文件"):
        setup.open_vault(str(tmp_path / "file.txt"))
    listed = setup.list_folder(str(home))
    assert listed["folders"] == [
        {"name": "Documents", "path": str(home / "Documents"), "vault": False}
    ]
    assert setup.list_folder(str(home / "Documents"))["folders"][0]["vault"]


def test_F26_02_timezone_guess() -> None:
    assert setup.guess_timezone(environ={"TZ": "Europe/Berlin"}) == "Europe/Berlin"
    assert (
        setup.guess_timezone(
            environ={}, localtime=Path("/nope"), windows_name=lambda: "China Standard Time"
        )
        == "Asia/Shanghai"
    )
    guessed = setup.guess_timezone(environ={}, localtime=Path("/nope"), windows_name=lambda: "?")
    assert guessed in setup.COMMON_ZONES
    assert "Asia/Shanghai" in setup.timezones()


# ---------- F26-03 AI 服务和 key ----------


def test_F26_03_deepseek_key_only_in_env(vault: Path, capsys: pytest.CaptureFixture[str]) -> None:
    text = (vault / CONFIG_NAME).read_text(encoding="utf-8")
    (vault / CONFIG_NAME).write_text(text + "\n# 我自己的注释\nmine: 1\n", encoding="utf-8")
    result = setup.save_ai(vault, "deepseek", key=KEY)
    assert result == {"llm": True, "key_env": "DEEPSEEK_API_KEY", "has_key": True}
    config = load_llm_config(vault)
    assert config.text.model == "deepseek-v4-flash" and config.text.api_base
    raw = (vault / CONFIG_NAME).read_text(encoding="utf-8")
    assert KEY not in raw and "# 我自己的注释" in raw and _config(vault)["mine"] == 1
    assert KEY in (vault / ".env").read_text(encoding="utf-8")
    assert (vault / ".eia" / "config.yaml.bak").is_file()
    assert KEY not in json.dumps(result) and KEY not in capsys.readouterr().out

    setup.save_embed(vault, True)
    setup.save_ai(vault, "deepseek", key="sk-new-key")  # 再配一次：换 key，embed 保留
    env = (vault / ".env").read_text(encoding="utf-8")
    assert env.count("DEEPSEEK_API_KEY=") == 1 and "sk-new-key" in env
    assert _config(vault)["llm"]["embed"]["model"] == "bge-m3"

    with pytest.raises(setup.SetupError, match="模型名"):
        setup.save_ai(vault, "openai")
    with pytest.raises(setup.SetupError, match="没有这个选项"):
        setup.save_ai(vault, "nope")
    with pytest.raises(setup.SetupError, match="不用 key"):
        setup.save_ai(vault, "ollama", model="qwen3:8b", key="x")
    with pytest.raises(setup.SetupError, match="换行"):
        setup.write_env_key(vault, "A_KEY", "a\nb")
    with pytest.raises(setup.SetupError, match="字母"):
        setup.write_env_key(vault, "bad name", "x")
    assert setup.save_ai(vault, "none") == {"llm": False}
    assert "llm" not in _config(vault)


def test_F26_03_web_action_hides_key(running: tuple[str, Path]) -> None:
    base, root = running
    payload = {
        "action": "setup_ai",
        "params": {"vault": str(root), "choice": "deepseek", "key": KEY},
    }
    reply = _post(base + "/api", json.dumps(payload).encode(), "tok")
    assert reply["has_key"] and KEY not in json.dumps(reply)
    state = _post(
        base + "/api",
        json.dumps({"action": "setup_state", "params": {"vault": str(root)}}).encode(),
        "tok",
    )
    assert state["vault"]["llm"] and KEY not in json.dumps(state)


# ---------- F26-04 向量模型 ----------


class FakeOllama:
    def __init__(self, models: list[str] | None, lines: list[dict[str, Any]] | None = None) -> None:
        self.models, self.lines = models, lines or []
        self.calls: list[str] = []

    def __call__(self, url: str, body: bytes | None, timeout: float) -> Any:
        self.calls.append(url)
        if self.models is None:
            raise urllib.error.URLError("refused")
        if url.endswith("/api/tags"):
            return io.BytesIO(json.dumps({"models": [{"name": m} for m in self.models]}).encode())
        return io.BytesIO(b"".join(json.dumps(x).encode() + b"\n" for x in self.lines))


def test_F26_04_three_ollama_cases(vault: Path) -> None:
    assert setup.ollama_status(FakeOllama(["bge-m3:latest"])).has_embed
    nothing = setup.ollama_status(FakeOllama(None))
    assert not nothing.running and not nothing.has_embed
    missing = FakeOllama(["qwen3:8b"])
    status = setup.ollama_status(missing)
    assert status.running and not status.has_embed
    assert all(c.endswith("/api/tags") for c in missing.calls)  # 只看，不下载

    with pytest.raises(setup.SetupError, match="先在上一步选一个 AI 服务"):
        setup.save_embed(vault, True)
    setup.save_ai(vault, "ollama", model="qwen3:8b")
    setup.save_news(vault, "")
    assert _config(vault)["headlines"]["cluster"] == "lexical"
    setup.save_embed(vault, True)
    data = _config(vault)
    assert data["llm"]["embed"]["model"] == "bge-m3" and data["headlines"]["cluster"] == "embed"
    setup.save_embed(vault, False)
    data = _config(vault)
    assert "embed" not in data["llm"] and data["headlines"]["cluster"] == "lexical"


def test_F26_04_pull_only_when_asked() -> None:
    fake = FakeOllama(
        [], [{"status": "pulling", "total": 100, "completed": 40}, {"status": "success"}]
    )
    assert setup.pull_progress().state in ("", "done", "failed")
    done = setup.start_pull(fake, wait=True)
    assert done.state == "done" and done.total == 100 and fake.calls[-1].endswith("/api/pull")
    failed = setup.start_pull(FakeOllama([], [{"error": "磁盘满了"}]), wait=True)
    assert failed.state == "failed" and "磁盘满了" in failed.message
    offline = setup.start_pull(FakeOllama(None), wait=True)
    assert offline.state == "failed" and "下载失败" in offline.message


# ---------- F26-05 地区和新闻源 ----------


def _post_action(base: str, action: str, params: dict[str, Any]) -> Any:
    body = json.dumps({"action": action, "params": params}).encode()
    return _post(base + "/api", body, "tok")


def test_F26_05_region_and_sources(vault: Path) -> None:
    assert guess_region("Asia/Shanghai").code == "CN"
    assert guess_region("Australia/Perth").code == "AU"
    assert guess_region("Africa/Nairobi").code == ""
    _, groups = load_catalog()
    keys = {g.name: {setup.short_key(s.config) for s in g.sources} for g in groups}
    my = set(setup.default_keys(REGION_BY_CODE["MY"]))
    for name in (*setup.DEFAULT_GROUPS, "马来西亚"):
        assert keys[name] <= my, name
    for name in ("基督教", "体育·足球", "跑步", "游戏", "财经", "开发者", "中文热榜", "新加坡"):
        assert not keys[name] & my, name  # 默认不开的组
    assert "hotlist:zhihu" in setup.default_keys(REGION_BY_CODE["CN"])
    saved = setup.save_news(vault, "MY", sorted(my)[:3] + ["https://not.in.catalog/rss"])
    assert saved["feeds"] == 3 and saved["country"] == "MY"
    section = _config(vault)["headlines"]
    section["min_sources"] = 4  # 页面不管的设置保留
    (vault / CONFIG_NAME).write_text(
        yaml.safe_dump({**_config(vault), "headlines": section}), encoding="utf-8"
    )
    setup.save_news(vault, "")
    after = _config(vault)["headlines"]
    assert after["min_sources"] == 4 and "country" not in after["interest_search"]
    with pytest.raises(setup.SetupError, match="没有这个地区"):
        setup.save_news(vault, "XX")
    with pytest.raises(setup.SetupError, match="至少选一个"):
        setup.save_news(vault, "MY", [])


def test_F26_05_new_vault_gets_default_sources(tmp_path: Path) -> None:
    created = server.ACTIONS["setup_vault"](
        {"path": str(tmp_path / "new"), "timezone": "Asia/Kuala_Lumpur"}
    )
    root = Path(created["path"])
    assert created["created"] and created["news"]["country"] == "MY"
    config = _config(root)
    assert config["timezone"] == "Asia/Kuala_Lumpur"
    _, groups = load_catalog()
    catalog = [s.config for g in groups for s in g.sources]
    assert all(feed in catalog for feed in config["headlines"]["feeds"])
    assert config["headlines"]["interest_search"]["country"] == "MY"
    load_headlines_config(root)  # 写出来的配置能用
    assert not validate_vault(root).errors

    # 已经有 headlines 段的：一个字不改（再选一次同一个知识库、时区没变）
    before = (root / CONFIG_NAME).read_bytes()
    again = server.ACTIONS["setup_vault"]({"path": str(root), "timezone": "Asia/Kuala_Lumpur"})
    assert not again["created"] and again["news"] is None
    assert (root / CONFIG_NAME).read_bytes() == before
    assert setup.apply_default_news(root) is None
    assert (root / CONFIG_NAME).read_bytes() == before

    # 已有知识库、没有 headlines 段：打开时不自动写，点了「用推荐的一组」才写
    old = tmp_path / "old"
    init_vault(old)
    server.ACTIONS["setup_vault"]({"path": str(old), "timezone": "Asia/Shanghai"})
    assert "headlines" not in _config(old) and _config(old)["timezone"] == "Asia/Shanghai"
    assert server.ACTIONS["sources_defaults"]({"vault": str(old)})["news"]["country"] == "CN"
    assert "hotlist:zhihu" in {setup.short_key(f) for f in _config(old)["headlines"]["feeds"]}


# ---------- F26-06 定时 ----------


def test_F26_06_schedule(running: tuple[str, Path], monkeypatch: pytest.MonkeyPatch) -> None:
    from eia.schedule import windows

    base, root = running
    calls: list[tuple[str, ...]] = []
    monkeypatch.setattr(windows, "supported", lambda: False)
    before = sorted(p.name for p in root.rglob("*"))
    body = json.dumps({"action": "setup_schedule", "params": {"vault": str(root)}}).encode()
    reply = _post(base + "/api", body, "tok")
    assert not reply["supported"] and "0 8 * * *" in reply["hint"]
    assert sorted(p.name for p in root.rglob("*")) == before  # 什么都没改

    monkeypatch.setattr(windows, "supported", lambda: True)
    monkeypatch.setattr(server, "run_cli", lambda *args: calls.append(args) or {"exit_code": 0})
    reply = _post(base + "/api", body, "tok")
    assert reply["supported"] and calls == [
        ("schedule", "install", "headlines", "--at", "08:00", "--vault", str(root))
    ]


# ---------- F26-07 导入：认出是哪家 ----------


def _zip(path: Path, files: dict[str, Any]) -> Path:
    with zipfile.ZipFile(path, "w") as archive:
        for name, data in files.items():
            archive.writestr(name, json.dumps(data, ensure_ascii=False))
    return path


def _upload(base: str, root: Path, path: Path) -> Any:
    query = f"name={path.name}&vault={urllib.request.quote(str(root))}"
    return _post(f"{base}/upload?{query}", path.read_bytes(), "tok", "application/zip")


def test_F26_07_detect_and_import(running: tuple[str, Path], tmp_path: Path) -> None:
    from tests.chat.conftest import claude_conversation, conversation

    chatgpt = _zip(tmp_path / "a.zip", {"conversations.json": [{"title": "t", "mapping": {}}]})
    claude = _zip(tmp_path / "b.zip", {"conversations.json": [{"uuid": "1", "chat_messages": []}]})
    gemini = _zip(tmp_path / "c.zip", {"0001_x.json": {"id": "1", "messages": []}})
    other = _zip(tmp_path / "d.zip", {"photo.json": {"a": 1}})
    (tmp_path / "e.zip").write_bytes(b"not a zip")
    assert [setup.detect_platform(p) for p in (chatgpt, claude, gemini, other)] == [
        "chatgpt",
        "claude",
        "gemini",
        None,
    ]
    assert setup.detect_platform(tmp_path / "e.zip") is None
    zips = setup.recent_zips(tmp_path)
    assert {z["name"] for z in zips} == {"a.zip", "b.zip", "c.zip", "d.zip", "e.zip"}
    assert setup.recent_zips(tmp_path / "missing") == []

    base, root = running
    before = sorted(p.name for p in root.rglob("*"))
    reply = _post_action(base, "setup_import", {"vault": str(root), "path": str(other)})
    assert "看不出" in reply["error"]
    assert sorted(p.name for p in root.rglob("*")) == before  # 认不出就不导入

    exports = tmp_path / "exports"
    exports.mkdir()
    gpt_chats = [
        conversation("g1", [("user", "虚构的问题一"), ("assistant", "回答")]),
        conversation("g2", [("user", "虚构的问题二"), ("assistant", "回答")]),
    ]
    gpt = _zip(exports / "chatgpt.zip", {"conversations.json": gpt_chats})
    claude_chats = [claude_conversation("k1", [("human", "你好"), ("assistant", "嗨")])]
    cla = _zip(exports / "claude.zip", {"conversations.json": claude_chats})
    # 连着拖两个包：各自有结果
    first, second = _upload(base, root, gpt), _upload(base, root, cla)
    assert first["platform"] == "ChatGPT" and (first["total"], first["created"]) == (2, 2)
    assert first["updated"] == 0 and first["skipped"] == 0
    assert second["platform"] == "Claude" and second["created"] == 1
    again = _upload(base, root, gpt)
    assert again["created"] == 0 and again["unchanged"] == 2  # 重复导入不重复
    assert len(list((root / "chats").rglob("*.md"))) == 3
    assert not list(root.rglob("*.zip"))  # 导出包没留在知识库里
    assert "zip" in _post(f"{base}/upload?name=a.txt", b"x", "tok", "text/plain")["error"]


# ---------- F26-11 开始使用 5 步 ----------


def test_F26_11_three_steps(tmp_path: Path) -> None:
    import re

    page = server.PAGE.read_text(encoding="utf-8")
    steps = re.search(r"const SETUP_STEPS = \[(.*?)\];", page)
    assert steps
    names = re.findall(r'tr\("([^"]+)"\)', steps.group(1))
    assert names == ["知识库放在哪", "导入对话", "试试搜索"]
    first_step = page[page.index("function setupVault") : page.index("async function setupImport")]
    assert "setupTz" in first_step  # 时区在第 1 步
    # 全部跳过：只做第 1 步（知识库 + 时区），其他都不配
    created = server.ACTIONS["setup_vault"](
        {"path": str(tmp_path / "skip"), "timezone": "Europe/Berlin"}
    )
    root = Path(created["path"])
    assert _config(root)["timezone"] == "Europe/Berlin"
    assert not validate_vault(root).errors


def test_F28_04_search_handoff_has_no_configuration_or_news_run() -> None:
    page = server.PAGE.read_text(encoding="utf-8")
    handoff = page[page.index("async function setupImport") : page.index("const loaded =")]
    assert 'tr("搜一句你说过的话")' in handoff
    assert 'showTab("find", "results")' in handoff
    assert 'api("headlines_run"' not in handoff
    assert 'api("llm_test"' not in handoff


def test_F28_05_today_has_search_and_sync_shortcuts() -> None:
    page = server.PAGE.read_text(encoding="utf-8")
    today = page[page.index('<div id="today">') : page.index('id="tab-me"')]
    assert 'id="todayFind"' in today
    assert 'id="todaySync"' in today
    assert '$("#todayFind").addEventListener("click", openArchiveSearch)' in page
    assert '$("#todaySync").addEventListener("click", openSyncOverview)' in page


# ---------- F26-14 选文件夹用系统的窗口 ----------


def test_F26_14_pick_folder(tmp_path: Path) -> None:
    def done(out: bytes, code: int = 0) -> Any:
        return lambda start: subprocess.CompletedProcess([start], code, out, b"")

    chosen = tmp_path / "我的知识库"
    assert setup.pick_folder("", done(str(chosen).encode("utf-8"))) == {"path": str(chosen)}
    assert setup.pick_folder("", done(b"")) == {"path": ""}  # 点了取消
    assert setup.pick_folder("", done(b"", 3)) == {"fallback": True}  # 没有 tkinter

    def broken(start: str) -> Any:
        raise OSError("没有图形界面")

    assert setup.pick_folder("", broken) == {"fallback": True}
    assert "-topmost" in setup.PICKER_SCRIPT and "askdirectory" in setup.PICKER_SCRIPT


# ---------- F26-15 只打开知识库里面的文件夹 ----------


def test_F26_15_open_only_inside_vault(vault: Path, tmp_path: Path) -> None:
    opened: list[list[str]] = []
    names = [f["name"] for f in setup.vault_folders(vault)]
    assert names[0] == "vault" and "chats" in names and "profile" in names
    assert setup.folder_path(vault, "vault") == vault.resolve()
    target = setup.folder_path(vault, "chats")
    assert target == (vault / "chats").resolve()
    setup.open_folder(target, opened.append)
    assert opened and opened[0][-1] == str(target)
    outside = tmp_path / "outside"
    outside.mkdir()
    for bad in (str(outside), "..", "../outside", "chats/../..", ""):
        with pytest.raises(setup.SetupError, match="只能打开知识库里面"):
            setup.folder_path(vault, bad)
    reply = server.ACTIONS["vault_folders"]({"vault": str(vault)})
    assert reply["path"] == str(vault)
    with pytest.raises(ValueError, match="只能打开知识库里面"):
        server.ACTIONS["open_folder"]({"vault": str(vault), "name": str(outside)})


# ---------- F26-08 安装脚本、桌面上的 eia ----------


def _sh(path: Path) -> str:
    """bash 里用的路径：Windows 的 Git Bash 要写成 /c/Users/...（PATH 用冒号分隔，不能有 C:）。"""
    text = path.as_posix()
    if sys.platform == "win32" and len(text) > 1 and text[1] == ":":
        return f"/{text[0].lower()}{text[2:]}"
    return text


def _fake(folder: Path, name: str, body: str) -> None:
    path = folder / name
    path.write_text("#!/bin/sh\n" + body + "\n", encoding="utf-8", newline="\n")
    path.chmod(0o755)


def _bash() -> str | None:
    """找 bash。Windows 上 System32 里的 bash.exe 是 WSL 的入口，要跳过它找 Git Bash。"""
    if sys.platform != "win32":
        return shutil.which("bash")
    git = shutil.which("git")
    # Git 装在 <Git>/cmd/git.exe 或 <Git>/mingw64/bin/git.exe；
    # bash 用 <Git>/usr/bin 里的，<Git>/bin 的那个会往 PATH 前面加东西，测试用的假 uv 就不灵了
    if git:
        for parent in Path(git).resolve().parents:
            candidate = parent / "usr" / "bin" / "bash.exe"
            if candidate.is_file():
                return str(candidate)
    found = shutil.which("bash")
    if found and "system32" not in found.lower():
        return found
    return None


def test_F26_08_install_sh_without_uv(tmp_path: Path) -> None:
    bash = _bash()
    assert bash, "测试要用 bash（Windows 上是 Git Bash）"
    bin_dir, home, log = tmp_path / "bin", tmp_path / "home", tmp_path / "log.txt"
    bin_dir.mkdir()
    home.mkdir()
    # curl 返回的「uv 安装脚本」会在 ~/.local/bin 里放一个假的 uv
    uv_body = (
        f'echo "uv $*" >> "{log.as_posix()}"\n'
        f'if [ "$1 $2" = "tool dir" ]; then echo "{_sh(tmp_path / "tools")}"; fi'
    )
    installer = (
        'mkdir -p "$HOME/.local/bin"\n'
        "cat > \"$HOME/.local/bin/uv\" <<'UV'\n#!/bin/sh\n" + uv_body + "\nUV\n"
        'chmod +x "$HOME/.local/bin/uv"'
    )
    _fake(bin_dir, "curl", f'echo "curl $*" >> "{log.as_posix()}"\ncat <<\'SH\'\n{installer}\nSH')
    (tmp_path / "tools").mkdir()
    _fake(tmp_path / "tools", "eia", f'echo "eia $*" >> "{log.as_posix()}"')
    env = {
        "HOME": _sh(home),
        "PATH": f"{_sh(bin_dir)}:/usr/bin:/bin",
        "EIA_PACKAGE": "pkg-for-test",
    }
    result = subprocess.run(
        [bash, (ROOT / "install.sh").as_posix()],
        capture_output=True,
        env={**os.environ, **env},
        check=False,
    )
    out = result.stdout.decode("utf-8")
    assert result.returncode == 0, out + result.stderr.decode("utf-8", errors="replace")
    steps = [line for line in out.splitlines() if line[:3] in ("1/4", "2/4", "3/4", "4/4")]
    assert [s[:3] for s in steps] == ["1/4", "2/4", "3/4", "4/4"]
    assert "没有 uv" in out
    calls = log.read_text(encoding="utf-8").splitlines()
    assert calls[0].startswith("curl ") and "astral.sh/uv/install.sh" in calls[0]
    assert calls[1] == "uv tool install --reinstall pkg-for-test"
    assert calls[-2:] == ["eia app --install-shortcut", "eia app"]


def test_F26_08_install_ps1_announces_each_step() -> None:
    text = (ROOT / "install.ps1").read_text(encoding="utf-8")
    lines = [line.strip() for line in text.splitlines()]
    commands = [
        "powershell -ExecutionPolicy ByPass",
        "uv tool install --reinstall $Package",
        "eia app --install-shortcut",
        "eia app",
    ]
    for command in commands:
        index = next(i for i, line in enumerate(lines) if line.startswith(command))
        before = [line for line in lines[:index] if line.startswith("Write-Host")]
        assert before, command
    assert "Get-Command uv" in text and "$env:EIA_PACKAGE" in text


@pytest.mark.parametrize("platform", ["win32", "darwin", "linux"])
def test_F26_08_shortcut(tmp_path: Path, platform: str) -> None:
    home = tmp_path / "home"
    (home / "Desktop").mkdir(parents=True)
    result = shortcut.install(
        home=home, platform=platform, appdata=str(home / "AppData"), command="/x/eia"
    )
    assert result.written and not result.skipped
    text = result.written[0].read_text(encoding="utf-8")
    assert '"/x/eia" app' in text and shortcut.MARK in text
    if platform == "win32":
        assert {p.name for p in result.written} == {"eia.cmd"} and len(result.written) == 2
    if platform == "linux":
        assert "Terminal=true" in text and result.hint
    again = shortcut.install(
        home=home, platform=platform, appdata=str(home / "AppData"), command="/x/eia"
    )
    assert again.written == result.written  # 自己放的可以更新
    other = result.written[0]
    other.write_text("别人的文件", encoding="utf-8")
    assert (
        other
        in shortcut.install(home=home, platform=platform, appdata=str(home / "AppData")).skipped
    )
    assert other.read_text(encoding="utf-8") == "别人的文件"


# ---------- F26-09 不再按作者的情况写死 ----------


def test_F26_09_no_author_specific_defaults(tmp_path: Path) -> None:
    from eia.interests import prompts as interest_prompts
    from eia.profile import prompts as profile_prompts
    from eia.schema.vault import CONFIG_TEMPLATE

    assert "country: MY" not in CONFIG_TEMPLATE and "channelnewsasia" not in CONFIG_TEMPLATE
    assert "马来西亚" not in interest_prompts.NAMING_SYSTEM
    assert "Malaysia" not in interest_prompts.NAMING_SYSTEM
    assert "不要假定TA是学生" in profile_prompts.PART_MEMORY_A
    assert "在工作的写职业" in profile_prompts.PART_AI

    root = tmp_path / "v"
    init_vault(root)
    feeds = [{"publisher": "BBC", "url": "https://feeds.bbci.co.uk/news/world/rss.xml"}]
    for zone, country in (("Asia/Shanghai", "CN"), ("Europe/London", "GB"), ("", "US")):
        data = {
            "timezone": zone or None,
            "headlines": {"feeds": feeds, "interest_search": {"enabled": True}},
        }
        (root / CONFIG_NAME).write_text(yaml.safe_dump(data), encoding="utf-8")
        search = load_headlines_config(root).interest_search
        assert search is not None and search.country == country
