"""桌面上的「eia」：双击就打开网页（docs/specs/onboarding.md 第 3 节第 3 步）。

- Windows：桌面和开始菜单各放一个 `eia.cmd`（会开一个窗口，关掉窗口 eia 就停了）。
- macOS：桌面放一个 `eia.command`（双击用「终端」打开）。
- Linux：放一个 `.desktop` 到应用菜单；桌面环境各不相同，另外打印命令。

只新建文件；同名文件已经存在、而且不是 eia 写的，就不碰它。
"""

from __future__ import annotations

import os
import shutil
import stat
import sys
from dataclasses import dataclass, field
from pathlib import Path

from eia.i18n import tr
from eia.schema.io import atomic_write

MARK = "eia-shortcut"  # 写在文件里，认出是不是自己写的


@dataclass
class ShortcutResult:
    written: list[Path] = field(default_factory=list)
    skipped: list[Path] = field(default_factory=list)
    hint: str = ""


def eia_command() -> str:
    """装好的 eia 可执行文件；找不到时用当前的 Python 跑。"""
    found = shutil.which("eia")
    return found or f'"{sys.executable}" -m eia'


def _quote(command: str) -> str:
    return command if command.startswith('"') else f'"{command}"'


def install(
    *,
    home: Path | None = None,
    platform: str = sys.platform,
    appdata: str | None = None,
    command: str | None = None,
) -> ShortcutResult:
    home = home or Path.home()
    command = command or eia_command()
    result = ShortcutResult()
    if platform == "win32":
        start_menu = Path(appdata or os.environ.get("APPDATA") or home / "AppData" / "Roaming")
        text = f"@echo off\r\nrem {MARK}\r\ntitle eia\r\n{_quote(command)} app\r\n"
        targets = [
            _desktop(home) / "eia.cmd",
            start_menu / "Microsoft" / "Windows" / "Start Menu" / "Programs" / "eia.cmd",
        ]
        for target in targets:
            _write(target, text, result, executable=False)
    elif platform == "darwin":
        text = f"#!/bin/sh\n# {MARK}\nexec {_quote(command)} app\n"
        _write(_desktop(home) / "eia.command", text, result, executable=True)
    else:
        text = (
            "[Desktop Entry]\n"
            f"# {MARK}\n"
            "Type=Application\nName=eia\nComment=打开 eia 的网页\n"
            f"Exec={_quote(command)} app\nTerminal=true\n"
        )
        _write(
            home / ".local" / "share" / "applications" / "eia.desktop",
            text,
            result,
            executable=True,
        )
        result.hint = tr("也可以在终端里运行：{command} app", command=command)
    return result


def _desktop(home: Path) -> Path:
    for name in ("Desktop", "桌面"):
        if (home / name).is_dir():
            return home / name
    return home / "Desktop"


def _write(target: Path, text: str, result: ShortcutResult, *, executable: bool) -> None:
    if target.exists():
        try:
            mine = MARK in target.read_text(encoding="utf-8", errors="ignore")
        except OSError:
            mine = False
        if not mine:
            result.skipped.append(target)
            return
    target.parent.mkdir(parents=True, exist_ok=True)
    atomic_write(target, text)
    if executable:
        target.chmod(target.stat().st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)
    result.written.append(target)
