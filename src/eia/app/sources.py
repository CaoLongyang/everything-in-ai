"""设置里的「新闻源」（docs/specs/onboarding.delta-reorder.md 第 4、5 节）。

- 推荐源按组列成标签，点一下开或关。
- 自己加：填网站地址，eia 找它的 RSS、先抓一次给你看，点了「加上」才写。
- 按兴趣推荐组：兴趣的方向、名字、说明、关键词和 `catalog.yaml` 每组的 `tags`
  在本机比对文字，不调 AI；用户点了才开，点掉的记进数据库的 `source_dismissed` 表，不再推荐。
- 改配置只用 `schema/configedit.py`（保留注释、先备份）。
  已有的 headlines 段里这里不管的设置原样保留。
"""

from __future__ import annotations

import datetime as dt
import re
import urllib.parse
from collections.abc import Callable
from html.parser import HTMLParser
from pathlib import Path
from typing import Any

import yaml

from eia.headlines.catalog import CatalogGroup, load_catalog, source_key
from eia.headlines.regions import REGION_BY_CODE, REGIONS, guess_region
from eia.i18n import tr
from eia.schema.configedit import update_section
from eia.schema.vault import CONFIG_NAME

Fetch = Callable[[str], bytes]
FEED_TYPES = ("application/rss+xml", "application/atom+xml", "application/feed+json")
PREVIEW = 3  # 先抓一次时给看几条标题


class SourcesError(ValueError):
    """页面上原样显示。"""


def _load(root: Path) -> dict[str, Any]:
    data = yaml.safe_load((root / CONFIG_NAME).read_bytes().decode("utf-8")) or {}
    return data if isinstance(data, dict) else {}


def _headlines(root: Path) -> dict[str, Any]:
    section = _load(root).get("headlines")
    if not isinstance(section, dict):
        raise SourcesError(tr("还没配新闻源：先点「用推荐的一组」"))
    return dict(section)


def _feeds(section: dict[str, Any]) -> list[dict[str, Any]]:
    feeds = section.get("feeds")
    return [dict(f) for f in feeds if isinstance(f, dict)] if isinstance(feeds, list) else []


def _save_feeds(root: Path, section: dict[str, Any], feeds: list[dict[str, Any]]) -> None:
    if not feeds:
        raise SourcesError(tr("至少留一个新闻源"))
    section["feeds"] = feeds
    update_section(root, "headlines", section)


def _region_code(root: Path, section: dict[str, Any] | None) -> str:
    search = (section or {}).get("interest_search")
    if isinstance(search, dict) and "country" in search:
        code = str(search.get("country") or "").upper()
        return code if code in REGION_BY_CODE else ""
    zone = _load(root).get("timezone")
    return guess_region(str(zone or "")).code


# 同一家媒体的中文版（BBC、纽约时报、DW 都有两个源），标签上要分得出来
_CHINESE_EDITION = re.compile(r"zhongwen|[-/.]chi[-/.]|//cn\.|/cn/", re.IGNORECASE)


def _label(group: CatalogGroup, config: dict[str, Any]) -> str:
    name = str(config.get("publisher") or config.get("type") or "")
    for source in group.sources:
        if source.config == config:
            name = source.feed.label or source.feed.publisher
    if _CHINESE_EDITION.search(str(config.get("url") or "")):
        return tr("{name}（中文）", name=name)
    return name


# ---------- 现在的样子 ----------


def state(root: Path) -> dict[str, Any]:
    raw = _load(root).get("headlines")
    section = dict(raw) if isinstance(raw, dict) else None
    feeds = _feeds(section or {})
    using = {source_key(f) for f in feeds}
    _, groups = load_catalog()
    in_catalog = {s.key for g in groups for s in g.sources}
    return {
        "enabled": section is not None,
        "region": _region_code(root, section),
        "regions": [{"code": r.code, "name": tr(r.name)} for r in REGIONS],
        "groups": [
            {
                "key": g.name,
                "name": tr(g.name),
                "note": tr(g.note) if g.note else "",
                "on": sum(1 for s in g.sources if s.key in using),
                "total": len(g.sources),
                "sources": [
                    {
                        "key": s.key,
                        "label": _label(g, s.config),
                        "detail": str(s.config.get("url") or s.feed.url),
                        "on": s.key in using,
                    }
                    for s in g.sources
                ],
            }
            for g in groups
        ],
        "others": [
            {
                "key": source_key(f),
                "name": str(f.get("publisher") or f.get("query") or f.get("type") or ""),
                "detail": str(f.get("url") or f.get("query") or f.get("platform") or ""),
            }
            for f in feeds
            if source_key(f) not in in_catalog
        ],
        "recommended": recommend(root) if section is not None else [],
    }


# ---------- 开、关、加、删 ----------


def set_source(root: Path, key: str, on: bool) -> dict[str, Any]:
    """推荐源里的一个：开或关。关也能关掉自己加的源。"""
    section = _headlines(root)
    feeds = _feeds(section)
    if on:
        _, groups = load_catalog()
        config = next((s.config for g in groups for s in g.sources if s.key == key), None)
        if config is None:
            raise SourcesError(tr("推荐源目录里没有这个源"))
        if key not in {source_key(f) for f in feeds}:
            feeds.append(dict(config))
    else:
        feeds = [f for f in feeds if source_key(f) != key]
    _save_feeds(root, section, feeds)
    return {"saved": True, "feeds": len(feeds)}


def set_group(root: Path, name: str, on: bool) -> dict[str, Any]:
    """整组开或关（按兴趣推荐的「开」用这个）。"""
    _, groups = load_catalog()
    group = next((g for g in groups if g.name == name), None)
    if group is None:
        raise SourcesError(tr("推荐源目录里没有这一组：{name}", name=name))
    section = _headlines(root)
    feeds = _feeds(section)
    keys = {s.key for s in group.sources}
    if on:
        have = {source_key(f) for f in feeds}
        feeds += [dict(s.config) for s in group.sources if s.key not in have]
    else:
        feeds = [f for f in feeds if source_key(f) not in keys]
    _save_feeds(root, section, feeds)
    return {"saved": True, "feeds": len(feeds)}


def add_source(root: Path, url: str, publisher: str) -> dict[str, Any]:
    """「找一找」找到以后用户点了「加上」才调。"""
    from eia.headlines.config import DEFAULT_NEWSNOW, HeadlinesConfigError, parse_source

    url, publisher = url.strip(), publisher.strip()
    config: dict[str, Any] = {
        "publisher": publisher or urllib.parse.urlsplit(url).hostname,
        "url": url,
    }
    try:
        parse_source(config, tr("新加的源"), window=36, newsnow=DEFAULT_NEWSNOW)
    except HeadlinesConfigError as exc:
        raise SourcesError(str(exc)) from exc
    section = _headlines(root)
    feeds = _feeds(section)
    if any(f.get("url") == url for f in feeds):
        raise SourcesError(tr("这个源已经在用了"))
    feeds.append(config)
    _save_feeds(root, section, feeds)
    return {"saved": True, "feeds": len(feeds)}


def add_query(root: Path, query: str) -> dict[str, Any]:
    """按关键词搜 Google News 当一个源（关键词会发给 Google）。中文用地区的写法，其他用英文。"""
    query = query.strip()
    if not query:
        raise SourcesError(tr("请填写要搜的关键词"))
    section = _headlines(root)
    region = REGION_BY_CODE.get(_region_code(root, section)) or REGION_BY_CODE[""]
    chinese = re.search(r"[㐀-鿿]", query) is not None
    config: dict[str, Any] = {
        "type": "google_news",
        "query": query,
        "lang": region.lang if chinese else "en",
        "country": region.code or "US",
    }
    feeds = _feeds(section)
    if source_key(config) in {source_key(f) for f in feeds}:
        raise SourcesError(tr("这个源已经在用了"))
    feeds.append(config)
    _save_feeds(root, section, feeds)
    return {"saved": True, "feeds": len(feeds)}


def set_region(root: Path, code: str) -> dict[str, Any]:
    """只影响按兴趣搜新闻的地区和推荐，不自动增删已开的源。"""
    region = REGION_BY_CODE.get(code.strip().upper())
    if region is None:
        raise SourcesError(tr("没有这个地区：{region_code}", region_code=code))
    section = _headlines(root)
    old = section.get("interest_search")
    search: dict[str, Any] = {
        "enabled": bool(old.get("enabled", True)) if isinstance(old, dict) else True,
        "lang": region.lang,
    }
    if region.code:
        search["country"] = region.code
    section["interest_search"] = search
    update_section(root, "headlines", section)
    return {"saved": True, "region": region.code}


# ---------- 自己加：RSS 自动发现 ----------


class _Links(HTMLParser):
    """网页里的 <link rel="alternate" type="application/rss+xml" href="...">。"""

    def __init__(self) -> None:
        super().__init__()
        self.found: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag != "link":
            return
        values = {k.lower(): (v or "") for k, v in attrs}
        rel = values.get("rel", "").lower().split()
        if (
            "alternate" in rel
            and values.get("type", "").lower() in FEED_TYPES
            and values.get("href")
        ):
            self.found.append(values["href"])


def _preview(url: str, data: bytes) -> dict[str, Any] | None:
    """是 RSS / Atom 就返回名字和最近几条标题；不是就返回 None。"""
    from eia.headlines.feeds import FeedError, _feedparser

    try:
        parsed = _feedparser(data)
    except FeedError as exc:
        raise SourcesError(str(exc)) from exc
    if not parsed.get("version"):
        return None
    entries = parsed.get("entries") or []
    title = str((parsed.get("feed") or {}).get("title") or urllib.parse.urlsplit(url).hostname)
    return {
        "url": url,
        "title": title.strip(),
        "count": len(entries),
        "titles": [str(e.get("title") or "").strip() for e in entries[:PREVIEW]],
    }


def _download(url: str) -> bytes:
    from eia.headlines.feeds import download

    return download(url)


def discover(text: str, fetch: Fetch = _download) -> dict[str, Any]:
    """地址本身是 RSS 就直接用；是网页就找 rel="alternate"；找到后先抓一次。不猜、不硬抓网页。"""
    from eia.headlines.feeds import FeedError

    url = text.strip()
    if not url:
        raise SourcesError(tr("填一个网站地址，例如 theverge.com"))
    if not re.match(r"^https?://", url, re.IGNORECASE):
        url = "https://" + url

    def get(address: str) -> bytes:
        try:
            return fetch(address)
        except FeedError as exc:
            raise SourcesError(tr("打不开 {url}：{exc}", url=address, exc=exc)) from exc

    data = get(url)
    found = _preview(url, data)
    if found:
        return found
    links = _Links()
    links.feed(data.decode("utf-8", errors="replace"))
    for href in dict.fromkeys(links.found):
        candidate = urllib.parse.urljoin(url, href)
        try:
            found = _preview(candidate, get(candidate))
        except SourcesError:
            continue
        if found:
            return found
    raise SourcesError(tr("这个网站没有提供 RSS，没法自动抓。"))


# ---------- 按兴趣推荐 ----------


def _interest_texts(root: Path) -> list[tuple[str, str]]:
    """（兴趣名, 用来比对的文字）：保存的兴趣 + 最新画像里会有新闻的。只读本机文件。"""
    from eia.interests.config import InterestsError, load_interests
    from eia.interests.layers import profile_topics

    try:
        saved = load_interests(root)
    except InterestsError:
        saved = []
    found = [*saved, *(i for i, news in profile_topics(root) if news)]
    return [(i.name, " ".join([i.direction, i.name, i.description, *i.search])) for i in found]


def _matches(tag: str, text: str) -> bool:
    if tag.isascii():  # 英文按整词比，免得 AI 匹配到 email
        return (
            re.search(rf"(?<![A-Za-z]){re.escape(tag)}(?![A-Za-z])", text, re.IGNORECASE)
            is not None
        )
    return tag in text


def dismissed(root: Path) -> set[str]:
    from eia.db import DatabaseError, database

    try:
        with database(root) as conn:
            return {row[0] for row in conn.execute("SELECT grp FROM source_dismissed")}
    except DatabaseError:
        return set()


def recommend(root: Path) -> list[dict[str, Any]]:
    """兴趣里出现了组的 tags 就推荐；整组已经开着的、点掉过的不推荐。"""
    raw = _load(root).get("headlines")
    using = {source_key(f) for f in _feeds(raw if isinstance(raw, dict) else {})}
    texts = _interest_texts(root)
    if not texts:
        return []
    skip = dismissed(root)
    _, groups = load_catalog()
    found: list[dict[str, Any]] = []
    for group in groups:
        if group.name in skip or all(s.key in using for s in group.sources):
            continue
        because = next(
            (name for name, text in texts if any(_matches(tag, text) for tag in group.tags)),
            None,
        )
        if because is not None:
            found.append({"key": group.name, "name": tr(group.name), "because": because})
    return found


def dismiss(root: Path, name: str, now: dt.datetime | None = None) -> dict[str, Any]:
    from eia.db import database

    moment = (now or dt.datetime.now(dt.UTC)).isoformat(timespec="seconds")
    with database(root) as conn:
        conn.execute("INSERT OR REPLACE INTO source_dismissed VALUES (?, ?)", (name, moment))
    return {"dismissed": name}
