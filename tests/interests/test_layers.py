"""F21：兴趣分两层、气泡选择的候选、AI 补说明、min_score 校准。

见 docs/specs/interest-digest.delta-layers.md。
"""

from __future__ import annotations

import hashlib
from pathlib import Path

import pytest
import yaml
from click.testing import CliRunner, Result

from eia.cli import main
from eia.interests import digest as digest_mod
from eia.interests import draft as draft_mod
from eia.interests import layers
from eia.interests.config import (
    InterestsError,
    is_layered,
    load_digest_config,
    load_directions,
    load_interests,
)
from eia.schema.vault import CONFIG_NAME

from .conftest import NOW, FakeModel, item, set_interests, stock_items

LAYERED = [
    {"name": "科技", "topics": [{"name": "Java 编程", "description": "java 代码和编程语言"}]},
    {"name": "宗教信仰", "description": "上帝、信仰和神学", "topics": []},  # 只选方向
    {"name": "汽车生活", "description": "汽车 驾照"},  # V1 的平铺写法
]

PROFILE = """---
schema: 1
id: profile-20261130-abcdef
type: profile
title: 2026-11-30 画像
created: 2026-11-30T01:00:00Z
status: inbox
---

# 第一部分　记忆

## 关于我

- [ ] 你的学号是 20230001[^1]

## 兴趣

### 胶片摄影

> **周末扫街** —— 你在学胶片相机

- [ ] 你在学用胶片相机拍街景[^2]
- [ ] 你自己冲洗过两卷黑白胶卷[^3]

### 摄影作业

- [ ] 你在交一门摄影课的作业[^4]

---

## 想做的清单

- [ ] **摄影小展** · 在想 · 首次 11-01 · 最近 11-01[^5]

## 证据

[^2]: 把握高 · 2 个对话、2 天：「我买了一台胶片相机」—— [[a|b]]
"""


def _cli(*args: str) -> Result:
    return CliRunner().invoke(main, list(args))


def _profile(vault: Path) -> None:
    folder = vault / "profile"
    folder.mkdir(exist_ok=True)
    (folder / "2026-11-30 画像.md").write_text(PROFILE, encoding="utf-8")


# ---------- F21-01 两层能读，旧格式照样能读 ----------


def test_F21_01_two_layers_and_old_flat_format(vault: Path) -> None:
    set_interests(vault, LAYERED)
    assert is_layered(vault)
    assert [(i.direction, i.name, i.topic) for i in load_interests(vault)] == [
        ("科技", "Java 编程", True),
        ("宗教信仰", "宗教信仰", False),
        ("其他", "汽车生活", True),  # 没有 topics 的是 V1 写法，放进「其他」，排最后
    ]
    assert [d.name for d in load_directions(vault)] == ["科技", "宗教信仰", "其他"]

    set_interests(vault, [{"name": "汽车生活"}, "Java 编程"])
    before = (vault / CONFIG_NAME).read_bytes()
    assert [(i.direction, i.name) for i in load_interests(vault)] == [
        ("其他", "汽车生活"),
        ("其他", "Java 编程"),
    ]
    assert not is_layered(vault) and (vault / CONFIG_NAME).read_bytes() == before  # 读的时候不改

    set_interests(vault, [{"name": "科技", "topics": "不是列表"}])
    with pytest.raises(InterestsError, match="topics 应该是一个列表"):
        load_interests(vault)


# ---------- F21-02 今日兴趣按大方向分组 ----------


def test_F21_02_digest_is_grouped_by_direction(vault: Path) -> None:
    set_interests(vault, LAYERED, min_score=0.3)
    items = [item(n, f"java 编程语言新版本 {n}") for n in range(2)]
    items += [item(10 + n, f"关于上帝和信仰的讨论 {n}") for n in range(2)]
    items += [item(20 + n, f"汽车驾照新规 {n}") for n in range(7)]
    stock_items(vault, items)
    result = digest_mod.run_digest(vault, now=NOW)
    assert result.path is not None
    text = (vault / result.path).read_text(encoding="utf-8")
    assert "### 科技\n\n#### Java 编程\n\n- **" in text
    assert "### 宗教信仰\n\n- **" in text  # 只选了方向：不再列话题
    assert "### 其他\n\n#### 汽车生活\n\n" in text
    assert text.index("### 科技") < text.index("### 宗教信仰") < text.index("### 其他")
    assert sum(1 for p in result.picks if p.interest == "汽车生活") == 5  # 每个话题的上限照旧


# ---------- F21-03 候选 ----------


def test_F21_03_candidates_default_unchecked(vault: Path) -> None:
    set_interests(vault, [{"name": "汽车生活", "description": "汽车"}])
    _profile(vault)
    found = layers.candidates(vault)
    assert [d.name for d in found[:21]] == list(layers.DIRECTIONS)
    assert not any(d.checked for d in found) and not any(c.checked for d in found for c in d.topics)
    other = found[-1]
    assert other.name == "其他"
    assert [(c.interest.name, c.source) for c in other.topics] == [
        ("汽车生活", "现在的"),
        ("胶片摄影", "画像"),
        ("摄影作业", "画像"),
    ]
    photo = other.topics[1].interest
    assert photo.description == "你在学用胶片相机拍街景；你自己冲洗过两卷黑白胶卷"

    set_interests(vault, LAYERED)  # 已经是两层的：存着的勾着
    tech = next(d for d in layers.candidates(vault) if d.name == "科技")
    assert tech.checked and tech.topics[0].checked


# ---------- F21-04 AI 补说明：只发画像「兴趣」一章 ----------

SUGGESTED = {
    "topics": [
        {
            "name": "胶片摄影",
            "direction": "影视",
            "description": "胶片相机、冲洗和街拍",
            "search": ["film camera"],
            "news": True,
        },
        {"name": "摄影作业", "direction": "教育", "description": "课程作业", "news": False},
        {"name": "  ", "direction": "影视"},
    ]
}


def test_F21_04_suggest_sends_only_the_interest_chapter(vault: Path, model: FakeModel) -> None:
    set_interests(vault, [{"name": "汽车生活", "description": "汽车"}])
    _profile(vault)
    config_before = (vault / CONFIG_NAME).read_bytes()
    result = _cli("interests", "suggest", "--vault", str(vault))
    assert result.exit_code == 0, result.output
    assert "2 个兴趣" in result.output and "什么都没有发出" in result.output
    assert model.prompts == []

    plan = layers.plan_suggest(vault)
    assert "胶片摄影" in plan.text and "你自己冲洗过两卷黑白胶卷" in plan.text
    for secret in ("20230001", "我买了一台胶片相机", "[^", "摄影小展", "## 证据"):
        assert secret not in plan.text  # 没有关于我、证据原话、别的章

    model.learn_reply = SUGGESTED
    path = layers.run_suggest(vault, plan, now=NOW)
    assert model.prompts == [plan.text]
    text = path.read_text(encoding="utf-8")
    assert "## 影视\n\n- [ ] **胶片摄影**：胶片相机、冲洗和街拍\n  - 搜索：film camera" in text
    assert "- [ ] **汽车生活**：汽车（现在的）" in text
    assert text.index(layers.NOT_NEWS_HEADING) < text.index("**摄影作业**")
    assert (vault / CONFIG_NAME).read_bytes() == config_before  # 不直接生效
    film = next(d for d in layers.candidates(vault) if d.name == "影视").topics[0]
    assert (film.source, film.news, film.checked) == ("建议", True, False)
    quiet = [c for d in layers.candidates(vault) for c in d.topics if c.interest.name == "摄影作业"]
    assert [c.news for c in quiet] == [False]  # 界面上默认不显示


# ---------- F21-05 保存只改 interests 段 ----------


def test_F21_05_save_and_accept_keep_the_rest(vault: Path, model: FakeModel) -> None:
    _profile(vault)
    model.learn_reply = SUGGESTED
    path = layers.run_suggest(vault, layers.plan_suggest(vault), now=NOW)
    text = path.read_text(encoding="utf-8")
    text = text.replace("- [ ] **理财**", "- [x] **理财**").replace(
        "- [ ] **胶片摄影**", "- [x] **胶片摄影**"
    )
    path.write_text(text, encoding="utf-8")
    llm_before = yaml.safe_load((vault / CONFIG_NAME).read_text(encoding="utf-8"))["llm"]

    result = _cli("interests", "accept", "--vault", str(vault), "--from", "suggest")
    assert result.exit_code == 0, result.output
    assert "理财（只选了方向）" in result.output and "影视（胶片摄影）" in result.output
    config = (vault / CONFIG_NAME).read_text(encoding="utf-8")
    assert "# 用户自己的注释" in config
    assert yaml.safe_load(config)["llm"] == llm_before
    assert [(i.direction, i.name, i.search) for i in load_interests(vault)] == [
        ("理财", "理财", ()),
        ("影视", "胶片摄影", ("film camera",)),
    ]

    # 已经是两层时，从对话草稿 accept：原来的话题留在原方向，新的进「其他」
    draft = vault / draft_mod.DRAFT
    draft.parent.mkdir(exist_ok=True)
    draft.write_text(
        "---\ntype: note\n---\n\n"
        "- [x] **胶片摄影**：胶片\n- [x] **新话题**：新的\n- [ ] **不要的**：x\n",
        encoding="utf-8",
    )
    draft_mod.accept(vault)
    assert [(i.direction, i.name) for i in load_interests(vault)] == [
        ("影视", "胶片摄影"),
        ("其他", "新话题"),
    ]
    with pytest.raises(InterestsError, match="一个方向都没选"):
        layers.save(vault, [])


# ---------- F21-06 校准 ----------


def _hashes(root: Path) -> dict[str, str]:
    return {
        p.relative_to(root).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
        for p in sorted(root.rglob("*"))
        if p.is_file() and not p.name.endswith(("-shm", "-wal"))
    }


def test_F21_06_calibrate_is_read_only(vault: Path, model: FakeModel) -> None:
    set_interests(vault, LAYERED, per_interest=3)
    items = [item(n, f"java 编程语言新版本 {n}") for n in range(4)]
    items += [item(10 + n, f"汽车驾照新规 {n}") for n in range(8)]
    items += [item(30 + n, f"足球比赛结果 {n}") for n in range(3)]
    items += [item(40, "很久以前的 java 新闻", hours_ago=24 * 10)]
    stock_items(vault, items)
    before = _hashes(vault)
    result = digest_mod.calibrate(vault, now=NOW)
    assert _hashes(vault) == before and model.prompts == []  # 不写文件、不调用文本模型
    assert result.items == 15  # 10 天前的不算
    assert [b.low for b in result.bands] == [0.40, 0.45, 0.50, 0.55]
    for band in result.bands:
        assert len(band.samples) == min(5, band.count)
        assert all(
            s.score >= band.low and (band.high is None or s.score < band.high) for s in band.samples
        )
        assert [s.score for s in band.samples] == sorted(
            (s.score for s in band.samples), reverse=True
        )
    assert result.bands[-1].count >= 12  # java 和汽车的都对得上
    assert digest_mod.calibrate(vault, now=NOW) == result  # 样例固定，每次一样

    output = _cli("digest", "calibrate", "--vault", str(vault), "--set", "0.47")
    assert output.exit_code == 0, output.output
    config = load_digest_config(vault)
    assert (config.min_score, config.per_interest) == (0.47, 3)  # 只改门槛
