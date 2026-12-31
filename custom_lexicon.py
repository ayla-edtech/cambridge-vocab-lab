"""教师自定义词族表的字段约定。"""
from __future__ import annotations

import re
from dataclasses import dataclass

FIELDS = ("lemma", "forms")
WORD = re.compile(r"[a-z]+(?:'[a-z]+)*")


@dataclass(frozen=True)
class Family:
    lemma: str
    forms: tuple[str, ...]

    @classmethod
    def from_row(cls, row: dict[str, str]) -> Family:
        lemma = row["lemma"].strip().lower()
        forms = tuple(dict.fromkeys(row["forms"].lower().split()))
        if not WORD.fullmatch(lemma) or not forms or any(not WORD.fullmatch(f) for f in forms):
            raise ValueError("原词和变形词形必须是英文单词，变形不能为空。")
        if lemma in forms:
            raise ValueError("变形词形不应重复填写原词。")
        return cls(lemma, forms)
