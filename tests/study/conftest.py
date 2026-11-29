"""学习弱点清单测试的公共工具：虚构的对话和假的文本模型。不连网、不花钱。"""

from __future__ import annotations

import datetime as dt
import json
import re
from pathlib import Path
from typing import Any

import pytest
import yaml

from eia.chat.importer import import_conversations
from eia.chat.model import Conversation, Message
from eia.llm import Client
from eia.llm._base import Reply
from eia.llm.config import load_llm_config
from eia.llm.errors import LLMCallError
from eia.schema.vault import CONFIG_NAME, init_vault
from eia.study.prompts import EXTRACT_SYSTEM, MERGE_SYSTEM

NOW = dt.datetime(2026, 11, 29, 2, 0, tzinfo=dt.UTC)
MINUTE = dt.timedelta(minutes=1)

LLM: dict[str, Any] = {
    "provider": "openai_compatible",
    "model": "deepseek-v4-flash",
    "api_base": "https://api.deepseek.com",
}

LONG_BEFORE = "前" * 600 + "这是前面回答的结尾"
LONG_AFTER = "关键：组数取 log2 位。" + "后" * 600
OWN_LONG = "set index 是什么意思" + "啊" * 600
PASTED_AI = "为什么要这样设计？因为缓存要按组来找，这是 AI 之前回答里的一段话。"
FAKE_QUOTE = "我从来没有说过这句被编出来的话"
FAKE_COURSE = "ABC9999"


def _conv(cid: str, title: str, start: dt.datetime, turns: list[tuple[str, str]]) -> Conversation:
    messages: list[Message] = []
    when = start
    for role, text in turns:
        messages.append(Message("user" if role == "u" else "assistant", when, text))
        when += MINUTE
    return Conversation("chatgpt", cid, title, start, messages[-1].time, None, tuple(messages))


def day(y: int, m: int, d: int) -> dt.datetime:
    return dt.datetime(y, m, d, 2, 0, tzinfo=dt.UTC)


def conversations() -> list[Conversation]:
    return [
        _conv(
            "cache1",
            "CSC1003 Cache 复习",
            day(2026, 6, 1),
            [
                ("a", "先讲一下 cache。" + LONG_BEFORE),
                ("u", OWN_LONG),
                ("a", LONG_AFTER),
                ("u", "还是不懂 set index 怎么算"),
                ("a", "set index 用地址中间几位。"),
            ],
        ),
        _conv(
            "cache2",
            "缓存问题",
            day(2026, 11, 20),
            [
                ("u", "组索引为什么是这几位"),
                ("a", "因为组数是 2 的幂。"),
                ("u", "组索引还是不明白"),
                ("a", "再举个例子。"),
            ],
        ),
        _conv(
            "java",
            "CSC1002复习 Java",
            day(2026, 11, 1),
            [
                ("u", "static 方法什么意思"),
                ("a", PASTED_AI),
                ("u", f"{PASTED_AI}\n\n好的\n\n```java\n// 为什么这里报错\n```"),
                ("a", "继续。"),
                ("u", "构造函数是什么意思"),
                ("a", "构造函数在 new 的时候调用。"),
            ],
        ),
        _conv("friend", "朋友", day(2026, 10, 1), [("u", "为什么我朋友不回我"), ("a", "也许忙。")]),
        _conv("plain", "闲聊", day(2026, 10, 2), [("u", "今天天气不错"), ("a", "是的。")]),
    ]


_CONCEPTS = [
    ("set index", "set index", "CSC1003"),
    ("组索引", "cache 的组索引", "CSC1003"),
    ("static", "static 方法", "CSC1003"),  # 标题里是 CSC1002，应该用标题的
    ("构造函数", "构造函数", FAKE_COURSE),  # 不在课程列表里，也应该用标题的
]


class FakeModel:
    """第 2 步：每处给一条；另外每处编一句原话、再引用一个不存在的编号。
    第 3 步：把 set index 和组索引合成一组，再编一个不存在的名字、漏掉其他名字。"""

    def __init__(self) -> None:
        self.calls: list[tuple[str | None, str]] = []
        self.garble = ""  # 第 2 步：提示词里有这个标题的批次，回复不是 JSON
        self.fail_on_extract: int | None = None  # 第 2 步第几次请求时网络断掉

    @property
    def extract_prompts(self) -> list[str]:
        return [p for s, p in self.calls if s == EXTRACT_SYSTEM]

    @property
    def merge_prompts(self) -> list[str]:
        return [p for s, p in self.calls if s == MERGE_SYSTEM]

    def embed(self, texts: list[str]) -> list[list[float]]:
        raise AssertionError("学习弱点清单不用向量")

    def complete(self, prompt: str, system: str | None, json_schema: Any) -> Reply:
        self.calls.append((system, prompt))
        if system == EXTRACT_SYSTEM:
            if (
                self.fail_on_extract is not None
                and len(self.extract_prompts) >= self.fail_on_extract
            ):
                raise LLMCallError("假装网络断了")
            if self.garble and self.garble in prompt:
                return Reply("这不是 JSON")
            return Reply(json.dumps(self._extract(prompt), ensure_ascii=False))
        if system == MERGE_SYSTEM:
            names = prompt.split("\n\n", 1)[1].splitlines()
            groups: list[dict[str, Any]] = []
            pair = [n for n in names if n in ("set index", "cache 的组索引")]
            if len(pair) == 2:
                groups.append({"name": "cache 的 set index", "members": [*pair, "编出来的概念"]})
            return Reply(json.dumps({"groups": groups}, ensure_ascii=False))
        raise AssertionError(f"没想到的请求：{system}")

    def _extract(self, prompt: str) -> dict[str, Any]:
        items: list[dict[str, Any]] = []
        label = ""
        real: dict[str, int] = {}  # 编号 → 真的那一条在 items 里的位置
        for line in prompt.splitlines():
            head = re.match(r"^--- (M\d+) · ", line)
            if head:
                label = head[1]
                continue
            if line.startswith("[AI 后面说的] "):
                if label in real:
                    items[real[label]]["click"] = line.removeprefix("[AI 后面说的] ")[:10]
                continue
            said = re.match(r"^\[我\] (.+)$", line)
            if not said or "朋友" in said[1]:
                continue
            text = said[1]
            concept, course = next(((c, k) for w, c, k in _CONCEPTS if w in text), ("别的概念", ""))
            real[label] = len(items)
            items.append(
                {
                    "moment": label,
                    "concept": concept,
                    "course": course,
                    "stuck": f"卡在{concept}",
                    "quote": text[:12],
                }
            )
            items.append({"moment": label, "concept": concept, "quote": FAKE_QUOTE})
        items.append({"moment": "M99", "concept": "不存在", "quote": "x"})
        return {"items": items}


@pytest.fixture
def model() -> FakeModel:
    return FakeModel()


@pytest.fixture
def vault(tmp_path: Path, model: FakeModel, monkeypatch: pytest.MonkeyPatch) -> Path:
    root = tmp_path / "vault"
    init_vault(root)
    config = {"schema": 1, "timezone": "Asia/Singapore", "llm": LLM}
    (root / CONFIG_NAME).write_text(yaml.safe_dump(config, allow_unicode=True), encoding="utf-8")
    import_conversations(root, conversations())

    def _client(vault: Path | None = None) -> Client:
        return Client(
            load_llm_config(vault or Path(".")),
            lambda endpoint, timeout: model,
            sleep=lambda _s: None,
        )

    monkeypatch.setattr("eia.llm.get_client", _client)
    return root


def add_chat(root: Path, conversation: Conversation) -> None:
    import_conversations(root, [conversation])


def conv(cid: str, title: str, start: dt.datetime, turns: list[tuple[str, str]]) -> Conversation:
    return _conv(cid, title, start, turns)
