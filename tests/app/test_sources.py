"""设置里的「新闻源」（src/eia/app/sources.py，docs/specs/onboarding.delta-reorder.md 第 4、5 节）。

网站全部是假的（传入 fetch），不联网；兴趣和画像是虚构的。
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest
import yaml

from eia import llm
from eia.app import server, setup, sources
from eia.headlines.catalog import load_catalog, source_key
from eia.headlines.config import load_headlines_config
from eia.schema.vault import CONFIG_NAME

RSS = b"""<?xml version="1.0"?><rss version="2.0"><channel><title>Example Tech</title>
<item><title>First story</title><link>https://example.test/1</link></item>
<item><title>Second story</title><link>https://example.test/2</link></item>
<item><title>Third story</title><link>https://example.test/3</link></item>
<item><title>Fourth story</title><link>https://example.test/4</link></item>
</channel></rss>"""
PAGE = b"""<!doctype html><html><head><title>Example</title>
<link rel="stylesheet" href="/a.css">
<link rel="alternate" type="application/rss+xml" title="RSS" href="/feed.xml">
</head><body>hello</body></html>"""
PLAIN = b"<!doctype html><html><head><title>No feed</title></head><body>hi</body></html>"


def _config(root: Path) -> dict[str, Any]:
    data = yaml.safe_load((root / CONFIG_NAME).read_text(encoding="utf-8"))
    assert isinstance(data, dict)
    return data


@pytest.fixture
def root(tmp_path: Path) -> Path:
    vault = Path(setup.open_vault(str(tmp_path / "v")).path)
    setup.set_timezone(vault, "Asia/Kuala_Lumpur")
    setup.apply_default_news(vault)
    return vault


def _site(pages: dict[str, bytes]) -> Any:
    def fetch(url: str) -> bytes:
        if url not in pages:
            from eia.headlines.feeds import FeedError

            raise FeedError("HTTP 404")
        return pages[url]

    return fetch


# ---------- F26-12 自己加新闻源 ----------


def test_F26_12_discover_and_add(root: Path) -> None:
    before = (root / CONFIG_NAME).read_bytes()
    direct = sources.discover("https://example.test/rss", _site({"https://example.test/rss": RSS}))
    assert direct["url"] == "https://example.test/rss" and direct["title"] == "Example Tech"
    assert direct["count"] == 4 and direct["titles"] == [
        "First story",
        "Second story",
        "Third story",
    ]

    site = _site({"https://example.test": PAGE, "https://example.test/feed.xml": RSS})
    found = sources.discover("example.test", site)  # 没写 https:// 也行
    assert found["url"] == "https://example.test/feed.xml"

    with pytest.raises(sources.SourcesError, match="没有提供 RSS"):
        sources.discover("plain.test", _site({"https://plain.test": PLAIN}))
    with pytest.raises(sources.SourcesError, match="打不开"):
        sources.discover("gone.test", _site({}))
    assert (root / CONFIG_NAME).read_bytes() == before  # 只是找一找，不写配置

    added = sources.add_source(root, found["url"], found["title"])
    feeds = _config(root)["headlines"]["feeds"]
    assert {"publisher": "Example Tech", "url": "https://example.test/feed.xml"} in feeds
    assert added["feeds"] == len(feeds)
    assert (root / ".eia" / "config.yaml.bak").read_bytes() == before  # 写之前备份
    load_headlines_config(root)
    with pytest.raises(sources.SourcesError, match="已经在用"):
        sources.add_source(root, found["url"], "")
    with pytest.raises(sources.SourcesError):
        sources.add_source(root, "ftp://nope", "x")
    others = sources.state(root)["others"]
    assert [o["detail"] for o in others] == ["https://example.test/feed.xml"]
    sources.set_source(root, others[0]["key"], False)  # 自己加的也能删
    assert sources.state(root)["others"] == []


def test_F26_12_toggle_and_region(root: Path) -> None:
    state = sources.state(root)
    assert state["enabled"] and state["region"] == "MY"
    groups = {g["key"]: g for g in state["groups"]}
    assert groups["马来西亚"]["on"] == groups["马来西亚"]["total"]
    assert groups["基督教"]["on"] == 0
    faith = groups["基督教"]["sources"][0]["key"]
    sources.set_source(root, faith, True)
    after = {g["key"]: g for g in sources.state(root)["groups"]}
    assert after["基督教"]["on"] == 1
    sources.set_source(root, faith, False)
    with pytest.raises(sources.SourcesError, match="没有这个源"):
        sources.set_source(root, "{}", True)
    feeds = _config(root)["headlines"]["feeds"]
    sources.set_region(root, "SG")  # 只改按兴趣搜的地区，不增删已开的源
    assert _config(root)["headlines"]["feeds"] == feeds
    assert _config(root)["headlines"]["interest_search"]["country"] == "SG"
    assert sources.state(root)["region"] == "SG"
    sources.set_group(root, "游戏", True)
    sources.set_group(root, "游戏", False)
    assert _config(root)["headlines"]["feeds"] == feeds
    with pytest.raises(sources.SourcesError, match="没有这个地区"):
        sources.set_region(root, "XX")


def test_F26_12_needs_headlines(tmp_path: Path) -> None:
    bare = Path(setup.open_vault(str(tmp_path / "bare")).path)
    assert sources.state(bare)["enabled"] is False
    with pytest.raises(sources.SourcesError, match="用推荐的一组"):
        sources.set_group(bare, "科技", True)
    assert "headlines" not in _config(bare)


# ---------- F26-13 按兴趣推荐 ----------


def _interests(root: Path, items: list[dict[str, Any]]) -> None:
    data = _config(root)
    data["interests"] = items
    (root / CONFIG_NAME).write_text(yaml.safe_dump(data, allow_unicode=True), encoding="utf-8")


def test_F26_13_recommend_from_interests(root: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    def no_ai(*_args: object, **_kwargs: object) -> Any:
        raise AssertionError("推荐新闻源不能调 AI")

    for name in ("complete", "complete_json", "embed", "get_client"):
        monkeypatch.setattr(llm, name, no_ai)
    assert sources.recommend(root) == []  # 还没有兴趣
    _interests(
        root,
        [
            {"name": "运动", "topics": [{"name": "马拉松训练", "search": ["marathon"]}]},
            {"name": "理财", "topics": [{"name": "指数基金"}]},
            {"name": "其他", "topics": [{"name": "email 整理"}]},  # 英文 AI 不能匹配到 email
        ],
    )
    before = (root / CONFIG_NAME).read_bytes()
    found = {r["key"]: r for r in sources.recommend(root)}
    assert set(found) == {"跑步", "财经"}
    assert found["跑步"]["because"] == "马拉松训练"
    assert (root / CONFIG_NAME).read_bytes() == before  # 推荐不改配置：不点不开

    sources.dismiss(root, "跑步")
    assert [r["key"] for r in sources.recommend(root)] == ["财经"]  # 点掉的不再推荐
    reply = server.ACTIONS["sources_toggle"]({"vault": str(root), "group": "财经", "on": True})
    assert reply["saved"]
    _, groups = load_catalog()
    finance = next(g for g in groups if g.name == "财经")
    using = {source_key(f) for f in _config(root)["headlines"]["feeds"]}
    assert all(s.key in using for s in finance.sources)
    assert sources.recommend(root) == []  # 整组开着了就不再推荐
    assert server.ACTIONS["sources_get"]({"vault": str(root)})["recommended"] == []
