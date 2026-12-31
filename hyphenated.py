"""连字符复合词识别，同时保留原文位置。"""
from __future__ import annotations

import re
from dataclasses import dataclass

COMPOUND = re.compile(r"(?<![A-Za-z-])[A-Za-z]+-[A-Za-z]+(?![A-Za-z-])")


@dataclass(frozen=True)
class Compound:
    original: str
    normalized: str
    parts: tuple[str, ...]
    start: int
    end: int


def find_compounds(text: str) -> list[Compound]:
    """查找由英文单词连接的复合形式，不把破折号或算式当成词。"""
    return [
        Compound(m.group(), m.group().lower(), tuple(m.group().lower().split("-")), m.start(), m.end())
        for m in COMPOUND.finditer(text)
    ]
