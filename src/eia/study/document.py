"""第 4 步后半：写清单文件；读上一版里你勾的方框（docs/specs/study-gaps.md 第 5、6 节）。

每次新建 `profile/学习弱点 <日期>.md`（note 类型，source: eia-study），不改旧版本。
"""

from __future__ import annotations

import datetime as dt
import re
from collections.abc import Sequence
from pathlib import Path
from typing import Any

from eia.i18n import tr
from eia.profile.document import ALIAS_CHARS, ChatLink
from eia.profile.material import PROFILE_DIR
from eia.schema.ids import new_id
from eia.schema.io import FrontmatterError, create_new, read_document, render_document
from eia.schema.model import SCHEMA_VERSION, EntryType, Status
from eia.study.extract import Found
from eia.study.rank import SAID_NOT_YET, Concept, Mark, mark_key

SOURCE = "eia-study"
TITLE = "学习弱点"
SHOWN = 15  # 每门课每一档最多列几个
QUOTES = 3
KNOWN_BOX = "我已经会了"
NOT_YET_BOX = "其实没懂"
OTHER = "其他"

_BOX = re.compile(
    r"^- \[(?P<box>[ xX])\] (?P<label>" + KNOWN_BOX + "|" + NOT_YET_BOX + r")｜"
    r"\*\*(?P<name>.+?)\*\*(?P<rest>.*)$"
)
_SAID_KNOWN = re.compile(r"你 (\d{4}-\d{2}-\d{2}) 说会了")


def latest_list(root: Path) -> Path | None:
    """profile/ 里最新一份清单（按 created）。读不了的文件跳过。"""
    folder = root / PROFILE_DIR
    best: tuple[str, Path] | None = None
    for path in sorted(folder.glob("*.md")) if folder.is_dir() else []:
        try:
            meta = read_document(path).meta
        except FrontmatterError:
            continue
        if meta.get("source") != SOURCE:
            continue
        created = str(meta.get("created") or "")
        if best is None or created > best[0]:
            best = (created, path)
    return best[1] if best else None


def read_marks(path: Path | None, tz: dt.tzinfo | None) -> dict[str, Mark]:
    """上一版里的表态，按概念名（归一后）。"""
    if path is None:
        return {}
    document = read_document(path)
    written = _day(document.meta.get("created"), tz)
    marks: dict[str, Mark] = {}
    for line in document.body.replace("\r\n", "\n").split("\n"):
        match = _BOX.match(line.strip())
        if match is None:
            continue
        checked = match["box"] in "xX"
        key = mark_key(match["name"])
        said = _SAID_KNOWN.search(match["rest"])
        if match["label"] == KNOWN_BOX:
            if checked:
                marks[key] = Mark("known", written)
            elif SAID_NOT_YET in match["rest"]:
                marks[key] = Mark("notyet")
        elif checked:
            marks[key] = Mark("notyet")
        elif said is not None:
            marks[key] = Mark("known", dt.date.fromisoformat(said[1]))
    return marks


def write_list(
    root: Path,
    groups: Sequence[tuple[str, list[Concept], list[Concept]]],
    *,
    links: dict[str, ChatLink],
    chats: int,
    moments: int,
    span: str,
    skipped: int,
    now: dt.datetime,
    tz: dt.tzinfo | None,
) -> Path:
    folder = root / PROFILE_DIR
    folder.mkdir(parents=True, exist_ok=True)
    day = now.astimezone(tz).date().isoformat()
    for number in range(1, 1000):
        title = f"{TITLE} {day}" if number == 1 else f"{TITLE} {day} {number}"
        path = folder / f"{title}.md"
        if path.exists():
            continue
        meta: dict[str, Any] = {
            "schema": SCHEMA_VERSION,
            "id": new_id(EntryType.note.value, now),
            "type": EntryType.note.value,
            "title": title,
            "created": now.replace(microsecond=0),
            "status": Status.inbox.value,
            "tags": [],
            "source": SOURCE,
        }
        body = render_body(
            title, groups, links=links, chats=chats, moments=moments, span=span, skipped=skipped
        )
        try:
            create_new(path, render_document(meta, body))
        except FileExistsError:
            continue
        return path
    raise FileExistsError(tr("{folder} 里今天的清单太多了", folder=folder))


def render_body(
    title: str,
    groups: Sequence[tuple[str, list[Concept], list[Concept]]],
    *,
    links: dict[str, ChatLink],
    chats: int,
    moments: int,
    span: str,
    skipped: int = 0,
) -> str:
    out = [
        f"# {title}",
        "",
        f"> 根据 {chats} 个对话里 {moments} 处「没看懂 / 为什么」整理（{span}）。",
        "> 概念名和「卡在哪」是 AI 的归纳；次数、日期是程序数的；原话可以点开核对。",
        f"> 没再继续问的算「懂了」。已经会了的勾「{KNOWN_BOX}」，其实没懂的勾「{NOT_YET_BOX}」，"
        "下次会挪过去。",
        *(
            [f"> 另有 {skipped} 个对话这次没认成（AI 的回复格式不对），下次生成时会重试。"]
            if skipped
            else []
        ),
    ]
    if not groups:
        out += ["", "（没有找到学习时卡住的地方）"]
    for course, repeated, understood in groups:
        out += ["", f"## {course or OTHER}"]
        if repeated:
            out += ["", "### 反复卡住", ""]
            for concept in repeated[:SHOWN]:
                out += _repeated(concept, links)
            if len(repeated) > SHOWN:
                out.append(f"- 还有 {len(repeated) - SHOWN} 个")
        if understood:
            out += ["", f"### 懂了（{len(understood)} 个）", ""]
            for concept in understood[:SHOWN]:
                out += _understood(concept, links)
            if len(understood) > SHOWN:
                out.append(f"- 还有 {len(understood) - SHOWN} 个")
    return "\n".join(out) + "\n"


def _repeated(concept: Concept, links: dict[str, ChatLink]) -> list[str]:
    head = (
        f"- [ ] {KNOWN_BOX}｜**{_name(concept.name)}** · 卡了 {len(concept.hits)} 次"
        f" · {concept.chats} 个对话 · 最近 {concept.last or '日期未知'}"
    )
    lines = [head + (f" · {concept.note}" if concept.note else "")]
    recent = concept.recent()
    stuck = next((h.stuck for h in recent if h.stuck), "")
    if stuck:
        lines.append(f"  - 卡在：{_one_line(stuck)}")
    lines += [f"  - 「{_one_line(h.quote)}」—— {_link(h, links)}" for h in recent[:QUOTES]]
    return lines


def _understood(concept: Concept, links: dict[str, ChatLink]) -> list[str]:
    rounds = f" · 卡了 {concept.rounds} 轮" if concept.rounds > 1 else ""
    head = f"- [ ] {NOT_YET_BOX}｜**{_name(concept.name)}**{rounds} · {concept.last or '日期未知'}"
    lines = [head + (f" · {concept.note}" if concept.note else "")]
    recent = concept.recent()
    stuck = next((h.stuck for h in recent if h.stuck), "")
    if stuck:
        lines.append(f"  - 卡在：{_one_line(stuck)}")
    clicked = next((h for h in recent if h.click), None)
    if clicked is not None:
        lines.append(
            f"  - 让你懂的那句（AI 的解释）：「{_one_line(clicked.click)}」—— "
            f"{_link(clicked, links)}"
        )
    else:
        lines.append(f"  - 「{_one_line(recent[0].quote)}」—— {_link(recent[0], links)}")
    return lines


def _link(hit: Found, links: dict[str, ChatLink]) -> str:
    link = links.get(hit.chat_id)
    if link is None:
        return "（对话文件找不到了）"
    alias = _one_line(link.title).replace("|", "/")
    alias = alias if len(alias) <= ALIAS_CHARS else alias[:ALIAS_CHARS] + "…"
    return f"[[{link.stem}|{alias}]]"


def _name(text: str) -> str:
    return _one_line(text).replace("*", "")


def _one_line(text: str) -> str:
    return " ".join(text.replace("[[", "[ [").replace("]]", "] ]").split())


def _day(value: object, tz: dt.tzinfo | None) -> dt.date | None:
    if isinstance(value, dt.datetime):
        return value.astimezone(tz).date() if value.tzinfo else value.date()
    if isinstance(value, dt.date):
        return value
    try:
        return dt.datetime.fromisoformat(str(value).replace("Z", "+00:00")).astimezone(tz).date()
    except ValueError:
        return None
