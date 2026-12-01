"""scripts/build_demo.py：网上的演示能生成、数据是虚构的、不漏出本机路径。"""

from __future__ import annotations

import importlib.util
import json
import re
from pathlib import Path

import pytest

from eia import llm

ROOT = Path(__file__).resolve().parent.parent


def test_build_demo(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(llm, "get_client", llm.get_client)  # 脚本会换成假的模型，测完换回来
    spec = importlib.util.spec_from_file_location("build_demo", ROOT / "scripts" / "build_demo.py")
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    target = module.build(tmp_path / "demo")
    page = target.read_text(encoding="utf-8")
    assert "window.EIA_DEMO" in page and "eia 的演示" in page and "__TOKEN__" not in page
    raw = re.search(r"const DATA = (\{.*?\});\n  const READONLY", page, re.S)
    assert raw is not None
    data = json.loads(raw.group(1).replace("<\/", "</"))
    plain = data["plain"]
    assert not [k for k, v in plain.items() if isinstance(v, dict) and v.get("error")]
    assert plain["headlines_list"]["classified"] and len(plain["headlines_list"]["daily"]) == 5
    assert all(h["brief"] for h in plain["headlines_list"]["daily"])  # 今天的几条都有三句话
    assert plain["digest_picks"]["picks"] and plain["profiles"]["profiles"]
    assert plain["dashboard"]["trends"] and plain["info"]["counts"]["chats"] == 10
    assert str(Path.home()) not in raw.group(1) and "eia-demo-" not in raw.group(1)
    assert (tmp_path / ".nojekyll").exists()
