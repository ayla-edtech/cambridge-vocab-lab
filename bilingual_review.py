"""教师自有的英中词义复习表；不含任何官方词表或词典全文。"""
from __future__ import annotations

from dataclasses import dataclass
import re
from pos_annotations import POS_LABELS

FIELDS=("word","chinese","pos","sense","source")
WORD=re.compile(r"[a-z]+(?:['-][a-z]+)*")


@dataclass(frozen=True)
class Entry:
    word: str
    chinese: str
    pos: str
    sense: str
    source: str

    @classmethod
    def from_row(cls,row):
        word=row["word"].strip().lower()
        chinese=row["chinese"].strip()
        pos=row["pos"].strip().lower()
        sense=row["sense"].strip()
        source=row["source"].strip()
        if not WORD.fullmatch(word) or not chinese or pos not in POS_LABELS or not source or not sense:
            raise ValueError("双语词条需包含英文词、中文释义、词性、义项标识和来源。")
        return cls(word,chinese,pos,sense,source)
