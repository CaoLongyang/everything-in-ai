"""网页里的「开始使用」（docs/specs/onboarding.md 第 4 节）：每一步要做的事，网页和测试都调这里。

改已有配置只用 `schema/configedit.py`（保留注释、先备份）；key 只写进 vault 的 `.env`。
访问网络的只有本机 Ollama（127.0.0.1），而且下载模型要用户点了才做。
"""

from __future__ import annotations

import datetime as dt
import json
import os
import re
import subprocess
import sys
import threading
import urllib.error
import urllib.request
import zipfile
from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError, available_timezones

import yaml

from eia import i18n
from eia.headlines.regions import REGION_BY_CODE, Region, guess_region
from eia.i18n import mark, tr
from eia.schema.configedit import update_section
from eia.schema.io import atomic_write
from eia.schema.vault import CONFIG_NAME, init_vault, is_vault

ENV_FILE = ".env"
OLLAMA = "http://127.0.0.1:11434"
EMBED_MODEL = "bge-m3"
EMBED_SIZE = mark("约 1.2 GB")
_ENV_NAME = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")


class SetupError(ValueError):
    """填的东西不对，页面上原样显示。"""


# ---------- 1. 知识库放在哪 ----------


def default_vault(home: Path | None = None) -> Path:
    home = home or Path.home()
    documents = home / "Documents"
    return (documents if documents.is_dir() else home) / "eia-vault"


@dataclass
class VaultResult:
    path: str
    created: bool


def open_vault(path: str) -> VaultResult:
    """已经是知识库就直接用；没有就建（已有的文件不会被改动）。"""
    text = path.strip().strip('"')
    if not text:
        raise SetupError(tr("请填一个文件夹"))
    root = Path(text).expanduser()
    if root.exists() and not root.is_dir():
        raise SetupError(tr("{root} 是一个文件，不是文件夹", root=root))
    if is_vault(root):
        return VaultResult(str(root.resolve()), False)
    init_vault(root)
    return VaultResult(str(root.resolve()), True)


def list_folder(path: str) -> dict[str, Any]:
    """给「换一个文件夹」用：列出子文件夹（不列文件、不读内容）。"""
    root = Path(path.strip() or str(Path.home())).expanduser()
    if not root.is_dir():
        root = Path.home()
    try:
        children = sorted(
            (p for p in root.iterdir() if p.is_dir() and not p.name.startswith(".")),
            key=lambda p: p.name.lower(),
        )
    except OSError:
        children = []
    parent = root.parent if root.parent != root else None
    return {
        "path": str(root),
        "parent": str(parent) if parent else "",
        "folders": [{"name": p.name, "path": str(p), "vault": is_vault(p)} for p in children],
    }


# 系统自带的选文件夹窗口（onboarding.delta-reorder.md 第 6 节）：放进子进程里跑，
# 窗口置顶，免得被浏览器挡住；弹不出来（没有 tkinter、没有图形界面）就退回页面里的列表。
PICKER_SCRIPT = """
import sys
try:
    import tkinter
    from tkinter import filedialog
    root = tkinter.Tk()
except Exception:
    sys.exit(3)
root.withdraw()
root.attributes("-topmost", True)
chosen = filedialog.askdirectory(parent=root, initialdir=sys.argv[1] or None, mustexist=False)
sys.stdout.buffer.write((chosen or "").encode("utf-8"))
"""
PICKER_TIMEOUT_S = 600

Picker = Callable[[str], "subprocess.CompletedProcess[bytes]"]


def _run_picker(start: str) -> subprocess.CompletedProcess[bytes]:
    return subprocess.run(
        [sys.executable, "-c", PICKER_SCRIPT, start],
        capture_output=True,
        timeout=PICKER_TIMEOUT_S,
        check=False,
    )


def pick_folder(start: str = "", runner: Picker | None = None) -> dict[str, Any]:
    """弹出系统的选文件夹窗口。返回 {"path": 选的路径}（点了取消是空的），或 {"fallback": True}。"""
    try:
        result = (runner or _run_picker)(start.strip())
    except (OSError, subprocess.SubprocessError):
        return {"fallback": True}
    if result.returncode != 0:
        return {"fallback": True}
    chosen = result.stdout.decode("utf-8", errors="replace").strip()
    return {"path": str(Path(chosen)) if chosen else ""}


# ---------- 2. 时区 ----------

# Windows 的时区名（tzutil /g）→ IANA 名。只列常见的；认不出就按现在的时差猜。
WINDOWS_ZONES = {
    "China Standard Time": "Asia/Shanghai",
    "Taipei Standard Time": "Asia/Taipei",
    "Singapore Standard Time": "Asia/Singapore",
    "Tokyo Standard Time": "Asia/Tokyo",
    "Korea Standard Time": "Asia/Seoul",
    "India Standard Time": "Asia/Kolkata",
    "Nepal Standard Time": "Asia/Kathmandu",
    "SE Asia Standard Time": "Asia/Bangkok",
    "W. Australia Standard Time": "Australia/Perth",
    "AUS Eastern Standard Time": "Australia/Sydney",
    "New Zealand Standard Time": "Pacific/Auckland",
    "GMT Standard Time": "Europe/London",
    "W. Europe Standard Time": "Europe/Berlin",
    "Romance Standard Time": "Europe/Paris",
    "Central Europe Standard Time": "Europe/Budapest",
    "Russian Standard Time": "Europe/Moscow",
    "Arabian Standard Time": "Asia/Dubai",
    "Eastern Standard Time": "America/New_York",
    "Central Standard Time": "America/Chicago",
    "Mountain Standard Time": "America/Denver",
    "Pacific Standard Time": "America/Los_Angeles",
    "UTC": "UTC",
}
# 只知道时差时按这个顺序挑第一个时差一样的
COMMON_ZONES = (
    "Asia/Shanghai",
    "Asia/Singapore",
    "Asia/Tokyo",
    "Asia/Kolkata",
    "Asia/Kathmandu",
    "Asia/Bangkok",
    "Asia/Dubai",
    "Europe/London",
    "Europe/Berlin",
    "Europe/Moscow",
    "America/New_York",
    "America/Chicago",
    "America/Denver",
    "America/Los_Angeles",
    "Australia/Sydney",
    "Pacific/Auckland",
    "UTC",
)


def _valid(name: str) -> bool:
    try:
        ZoneInfo(name)
    except (ZoneInfoNotFoundError, ValueError):
        return False
    return True


def guess_timezone(
    *,
    environ: dict[str, str] | None = None,
    localtime: Path = Path("/etc/localtime"),
    windows_name: Callable[[], str] | None = None,
    now: dt.datetime | None = None,
) -> str:
    """电脑的时区（IANA 名）。依次看 TZ、/etc/localtime、Windows 的 tzutil，最后按时差猜。"""
    env = os.environ if environ is None else environ
    if env.get("TZ") and _valid(env["TZ"]):
        return env["TZ"]
    if localtime.is_symlink():
        target = str(localtime.resolve())
        if "zoneinfo/" in target and _valid(target.split("zoneinfo/", 1)[1]):
            return target.split("zoneinfo/", 1)[1]
    if windows_name is not None or sys.platform == "win32":
        name = (windows_name or _tzutil)()
        if WINDOWS_ZONES.get(name):
            return WINDOWS_ZONES[name]
    moment = now or dt.datetime.now(dt.UTC)
    offset = moment.astimezone().utcoffset()
    for zone in COMMON_ZONES:
        if moment.astimezone(ZoneInfo(zone)).utcoffset() == offset:
            return zone
    return "UTC"


def _tzutil() -> str:
    try:
        result = subprocess.run(["tzutil", "/g"], capture_output=True, text=True, check=False)
    except OSError:
        return ""
    return result.stdout.strip()


def timezones() -> list[str]:
    return sorted(z for z in available_timezones() if "/" in z and not z.startswith("Etc/"))


def vault_timezone(root: Path) -> str:
    return str(_load(root).get("timezone") or "")


def set_timezone(root: Path, name: str) -> None:
    if not _valid(name):
        raise SetupError(tr("不认识这个时区：{name}", name=name))
    update_section(root, "timezone", name)


# ---------- 3. 用哪个 AI ----------

# 只预填确认过的模型名；其他留空，让用户去服务商文档查
PROVIDER_PRESETS: list[dict[str, Any]] = [
    {
        "id": "deepseek",
        "name": "DeepSeek",
        "note": mark("便宜，中文好（推荐）"),
        "provider": "openai_compatible",
        "model": "deepseek-v4-flash",
        "api_base": "https://api.deepseek.com",
        "api_key_env": "DEEPSEEK_API_KEY",
        "key_url": "https://platform.deepseek.com/api_keys",
        "no_thinking": True,  # 2026-11-21 实测：默认的思考模式会占掉大部分输出额度
    },
    {
        "id": "claude",
        "name": "Claude",
        "note": mark("Anthropic 的模型"),
        "provider": "anthropic",
        "model": "claude-haiku-5-5",
        "api_base": "",
        "api_key_env": "ANTHROPIC_API_KEY",
        "key_url": "https://console.anthropic.com/settings/keys",
    },
    {
        "id": "openai",
        "name": "OpenAI",
        "note": mark("模型名要自己填"),
        "provider": "openai_compatible",
        "model": "",
        "api_base": "https://api.openai.com/v1",
        "api_key_env": "OPENAI_API_KEY",
        "key_url": "https://platform.openai.com/api-keys",
    },
    {
        "id": "qwen",
        "name": mark("通义千问"),
        "note": mark("模型名要自己填"),
        "provider": "openai_compatible",
        "model": "",
        "api_base": "https://dashscope.aliyuncs.com/compatible-mode/v1",
        "api_key_env": "DASHSCOPE_API_KEY",
        "key_url": "https://bailian.console.aliyun.com/",
    },
    {
        "id": "kimi",
        "name": "Kimi",
        "note": mark("模型名要自己填"),
        "provider": "openai_compatible",
        "model": "",
        "api_base": "https://api.moonshot.cn/v1",
        "api_key_env": "MOONSHOT_API_KEY",
        "key_url": "https://platform.moonshot.cn/console/api-keys",
    },
    {
        "id": "ollama",
        "name": mark("本机 Ollama"),
        "note": mark("不花钱、不出电脑，但写画像效果差很多"),
        "provider": "openai_compatible",
        "model": "",
        "api_base": f"{OLLAMA}/v1",
        "api_key_env": "",
        "key_url": "",
    },
]
PRESETS = {p["id"]: p for p in PROVIDER_PRESETS}


def presets() -> list[dict[str, Any]]:
    """给网页看的 AI 服务列表：名字和说明按当前语言。"""
    return [{**p, "name": tr(p["name"]), "note": tr(p["note"])} for p in PROVIDER_PRESETS]


NONE = "none"


def _load(root: Path) -> dict[str, Any]:
    data = yaml.safe_load((root / CONFIG_NAME).read_bytes().decode("utf-8")) or {}
    return data if isinstance(data, dict) else {}


def save_ai(
    root: Path,
    choice: str,
    *,
    model: str = "",
    api_base: str = "",
    key: str = "",
) -> dict[str, Any]:
    """写 llm 段（已有的 embed、max_tokens 等保留）；key 写进 .env。选「先不用」就删掉 llm 段。"""
    if choice == NONE:
        update_section(root, "llm", None)
        return {"llm": False}
    preset = PRESETS.get(choice)
    if preset is None:
        raise SetupError(tr("没有这个选项：{choice}", choice=choice))
    model = model.strip() or preset["model"]
    if not model:
        raise SetupError(tr("{name} 要填模型名（去服务商的文档里查）", name=preset["name"]))
    old = _load(root).get("llm")
    old = old if isinstance(old, dict) else {}
    section: dict[str, Any] = {"provider": preset["provider"], "model": model}
    base = api_base.strip() or preset["api_base"]
    if base:
        section["api_base"] = base
    if preset["api_key_env"]:
        section["api_key_env"] = preset["api_key_env"]
    extra = dict(old["extra_body"]) if isinstance(old.get("extra_body"), dict) else {}
    if preset.get("no_thinking"):
        extra["thinking"] = {"type": "disabled"}
    if extra:
        section["extra_body"] = extra
    for name in ("max_tokens", "max_retries", "timeout_s", "embed"):
        if name in old:
            section[name] = old[name]
    update_section(root, "llm", section)
    if key.strip():
        if not preset["api_key_env"]:
            raise SetupError(tr("{name} 不用 key", name=preset["name"]))
        write_env_key(root, preset["api_key_env"], key)
    return {"llm": True, "key_env": preset["api_key_env"], "has_key": has_env_key(root, preset)}


def has_env_key(root: Path, preset: dict[str, Any]) -> bool:
    from eia.llm.config import read_env_file

    name = preset["api_key_env"]
    return bool(name) and bool(os.environ.get(name) or read_env_file(root / ENV_FILE).get(name))


def write_env_key(root: Path, name: str, value: str) -> None:
    """把 key 写进 vault 的 .env（同名的旧行换掉）。值不回传、不打印。"""
    value = value.strip()
    if not _ENV_NAME.match(name):
        raise SetupError(tr("环境变量名只能用字母、数字和下划线，例如 DEEPSEEK_API_KEY"))
    if not value or "\n" in value or "\r" in value:
        raise SetupError(tr("key 不能为空，也不能有换行"))
    env = root / ENV_FILE
    lines = env.read_bytes().decode("utf-8-sig").splitlines() if env.is_file() else []
    kept = [
        line
        for line in lines
        if line.split("=", 1)[0].strip().removeprefix("export ").strip() != name
    ]
    kept.append(f"{name}={value}")
    atomic_write(env, "\n".join(kept) + "\n")


# ---------- 4. 向量模型 ----------

Fetch = Callable[[str, bytes | None, float], Any]


def _fetch(url: str, body: bytes | None, timeout: float) -> Any:
    request = urllib.request.Request(url, data=body, method="POST" if body else "GET")
    return urllib.request.urlopen(request, timeout=timeout)  # 只用于 127.0.0.1


@dataclass
class OllamaStatus:
    running: bool
    models: list[str] = field(default_factory=list)
    embedding_models: list[str] = field(default_factory=list)

    @property
    def has_embed(self) -> bool:
        return any(m.split(":")[0] == EMBED_MODEL for m in self.models)


def ollama_status(fetch: Fetch = _fetch) -> OllamaStatus:
    try:
        with fetch(f"{OLLAMA}/api/tags", None, 3) as response:
            data = json.loads(response.read().decode("utf-8"))
    except (OSError, urllib.error.URLError, ValueError):
        return OllamaStatus(False)
    status = OllamaStatus(True)
    for model in data.get("models") or []:
        name = str(model.get("name") or "")
        status.models.append(name)
        if (
            "embedding" in (model.get("capabilities") or [])
            or "embed" in name
            or name.startswith("bge")
        ):
            status.embedding_models.append(name)
    return status


@dataclass
class Pull:
    state: str = ""  # "" 没开始 / running / done / failed
    completed: int = 0
    total: int = 0
    message: str = ""


_PULL = Pull()
_PULL_LOCK = threading.Lock()


def pull_progress() -> Pull:
    with _PULL_LOCK:
        return Pull(_PULL.state, _PULL.completed, _PULL.total, _PULL.message)


def start_pull(fetch: Fetch = _fetch, *, wait: bool = False) -> Pull:
    """用户点了「下载」才调：让本机 Ollama 下载向量模型，进度在 pull_progress 里。"""
    with _PULL_LOCK:
        if _PULL.state == "running":
            return Pull(_PULL.state, _PULL.completed, _PULL.total, _PULL.message)
        _PULL.state, _PULL.completed, _PULL.total, _PULL.message = "running", 0, 0, tr("开始下载")
    thread = threading.Thread(target=_pull, args=(fetch, i18n.current()), daemon=True)
    thread.start()
    if wait:
        thread.join()
    return pull_progress()


def _pull(fetch: Fetch, language: str = i18n.DEFAULT) -> None:
    i18n.use(language)  # 新线程不带请求的语言
    body = json.dumps({"model": EMBED_MODEL, "stream": True}).encode("utf-8")
    try:
        with fetch(f"{OLLAMA}/api/pull", body, 3600) as response:
            for raw in response:
                line = json.loads(raw.decode("utf-8") or "{}")
                with _PULL_LOCK:
                    if line.get("error"):
                        _PULL.state, _PULL.message = "failed", str(line["error"])
                        return
                    _PULL.message = str(line.get("status") or _PULL.message)
                    _PULL.total = int(line.get("total") or _PULL.total)
                    _PULL.completed = int(line.get("completed") or _PULL.completed)
    except (OSError, urllib.error.URLError, ValueError) as exc:
        with _PULL_LOCK:
            _PULL.state, _PULL.message = "failed", tr("下载失败：{exc}", exc=exc)
        return
    with _PULL_LOCK:
        _PULL.state, _PULL.message = "done", tr("下载好了")


def save_embed(root: Path, use: bool) -> dict[str, Any]:
    """use=True：用本机 Ollama 的 bge-m3；False：不用向量模型，新闻按用词归组。

    向量模型挂在 llm 段下面，所以没选 AI 服务时用不了（页面上会说）。
    """
    data = _load(root)
    llm_section = data.get("llm")
    if use:
        if not isinstance(llm_section, dict):
            raise SetupError(
                tr("向量模型要先在上一步选一个 AI 服务（不想花钱可以选「本机 Ollama」）")
            )
        llm_section["embed"] = {
            "provider": "openai_compatible",
            "model": EMBED_MODEL,
            "api_base": f"{OLLAMA}/v1",
        }
        update_section(root, "llm", llm_section)
    elif isinstance(llm_section, dict) and "embed" in llm_section:
        llm_section.pop("embed")
        update_section(root, "llm", llm_section)
    headlines = data.get("headlines")
    if isinstance(headlines, dict):
        headlines["cluster"] = "embed" if use else "lexical"
        update_section(root, "headlines", headlines)
    return {"embed": use}


# ---------- 默认新闻源（开始使用里不再单独问，onboarding.delta-reorder.md 第 2 节） ----------


# 不管哪个地区都默认开的组（onboarding.delta-reorder.md 第 2 节，2026-12-02 作者定）。
# 基督教、体育·足球、跑步、游戏、财经、开发者默认不开，设置里能开。
DEFAULT_GROUPS = ("国际新闻", "科技", "AI", "科学")
CHINESE_HOT = ("hotlist:zhihu", "hotlist:weibo", "hotlist:bilibili")  # 中文地区默认勾上


def short_key(config: dict[str, Any]) -> str:
    """页面上用的短名字：rss 用地址，其他用类型（热榜带平台名）。"""
    if config.get("url"):
        return str(config["url"])
    if config.get("type") == "hotlist":
        return f"hotlist:{config.get('platform')}"
    return str(config.get("type") or "")


def _catalog() -> list[tuple[str, str, list[tuple[str, str, dict[str, Any]]]]]:
    """（组名, 说明, [(短名字, 显示的名字, 配置)]）。"""
    from eia.headlines.catalog import load_catalog

    _, groups = load_catalog()
    return [
        (
            g.name,
            g.note,
            [(short_key(s.config), s.feed.label or s.feed.publisher, s.config) for s in g.sources],
        )
        for g in groups
    ]


def default_keys(region: Region) -> list[str]:
    """默认开的源：通用的几组 + 这个地区自己的组；中文地区再加几个中文热榜。"""
    keys: list[str] = []
    for name, _, sources in _catalog():
        if name in DEFAULT_GROUPS or name in region.groups:
            keys += [k for k, _, _ in sources]
    if region.code in ("CN", "HK", "TW"):
        keys += CHINESE_HOT
    return list(dict.fromkeys(keys))


def default_feeds(root: Path) -> list[dict[str, Any]]:
    """按知识库的时区猜地区，默认开的源的配置（和 save_news 写的一样）。"""
    region = guess_region(vault_timezone(root) or guess_timezone())
    by_key = {k: config for _, _, sources in _catalog() for k, _, config in sources}
    return [dict(by_key[k]) for k in default_keys(region) if k in by_key]


def has_news(root: Path) -> bool:
    return isinstance(_load(root).get("headlines"), dict)


def apply_default_news(root: Path, zone: str = "") -> dict[str, Any] | None:
    """没有 headlines 段时写一份默认的（按时区猜地区）；已经有的一个字不改，返回 None。"""
    if has_news(root):
        return None
    if not zone:
        raw = _load(root).get("timezone")
        zone = str(raw) if raw else guess_timezone()
    return save_news(root, guess_region(zone).code)


def save_news(root: Path, region_code: str, keys: list[str] | None = None) -> dict[str, Any]:
    """写 headlines 段：选中的源（都来自推荐源目录）+ 这个地区的 Google News 搜索。

    已有的 headlines 段里页面不管的设置（门槛、每天几条、三句话、newsnow 地址……）保留。
    """
    region = REGION_BY_CODE.get(region_code)
    if region is None:
        raise SetupError(tr("没有这个地区：{region_code}", region_code=region_code))
    chosen = keys if keys is not None else default_keys(region)
    by_key = {k: config for _, _, sources in _catalog() for k, _, config in sources}
    feeds = [by_key[k] for k in dict.fromkeys(chosen) if k in by_key]
    if not feeds:
        raise SetupError(tr("至少选一个新闻源"))
    data = _load(root)
    old = data.get("headlines")
    section: dict[str, Any] = dict(old) if isinstance(old, dict) else {}
    llm_section = data.get("llm")
    has_embed = isinstance(llm_section, dict) and isinstance(llm_section.get("embed"), dict)
    section.setdefault("min_sources", 3)
    section.setdefault("window_hours", 36)
    section["cluster"] = "embed" if has_embed else "lexical"
    section.setdefault("daily", 5)
    search: dict[str, Any] = {"enabled": True, "lang": region.lang}
    if region.code:
        search["country"] = region.code
    section["interest_search"] = search
    section["feeds"] = feeds
    update_section(root, "headlines", section)
    return {"feeds": len(feeds), "cluster": section["cluster"], "country": region.code}


# ---------- 2. 导入对话 ----------

PLATFORMS = {"chatgpt": "ChatGPT", "claude": "Claude", "gemini": "Gemini"}
PEEK = 256 * 1024


def detect_platform(path: Path) -> str | None:
    """看 zip 里面认是哪家的导出：ChatGPT 和 Claude 都有 conversations.json，按里面的字段分。"""
    try:
        with zipfile.ZipFile(path) as archive:
            names = archive.namelist()
            conv = next(
                (n for n in names if re.fullmatch(r"conversations(-\d+)?\.json", Path(n).name)),
                None,
            )
            if conv is not None:
                with archive.open(conv) as handle:
                    head = handle.read(PEEK).decode("utf-8", errors="ignore")
                if '"mapping"' in head:
                    return "chatgpt"
                if '"chat_messages"' in head:
                    return "claude"
                return None
            for name in names:
                if name.lower().endswith(".json"):
                    with archive.open(name) as handle:
                        head = handle.read(PEEK).decode("utf-8", errors="ignore")
                    if '"messages"' in head:
                        return "gemini"
    except (zipfile.BadZipFile, OSError):
        return None
    return None


def import_export(root: Path, path: Path) -> dict[str, Any]:
    """认出是哪家再导入，返回个数（新导入、更新、没变、跳过）；认不出就说清楚，不导入。"""
    from eia.chat import chatgpt, claude, gemini
    from eia.chat.importer import import_conversations
    from eia.chat.model import ExportFormatError
    from eia.schema.vault import VaultError

    platform = detect_platform(path)
    if platform is None:
        raise SetupError(
            tr("{name} 看不出是 ChatGPT、Claude 还是 Gemini 的导出包，没有导入", name=path.name)
        )
    try:
        if platform == "chatgpt":
            conversations, notes = chatgpt.read_export(path)
        elif platform == "claude":
            conversations, notes = claude.read_exports((path,))
        else:
            conversations, notes = gemini.read_export(path)
        # Gemini 插件可能某次没加载完：消息比文件里少时不覆盖（和 eia import gemini 一样）
        result = import_conversations(root, conversations, refuse_fewer=platform == "gemini")
    except (ExportFormatError, VaultError) as exc:
        raise SetupError(tr("{exc}。没有写入任何文件", exc=exc)) from exc
    detail = [*notes, *(f"{p}  {reason}" for p, reason in result.skipped)]
    return {
        "platform": PLATFORMS[platform],
        "total": len(conversations),
        "created": len(result.created),
        "updated": len(result.updated),
        "unchanged": result.unchanged,
        "skipped": len(result.skipped),
        "detail": "\n".join(str(line) for line in detail),
    }


def downloads_folder(home: Path | None = None) -> Path:
    return (home or Path.home()) / "Downloads"


def recent_zips(folder: Path | None = None, limit: int = 10) -> list[dict[str, Any]]:
    """「下载」文件夹里最新的几个 zip（只列名字和大小，不读内容）。"""
    folder = folder or downloads_folder()
    try:
        files = sorted(folder.glob("*.zip"), key=lambda p: p.stat().st_mtime, reverse=True)
    except OSError:
        return []
    return [
        {"path": str(p), "name": p.name, "mb": round(p.stat().st_size / 1e6, 1)}
        for p in files[:limit]
    ]


# ---------- 设置：文件存在哪（onboarding.delta-reorder.md 第 7 节） ----------

# 页面只能传这里的名字；路径由后端按知识库算出来
FOLDERS: tuple[tuple[str, str, str], ...] = (
    ("vault", "", mark("知识库")),
    ("chats", "chats", mark("对话")),
    ("profile", "profile", mark("画像")),
    ("headlines", "inbox/headlines", mark("新闻")),
    ("digest", "inbox/digest", mark("兴趣简报")),
    ("clips", "inbox/clips", mark("剪藏")),
)


def vault_folders(root: Path) -> list[dict[str, Any]]:
    return [
        {"name": name, "label": tr(label), "path": str(root / rel), "exists": (root / rel).is_dir()}
        for name, rel, label in FOLDERS
    ]


def folder_path(root: Path, name: str) -> Path:
    """按名字找知识库里面的文件夹；不认识的名字、算出来在知识库外面的一律拒绝（F26-15）。"""
    rel = next((r for n, r, _ in FOLDERS if n == name), None)
    if rel is None:
        raise SetupError(tr("只能打开知识库里面的文件夹"))
    base = root.resolve()
    target = (base / rel).resolve()
    if target != base and base not in target.parents:
        raise SetupError(tr("只能打开知识库里面的文件夹"))
    if not target.is_dir():
        raise SetupError(tr("{path} 还没有建出来", path=target))
    return target


def open_folder(path: Path, launch: Callable[[list[str]], Any] | None = None) -> None:
    """在资源管理器 / 访达 / 文件管理器里打开。"""
    if launch is None:
        if sys.platform == "win32":
            os.startfile(path)  # 用户点了按钮才打开，打开的是知识库里的文件夹
            return
        launch = subprocess.Popen
    launch(["open" if sys.platform == "darwin" else "xdg-open", str(path)])
