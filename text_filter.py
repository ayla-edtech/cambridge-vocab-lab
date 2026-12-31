"""可选的考试文本清理规则；用空格代替排除内容以保留原文偏移。"""
from __future__ import annotations

from dataclasses import dataclass
import re

QUESTION_NUMBER = re.compile(r"\s*(?:\d{1,3}[.)．）、]?|[（(]\d{1,3}[）)])\s*")
PAGE_NUMBER = re.compile(r"\s*page\s+\d+(?:\s+of\s+\d+)?\s*", re.I)
HEADING = re.compile(r"\s*(?:(?:reading|listening|writing|speaking)\s+part\s+\d+|test\s+\d+|turn\s+over|end\s+of\s+(?:test|paper))[:：]?\s*", re.I)


# 仅识别常见、独立的完整考试说明句，默认不排除。
INSTRUCTION = re.compile(
    r"\s*(?:choose the correct answer(?: for each question)?|for each question, choose the correct answer|"
    r"read the (?:text|questions|instructions)(?: carefully)?|"
    r"listen and choose the correct answer|"
    r"write (?:your answers|one word) (?:on the answer sheet|in each gap)|"
    r"you will hear (?:the recording|each recording) twice)[.!]?\s*", re.I)


@dataclass(frozen=True)
class ExcludedLine:
    line: int
    reason: str
    original: str


def parse_line_ranges(spec: str) -> tuple[tuple[int, int], ...]:
    """将 2,5-7 转成一基行号范围；拒绝不合理的行号。"""
    if not spec.strip():
        return ()
    ranges = []
    for part in spec.split(","):
        match = re.fullmatch(r"\s*(\d+)(?:\s*-\s*(\d+))?\s*", part)
        if not match:
            raise ValueError(f"无效的排除行号：{part}")
        start = int(match.group(1))
        end = int(match.group(2) or start)
        if start < 1 or end < start:
            raise ValueError(f"无效的排除行号：{part}")
        ranges.append((start,end))
    merged=[]
    for start,end in sorted(ranges):
        if merged and start <= merged[-1][1]+1:
            merged[-1]=(merged[-1][0],max(end,merged[-1][1]))
        else:
            merged.append((start,end))
    return tuple(merged)


def filter_text(text: str, *, remove_layout: bool = False, include_instructions: bool = True, exclude_ranges: tuple[tuple[int,int], ...] = ()) -> tuple[str, list[ExcludedLine]]:
    """仅屏蔽独占一行的题号，保留正文中数字相关单词。"""
    if any(start < 1 or end < start for start, end in exclude_ranges):
        raise ValueError("排除行号范围无效。")
    result = []
    excluded = []
    for number, line in enumerate(text.splitlines(keepends=True), 1):
        original = line.rstrip("\r\n")
        reason = "题号" if QUESTION_NUMBER.fullmatch(original) else None
        if remove_layout and not reason:
            if PAGE_NUMBER.fullmatch(original):
                reason = "页码"
            elif HEADING.fullmatch(original):
                reason = "题头或页脚"
        if not reason and not include_instructions and INSTRUCTION.fullmatch(original):
            reason = "考试说明"
        if any(start <= number <= end for start,end in exclude_ranges):
            reason = "手动排除"
        if reason:
            excluded.append(ExcludedLine(number, reason, original))
            result.append(" " * len(original) + line[len(original):])
        else:
            result.append(line)
    return "".join(result), excluded


class FilteredCorpus:
    """按原路径缓存清理后的文本与排除日志，不修改源文件。"""

    def __init__(self, *, remove_layout=False, include_instructions=True, exclude_ranges=()):
        self.options = dict(remove_layout=remove_layout, include_instructions=include_instructions,
                            exclude_ranges=exclude_ranges)
        self.cache = {}
        self.audit = []

    def read(self, path):
        path = path.resolve()
        if path not in self.cache:
            from context_search import read_original
            cleaned, rows = filter_text(read_original(path), **self.options)
            self.cache[path] = cleaned
            self.audit.extend({"source": path.name, "line": row.line, "reason": row.reason,
                               "original": row.original} for row in rows)
        return self.cache[path]
