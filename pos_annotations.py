"""词性标注的教师输入格式；词性需要结合语境判断。"""
from __future__ import annotations

from dataclasses import dataclass
import re

POS_FIELDS=("word","pos","sense","source")
POS_LABELS={"noun":"名词","verb":"动词","adjective":"形容词","adverb":"副词",
            "pronoun":"代词","determiner":"限定词","preposition":"介词",
            "conjunction":"连词","interjection":"感叹词","numeral":"数词",
            "auxiliary":"助动词","particle":"小品词"}
WORD = re.compile(r"[a-z]+(?:['-][a-z]+)*")


@dataclass(frozen=True)
class POSAnnotation:
    word: str
    pos: str
    sense: str
    source: str

    @classmethod
    def from_row(cls,row):
        word=row["word"].strip().lower()
        pos=row["pos"].strip().lower()
        sense=row["sense"].strip()
        source=row["source"].strip()
        if not WORD.fullmatch(word) or pos not in POS_LABELS or not source:
            raise ValueError("需要英文词形、合法词性和标注来源。")
        return cls(word,pos,sense,source)


def load_pos_annotations(path):
    """导入教师确认的候选词性，不覆盖词库。"""
    import csv
    from pathlib import Path
    records=[]
    seen=set()
    with Path(path).open(encoding="utf-8-sig",newline="") as f:
        reader=csv.DictReader(f)
        if tuple(reader.fieldnames or ())!=POS_FIELDS:
            raise ValueError("词性表表头错误："+",".join(POS_FIELDS))
        for line,row in enumerate(reader,2):
            try:
                if None in row or any(row.get(key) is None for key in POS_FIELDS):
                    raise ValueError("词性表列数无效。")
                item=POSAnnotation.from_row(row)
                if item in seen:
                    raise ValueError("相同词性、义项和来源的记录重复。")
                seen.add(item)
                records.append(item)
            except ValueError as error:
                raise ValueError(f"词性表第 {line} 行：{error}") from error
    return records


def pos_index(records):
    from collections import defaultdict
    result=defaultdict(list)
    for item in records:
        result[item.word].append(item)
    return {word:tuple(sorted(items,key=lambda x:(x.pos,x.sense,x.source))) for word,items in result.items()}


def annotate_pos(rows, records):
    """只添加词性候选；不把多词性的实际次数分别重复计算。"""
    import json
    from dataclasses import asdict
    index=pos_index(records)
    output=[]
    for row in rows:
        candidates=index.get(row["word"],())
        labels=sorted({item.pos for item in candidates})
        output.append({**row,"pos_candidates":";".join(labels),
                       "pos_details":json.dumps([asdict(item) for item in candidates],ensure_ascii=False),
                       "pos_status":"multiple" if len(labels)>1 else "single_candidate" if labels else "unmarked"})
    return output
