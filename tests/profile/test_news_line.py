"""F21-07：画像「兴趣」一章每个兴趣有一行「挑新闻用」。

见 docs/specs/interest-digest.delta-auto.md 第 1 节。
"""

from __future__ import annotations

from pathlib import Path

from eia.interests import layers
from eia.profile.prompts import PROMPT_VERSION

from .test_profile import _run


def test_F21_07_interests_carry_a_news_line(vault: Path) -> None:
    text = _run(vault).path.read_text(encoding="utf-8")
    assert (
        "### 信仰\n\n> **读经**\n\n"
        "> 挑新闻用：方向 宗教信仰 · 关键词 theology · 神学书、讲座和教会的新闻\n\n- [ ] 你读神学"
    ) in text
    assert "### 作业\n\n> 挑新闻用：不太会有新闻，不用来挑\n\n- [ ] 你在交数据结构作业" in text
    assert PROMPT_VERSION == "1"  # 第 2 步没改，观察缓存照用

    found = [
        (i.name, i.direction, i.description, i.search, news)
        for i, news in layers.profile_topics(vault)
    ]
    assert found == [
        ("信仰", "宗教信仰", "神学书、讲座和教会的新闻", ("theology",), True),
        ("作业", "其他", "你在交数据结构作业", (), False),
    ]
