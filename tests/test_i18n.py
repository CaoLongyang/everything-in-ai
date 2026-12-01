"""英文界面（docs/specs/i18n.md，F27）：翻译齐全、按知识库定语言、切换写进配置。"""

from __future__ import annotations

import importlib.util
import json
import re
from pathlib import Path
from types import ModuleType
from typing import Any

import pytest
from click.testing import CliRunner

from eia import i18n
from eia.app import server
from eia.cli import main
from eia.i18n import tr
from eia.schema.vault import init_vault

ROOT = Path(__file__).resolve().parent.parent
CJK = re.compile(r"[一-鿿　-〿＀-￯]")  # 汉字和中文标点
# 网页脚本里故意不翻的中文：和 Python、知识库内容比对的数据，和切换按钮上的「中文」
ALLOWED_IN_SCRIPT = {
    '"新进展"',
    '"## 证据"',
    r"/^(?:\*\*一句话的你：\*\*|# 你：)\s*(.*)$/m",
    '"目录"',
    '"证据"',
    "/给 AI/",
    '"画像"',
    '"自己加"',
    "/[㐀-鿿]/",
    '"推荐"',
    '"中文"',
    # 拆知识库内容（画像、大事文件）用的中文标点；搜索结果用【】标出命中的词
    'split("：")',
    'rest.join("：").split("；")',
    "|（)/",
    "/【/g",
    "/】/g",
}


def _keys_module() -> ModuleType:
    spec = importlib.util.spec_from_file_location("i18n_keys", ROOT / "scripts" / "i18n_keys.py")
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _en_vault(tmp_path: Path) -> Path:
    root = tmp_path / "vault"
    init_vault(root)
    config = root / "config.yaml"
    config.write_text(config.read_text(encoding="utf-8") + "\nlanguage: en\n", encoding="utf-8")
    return root


def test_F27_02_every_key_has_english() -> None:
    keys_mod = _keys_module()
    keys = keys_mod.all_keys()
    en = json.loads((ROOT / "src" / "eia" / "i18n" / "en.json").read_text(encoding="utf-8"))
    missing = [f"{k!r} ({keys[k][0]})" for k in keys if k not in en]
    assert not missing, "en.json 缺这些（scripts/i18n_keys.py --stub 列出来）：\n" + "\n".join(
        missing
    )
    extra = [k for k in en if k not in keys]
    assert not extra, f"en.json 里没人用的：{extra}"
    wrong = [k for k, v in en.items() if keys_mod.placeholders(k) != keys_mod.placeholders(v)]
    assert not wrong, f"占位符对不上：{wrong}"
    assert not [v for v in en.values() if CJK.search(v)], "英文里不该有中文"


def test_F27_02_page_script_has_no_bare_chinese() -> None:
    keys_mod = _keys_module()
    html = (ROOT / "src" / "eia" / "app" / "page.html").read_text(encoding="utf-8")
    leaks = list(keys_mod.script_leaks(html, ALLOWED_IN_SCRIPT))
    assert not leaks, "网页脚本里没包进 tr() 的中文：\n" + "\n".join(leaks)
    # trRe 比对的是命令输出：钥匙必须是 Python 里真有的那句
    python = keys_mod.python_keys()
    for key in re.findall(r"\btrRe\(\s*(\"(?:[^\"\\]|\\.)*\")", html):
        assert json.loads(key) in python, key


def test_F27_03_default_is_chinese(tmp_path: Path) -> None:
    root = tmp_path / "vault"
    init_vault(root)
    assert i18n.of_vault(root) == "zh"  # 老知识库没写 language
    assert i18n.of_vault(tmp_path / "nope") is None
    assert tr("已创建  {name}", name="x") == "已创建  x"
    result = CliRunner().invoke(main, ["validate", str(root)])
    assert "检查了" in result.output


def test_F27_01_command_output_follows_vault(tmp_path: Path) -> None:
    root = _en_vault(tmp_path)
    runner = CliRunner()
    for args in (
        ["validate", str(root)],
        ["chats", "stats", "--vault", str(root)],
        ["headlines", "check", "--vault", str(root)],
        ["llm", "show", "--vault", str(root)],
        ["db", "status", "--vault", str(root)],
    ):
        result = runner.invoke(main, args)
        text = result.output + (str(result.exception) if result.exception else "")
        assert text.strip(), args
        assert not CJK.search(text), (args, text)


def test_F27_01_env_language_without_vault(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("EIA_LANG", "en-US")
    result = CliRunner().invoke(main, ["init", str(tmp_path / "new")])
    assert "Created" in result.output and not CJK.search(result.output.replace("new", ""))
    assert i18n.of_vault(tmp_path / "new") == "en"  # 新知识库记下英文


def test_F27_01_page_gets_catalog_and_language(tmp_path: Path) -> None:
    root = _en_vault(tmp_path)
    handler: Any = server.make_handler("tok", 0, str(root))
    html = server.PAGE.read_text(encoding="utf-8")
    assert "__EN__" in html and "__LANGUAGE__" in html
    assert handler is not None
    # 服务器按请求头的语言回话
    i18n.use("en")
    assert server.action_set_language({"language": "en", "vault": ""}) == {
        "language": "en",
        "saved": False,
    }
    with pytest.raises(ValueError, match="Only zh and en"):
        server.action_set_language({"language": "fr"})


def test_F27_04_switch_writes_config(tmp_path: Path) -> None:
    root = tmp_path / "vault"
    init_vault(root)
    config = root / "config.yaml"
    before = config.read_text(encoding="utf-8")
    result = server.action_set_language({"language": "en", "vault": str(root)})
    assert result == {"language": "en", "saved": True}
    after = config.read_text(encoding="utf-8")
    assert after.startswith(before.rstrip("\n"))  # 注释和原来的内容都在
    assert i18n.of_vault(root) == "en"
    assert (root / ".eia" / "config.yaml.bak").read_text(encoding="utf-8") == before
    server.action_set_language({"language": "zh", "vault": str(root)})
    assert i18n.of_vault(root) == "zh"
    assert config.read_text(encoding="utf-8").count("language:") == 1


def test_F27_04_new_vault_remembers_language(tmp_path: Path) -> None:
    i18n.use("en")
    result = server.action_setup_vault({"path": str(tmp_path / "v")})
    assert result["created"]
    assert i18n.of_vault(tmp_path / "v") == "en"
    state = server.action_setup_state({"vault": str(tmp_path / "v")})
    assert state["language"] == "en"
    assert state["presets"][0]["note"] == "Cheap, great at Chinese (recommended)"
