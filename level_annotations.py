"""教师词汇级别与来源标注，不推断官方考试要求。"""
from __future__ import annotations

from dataclasses import dataclass
import re

FIELDS = ("word","level","sense","source")
LEVELS = {"A2","B1","B2"}
WORD = re.compile(r"[a-z]+(?:['-][a-z]+)*")


@dataclass(frozen=True)
class LevelAnnotation:
    word: str
    level: str
    sense: str
    source: str

    @classmethod
    def from_row(cls, row):
        word=row["word"].strip().lower()
        level=row["level"].strip().upper()
        source=row["source"].strip()
        sense=row["sense"].strip()
        if not WORD.fullmatch(word) or level not in LEVELS or not source:
            raise ValueError("需要英文词、A2/B1/B2 级别及可追查的标注来源。")
        return cls(word,level,sense,source)
