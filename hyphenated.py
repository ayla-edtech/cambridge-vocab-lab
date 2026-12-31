"""连字符复合词识别，同时保留原文位置。"""
from __future__ import annotations

import re
from dataclasses import dataclass

HYPHENS = "-‐‑"  # 普通连字符、Unicode 连字符、不换行连字符
TRANSLATE = str.maketrans({character: "-" for character in HYPHENS})
COMPOUND = re.compile(r"(?<![A-Za-z‐‑-])[A-Za-z]+(?:[-‐‑][A-Za-z]+)+(?![A-Za-z‐‑-])")


def normalize_compound(word: str) -> str:
    return word.translate(TRANSLATE).lower()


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
        Compound(m.group(), normalize_compound(m.group()), tuple(normalize_compound(m.group()).split("-")), m.start(), m.end())
        for m in COMPOUND.finditer(text)
    ]
