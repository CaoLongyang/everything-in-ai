"""界面语言（docs/specs/i18n.md）：中文原文当钥匙，英文在 `en.json`。

- 代码里写 `tr("已导入 {n} 个对话", n=n)`；中文界面原样返回，英文界面查 `en.json`，查不到退回中文。
- 当前语言：先看 `use()` / `use_vault()` 定下的（命令行读 `--vault` 时、网页每次请求时定），
  再看环境变量 `EIA_LANG`，都没有就是中文。没写 `language` 的老知识库一律中文。
- 测试（tests/test_i18n.py）守着：每个 `tr()` 的钥匙在 `en.json` 都有英文、没有多余的、占位符一致。
"""

from __future__ import annotations

import json
import os
import re
from contextvars import ContextVar
from functools import cache
from importlib import resources
from pathlib import Path
from typing import Any

LANGUAGES = ("zh", "en")
DEFAULT = "zh"
_current: ContextVar[str | None] = ContextVar("eia_language", default=None)
_LINE = re.compile(r"^language:\s*['\"]?(zh|en)['\"]?\s*(?:#.*)?$", re.MULTILINE)


def normalize(value: object) -> str | None:
    """`en-US`、`EN`、`zh-CN` 这类写法归成 `en` / `zh`；认不出返回 None。"""
    text = str(value or "").strip().lower()[:2]
    return text if text in LANGUAGES else None


def current() -> str:
    return _current.get() or normalize(os.environ.get("EIA_LANG")) or DEFAULT


def use(language: object) -> None:
    """定下当前语言；None 或认不出就回到默认（`EIA_LANG`，再到中文）。"""
    _current.set(normalize(language))


def of_vault(root: Path | str) -> str | None:
    """知识库的语言：没有 config.yaml 返回 None；有但没写 `language` 就是中文（老用户不变）。"""
    try:
        text = (Path(root) / "config.yaml").read_text(encoding="utf-8")
    except OSError:
        return None
    match = _LINE.search(text)
    return match.group(1) if match else DEFAULT


def use_vault(root: Path | str) -> None:
    language = of_vault(root)
    if language:
        _current.set(language)


@cache
def catalog(language: str) -> dict[str, str]:
    if language == DEFAULT:
        return {}
    data = resources.files("eia.i18n").joinpath(f"{language}.json").read_text(encoding="utf-8")
    loaded: dict[str, str] = json.loads(data)
    return loaded


def mark(text: str) -> str:
    """只登记钥匙、原样返回：模块顶层的常量在导入时还不知道语言，显示时再 `tr(常量)`。"""
    return text


def tr(text: str, /, **values: Any) -> str:
    language = current()
    template = text if language == DEFAULT else catalog(language).get(text, text)
    return template.format(**values) if values else template
