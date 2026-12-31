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


def load_families(path) -> list[Family]:
    """读取带表头的 UTF-8 词族表，并指出错误行号。"""
    import csv
    from pathlib import Path

    with Path(path).open(encoding="utf-8-sig", newline="") as source:
        reader = csv.DictReader(source)
        if tuple(reader.fieldnames or ()) != FIELDS:
            raise ValueError("词族表必须包含 lemma,forms 两列表头。")
        result = []
        seen = set()
        for line, row in enumerate(reader, 2):
            try:
                if None in row or any(row.get(field) is None for field in FIELDS):
                    raise ValueError("列数不正确。")
                family = Family.from_row(row)
                if family.lemma in seen:
                    raise ValueError(f"原词重复：{family.lemma}")
                seen.add(family.lemma)
                result.append(family)
            except ValueError as error:
                raise ValueError(f"第 {line} 行：{error}") from error
        return result
