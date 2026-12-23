"""与平台无关的对话数据。各平台的解析器都输出这个结构。"""

from __future__ import annotations

import datetime as dt
from dataclasses import dataclass
from typing import Literal

from eia.i18n import tr

Role = Literal["user", "assistant"]


class ExportFormatError(Exception):
    """导出文件的格式不认识。出现时整次导入停止，不写任何文件。"""


def parse_export_timestamp(value: object, where: str) -> dt.datetime:
    """Read a timezone-aware ISO timestamp from a conversation export."""
    if not isinstance(value, str):
        raise ExportFormatError(
            tr(
                "{where} 应为 ISO 时间字符串，实际是 {__name__}",
                where=where,
                __name__=type(value).__name__,
            )
        )
    try:
        parsed = dt.datetime.fromisoformat(value)
    except ValueError as exc:
        raise ExportFormatError(
            tr("{where} 不是合法的时间：{value}", where=where, value=value)
        ) from exc
    if parsed.tzinfo is None:
        raise ExportFormatError(tr("{where} 缺少时区：{value}", where=where, value=value))
    return parsed.astimezone(dt.UTC).replace(microsecond=0)


@dataclass(frozen=True)
class Message:
    role: Role
    time: dt.datetime
    text: str
    thinking: str = ""  # 模型的思考过程；只有用户要求导入时才有内容


@dataclass(frozen=True)
class Conversation:
    platform: str
    conversation_id: str
    title: str
    created: dt.datetime
    updated: dt.datetime
    model: str | None
    messages: tuple[Message, ...]
    # 这次导入是否包含思考过程；None 表示该平台不支持这个选项，不写进 frontmatter
    thinking: bool | None = None
    # 回到原对话的链接；导出里没有时为 None，不写进 frontmatter
    url: str | None = None
