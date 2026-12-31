"""可选的考试文本清理规则；用空格代替排除内容以保留原文偏移。"""
from __future__ import annotations

from dataclasses import dataclass
import re

QUESTION_NUMBER = re.compile(r"\s*(?:\d{1,3}[.)]?|\(\d{1,3}\))\s*")


@dataclass(frozen=True)
class ExcludedLine:
    line: int
    reason: str
    original: str


def filter_text(text: str) -> tuple[str, list[ExcludedLine]]:
    """仅屏蔽独占一行的题号，保留正文中数字相关单词。"""
    result = []
    excluded = []
    for number, line in enumerate(text.splitlines(keepends=True), 1):
        original = line.rstrip("\r\n")
        if QUESTION_NUMBER.fullmatch(original):
            excluded.append(ExcludedLine(number, "题号", original))
            result.append(" " * len(original) + line[len(original):])
        else:
            result.append(line)
    return "".join(result), excluded
