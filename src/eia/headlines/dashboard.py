"""兴趣看板（docs/specs/dashboard.md）。

`build` 从现有数据算出看板（动作记录、剪藏、问了 AI、daily / feedback / interest_history /
profile_gaps 表），`render` 写成 Markdown（文字图），`write_dashboard` 更新 `notes/兴趣看板.md`
标记之间的内容。试用台用 `as_json` 画真图表，数据是同一份。

全部在本机算，不调用文本模型。向量模型只在剪藏归方向、「问了 AI」、建议门槛里用到，
和排序用的是同一个；没配就跳过这几样。
"""

from __future__ import annotations

import datetime as dt
import math
import re
from collections import Counter, defaultdict
from collections.abc import Sequence
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any

from eia import llm
from eia.headlines import rank
from eia.headlines.rank import ASKED, CLIP, ENGAGED, LIKE, OPEN, READ, SHARE, Weight
from eia.headlines.reading import GAP_SOURCE, USEFUL, USELESS, Gathered, Signal, gather
from eia.interests.config import InterestsError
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

TITLE = "兴趣看板"
SOURCE = "eia-dashboard"
START = "<!-- eia:dashboard:start -->"
END = "<!-- eia:dashboard:end -->"
NOTE = "（标记之间由程序更新，本机统计、没有用 AI；标记外面写的笔记不会动）"
_START_RE = re.compile(r"^<!-- eia:dashboard:start -->[ \t]*\r?$", re.MULTILINE)
_END_RE = re.compile(r"^<!-- eia:dashboard:end -->[ \t]*\r?$", re.MULTILINE)

INTEREST = (OPEN, LIKE, USEFUL, SHARE, CLIP, ASKED)  # 「主动动作」：说明你对这一类有兴趣
WEEK_DAYS = 7
WEEKS = 12
RECENT_WEEKS = 4  # 「一句话」比的是最后 4 周和前 8 周
ACTIVE_DAYS = 28
DAILY_DAYS = 7
MAX_RATED = 10
MAX_CHANGES = 5
MAX_GAPS = 3
BAR = 10  # 权重 1.0 画几格
SPARK = "▁▂▃▄▅▆▇█"
ZERO = "·"
NO_INTEREST = "（没有归到兴趣）"
SOURCES = {
    "accept": "确认兴趣草稿",
    "layers": "选兴趣",
    "playground": "在试用台选",
    "suggest": "从画像更新",
}
GROWING, FADING, NEW, STEADY = "越来越多", "最近 4 周没看了", "新出现", "一直在看"


@dataclass
class WeekSummary:
    seen: int = 0  # 试用台上出现过的大事
    opened: int = 0  # 点开过的（大事和为你挑的）
    read_seconds: int = 0
    clips: int = 0
    asked: int = 0
    rated: int = 0
    useful: int = 0


@dataclass
class Trend:
    direction: str
    weeks: list[int]  # 从早到晚，每周主动动作数
    label: str


@dataclass
class DailyItem:
    title: str
    file: str  # 大事文件名（不带目录）
    direction: str
    reason: str
    opened: bool


@dataclass
class Rated:
    interest: str
    useful: int
    useless: int

    @property
    def rate(self) -> float:
        return self.useful / (self.useful + self.useless)


@dataclass
class Change:
    saved: str  # 本地日期
    source: str
    added: list[str]
    removed: list[str]
    first: bool = False


@dataclass
class Board:
    updated: str  # 本地时间，到分钟
    week: WeekSummary
    weights: list[Weight]
    active: dict[str, int]  # 方向 → 最近 4 周主动动作
    untouched: int  # 没列出来的方向（没动过、不在用）
    weeks: list[str]  # 每周第一天（本地日期），和 Trend.weeks 对齐
    trends: list[Trend]
    daily: list[tuple[str, list[DailyItem]]]  # 日期从近到远
    rated: list[Rated]
    rated_total: int
    min_score: float | None
    suggested: float | None
    changes: list[Change]
    gaps: list[str] = field(default_factory=list)


@dataclass
class WriteResult:
    path: str = ""
    created: bool = False
    skipped: str = ""


# ---------- 算 ----------


def build(
    root: Path,
    *,
    now: dt.datetime | None = None,
    client: llm.Client | None = None,
    save: bool = True,
) -> Board:
    now = (now or dt.datetime.now(dt.UTC)).astimezone(dt.UTC)
    tz = load_config(root).timezone
    found = gather(root, now=now, client=client, save=save)
    start = rank.starts(found.interests)
    weights, _ = rank.current_weights(found.events, start, now)
    active = _active(found.signals, now)
    shown = [
        w
        for w in weights
        if w.hidden or w.value != w.start or w.start == rank.ON or active.get(w.direction)
    ]
    weeks, trends = _trends(found.signals, now, tz)
    rated, total, min_score, suggested = _ratings(root, found, client)
    return Board(
        updated=now.astimezone(tz).strftime("%Y-%m-%d %H:%M"),
        week=_week(root, found.signals, now, tz),
        weights=shown,
        active=active,
        untouched=len(weights) - len(shown),
        weeks=weeks,
        trends=trends,
        daily=_daily(root, found, now, tz),
        rated=rated,
        rated_total=total,
        min_score=min_score,
        suggested=suggested,
        changes=_changes(root, tz),
        gaps=_gaps(root),
    )


def _counted(signal: Signal) -> bool:
    return signal.counted and signal.action in INTEREST


def _active(signals: Sequence[Signal], now: dt.datetime) -> dict[str, int]:
    since = now - dt.timedelta(days=ACTIVE_DAYS)
    return dict(Counter(s.direction for s in signals if s.time > since and _counted(s)))


def _week(
    root: Path, signals: Sequence[Signal], now: dt.datetime, tz: dt.tzinfo | None
) -> WeekSummary:
    from eia.db import database

    since = now - dt.timedelta(days=WEEK_DAYS)
    inside = [s for s in signals if since < s.time <= now]
    day = since.astimezone(tz).date().isoformat()
    with database(root) as conn:
        row = conn.execute("SELECT COUNT(DISTINCT key) FROM seen WHERE day > ?", (day,)).fetchone()
    return WeekSummary(
        seen=int(row[0]),
        opened=len({s.key for s in inside if s.action == OPEN}),
        read_seconds=sum(s.seconds or 0 for s in inside if s.action == READ and s.counted),
        clips=sum(s.action == CLIP for s in inside),
        asked=sum(s.action == ASKED for s in inside),
        rated=sum(s.action in (USEFUL, USELESS) for s in inside),
        useful=sum(s.action == USEFUL for s in inside),
    )


def _trends(
    signals: Sequence[Signal], now: dt.datetime, tz: dt.tzinfo | None
) -> tuple[list[str], list[Trend]]:
    """最近 12 周，每周一格（最后一格到 now 为止）。只列有动作的方向，按最近 4 周多少排。"""
    begin = now - dt.timedelta(days=WEEK_DAYS * WEEKS)
    counts: dict[str, list[int]] = defaultdict(lambda: [0] * WEEKS)
    for signal in signals:
        if begin < signal.time <= now and _counted(signal):
            index = min(WEEKS - 1, int((signal.time - begin) / dt.timedelta(days=WEEK_DAYS)))
            counts[signal.direction][index] += 1
    labels = [
        (begin + dt.timedelta(days=WEEK_DAYS * n, seconds=1)).astimezone(tz).date().isoformat()
        for n in range(WEEKS)
    ]
    trends = [Trend(d, weeks, label(weeks)) for d, weeks in counts.items()]
    trends.sort(key=lambda t: (-sum(t.weeks[-RECENT_WEEKS:]), -sum(t.weeks), t.direction))
    return labels, trends


def label(weeks: Sequence[int]) -> str:
    """程序按规则写的一句话（不用 AI）。"""
    early, late = weeks[:-RECENT_WEEKS], weeks[-RECENT_WEEKS:]
    if not sum(early):
        first = next(n for n, x in enumerate(weeks) if x) + 1
        return f"{NEW}（第 {first} 周起）"
    if not sum(late):
        return FADING
    if sum(late) / len(late) >= 2 * sum(early) / len(early):
        return GROWING
    return STEADY


def spark(weeks: Sequence[int]) -> str:
    """每格按这个方向自己的最大值缩放成 8 档；0 画成「·」。"""
    top = max(weeks, default=0)
    if not top:
        return ZERO * len(weeks)
    return "".join(SPARK[math.ceil(x / top * len(SPARK)) - 1] if x else ZERO for x in weeks)


def _daily(
    root: Path, found: Gathered, now: dt.datetime, tz: dt.tzinfo | None
) -> list[tuple[str, list[DailyItem]]]:
    from eia.db import database

    since = (now.astimezone(tz).date() - dt.timedelta(days=DAILY_DAYS - 1)).isoformat()
    with database(root) as conn:
        rows = conn.execute(
            "SELECT day, key, reason FROM daily WHERE day >= ? ORDER BY day DESC, slot",
            (since,),
        ).fetchall()
        directions = {
            str(k): str(d) for k, d in conn.execute("SELECT key, direction FROM seen").fetchall()
        }
    by_id = {h.id: h for h in found.headlines}
    engaged = {s.key for s in found.signals if s.action in ENGAGED}
    days: dict[str, list[DailyItem]] = {}
    for day, key, reason in rows:
        headline = by_id.get(key)
        if headline is None:
            continue  # 大事文件删掉了
        days.setdefault(day, []).append(
            DailyItem(
                headline.title,
                headline.file,
                directions.get(key, ""),
                reason,
                key in engaged,
            )
        )
    return list(days.items())


def _ratings(
    root: Path, found: Gathered, client: llm.Client | None
) -> tuple[list[Rated], int, float | None, float | None]:
    from eia.interests.config import load_digest_config
    from eia.interests.digest import SUGGEST_MIN_RATED, suggest_threshold
    from eia.interests.feedback import read_feedback

    rated = [f for f in read_feedback(root) if f.relevant is not None]
    groups: dict[str, Rated] = {}
    for item in rated:
        name = item.interest or NO_INTEREST
        group = groups.setdefault(name, Rated(name, 0, 0))
        if item.relevant:
            group.useful += 1
        else:
            group.useless += 1
    listed = sorted(groups.values(), key=lambda r: (-(r.useful + r.useless), r.interest))
    try:
        min_score: float | None = load_digest_config(root).min_score
    except InterestsError:
        min_score = None
    suggested = None
    if len(rated) >= SUGGEST_MIN_RATED and found.interests:
        try:
            from eia.interests.vectors import embed_client

            suggested = suggest_threshold(
                root, client or embed_client(root), found.interests, rated
            )
        except (ImportError, InterestsError, llm.LLMError):
            suggested = None
    return listed[:MAX_RATED], len(rated), min_score, suggested


def _names(interests: Sequence[dict[str, Any]]) -> list[str]:
    """快照里的话题名：两层的取 topics，以前一层的取 name。"""
    names: list[str] = []
    for direction in interests:
        topics = direction.get("topics")
        if isinstance(topics, list):
            names += [str(t.get("name")) for t in topics if isinstance(t, dict) and t.get("name")]
        elif direction.get("name"):
            names.append(str(direction["name"]))
    return list(dict.fromkeys(names))


def _changes(root: Path, tz: dt.tzinfo | None) -> list[Change]:
    from eia.db.history import snapshots

    found: list[Change] = []
    before: list[str] | None = None
    for saved, source, interests in snapshots(root):
        names = _names(interests)
        try:
            day = dt.datetime.fromisoformat(saved).astimezone(tz).date().isoformat()
        except ValueError:
            day = saved[:10]
        shown = SOURCES.get(source, source)
        if before is None:
            found.append(Change(day, shown, names, [], first=True))
        else:
            added = [n for n in names if n not in before]
            removed = [n for n in before if n not in names]
            if added or removed:
                found.append(Change(day, shown, added, removed))
        before = names
    return list(reversed(found))[:MAX_CHANGES]


def _gaps(root: Path) -> list[str]:
    from eia.db import database

    with database(root) as conn:
        rows = conn.execute(
            "SELECT text FROM profile_gaps WHERE profile = ? ORDER BY id DESC LIMIT ?",
            (GAP_SOURCE, MAX_GAPS),
        ).fetchall()
    return [str(r[0]) for r in rows]


# ---------- 写成 Markdown ----------


def _bar(value: float) -> str:
    return "█" * round(value * BAR)


def _change(value: float) -> str:
    if abs(value) < 0.005:
        return "—"
    return f"+{value:.2f}" if value > 0 else f"−{-value:.2f}"


def _link(item: DailyItem) -> str:
    stem = item.file.removesuffix(".md")
    title = item.title.replace("|", "｜").replace("[", "［").replace("]", "］")
    return f"[[{stem}|{title}]]"


def render(board: Board) -> str:
    out = [START, "", NOTE, "", f"更新于 {board.updated}", ""]
    week = board.week
    out += ["## 这一周", ""]
    if any(asdict(week).values()):
        minutes = round(week.read_seconds / 60)
        out.append(
            f"看到 {week.seen} 条大事，点开 {week.opened} 条（读了约 {minutes} 分钟），"
            f"剪藏 {week.clips} 篇，问了 AI {week.asked} 次；"
            f"评价 {week.rated} 条（有用 {week.useful}）。"
        )
    else:
        out.append("这一周还没有看新闻的记录。")
    out += ["", "## 兴趣分布", ""]
    if board.weights:
        out += ["| 方向 | 权重 | | 7 天 | 这 4 周主动动作 |", "|---|---|---|---|---|"]
        for w in board.weights:
            if w.hidden:
                out.append(f"| {w.direction} | 0（不看这类） | | | |")
                continue
            active = board.active.get(w.direction, 0)
            out.append(
                f"| {w.direction} | {w.value:.2f} | {_bar(w.value)} "
                f"| {_change(w.change)} | {active} |"
            )
        if board.untouched:
            out += ["", f"其余 {board.untouched} 个方向还没动过（{rank.OFF:.2f}）。"]
    else:
        out.append("还没有兴趣方向。")
    out += ["", f"## 最近 {WEEKS} 周", ""]
    if board.trends:
        out += [
            f"每格一周，从 {board.weeks[0]} 到现在；「{ZERO}」是这周没有。"
            "主动动作 = 点开、多看、有用、复制、剪藏、问了 AI。",
            "",
            "| 方向 | 每周主动动作 | 一句话 |",
            "|---|---|---|",
        ]
        out += [f"| {t.direction} | {spark(t.weeks)} | {t.label} |" for t in board.trends]
    else:
        out.append(f"最近 {WEEKS} 周还没有主动动作。")
    out += ["", f"## 每天挑的（最近 {DAILY_DAYS} 天）", ""]
    if board.daily:
        for day, items in board.daily:
            parts = []
            for item in items:
                notes = [x for x in (item.direction, _reason(item.reason)) if x]
                notes.append("点开了" if item.opened else "没点开")
                parts.append(f"{_link(item)}（{' · '.join(notes)}）")
            out.append(f"- {day[5:]} " + "、".join(parts))
    else:
        out.append("还没有每天挑的。")
    out += ["", "## 评价", ""]
    if board.rated:
        out += ["| 兴趣 | 有用 | 没用 | 有用的比例 |", "|---|---|---|---|"]
        out += [f"| {r.interest} | {r.useful} | {r.useless} | {r.rate:.0%} |" for r in board.rated]
        out += ["", _threshold(board)]
    else:
        out.append("还没有评价。")
    out += ["", "## 兴趣清单的变化", ""]
    if board.changes:
        for change in board.changes:
            if change.first:
                out.append(
                    f"- {change.saved} {change.source}：第一次保存，{len(change.added)} 个话题"
                )
                continue
            bits = []
            if change.added:
                bits.append("加了" + "、".join(f"「{n}」" for n in change.added))
            if change.removed:
                bits.append("去掉了" + "、".join(f"「{n}」" for n in change.removed))
            out.append(f"- {change.saved} {change.source}：{'，'.join(bits)}")
    else:
        out.append("还没有保存过兴趣清单。")
    out += ["", "## 说的和看的对不上", ""]
    if board.gaps:
        out += [f"- {g}" for g in board.gaps]
        out += ["", "（来自看新闻的记录；聊聊里会问你。）"]
    else:
        out.append("还没有发现对不上的地方。")
    out += ["", END]
    return "\n".join(out)


def _reason(reason: str) -> str:
    return "" if reason == "推荐" else reason


def _threshold(board: Board) -> str:
    from eia.interests.digest import SUGGEST_MIN_RATED

    now = f"（现在 {board.min_score:.2f}）" if board.min_score is not None else ""
    head = f"共 {board.rated_total} 条评价。"
    if board.rated_total < SUGGEST_MIN_RATED:
        return head + f"满 {SUGGEST_MIN_RATED} 条以后给建议门槛{now}。"
    if board.suggested is None:
        return head + f"这次算不出建议门槛（要用向量模型）{now}。"
    return head + f"建议门槛 {board.suggested:.2f}{now}。"


def as_json(board: Board) -> dict[str, Any]:
    """给试用台画图用。"""
    data = asdict(board)
    data["trends"] = [{**asdict(t), "spark": spark(t.weeks)} for t in board.trends]
    data["daily"] = [
        {"day": day, "items": [asdict(i) for i in items]} for day, items in board.daily
    ]
    data["rated"] = [{**asdict(r), "rate": r.rate} for r in board.rated]
    return data


# ---------- 写文件 ----------


def find(root: Path) -> Path | None:
    """按 source 找（你改了文件名也认得）。"""
    folder = root / dir_for(EntryType.note.value)
    for path in sorted(folder.glob("*.md")) if folder.is_dir() else []:
        try:
            if read_document(path).meta.get("source") == SOURCE:
                return path
        except FrontmatterError:
            continue
    return None


def write_dashboard(
    root: Path,
    *,
    now: dt.datetime | None = None,
    client: llm.Client | None = None,
) -> WriteResult:
    """更新（或新建）看板。只改标记之间；标记或 YAML 坏了不碰文件。"""
    now = (now or dt.datetime.now(dt.UTC)).astimezone(dt.UTC)
    block = render(build(root, now=now, client=client))
    stamp = now.replace(microsecond=0)
    existing = find(root)
    result = WriteResult()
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
    meta: dict[str, Any] = {
        "schema": SCHEMA_VERSION,
        "id": new_id(EntryType.note.value, stamp),
        "type": EntryType.note.value,
        "title": TITLE,
        "created": stamp,
        "updated": stamp,
        "status": Status.inbox.value,
        "tags": [],
        "source": SOURCE,
    }
    folder = root / dir_for(EntryType.note.value)
    folder.mkdir(parents=True, exist_ok=True)
    target = folder / f"{TITLE}.md"
    try:
        create_new(target, render_document(meta, f"# {TITLE}\n\n{block}\n"))
    except FileExistsError:
        result.skipped = f"{target.name} 已经存在，但不是程序写的「{TITLE}」，没有改动它"
        return result
    result.path, result.created = target.relative_to(root).as_posix(), True
    return result
