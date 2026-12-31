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
        from hyphenated import normalize_compound
        word=normalize_compound(row["word"].strip())
        level=row["level"].strip().upper()
        source=row["source"].strip()
        sense=row["sense"].strip()
        if not WORD.fullmatch(word) or level not in LEVELS or not source:
            raise ValueError("需要英文词、A2/B1/B2 级别及可追查的标注来源。")
        return cls(word,level,sense,source)


def load_level_annotations(path):
    """导入教师有权使用的词表，拒绝重复及无来源记录。"""
    import csv
    from pathlib import Path
    records=[]
    seen=set()
    with Path(path).open(encoding="utf-8-sig",newline="") as f:
        reader=csv.DictReader(f)
        if tuple(reader.fieldnames or ())!=FIELDS:
            raise ValueError("级别词表表头应为："+",".join(FIELDS))
        for row in reader:
            line=reader.line_num
            try:
                if None in row or any(row.get(key) is None for key in FIELDS):
                    raise ValueError("字段数量不正确。")
                annotation=LevelAnnotation.from_row(row)
                if annotation in seen:
                    raise ValueError("相同级别、义项和来源的记录重复。")
                seen.add(annotation)
                records.append(annotation)
            except ValueError as error:
                raise ValueError(f"级别词表第 {line} 行：{error}") from error
    return records


def annotation_index(records):
    """保留一个词的多个级别、义项和来源。"""
    from collections import defaultdict
    result=defaultdict(set)
    for record in records:
        result[record.word].add(record)
    return {word:tuple(sorted(items,key=lambda x:(x.level,x.sense,x.source))) for word,items in result.items()}


def annotate_frequency(rows, records):
    """不拆重复词频行，将多项标注保留于独立字段。"""
    import json
    from dataclasses import asdict
    indexed=annotation_index(records)
    result=[]
    for row in rows:
        annotations=indexed.get(row["word"],())
        result.append({**row,"levels":";".join(sorted({a.level for a in annotations})),
                       "level_annotations":json.dumps([asdict(a) for a in annotations],ensure_ascii=False),
                       "level_status":"teacher_annotated" if annotations else "unmarked"})
    return result


def filter_levels(rows, selected):
    """按指定级别或未标注筛选；多级别词只保留一行。"""
    requested={key.strip().upper() for key in selected}
    if not requested <= LEVELS | {"UNMARKED"}:
        raise ValueError("级别筛选仅支持 A2、B1、B2 或 UNMARKED。")
    return [dict(row) for row in rows if
            requested.intersection(row["levels"].split(";")) or
            ("UNMARKED" in requested and not row["levels"])]


def level_coverage(rows, records):
    """比较各级别覆盖的实际词形和次数；多个级别之间允许重叠。"""
    annotated=annotate_frequency(rows,records)
    if len({row["word"] for row in annotated}) != len(annotated):
        raise ValueError("级别覆盖报告要求每个词只有一条词频记录。")
    unique_total=len(annotated)
    token_total=sum(row["frequency"] for row in annotated)
    output=[]
    for level in ("A2","B1","B2","UNMARKED"):
        matched=filter_levels(annotated,[level])
        count=sum(row["frequency"] for row in matched)
        output.append({"level":level,"unique_words":len(matched),"token_count":count,
                       "corpus_unique_words":unique_total,"corpus_tokens":token_total,
                       "unique_coverage_percent":round(len(matched)*100/unique_total,2) if unique_total else None,
                       "token_coverage_percent":round(count*100/token_total,2) if token_total else None,
                       "note":"级别可能重叠，不应相加；标注为教师参考"})
    return output
