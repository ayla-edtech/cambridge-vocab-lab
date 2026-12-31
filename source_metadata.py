"""教师为每份合法语料添加考试级别与来源的记录格式。"""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

FIELDS = ("source","level","paper","test","part","skill")
LEVELS = {"KET":"A2","PET":"B1","FCE":"B2","A2":"A2","B1":"B1","B2":"B2"}
SKILLS = {"reading","listening","unclassified"}


@dataclass(frozen=True)
class SourceMetadata:
    source: Path
    level: str
    paper: str
    test: str
    part: str
    skill: str

    @classmethod
    def from_row(cls, row: dict[str,str], *, root: Path):
        if any(not str(row.get(field,"")).strip() for field in FIELDS):
            raise ValueError("来源表所有列均需填写。")
        level = LEVELS.get(row["level"].strip().upper())
        skill = row["skill"].strip().lower()
        if not level or skill not in SKILLS:
            raise ValueError("考试级别或技能标记无效。")
        return cls((root / row["source"].strip()).resolve(),level,
                   row["paper"].strip(),row["test"].strip(),row["part"].strip(),skill)
