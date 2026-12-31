"""教师定义的掌握要求，不从出现次数自动推断考试要求。"""
from __future__ import annotations

from dataclasses import dataclass
import re

TARGETS={"recognition":"认读","listening":"听辨","spelling":"拼写","production":"主动表达"}
WORD=re.compile(r"[a-z]+(?:['-][a-z]+)*")


def parse_targets(value):
    targets=tuple(sorted({x.lower() for x in re.split(r"[,;\s]+",value.strip()) if x}))
    if not targets or not set(targets)<=TARGETS.keys():
        raise ValueError("掌握要求需选自认读、听辨、拼写和主动表达对应标签。")
    return targets


TARGET_FIELDS=("word","targets","source")


@dataclass(frozen=True)
class LearningTarget:
    word:str
    targets:tuple[str,...]
    source:str

    @classmethod
    def from_row(cls,row):
        word=row["word"].strip().lower()
        source=row["source"].strip()
        if not WORD.fullmatch(word) or not source:
            raise ValueError("掌握目标需要英文原词和教师标注来源。")
        return cls(word,parse_targets(row["targets"]),source)


def load_targets(path):
    import csv
    from pathlib import Path
    rows=[]
    seen=set()
    with Path(path).open(encoding="utf-8-sig",newline="") as f:
        reader=csv.DictReader(f)
        if tuple(reader.fieldnames or ()) != TARGET_FIELDS:
            raise ValueError("掌握要求表字段不正确。")
        for line,row in enumerate(reader,2):
            try:
                if None in row or any(row.get(field) is None for field in TARGET_FIELDS):
                    raise ValueError("字段数量无效。")
                item=LearningTarget.from_row(row)
                if item in seen:
                    raise ValueError("重复的掌握要求记录。")
                seen.add(item)
                rows.append(item)
            except ValueError as error:
                raise ValueError(f"第 {line} 行：{error}") from error
    return rows


def target_for_word(word, records):
    """查询原词的明确教师标签，不依据词频直接推断。"""
    return tuple(sorted({target for item in records if item.word==word.lower() for target in item.targets}))
