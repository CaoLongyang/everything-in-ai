"""所有测试共用：每个测试结束后把界面语言复原（命令行在同一个进程里跑，会按 vault 定语言）。"""

from __future__ import annotations

from collections.abc import Iterator

import pytest

from eia import i18n


@pytest.fixture(autouse=True)
def _reset_language(monkeypatch: pytest.MonkeyPatch) -> Iterator[None]:
    monkeypatch.delenv("EIA_LANG", raising=False)
    i18n.use(None)
    yield
    i18n.use(None)
