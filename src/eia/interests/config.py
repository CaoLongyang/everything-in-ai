"""config.yaml 的 interests 段和 digest 段（docs/specs/interest-digest.md 第 3、5、9 节）。

兴趣分两层（docs/specs/interest-digest.delta-layers.md 第 1 节）：大方向下面挂具体话题。
带 `topics:` 的一项是大方向（`topics: []` 表示只勾了方向、没选话题）；
没有 `topics:` 的是 V1 的平铺写法，读的时候当作「其他」方向下的话题，不改文件。
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yaml

from eia.i18n import mark, tr
from eia.schema.vault import CONFIG_NAME, is_vault


class InterestsError(Exception):
    """兴趣或 digest 配置有问题，或者缺少前置步骤。"""


@dataclass(frozen=True)
class Interest:
    name: str
    description: str = ""
    exclude: str = ""
    search: tuple[str, ...] = ()  # 按兴趣搜新闻用的关键词（headline-radar.delta-sources 第 5 节）
    direction: str = ""  # 属于哪个大方向；V1 的平铺写法是 OTHER
    topic: bool = True  # False = 只勾了大方向、没选话题：大方向自己当一条兴趣用

    @property
    def text(self) -> str:
        return f"{self.name}：{self.description}" if self.description else self.name

    def as_config(self) -> dict[str, Any]:
        data: dict[str, Any] = {"name": self.name}
        if self.description:
            data["description"] = self.description
        if self.exclude:
            data["exclude"] = self.exclude
        if self.search:
            data["search"] = list(self.search)
        return data


OTHER = mark("其他")

# 固定的大方向（interest-digest.delta-layers.md 第 2 节）
DIRECTIONS: tuple[str, ...] = (
    mark("科技"),
    mark("AI"),
    mark("编程"),
    mark("理财"),
    mark("商业"),
    mark("时事"),
    mark("国际"),
    mark("科学"),
    mark("健康"),
    mark("体育"),
    mark("游戏"),
    mark("音乐"),
    mark("影视"),
    mark("读书"),
    mark("历史"),
    mark("哲学"),
    mark("宗教信仰"),
    mark("教育"),
    mark("旅行"),
    mark("汽车"),
    mark("美食"),
)


def normalize_direction(name: str) -> str:
    """AI 给的方向名归到固定的大方向：本来就是的照用；包含某个固定方向的取最长的那个
    （「哲学宗教信仰」→「宗教信仰」）；都不像的放进「其他」。"""
    name = "".join(name.split())
    if name in DIRECTIONS or name == OTHER:
        return name
    found = [d for d in DIRECTIONS if d.lower() in name.lower()]
    return max(found, key=len) if found else OTHER


@dataclass(frozen=True)
class Direction:
    name: str
    description: str = ""
    topics: tuple[Interest, ...] = ()

    def as_config(self) -> dict[str, Any]:
        data: dict[str, Any] = {"name": self.name}
        if self.description:
            data["description"] = self.description
        data["topics"] = [topic.as_config() for topic in self.topics]
        return data


def split_terms(value: Any) -> tuple[str, ...]:
    """关键词可以写成列表，也可以写成用顿号、逗号分隔的一行。去掉空的和重复的。"""
    raw = value if isinstance(value, list) else re.split(r"[、,，;；]", str(value or ""))
    terms: list[str] = []
    for term in raw:
        text = " ".join(str(term).split())
        if text and text not in terms:
            terms.append(text)
    return tuple(terms)


@dataclass(frozen=True)
class DigestConfig:
    # 0.45：ADR 0006 第 9 条的起步值（interest-digest.delta-auto.md 第 4 节）
    min_score: float = 0.45
    per_interest: int = 5
    max_items: int = 30
    skip: tuple[str, ...] = ()  # 画像里不用来挑新闻的兴趣（名字）


def _section(root: Path, key: str) -> Any:
    if not is_vault(root):
        raise InterestsError(
            tr(
                "{root} 不是一个 vault（找不到 {CONFIG_NAME}），请先运行 eia init",
                root=root,
                CONFIG_NAME=CONFIG_NAME,
            )
        )
    try:
        data = yaml.safe_load((root / CONFIG_NAME).read_bytes().decode("utf-8"))
    except (yaml.YAMLError, UnicodeDecodeError) as exc:
        raise InterestsError(
            tr("{CONFIG_NAME} 无法读取：{exc}", CONFIG_NAME=CONFIG_NAME, exc=exc)
        ) from exc
    return data.get(key) if isinstance(data, dict) else None


def load_interests(root: Path) -> list[Interest]:
    """打分用的一条条兴趣：每个话题一条；只勾了大方向的，大方向自己一条。没有配置时返回空列表。"""
    interests: list[Interest] = []
    for direction in load_directions(root):
        if not direction.topics:
            interests.append(
                Interest(
                    direction.name, direction.description, direction=direction.name, topic=False
                )
            )
        interests.extend(direction.topics)
    return interests


def load_directions(root: Path) -> list[Direction]:
    """两层的兴趣。V1 的平铺写法都放进「其他」方向，排在最后。"""
    section = _section(root, "interests")
    if section is None:
        return []
    if not isinstance(section, list):
        raise InterestsError(tr("config.yaml 里的 interests 应该是一个列表"))
    directions: list[Direction] = []
    loose: list[Interest] = []
    for index, item in enumerate(section, start=1):
        if isinstance(item, dict) and "topics" in item:
            name = str(item.get("name") or "").strip()
            if not name:
                raise InterestsError(tr("interests 第 {index} 项缺少 name", index=index))
            raw = item.get("topics") or []
            if not isinstance(raw, list):
                raise InterestsError(
                    tr(
                        "interests 第 {index} 项（{name}）的 topics 应该是一个列表",
                        index=index,
                        name=name,
                    )
                )
            topics = tuple(
                _topic(t, f"{name} 的第 {n} 个话题", name) for n, t in enumerate(raw, start=1)
            )
            description = str(item.get("description") or "").strip()
            directions.append(Direction(name, description, topics))
            continue
        loose.append(_topic(item, f"第 {index} 项", OTHER))
    if loose:
        directions.append(Direction(OTHER, "", tuple(loose)))
    return directions


def is_layered(root: Path) -> bool:
    """config.yaml 的兴趣是不是已经是两层的写法。"""
    section = _section(root, "interests")
    return isinstance(section, list) and any(
        isinstance(item, dict) and "topics" in item for item in section
    )


def _topic(item: Any, where: str, direction: str) -> Interest:
    if isinstance(item, str) and item.strip():
        return Interest(item.strip(), direction=direction)
    if not isinstance(item, dict) or not str(item.get("name") or "").strip():
        raise InterestsError(tr("interests {where}缺少 name", where=where))
    return Interest(
        name=str(item["name"]).strip(),
        description=str(item.get("description") or "").strip(),
        exclude=str(item.get("exclude") or "").strip(),
        search=split_terms(item.get("search")),
        direction=direction,
    )


def load_digest_section(root: Path) -> dict[str, Any]:
    """digest 段原样的一份拷贝（没有就是空的）。"""
    section = _section(root, "digest") or {}
    if not isinstance(section, dict):
        raise InterestsError(tr("config.yaml 里的 digest 应该是一组键值"))
    return dict(section)


def load_digest_config(root: Path) -> DigestConfig:
    section = _section(root, "digest") or {}
    if not isinstance(section, dict):
        raise InterestsError(tr("config.yaml 里的 digest 应该是一组键值"))
    defaults = DigestConfig()
    min_score = _number(section, "min_score", defaults.min_score)
    if not 0 < min_score <= 1:
        raise InterestsError(tr("digest.min_score 应该在 0 到 1 之间"))
    per_interest = int(_number(section, "per_interest", defaults.per_interest))
    max_items = int(_number(section, "max_items", defaults.max_items))
    if per_interest < 1 or max_items < 1:
        raise InterestsError(tr("digest.per_interest 和 digest.max_items 至少是 1"))
    return DigestConfig(min_score, per_interest, max_items, split_terms(section.get("skip")))


def _number(section: dict[str, Any], name: str, default: float) -> float:
    value = section.get(name)
    if value is None:
        return default
    if isinstance(value, bool) or not isinstance(value, int | float):
        raise InterestsError(tr("digest.{name} 应该是数字", name=name))
    return float(value)
