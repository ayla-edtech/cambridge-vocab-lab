"""原文句子定位：保留原始内容与字符位置。"""
from __future__ import annotations

from dataclasses import dataclass
import re

BOUNDARY = re.compile(r'[.!?]+(?:["”\'’)]*)?(?=\s|$)|\r?\n')
ABBREVIATIONS = {"mr.", "mrs.", "ms.", "dr.", "prof.", "st.", "e.g.", "i.e.", "etc."}


@dataclass(frozen=True)
class Sentence:
    index: int
    start: int
    end: int
    line: int
    text: str


def split_sentences(text: str) -> list[Sentence]:
    """按常见句末标点与换行切分，位置使用原文零起点字符偏移。"""
    result = []
    previous = 0

    def add(end):
        nonlocal previous
        chunk = text[previous:end]
        start = previous + len(chunk) - len(chunk.lstrip())
        stop = previous + len(chunk.rstrip())
        if start < stop:
            result.append(Sentence(len(result) + 1, start, stop, text.count("\n", 0, start) + 1, text[start:stop]))
        previous = end

    for match in BOUNDARY.finditer(text):
        end = match.end()
        if not match.group().endswith("\n"):
            prefix = text[previous:end].rstrip()
            last = prefix.lower().split()[-1] if prefix else ""
            if last in ABBREVIATIONS or re.fullmatch(r"[A-Z]\.", prefix.split()[-1] if prefix else ""):
                continue
        add(end)
    add(len(text))
    return result
