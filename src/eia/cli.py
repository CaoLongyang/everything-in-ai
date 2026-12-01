"""命令行入口：eia 的所有子命令（init / validate / import / headlines / clip / run 等）。"""

from __future__ import annotations

import contextlib
import datetime as dt
import json
import os
import sys
import time
from collections.abc import Callable
from dataclasses import asdict, replace
from pathlib import Path

import click
import yaml

from eia import i18n, llm
from eia.chat import chatgpt, claude, gemini
from eia.chat.importer import ImportResult, import_conversations
from eia.chat.model import ExportFormatError
from eia.chat.reader import ReadChat, ReadMessage, Skipped, iter_chats
from eia.chat.render import SPEAKERS, USER_LABEL
from eia.chat.source import SOURCE_LABELS, SOURCES, Part, label_chat, text_of
from eia.clip import template as clip_template
from eia.db import DatabaseError, database
from eia.db import ops as db_ops
from eia.db.index import search as db_search
from eia.db.index import sync
from eia.headlines import run as headlines
from eia.headlines.config import HeadlinesConfigError
from eia.headlines.store import load_items
from eia.headlines.urls import url_key
from eia.i18n import tr
from eia.interests import digest as digest_mod
from eia.interests import draft as draft_mod
from eia.interests import feedback as feedback_mod
from eia.interests import learn as learn_mod
from eia.interests.config import InterestsError
from eia.profile import chat as chat_mod
from eia.profile import interview as interview_mod
from eia.profile import run as profile_mod
from eia.profile import supplement as supplement_mod
from eia.schedule import windows as schedule_windows
from eia.schedule.runs import JOBS, read_runs, run_job
from eia.schedule.windows import ScheduleError, WindowsScheduler
from eia.schema.configedit import update_section
from eia.schema.create import new_entry
from eia.schema.model import EntryType, Platform
from eia.schema.validate import ERROR, validate_vault
from eia.schema.vault import CONFIG_NAME, VaultError, init_vault, is_vault, load_config
from eia.study import run as study_mod
from eia.sync import server as sync_server
from eia.sync import store as sync_store

_DIR = click.Path(file_okay=False, path_type=Path)


class _VaultPath(click.Path):
    """vault 目录：读到路径时按它的 config.yaml 定界面语言（docs/specs/i18n.md 3.1）。"""

    def convert(
        self,
        value: str | os.PathLike[str],
        param: click.Parameter | None,
        ctx: click.Context | None,
    ) -> str | bytes | os.PathLike[str]:
        path = super().convert(value, param, ctx)
        i18n.use_vault(Path(os.fsdecode(path)))
        return path


_VAULT = _VaultPath(file_okay=False, path_type=Path)


def _tolerant_output() -> None:
    """终端编码显示不了某个字符时用 ? 代替，而不是让命令崩溃。"""
    for stream in (sys.stdout, sys.stderr):
        reconfigure = getattr(stream, "reconfigure", None)
        if reconfigure is not None:
            try:
                reconfigure(errors="replace")
            except (ValueError, OSError):
                pass


@click.group()
def main() -> None:
    """everything-in-ai：纯 Markdown 的个人知识库工具。"""
    _tolerant_output()


@main.command()
@click.argument("path", type=_DIR)
def init(path: Path) -> None:
    """在 PATH 创建 vault 的目录结构和配置模板。已有文件不会被改动。"""
    result = init_vault(path)
    if CONFIG_NAME in result.created and i18n.current() != i18n.DEFAULT:
        update_section(path, "language", i18n.current())  # EIA_LANG=en 时新知识库记下英文
    for name in result.created:
        click.echo(tr("已创建  {name}", name=name))
    for name in result.skipped:
        click.echo(tr("已存在，跳过  {name}", name=name))
    click.echo(tr("完成：{path}", path=path))


@main.command()
@click.argument("path", type=_VAULT, default=".")
@click.option("--json", "as_json", is_flag=True, help="输出机器可读的 JSON。")
def validate(path: Path, as_json: bool) -> None:
    """检查 vault 里每个 Markdown 文件是否符合格式。只报告，不修改。"""
    report = validate_vault(path)
    if as_json:
        payload = {
            "files_checked": report.files_checked,
            "errors": [asdict(issue) for issue in report.errors],
            "warnings": [asdict(issue) for issue in report.warnings],
        }
        click.echo(json.dumps(payload, ensure_ascii=False, indent=2))
    else:
        for issue in report.issues:
            label = tr("错误") if issue.level == ERROR else tr("警告")
            where = f"  [{issue.field}]" if issue.field else ""
            click.echo(f"{label}  {issue.path}{where}  {issue.message}")
        summary = tr("{n} 个错误，{n2} 个警告", n=len(report.errors), n2=len(report.warnings))
        click.echo(
            tr(
                "检查了 {files_checked} 个文件：{summary}",
                files_checked=report.files_checked,
                summary=summary,
            )
        )
    if not report.ok:
        sys.exit(1)


@main.command()
@click.argument("entry_type", metavar="TYPE", type=click.Choice([t.value for t in EntryType]))
@click.option("--title", required=True, help="条目标题。")
@click.option("--vault", type=_VAULT, default=".", help="vault 所在目录，默认当前目录。")
@click.option("--platform", type=click.Choice([p.value for p in Platform]), help="仅 chat 需要。")
@click.option("--conversation-id", help="仅 chat 需要。")
@click.option("--url", help="来源链接（可选）。")
def new(
    entry_type: str,
    title: str,
    vault: Path,
    platform: str | None,
    conversation_id: str | None,
    url: str | None,
) -> None:
    """新建一个带合法 frontmatter 的空条目。"""
    try:
        path = new_entry(
            vault, entry_type, title, platform=platform, conversation_id=conversation_id, url=url
        )
    except VaultError as exc:
        raise click.ClickException(str(exc)) from exc
    click.echo(tr("已创建  {path}", path=path))


_FILE = click.Path(exists=True, dir_okay=False, path_type=Path)


@main.group(name="import")
def import_group() -> None:
    """从平台的官方导出文件导入对话。"""


@import_group.command(name="chatgpt")
@click.argument("export", type=_FILE)
@click.option("--vault", type=_VAULT, default=".", help="vault 所在目录，默认当前目录。")
@click.option("--dry-run", is_flag=True, help="只报告会做什么，不写任何文件。")
def import_chatgpt(export: Path, vault: Path, dry_run: bool) -> None:
    """导入 ChatGPT 的「导出数据」zip（不用解压）。"""
    try:
        conversations, notes = chatgpt.read_export(export)
        for note in notes:
            click.echo(tr("提示  {note}", note=note))
        result = import_conversations(vault, conversations, dry_run=dry_run)
    except (ExportFormatError, VaultError) as exc:
        raise click.ClickException(tr("{exc}。没有写入任何文件", exc=exc)) from exc
    _report(len(conversations), result, dry_run)


@import_group.command(name="claude")
@click.argument("exports", nargs=-1, required=True, type=_FILE)
@click.option("--vault", type=_VAULT, default=".", help="vault 所在目录，默认当前目录。")
@click.option("--dry-run", is_flag=True, help="只报告会做什么，不写任何文件。")
@click.option("--include-thinking", is_flag=True, help="把 Claude 的思考过程以折叠块导入。")
def import_claude(
    exports: tuple[Path, ...], vault: Path, dry_run: bool, include_thinking: bool
) -> None:
    """导入 Claude 导出里的 conversations-NNN.zip（不用解压，可以传多个）。"""
    try:
        conversations, notes = claude.read_exports(exports, include_thinking=include_thinking)
        for note in notes:
            click.echo(tr("提示  {note}", note=note))
        result = import_conversations(vault, conversations, dry_run=dry_run)
    except (ExportFormatError, VaultError) as exc:
        raise click.ClickException(tr("{exc}。没有写入任何文件", exc=exc)) from exc
    _report(len(conversations), result, dry_run)


@import_group.command(name="gemini")
@click.argument("export", type=_FILE)
@click.option("--vault", type=_VAULT, default=".", help="vault 所在目录，默认当前目录。")
@click.option("--dry-run", is_flag=True, help="只报告会做什么，不写任何文件。")
@click.option(
    "--include-thinking", is_flag=True, help="Gemini 的导出里没有思考过程，这个选项没有效果。"
)
def import_gemini(export: Path, vault: Path, dry_run: bool, include_thinking: bool) -> None:
    """导入浏览器插件导出的 gemini_chats_YYYY-MM-DD.zip（不用解压）。"""
    if include_thinking:
        click.echo(tr("提示  Gemini 的导出里没有思考过程，--include-thinking 没有效果"))
    try:
        conversations, notes = gemini.read_export(export)
        # 插件可能某次没加载完：消息比文件里少时不覆盖
        result = import_conversations(vault, conversations, dry_run=dry_run, refuse_fewer=True)
    except (ExportFormatError, VaultError) as exc:
        raise click.ClickException(tr("{exc}。没有写入任何文件", exc=exc)) from exc
    _report(len(conversations), result, dry_run)
    for note in notes:
        click.echo(tr("提示  {note}", note=note))


@main.group(name="chats")
def chats_group() -> None:
    """读回 vault 里已导入的对话（只读，不改任何文件）。"""


_DATE = click.DateTime(formats=["%Y-%m-%d"])


@chats_group.command(name="dump")
@click.option("--vault", type=_VAULT, default=".", help="vault 所在目录，默认当前目录。")
@click.option("--only-me", is_flag=True, help="只输出我说的话（和我的笔记）。")
@click.option("--no-notes", is_flag=True, help="不输出我在对话文件里写的笔记。")
@click.option(
    "--own-only",
    is_flag=True,
    help="只输出我自己写的段：去掉贴回的 AI 回答、代码、报错、附件（同时只看我的话）。",
)
@click.option("--platform", type=click.Choice([p.value for p in Platform]), help="只看一个平台。")
@click.option("--since", type=_DATE, help="从这天起（含），按消息时间，格式 2026-01-31。")
@click.option("--until", type=_DATE, help="到这天为止（含）。")
@click.option(
    "--format", "fmt", type=click.Choice(["text", "jsonl"]), default="text", show_default=True
)
def chats_dump(
    vault: Path,
    only_me: bool,
    no_notes: bool,
    own_only: bool,
    platform: str | None,
    since: dt.datetime | None,
    until: dt.datetime | None,
    fmt: str,
) -> None:
    """按说话方输出对话。jsonl 每行一条消息，给其他程序用；跳过的文件写到 stderr。

    「我」的消息带每段文字的来源（docs/specs/chat-reader.delta-paste.md）。
    """
    tz = _vault_timezone(vault)
    only_me = only_me or own_only
    window = (since.date() if since else None, until.date() if until else None)
    for item in iter_chats(vault, tz, platform=platform):
        if isinstance(item, Skipped):
            click.echo(
                tr(
                    "跳过  {v}  {reason}",
                    v=item.path.relative_to(vault).as_posix(),
                    reason=item.reason,
                ),
                err=True,
            )
            continue
        picked: list[tuple[ReadMessage, tuple[Part, ...] | None]] = []
        for message, parts in zip(item.messages, label_chat(item), strict=True):
            if (only_me and message.role != "user") or not _in_window(message.time, window, tz):
                continue
            if own_only and parts is not None:
                own = text_of(parts, sources=("own",))
                if own:
                    picked.append((replace(message, text=own), None))
                continue
            picked.append((message, parts))
        if not no_notes and item.notes and _in_window(item.updated, window, tz):
            picked.append((ReadMessage("note", None, item.notes), None))
        if not picked:
            continue
        if fmt == "jsonl":
            for message, parts in picked:
                click.echo(json.dumps(_record(item, message, parts), ensure_ascii=False))
        else:
            click.echo(f"== {item.title}（{item.platform} · {item.id}）\n")
            for message, parts in picked:
                click.echo(f"### {_label(item, message, tz)}\n\n{_shown(message, parts)}\n")


@chats_group.command(name="stats")
@click.option("--vault", type=_VAULT, default=".", help="vault 所在目录，默认当前目录。")
def chats_stats(vault: Path) -> None:
    """每个平台：对话数、我的消息数和字数、写了笔记的对话数。"""
    tz = _vault_timezone(vault)
    totals: dict[str, list[int]] = {}
    by_source: dict[str, dict[str, int]] = {}
    skipped = 0
    for item in iter_chats(vault, tz):
        if isinstance(item, Skipped):
            skipped += 1
            continue
        name = item.platform or tr("（未知平台）")
        row = totals.setdefault(name, [0, 0, 0, 0])
        mine = item.user_messages()
        row[0] += 1
        row[1] += len(mine)
        row[2] += sum(len(m.text) for m in mine)
        row[3] += 1 if item.notes else 0
        counted = by_source.setdefault(name, dict.fromkeys(SOURCES, 0))
        for parts in label_chat(item):
            for part in parts or ():
                counted[part.source] += len(part.text.strip())
    for name, (chats, messages, chars, notes) in sorted(totals.items()):
        click.echo(
            tr(
                (
                    "{name}：{chats} 个对话，我的消息 {messages} 条、{chars} 字，{no"
                    "tes} 个对话写了笔记"
                ),
                name=name,
                chats=chats,
                messages=messages,
                chars=chars,
                notes=notes,
            )
        )
        counted = by_source[name]
        click.echo(
            tr("  按来源：")
            + tr("，").join(
                tr("{v} {v2} 字", v=tr(SOURCE_LABELS[s]), v2=counted[s]) for s in SOURCES
            )
        )
    if not totals:
        click.echo(tr("没有找到对话"))
    if skipped:
        click.echo(
            tr("跳过 {skipped} 个读不了的对话文件（用 eia chats dump 查看原因）", skipped=skipped)
        )


def _vault_timezone(vault: Path) -> dt.tzinfo | None:
    try:
        return load_config(vault).timezone
    except VaultError as exc:
        raise click.ClickException(str(exc)) from exc


def _in_window(
    when: dt.datetime | None,
    window: tuple[dt.date | None, dt.date | None],
    tz: dt.tzinfo | None,
) -> bool:
    since, until = window
    if since is None and until is None:
        return True
    if when is None:
        return False
    day = when.astimezone(tz).date()
    return (since is None or day >= since) and (until is None or day <= until)


def _label(chat: ReadChat, message: ReadMessage, tz: dt.tzinfo | None) -> str:
    if message.role == "note":
        return "我的笔记"
    who = USER_LABEL if message.role == "user" else SPEAKERS.get(chat.platform, chat.platform)
    when = message.time.astimezone(tz).strftime("%Y-%m-%d %H:%M") if message.time else "时间未知"
    return f"{who} · {when}"


def _shown(message: ReadMessage, parts: tuple[Part, ...] | None) -> str:
    """text 格式：不是我写的段前面加一行来源标签。"""
    if parts is None or all(part.source == "own" for part in parts):
        return message.text
    shown = []
    for part in parts:
        text = part.text.strip()
        if text:
            label = "" if part.source == "own" else f"〔{SOURCE_LABELS[part.source]}〕\n"
            shown.append(label + text)
    return "\n\n".join(shown)


def _record(
    chat: ReadChat, message: ReadMessage, parts: tuple[Part, ...] | None = None
) -> dict[str, object]:
    record: dict[str, object] = {
        "id": chat.id,
        "platform": chat.platform,
        "title": chat.title,
        "role": message.role,
        "time": message.time.isoformat() if message.time else None,
        "text": message.text,
    }
    if message.thinking:
        record["thinking"] = message.thinking
    if parts is not None:
        record["parts"] = [
            {"source": part.source, "text": part.text.strip()}
            for part in parts
            if part.text.strip()
        ]
    return record


@main.group(name="headlines")
def headlines_group() -> None:
    """新闻雷达：多家独立媒体都在报的事，写进 inbox/headlines/。"""


@headlines_group.command(name="run")
@click.option("--vault", type=_VAULT, default=".", help="vault 所在目录，默认当前目录。")
@click.option("--dry-run", is_flag=True, help="只报告会做什么，不写 vault，也不写 .eia/ 缓存。")
def headlines_run(vault: Path, dry_run: bool) -> None:
    """抓取 → 归组 → 达到门槛的写成 headline 条目。"""
    try:
        result = headlines.run(vault, dry_run=dry_run)
    except (HeadlinesConfigError, VaultError) as exc:
        raise click.ClickException(tr("{exc}。没有访问任何新闻源", exc=exc)) from exc
    except llm.LLMError as exc:
        raise click.ClickException(
            tr(
                "向量模型调用失败：{exc}。如果用的是本地 "
                "Ollama，请确认它已经启动。没有写入任何条目",
                exc=exc,
            )
        ) from exc
    queries = [status.feed.query for status in result.feeds if status.feed.query]
    if queries:
        click.echo(tr("按兴趣搜 Google News 的关键词：{v}", v=tr("；").join(queries)))
    failed = [status for status in result.feeds if status.error]
    for status in failed:
        click.echo(
            tr(
                "源失败  {name}  {url}  {error}",
                name=status.feed.name,
                url=status.feed.url,
                error=status.error,
            )
        )
    written = result.written
    for path, reason in written.skipped:
        click.echo(tr("跳过  {path}  {reason}", path=path, reason=reason))
    prefix = tr("（预览，未写入）") if dry_run else ""
    click.echo(
        tr(
            (
                "{prefix}{v}/{n} 个源可用；时间窗口内 {in_window} 篇报道，{groups"
                "} 组，{qualifying} 组达到门槛：\n新建 {n2}，更新 {n3}，未变 {unchan"
                "ged}"
            ),
            prefix=prefix,
            v=len(result.feeds) - len(failed),
            n=len(result.feeds),
            in_window=result.in_window,
            groups=result.groups,
            qualifying=result.qualifying,
            n2=len(written.created),
            n3=len(written.updated),
            unchanged=written.unchanged,
        )
    )
    for path in written.created:
        click.echo(tr("新建  {path}", path=path))
    for path in written.updated:
        click.echo(tr("更新  {path}", path=path))


@headlines_group.command(name="check")
@click.option("--vault", type=_VAULT, default=".", help="vault 所在目录，默认当前目录。")
def headlines_check(vault: Path) -> None:
    """逐个源测试能否访问、最新一条是什么时候。有源失败时退出码 1。"""
    now = dt.datetime.now(dt.UTC)
    try:
        statuses = headlines.check(vault, now=now)
    except (HeadlinesConfigError, VaultError) as exc:
        raise click.ClickException(tr("{exc}。没有访问任何新闻源", exc=exc)) from exc
    failed = False
    for status in statuses:
        where = f"{status.feed.name}  {status.feed.url}"
        if status.error:
            failed = True
            click.echo(tr("失败  {where}  {error}", where=where, error=status.error))
            continue
        if not status.items:  # 搜索没搜到东西是正常的
            click.echo(tr("正常  {where}  0 条", where=where))
            continue
        newest = max(item.published for item in status.items)
        age = (now - newest).total_seconds() / 3600
        stale = tr("，超过 7 天没更新") if age > 24 * 7 else ""
        click.echo(
            tr(
                "正常  {where}  {n} 条，最新一条 {age:.0f} 小时前{stale}",
                where=where,
                n=len(status.items),
                age=age,
                stale=stale,
            )
        )
    if failed:
        sys.exit(1)


@headlines_group.command(name="catalog")
@click.option("--vault", type=_VAULT, default=".", help="vault 所在目录，默认当前目录。")
def headlines_catalog(vault: Path) -> None:
    """列出 eia 自带的推荐源，标出已经在用的。不访问网络。"""
    from eia.headlines.catalog import load_catalog, source_key

    in_use: set[str] = set()
    with contextlib.suppress(OSError, yaml.YAMLError, AttributeError):
        data = yaml.safe_load((vault / CONFIG_NAME).read_bytes().decode("utf-8")) or {}
        for item in (data.get("headlines") or {}).get("feeds") or []:
            if isinstance(item, dict):
                in_use.add(source_key(item))
    checked, groups = load_catalog()
    click.echo(
        tr(
            (
                "推荐源目录（{checked} 实测可用）。复制 {{...}} 那一段到 config.yaml "
                "的 headlines.feeds 下。"
            ),
            checked=checked,
        )
    )
    for group in groups:
        click.echo(f"\n## {group.name}" + (f"（{group.note}）" if group.note else ""))
        for source in group.sources:
            mark = tr("已在用") if source.key in in_use else "      "
            snippet = yaml.safe_dump(
                source.config,
                default_flow_style=True,
                allow_unicode=True,
                sort_keys=False,
                width=500,
            ).strip()
            click.echo(f"  {mark}  {source.feed.name:24}  {snippet}")


@headlines_group.command(name="liked")
@click.option("--vault", type=_VAULT, default=".", help="vault 所在目录，默认当前目录。")
@click.option("--month", default=None, help="哪个月，写成 2026-11；默认这个月。")
def headlines_liked(vault: Path, month: str | None) -> None:
    """更新「我在意的新闻」：这个月你点过多看、有用、复制、剪藏、问了 AI 的（本机计算）。"""
    from eia.headlines.reading import ReadingError, write_liked

    try:
        load_config(vault)
        result = write_liked(vault, month=month)
    except (ReadingError, VaultError) as exc:
        raise click.ClickException(str(exc)) from exc
    if result.skipped:
        click.echo(tr("跳过  {skipped}", skipped=result.skipped))
    elif result.path is None:
        click.echo(tr("{month} 还没有你在意的新闻，没有建文件", month=result.month))
    else:
        verb = tr("新建") if result.created else tr("更新")
        click.echo(
            tr("{verb}  {path}（{count} 条）", verb=verb, path=result.path, count=result.count)
        )


@headlines_group.command(name="brief")
@click.option("--vault", type=_VAULT, default=".", help="vault 所在目录，默认当前目录。")
@click.option(
    "--yes",
    is_flag=True,
    help="确认把今天几条大事的标题、摘要和画像兴趣里最像的要点发给文本模型。不加只列出要发的内容。",
)
def headlines_brief(vault: Path, yes: bool) -> None:
    """给今天挑中的几条大事写三句话：发生了什么、为什么重要、和你有什么关系。"""
    from eia.headlines import brief as brief_mod

    try:
        load_config(vault)
        plan = brief_mod.plan(vault)
        if not plan.targets:
            click.echo(tr("今天挑中的都写过了，也没有新进展，不用发"))
            return
        click.echo(tr("要写 {n} 条，会发给文本模型的内容：", n=len(plan.targets)))
        click.echo(plan.text)
        if not yes:
            click.echo(tr("确认的话加上 --yes 再运行一次；不加就到此为止，什么都没有发出。"))
            return
        result = brief_mod.run(vault, plan)
    except (HeadlinesConfigError, VaultError, DatabaseError, llm.LLMError) as exc:
        raise click.ClickException(str(exc)) from exc
    for rel in result.written:
        click.echo(tr("写好  {rel}", rel=rel))
    for rel, why in result.skipped:
        click.echo(tr("跳过  {rel}：{why}", rel=rel, why=why))


@main.group(name="interests")
def interests_group() -> None:
    """兴趣清单：从对话生成草稿、确认、根据评价改进。"""


def _interests_error(exc: Exception) -> click.ClickException:
    return click.ClickException(str(exc))


@interests_group.command(name="draft")
@click.option("--vault", type=_VAULT, default=".", help="vault 所在目录，默认当前目录。")
@click.option("--max", "max_interests", type=click.IntRange(1, 50), default=20, show_default=True)
@click.option(
    "--yes", is_flag=True, help="确认把摘录发给文本模型起名。不加就只在本机归组并告诉你要发什么。"
)
def interests_draft(vault: Path, max_interests: int, yes: bool) -> None:
    """从你说过的话里归纳兴趣草稿，写到 interests/draft.md。"""
    try:
        plan = draft_mod.plan_draft(vault, max_interests=max_interests)
        click.echo(
            tr("本机归组完成：{n} 组（只用了你说的话，没有发出任何内容）。", n=len(plan.groups))
        )
        click.echo(
            tr(
                (
                    "下一步要把 {excerpt_count} 段摘录、共 {excerpt_chars} 字发给 {m"
                    "odel}（{service}）起名。"
                ),
                excerpt_count=plan.excerpt_count,
                excerpt_chars=plan.excerpt_chars,
                model=plan.model,
                service=plan.service,
            )
        )
        if not yes:
            click.echo(tr("确认的话加上 --yes 再运行一次；不加就到此为止。"))
            return
        items = draft_mod.name_groups(vault, plan, max_interests=max_interests)
        items = draft_mod.merge_with_current(vault, items)
        path = draft_mod.write_draft(vault, items, heading="## 从你的对话里归纳的兴趣")
    except (InterestsError, llm.LLMError, VaultError) as exc:
        raise _interests_error(exc) from exc
    click.echo(tr("已写草稿  {v}（{n} 项）", v=path.relative_to(vault).as_posix(), n=len(items)))
    click.echo(tr("在 Obsidian 或试用页面里勾选、修改，然后运行 eia interests accept"))


@interests_group.command(name="accept")
@click.option("--vault", type=_VAULT, default=".", help="vault 所在目录，默认当前目录。")
@click.option(
    "--from",
    "source",
    type=click.Choice(["draft", "suggest"]),
    default="draft",
    show_default=True,
    help="draft = interests/draft.md；suggest = interests/suggest.md（两层的建议）。",
)
def interests_accept(vault: Path, source: str) -> None:
    """把草稿或建议里勾上的项写进 config.yaml（整份替换兴趣清单，旧配置会备份）。"""
    from eia.interests import layers

    try:
        if source == "suggest":
            directions = layers.accept_suggest(vault)
            names = [
                f"{d.name}（{'、'.join(t.name for t in d.topics) or tr('只选了方向')}）"
                for d in directions
            ]
            click.echo(
                tr("兴趣清单已更新，共 {n} 个方向：", n=len(directions)) + tr("；").join(names)
            )
            return
        chosen = draft_mod.accept(vault)
    except (InterestsError, VaultError) as exc:
        raise _interests_error(exc) from exc
    click.echo(
        tr("兴趣清单已更新，共 {n} 项：", n=len(chosen)) + tr("、").join(i.name for i in chosen)
    )


@interests_group.command(name="suggest")
@click.option("--vault", type=_VAULT, default=".", help="vault 所在目录，默认当前目录。")
@click.option(
    "--yes", is_flag=True, help="确认把画像「兴趣」一章的结论发给文本模型。不加就只告诉你要发多少。"
)
def interests_suggest(vault: Path, yes: bool) -> None:
    """把画像里的兴趣整理成「大方向 + 具体话题」，补上说明和搜索词，写到 interests/suggest.md。"""
    from eia.interests import layers

    try:
        plan = layers.plan_suggest(vault)
        click.echo(
            tr(
                (
                    "要把画像「兴趣」一章的结论（{topics} 个兴"
                    "趣、{chars} 字；没有对话原文、证据原话和「"
                    "关于我」）发给 {model}（{service}）。"
                ),
                topics=plan.topics,
                chars=plan.chars,
                model=plan.model,
                service=plan.service,
            )
        )
        if not yes:
            click.echo(tr("确认的话加上 --yes 再运行一次；不加就到此为止，什么都没有发出。"))
            return
        path = layers.run_suggest(vault, plan)
    except (InterestsError, llm.LLMError, VaultError) as exc:
        raise _interests_error(exc) from exc
    click.echo(tr("已写建议  {v}", v=path.relative_to(vault).as_posix()))
    click.echo(
        tr("勾上想要的，再运行 eia interests accept --from suggest；也可以在试用台的兴趣清单里点选")
    )


@interests_group.command(name="learn")
@click.option("--vault", type=_VAULT, default=".", help="vault 所在目录，默认当前目录。")
@click.option("--yes", is_flag=True, help="确认把兴趣清单和评价发给文本模型。")
def interests_learn(vault: Path, yes: bool) -> None:
    """根据你的评价，让 AI 提出兴趣清单的改进建议（写进草稿，确认后才生效）。"""
    try:
        plan = learn_mod.plan_learn(vault)
        click.echo(
            tr(
                (
                    "要把兴趣清单和 {feedback} 条评价（报道标题、你写的理由）共 {chars} 字发给 {m"
                    "odel}（{service}）。"
                ),
                feedback=plan.feedback,
                chars=plan.chars,
                model=plan.model,
                service=plan.service,
            )
        )
        if not yes:
            click.echo(tr("确认的话加上 --yes 再运行一次；不加就到此为止。"))
            return
        items = learn_mod.learn(vault, plan)
        path = draft_mod.write_draft(vault, items, heading="## 根据你的评价提出的修改建议")
    except (InterestsError, llm.LLMError, VaultError) as exc:
        raise _interests_error(exc) from exc
    changes = [i for i in items if i.change != "保留"]
    click.echo(
        tr("已写草稿  {v}：{n} 处建议修改", v=path.relative_to(vault).as_posix(), n=len(changes))
    )
    click.echo(tr("看过后运行 eia interests accept 才会生效"))


@main.group(name="profile")
def profile_group() -> None:
    """个人画像：AI 读你说过的话，写「数字化的你」（docs/specs/profile.md）。"""


@profile_group.command(name="run")
@click.option("--vault", type=_VAULT, default=".", help="vault 所在目录，默认当前目录。")
@click.option("--since", type=_DATE, help="从这天起（含），按消息时间。默认最近 3 个月。")
@click.option("--until", type=_DATE, help="到这天为止（含），默认今天。")
@click.option(
    "--yes", is_flag=True, help="确认把材料发给文本模型。不加就只在本机整理并告诉你要发多少。"
)
def profile_run(
    vault: Path, since: dt.datetime | None, until: dt.datetime | None, yes: bool
) -> None:
    """生成一份新的画像，写到 profile/（不覆盖旧版本）。"""
    try:
        plan = profile_mod.plan_profile(
            vault,
            since=since.date() if since else None,
            until=until.date() if until else None,
        )
        click.echo(
            tr(
                (
                    "范围 {since} ~ {until}：{n} 个对话，你的材料 {chars} 字（只有你写的、"
                    "笔记和贴回的 AI 回答；代码、报错、附件不发）。"
                ),
                since=plan.since,
                until=plan.until,
                n=len(plan.materials),
                chars=plan.chars,
            )
        )
        if plan.skipped_files:
            click.echo(
                tr(
                    ("跳过 {skipped_files} 个读不了的对话文件（用 eia chats dump 查看原因）"),
                    skipped_files=plan.skipped_files,
                )
            )
        reused = len(plan.materials) - len(plan.to_send)
        if reused:
            click.echo(tr("其中 {reused} 个对话以前分析过、内容没变，不用再发。", reused=reused))
        click.echo(
            tr(
                (
                    "第 2 步要把 {n} 个对话、{send_chars} 字发给 {model}（{service}"
                    "）；第 3 步只发第 2 步得到的观察和原话摘录。"
                ),
                n=len(plan.to_send),
                send_chars=plan.send_chars,
                model=plan.model,
                service=plan.service,
            )
        )
        if not yes:
            click.echo(tr("确认的话加上 --yes 再运行一次；不加就到此为止，什么都没有发出。"))
            return
        result = profile_mod.run_profile(
            vault,
            plan,
            progress=lambda n, total: click.echo(
                tr("  第 2 步：第 {n}/{total} 批", n=n, total=total)
            ),
        )
    except (profile_mod.ProfileError, llm.LLMError, VaultError, DatabaseError) as exc:
        raise click.ClickException(str(exc)) from exc
    counts = tr("，").join(
        tr("{title} {n} 条", title=title, n=n) for title, n in result.counts.items()
    )
    labels = " · ".join(result.profile.labels)
    click.echo(tr("已写画像  {v}", v=result.path.relative_to(vault).as_posix()))
    click.echo(tr("你：{labels}", labels=labels))
    click.echo(tr("要点：{counts}", counts=counts))
    click.echo(
        tr(
            "共 {observations} 条观察；原话对不上、被丢掉的 {dropped} 条",
            observations=result.observations,
            dropped=result.dropped,
        )
    )
    if result.rejected:
        click.echo(tr("避开了你说过不像你的 {rejected} 条结论", rejected=result.rejected))
    if result.profile.duplicates or result.profile.persona_repeats:
        click.echo(
            tr(
                "和别的小节重复、被去掉的 {v} 条",
                v=result.profile.duplicates + result.profile.persona_repeats,
            )
        )
    if result.profile.memory_traits:
        click.echo(
            tr(
                (
                    "记忆里写成「你喜欢……」「你总是……」这类描述人的"
                    "句子、被去掉的 {memory_traits} 条"
                    "（记忆只写事实）"
                ),
                memory_traits=result.profile.memory_traits,
            )
        )
    if result.profile.unsupported:
        click.echo(
            tr("证据不够、被去掉的 {unsupported} 条", unsupported=result.profile.unsupported)
        )
    if result.gaps:
        click.echo(
            tr(
                "新记下 {gaps} 处还不清楚的地方，聊聊时会慢慢补（eia profile gaps 查看）",
                gaps=result.gaps,
            )
        )
    if result.profile.lopsided:
        strong, weak = result.profile.tones
        click.echo(
            tr(
                (
                    "提示：人格部分短处写得比长处多（长处 {stron"
                    "g} 条、短处 {weak} 条），可能是因为你跟"
                    " AI 聊的多是卡住的事；不像你的勾「不像我」"
                ),
                strong=strong,
                weak=weak,
            )
        )
    if result.skipped:
        names = tr("、").join(result.skipped[:5]) + (tr("等") if len(result.skipped) > 5 else "")
        click.echo(
            tr(
                (
                    "有 {n} 个对话这次没分析成（AI 的回复格式不"
                    "对，重试也没用）：{names}。没算进这份画像，"
                    "下次运行会重试"
                ),
                n=len(result.skipped),
                names=names,
            )
        )


@profile_group.command(name="gaps")
@click.option("--vault", type=_VAULT, default=".", help="vault 所在目录，默认当前目录。")
def profile_gaps(vault: Path) -> None:
    """列出画像里还不清楚、聊聊和访谈会慢慢补的地方（只读）。"""
    from eia.profile import gaps as gaps_mod
    from eia.profile import interview

    try:
        found = gaps_mod.all_gaps(vault)
    except DatabaseError as exc:
        raise click.ClickException(str(exc)) from exc
    if not found:
        click.echo(tr("还没有记下还不清楚的地方。生成画像（eia profile run --yes）时会记下。"))
        return
    waiting = [g for g in found if g.asked is None]
    click.echo(tr("共 {n} 处，还没问过的 {n2} 处：", n=len(found), n2=len(waiting)))
    for gap in found:
        state = tr("还没问过") if gap.asked is None else tr("问过了（{v}）", v=gap.asked[:10])
        click.echo(f"- [{interview.ASPECT_NAMES.get(gap.aspect, gap.aspect)}] {gap.text}｜{state}")


@profile_group.command(name="ask")
@click.option("--vault", type=_VAULT, default=".", help="vault 所在目录，默认当前目录。")
@click.option(
    "--yes", is_flag=True, help="确认把画像的结论发给文本模型出题。不加就只告诉你要发多少。"
)
def profile_ask(vault: Path, yes: bool) -> None:
    """根据最新画像里空着、不确定的地方出访谈问题，写到 profile/访谈 <日期>.md，你来回答。"""
    try:
        plan = supplement_mod.plan_ask(vault)
        click.echo(
            tr("要把「{stem}」的结论、访谈设置", stem=plan.profile.stem)
            + (
                tr("和你以前写的 {answers} 条访谈回答", answers=plan.answers)
                if plan.answers
                else ""
            )
            + tr(
                "共 {chars} 字发给 {model}（{service}）出访谈问题。不发你的对话和原话。",
                chars=plan.chars,
                model=plan.model,
                service=plan.service,
            )
        )
        if plan.auto_avoid:
            names = "、".join(interview_mod.ASPECT_NAMES[k] for k in plan.auto_avoid)
            click.echo(
                tr(
                    (
                        "「{names}」连续两轮的问题你都没答，这次不问，并加进「访谈设置」的「不想聊」（删掉那一行就恢复"
                        "）"
                    ),
                    names=names,
                )
            )
        if not yes:
            click.echo(tr("确认的话加上 --yes 再运行一次；不加就到此为止，什么都没有发出。"))
            return
        path, count = supplement_mod.run_ask(vault, plan)
    except (supplement_mod.ProfileAskError, llm.LLMError, VaultError) as exc:
        raise click.ClickException(str(exc)) from exc
    click.echo(
        tr("已写访谈  {v}：{count} 个问题", v=path.relative_to(vault).as_posix(), count=count)
    )
    click.echo(tr("在 Obsidian 里打开它，把回答写在「你的回答：」后面；下次生成画像时就会用上"))
    click.echo(tr("想聊什么、不想聊什么，在 profile/访谈设置.md 里改；下次出题会接着你的回答追问"))


@profile_group.command(name="chat")
@click.option("--vault", type=_VAULT, default=".", help="vault 所在目录，默认当前目录。")
@click.option("--yes", is_flag=True, help="不再问「开始吗」，直接开始聊。")
def profile_chat(vault: Path, yes: bool) -> None:
    """聊聊：像朋友一样一次问一个问题，顺着你的回答往下聊；每答一题就存进 profile/。"""
    try:
        session = chat_mod.plan_chat(vault)
    except (supplement_mod.ProfileAskError, llm.LLMError, VaultError) as exc:
        raise click.ClickException(str(exc)) from exc
    plan = session.plan
    click.echo(
        tr("这次聊天会把画像的结论、访谈设置")
        + (tr("、你以前写的 {answers} 条访谈回答", answers=plan.answers) if plan.answers else "")
        + tr(
            "，以及你这次说的话，发给 {model}（{service}）。不发你的聊天记录。",
            model=plan.model,
            service=plan.service,
        )
    )
    click.echo(
        tr("每一轮大约发 {chars} 字以上（模型不记得上一句，每次都要重新发）。", chars=plan.chars)
    )
    if not yes and not click.confirm(tr("开始吗？"), default=True):
        click.echo(tr("没有开始，什么都没有发出。"))
        return
    click.echo(tr("随时可以说「换个话题」「不想聊这个」「还没想好」「先到这」。"))
    try:
        turn = session.start()
        while turn.question:
            click.echo("")
            if turn.said:
                click.echo(tr("它：{said}", said=turn.said))
            click.echo(tr("问：{question}", question=turn.question))
            if turn.wrap_hint:
                click.echo(tr("（已经聊了不少了，想结束就说「先到这」）"))
            try:
                text = click.prompt(tr("你"), default="", show_default=False, prompt_suffix="：")
            except click.Abort:
                text = "先到这"
            turn = session.answer(text)
    except llm.LLMError as exc:
        where = session.path.relative_to(vault).as_posix() if session.path else ""
        kept = tr("已经说的存在 {where}。", where=where) if where else ""
        raise click.ClickException(f"{exc}。{kept}") from exc
    click.echo("")
    click.echo(tr("它：{said}", said=turn.said))
    if session.path is not None:
        click.echo(
            tr("已存  {v}；下次生成画像时会用上", v=session.path.relative_to(vault).as_posix())
        )
    else:
        click.echo(tr("这次没有回答任何问题，什么都没存。"))


@main.group(name="study")
def study_group() -> None:
    """学习：从对话里找出反复卡住的概念（docs/specs/study-gaps.md）。"""


@study_group.command(name="gaps")
@click.option("--vault", type=_VAULT, default=".", help="vault 所在目录，默认当前目录。")
@click.option("--since", type=_DATE, help="从这天起（含），按消息时间。默认全部对话。")
@click.option("--until", type=_DATE, help="到这天为止（含），默认今天。")
@click.option(
    "--yes", is_flag=True, help="确认把卡住的片段发给文本模型。不加就只在本机找并告诉你要发多少。"
)
def study_gaps(
    vault: Path, since: dt.datetime | None, until: dt.datetime | None, yes: bool
) -> None:
    """生成一份学习弱点清单，写到 profile/学习弱点 <日期>.md（不覆盖旧版本）。"""
    try:
        plan = study_mod.plan_gaps(
            vault,
            since=since.date() if since else None,
            until=until.date() if until else None,
        )
        span = f"{plan.since or tr('最早')} ~ {plan.until or tr('今天')}"
        click.echo(
            tr(
                (
                    "范围 {span}：{n} 个对话里有 {moments} 处「没看懂 / 什么意思 / 为什么」（"
                    "只看你自己写的，贴回的 AI 回答、代码、报错不算）。"
                ),
                span=span,
                n=len(plan.chats),
                moments=plan.moments,
            )
        )
        if plan.skipped_files:
            click.echo(
                tr(
                    ("跳过 {skipped_files} 个读不了的对话文件（用 eia chats dump 查看原因）"),
                    skipped_files=plan.skipped_files,
                )
            )
        reused = len(plan.chats) - len(plan.to_send)
        if reused:
            click.echo(tr("其中 {reused} 个对话以前认过、内容没变，不用再发。", reused=reused))
        click.echo(
            tr(
                (
                    "第 2 步要把 {n} 个对话的片段、{send_chars} 字发给 {model}（{servi"
                    "ce}）。片段包括你卡住时说的话，和它前后 A"
                    "I 回答的各 500 字；第 3 步只发概念名。"
                ),
                n=len(plan.to_send),
                send_chars=plan.send_chars,
                model=plan.model,
                service=plan.service,
            )
        )
        if not yes:
            click.echo(tr("确认的话加上 --yes 再运行一次；不加就到此为止，什么都没有发出。"))
            return
        result = study_mod.run_gaps(
            vault,
            plan,
            progress=lambda n, total: click.echo(
                tr("  第 2 步：第 {n}/{total} 批", n=n, total=total)
            ),
        )
    except (study_mod.StudyError, llm.LLMError, VaultError, DatabaseError) as exc:
        raise click.ClickException(str(exc)) from exc
    click.echo(tr("已写清单  {v}", v=result.path.relative_to(vault).as_posix()))
    click.echo(
        tr(
            "{concepts} 个概念，其中反复卡住的 {repeated} 个",
            concepts=result.concepts,
            repeated=result.repeated,
        )
    )
    click.echo(tr("原话对不上、被丢掉的 {dropped} 处", dropped=result.dropped))
    if result.skipped:
        names = tr("、").join(result.skipped[:5]) + (tr("等") if len(result.skipped) > 5 else "")
        click.echo(
            tr(
                (
                    "有 {n} 个对话这次没认成（AI 的回复格式不对"
                    "，重试也没用）：{names}。没算进这份清单，下"
                    "次运行会重试"
                ),
                n=len(result.skipped),
                names=names,
            )
        )


@main.group(name="digest")
def digest_group() -> None:
    """按兴趣挑选资讯，写进 inbox/digest/。"""


@digest_group.command(name="run")
@click.option("--vault", type=_VAULT, default=".", help="vault 所在目录，默认当前目录。")
@click.option("--dry-run", is_flag=True, help="只报告会挑出什么，不写文件。")
def digest_run(vault: Path, dry_run: bool) -> None:
    """用确认过的兴趣给最近的报道打分（本机计算，不花钱）。"""
    try:
        result = digest_mod.run_digest(vault, dry_run=dry_run)
    except (InterestsError, VaultError) as exc:
        raise _interests_error(exc) from exc
    except llm.LLMError as exc:
        raise click.ClickException(
            tr("向量模型调用失败：{exc}。如果用的是本地 Ollama，请确认它已经启动", exc=exc)
        ) from exc
    click.echo(_digest_summary(result, dry_run))
    for pick in result.picks:
        click.echo(
            f"  {pick.score:.2f}  [{pick.interest}]  {pick.item.title}（{pick.item.publisher}）"
        )


def _digest_summary(result: digest_mod.DigestResult, dry_run: bool) -> str:
    prefix = tr("（预览，未写入）") if dry_run else ""
    where = f"，{tr('新建') if result.created else tr('更新')} {result.path}" if result.path else ""
    return tr(
        (
            "{prefix}{candidates} 篇候选，挑出 {n} 篇（因评价排除 {dropped_b"
            "y_feedback}，因「不要」排除 {dropped_by_exclude}）{where}"
        ),
        prefix=prefix,
        candidates=result.candidates,
        n=len(result.picks),
        dropped_by_feedback=result.dropped_by_feedback,
        dropped_by_exclude=result.dropped_by_exclude,
        where=where,
    )


@digest_group.command(name="calibrate")
@click.option("--vault", type=_VAULT, default=".", help="vault 所在目录，默认当前目录。")
@click.option("--days", type=click.IntRange(1, 60), default=7, show_default=True)
@click.option(
    "--set", "value", type=click.FloatRange(0, 1, min_open=True), help="把门槛定成这个值。"
)
def digest_calibrate(vault: Path, days: int, value: float | None) -> None:
    """看最近的报道按分数分段的样例，帮你定 min_score（只读，本机计算，不花钱）。"""
    try:
        if value is not None:
            digest_mod.set_min_score(vault, value)
            click.echo(tr("已把 digest.min_score 改成 {value:.3f}", value=value))
            return
        result = digest_mod.calibrate(vault, days=days)
    except (InterestsError, VaultError) as exc:
        raise _interests_error(exc) from exc
    except llm.LLMError as exc:
        raise click.ClickException(
            tr("向量模型调用失败：{exc}。如果用的是本地 Ollama，请确认它已经启动", exc=exc)
        ) from exc
    click.echo(
        tr(
            (
                "最近 {days} 天 {items} 篇报道，每篇和你兴趣的最高分：中位数 {median:.2f"
                "}，p90 {p90:.2f}，p99 {p99:.2f}"
            ),
            days=days,
            items=result.items,
            median=result.median,
            p90=result.p90,
            p99=result.p99,
        )
    )
    for band in result.bands:
        top = f"{band.high:.2f}" if band.high is not None else tr("以上")
        click.echo(tr("\n{low:.2f}–{top}：{count} 篇", low=band.low, top=top, count=band.count))
        for pick in band.samples:
            click.echo(f"  {pick.score:.2f}  [{pick.interest}]  {pick.item.title}")
    click.echo(
        tr("\n看从哪一段开始大多是相关的，用 eia digest calibrate --set 那一段的下限 写进配置")
    )
    if result.suggested is not None:
        click.echo(
            tr(
                (
                    "按你的 {rated} 条评价，建议门槛 {suggested:.2f}（高于它的那些里「没用」不超"
                    "过三成）；只是建议，没有改配置"
                ),
                rated=result.rated,
                suggested=result.suggested,
            )
        )
    elif result.rated:
        click.echo(
            tr(
                "你已经评价了 {rated} 条，到 {SUGGEST_MIN_RATED} 条以后会按评价建议门槛",
                rated=result.rated,
                SUGGEST_MIN_RATED=digest_mod.SUGGEST_MIN_RATED,
            )
        )


@digest_group.command(name="rate")
@click.argument("url")
@click.option("--vault", type=_VAULT, default=".", help="vault 所在目录，默认当前目录。")
@click.option("--relevant/--irrelevant", default=None, help="相关 / 不相关。")
@click.option("--stars", type=click.IntRange(1, 5), help="1–5 星。")
@click.option("--why", help="一句理由，例如「只关心芯片，不关心手机」。")
def digest_rate(
    url: str, vault: Path, relevant: bool | None, stars: int | None, why: str | None
) -> None:
    """评价一篇报道。三种方式可以任选、可以组合；同一篇再评会覆盖。"""
    item = next((i for i in load_items(vault) if url_key(i.url) == url_key(url)), None)
    try:
        record = feedback_mod.rate(
            vault,
            url,
            title=item.title if item else "",
            publisher=item.publisher if item else "",
            relevant=relevant,
            stars=stars,
            why=why,
        )
    except InterestsError as exc:
        raise _interests_error(exc) from exc
    click.echo(tr("已记下  {title}", title=record.title))


@main.group(name="db")
def db_group() -> None:
    """vault 的数据库（.eia/eia.db）：索引、向量、报道、运行记录、评价。"""


def _db_report(state: db_ops.Status) -> None:
    labels = {
        "entries": tr("条目索引"),
        "entry_tags": tr("标签"),
        "items": tr("抓到的报道"),
        "vectors": tr("向量"),
        "runs": tr("运行记录"),
        "shown": tr("已看过的报道"),
        "feedback": tr("评价"),
        "interest_history": tr("兴趣历史"),
        "profile_observations": tr("画像观察"),
    }
    click.echo(
        tr(
            "数据库 {v:.1f} MB，表结构版本 {schema_version}，全文搜索{v2}",
            v=state.size_bytes / 1_000_000,
            schema_version=state.schema_version,
            v2=tr("可用") if state.fts else tr("不可用（SQLite 版本太低）"),
        )
    )
    for table, count in state.counts.items():
        click.echo(f"  {labels[table]:<8} {count}")
    if state.index is not None:
        i = state.index
        click.echo(
            tr(
                ("索引已更新：新增 {added}，修改 {changed}，删除 {removed}，未变 {unchanged}"),
                added=i.added,
                changed=i.changed,
                removed=i.removed,
                unchanged=i.unchanged,
            )
        )
    if state.legacy:
        moved = {k: v for k, v in state.legacy.items() if k != "at" and v}
        if moved:
            text = tr("、").join(f"{k} {v}" for k, v in moved.items())
            click.echo(tr("从旧版本的数据文件迁移过：{text}（旧文件在 .eia/old/）", text=text))


@db_group.command(name="status")
@click.option("--vault", type=_VAULT, default=".", help="vault 所在目录，默认当前目录。")
def db_status(vault: Path) -> None:
    """数据库大小、每张表多少行；顺便把索引更新到最新。"""
    if not is_vault(vault):
        raise click.ClickException(tr("{vault} 不是一个 vault（找不到 config.yaml）", vault=vault))
    try:
        _db_report(db_ops.status(vault))
    except DatabaseError as exc:
        raise click.ClickException(str(exc)) from exc


@db_group.command(name="rebuild")
@click.option("--vault", type=_VAULT, default=".", help="vault 所在目录，默认当前目录。")
@click.option("--yes", is_flag=True, help="确认删掉重建。")
def db_rebuild(vault: Path, yes: bool) -> None:
    """删掉数据库重建：重新索引 Markdown、从 interests/feedback.jsonl 恢复评价。

    抓到的报道和向量会丢，下次运行时重新抓、重新算；运行记录和兴趣历史也会丢。
    """
    if not is_vault(vault):
        raise click.ClickException(tr("{vault} 不是一个 vault（找不到 config.yaml）", vault=vault))
    if not yes:
        click.echo(
            tr(
                "会删掉 .eia/eia.db 再重建：报道、向"
                "量、运行记录、兴趣历史会丢，评价会从导出文件恢复。"
            )
        )
        click.echo(tr("确认的话加上 --yes 再运行一次"))
        return
    _db_report(db_ops.rebuild(vault))


@main.command(name="app")
@click.option("--vault", default="", help="默认打开的 vault；不填就用上次的，或者第一次打开时选。")
@click.option("--port", type=int, default=8765, help="本机端口，被占用会自动换。")
@click.option("--no-browser", is_flag=True, help="不自动打开浏览器。")
@click.option(
    "--install-shortcut", is_flag=True, help="在桌面放一个双击就能打开的「eia」，然后退出。"
)
def app(vault: str, port: int, no_browser: bool, install_shortcut: bool) -> None:
    """打开 eia 的网页（只在你的电脑上，127.0.0.1）：第一次会带你一步步配置。"""
    if install_shortcut:
        from eia.app import shortcut

        result = shortcut.install()
        for path in result.written:
            click.echo(tr("已放好  {path}", path=path))
        for path in result.skipped:
            click.echo(tr("跳过  {path}（已经有同名文件，不是 eia 放的）", path=path))
        if result.hint:
            click.echo(result.hint)
        return
    from eia.app.server import serve

    serve(vault, port, not no_browser)


@main.command(name="dashboard")
@click.option("--vault", type=_VAULT, default=".", help="vault 所在目录，默认当前目录。")
def dashboard(vault: Path) -> None:
    """更新兴趣看板 notes/兴趣看板.md：兴趣分布、每天挑的、评价、变化（本机算，不用 AI）。"""
    from eia.headlines.dashboard import write_dashboard

    try:
        load_config(vault)
        result = write_dashboard(vault)
    except VaultError as exc:
        raise click.ClickException(str(exc)) from exc
    if result.skipped:
        click.echo(tr("跳过  {skipped}", skipped=result.skipped))
    else:
        click.echo(f"{tr('新建') if result.created else tr('更新')}  {result.path}")


@main.command(name="search")
@click.argument("query")
@click.option("--vault", type=_VAULT, default=".", help="vault 所在目录，默认当前目录。")
@click.option(
    "--type", "entry_type", type=click.Choice([t.value for t in EntryType]), help="只搜一种条目。"
)
@click.option("--limit", type=click.IntRange(1, 500), default=20, show_default=True)
def search_command(vault: Path, query: str, entry_type: str | None, limit: int) -> None:
    """在 vault 的所有条目里搜全文（标题和正文）。"""
    if not is_vault(vault):
        raise click.ClickException(tr("{vault} 不是一个 vault（找不到 config.yaml）", vault=vault))
    try:
        with database(vault) as conn:
            sync(conn, vault)
            hits = db_search(conn, query, entry_type=entry_type, limit=limit)
    except (DatabaseError, RuntimeError) as exc:
        raise click.ClickException(str(exc)) from exc
    if not hits:
        click.echo(tr("没有找到"))
    for hit in hits:
        click.echo(f"{hit.path}  {hit.title}\n    {hit.snippet}")


@main.group(name="clip")
def clip_group() -> None:
    """网页剪藏：给 Obsidian Web Clipper 用的模板。"""


@clip_group.command(name="template")
@click.option("--vault", type=_VAULT, default=".", help="vault 所在目录，默认当前目录。")
@click.option(
    "--out",
    type=click.Path(dir_okay=False, path_type=Path),
    help=f"模板保存到哪里，默认 vault 里的 {clip_template.DEFAULT_FILE}。",
)
def clip_template_command(vault: Path, out: Path | None) -> None:
    """按 vault 的时区生成插件模板；在插件里导入一次，剪下的网页就直接合规。"""
    if not is_vault(vault):
        raise click.ClickException(tr("{vault} 不是一个 vault（找不到 config.yaml）", vault=vault))
    try:
        result = clip_template.generate(vault)
    except (clip_template.ClipError, VaultError) as exc:
        raise click.ClickException(str(exc)) from exc
    path = out or vault / clip_template.DEFAULT_FILE
    clip_template.write_template(result, path)
    sign = "+" if result.offset_hours >= 0 else "-"
    minutes = round(abs(result.offset_hours) * 60)
    shown = f"{minutes // 60}" if minutes % 60 == 0 else f"{minutes // 60}:{minutes % 60:02d}"
    click.echo(
        tr(
            "已生成  {path}（时区 {zone}，UTC{sign}{shown}）",
            path=path,
            zone=result.zone,
            sign=sign,
            shown=shown,
        )
    )
    click.echo(
        tr("导入：插件设置 → 模板 → 导入，选这个文件；再在插件设置里把 vault 选成这个 vault。")
    )
    click.echo(tr("剪下的网页会存到 {path}/。", path=result.template["path"]))
    if result.has_dst:
        click.echo(
            tr("提醒  这个时区有夏令时，模板里的时差是写死的；换季后重新运行这个命令并再导入一次。")
        )


@main.group(name="sync")
def sync_group() -> None:
    """接收浏览器插件每天同步的 ChatGPT、Claude 对话（docs/specs/chat-sync.md）。"""


SYNC_JOB = "sync"


def _sync_vault(vault: Path) -> None:
    if not is_vault(vault):
        raise click.ClickException(tr("{vault} 不是一个 vault（找不到 config.yaml）", vault=vault))


@sync_group.command(name="serve")
@click.option("--vault", type=_VAULT, default=".", help="vault 所在目录，默认当前目录。")
@click.option(
    "--port", type=int, default=sync_server.DEFAULT_PORT, show_default=True, help="插件里填同一个"
)
def sync_serve(vault: Path, port: int) -> None:
    """在本机运行接收服务（只听 127.0.0.1），Ctrl+C 停止。"""
    _sync_vault(vault)
    try:
        server = sync_server.make_server(vault, port=port)
    except OSError as exc:
        reserved = getattr(exc, "winerror", None) == 10013
        why = (
            tr(
                "被 Windows 保留了（查看：netsh interface ipv4 show exclude"
                "dportrange protocol=tcp）"
            )
            if reserved
            else tr("可能已经有一个 eia sync serve 在运行")
        )
        raise click.ClickException(
            tr(
                "端口 {port} 用不了（{v}）：{why}。换一个端口（--port），插件设置里也改成同一个",
                port=port,
                v=exc.strerror or exc,
                why=why,
            )
        ) from exc
    click.echo(
        tr("在 http://127.0.0.1:{port} 等插件发对话来，写进 {v}", port=port, v=vault.resolve())
    )
    click.echo(tr("插件要填的口令：eia sync token；按 Ctrl+C 停止"))
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        click.echo(tr("已停止"))
    finally:
        server.server_close()


@sync_group.command(name="autostart")
@click.option("--vault", type=_VAULT, default=".", help="vault 所在目录，默认当前目录。")
@click.option(
    "--port", type=int, default=sync_server.DEFAULT_PORT, show_default=True, help="插件里填同一个"
)
@click.option("--remove", is_flag=True, help="不再自动启动，并停掉正在后台运行的。")
def sync_autostart(vault: Path, port: int, remove: bool) -> None:
    """登录 Windows 时自动在后台运行 eia sync serve（不弹窗口），现在也马上启动。"""
    _sync_vault(vault)
    if not schedule_windows.supported():
        raise click.ClickException(
            tr(
                (
                    "这个系统还不支持自动启动（只做了 Windows）"
                    "。可以把下面这条命令加进系统的开机启动：\n  {e"
                    'xecutable} -m eia sync serve --vault "{v}" --port '
                    "{port}"
                ),
                executable=sys.executable,
                v=vault.resolve(),
                port=port,
            )
        )
    scheduler = WindowsScheduler()
    try:
        if remove:
            scheduler.stop(SYNC_JOB, vault)
            name = scheduler.remove(SYNC_JOB, vault)
            click.echo(tr("已删除 {name}，后台的接收服务也停了", name=name))
            return
        name = scheduler.install_logon(
            SYNC_JOB,
            vault,
            f'-m eia sync serve --vault "{vault.resolve()}" --port {port}',
            "eia sync autostart --remove",
        )
    except ScheduleError as exc:
        raise click.ClickException(str(exc)) from exc
    click.echo(tr("已登记 {name}：以后登录 Windows 时自动在后台运行，现在也已经启动", name=name))
    click.echo(tr("插件里端口填 {port}，口令填 eia sync token 显示的那串", port=port))


@sync_group.command(name="token")
@click.option("--vault", type=_VAULT, default=".", help="vault 所在目录，默认当前目录。")
def sync_token(vault: Path) -> None:
    """显示插件要填的口令（第一次运行时生成）。不要发给别人。"""
    _sync_vault(vault)
    click.echo(sync_store.token(vault))


@sync_group.command(name="status")
@click.option("--vault", type=_VAULT, default=".", help="vault 所在目录，默认当前目录。")
@click.option("--limit", type=int, default=30, show_default=True, help="显示最近几条。")
def sync_status(vault: Path, limit: int) -> None:
    """最近同步了哪些对话、有没有失败（只有平台、编号、消息数和结果）。"""
    _sync_vault(vault)
    try:
        lines = sync_store.recent(vault, limit)
    except DatabaseError as exc:
        raise click.ClickException(str(exc)) from exc
    if not lines:
        click.echo(tr("还没有同步过。装好插件、运行 eia sync serve 后，插件每天会同步一次"))
        return
    for line in lines:
        mark = "  " if line.ok else "✗ "
        why = f"（{line.error}）" if line.error else ""
        click.echo(f"{mark}{line.started}  {line.summary}{why}")


@main.command(name="run")
@click.argument("job", type=click.Choice(sorted(JOBS)))
@click.option("--vault", type=_VAULT, default=".", help="vault 所在目录，默认当前目录。")
def run_command(job: str, vault: Path) -> None:
    """跑一次 JOB 并写运行记录。定时任务调用的就是这个命令。"""
    if not is_vault(vault):
        raise click.ClickException(tr("{vault} 不是一个 vault（找不到 config.yaml）", vault=vault))
    record = run_job(vault, job)
    detail = f"：{record.error}" if record.error else ""
    click.echo(
        tr(
            "{v}  {job}  {seconds} 秒  {summary}{detail}",
            v=tr("成功") if record.ok else tr("失败"),
            job=job,
            seconds=record.seconds,
            summary=record.summary,
            detail=detail,
        )
    )
    if not record.ok:
        sys.exit(1)


@main.group(name="schedule")
def schedule_group() -> None:
    """在系统的定时工具里登记 eia run（V1 只支持 Windows 任务计划程序）。"""


def _windows(job: str, vault: Path) -> WindowsScheduler:
    if not schedule_windows.supported():
        click.echo(schedule_windows.manual_hint(job, vault), err=True)
        sys.exit(1)
    return WindowsScheduler()


@schedule_group.command(name="install")
@click.argument("job", type=click.Choice(sorted(JOBS)))
@click.option("--vault", type=_VAULT, default=".", help="vault 所在目录，默认当前目录。")
@click.option("--at", "times", multiple=True, help="每天几点跑，如 08:00；可以写多次。默认 08:00。")
def schedule_install(job: str, vault: Path, times: tuple[str, ...]) -> None:
    """登记每天定时运行。已登记的会被更新。错过的时间开机后补跑。"""
    if not is_vault(vault):
        raise click.ClickException(tr("{vault} 不是一个 vault（找不到 config.yaml）", vault=vault))
    windows = _windows(job, vault)
    try:
        name = windows.install(job, vault, times)
    except ScheduleError as exc:
        raise click.ClickException(str(exc)) from exc
    at = tr("、").join(f"{h:02d}:{m:02d}" for h, m in schedule_windows.parse_times(times))
    click.echo(
        tr("已登记  {name}  每天 {at}（错过了开机后补跑；需要联网；不弹窗口）", name=name, at=at)
    )
    click.echo(tr('可以先手动跑一次试试：eia run {job} --vault "{v}"', job=job, v=vault.resolve()))


@schedule_group.command(name="remove")
@click.argument("job", type=click.Choice(sorted(JOBS)))
@click.option("--vault", type=_VAULT, default=".", help="vault 所在目录，默认当前目录。")
def schedule_remove(job: str, vault: Path) -> None:
    """删除这个 vault 的定时任务。运行记录保留。"""
    try:
        name = _windows(job, vault).remove(job, vault)
    except ScheduleError as exc:
        raise click.ClickException(str(exc)) from exc
    click.echo(tr("已删除  {name}", name=name))


@schedule_group.command(name="list")
def schedule_list() -> None:
    """列出 eia 在这台电脑上登记的所有定时任务。"""
    try:
        tasks = _windows("headlines", Path(".")).tasks()
    except ScheduleError as exc:
        raise click.ClickException(str(exc)) from exc
    if not tasks:
        click.echo(
            tr("还没有登记任何定时任务。用 eia schedule install headlines --vault <路径> 登记")
        )
    for task in tasks:
        warn = (
            "" if task.vault_exists else tr("  ⚠ vault 已经不存在，可以用 eia schedule remove 删掉")
        )
        click.echo(
            tr(
                "{job}  {vault}  下次 {next_run}  上次 {last_run}{warn}",
                job=task.job,
                vault=task.vault,
                next_run=task.next_run,
                last_run=task.last_run,
                warn=warn,
            )
        )


@schedule_group.command(name="status")
@click.option("--vault", type=_VAULT, default=".", help="vault 所在目录，默认当前目录。")
def schedule_status(vault: Path) -> None:
    """这个 vault 的每个任务：是否已登记、下次运行时间、最近 5 次结果。"""
    for job in sorted(JOBS):
        task = None
        if schedule_windows.supported():
            try:
                task = WindowsScheduler().find(job, vault)
            except ScheduleError as exc:
                click.echo(tr("{job}：查不到定时任务（{exc}）", job=job, exc=exc))
        state = (
            tr("已登记，下次 {next_run}", next_run=task.next_run)
            if task
            else tr("没有登记定时运行")
        )
        click.echo(f"[{job}] {state}")
        records = read_runs(vault, job)[-5:]
        if not records:
            click.echo(tr("  还没有运行记录"))
        for record in reversed(records):
            mark = tr("成功") if record.ok else tr("失败")
            detail = f"：{record.error}" if record.error else ""
            click.echo(
                tr(
                    ("  {started}  {mark}  {seconds} 秒  {summary}{detail}"),
                    started=record.started,
                    mark=mark,
                    seconds=record.seconds,
                    summary=record.summary,
                    detail=detail,
                )
            )


@main.group(name="llm")
def llm_group() -> None:
    """查看和测试 AI 服务配置（config.yaml 的 llm 段）。"""


@llm_group.command(name="show")
@click.option("--vault", type=_VAULT, default=".", help="vault 所在目录，默认当前目录。")
def llm_show(vault: Path) -> None:
    """打印解析后的配置。key 只显示有没有设置，不显示内容。"""
    try:
        config = llm.load_llm_config(vault, require_key=False)
    except llm.LLMConfigError as exc:
        raise click.ClickException(str(exc)) from exc
    endpoints = [(tr("文本"), config.text)]
    if config.embed is not None:
        endpoints.append((tr("向量"), config.embed))
    for label, endpoint in endpoints:
        click.echo(f"[{label}]")
        click.echo(f"  provider     {endpoint.provider}")
        click.echo(f"  model        {endpoint.model}")
        click.echo(f"  api_base     {endpoint.api_base or tr('（官方默认地址）')}")
        if endpoint.api_key_env:
            state = tr("已设置") if endpoint.has_key else tr("未设置")
            click.echo(f"  api_key_env  {endpoint.api_key_env}（{state}）")
        else:
            click.echo(tr("  api_key_env  （不需要 key）"))
    if config.embed is None:
        click.echo(tr("[向量]  未配置"))
    sep = tr("，")
    click.echo(f"max_retries {config.max_retries}{sep}timeout_s {config.timeout_s:g}")


@llm_group.command(name="test")
@click.option("--vault", type=_VAULT, default=".", help="vault 所在目录，默认当前目录。")
def llm_test(vault: Path) -> None:
    """发一个极短的请求，报告延迟和是否成功。会产生一次很小的费用。"""
    try:
        client = llm.get_client(vault)
    except llm.LLMConfigError as exc:
        raise click.ClickException(tr("{exc}。没有发出任何请求", exc=exc)) from exc
    checks: list[tuple[str, Callable[[], object]]] = [
        (tr("文本"), lambda: client.complete(tr("只回复 OK 两个字母。"))),
    ]
    if client.config.embed is not None:
        checks.append((tr("向量"), lambda: client.embed([tr("测试")])))
    failed = False
    for label, call in checks:
        started = time.monotonic()
        try:
            call()
        except llm.LLMError as exc:
            click.echo(tr("失败  {label}：{exc}", label=label, exc=exc))
            failed = True
            continue
        click.echo(
            tr("成功  {label}：{v:.0f} 毫秒", label=label, v=(time.monotonic() - started) * 1000)
        )
    if failed:
        sys.exit(1)


def _report(total: int, result: ImportResult, dry_run: bool) -> None:
    for path, reason in result.skipped:
        click.echo(tr("跳过  {path}  {reason}", path=path, reason=reason))
    prefix = tr("（预览，未写入）") if dry_run else ""
    click.echo(
        tr(
            ("{prefix}读取 {total} 个对话：新建 {n}，更新 {n2}，未变 {unchanged}，跳过 {n3}"),
            prefix=prefix,
            total=total,
            n=len(result.created),
            n2=len(result.updated),
            unchanged=result.unchanged,
            n3=len(result.skipped),
        )
    )
