"""地区：按兴趣搜 Google News 搜哪里、开始使用时默认勾哪些本地源（onboarding.md 第 4、6 节）。

没填 `headlines.interest_search.country` 时按 vault 的时区猜；猜不出就不限地区（按美国版搜）。
"""

from __future__ import annotations

from dataclasses import dataclass

from eia.i18n import mark


@dataclass(frozen=True)
class Region:
    code: str  # Google News 的 gl；空 = 不限地区
    name: str
    zones: tuple[str, ...]  # 时区名的开头
    groups: tuple[str, ...] = ()  # catalog.yaml 里这个地区的组，默认勾上
    lang: str = "zh-CN"


REGIONS = (
    Region(
        "CN", mark("中国大陆"), ("Asia/Shanghai", "Asia/Chongqing", "Asia/Urumqi", "Asia/Harbin")
    ),
    Region("HK", mark("香港"), ("Asia/Hong_Kong",), lang="zh-HK"),
    Region("TW", mark("台湾"), ("Asia/Taipei",), lang="zh-TW"),
    Region("MY", mark("马来西亚"), ("Asia/Kuala_Lumpur", "Asia/Kuching"), ("马来西亚",)),
    Region("SG", mark("新加坡"), ("Asia/Singapore",), ("新加坡",)),
    Region(
        "US",
        mark("美国"),
        (
            "America/New_York",
            "America/Chicago",
            "America/Denver",
            "America/Los_Angeles",
            "America/Phoenix",
            "America/Anchorage",
        ),
    ),
    Region("CA", mark("加拿大"), ("America/Toronto", "America/Vancouver", "America/Edmonton")),
    Region("GB", mark("英国"), ("Europe/London",)),
    Region("AU", mark("澳大利亚"), ("Australia/",)),
    Region("", mark("其他 / 只看国际新闻"), ()),
)
REGION_BY_CODE = {r.code: r for r in REGIONS}


def guess_region(zone: str) -> Region:
    for region in REGIONS:
        if any(zone == z or (z.endswith("/") and zone.startswith(z)) for z in region.zones):
            return region
    return REGION_BY_CODE[""]
