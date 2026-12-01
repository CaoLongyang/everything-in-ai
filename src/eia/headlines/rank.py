"""大事按兴趣方向归类、排版，方向权重随使用调整（docs/specs/headline-radar.delta-rank.md）。

推荐分 = 方向权重 × 兴趣相似度。归类和相似度都用本机向量模型算，显示时算、不写进大事文件。
动作（点开、多看、少看、不看这类、读了、划走、复制链接）记在 vault 的
interests/headline-events.jsonl，权重随时从它重新算；剪藏和「问了 AI」不写进记录，
算的时候从文件现算（profile.delta-reading.md 第 2 节）。
"""

from __future__ import annotations

import datetime as dt
import json
from collections.abc import Iterable, Sequence
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from eia import llm
from eia.headlines.brief import parse_brief
from eia.i18n import tr
from eia.interests.config import DIRECTIONS, OTHER, Interest, InterestsError
from eia.schema.io import FrontmatterError, atomic_write, read_document
from eia.schema.model import EntryType
from eia.schema.vault import dir_for

# 每个大方向自带的关键词（中英文都有：大事标题多是英文）。再加上你在这个方向下的话题名。
DIRECTION_WORDS: dict[str, str] = {
    "科技": "科技 手机 芯片 互联网 软件 硬件 technology smartphone chip internet software apple",
    "AI": "人工智能 大模型 AI artificial intelligence OpenAI chatbot LLM",
    "编程": "编程 开发者 代码 开源 programming developer code open source github",
    "理财": "理财 投资 股票 基金 利率 储蓄 investing stocks funds interest rates savings",
    "商业": "商业 公司 企业 上市 并购 贸易 关税 business company IPO merger trade tariff",
    "时事": "政治 选举 政府 法院 警方 犯罪 抗议 politics election government court police",
    "国际": "国际 战争 军事 外交 峰会 冲突 袭击 war military diplomacy summit conflict troops",
    "科学": "科学 研究 太空 天文 物理 气候 science research space NASA physics climate",
    "健康": "健康 医疗 疾病 疫苗 医院 癌症 health medical disease vaccine hospital cancer",
    "体育": "体育 足球 篮球 板球 比赛 球队 联赛 sports football soccer cricket match league",
    "游戏": "游戏 电子游戏 主机 电竞 video games console esports nintendo playstation",
    "音乐": "音乐 歌手 乐队 演唱会 专辑 music singer band concert album",
    "影视": "电影 电视剧 纪录片 明星 演员 film movie TV series documentary actor",
    "读书": "读书 书籍 作家 小说 出版 books author novel publishing literature",
    "历史": "历史 纪念 周年 考古 history anniversary memorial archaeology",
    "哲学": "哲学 思想 伦理 philosophy ethics thinker",
    "宗教信仰": "宗教 教会 教皇 信仰 基督教 religion church pope faith christian",
    "教育": "教育 学校 大学 学生 考试 education school university students exam",
    "旅行": "旅行 旅游 航班 机场 酒店 travel tourism flights airport hotel",
    "汽车": "汽车 电动车 驾驶 车企 car electric vehicle driving automaker",
    "美食": "美食 餐厅 烹饪 食物 food restaurant cooking cuisine",
}
FLOOR = 0.35  # 最高分也低于它：哪个方向都不太像，归「时事」或「国际」（取更像的）
FALLBACKS = ("时事", "国际")
ON, OFF = 1.0, 0.5  # 起点：在用的方向、其他方向
OPEN, LIKE, DISLIKE, HIDE, RESTORE = "open", "like", "dislike", "hide", "restore"
READ, SKIP, SHARE = "read", "skip", "share"
SPLIT = "split"  # 「这不是同一件事」：只是记一笔，不改权重
CLIP, ASKED = "clip", "asked"  # 程序从剪藏和对话里现算，不写进记录
STEPS = {
    OPEN: 0.05,
    LIKE: 0.15,
    DISLIKE: -0.15,
    READ: 0.05,
    SKIP: -0.01,
    SHARE: 0.15,
    CLIP: 0.2,
    ASKED: 0.2,
    SPLIT: 0.0,
}
ACTIONS = (OPEN, LIKE, DISLIKE, HIDE, RESTORE, READ, SKIP, SHARE, SPLIT)  # 能写进记录的
ONCE = (READ, SKIP, SHARE)  # 同一条只算一次
VOTES = (LIKE, DISLIKE)  # 同一条只算一票：再点同一个不算，改点另一个就换票
ENGAGED = (OPEN, READ, LIKE, DISLIKE, SHARE)  # 做过这些的不算「划走」
READ_MIN = 60  # 读了至少这么多秒才算「读了」
READ_CAP = 600  # 离开再久也只算 10 分钟
SKIP_DAYS = 3  # 在这么多个不同的日子出现过、一次都没点开，算划走
MAX_WEIGHT = 2.0
DECAY = 0.02  # 每过一天往起点挪 2%
CHANGE_DAYS = 7
RECENT = 10
LOWEST = 3  # 探索从权重最低的几个方向里挑
EVENTS = Path("interests") / "headline-events.jsonl"


class RankError(Exception):
    """动作写错了（没有这个动作、没有这个方向）。"""


@dataclass(frozen=True)
class Event:
    time: dt.datetime
    key: str  # 大事的 id；为你挑的那几篇是链接
    direction: str
    action: str
    seconds: int | None = None  # 只有 read：离开试用台多久
    title: str = ""  # 为你挑的那几篇没有大事文件，标题和链接记在这里
    url: str = ""

    def as_json(self) -> dict[str, Any]:
        data: dict[str, Any] = {
            "time": self.time.astimezone(dt.UTC).isoformat(),
            "key": self.key,
            "direction": self.direction,
            "action": self.action,
        }
        if self.seconds is not None:
            data["seconds"] = self.seconds
        if self.title:
            data["title"] = self.title
        if self.url:
            data["url"] = self.url
        return data


@dataclass
class Weight:
    direction: str
    value: float
    start: float
    hidden: bool = False
    change: float = 0.0  # 和 7 天前比


@dataclass
class Ranked:
    id: str
    file: str
    title: str
    count: int
    created: str
    updated: str
    sources: list[dict[str, str]]
    direction: str = ""
    interest: str = ""
    similarity: float = 0.0
    weight: float = 0.0
    score: float = 0.0
    explore: bool = False
    vote: str = ""  # 这条现在算的是多看还是少看，没点过为空
    brief: dict[str, str] = field(default_factory=dict)  # 三句话（headline-radar.delta-brief.md）
    briefed: str = ""  # 上次写三句话的时间
    daily: str = ""  # 今天挑中的原因（推荐 / 换口味 / 新进展），没挑中为空
    merged: bool = False  # 按标题并过别的报道，可以「这不是同一件事」


@dataclass
class Group:
    direction: str
    weight: float
    hidden: bool
    items: list[Ranked] = field(default_factory=list)


@dataclass
class Ranking:
    classified: bool  # False = 没配向量模型或连不上：没有归类，按家数排
    groups: list[Group]
    explore: Ranked | None
    weights: list[Weight]
    recent: list[tuple[Event, float, str]]  # 动作、改了多少、大事标题
    note: str = ""
    daily: list[Ranked] = field(default_factory=list)  # 今天的几条，也还在各自的组里


# ---------- 动作记录 ----------


def read_events(root: Path) -> list[Event]:
    path = root / EVENTS
    if not path.is_file():
        return []
    found: list[Event] = []
    for line in path.read_text(encoding="utf-8").splitlines():
        try:
            data: dict[str, Any] = json.loads(line)
            time = dt.datetime.fromisoformat(data["time"])
            seconds = data.get("seconds")
            event = Event(
                time,
                str(data["key"]),
                str(data["direction"]),
                str(data["action"]),
                int(seconds) if seconds is not None else None,
                str(data.get("title") or ""),
                str(data.get("url") or ""),
            )
        except (ValueError, KeyError, TypeError, AttributeError):
            continue  # 坏行跳过，不影响其他
        if event.action in ACTIONS and time.tzinfo is not None:
            found.append(event)
    return sorted(found, key=lambda e: e.time)


def record(
    root: Path,
    key: str,
    direction: str,
    action: str,
    *,
    now: dt.datetime | None = None,
    seconds: float | None = None,
    title: str = "",
    url: str = "",
) -> Event:
    if action not in ACTIONS:
        raise RankError(tr("没有这个动作：{action}", action=action))
    if direction not in (*DIRECTIONS, OTHER):
        raise RankError(tr("没有这个方向：{direction}", direction=direction))
    if action not in (HIDE, RESTORE) and not key.strip():
        raise RankError(tr("缺少是哪条大事"))
    if action == READ and (seconds is None or seconds < 0):
        raise RankError(tr("「读了」要带上读了多少秒"))
    event = Event(
        (now or dt.datetime.now(dt.UTC)).astimezone(dt.UTC),
        key,
        direction,
        action,
        min(READ_CAP, int(seconds)) if action == READ and seconds is not None else None,
        " ".join(title.split())[:200],
        url.strip()[:500],
    )
    path = root / EVENTS
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8", newline="\n") as handle:
        handle.write(json.dumps(event.as_json(), ensure_ascii=False) + "\n")
    return event


def note_seen(
    root: Path,
    shown: Iterable[tuple[str, str]],
    *,
    now: dt.datetime | None = None,
    tz: dt.tzinfo | None = None,
) -> list[Event]:
    """试用台上看得见的大事（key, 方向）记下今天出现过；第 3 个不同的日子还没点过的，记一条划走。"""
    from eia.db import database

    now = (now or dt.datetime.now(dt.UTC)).astimezone(dt.UTC)
    day = now.astimezone(tz).date().isoformat()
    pairs = {k: d for k, d in shown if k.strip() and d in (*DIRECTIONS, OTHER)}
    if not pairs:
        return []
    events = read_events(root)
    engaged = {e.key for e in events if e.action in ENGAGED}
    skipped = {e.key for e in events if e.action == SKIP}
    reached: list[tuple[str, str]] = []
    with database(root) as conn:
        for key, direction in pairs.items():
            conn.execute(
                "INSERT OR IGNORE INTO seen (key, day, direction) VALUES (?, ?, ?)",
                (key, day, direction),
            )
            if key in engaged or key in skipped:
                continue
            (days,) = conn.execute("SELECT COUNT(*) FROM seen WHERE key = ?", (key,)).fetchone()
            if days >= SKIP_DAYS:
                reached.append((key, direction))
    return [record(root, key, direction, SKIP, now=now) for key, direction in reached]


def clear_events(root: Path) -> bool:
    """清空推荐记录：原文件改名成 .bak 留着（只留最近一份），权重回到起点。"""
    path = root / EVENTS
    if not path.is_file():
        return False
    backup = path.with_suffix(".bak.jsonl")
    atomic_write(backup, path.read_bytes().decode("utf-8"))
    path.unlink()
    return True


# ---------- 权重 ----------


def starts(interests: Sequence[Interest]) -> dict[str, float]:
    """起点：你在用的兴趣所在的方向 1.0，其他 0.5。"""
    used = {i.direction or OTHER for i in interests}
    return {d: ON if d in used else OFF for d in (*DIRECTIONS, OTHER)}


def replay(
    events: Sequence[Event], start: dict[str, float], now: dt.datetime
) -> tuple[dict[str, Weight], list[tuple[Event, float]]]:
    """按时间重放动作，返回每个方向的权重和每条动作改了多少。"""
    value = dict(start)
    hidden: set[str] = set()
    last: dict[str, dt.datetime] = {}
    opened: set[tuple[str, dt.date]] = set()
    once: set[tuple[str, str]] = set()
    votes: dict[tuple[str, str], str] = {}
    applied: list[tuple[Event, float]] = []

    def settle(direction: str, until: dt.datetime) -> None:
        since = last.get(direction)
        if since is not None and until > since:
            days = (until - since).total_seconds() / 86400
            base = start.get(direction, OFF)
            value[direction] = base + (value[direction] - base) * (1 - DECAY) ** days
        last[direction] = until

    for event in events:
        if event.time > now:
            break
        direction = event.direction
        value.setdefault(direction, start.get(direction, OFF))
        start.setdefault(direction, OFF)
        settle(direction, event.time)
        before = 0.0 if direction in hidden else value[direction]
        if event.action == HIDE:
            hidden.add(direction)
        elif event.action == RESTORE:
            hidden.discard(direction)
            value[direction] = start[direction]
        else:
            step = _step(event, opened, once, votes)
            if not step:
                applied.append((event, 0.0))
                continue
            value[direction] = min(MAX_WEIGHT, max(0.0, value[direction] + step))
        after = 0.0 if direction in hidden else value[direction]
        applied.append((event, round(after - before, 4)))
    for direction in value:
        settle(direction, now)
    weights = {
        d: Weight(d, 0.0 if d in hidden else round(v, 4), start[d], d in hidden)
        for d, v in value.items()
    }
    return weights, applied


def _step(
    event: Event,
    opened: set[tuple[str, dt.date]],
    once: set[tuple[str, str]],
    votes: dict[tuple[str, str], str],
) -> float:
    """这条动作给权重加多少。

    点开同一条一天一次；读了（够 60 秒）、划走、复制链接同一条只算一次；
    多看 / 少看同一条只算一票，重复点不算，改点另一个就把上一票换掉。
    """
    step = STEPS[event.action]
    if event.action == OPEN:
        day = (event.key, event.time.date())
        if day in opened:
            return 0.0
        opened.add(day)
        return step
    if event.action == READ and (event.seconds or 0) < READ_MIN:
        return 0.0
    if event.action in VOTES:
        mark = (event.key, event.direction)
        before = votes.get(mark)
        if before == event.action:
            return 0.0
        votes[mark] = event.action
        return step - (STEPS[before] if before else 0.0)
    if event.action in ONCE:
        mark = (event.key, event.action)
        if mark in once:
            return 0.0
        once.add(mark)
    return step


def votes_of(events: Sequence[Event]) -> dict[str, str]:
    """每条现在算的那一票（多看或少看）。"""
    votes: dict[str, str] = {}
    for event in events:
        if event.action in VOTES:
            votes[event.key] = event.action
    return votes


def current_weights(
    events: Sequence[Event], start: dict[str, float], now: dt.datetime
) -> tuple[list[Weight], list[tuple[Event, float]]]:
    """现在的权重（带 7 天变化），从高到低；同分按固定方向的顺序。"""
    weights, applied = replay(events, dict(start), now)
    earlier, _ = replay(events, dict(start), now - dt.timedelta(days=CHANGE_DAYS))
    order = {d: n for n, d in enumerate((*DIRECTIONS, OTHER))}
    for direction, weight in weights.items():
        weight.change = round(weight.value - earlier[direction].value, 4)
    listed = sorted(
        weights.values(), key=lambda w: (w.hidden, -w.value, order.get(w.direction, 99))
    )
    return listed, applied


# ---------- 归类和排序 ----------


def load_headlines(root: Path) -> list[Ranked]:
    folder = root / dir_for(EntryType.headline.value)
    found: list[Ranked] = []
    for path in sorted(folder.glob("*.md")) if folder.is_dir() else []:
        try:
            document = read_document(path)
        except FrontmatterError:
            continue
        meta = document.meta
        if meta.get("type") != EntryType.headline.value:
            continue
        sources = [s for s in meta.get("sources") or [] if isinstance(s, dict)]
        brief = parse_brief(document.body)
        found.append(
            Ranked(
                id=str(meta.get("id") or path.stem),
                file=path.name,
                title=str(meta.get("title") or path.stem),
                count=int(meta.get("independent_count") or 0),
                created=str(meta.get("created") or ""),
                updated=str(meta.get("updated") or ""),
                sources=[
                    {
                        "publisher": str(s.get("publisher") or ""),
                        "title": str(s.get("title") or s.get("url") or ""),
                        "url": str(s.get("url") or ""),
                        "published": str(s.get("published") or ""),
                    }
                    for s in sources
                ],
                brief=brief.fields() if brief else {},
                briefed=str(meta.get("briefed") or ""),
                merged=bool(meta.get("merges")),
            )
        )
    return found


def direction_texts(interests: Sequence[Interest]) -> dict[str, str]:
    """每个方向拿去比的文字：方向名 + 自带关键词 + 你在这个方向下的话题名。"""
    texts = {d: f"{d} {DIRECTION_WORDS[d]}" for d in DIRECTIONS}
    for interest in interests:
        if interest.topic and interest.direction in texts:
            texts[interest.direction] += f" {interest.name}"
    return texts


def rank(
    root: Path,
    *,
    now: dt.datetime | None = None,
    client: llm.Client | None = None,
    save: bool = True,
) -> Ranking:
    from eia.interests.layers import digest_interests

    now = (now or dt.datetime.now(dt.UTC)).astimezone(dt.UTC)
    headlines = load_headlines(root)
    try:
        interests = digest_interests(root, required=False, client=client, save=save)
    except InterestsError:
        interests = []
    events = read_events(root)
    titles = {h.id: h.title for h in headlines}
    votes = votes_of(events)
    for headline in headlines:
        headline.vote = votes.get(headline.id, "")

    def recent_of(applied: list[tuple[Event, float]]) -> list[tuple[Event, float, str]]:
        return [(e, d, e.title or titles.get(e.key, "")) for e, d in reversed(applied)][:RECENT]

    try:
        sims = _similarities(root, headlines, interests, client, save=save)
    except (ImportError, InterestsError, llm.LLMError) as exc:
        weights, applied = current_weights(events, starts(interests), now)
        group = Group("", 0.0, False, _ordered(headlines, by_score=False))
        return Ranking(False, [group], None, weights, recent_of(applied), note=f"没有归类：{exc}")

    from eia.headlines.reading import derived_events

    derived = derived_events(root, events, headlines, interests, client=client, save=save)
    events = sorted([*events, *derived], key=lambda e: e.time)
    weights, applied = current_weights(events, starts(interests), now)
    recent = recent_of(applied)
    by_name = {w.direction: w for w in weights}

    for headline, (direction, interest, similarity) in zip(headlines, sims, strict=True):
        weight = by_name[direction]
        headline.direction = direction
        headline.interest = interest
        headline.similarity = round(similarity, 3)
        headline.weight = weight.value
        headline.score = round(weight.value * headline.similarity, 3)

    explore = _explore(headlines, weights)
    groups: dict[str, Group] = {}
    for weight in weights:
        groups[weight.direction] = Group(weight.direction, weight.value, weight.hidden)
    for headline in headlines:
        if headline is not explore:
            groups[headline.direction].items.append(headline)
    for group in groups.values():
        group.items = _ordered(group.items, by_score=True)
    listed = [g for g in groups.values() if g.items]  # weights 已经是排好的顺序
    from eia.headlines.brief import choose

    daily = choose(
        root,
        headlines,
        explore,
        {w.direction for w in weights if w.hidden},
        now=now,
        tz=_timezone(root),
        count=_daily_count(root),
        save=save,
    )
    return Ranking(True, listed, explore, weights, recent, daily=daily)


def _timezone(root: Path) -> dt.tzinfo | None:
    from eia.schema.vault import VaultError, load_config

    try:
        return load_config(root).timezone
    except VaultError:
        return None


def _daily_count(root: Path) -> int:
    from eia.headlines.config import DAILY, HeadlinesConfigError, load_headlines_config

    try:
        return load_headlines_config(root).daily
    except HeadlinesConfigError:
        return DAILY


def _ordered(items: Sequence[Ranked], *, by_score: bool) -> list[Ranked]:
    """推荐分高的在前（不按分时跳过），再按几家在报、更新时间，都是从大到小。"""
    found = sorted(items, key=lambda h: h.updated, reverse=True)
    found.sort(key=lambda h: h.count, reverse=True)
    if by_score:
        found.sort(key=lambda h: h.score, reverse=True)
    return found


def _similarities(
    root: Path,
    headlines: Sequence[Ranked],
    interests: Sequence[Interest],
    client: llm.Client | None,
    *,
    save: bool,
) -> list[tuple[str, str, float]]:
    """每条大事：（方向，最像的兴趣名，和它的相似度）。"""
    return classify_titles(root, [h.title for h in headlines], interests, client, save=save)


def classify_titles(
    root: Path,
    titles: Sequence[str],
    interests: Sequence[Interest],
    client: llm.Client | None,
    *,
    save: bool,
) -> list[tuple[str, str, float]]:
    """每个标题：（方向，最像的兴趣名，和它的相似度）。大事和剪藏都用它归方向。"""
    import numpy as np

    from eia.interests.vectors import embed_client, embed_texts

    client = client or embed_client(root)
    if not titles:
        return []
    texts = direction_texts(interests)
    names = list(texts)

    def unit(rows: list[list[float]]) -> Any:
        matrix = np.asarray(rows, dtype=float)
        return matrix / np.clip(np.linalg.norm(matrix, axis=1, keepdims=True), 1e-12, None)

    title_vecs = unit(embed_texts(root, client, list(titles), save=save))
    direction_vecs = unit(embed_texts(root, client, list(texts.values()), save=save))
    to_direction = title_vecs @ direction_vecs.T
    if interests:
        interest_vecs = unit(embed_texts(root, client, [i.text for i in interests], save=save))
        to_interest = title_vecs @ interest_vecs.T
    found: list[tuple[str, str, float]] = []
    for row in range(len(titles)):
        scores = {name: float(to_direction[row, n]) for n, name in enumerate(names)}
        direction = max(scores, key=lambda d: scores[d])
        if scores[direction] < FLOOR:  # 哪个都不太像：时事、国际里挑更像的
            direction = max(FALLBACKS, key=lambda d: scores[d])
        if interests:
            closest = int(np.argmax(to_interest[row]))
            found.append(
                (direction, interests[closest].name, max(0.0, float(to_interest[row, closest])))
            )
        else:
            found.append((direction, "", 0.0))
    return found


def _explore(headlines: Sequence[Ranked], weights: Sequence[Weight]) -> Ranked | None:
    """从有大事、没收起、权重不是最高的方向里，取权重最低的几个，挑推荐分最高的一条。"""
    present = {h.direction for h in headlines}
    open_ones = [w for w in weights if not w.hidden and w.direction in present]
    top = max((w.value for w in open_ones), default=0.0)
    lowest = sorted((w for w in open_ones if w.value < top), key=lambda w: w.value)[:LOWEST]
    names = {w.direction for w in lowest}
    pool = [h for h in headlines if h.direction in names]
    if not pool:
        return None
    chosen = max(pool, key=lambda h: (h.score, h.count, h.updated))
    chosen.explore = True
    return chosen
