"""看新闻的记录：从动作、评价、剪藏、对话里汇总（docs/specs/profile.delta-reading.md）。

- `derived_events`：剪藏、「问了 AI」这两种从文件现算的动作（第 2 节），排序和统计都用。
- `report`：所有信号 + 最近 4 周的统计（第 3 节）+ 长期方向（第 4 节）。
- `render_recent`：画像兴趣一章最后的「最近在看的」，程序写，不发给 AI。
- `find_gaps`：说的和看的对不上（第 5 节），写进 profile_gaps 给聊聊问。
- `write_liked`：每月一个「我在意的新闻」（第 9 节）。

统计都在本机算。向量模型只用来给剪藏归方向、比对话和新闻像不像；没配就跳过这两种。
"""

from __future__ import annotations

import datetime as dt
import re
from collections import Counter, defaultdict
from collections.abc import Sequence
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from eia import llm
from eia.headlines import rank
from eia.headlines.rank import (
    ASKED,
    CLIP,
    DISLIKE,
    HIDE,
    LIKE,
    OPEN,
    READ,
    READ_MIN,
    SHARE,
    Event,
    Ranked,
)
from eia.headlines.urls import url_key
from eia.i18n import tr
from eia.interests.config import DIRECTIONS, OTHER, Interest, InterestsError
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
from eia.schema.vault import dir_for, load_config

USEFUL, USELESS = "useful", "useless"  # 为你挑的「有用 / 没用」，来自 feedback 表
ACTIVE = (LIKE, DISLIKE, HIDE, SHARE, CLIP, USEFUL, USELESS)  # 主动动作
POSITIVE = (LIKE, SHARE, CLIP, USEFUL)  # 「常看」按这些算
KEEP = (LIKE, USEFUL, SHARE, CLIP, ASKED)  # 进「我在意的新闻」
UNDO = (DISLIKE, USELESS)  # 之后又做了这些就拿掉
COLUMNS = (OPEN, READ, LIKE, DISLIKE, HIDE, SHARE, CLIP, ASKED, USEFUL, USELESS)
NAMES = {
    OPEN: "点开",
    READ: "读了",
    LIKE: "多看",
    DISLIKE: "少看",
    HIDE: "不看",
    SHARE: "复制",
    CLIP: "剪藏",
    ASKED: "问了 AI",
    USEFUL: "有用",
    USELESS: "没用",
}
RECENT_DAYS = 28
MIN_ACTIVE = 10  # 主动动作少于它：记录还少，不判断（一个月也按它算够不够）
LONG_MONTHS = 3
TOP = 3
ASK_DAYS = 7
ASK_SIMILAR = 0.75
ASK_FROM = (OPEN, READ, LIKE, SHARE)  # 做过这些之后 7 天内问了 AI，才算「问了 AI」
MAX_REASONS = 10
MAX_MESSAGES = 2000
MESSAGE_CHARS = 300
MIN_MESSAGE_CHARS = 4
UNSEEN_MIN = 10  # 兴趣的新闻最近出现过这么多次、一次都没点开，问你
GAP_ASPECT = "now"  # 访谈七个方面里的「现在和将来」
GAP_SOURCE = "看新闻的记录"  # 写进 profile_gaps.profile：说明这条来自阅读
RECENT_HEADING = "### 最近在看的"
FEW = "记录还少，先不判断。"
LIKED_SOURCE = "eia-reading"
LIKED_TITLE = "我在意的新闻"
LIKED_START = "<!-- eia:reading:start -->"
LIKED_END = "<!-- eia:reading:end -->"
LIKED_NOTE = "（标记之间由程序每天更新；标记外面写的笔记不会动）"
LIKED_EMPTY = "这个月还没有。"
_START_RE = re.compile(r"^<!-- eia:reading:start -->[ \t]*\r?$", re.MULTILINE)
_END_RE = re.compile(r"^<!-- eia:reading:end -->[ \t]*\r?$", re.MULTILINE)
_MONTH = re.compile(r"^\d{4}-(0[1-9]|1[0-2])$")


class ReadingError(Exception):
    """参数不对（月份写错），或者「我在意的新闻」文件坏了、不敢改。"""


@dataclass(frozen=True)
class Signal:
    time: dt.datetime
    direction: str
    action: str
    key: str
    title: str = ""
    url: str = ""
    why: str = ""
    seconds: int | None = None

    @property
    def counted(self) -> bool:
        """「读了」不到 60 秒不算。"""
        return self.action != READ or (self.seconds or 0) >= READ_MIN


@dataclass
class DirectionStat:
    direction: str
    counts: Counter[str]
    weight: float
    change: float  # 和 4 周前比

    @property
    def active(self) -> int:
        return sum(self.counts[a] for a in ACTIVE)

    @property
    def positive(self) -> int:
        return sum(self.counts[a] for a in POSITIVE)


@dataclass(frozen=True)
class LongTerm:
    direction: str
    months: int
    kind: str  # 常看 / 不看

    @property
    def line(self) -> str:
        return f"长期阅读记录：连续 {self.months} 个月{self.kind}{self.direction}类"


@dataclass
class Report:
    signals: list[Signal] = field(default_factory=list)
    stats: list[DirectionStat] = field(default_factory=list)  # 最近 4 周，按主动动作多少排
    reasons: list[str] = field(default_factory=list)
    long_terms: list[LongTerm] = field(default_factory=list)
    unseen: dict[str, int] = field(default_factory=dict)  # 方向 → 最近 4 周出现过、没点开的条数

    @property
    def active(self) -> int:
        return sum(s.active for s in self.stats)

    @property
    def enough(self) -> bool:
        return self.active >= MIN_ACTIVE

    @property
    def top(self) -> list[str]:
        """最近 4 周最常看的几个方向（按多看、有用、复制、剪藏）。"""
        ranked = sorted((s for s in self.stats if s.positive), key=lambda s: -s.positive)
        return [s.direction for s in ranked[:TOP]]


# ---------- 剪藏和「问了 AI」 ----------


def derived_events(
    root: Path,
    events: Sequence[Event],
    headlines: Sequence[Ranked],
    interests: Sequence[Interest],
    *,
    client: llm.Client | None = None,
    save: bool = True,
) -> list[Event]:
    """从剪藏和对话里现算的动作；没配向量模型、连不上时返回空，不影响其他。"""
    try:
        from eia.interests.vectors import embed_client

        client = client or embed_client(root)
        found = _clip_events(root, interests, client, save=save)
        found += _asked_events(root, events, headlines, client, save=save)
    except (ImportError, InterestsError, llm.LLMError):
        return []
    return found


def _clip_events(
    root: Path, interests: Sequence[Interest], client: llm.Client, *, save: bool
) -> list[Event]:
    folder = root / dir_for(EntryType.clip.value)
    clips: list[tuple[dt.datetime, str, str, str]] = []
    for path in sorted(folder.glob("*.md")) if folder.is_dir() else []:
        try:
            meta = read_document(path).meta
        except FrontmatterError:
            continue
        created = _aware(meta.get("created"))
        title = " ".join(str(meta.get("title") or "").split())
        if meta.get("type") != EntryType.clip.value or created is None or not title:
            continue
        clips.append((created, str(meta.get("id") or path.stem), title, str(meta.get("url") or "")))
    sims = rank.classify_titles(root, [c[2] for c in clips], interests, client, save=save)
    return [
        Event(created, key, direction, CLIP, None, title, url)
        for (created, key, title, url), (direction, _, _) in zip(clips, sims, strict=True)
    ]


def _asked_events(
    root: Path,
    events: Sequence[Event],
    headlines: Sequence[Ranked],
    client: llm.Client,
    *,
    save: bool,
) -> list[Event]:
    """点开、读了、多看、复制过的那条，之后 7 天内「我」说过意思很像的话，算问了 AI。"""
    import numpy as np

    from eia.interests.vectors import embed_texts

    titles = {h.id: h.title for h in headlines}
    first: dict[str, tuple[Event, str]] = {}
    for event in events:
        title = event.title or titles.get(event.key, "")
        if event.action in ASK_FROM and title and event.key not in first:
            first[event.key] = (event, title)
    if not first:
        return []
    since = min(e.time for e, _ in first.values())
    until = max(e.time for e, _ in first.values()) + dt.timedelta(days=ASK_DAYS)
    messages = _own_messages(root, since, until)
    if not messages:
        return []

    def unit(rows: list[list[float]]) -> Any:
        matrix = np.asarray(rows, dtype=float)
        return matrix / np.clip(np.linalg.norm(matrix, axis=1, keepdims=True), 1e-12, None)

    keys = list(first)
    title_vecs = unit(embed_texts(root, client, [first[k][1] for k in keys], save=save))
    message_vecs = unit(embed_texts(root, client, [text for _, text in messages], save=save))
    sims = title_vecs @ message_vecs.T
    found: list[Event] = []
    for row, key in enumerate(keys):
        event, title = first[key]
        end = event.time + dt.timedelta(days=ASK_DAYS)
        for column, (when, _) in enumerate(messages):
            if event.time < when <= end and float(sims[row, column]) >= ASK_SIMILAR:
                found.append(Event(when, key, event.direction, ASKED, None, title, event.url))
                break
    return found


def _own_messages(root: Path, since: dt.datetime, until: dt.datetime) -> list[tuple[Any, str]]:
    """这段时间里「我」自己写的话（只要 own 段，不要粘贴的 AI 回答、代码、报错）。"""
    from eia.chat.reader import ChatReadError, read_chat
    from eia.chat.source import label_chat, text_of
    from eia.schema.vault import CHAT_DIR

    tz = load_config(root).timezone
    folder = root / CHAT_DIR
    found: list[tuple[dt.datetime, str]] = []
    for path in sorted(folder.rglob("*.md")) if folder.is_dir() else []:
        if path.stat().st_mtime < since.timestamp():
            continue  # 这之后没改过的对话不会有新消息
        try:
            chat = read_chat(path, tz)
        except ChatReadError:
            continue
        for message, parts in zip(chat.messages, label_chat(chat), strict=True):
            if parts is None or message.time is None or not since < message.time <= until:
                continue
            text = text_of(parts, sources=("own",))
            if len(text) >= MIN_MESSAGE_CHARS:
                found.append((message.time, text[:MESSAGE_CHARS]))
    found.sort(key=lambda m: m[0])
    return found[-MAX_MESSAGES:]


# ---------- 汇总 ----------


@dataclass
class Gathered:
    signals: list[Signal]  # 到 now 为止，按时间排
    events: list[Event]  # 动作记录 + 剪藏、问了 AI（含 now 以后的，重放时自己截）
    headlines: list[Ranked]
    interests: list[Interest]


def gather(
    root: Path,
    *,
    now: dt.datetime,
    client: llm.Client | None = None,
    save: bool = False,
) -> Gathered:
    """所有看新闻的信号：动作记录、剪藏、问了 AI、为你挑的评价。画像和兴趣看板共用。"""
    from eia.db import database
    from eia.interests.layers import digest_interests

    with database(root):
        pass  # 先可写地打开一次：表结构要升级时在这里升，后面只读打开向量缓存才不会报错
    headlines = rank.load_headlines(root)
    try:
        interests = digest_interests(root, required=False, client=client, save=save)
    except (InterestsError, llm.LLMError):
        interests = []
    events = rank.read_events(root)
    derived = derived_events(root, events, headlines, interests, client=client, save=save)
    events = sorted([*events, *derived], key=lambda e: e.time)
    signals = [s for s in _signals(root, events, headlines, interests) if s.time <= now]
    return Gathered(signals, events, headlines, interests)


def report(
    root: Path,
    *,
    now: dt.datetime | None = None,
    client: llm.Client | None = None,
    save: bool = False,
) -> Report:
    now = (now or dt.datetime.now(dt.UTC)).astimezone(dt.UTC)
    tz = load_config(root).timezone
    found = gather(root, now=now, client=client, save=save)
    signals, events, start = found.signals, found.events, rank.starts(found.interests)
    result = Report(signals=signals)
    result.stats = _recent(signals, events, start, now)
    since = now - dt.timedelta(days=RECENT_DAYS)
    result.reasons = [
        s.why
        for s in reversed(signals)
        if s.why and s.action in (USEFUL, USELESS) and s.time > since
    ][:MAX_REASONS]
    result.long_terms = long_terms(signals, events, start, now, tz)
    result.unseen = _unseen(root, signals, since, tz)
    return result


def _signals(
    root: Path, events: Sequence[Event], headlines: Sequence[Ranked], interests: Sequence[Interest]
) -> list[Signal]:
    from eia.interests.feedback import read_feedback

    by_id = {h.id: h for h in headlines}
    found: list[Signal] = []
    for event in events:
        headline = by_id.get(event.key)
        title = event.title or (headline.title if headline else "")
        url = event.url or (headline.sources[0]["url"] if headline and headline.sources else "")
        found.append(
            Signal(
                event.time, event.direction, event.action, event.key, title, url, "", event.seconds
            )
        )
    directions = {i.name: i.direction or OTHER for i in interests}
    for rated in read_feedback(root):
        when = _aware(rated.rated)
        if rated.relevant is None or when is None:
            continue
        found.append(
            Signal(
                when,
                directions.get(rated.interest or "", OTHER),
                USEFUL if rated.relevant else USELESS,
                url_key(rated.url),
                rated.title,
                rated.url,
                " ".join((rated.why or "").split()),
            )
        )
    return sorted(found, key=lambda s: s.time)


def _recent(
    signals: Sequence[Signal], events: Sequence[Event], start: dict[str, float], now: dt.datetime
) -> list[DirectionStat]:
    since = now - dt.timedelta(days=RECENT_DAYS)
    counts: dict[str, Counter[str]] = defaultdict(Counter)
    for signal in signals:
        if signal.time > since and signal.counted and signal.action in COLUMNS:
            counts[signal.direction][signal.action] += 1
    weights, _ = rank.replay(events, dict(start), now)
    before, _ = rank.replay(events, dict(start), since)
    order = {d: n for n, d in enumerate((*DIRECTIONS, OTHER))}
    stats = []
    for direction, counted in counts.items():
        now_w = weights[direction].value if direction in weights else start.get(direction, 0.0)
        old_w = before[direction].value if direction in before else start.get(direction, 0.0)
        stats.append(DirectionStat(direction, counted, now_w, round(now_w - old_w, 4)))
    stats.sort(key=lambda s: (-s.active, -sum(s.counts.values()), order.get(s.direction, 99)))
    return stats


def long_terms(
    signals: Sequence[Signal],
    events: Sequence[Event],
    start: dict[str, float],
    now: dt.datetime,
    tz: dt.tzinfo | None,
) -> list[LongTerm]:
    """连续至少 3 个自然月（只算过完的月），每个月都常看（前 3）或一直不看的方向。

    主动动作不到 10 次的月份不算，也不打断。
    """
    if not signals:
        return []
    this_month = _month_of(now, tz)
    months: list[tuple[int, int]] = []
    month = _month_of(signals[0].time, tz)
    while month < this_month:
        months.append(month)
        month = _next(month)
    conditions: list[dict[str, str]] = []  # 每个够数的月份：方向 → 常看 / 不看
    for year, number in months:
        begin, end = _bounds((year, number), tz)
        inside = [s for s in signals if begin <= s.time < end and s.counted]
        if sum(s.action in ACTIVE for s in inside) < MIN_ACTIVE:
            continue
        positive = Counter(s.direction for s in inside if s.action in POSITIVE)
        order = {d: n for n, d in enumerate((*DIRECTIONS, OTHER))}
        top = sorted(positive, key=lambda d: (-positive[d], order.get(d, 99)))[:TOP]
        state: dict[str, str] = dict.fromkeys(top, "常看")
        weights, _ = rank.replay([e for e in events if e.time < end], dict(start), end)
        state.update({d: "不看" for d, w in weights.items() if w.hidden})
        conditions.append(state)
    found: list[LongTerm] = []
    for direction in dict.fromkeys(d for state in conditions for d in state):
        kind = ""
        streak = 0
        for state in reversed(conditions):  # 从最近一个够数的月往前数
            here = state.get(direction, "")
            if not here or (kind and here != kind):
                break
            kind, streak = here, streak + 1
        if streak >= LONG_MONTHS:
            found.append(LongTerm(direction, streak, kind))
    return found


def _unseen(
    root: Path, signals: Sequence[Signal], since: dt.datetime, tz: dt.tzinfo | None
) -> dict[str, int]:
    """每个方向最近 4 周在试用台上出现过、一次都没点开的条数；这个方向点过任何一条就不算。"""
    from eia.db import database

    touched = {s.direction for s in signals if s.time > since and s.action in rank.ENGAGED}
    day = since.astimezone(tz).date().isoformat()
    with database(root) as conn:
        rows = conn.execute(
            "SELECT direction, COUNT(DISTINCT key) FROM seen WHERE day >= ? GROUP BY direction",
            (day,),
        ).fetchall()
    return {str(d): int(n) for d, n in rows if d not in touched}


# ---------- 画像：最近在看的、对不上的 ----------


def render_recent(result: Report) -> list[str]:
    """兴趣一章最后的「最近在看的」。程序写，不让 AI 写，也不发给 AI。"""
    out = [
        RECENT_HEADING,
        "",
        f"> 来源：看新闻的记录（程序统计，最近 {RECENT_DAYS // 7} 周）。"
        "不是 AI 写的，也没有发给 AI。",
        "",
    ]
    if not result.enough:
        return [*out, FEW, ""]
    shown = [s for s in result.stats if sum(s.counts.values())]
    columns = [a for a in COLUMNS if any(s.counts[a] for s in shown)]
    out.append("| 方向 | " + " | ".join(NAMES[a] for a in columns) + " | 权重（和 4 周前比） |")
    out.append("|---|" + "---|" * len(columns) + "---|")
    for stat in shown:
        change = f" ↑{stat.change:.2f}" if stat.change >= 0.005 else ""
        change = f" ↓{-stat.change:.2f}" if stat.change <= -0.005 else change
        cells = " | ".join(str(stat.counts[a]) for a in columns)
        out.append(f"| {stat.direction} | {cells} | {stat.weight:.2f}{change} |")
    out.append("")
    if result.reasons:
        out += ["**你在「为你挑的」里写过的理由**", ""]
        out += [f"- {r}" for r in result.reasons]
        out.append("")
    return out


def find_gaps(result: Report, interests: Sequence[tuple[str, str, bool]]) -> list[tuple[str, str]]:
    """说的和看的对不上（第 5 节）。interests 是画像兴趣一章的（名字, 方向, 会不会有新闻）。

    写的是一句说明，不是问句，也不带次数（次数每次不同，带了就去不了重）。
    """
    said = {direction for _, direction, _ in interests if direction}
    found: list[tuple[str, str]] = []
    if result.enough:
        found += [
            (GAP_ASPECT, f"最近常看{d}类新闻，但画像的兴趣里没有这一类")
            for d in result.top
            if d not in said and d != OTHER
        ]
    for name, direction, news in interests:
        if news and result.unseen.get(direction, 0) >= UNSEEN_MIN:
            found.append((GAP_ASPECT, f"兴趣里写了{name}，但这类新闻最近一直没点开"))
    for long in result.long_terms:
        if long.kind == "常看" and long.direction not in said and long.direction != OTHER:
            found.append((GAP_ASPECT, f"长期在看{long.direction}类新闻，但聊天里找不到相关的话"))
    return found


# ---------- 我在意的新闻 ----------


@dataclass
class Liked:
    time: dt.datetime
    title: str
    url: str
    direction: str
    reasons: list[str]
    why: str = ""


@dataclass
class LikedResult:
    month: str
    count: int
    path: str | None = None  # None：这个月一条都没有，没建文件
    created: bool = False
    skipped: str = ""  # 文件坏了没敢改时的原因


def liked(signals: Sequence[Signal], month: str, tz: dt.tzinfo | None) -> list[Liked]:
    """这个月做过强动作的，后来又少看 / 没用的拿掉；按日期倒序，没有标题的跳过。"""
    year, number = (int(x) for x in month.split("-"))
    begin, end = _bounds((year, number), tz)
    by_key: dict[str, list[Signal]] = defaultdict(list)
    for signal in signals:
        if begin <= signal.time < end and signal.action in (*KEEP, *UNDO):
            by_key[signal.key].append(signal)
    found: list[Liked] = []
    for items in by_key.values():
        if items[-1].action in UNDO:
            continue
        kept = [s for s in items if s.action in KEEP]
        title = next((s.title for s in kept if s.title), "")
        if not kept or not title:
            continue
        found.append(
            Liked(
                kept[0].time,
                title,
                next((s.url for s in kept if s.url), ""),
                kept[-1].direction,
                list(dict.fromkeys(NAMES[s.action] for s in kept)),
                next((s.why for s in reversed(kept) if s.why), ""),
            )
        )
    return sorted(found, key=lambda x: x.time, reverse=True)


def render_liked(items: Sequence[Liked], tz: dt.tzinfo | None) -> str:
    lines = [LIKED_START, "", LIKED_NOTE, ""]
    if not items:
        lines += [LIKED_EMPTY, ""]
    for item in items:
        day = item.time.astimezone(tz).date().isoformat()
        title = item.title.replace("[", "［").replace("]", "］")
        shown = f"[{title}]({item.url})" if item.url else title
        why = f" —— {item.why}" if item.why else ""
        lines.append(f"- {day} · {shown} · {item.direction} · {'、'.join(item.reasons)}{why}")
    if items:
        lines.append("")
    lines.append(LIKED_END)
    return "\n".join(lines)


def write_liked(
    root: Path,
    *,
    month: str | None = None,
    now: dt.datetime | None = None,
    client: llm.Client | None = None,
) -> LikedResult:
    """更新（或新建）这个月的「我在意的新闻」。只改标记之间；标记或 YAML 坏了不碰文件。"""
    now = (now or dt.datetime.now(dt.UTC)).astimezone(dt.UTC)
    tz = load_config(root).timezone
    if month is None:
        month = now.astimezone(tz).strftime("%Y-%m")
    if not _MONTH.match(month):
        raise ReadingError(tr("月份要写成 2026-11 这样：{month}", month=month))
    year, number = (int(x) for x in month.split("-"))
    end = _bounds((year, number), tz)[1]
    signals = report(root, now=min(now, end), client=client, save=True).signals
    items = liked(signals, month, tz)
    result = LikedResult(month, len(items))
    block = render_liked(items, tz)
    stamp = now.replace(microsecond=0)
    existing = find_liked(root, month)
    if existing is not None:
        result.path = existing.relative_to(root).as_posix()
        try:
            raw = existing.read_bytes().decode("utf-8")
            text = update_frontmatter(raw, {"updated": stamp})
            body = parse_text(text, existing).body
        except (FrontmatterError, UnicodeDecodeError) as exc:
            result.skipped = f"{existing.name} 的 YAML 读不了，没有改动它：{exc}"
            return result
        head = text[: len(text) - len(body)]
        starts, ends = list(_START_RE.finditer(body)), list(_END_RE.finditer(body))
        if len(starts) != 1 or len(ends) != 1 or starts[0].start() > ends[0].start():
            result.skipped = f"{existing.name} 里的标记缺失或重复，没有改动它"
            return result
        atomic_write(existing, head + body[: starts[0].start()] + block + body[ends[0].end() :])
        return result
    if not items:
        return result
    title = f"{LIKED_TITLE} {month}"
    meta: dict[str, Any] = {
        "schema": SCHEMA_VERSION,
        "id": new_id(EntryType.note.value, stamp),
        "type": EntryType.note.value,
        "title": title,
        "created": stamp,
        "updated": stamp,
        "status": Status.inbox.value,
        "tags": [],
        "source": LIKED_SOURCE,
        "month": month,
    }
    folder = root / dir_for(EntryType.note.value)
    folder.mkdir(parents=True, exist_ok=True)
    target = folder / f"{title}.md"
    try:
        create_new(target, render_document(meta, f"# {title}\n\n{block}\n"))
    except FileExistsError:
        result.skipped = f"{target.name} 已经存在，但不是程序写的「{LIKED_TITLE}」，没有改动它"
        return result
    result.path, result.created = target.relative_to(root).as_posix(), True
    return result


def find_liked(root: Path, month: str) -> Path | None:
    """按 source 和 month 找（你改了文件名也认得）。"""
    folder = root / dir_for(EntryType.note.value)
    for path in sorted(folder.glob("*.md")) if folder.is_dir() else []:
        try:
            meta = read_document(path).meta
        except FrontmatterError:
            if path.stem == f"{LIKED_TITLE} {month}":
                return path  # YAML 坏了也是它：交给调用的地方报跳过
            continue
        if meta.get("source") == LIKED_SOURCE and str(meta.get("month")) == month:
            return path
    return None


# ---------- 时间 ----------


def _aware(value: Any) -> dt.datetime | None:
    if isinstance(value, dt.datetime):
        when = value
    elif isinstance(value, str) and value.strip():
        try:
            when = dt.datetime.fromisoformat(value.strip().replace("Z", "+00:00"))
        except ValueError:
            return None
    else:
        return None
    return (when if when.tzinfo else when.replace(tzinfo=dt.UTC)).astimezone(dt.UTC)


def _month_of(when: dt.datetime, tz: dt.tzinfo | None) -> tuple[int, int]:
    local = when.astimezone(tz)
    return local.year, local.month


def _next(month: tuple[int, int]) -> tuple[int, int]:
    year, number = month
    return (year + 1, 1) if number == 12 else (year, number + 1)


def _bounds(month: tuple[int, int], tz: dt.tzinfo | None) -> tuple[dt.datetime, dt.datetime]:
    """这个月在 vault 时区里的开始和结束，换成 UTC。"""
    zone = tz or dt.UTC
    year, number = month
    nxt_year, nxt = _next(month)
    begin = dt.datetime(year, number, 1, tzinfo=zone).astimezone(dt.UTC)
    end = dt.datetime(nxt_year, nxt, 1, tzinfo=zone).astimezone(dt.UTC)
    return begin, end
