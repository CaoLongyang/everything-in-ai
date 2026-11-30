"""F21-08 至 F21-11：挑新闻用画像里的兴趣加上自己保存的。

见 docs/specs/interest-digest.delta-auto.md。
"""

from __future__ import annotations

from pathlib import Path

import pytest
import yaml

from eia.headlines import run as headlines
from eia.headlines.config import load_headlines_config
from eia.interests import digest as digest_mod
from eia.interests import layers
from eia.interests.config import InterestsError, load_digest_config, normalize_direction
from eia.schema.vault import CONFIG_NAME

from .conftest import NOW, item, set_interests, stock_items

PROFILE = """---
schema: 1
id: profile-20261130-abcdef
type: profile
title: 2026-11-30 画像
created: 2026-11-30T01:00:00Z
status: inbox
---

## 兴趣

### Java 编程

> 挑新闻用：方向 编程 · 关键词 java · 画像里写的 java 代码说明

- [ ] 你在学 Java[^1]

### 汽车生活

> 挑新闻用：方向 汽车 · 关键词 car insurance、驾照 · 汽车保险和驾照新规

- [ ] 你在考驾照[^2]

### 作业

> 挑新闻用：不太会有新闻，不用来挑

- [ ] 你在交作业[^3]

## 证据
"""

SAVED = [
    {"name": "宗教信仰", "description": "上帝、信仰和神学", "topics": []},
    {"name": "编程", "topics": [{"name": "Java 编程", "description": "我自己写的 java 说明"}]},
]


def _profile(vault: Path) -> None:
    (vault / "profile").mkdir(exist_ok=True)
    (vault / "profile" / "2026-11-30 画像.md").write_text(PROFILE, encoding="utf-8")


# ---------- F21-08 画像的兴趣 + 保存的 ----------


def test_F21_08_profile_interests_plus_saved(vault: Path) -> None:
    with pytest.raises(InterestsError, match="先生成画像"):
        layers.digest_interests(vault)  # 两边都没有
    _profile(vault)
    set_interests(vault, SAVED)
    found = [(i.direction, i.name, i.description) for i in layers.digest_interests(vault)]
    assert found == [
        ("宗教信仰", "宗教信仰", "上帝、信仰和神学"),
        ("编程", "Java 编程", "我自己写的 java 说明"),  # 同名以保存的为准
        ("汽车", "汽车生活", "汽车保险和驾照新规"),  # 画像里的；「作业」没有新闻，不用
    ]

    stock_items(vault, [item(n, f"汽车驾照新规 {n}") for n in range(3)])
    result = digest_mod.run_digest(vault, now=NOW, dry_run=True)
    assert {p.interest for p in result.picks} == {"汽车生活"}

    layers.set_skip(vault, ["汽车生活"])
    assert "汽车生活" not in [i.name for i in layers.digest_interests(vault)]


# ---------- F21-09 点掉画像里的兴趣只改 digest.skip ----------


def test_F21_09_skip_only_touches_digest_skip(vault: Path) -> None:
    _profile(vault)
    set_interests(vault, SAVED, per_interest=3)
    car = next(
        c for d in layers.candidates(vault) for c in d.topics if c.interest.name == "汽车生活"
    )
    assert (car.source, car.checked) == ("画像", True)  # 在用的画像兴趣是选上的
    before = yaml.safe_load((vault / CONFIG_NAME).read_text(encoding="utf-8"))

    layers.set_skip(vault, ["汽车生活", " ", "汽车生活"])
    after = yaml.safe_load((vault / CONFIG_NAME).read_text(encoding="utf-8"))
    assert after["digest"] == {"per_interest": 3, "skip": ["汽车生活"]}
    assert {k: v for k, v in after.items() if k != "digest"} == {
        k: v for k, v in before.items() if k != "digest"
    }
    car = next(
        c for d in layers.candidates(vault) for c in d.topics if c.interest.name == "汽车生活"
    )
    assert not car.checked

    layers.set_skip(vault, [])  # 再点上
    assert "skip" not in yaml.safe_load((vault / CONFIG_NAME).read_text(encoding="utf-8"))["digest"]


# ---------- F21-10 门槛默认 0.45 ----------


def test_F21_10_default_min_score(vault: Path) -> None:
    assert load_digest_config(vault).min_score == 0.45


# ---------- F21-11 按兴趣搜 Google News 也用画像里的 ----------


def test_F21_11_interest_search_uses_profile_interests(vault: Path) -> None:
    _profile(vault)
    set_interests(vault, SAVED)
    data = yaml.safe_load((vault / CONFIG_NAME).read_text(encoding="utf-8"))
    data["headlines"] = {
        "cluster": "lexical",
        "feeds": [{"publisher": "BBC", "url": "https://bbc.example/rss"}],
        "interest_search": {"enabled": True, "lang": "zh-CN", "country": "my"},
    }
    (vault / CONFIG_NAME).write_text(yaml.safe_dump(data, allow_unicode=True), encoding="utf-8")
    queries = [f.query for f in headlines.all_feeds(vault, load_headlines_config(vault)) if f.query]
    assert queries == ["宗教信仰", "Java 编程", "car insurance OR 驾照"]
    layers.set_skip(vault, ["汽车生活"])
    queries = [f.query for f in headlines.all_feeds(vault, load_headlines_config(vault)) if f.query]
    assert queries == ["宗教信仰", "Java 编程"]


# ---------- F21-12 意思差不多的以保存的为准 ----------

SIMILAR = PROFILE.replace(
    "### 作业",
    "### 上帝与神学\n\n> 挑新闻用：方向 宗教信仰 · 关键词 神学 · 神学和信仰\n\n"
    "- [ ] 你读神学\n\n### 作业",
)


def test_F21_12_similar_profile_interest_uses_saved(vault: Path) -> None:
    (vault / "profile").mkdir(exist_ok=True)
    (vault / "profile" / "2026-11-30 画像.md").write_text(SIMILAR, encoding="utf-8")
    set_interests(vault, SAVED)
    names = [i.name for i in layers.digest_interests(vault)]
    assert names == ["宗教信仰", "Java 编程", "汽车生活"]  # 「上帝与神学」和保存的「宗教信仰」重复

    data = yaml.safe_load((vault / CONFIG_NAME).read_text(encoding="utf-8"))
    del data["llm"]["embed"]  # 没有向量模型：只按名字去重，不报错
    (vault / CONFIG_NAME).write_text(yaml.safe_dump(data, allow_unicode=True), encoding="utf-8")
    names = [i.name for i in layers.digest_interests(vault)]
    assert names == ["宗教信仰", "Java 编程", "汽车生活", "上帝与神学"]


# ---------- F21-13 方向名归到固定的大方向 ----------


def test_F21_13_direction_names_are_normalized(vault: Path) -> None:
    assert normalize_direction("哲学宗教信仰") == "宗教信仰"  # 两个都包含，取长的
    assert normalize_direction(" 体育 ") == "体育"
    assert normalize_direction("宠物") == "其他"
    assert normalize_direction("") == "其他"
    (vault / "profile").mkdir(exist_ok=True)
    (vault / "profile" / "2026-11-30 画像.md").write_text(
        PROFILE.replace("方向 汽车", "方向 汽车与出行").replace("方向 编程", "方向 宠物"),
        encoding="utf-8",
    )
    found = [(i.name, i.direction) for i, _ in layers.profile_topics(vault)]
    assert found == [("Java 编程", "其他"), ("汽车生活", "汽车"), ("作业", "其他")]
