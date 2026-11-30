"""把看起来像个人信息的内容换掉（docs/specs/profile.delta-split.md 第 2 节）。

画像的「人格」部分和「给 AI 的说明」写进文件前过一遍；以后自己的聊天记录导入（ADR 0011 第 5 条）
和决策模拟也用它。只认有把握的格式，宁可漏掉也不乱换：6 位以上的数字串、邮箱、电话号码，
以及调用方给的原词（比如画像「关于我」里的姓名、学号）。
"""

from __future__ import annotations

import re
from collections.abc import Iterable

HIDDEN = "（已省略）"
MIN_TERM_CHARS = 2  # 太短的原词（一个字）不换，免得误伤

_EMAIL = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")
_PHONE = re.compile(r"(?<![\d-])\+?\d{2,4}[ -]\d{3,4}[ -]\d{4}(?![\d-])")
_LONG_NUMBER = re.compile(r"(?<![\d.])\d{6,}")  # 小数点后面的（0.135792）不算
# 指人的「他」「她」，不含「其他」「他们」「他人」
_THIRD_PERSON = re.compile(r"(?<!其)[他她](?![们人])")


def scrub(text: str, terms: Iterable[str] = ()) -> str:
    """换掉邮箱、电话、6 位以上的数字串和 terms 里的原词。"""
    words = sorted(
        {t.strip() for t in terms if len(t.strip()) >= MIN_TERM_CHARS}, key=len, reverse=True
    )
    for word in words:
        text = text.replace(word, HIDDEN)
    text = _EMAIL.sub(HIDDEN, text)
    text = _PHONE.sub(HIDDEN, text)
    return _LONG_NUMBER.sub(HIDDEN, text)


def first_person(text: str) -> str:
    """把指用户本人的「他」「她」换成「我」（给 AI 的准则用第一人称写）。"""
    return _THIRD_PERSON.sub("我", text)
