"""把达到门槛的组写成 headline 条目（docs/specs/headline-radar.md 第 4 节第 5 步、第 5 节）。

已有条目按来源链接的重合找回（不依赖文件名，用户可以改名）。更新时只改 sources、
independent_count、updated 三个字段和两条标记之间的列表；用户的 tags、自加字段、笔记不动。
sources 只增不减：报道滑出时间窗口后仍然留在文件里。

链接找不到时，再和最近 7 天内更新过的大事比标题，够像就当同一件事的后续并进去，
记在 frontmatter 的 merges 里；「这不是同一件事」把最后一次并进来的拆出去
（headline-radar.delta-brief.md 第 4 节）。一篇报道只属于一个文件。
"""

from __future__ import annotations

import datetime as dt
import hashlib
import re
from collections.abc import Callable, Sequence
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from eia.headlines.feeds import Item
from eia.headlines.urls import url_key
from eia.i18n import tr
from eia.schema.ids import new_id
from eia.schema.io import (
    FrontmatterError,
    atomic_write,
    create_new,
    parse_text,
    read_document,
    render_document,
    update_frontmatter,
)
from eia.schema.model import SCHEMA_VERSION, EntryType, Status
from eia.schema.naming import entry_filename
from eia.schema.vault import dir_for

START = "<!-- eia:headline:start 这一段由 eia headlines 生成，重新运行时会被替换 -->"
END = "<!-- eia:headline:end -->"
_START_RE = re.compile(r"^<!-- eia:headline:start\b.*-->[ \t]*\r?$", re.MULTILINE)
_END_RE = re.compile(r"^<!-- eia:headline:end -->[ \t]*\r?$", re.MULTILINE)
_CJK = re.compile(r"[㐀-鿿]")
FOLLOW_DAYS = 7  # 超过这么多天没有新报道，这件事算结束
FOLLOW_SIMILARITY = 0.85  # 各家标题的平均向量够这么像才并
FOLLOW_TITLES = 10  # 已有大事拿最近几家的标题来比
MERGES_KEPT = 5

Embed = Callable[[list[str]], list[list[float]]]


class SplitError(Exception):
    pass


@dataclass
class WriteResult:
    created: list[str] = field(default_factory=list)
    updated: list[str] = field(default_factory=list)
    unchanged: int = 0
    skipped: list[tuple[str, str]] = field(default_factory=list)
    followed: list[str] = field(default_factory=list)  # 按标题并进已有大事的


def publishers(items: Sequence[Item]) -> set[str]:
    return {item.publisher for item in items}


def write_groups(
    root: Path,
    groups: Sequence[Sequence[Item]],
    *,
    now: dt.datetime,
    tz: dt.tzinfo | None,
    dry_run: bool,
    embed: Embed | None = None,
) -> WriteResult:
    """给了 embed（按向量归组时）才会按标题跟同一件事；没给只按链接找。"""
    result = WriteResult()
    by_url, documents = _index(root, result)
    claimed: set[Path] = set()
    pending: list[Sequence[Item]] = []
    # 大的组先认领已有文件，避免两个组抢同一个文件
    for group in sorted(groups, key=len, reverse=True):
        counts: dict[Path, int] = {}
        for item in group:
            path = by_url.get(url_key(item.url))
            if path is not None and path not in claimed:
                counts[path] = counts.get(path, 0) + 1
        if counts:
            path = max(counts, key=lambda p: (counts[p], p.as_posix()))
            claimed.add(path)
            _update(root, path, documents[path], group, now, tz, dry_run, result, by_url)
        else:
            pending.append(group)
    follows = _follow(pending, documents, claimed, now, embed) if embed and pending else {}
    for n, group in enumerate(pending):
        target = follows.get(n)
        if target is None:
            _create(root, group, now, tz, dry_run, result)
            continue
        before = len(result.updated)
        _update(root, target, documents[target], group, now, tz, dry_run, result, merged=True)
        if len(result.updated) > before:
            result.followed.append(result.updated[-1])
    return result


def _follow(
    pending: Sequence[Sequence[Item]],
    documents: dict[Path, str],
    claimed: set[Path],
    now: dt.datetime,
    embed: Embed,
) -> dict[int, Path]:
    """链接找不到的组，和最近 7 天更新过的大事比标题；一个文件只接一组，最像的先配。"""
    import numpy as np

    since = now - dt.timedelta(days=FOLLOW_DAYS)
    candidates: list[tuple[Path, list[str]]] = []
    for path, raw in sorted(documents.items()):
        if path in claimed:
            continue
        meta = parse_text(raw, path).meta
        updated = meta.get("updated") or meta.get("created")
        if not isinstance(updated, dt.datetime) or updated < since:
            continue
        sources = [s for s in meta.get("sources") or [] if isinstance(s, dict)]
        titles = [str(meta.get("title") or "")]
        titles += [str(s.get("title") or "") for s in sources[-FOLLOW_TITLES:]]
        candidates.append((path, [t for t in titles if t.strip()]))
    if not candidates:
        return {}

    def centre(titles: list[str]) -> Any:
        rows = np.asarray(embed(titles), dtype=float)
        rows = rows / np.clip(np.linalg.norm(rows, axis=1, keepdims=True), 1e-12, None)
        mean = rows.mean(axis=0)
        return mean / max(float(np.linalg.norm(mean)), 1e-12)

    files = [centre(titles) for _, titles in candidates]
    groups = [centre([item.title for item in group]) for group in pending]
    pairs = sorted(
        (
            (float(g @ f), n, m)
            for n, g in enumerate(groups)
            for m, f in enumerate(files)
            if float(g @ f) >= FOLLOW_SIMILARITY
        ),
        reverse=True,
    )
    found: dict[int, Path] = {}
    used: set[int] = set()
    for _, n, m in pairs:
        if n not in found and m not in used:
            found[n] = candidates[m][0]
            used.add(m)
    return found


def _index(root: Path, result: WriteResult) -> tuple[dict[str, Path], dict[Path, str]]:
    folder = root / dir_for(EntryType.headline.value)
    by_url: dict[str, Path] = {}
    documents: dict[Path, str] = {}
    if not folder.is_dir():
        return by_url, documents
    for path in sorted(folder.rglob("*.md")):
        try:
            document = read_document(path)
        except FrontmatterError as exc:
            result.skipped.append((path.relative_to(root).as_posix(), str(exc)))
            continue
        sources = document.meta.get("sources")
        if document.meta.get("type") != EntryType.headline.value or not isinstance(sources, list):
            continue
        documents[path] = document.raw
        for source in sources:
            if isinstance(source, dict) and isinstance(source.get("url"), str):
                by_url.setdefault(url_key(source["url"]), path)
    return by_url, documents


def _source(item: Item) -> dict[str, Any]:
    return {
        "publisher": item.publisher,
        "url": item.url,
        "title": item.title,
        "published": item.published.astimezone(dt.UTC).replace(microsecond=0),
    }


def _sorted_sources(sources: list[dict[str, Any]]) -> list[dict[str, Any]]:
    def key(source: dict[str, Any]) -> tuple[str, str]:
        published = source.get("published")
        when = published.isoformat() if isinstance(published, dt.datetime) else "9999"
        return when, str(source.get("url"))

    return sorted(sources, key=key)


def _count(sources: list[dict[str, Any]]) -> int:
    return len({str(source.get("publisher")) for source in sources})


def render_block(sources: list[dict[str, Any]], tz: dt.tzinfo | None) -> str:
    lines = [START, ""]
    for source in sources:
        published = source.get("published")
        when = (
            published.astimezone(tz).strftime("%m-%d %H:%M")
            if isinstance(published, dt.datetime)
            else "时间未知"
        )
        title = str(source.get("title") or source.get("url"))
        lines.append(f"- **{source.get('publisher')}** · {when} · [{title}]({source.get('url')})")
    lines += ["", END]
    return "\n".join(lines)


def _create(
    root: Path,
    group: Sequence[Item],
    now: dt.datetime,
    tz: dt.tzinfo | None,
    dry_run: bool,
    result: WriteResult,
) -> None:
    _create_from(root, [_source(item) for item in group], now, tz, dry_run, result)


def _create_from(
    root: Path,
    sources: list[dict[str, Any]],
    now: dt.datetime,
    tz: dt.tzinfo | None,
    dry_run: bool,
    result: WriteResult,
) -> str:
    """新建一条大事，返回相对路径；同名文件已存在时返回空串（记在 skipped）。"""
    sources = _sorted_sources(sources)
    first = sources[0]
    title, url = str(first.get("title") or first.get("url")), str(first.get("url"))
    published = first.get("published")
    when = published if isinstance(published, dt.datetime) else now
    created = when.astimezone(dt.UTC).replace(microsecond=0)
    entry_id = new_id(EntryType.headline.value, created)
    meta: dict[str, Any] = {
        "schema": SCHEMA_VERSION,
        "id": entry_id,
        "type": EntryType.headline.value,
        "title": title,
        "created": created,
        "updated": now.astimezone(dt.UTC).replace(microsecond=0),
        "status": Status.inbox.value,
        "tags": [],
        "lang": "zh" if _CJK.search(title) else "en",
        "sources": sources,
        "independent_count": _count(sources),
        "cluster_id": "c-" + hashlib.sha256(url.encode()).hexdigest()[:12],
    }
    folder = root / dir_for(EntryType.headline.value)
    target = folder / entry_filename(title, entry_id, created, tz)
    rel = target.relative_to(root).as_posix()
    if not dry_run:
        folder.mkdir(parents=True, exist_ok=True)
        try:
            create_new(target, render_document(meta, render_block(sources, tz) + "\n"))
        except FileExistsError:
            result.skipped.append((rel, "同名文件已存在"))
            return ""
    result.created.append(rel)
    return rel


def _update(
    root: Path,
    path: Path,
    raw: str,
    group: Sequence[Item],
    now: dt.datetime,
    tz: dt.tzinfo | None,
    dry_run: bool,
    result: WriteResult,
    owners: dict[str, Path] | None = None,
    *,
    merged: bool = False,
) -> None:
    """owners：链接 → 已经拥有它的文件；属于别的文件的报道不加进来。"""
    rel = path.relative_to(root).as_posix()
    meta = parse_text(raw, path).meta
    old = [s for s in meta.get("sources", []) if isinstance(s, dict)]
    known = {url_key(str(source.get("url"))) for source in old}
    owners = owners or {}
    added = [
        _source(item)
        for item in group
        if url_key(item.url) not in known and owners.get(url_key(item.url), path) == path
    ]
    if not added:
        result.unchanged += 1
        return
    sources = _sorted_sources(old + added)
    now_utc = now.astimezone(dt.UTC).replace(microsecond=0)
    changes: dict[str, Any] = {
        "sources": sources,
        "independent_count": _count(sources),
        "updated": now_utc,
    }
    if merged:
        merges = [m for m in meta.get("merges") or [] if isinstance(m, dict)]
        merges.append({"at": now_utc, "urls": [str(s["url"]) for s in added]})
        changes["merges"] = merges[-MERGES_KEPT:]
    try:
        text = update_frontmatter(raw, changes)
        text = _replace_block(text, sources, path, tz)
    except (FrontmatterError, ValueError) as exc:
        result.skipped.append((rel, f"{exc}，文件未改动"))
        return
    if not dry_run:
        atomic_write(path, text)
    result.updated.append(rel)


def _replace_block(
    text: str, sources: list[dict[str, Any]], path: Path, tz: dt.tzinfo | None
) -> str:
    """只替换两条标记（含标记本身）之间的内容；标记之外逐字节不变。"""
    body = parse_text(text, path).body
    head = text[: len(text) - len(body)]
    starts, ends = list(_START_RE.finditer(body)), list(_END_RE.finditer(body))
    if len(starts) != 1 or len(ends) != 1 or starts[0].start() > ends[0].start():
        raise ValueError(tr("headline 标记缺失、重复或顺序不对"))
    block = render_block(sources, tz)
    if starts[0].group(0).endswith("\r"):
        block = block.replace("\n", "\r\n")
    end_pos = ends[0].end() - 1 if ends[0].group(0).endswith("\r") else ends[0].end()
    return head + body[: starts[0].start()] + block + body[end_pos:]


def split_last(root: Path, path: Path, *, now: dt.datetime, tz: dt.tzinfo | None) -> str:
    """「这不是同一件事」：把最后一次按标题并进来的报道拆成新的大事，返回新文件的相对路径。

    拆出去的报道链接属于新文件，以后按链接找回时各归各的，不会再并回来。
    """
    try:
        raw = path.read_bytes().decode("utf-8")
        meta = parse_text(raw, path).meta
    except (OSError, UnicodeDecodeError, FrontmatterError) as exc:
        raise SplitError(tr("读不了这条大事：{exc}", exc=exc)) from exc
    merges = [m for m in meta.get("merges") or [] if isinstance(m, dict)]
    if not merges:
        raise SplitError(tr("这条没有按标题并过别的报道，不用拆"))
    moving = {url_key(str(u)) for u in merges[-1].get("urls") or []}
    sources = [s for s in meta.get("sources") or [] if isinstance(s, dict)]
    moved = [s for s in sources if url_key(str(s.get("url"))) in moving]
    kept = [s for s in sources if url_key(str(s.get("url"))) not in moving]
    if not moved or not kept:
        raise SplitError(tr("找不到最后一次并进来的报道，文件没改"))
    try:
        text = update_frontmatter(
            raw,
            {
                "sources": kept,
                "independent_count": _count(kept),
                "merges": merges[:-1],
                "updated": now.astimezone(dt.UTC).replace(microsecond=0),
            },
        )
        text = _replace_block(text, kept, path, tz)
    except (FrontmatterError, ValueError) as exc:
        raise SplitError(tr("{exc}，文件未改动", exc=exc)) from exc
    result = WriteResult()
    created = _create_from(root, moved, now, tz, False, result)
    if not created:
        raise SplitError(tr("新文件建不了：{skipped}", skipped=result.skipped))
    atomic_write(path, text)
    return created
