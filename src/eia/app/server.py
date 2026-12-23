"""eia 的本机网页（docs/specs/onboarding.md 第 4 节）：`eia app` 打开，在浏览器里用 eia 的所有功能。

以前是开发用的试用台（scripts/playground.py），2026-12-01 转正。

只监听 127.0.0.1。每个请求都要带页面里的随机令牌，并检查 Host，
防止别的网站在你浏览时偷偷调用这些命令。命令在本进程里直接执行，输出和终端一模一样。
"""

from __future__ import annotations

import datetime as dt
import json
import re
import secrets
import shlex
import sys
import threading
import time
import webbrowser
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any

import yaml
from click.testing import CliRunner

from eia import i18n, llm
from eia.app.setup import ENV_FILE, presets, write_env_key
from eia.chat.reader import ChatReadError, read_chat
from eia.chat.source import label_chat
from eia.cli import main
from eia.headlines.config import HeadlinesConfigError, load_headlines_config
from eia.i18n import tr
from eia.profile import chat as chat_mod
from eia.profile.supplement import ProfileAskError
from eia.schema.configedit import replace_section, save_config_text, update_section
from eia.schema.io import FrontmatterError, read_document
from eia.schema.vault import CONFIG_NAME, VaultError, is_vault, load_config

PAGE = Path(__file__).with_name("page.html")
MAX_BODY = 1_000_000
MAX_UPLOAD = 4_000_000_000
# CliRunner 会临时替换 sys.stdout，同一时间只能跑一条命令
_LOCK = threading.Lock()


def run_cli(*args: str) -> dict[str, Any]:
    with _LOCK:
        started = time.monotonic()
        result = CliRunner().invoke(main, list(args))
    return {
        "command": "eia " + " ".join(shlex.quote(a) for a in args),
        "exit_code": result.exit_code,
        "stdout": result.stdout,
        "stderr": result.stderr,
        "seconds": round(time.monotonic() - started, 2),
    }


def _vault(params: dict[str, Any]) -> str:
    value = str(params.get("vault") or "").strip()
    if not value:
        raise ValueError(tr("请先打开知识库（在「管理 → 知识库」里选）"))
    return value


def _flag(params: dict[str, Any], name: str, option: str) -> list[str]:
    return [option] if params.get(name) else []


def _opt(params: dict[str, Any], name: str, option: str) -> list[str]:
    value = str(params.get(name) or "").strip()
    return [option, value] if value else []


def action_info(params: dict[str, Any]) -> dict[str, Any]:
    vault = Path(_vault(params))
    info: dict[str, Any] = {"vault": str(vault), "is_vault": is_vault(vault)}
    if not info["is_vault"]:
        return info
    try:
        config = llm.load_llm_config(vault, require_key=False)
        info["llm"] = {
            "text": f"{config.text.provider} · {config.text.model}",
            "key": config.text.has_key or not config.text.api_key_env,
            "embed": f"{config.embed.provider} · {config.embed.model}" if config.embed else None,
        }
    except llm.LLMConfigError as exc:
        info["llm_error"] = str(exc)
    try:
        headlines = load_headlines_config(vault)
        info["headlines"] = {
            "feeds": len(headlines.feeds),
            "publishers": len({feed.name for feed in headlines.feeds}),
            "min_sources": headlines.min_sources,
            "cluster": headlines.cluster,
        }
    except HeadlinesConfigError as exc:
        info["headlines_error"] = str(exc)
    counts = {"chats": 0, "headlines": 0}
    for name, folder in (("chats", "chats"), ("headlines", "inbox/headlines")):
        if (vault / folder).is_dir():
            counts[name] = sum(1 for _ in (vault / folder).rglob("*.md"))
    info["counts"] = counts
    profiles = action_profiles(params)["profiles"]
    if profiles:
        info["profile"] = profiles[0]
    return info


def action_exports(params: dict[str, Any]) -> dict[str, Any]:
    """「下载」文件夹里最近的 zip（导出包一般在这里）。只列文件名和大小，不读内容。"""
    from eia.app.setup import recent_zips

    return {"files": recent_zips()}


def action_init(params: dict[str, Any]) -> dict[str, Any]:
    return run_cli("init", _vault(params))


def action_validate(params: dict[str, Any]) -> dict[str, Any]:
    return run_cli("validate", _vault(params))


def action_import(params: dict[str, Any]) -> dict[str, Any]:
    platform = str(params.get("platform"))
    if platform not in ("chatgpt", "claude", "gemini"):
        raise ValueError(tr("平台只能是 chatgpt、claude 或 gemini"))
    path = str(params.get("path") or "").strip()
    if not path:
        raise ValueError(tr("请填写导出文件的路径"))
    args = [
        "import",
        platform,
        path,
        "--vault",
        _vault(params),
        *_flag(params, "dry_run", "--dry-run"),
    ]
    if platform == "claude":
        args += _flag(params, "include_thinking", "--include-thinking")
    return run_cli(*args)


def action_chats_stats(params: dict[str, Any]) -> dict[str, Any]:
    return run_cli("chats", "stats", "--vault", _vault(params))


def action_chats_dump(params: dict[str, Any]) -> dict[str, Any]:
    args = [
        "chats",
        "dump",
        "--vault",
        _vault(params),
        "--format",
        "jsonl",
        *_flag(params, "only_me", "--only-me"),
        *_flag(params, "no_notes", "--no-notes"),
        *_flag(params, "own_only", "--own-only"),
        *_opt(params, "platform", "--platform"),
        *_opt(params, "since", "--since"),
        *_opt(params, "until", "--until"),
    ]
    result = run_cli(*args)
    records = [json.loads(line) for line in result["stdout"].splitlines() if line.strip()]
    query = str(params.get("q") or "").strip().lower()
    if query:
        records = [
            r
            for r in records
            if query in str(r["text"]).lower() or query in str(r["title"]).lower()
        ]
    limit = int(params.get("limit") or 200)
    result["total"] = len(records)
    result["records"] = records[:limit]
    result["stdout"] = tr("（{n} 条，jsonl 输出已解析成下面的列表）", n=len(records))
    return result


def action_llm_show(params: dict[str, Any]) -> dict[str, Any]:
    return run_cli("llm", "show", "--vault", _vault(params))


def action_llm_test(params: dict[str, Any]) -> dict[str, Any]:
    return run_cli("llm", "test", "--vault", _vault(params))


def action_llm_ask(params: dict[str, Any]) -> dict[str, Any]:
    prompt = str(params.get("prompt") or "").strip()
    if not prompt:
        raise ValueError(tr("请输入问题"))
    started = time.monotonic()
    try:
        answer = llm.get_client(Path(_vault(params))).complete(prompt)
    except llm.LLMError as exc:
        return {"error": str(exc)}
    return {"answer": answer, "seconds": round(time.monotonic() - started, 2)}


def action_headlines_check(params: dict[str, Any]) -> dict[str, Any]:
    return run_cli("headlines", "check", "--vault", _vault(params))


def action_headlines_run(params: dict[str, Any]) -> dict[str, Any]:
    return run_cli(
        "headlines", "run", "--vault", _vault(params), *_flag(params, "dry_run", "--dry-run")
    )


def action_schedule_status(params: dict[str, Any]) -> dict[str, Any]:
    return run_cli("schedule", "status", "--vault", _vault(params))


def action_schedule_install(params: dict[str, Any]) -> dict[str, Any]:
    times = [t for t in str(params.get("at") or "08:00").replace("，", ",").split(",") if t.strip()]
    args = ["schedule", "install", "headlines", "--vault", _vault(params)]
    for value in times:
        args += ["--at", value.strip()]
    return run_cli(*args)


def action_schedule_remove(params: dict[str, Any]) -> dict[str, Any]:
    return run_cli("schedule", "remove", "headlines", "--vault", _vault(params))


def action_schedule_run_now(params: dict[str, Any]) -> dict[str, Any]:
    return run_cli("run", "headlines", "--vault", _vault(params))


def action_headlines_list(params: dict[str, Any]) -> dict[str, Any]:
    """大事按兴趣方向分组、按推荐分排，附上方向权重和最近的动作（headline-radar.delta-rank.md）。"""
    from dataclasses import asdict

    from eia.headlines import rank

    ranking = rank.rank(Path(_vault(params)))
    return {
        "classified": ranking.classified,
        "note": ranking.note,
        "groups": [
            {
                "direction": g.direction,
                "weight": g.weight,
                "hidden": g.hidden,
                "items": [asdict(h) for h in g.items],
            }
            for g in ranking.groups
        ],
        "explore": asdict(ranking.explore) if ranking.explore else None,
        "daily": [asdict(h) for h in ranking.daily],
        "weights": [asdict(w) for w in ranking.weights],
        "recent": [
            {
                "time": e.time.isoformat(),
                "direction": e.direction,
                "action": e.action,
                "delta": delta,
                "title": title,
            }
            for e, delta, title in ranking.recent
        ],
    }


def action_dashboard(params: dict[str, Any]) -> dict[str, Any]:
    """兴趣看板的数据（docs/specs/dashboard.md）：和 notes/兴趣看板.md 同一份，试用台画成图。"""
    from eia.headlines import dashboard

    return dashboard.as_json(dashboard.build(Path(_vault(params))))


def action_dashboard_write(params: dict[str, Any]) -> dict[str, Any]:
    """「写进 Obsidian」：更新 notes/兴趣看板.md。"""
    from dataclasses import asdict

    from eia.headlines import dashboard

    return asdict(dashboard.write_dashboard(Path(_vault(params))))


def action_headlines_brief(params: dict[str, Any]) -> dict[str, Any]:
    """「现在写」：给今天的一条（或全部）写三句话。

    点按钮（页面先确认）就是同意发送（headline-radar.delta-brief.md 第 5 节）。
    """
    from eia.headlines import brief

    root = Path(_vault(params))
    key = str(params.get("key") or "")
    plan = brief.plan(root, keys=[key] if key else [])
    if not plan.targets:
        return {"error": tr("这条已经写过了，也没有新进展")}
    try:
        result = brief.run(root, plan)
    except llm.LLMError as exc:
        return {"error": tr("AI 没写成：{exc}", exc=exc)}
    return {"written": result.written, "skipped": result.skipped}


def action_headlines_split(params: dict[str, Any]) -> dict[str, Any]:
    """「这不是同一件事」：把最后一次按标题并进来的报道拆成新的一条。"""
    from eia.headlines import brief

    try:
        created = brief.split(
            Path(_vault(params)), str(params.get("key") or ""), str(params.get("direction") or "")
        )
    except brief.BriefError as exc:
        return {"error": str(exc)}
    return {"created": created}


def action_headlines_event(params: dict[str, Any]) -> dict[str, Any]:
    """记一条动作：点开、多看、少看、不看这类、恢复、读了（带秒数）、复制链接。

    为你挑的那几篇没有大事文件：带上 url 和 title，key 用链接的 url_key
    （profile.delta-reading.md 第 2 节）。
    """
    from eia.headlines import rank
    from eia.headlines.urls import url_key

    url = str(params.get("url") or "")
    seconds = params.get("seconds")
    try:
        rank.record(
            Path(_vault(params)),
            url_key(url) if url else str(params.get("key") or ""),
            str(params.get("direction") or ""),
            str(params.get("event") or ""),
            seconds=float(seconds) if isinstance(seconds, int | float) else None,
            title=str(params.get("title") or "") if url else "",
            url=url,
        )
    except rank.RankError as exc:
        return {"error": str(exc)}
    return {"ok": True}


def action_headlines_seen(params: dict[str, Any]) -> dict[str, Any]:
    """试用台上看得见的条目：记下今天出现过，第 3 个不同的日子还没点过的记一条划走。"""
    from eia.headlines import rank
    from eia.headlines.urls import url_key

    vault = Path(_vault(params))
    shown = [
        (
            url_key(str(x["url"])) if x.get("url") else str(x.get("key") or ""),
            str(x.get("direction") or ""),
        )
        for x in params.get("items") or []
        if isinstance(x, dict)
    ]
    skipped = rank.note_seen(vault, shown, tz=load_config(vault).timezone)
    return {"skipped": len(skipped)}


def action_headlines_events_clear(params: dict[str, Any]) -> dict[str, Any]:
    from eia.headlines import rank

    return {"cleared": rank.clear_events(Path(_vault(params)))}


def action_files(params: dict[str, Any]) -> dict[str, Any]:
    """列出 vault 里的 Markdown 文件。用数据库索引（增量更新），不再每次读 988 个文件。"""
    from eia.db import database
    from eia.db.index import sync

    vault = Path(_vault(params))
    if not is_vault(vault):
        raise ValueError(tr("{vault} 不是一个 vault", vault=vault))
    with database(vault) as conn:
        sync(conn, vault)
        rows = conn.execute(
            "SELECT path, title, type, updated, created, platform, message_count, error"
            " FROM entries ORDER BY path"
        ).fetchall()
    files = []
    for r in rows:
        entry: dict[str, Any] = {
            "path": r["path"],
            "folder": r["path"].rpartition("/")[0] or tr("（根目录）"),
            "title": r["title"] or Path(r["path"]).stem,
            "type": r["type"],
            "updated": r["updated"] or r["created"] or "",
            "platform": r["platform"],
            "messages": r["message_count"],
        }
        if r["error"]:
            entry["broken"] = True
        files.append(entry)
    return {"files": files}


def action_search(params: dict[str, Any]) -> dict[str, Any]:
    """全文搜索（标题和正文）。3 个字及以上走索引，更短的逐条比对。"""
    from eia.db import database
    from eia.db.index import search, sync

    vault = Path(_vault(params))
    query = _clean(params.get("q"))
    if not query:
        return {"hits": []}
    started = time.monotonic()
    with database(vault) as conn:
        sync(conn, vault)
        try:
            hits = search(conn, query, entry_type=_clean(params.get("type")) or None, limit=100)
        except RuntimeError as exc:
            return {"error": str(exc)}
    return {
        "hits": [
            {"path": h.path, "title": h.title, "type": h.type, "snippet": h.snippet} for h in hits
        ],
        "seconds": round(time.monotonic() - started, 3),
    }


def action_archive_overview(params: dict[str, Any]) -> dict[str, Any]:
    """Count indexed conversations and report dates as recorded in the vault."""
    from eia.db import database
    from eia.db.index import sync

    vault = Path(_vault(params)).resolve()
    if not is_vault(vault):
        raise ValueError(tr("{vault} 不是一个 vault", vault=vault))
    zone = load_config(vault).timezone
    with database(vault) as conn:
        sync(conn, vault)
        rows = conn.execute(
            "SELECT platform, COUNT(*) AS total,"
            " MIN(CAST(strftime('%s', COALESCE(created, updated)) AS INTEGER)) AS first,"
            " MAX(CAST(strftime('%s', COALESCE(updated, created)) AS INTEGER)) AS last"
            " FROM entries WHERE type = 'chat' AND error IS NULL GROUP BY platform"
        ).fetchall()
    first = min((row["first"] for row in rows if row["first"] is not None), default=None)
    last = max((row["last"] for row in rows if row["last"] is not None), default=None)
    return {
        "total": sum(row["total"] for row in rows),
        "platforms": {row["platform"] or "unknown": row["total"] for row in rows},
        "first": dt.datetime.fromtimestamp(first, zone).date().isoformat()
        if first is not None
        else None,
        "last": dt.datetime.fromtimestamp(last, zone).date().isoformat()
        if last is not None
        else None,
    }


def action_sync_overview(params: dict[str, Any]) -> dict[str, Any]:
    from eia.sync import store

    vault = Path(_vault(params)).resolve()
    if not is_vault(vault):
        raise ValueError(tr("{vault} 不是一个 vault", vault=vault))
    return store.overview(vault)


def action_file(params: dict[str, Any]) -> dict[str, Any]:
    vault = Path(_vault(params)).resolve()
    target = (vault / str(params.get("path") or "")).resolve()
    if not target.is_relative_to(vault) or target.suffix.lower() != ".md" or not target.is_file():
        raise ValueError(tr("只能打开 vault 里的 .md 文件"))
    try:
        document = read_document(target)
        meta: dict[str, Any] = document.meta
        body, error = document.body, None
    except FrontmatterError as exc:
        meta, error = {}, str(exc)
        body = target.read_bytes().decode("utf-8", errors="replace")
    return {
        "path": target.relative_to(vault).as_posix(),
        "absolute": str(target),
        "meta": meta,
        "body": body,
        "error": error,
    }


def action_conversations(params: dict[str, Any]) -> dict[str, Any]:
    """vault 里所有对话，最近更新的在前。"""
    files = [f for f in action_files(params)["files"] if f.get("type") == "chat"]
    files.sort(key=lambda f: f["updated"], reverse=True)
    return {"conversations": files}


def action_conversation(params: dict[str, Any]) -> dict[str, Any]:
    """用 eia 的 chat-reader 读一个对话：和 eia chats dump 读到的完全一样。"""
    vault = Path(_vault(params)).resolve()
    target = (vault / str(params.get("path") or "")).resolve()
    if not target.is_relative_to(vault) or target.suffix.lower() != ".md" or not target.is_file():
        raise ValueError(tr("只能打开 vault 里的 .md 文件"))
    try:
        chat = read_chat(target, load_config(vault).timezone)
    except ChatReadError as exc:
        return {"error": tr("这个对话读不了：{exc}", exc=exc)}
    return {
        "path": target.relative_to(vault).as_posix(),
        "absolute": str(target),
        "title": chat.title,
        "platform": chat.platform,
        "tags": list(chat.tags),
        "notes": chat.notes,
        "messages": [
            {
                "role": m.role,
                "time": m.time.strftime("%Y-%m-%d %H:%M") if m.time else None,
                "text": m.text,
                "thinking": m.thinking,
                # 「我」的消息里每段文字的来源（docs/specs/chat-reader.delta-paste.md）
                "parts": [
                    {"source": p.source, "text": p.text.strip()} for p in parts if p.text.strip()
                ]
                if parts is not None
                else None,
            }
            for m, parts in zip(chat.messages, label_chat(chat), strict=True)
        ],
    }


# ---------- 画像（docs/specs/profile.md） ----------


def _profile_range(params: dict[str, Any]) -> list[str]:
    return [*_opt(params, "since", "--since"), *_opt(params, "until", "--until")]


def action_profile_plan(params: dict[str, Any]) -> dict[str, Any]:
    """不加 --yes：只在本机整理，告诉你要发多少，什么都不发。"""
    return run_cli("profile", "run", "--vault", _vault(params), *_profile_range(params))


def action_profile_run(params: dict[str, Any]) -> dict[str, Any]:
    return run_cli("profile", "run", "--vault", _vault(params), *_profile_range(params), "--yes")


def action_profile_ask_plan(params: dict[str, Any]) -> dict[str, Any]:
    """访谈第 1 步：告诉你要发多少，什么都不发。"""
    return run_cli("profile", "ask", "--vault", _vault(params))


def action_profile_ask(params: dict[str, Any]) -> dict[str, Any]:
    return run_cli("profile", "ask", "--vault", _vault(params), "--yes")


_LABELS_LINE = re.compile(r"^(?:\*\*一句话的你：\*\*|# 你：)\s*(.*)$", re.MULTILINE)


def _profile_labels(body: str) -> list[str]:
    match = _LABELS_LINE.search(body)
    return [x.strip() for x in match[1].split("·") if x.strip()] if match else []


# 聊聊（profile.delta-chat.md）：和 eia profile chat 同一个 ChatSession；页面开着时放在内存里
_CHATS: dict[str, chat_mod.ChatSession] = {}
_CHATS_LOCK = threading.Lock()


def _turn(chat: chat_mod.ChatSession, turn: chat_mod.Turn, key: str) -> dict[str, Any]:
    saved = chat.path.relative_to(chat.root).as_posix() if chat.path else ""
    return {
        "session": key,
        "said": turn.said,
        "question": turn.question,
        "number": turn.number,
        "wrap_hint": turn.wrap_hint,
        "ended": chat.ended,
        "saved": saved,
    }


def action_chat_plan(params: dict[str, Any]) -> dict[str, Any]:
    """聊聊第 1 步：告诉你会发什么、发给谁，什么都不发。"""
    try:
        plan = chat_mod.plan_chat(Path(_vault(params))).plan
    except (ProfileAskError, llm.LLMError) as exc:
        return {"error": str(exc)}
    return {
        "model": plan.model,
        "service": plan.service,
        "answers": plan.answers,
        "chars": plan.chars,
        "depth": plan.settings.depth,
    }


def action_chat_start(params: dict[str, Any]) -> dict[str, Any]:
    try:
        chat = chat_mod.plan_chat(Path(_vault(params)))
        turn = chat.start()
    except (ProfileAskError, llm.LLMError) as exc:
        return {"error": str(exc)}
    key = secrets.token_urlsafe(8)
    with _CHATS_LOCK:
        _CHATS[key] = chat
    return _turn(chat, turn, key)


def action_chat_answer(params: dict[str, Any]) -> dict[str, Any]:
    key = str(params.get("session") or "")
    with _CHATS_LOCK:
        chat = _CHATS.get(key)
    if chat is None:
        return {"error": tr("这次聊天已经结束了（或者试用台重启过），点「开始聊聊」重新开始")}
    try:
        turn = chat.answer(str(params.get("text") or ""))
    except llm.LLMError as exc:
        kept = (
            tr("已经说的存在 {v}。", v=chat.path.relative_to(chat.root).as_posix())
            if chat.path
            else ""
        )
        return {"error": f"{exc}。{kept}"}
    if chat.ended:
        with _CHATS_LOCK:
            _CHATS.pop(key, None)
    return _turn(chat, turn, key)


def action_profiles(params: dict[str, Any]) -> dict[str, Any]:
    """vault 里所有画像，最新的在前。"""
    vault = Path(_vault(params)).resolve()
    items = []
    for path in sorted((vault / "profile").glob("*.md")) if (vault / "profile").is_dir() else []:
        try:
            document = read_document(path)
        except FrontmatterError:
            continue
        meta = document.meta
        if meta.get("type") != "profile":
            continue
        items.append(
            {
                "path": path.relative_to(vault).as_posix(),
                "title": str(meta.get("title") or path.stem),
                "created": str(meta.get("created") or ""),
                "period": str(meta.get("period") or ""),
                "chats": meta.get("chats"),
                "model": str(meta.get("model") or ""),
                "labels": _profile_labels(document.body),
            }
        )
    items.sort(key=lambda item: str(item["created"]), reverse=True)
    return {"profiles": items}


def action_profile(params: dict[str, Any]) -> dict[str, Any]:
    vault = Path(_vault(params)).resolve()
    target = (vault / str(params.get("path") or "")).resolve()
    if not target.is_relative_to(vault / "profile") or target.suffix.lower() != ".md":
        raise ValueError(tr("只能打开 profile/ 里的画像"))
    document = read_document(target)
    return {
        "path": target.relative_to(vault).as_posix(),
        "absolute": str(target),
        "meta": {k: str(v) for k, v in document.meta.items()},
        "body": document.body,
    }


# ---------- 工具：数据库、剪藏模板 ----------


def action_db_status(params: dict[str, Any]) -> dict[str, Any]:
    return run_cli("db", "status", "--vault", _vault(params))


def action_db_rebuild(params: dict[str, Any]) -> dict[str, Any]:
    return run_cli("db", "rebuild", "--vault", _vault(params), "--yes")


def action_clip_template(params: dict[str, Any]) -> dict[str, Any]:
    return run_cli("clip", "template", "--vault", _vault(params))


# ---------- 设置：在网页里改 config.yaml 和 .env ----------


def _config_path(params: dict[str, Any]) -> Path:
    vault = Path(_vault(params))
    if not is_vault(vault):
        raise ValueError(
            tr(
                "{vault} 不是一个 vault（找不到 {CONFIG_NAME}），先在「概览」里新建",
                vault=vault,
                CONFIG_NAME=CONFIG_NAME,
            )
        )
    return vault / CONFIG_NAME


def _env_names(vault: Path) -> list[str]:
    from eia.llm.config import read_env_file

    return sorted(name for name, value in read_env_file(vault / ENV_FILE).items() if value)


FEED_KEYS = ("type", "publisher", "url", "min_score", "query", "lang", "country", "platform")


def _describe(config: dict[str, Any]) -> dict[str, Any]:
    """页面上显示一个源：名字、类型、地址或关键词。配置写错的也照样列出来，标上错误。"""
    from eia.headlines.catalog import source_key
    from eia.headlines.config import DEFAULT_NEWSNOW, parse_source

    try:
        feed = parse_source(config, "这个源", window=36, newsnow=DEFAULT_NEWSNOW)
        name, kind, error = feed.name, feed.kind, ""
    except HeadlinesConfigError as exc:
        name, kind, error = str(config.get("publisher") or config.get("type") or "?"), "", str(exc)
    detail = config.get("url") or config.get("query") or config.get("platform") or ""
    return {
        "src": config,
        "key": source_key(config),
        "name": name,
        "kind": kind,
        "detail": str(detail),
        "error": error,
    }


def catalog_groups() -> list[dict[str, Any]]:
    from eia.headlines.catalog import load_catalog

    checked, groups = load_catalog()
    return [
        {
            "name": group.name,
            "note": group.note,
            "checked": checked,
            "sources": [_describe(source.config) for source in group.sources],
        }
        for group in groups
    ]


def _check_config(vault: Path) -> dict[str, Any]:
    report: dict[str, Any] = {}
    try:
        config = llm.load_llm_config(vault, require_key=False)
        report["llm"] = {
            "ok": True,
            "text_key_missing": bool(config.text.api_key_env and not config.text.has_key),
            "has_embed": config.embed is not None,
        }
    except llm.LLMConfigError as exc:
        report["llm"] = {"ok": False, "error": str(exc)}
    try:
        load_headlines_config(vault)
        report["headlines"] = {"ok": True}
    except HeadlinesConfigError as exc:
        report["headlines"] = {"ok": False, "error": str(exc)}
    return report


def action_config_get(params: dict[str, Any]) -> dict[str, Any]:
    path = _config_path(params)
    text = path.read_bytes().decode("utf-8", errors="replace")
    data = yaml.safe_load(text) if text.strip() else {}
    data = data if isinstance(data, dict) else {}
    headlines = data.get("headlines") if isinstance(data.get("headlines"), dict) else None
    feeds = (headlines or {}).get("feeds") or []
    return {
        "path": str(path),
        "text": text,
        "llm": data.get("llm") if isinstance(data.get("llm"), dict) else None,
        "headlines": headlines,
        "current_feeds": [_describe(f) for f in feeds if isinstance(f, dict)],
        "env_names": _env_names(path.parent),
        "presets": presets(),
        "catalog": catalog_groups(),
        "check": _check_config(path.parent),
    }


def _save_config(path: Path, text: str) -> dict[str, Any]:
    try:
        backup = save_config_text(path.parent, text)
    except VaultError as exc:
        return {"error": str(exc)}
    return {"saved": True, "backup": str(backup), "check": _check_config(path.parent)}


def action_config_save_raw(params: dict[str, Any]) -> dict[str, Any]:
    return _save_config(_config_path(params), str(params.get("text") or ""))


def _clean(value: Any) -> str:
    return str(value or "").strip()


def action_config_save_form(params: dict[str, Any]) -> dict[str, Any]:
    path = _config_path(params)
    text = path.read_bytes().decode("utf-8")
    form_llm = params.get("llm")
    if isinstance(form_llm, dict):
        section: dict[str, Any] | None = None
        if form_llm.get("enabled"):
            section = {
                "provider": _clean(form_llm.get("provider")),
                "model": _clean(form_llm.get("model")),
            }
            for name in ("api_base", "api_key_env"):
                if _clean(form_llm.get(name)):
                    section[name] = _clean(form_llm.get(name))
            embed = form_llm.get("embed")
            if isinstance(embed, dict) and embed.get("enabled"):
                section["embed"] = {
                    "provider": "openai_compatible",
                    "model": _clean(embed.get("model")),
                    "api_base": _clean(embed.get("api_base")) or "http://127.0.0.1:11434/v1",
                }
            # 表单里没有的设置（max_tokens、extra_body 的其他项）从现有配置里原样保留
            old = (yaml.safe_load(text) or {}).get("llm") or {}
            old = old if isinstance(old, dict) else {}
            if isinstance(old.get("max_tokens"), int):
                section["max_tokens"] = old["max_tokens"]
            extra = (
                dict(old.get("extra_body") or {}) if isinstance(old.get("extra_body"), dict) else {}
            )
            if form_llm.get("no_thinking"):
                extra["thinking"] = {"type": "disabled"}
            else:
                extra.pop("thinking", None)
            if extra:
                section["extra_body"] = extra
            section["max_retries"] = 2
            section["timeout_s"] = 60
        text = replace_section(text, "llm", section)
    form_hl = params.get("headlines")
    if isinstance(form_hl, dict):
        hl: dict[str, Any] | None = None
        if form_hl.get("enabled"):
            # 各种类型的源原样保存，只留认识的键（不让页面写进别的东西）
            feeds = [
                {key: f[key] for key in FEED_KEYS if f.get(key) not in (None, "")}
                for f in form_hl.get("feeds") or []
                if isinstance(f, dict)
            ]
            old_hl = (yaml.safe_load(text) or {}).get("headlines") or {}
            old_hl = old_hl if isinstance(old_hl, dict) else {}
            if "feeds" not in form_hl:  # 新闻源在「管理 → 新闻雷达」里管，表单不带就保留
                feeds = [f for f in old_hl.get("feeds") or [] if isinstance(f, dict)]
            if not feeds:  # 第一次打开新闻雷达：用推荐的一组
                from eia.app import setup

                feeds = setup.default_feeds(path.parent)
            hl = {
                "min_sources": int(form_hl.get("min_sources") or 3),
                "window_hours": float(form_hl.get("window_hours") or 36),
                "cluster": _clean(form_hl.get("cluster")) or "embed",
            }
            if form_hl.get("similarity") not in (None, ""):
                hl["similarity"] = float(form_hl["similarity"])
            if old_hl.get("newsnow"):
                hl["newsnow"] = old_hl["newsnow"]  # 表单里没有，原样保留
            search = form_hl.get("interest_search")
            if isinstance(search, dict) and search.get("enabled"):
                old_search = old_hl.get("interest_search")
                old_search = old_search if isinstance(old_search, dict) else {}
                # 地区在「新闻源」里改，表单不带就保留
                country = _clean(search.get("country") or old_search.get("country")).upper()
                hl["interest_search"] = {
                    "enabled": True,
                    "lang": _clean(search.get("lang")) or "zh-CN",
                }
                if country or "country" not in old_search:
                    hl["interest_search"]["country"] = country or "US"
            hl["feeds"] = [f for f in feeds if f]
        text = replace_section(text, "headlines", hl)
    return _save_config(path, text)


def action_env_set_key(params: dict[str, Any]) -> dict[str, Any]:
    """把 key 写进 vault 的 .env。值不回传、不打印，页面只知道「已设置」。"""
    vault = _config_path(params).parent
    write_env_key(vault, _clean(params.get("name")), _clean(params.get("value")))
    gitignore = vault / ".gitignore"
    ignored = gitignore.is_file() and ".env" in gitignore.read_text(encoding="utf-8").split()
    return {"saved": True, "env_names": _env_names(vault), "gitignored": ignored}


def action_ollama_models(params: dict[str, Any]) -> dict[str, Any]:
    """列出本机 Ollama 里的模型（只访问 127.0.0.1）。"""
    from eia.app import setup

    status = setup.ollama_status()
    models = [
        {"name": name, "embedding": name in status.embedding_models} for name in status.models
    ]
    return {"running": status.running, "models": models}


def action_open_config(params: dict[str, Any]) -> dict[str, Any]:
    """用系统默认程序打开 config.yaml（Windows 上一般是记事本）。只在本机生效。"""
    import os
    import subprocess
    import sys

    path = _config_path(params)
    if params.get("reveal"):
        if sys.platform == "win32":
            subprocess.Popen(["explorer", "/select,", str(path)])
        else:
            subprocess.Popen(["open" if sys.platform == "darwin" else "xdg-open", str(path.parent)])
    elif sys.platform == "win32":
        os.startfile(path)  # 用户点了按钮才打开，打开的是 vault 自己的配置文件
    else:
        subprocess.Popen(["open" if sys.platform == "darwin" else "xdg-open", str(path)])
    return {"opened": str(path)}


# ---------- 兴趣 ----------


def action_interests_plan(params: dict[str, Any]) -> dict[str, Any]:
    """第 1 步：本机归组，并告诉用户第 2 步要发什么。不调用文本模型。"""
    return run_cli("interests", "draft", "--vault", _vault(params))


def action_interests_name(params: dict[str, Any]) -> dict[str, Any]:
    """第 2 步：用户在页面上点了确认，才把摘录发给文本模型起名。"""
    return run_cli("interests", "draft", "--vault", _vault(params), "--yes")


def action_interests_learn_plan(params: dict[str, Any]) -> dict[str, Any]:
    return run_cli("interests", "learn", "--vault", _vault(params))


def action_interests_learn(params: dict[str, Any]) -> dict[str, Any]:
    return run_cli("interests", "learn", "--vault", _vault(params), "--yes")


# 兴趣分两层、气泡选择、门槛校准（docs/specs/interest-digest.delta-layers.md）


def _topic_json(candidate: Any) -> dict[str, Any]:
    interest = candidate.interest
    return {
        "name": interest.name,
        "description": interest.description,
        "exclude": interest.exclude,
        "search": "、".join(interest.search),
        "source": candidate.source,
        "checked": candidate.checked,
        "news": candidate.news,
    }


def action_interests_layers_get(params: dict[str, Any]) -> dict[str, Any]:
    from eia.interests import draft as draft_mod
    from eia.interests import layers
    from eia.interests.config import OTHER, InterestsError, is_layered

    vault = Path(_vault(params))
    try:
        found = layers.candidates(vault)
        layered = is_layered(vault)
    except InterestsError as exc:
        return {"error": str(exc)}
    draft_path = vault / draft_mod.DRAFT
    if draft_path.is_file():  # 「从对话生成兴趣草稿」的结果也当候选，放进「其他」
        other = next((d for d in found if d.name == OTHER), None)
        if other is None:
            other = layers.DirectionChoice(OTHER)
            found.append(other)
        names = {c.interest.name for d in found for c in d.topics}
        for item in draft_mod.parse_draft(draft_path.read_bytes().decode("utf-8")):
            if item.interest.name not in names:
                other.topics.append(layers.Candidate(item.interest, "草稿"))
    from eia.interests.config import load_interests
    from eia.interests.layers import digest_interests

    saved = {i.name for i in load_interests(vault)}
    in_use: dict[str, list[dict[str, str]]] = {}
    for interest in digest_interests(vault, required=False):  # 现在挑新闻实际在用的
        in_use.setdefault(interest.direction or OTHER, []).append(
            {"name": interest.name, "source": "你保存的" if interest.name in saved else "画像"}
        )
    return {
        "layered": layered,
        "in_use": [{"direction": d, "topics": t} for d, t in in_use.items()],
        "directions": [
            {
                "name": d.name,
                "description": d.description,
                "checked": d.checked,
                "topics": [_topic_json(c) for c in d.topics],
            }
            for d in found
        ],
    }


def action_interests_layers_save(params: dict[str, Any]) -> dict[str, Any]:
    from eia.interests import layers
    from eia.interests.config import Direction, Interest, InterestsError, split_terms

    vault = Path(_vault(params))
    chosen = []
    for d in params.get("directions") or []:
        if not isinstance(d, dict) or not _clean(d.get("name")):
            continue
        name = _clean(d.get("name"))
        topics = tuple(
            Interest(
                _clean(t.get("name")),
                _clean(t.get("description")),
                _clean(t.get("exclude")),
                split_terms(t.get("search")),
                direction=name,
            )
            for t in d.get("topics") or []
            if isinstance(t, dict) and _clean(t.get("name"))
        )
        chosen.append(Direction(name, _clean(d.get("description")), topics))
    try:
        # 画像来的兴趣不写进 interests：点掉的记进 digest.skip（delta-auto 第 2 节）
        saved = layers.save(vault, chosen, source="playground", allow_empty=True)
        layers.set_skip(vault, [_clean(n) for n in params.get("skip") or []])
    except InterestsError as exc:
        return {"error": str(exc)}
    return {"directions": len(saved), "topics": sum(len(d.topics) for d in saved)}


def action_interests_suggest_plan(params: dict[str, Any]) -> dict[str, Any]:
    return run_cli("interests", "suggest", "--vault", _vault(params))


def action_interests_suggest(params: dict[str, Any]) -> dict[str, Any]:
    return run_cli("interests", "suggest", "--vault", _vault(params), "--yes")


def action_digest_calibrate(params: dict[str, Any]) -> dict[str, Any]:
    from eia.interests.config import InterestsError, load_digest_config
    from eia.interests.digest import calibrate
    from eia.llm import LLMError

    vault = Path(_vault(params))
    try:
        result = calibrate(vault, days=int(params.get("days") or 7))
        current = load_digest_config(vault).min_score
    except (InterestsError, LLMError) as exc:
        return {"error": str(exc)}
    return {
        "items": result.items,
        "median": result.median,
        "p90": result.p90,
        "p99": result.p99,
        "current": current,
        "bands": [
            {
                "low": b.low,
                "high": b.high,
                "count": b.count,
                "samples": [
                    {
                        "title": p.item.title,
                        "url": p.item.url,
                        "score": p.score,
                        "interest": p.interest,
                    }
                    for p in b.samples
                ],
            }
            for b in result.bands
        ],
    }


def action_digest_set_min(params: dict[str, Any]) -> dict[str, Any]:
    from eia.interests.config import InterestsError
    from eia.interests.digest import set_min_score

    try:
        set_min_score(Path(_vault(params)), float(params.get("value") or 0))
    except (InterestsError, ValueError) as exc:
        return {"error": str(exc)}
    return {"saved": True}


def action_digest_run(params: dict[str, Any]) -> dict[str, Any]:
    return run_cli("digest", "run", "--vault", _vault(params))


def action_digest_picks(params: dict[str, Any]) -> dict[str, Any]:
    """今天会挑出的报道（预览，不写文件），附上已有的评价。"""
    from eia.headlines.urls import url_key
    from eia.interests.config import InterestsError
    from eia.interests.digest import run_digest
    from eia.interests.feedback import read_feedback

    vault = Path(_vault(params))
    try:
        result = run_digest(vault, dry_run=True)
    except (InterestsError, llm.LLMError) as exc:
        return {"error": str(exc), "no_interests": isinstance(exc, InterestsError)}
    rated = {url_key(f.url): f for f in read_feedback(vault)}
    picks = []
    for pick in result.picks:
        fb = rated.get(url_key(pick.item.url))
        picks.append(
            {
                "url": pick.item.url,
                "title": pick.item.title,
                "publisher": pick.item.publisher,
                "interest": pick.interest,
                "direction": pick.direction,
                "weight": pick.weight,
                "score": pick.score,
                "published": pick.item.published.isoformat(),
                "relevant": fb.relevant if fb else None,
                "stars": fb.stars if fb else None,
                "why": fb.why if fb else None,
            }
        )
    return {
        "picks": picks,
        "candidates": result.candidates,
        "dropped_feedback": result.dropped_by_feedback,
        "dropped_exclude": result.dropped_by_exclude,
    }


def action_digest_rate(params: dict[str, Any]) -> dict[str, Any]:
    from eia.interests.config import InterestsError
    from eia.interests.feedback import rate

    stars = params.get("stars")
    try:
        record = rate(
            Path(_vault(params)),
            _clean(params.get("url")),
            title=_clean(params.get("title")),
            publisher=_clean(params.get("publisher")),
            interest=_clean(params.get("interest")) or None,
            relevant=params.get("relevant") if isinstance(params.get("relevant"), bool) else None,
            stars=int(stars) if stars not in (None, "", 0) else None,
            why=_clean(params.get("why")) or None,
        )
    except InterestsError as exc:
        return {"error": str(exc)}
    return {"saved": True, "title": record.title}


# ---------- 开始使用（docs/specs/onboarding.md 第 4 节） ----------


def action_setup_state(params: dict[str, Any]) -> dict[str, Any]:
    """第一次打开时用：默认放在哪、电脑的时区、现在配了哪些。"""
    from eia.app import setup

    raw_vault = str(params.get("vault") or "").strip()  # 第一次打开时还没有，不报错
    vault = Path(raw_vault) if raw_vault else None
    state: dict[str, Any] = {
        "default_vault": str(setup.default_vault()),
        "timezone": setup.guess_timezone(),
        "timezones": setup.timezones(),
        "presets": setup.presets(),
        "language": i18n.of_vault(vault) if vault is not None else None,
        "platform": sys.platform,
        "vault": None,
    }
    if vault is not None and is_vault(vault):
        data = yaml.safe_load((vault / CONFIG_NAME).read_bytes().decode("utf-8")) or {}
        data = data if isinstance(data, dict) else {}
        raw = data.get("llm")
        llm_section: dict[str, Any] = raw if isinstance(raw, dict) else {}
        state["vault"] = {
            "path": str(vault),
            "timezone": str(data.get("timezone") or ""),
            "llm": bool(llm_section),
            "embed": isinstance(llm_section.get("embed"), dict),
            "headlines": isinstance(data.get("headlines"), dict),
            "chats": sum(1 for _ in (vault / "chats").rglob("*.md"))
            if (vault / "chats").is_dir()
            else 0,
        }
    return state


def action_setup_vault(params: dict[str, Any]) -> dict[str, Any]:
    """第 1 步：知识库放在哪 + 时区（onboarding.delta-reorder.md 第 1 节）。

    新建的知识库记下网页现在的语言、时区，并按时区猜的地区写一份默认新闻源（第 2 节）；
    已经有的知识库只在时区改了时写时区，新闻源一个字不改。
    """
    from eia.app import setup

    result = setup.open_vault(str(params.get("path") or ""))
    root = Path(result.path)
    zone = _clean(params.get("timezone"))
    if result.created:
        update_section(root, "language", i18n.current())
    if zone and (result.created or zone != setup.vault_timezone(root)):
        setup.set_timezone(root, zone)
    news = setup.apply_default_news(root, zone) if result.created else None
    return {"path": result.path, "created": result.created, "news": news}


def action_setup_pick_folder(params: dict[str, Any]) -> dict[str, Any]:
    """系统自带的选文件夹窗口；弹不出来时返回 fallback，页面改用列表（第 6 节）。"""
    from eia.app import setup

    return setup.pick_folder(_clean(params.get("path")))


def action_set_language(params: dict[str, Any]) -> dict[str, Any]:
    """切换界面语言：已经有知识库就写进 config.yaml（保留注释、先备份），网页自己记一份。"""
    language = i18n.normalize(params.get("language"))
    if language is None:
        raise ValueError(tr("只支持 zh 和 en"))
    raw = str(params.get("vault") or "").strip()
    saved = bool(raw) and is_vault(Path(raw))
    if saved:
        update_section(Path(raw), "language", language)
    i18n.use(language)
    return {"language": language, "saved": saved}


def action_setup_folders(params: dict[str, Any]) -> dict[str, Any]:
    from eia.app import setup

    return setup.list_folder(str(params.get("path") or ""))


def action_setup_timezone(params: dict[str, Any]) -> dict[str, Any]:
    from eia.app import setup

    setup.set_timezone(_config_path(params).parent, _clean(params.get("timezone")))
    return {"saved": True}


def action_setup_ai(params: dict[str, Any]) -> dict[str, Any]:
    from eia.app import setup

    return setup.save_ai(
        _config_path(params).parent,
        _clean(params.get("choice")),
        model=_clean(params.get("model")),
        api_base=_clean(params.get("api_base")),
        key=str(params.get("key") or ""),
    )


def action_setup_ollama(params: dict[str, Any]) -> dict[str, Any]:
    """本机 Ollama 的情况和下载进度（只访问 127.0.0.1）。"""
    from dataclasses import asdict

    from eia.app import setup

    status = setup.ollama_status()
    return {
        "running": status.running,
        "models": status.models,
        "embedding_models": status.embedding_models,
        "has_embed": status.has_embed,
        "model": setup.EMBED_MODEL,
        "size": tr(setup.EMBED_SIZE),
        "pull": asdict(setup.pull_progress()),
    }


def action_setup_pull(params: dict[str, Any]) -> dict[str, Any]:
    """用户点了「下载」才调。"""
    from dataclasses import asdict

    from eia.app import setup

    return asdict(setup.start_pull())


def action_setup_embed(params: dict[str, Any]) -> dict[str, Any]:
    from eia.app import setup

    return setup.save_embed(_config_path(params).parent, bool(params.get("use")))


def action_sources_get(params: dict[str, Any]) -> dict[str, Any]:
    from eia.app import sources

    return sources.state(_config_path(params).parent)


def action_sources_defaults(params: dict[str, Any]) -> dict[str, Any]:
    """已有知识库但还没配新闻源：用户点了「用推荐的一组」才写（作者 2026-12-02 定）。"""
    from eia.app import setup

    root = _config_path(params).parent
    return {"news": setup.apply_default_news(root)}


def action_sources_toggle(params: dict[str, Any]) -> dict[str, Any]:
    from eia.app import sources

    root = _config_path(params).parent
    on = bool(params.get("on"))
    if params.get("group"):
        return sources.set_group(root, _clean(params.get("group")), on)
    return sources.set_source(root, str(params.get("key") or ""), on)


def action_sources_region(params: dict[str, Any]) -> dict[str, Any]:
    from eia.app import sources

    return sources.set_region(_config_path(params).parent, _clean(params.get("region")))


def action_sources_discover(params: dict[str, Any]) -> dict[str, Any]:
    """找一找：只读网页、先抓一次，不写配置。"""
    from eia.app import sources

    return sources.discover(_clean(params.get("url")))


def action_sources_add(params: dict[str, Any]) -> dict[str, Any]:
    from eia.app import sources

    root = _config_path(params).parent
    if params.get("query"):
        return sources.add_query(root, _clean(params.get("query")))
    return sources.add_source(root, _clean(params.get("url")), _clean(params.get("publisher")))


def action_sources_dismiss(params: dict[str, Any]) -> dict[str, Any]:
    from eia.app import sources

    return sources.dismiss(_config_path(params).parent, _clean(params.get("group")))


def action_vault_folders(params: dict[str, Any]) -> dict[str, Any]:
    from eia.app import setup

    root = _config_path(params).parent
    return {"path": str(root), "folders": setup.vault_folders(root)}


def action_open_folder(params: dict[str, Any]) -> dict[str, Any]:
    """只打开知识库里面的文件夹：页面传名字，路径由这里算（F26-15）。"""
    from eia.app import setup

    target = setup.folder_path(_config_path(params).parent, _clean(params.get("name")))
    setup.open_folder(target)
    return {"opened": str(target)}


def action_setup_schedule(params: dict[str, Any]) -> dict[str, Any]:
    """Windows 登记每天 8:00；别的系统只给出要加进 crontab 的那一行，不改任何东西。"""
    from eia.schedule import windows

    vault = _config_path(params).parent
    if not windows.supported():
        return {"supported": False, "hint": windows.manual_hint("headlines", vault)}
    return {
        "supported": True,
        **run_cli("schedule", "install", "headlines", "--at", "08:00", "--vault", str(vault)),
    }


def action_setup_import(params: dict[str, Any]) -> dict[str, Any]:
    """导入一个导出包：认出是哪家再导入，返回个数；认不出就说清楚，不导入。"""
    from eia.app import setup

    path = Path(_clean(params.get("path")).strip('"'))
    if not path.is_file():
        raise ValueError(tr("找不到这个文件：{path}", path=path))
    return setup.import_export(Path(_vault(params)), path)


ACTIONS = {
    name.removeprefix("action_"): func
    for name, func in globals().items()
    if name.startswith("action_") and callable(func)
}


def make_handler(token: str, port: int, default_vault: str) -> type[BaseHTTPRequestHandler]:
    allowed_hosts = {f"127.0.0.1:{port}", f"localhost:{port}"}

    class Handler(BaseHTTPRequestHandler):
        def _send(self, status: int, body: bytes, content_type: str) -> None:
            self.send_response(status)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.end_headers()
            self.wfile.write(body)

        def _json(self, status: int, payload: dict[str, Any]) -> None:
            body = json.dumps(payload, ensure_ascii=False, default=str).encode("utf-8")
            self._send(status, body, "application/json; charset=utf-8")

        def _host_ok(self) -> bool:
            return self.headers.get("Host", "") in allowed_hosts

        def do_GET(self) -> None:
            if not self._host_ok():
                self._json(HTTPStatus.FORBIDDEN, {"error": tr("Host 不对")})
                return
            if self.path not in ("/", "/index.html"):
                self._json(HTTPStatus.NOT_FOUND, {"error": tr("没有这个页面")})
                return
            html = PAGE.read_text(encoding="utf-8")
            language = i18n.of_vault(default_vault) if default_vault else None
            html = (
                html.replace("__TOKEN__", token)
                .replace("__DEFAULT_VAULT__", json.dumps(default_vault))
                .replace("__LANGUAGE__", json.dumps(language))
                .replace("__EN__", json.dumps(i18n.catalog("en"), ensure_ascii=False))
            )
            self._send(HTTPStatus.OK, html.encode("utf-8"), "text/html; charset=utf-8")

        def do_POST(self) -> None:
            i18n.use(self.headers.get("X-Eia-Lang"))  # 网页现在用的语言（i18n.md 3.1）
            if not self._host_ok() or self.headers.get("X-Playground-Token") != token:
                self._json(HTTPStatus.FORBIDDEN, {"error": tr("令牌不对，请刷新页面")})
                return
            length = int(self.headers.get("Content-Length") or 0)
            if self.path.startswith("/upload?"):
                self._json(HTTPStatus.OK, self._upload(length))
                return
            if self.path != "/api" or length > MAX_BODY:
                self._json(HTTPStatus.BAD_REQUEST, {"error": tr("请求不对")})
                return
            try:
                request = json.loads(self.rfile.read(length).decode("utf-8"))
                action = ACTIONS[str(request.get("action"))]
                self._json(HTTPStatus.OK, action(request.get("params") or {}))
            except KeyError:
                self._json(HTTPStatus.BAD_REQUEST, {"error": tr("没有这个操作")})
            except (ValueError, OSError, VaultError) as exc:
                self._json(HTTPStatus.OK, {"error": str(exc)})
            except Exception as exc:  # 试用工具：任何意外都告诉页面，而不是断开连接
                self._json(
                    HTTPStatus.OK,
                    {
                        "error": tr(
                            "出错了：{__name__}：{exc}", __name__=type(exc).__name__, exc=exc
                        )
                    },
                )

        def _upload(self, length: int) -> dict[str, Any]:
            """拖进页面的导出包：先存到知识库外面的临时文件夹，导完删掉（onboarding 第 4 节）。"""
            import tempfile
            import urllib.parse

            query = urllib.parse.parse_qs(urllib.parse.urlsplit(self.path).query)
            name = Path((query.get("name") or ["export.zip"])[0]).name
            vault = (query.get("vault") or [""])[0]
            if not name.lower().endswith(".zip") or length <= 0 or length > MAX_UPLOAD:
                return {"error": tr("只能拖 zip 格式的导出包（最大 4 GB）")}
            with tempfile.TemporaryDirectory(prefix="eia-upload-") as folder:
                target = Path(folder) / name
                with target.open("wb") as out:
                    left = length
                    while left > 0:
                        chunk = self.rfile.read(min(left, 1 << 20))
                        if not chunk:
                            return {"error": tr("上传断了，请再拖一次")}
                        out.write(chunk)
                        left -= len(chunk)
                try:
                    return action_setup_import({"vault": vault, "path": str(target)})
                except (ValueError, OSError, VaultError) as exc:
                    return {"error": str(exc)}

        def log_message(self, format: str, *args: Any) -> None:
            """不打印每个请求（里面可能有路径），只在出错时由上面返回给页面。"""

    return Handler


class LocalServer(ThreadingHTTPServer):
    # Windows 上 SO_REUSEADDR 会让两个程序同时占用同一个端口，端口被占用也发现不了
    allow_reuse_address = sys.platform != "win32"


def bind(token: str, port: int, vault: str) -> ThreadingHTTPServer:
    """端口被占用或被 Windows 保留（WinError 10013）时，往后换几个，最后让系统随便给一个。"""
    for candidate in [*range(port, port + 10), 0]:
        try:
            server = LocalServer(("127.0.0.1", candidate), make_handler(token, 0, vault))
        except OSError:
            continue
        actual = server.server_address[1]
        # Host 检查要用真实端口
        server.RequestHandlerClass = make_handler(token, actual, vault)
        if candidate != port:
            print(
                tr(
                    "端口 {port} 用不了（被占用或被系统保留），换成了 {actual}",
                    port=port,
                    actual=actual,
                )
            )
        return server
    raise OSError(tr("找不到能用的端口"))


def serve(vault: str, port: int, open_browser: bool) -> None:
    token = secrets.token_urlsafe(24)
    server = bind(token, port, vault)
    port = server.server_address[1]
    url = f"http://127.0.0.1:{port}/"
    print(tr("eia 已打开：{url}   （关掉这个窗口或按 Ctrl+C 就停止）", url=url))
    if open_browser:
        webbrowser.open(url)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print(tr("已停止"))
    finally:
        server.server_close()
