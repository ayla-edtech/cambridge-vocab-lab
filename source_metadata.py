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


def load_source_metadata(csv_path):
    """导入带表头的来源表，按真实路径去重并校验。"""
    import csv
    csv_path=Path(csv_path).resolve()
    result={}
    with csv_path.open(encoding="utf-8-sig",newline="") as file:
        reader=csv.DictReader(file)
        if tuple(reader.fieldnames or ()) != FIELDS:
            raise ValueError("来源表表头不正确："+",".join(FIELDS))
        for line,row in enumerate(reader,2):
            try:
                if None in row or any(row.get(name) is None for name in FIELDS):
                    raise ValueError("来源表列数错误。")
                entry=SourceMetadata.from_row(row,root=csv_path.parent)
                if entry.source in result:
                    raise ValueError("同一文件不能重复配置。")
                if not entry.source.is_file():
                    raise ValueError(f"语料文件不存在：{row['source']}")
                result[entry.source]=entry
            except ValueError as error:
                raise ValueError(f"来源表第 {line} 行：{error}") from error
    return result
