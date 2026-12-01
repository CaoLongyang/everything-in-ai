"""今天的几条、每条三句话（docs/specs/headline-radar.delta-brief.md，实现决定见 ADR 0013）。

- `choose`：每天从大事里挑几条，当天固定（数据库 `daily` 表）；挑过的除非有新进展不再挑。
- 三句话写在大事文件两条标记之间；有新进展时重写，上一次的留在「之前」。
- 发给 AI 的只有报道的标题、摘要，和画像「兴趣」一章里与这条最像的几个要点。
"""

from __future__ import annotations

import datetime as dt
import re
from collections.abc import Sequence
from dataclasses import dataclass, field
from pathlib import Path
from typing import TYPE_CHECKING, Any

from pydantic import BaseModel

from eia import llm
from eia.db import database
from eia.db.schema import DatabaseError
from eia.i18n import tr
from eia.privacy import scrub
from eia.schema.io import FrontmatterError, atomic_write, parse_text, update_frontmatter

if TYPE_CHECKING:
    from eia.headlines.rank import Ranked

PICK, EXPLORE, PROGRESS = "推荐", "换口味", "新进展"
PER_DIRECTION = 2  # 同一个方向最多挑几条
PROGRESS_PUBLISHERS = 2  # 上次之后至少这么多家又发了报道，才算有新进展
POINTS = 3  # 最多发几个画像要点
POINT_MIN = 0.4  # 和标题的相似度低于它的要点不发（bge-m3 上短标题和要点一般只有 0.3–0.45）
POINT_CHARS = 100
REPORTS = 8  # 每条最多发几家的报道
SUMMARY_CHARS = 300
EARLIER_KEPT = 3
NO_RELATION = "和你的兴趣关系不大。"
ONLY_TITLE = "报道里只有标题，细节还不清楚。"

BRIEF_START = "<!-- eia:brief:start 这一段由 eia headlines brief 生成，重新运行时会被替换 -->"
BRIEF_END = "<!-- eia:brief:end -->"
_START_RE = re.compile(r"^<!-- eia:brief:start\b.*-->[ \t]*\r?$", re.MULTILINE)
_END_RE = re.compile(r"^<!-- eia:brief:end -->[ \t]*\r?$", re.MULTILINE)
_HEADLINE_RE = re.compile(r"^<!-- eia:headline:start\b", re.MULTILINE)
LABELS = {"new": "这次新的", "what": "发生了什么", "why": "为什么重要", "you": "和你有什么关系"}
EARLIER = "#### 之前"

SYSTEM = f"""你在帮一个人看新闻。每条新闻给你几家媒体的标题和摘要，请用中文写三句话：
- what：发生了什么。一两句，谁、做了什么、结果。只用给你的报道，不补报道里没有的细节；
  报道只有标题、看不出细节时，写「{ONLY_TITLE}」。
- why：为什么重要。一句，影响到谁、可能会怎样。
- you：和你有什么关系。一句，用「你」称呼读者，只根据「和读者有关的要点」写；
  要点其实和这条新闻没关系，就写「{NO_RELATION}」，不要硬找理由。没给要点时留空。
- new：只有给了「上次写的」才写，一句，只写比上次多出来的事实；没有新东西就留空。
英文报道也写成中文。每条按给的 id 原样返回。"""


class BriefError(Exception):
    pass


@dataclass
class Brief:
    what: str
    why: str
    you: str
    new: str = ""
    earlier: list[str] = field(default_factory=list)

    def fields(self) -> dict[str, str]:
        return {"new": self.new, "what": self.what, "why": self.why, "you": self.you}


@dataclass
class Target:
    headline: Ranked
    path: Path
    reports: list[str]  # 「媒体：标题 —— 摘要」
    points: list[str]
    previous: Brief | None


@dataclass
class Plan:
    targets: list[Target]
    text: str  # 会发给 AI 的全文；没有要写的时为空


@dataclass
class BriefResult:
    written: list[str] = field(default_factory=list)
    skipped: list[tuple[str, str]] = field(default_factory=list)


# ---------- 三句话在文件里的样子 ----------


def _one_line(text: str) -> str:
    return " ".join(text.split())


def render_brief(brief: Brief) -> str:
    lines = [BRIEF_START, ""]
    for key, value in brief.fields().items():
        if value:
            lines += [f"**{LABELS[key]}**：{_one_line(value)}", ""]
    if brief.earlier:
        lines += [EARLIER, "", *(f"- {_one_line(e)}" for e in brief.earlier), ""]
    lines.append(BRIEF_END)
    return "\n".join(lines)


def parse_brief(body: str) -> Brief | None:
    """读两条标记之间的三句话；没有、或者标记坏了返回 None。"""
    span = _span(body)
    if span is None:
        return None
    found: dict[str, str] = {}
    earlier: list[str] = []
    in_earlier = False
    for line in body[span[0] : span[1]].splitlines():
        text = line.strip()
        if text == EARLIER:
            in_earlier = True
        elif in_earlier:
            if text.startswith("- "):
                earlier.append(text[2:])
        else:
            for key, label in LABELS.items():
                if text.startswith(f"**{label}**："):
                    found[key] = text.removeprefix(f"**{label}**：").strip()
    if not found.get("what"):
        return None
    get = found.get
    return Brief(found["what"], get("why", ""), get("you", ""), get("new", ""), earlier)


def _span(body: str) -> tuple[int, int] | None:
    starts, ends = list(_START_RE.finditer(body)), list(_END_RE.finditer(body))
    if len(starts) != 1 or len(ends) != 1 or starts[0].start() > ends[0].start():
        return None
    end = ends[0].end() - 1 if ends[0].group(0).endswith("\r") else ends[0].end()
    return starts[0].start(), end


def place_brief(text: str, path: Path, brief: Brief) -> str:
    """换掉标记之间的内容；还没有就放在报道列表前面。标记外逐字节不变。"""
    body = parse_text(text, path).body
    head = text[: len(text) - len(body)]
    block = render_brief(brief)
    if "\r\n" in body:
        block = block.replace("\n", "\r\n")
    starts, ends = list(_START_RE.finditer(body)), list(_END_RE.finditer(body))
    if starts or ends:
        span = _span(body)
        if span is None:
            raise ValueError(tr("brief 标记缺失、重复或顺序不对"))
        return head + body[: span[0]] + block + body[span[1] :]
    newline = "\r\n" if "\r\n" in body else "\n"
    match = _HEADLINE_RE.search(body)
    if match is None:
        return head + body.rstrip() + newline + newline + block + newline
    at = match.start()
    return head + body[:at] + block + newline + newline + body[at:]


# ---------- 新进展、今天挑哪几条 ----------


def _time(value: object) -> dt.datetime | None:
    if isinstance(value, dt.datetime):
        return value if value.tzinfo else None
    try:
        found = dt.datetime.fromisoformat(str(value))
    except ValueError:
        return None
    return found if found.tzinfo else None


def has_progress(headline: Ranked, since: dt.datetime) -> bool:
    """since 之后至少 2 家又发了报道。只是又一家转载不算。"""
    later = set()
    for source in headline.sources:
        when = _time(source.get("published"))
        if when is not None and when > since:
            later.add(source.get("publisher"))
    return len(later) >= PROGRESS_PUBLISHERS


def _since(headline: Ranked, last_day: str, tz: dt.tzinfo) -> dt.datetime:
    """从什么时候起算新进展：上次写三句话的时间（如果是在上次挑中那天或之后），否则挑中那天结束时。"""
    day = dt.date.fromisoformat(last_day)
    start = dt.datetime.combine(day, dt.time(), tzinfo=tz)
    briefed = _time(headline.briefed)
    if briefed is not None and briefed >= start:
        return briefed
    return start + dt.timedelta(days=1)


def choose(
    root: Path,
    headlines: Sequence[Ranked],
    explore: Ranked | None,
    hidden: set[str],
    *,
    now: dt.datetime,
    tz: dt.tzinfo | None,
    count: int,
    save: bool,
) -> list[Ranked]:
    """今天的几条：一天里第一次排序时定下来，之后照记下来的给。"""
    if count <= 0 or not headlines:
        return []
    zone = tz or dt.UTC
    today = now.astimezone(zone).date().isoformat()
    by_id = {h.id: h for h in headlines}
    try:
        with database(root, readonly=not save) as conn:
            rows = conn.execute(
                "SELECT key, reason FROM daily WHERE day = ? ORDER BY slot", (today,)
            ).fetchall()
            history = {
                str(r[0]): str(r[1])
                for r in conn.execute(
                    "SELECT key, MAX(day) FROM daily WHERE day < ? GROUP BY key", (today,)
                )
            }
    except DatabaseError:
        rows, history = [], {}
    if rows:
        kept: list[Ranked] = []
        for key, reason in rows:
            if key in by_id:
                by_id[key].daily = str(reason)
                kept.append(by_id[key])
        return kept

    def reason_for(headline: Ranked) -> str:
        if headline.direction in hidden:
            return ""
        last = history.get(headline.id)
        if last is None:
            return EXPLORE if headline is explore else PICK
        return PROGRESS if has_progress(headline, _since(headline, last, zone)) else ""

    rest = sorted(
        (h for h in headlines if h is not explore),
        key=lambda h: (h.score, h.count, h.updated),
        reverse=True,
    )
    picked: list[Ranked] = []
    per: dict[str, int] = {}
    for headline in [explore, *rest] if explore else rest:
        reason = reason_for(headline)
        if not reason or per.get(headline.direction, 0) >= PER_DIRECTION:
            continue
        headline.daily = reason
        picked.append(headline)
        per[headline.direction] = per.get(headline.direction, 0) + 1
        if len(picked) >= count:
            break
    if save and picked:
        with database(root) as conn:
            conn.executemany(
                "INSERT OR REPLACE INTO daily VALUES (?, ?, ?, ?)",
                [(today, h.id, n, h.daily) for n, h in enumerate(picked)],
            )
    return picked


# ---------- 发给 AI ----------


class _One(BaseModel):
    id: str
    what: str
    why: str
    you: str = ""
    new: str = ""


class _Reply(BaseModel):
    items: list[_One]


def _folder(root: Path) -> Path:
    from eia.schema.model import EntryType
    from eia.schema.vault import dir_for

    return root / dir_for(EntryType.headline.value)


def _points(root: Path, titles: Sequence[str], client: llm.Client | None) -> list[list[str]]:
    """每个标题：画像兴趣一章里最像的几个要点。没有画像、没配向量模型时都是空的。"""
    from eia.interests.config import InterestsError
    from eia.interests.layers import interest_points

    points = interest_points(root)
    if not points or not titles:
        return [[] for _ in titles]
    try:
        import numpy as np

        from eia.interests.vectors import embed_client, embed_texts

        client = client or embed_client(root)

        def unit(rows: list[list[float]]) -> Any:
            matrix = np.asarray(rows, dtype=float)
            return matrix / np.clip(np.linalg.norm(matrix, axis=1, keepdims=True), 1e-12, None)

        sims = (
            unit(embed_texts(root, client, list(titles)))
            @ unit(embed_texts(root, client, points)).T
        )
    except (ImportError, InterestsError, llm.LLMError):
        return [[] for _ in titles]
    found: list[list[str]] = []
    for row in sims:
        order = sorted(range(len(points)), key=lambda n: float(row[n]), reverse=True)
        close = [n for n in order[:POINTS] if float(row[n]) >= POINT_MIN]
        found.append([scrub(points[n])[:POINT_CHARS] for n in close])
    return found


def plan(
    root: Path,
    *,
    now: dt.datetime | None = None,
    keys: Sequence[str] = (),
    client: llm.Client | None = None,
) -> Plan:
    """今天挑中的里，还没写过、或者上次写完之后有了新进展的。keys 给了只看这几条。"""
    from eia.headlines.rank import rank
    from eia.headlines.store import load_items
    from eia.headlines.urls import url_key

    now = (now or dt.datetime.now(dt.UTC)).astimezone(dt.UTC)
    ranking = rank(root, now=now, client=client)
    picks = [h for h in ranking.daily if not keys or h.id in keys]
    chosen: list[tuple[Ranked, Path, Brief | None]] = []
    for headline in picks:
        path = _folder(root) / headline.file
        try:
            previous = parse_brief(parse_text(path.read_bytes().decode("utf-8"), path).body)
        except (OSError, UnicodeDecodeError, FrontmatterError):
            continue
        briefed = _time(headline.briefed)
        if previous is not None and (briefed is None or not has_progress(headline, briefed)):
            continue
        chosen.append((headline, path, previous))
    if not chosen:
        return Plan([], "")
    summaries = {url_key(i.url): i.summary for i in load_items(root)}
    points = _points(root, [h.title for h, _, _ in chosen], client)
    targets: list[Target] = []
    for (headline, path, previous), close in zip(chosen, points, strict=True):
        reports = []
        for source in headline.sources[-REPORTS:]:
            line = f"{source.get('publisher')}：{_one_line(str(source.get('title') or ''))}"
            summary = _one_line(summaries.get(url_key(str(source.get("url"))), ""))
            if summary and summary not in line:
                line += f" —— {summary[:SUMMARY_CHARS]}"
            reports.append(line)
        targets.append(Target(headline, path, reports, close, previous))
    return Plan(targets, _prompt(targets))


def _prompt(targets: Sequence[Target]) -> str:
    parts = [f"今天要写 {len(targets)} 条。"]
    for target in targets:
        lines = ["---", f"[id] {target.headline.id}", "报道："]
        lines += [f"- {r}" for r in target.reports]
        if target.points:
            lines.append("和读者有关的要点（只用这些写 you）：")
            lines += [f"- {p}" for p in target.points]
        if target.previous is not None:
            lines.append(f"上次写的：{target.previous.what}")
        parts.append("\n".join(lines))
    return "\n\n".join(parts)


def run(
    root: Path,
    plan_: Plan,
    *,
    now: dt.datetime | None = None,
    client: llm.Client | None = None,
) -> BriefResult:
    """发一次请求写完，写进各自的大事文件。"""
    result = BriefResult()
    if not plan_.targets:
        return result
    now = (now or dt.datetime.now(dt.UTC)).astimezone(dt.UTC).replace(microsecond=0)
    client = client or llm.get_client(root)
    reply = client.complete_json(plan_.text, _Reply, system=SYSTEM)
    answers = {item.id.strip(): item for item in reply.items}
    for target in plan_.targets:
        rel = target.path.relative_to(root).as_posix()
        answer = answers.get(target.headline.id)
        if answer is None or not answer.what.strip():
            result.skipped.append((rel, "AI 没写这一条"))
            continue
        brief = _brief_from(answer, target)
        try:
            raw = target.path.read_bytes().decode("utf-8")
            text = update_frontmatter(raw, {"briefed": now})
            text = place_brief(text, target.path, brief)
        except (OSError, UnicodeDecodeError, FrontmatterError, ValueError) as exc:
            result.skipped.append((rel, f"{exc}，文件未改动"))
            continue
        atomic_write(target.path, text)
        result.written.append(rel)
    return result


def _brief_from(answer: _One, target: Target) -> Brief:
    you = answer.you.strip() if target.points else ""
    earlier: list[str] = []
    new = ""
    if target.previous is not None:
        new = answer.new.strip()
        when = _time(target.headline.briefed)
        label = when.strftime("%m-%d") if when else "以前"
        earlier = [f"**{label}** {target.previous.what}", *target.previous.earlier]
    return Brief(
        what=answer.what.strip(),
        why=answer.why.strip(),
        you=you or NO_RELATION,
        new=new,
        earlier=earlier[:EARLIER_KEPT],
    )


# ---------- 这不是同一件事 ----------


def split(root: Path, key: str, direction: str, *, now: dt.datetime | None = None) -> str:
    """把这条最后一次并进来的报道拆成新的大事，记一条 split 动作。返回新文件的相对路径。"""
    from eia.headlines import rank as rank_mod
    from eia.headlines.writer import SplitError, split_last
    from eia.schema.vault import VaultError, load_config

    now = (now or dt.datetime.now(dt.UTC)).astimezone(dt.UTC)
    found = [h for h in rank_mod.load_headlines(root) if h.id == key]
    if not found:
        raise BriefError(tr("找不到这条大事：{key}", key=key))
    try:
        tz = load_config(root).timezone
    except VaultError:
        tz = None
    try:
        created = split_last(root, _folder(root) / found[0].file, now=now, tz=tz)
    except SplitError as exc:
        raise BriefError(str(exc)) from exc
    rank_mod.record(root, key, direction, rank_mod.SPLIT, now=now, title=found[0].title)
    return created
