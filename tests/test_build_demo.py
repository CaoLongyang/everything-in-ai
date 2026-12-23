"""scripts/build_demo.py：网上的演示能生成、数据是虚构的、不漏出本机路径；英文那份界面是英文（F27-07）。"""

from __future__ import annotations

import importlib.util
import json
import re
import sys
from pathlib import Path
from typing import Any

import pytest

from eia import llm

ROOT = Path(__file__).resolve().parent.parent
CJK = re.compile(r"[一-鿿　-〿＀-￯]")  # 汉字和中文标点


def _data(page: str) -> tuple[str, dict[str, Any]]:
    raw = re.search(r"const DATA = (\{.*?\});\n  const READONLY", page, re.S)
    assert raw is not None
    return raw.group(1), json.loads(raw.group(1).replace("<\\/", "</"))


@pytest.fixture(scope="module")
def pages(tmp_path_factory: pytest.TempPathFactory) -> tuple[Path, list[Path]]:
    original = llm.get_client  # 脚本会换成假的模型，测完换回来
    spec = importlib.util.spec_from_file_location("build_demo", ROOT / "scripts" / "build_demo.py")
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules["build_demo"] = module  # 脚本里有 dataclass，要能按模块名找到
    out = tmp_path_factory.mktemp("site") / "demo"
    try:
        spec.loader.exec_module(module)
        targets = module.build(out)
    finally:
        llm.get_client = original
        sys.modules.pop("build_demo", None)
    return out, targets


def test_build_demo(pages: tuple[Path, list[Path]]) -> None:
    out, targets = pages
    assert targets == [out / "index.html", out / "en" / "index.html"]
    for target in targets:
        page = target.read_text(encoding="utf-8")
        assert "window.EIA_DEMO" in page and "__TOKEN__" not in page and "__EN__" not in page
        raw, data = _data(page)
        plain = data["plain"]
        assert not [k for k, v in plain.items() if isinstance(v, dict) and v.get("error")]
        assert plain["headlines_list"]["classified"] and len(plain["headlines_list"]["daily"]) == 5
        assert all(h["brief"] for h in plain["headlines_list"]["daily"])  # 今天的几条都有三句话
        assert plain["digest_picks"]["picks"] and plain["profiles"]["profiles"]
        assert plain["dashboard"]["trends"] and plain["info"]["counts"]["chats"] == 10
        assert str(Path.home()) not in raw and "eia-demo-" not in raw
    assert "eia 的演示" in targets[0].read_text(encoding="utf-8")
    assert (out.parent / ".nojekyll").exists()


def test_F27_07_english_demo(pages: tuple[Path, list[Path]]) -> None:
    page = pages[1][1].read_text(encoding="utf-8")
    assert 'window.EIA_LANG = "en"' in page and "eia demo" in page
    bar = re.search(r'<div class="demo-bar">(.*?)</div>', page, re.S)
    assert bar is not None and not CJK.search(bar.group(1))
    _, data = _data(page)
    plain = data["plain"]
    for name in ("chats_stats", "db_status", "llm_show"):  # 命令的输出
        assert not CJK.search(plain[name]["stdout"]), name
    titles = [e["title"] for e in plain["headlines_list"]["daily"]]
    assert titles and not [t for t in titles if CJK.search(t)]
    chats = [c["title"] for c in plain["conversations"]["conversations"]]
    assert not [t for t in chats if CJK.search(t)]
    assert set(data["keyed"]["search"]) == {"marathon", "fund", "why", "AI"}


def test_F27_07_both_languages_load_the_same_assets(pages: tuple[Path, list[Path]]) -> None:
    out, targets = pages
    out = out.resolve()
    for target in targets:
        page = target.read_text(encoding="utf-8")
        script = re.search(r'<script src="([^"]+)"></script>', page)
        style = re.search(r'<link rel="stylesheet" href="([^"]+)">', page)
        assert script and style
        assert (target.parent / script[1]).resolve() == out / "app.js"
        assert (target.parent / style[1]).resolve() == out / "app.css"
        assert page.index("window.EIA_DEMO") < script.start()
        assert "async function globalSearch" not in page
        assert ".welcome h1" not in page
    assert "async function globalSearch" in (out / "app.js").read_text(encoding="utf-8")
    assert ".welcome h1" in (out / "app.css").read_text(encoding="utf-8")
