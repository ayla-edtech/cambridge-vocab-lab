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
        from hyphenated import normalize_compound
        word=normalize_compound(row["word"].strip())
        chinese=row["chinese"].strip()
        pos=row["pos"].strip().lower()
        sense=row["sense"].strip()
        source=row["source"].strip()
        if not WORD.fullmatch(word) or not chinese or pos not in POS_LABELS or not source or not sense:
            raise ValueError("双语词条需包含英文词、中文释义、词性、义项标识和来源。")
        return cls(word,chinese,pos,sense,source)


def load_bilingual_entries(path):
    """读取教师有权使用的英中词表并验证字段和重复项。"""
    import csv
    from pathlib import Path
    result=[]
    seen=set()
    with Path(path).open(encoding="utf-8-sig",newline="") as f:
        reader=csv.DictReader(f)
        if tuple(reader.fieldnames or ())!=FIELDS:
            raise ValueError("双语词表表头应为："+",".join(FIELDS))
        for row in reader:
            line=reader.line_num
            try:
                if None in row or any(row.get(key) is None for key in FIELDS):
                    raise ValueError("词表字段数量不正确。")
                item=Entry.from_row(row)
                if item in seen:
                    raise ValueError("重复词条。")
                seen.add(item)
                result.append(item)
            except ValueError as error:
                raise ValueError(f"词表第 {line} 行：{error}") from error
    return result


def choose_sense(word,entries,*,pos="",sense=""):
    """仅按教师明确指定的词性或义项选择；默认保留全部候选。"""
    from hyphenated import normalize_compound
    word=normalize_compound(word.strip())
    pos=pos.strip().lower()
    sense=sense.strip()
    if pos and pos not in POS_LABELS:
        raise ValueError("指定的词性无效。")
    candidates={e for e in entries if e.word==word and (not pos or e.pos==pos) and
                (not sense or e.sense==sense)}
    return tuple(sorted(candidates,key=lambda e:(e.pos,e.sense,e.chinese,e.source)))


def bilingual_rows(rows, entries, selections=None):
    """将真实词频与双语词条结合。缺释义保留空值与明确提示。"""
    selections=selections or {}
    output=[]
    for row in rows:
        word=row["word"]
        selection=selections.get(word,{})
        candidates=choose_sense(word,entries,pos=selection.get("pos",""),sense=selection.get("sense",""))
        if not candidates:
            output.append({**row,"chinese":"","pos":"","sense":"","definition_source":"",
                           "definition_status":"需补充或核对释义"})
        else:
            for entry in candidates:
                output.append({**row,"chinese":entry.chinese,"pos":entry.pos,"sense":entry.sense,
                               "definition_source":entry.source,"definition_status":"候选释义" if len(candidates)>1 else "已收录释义"})
    return output


def self_test(rows, direction):
    """可打印自测：仅显示题目，答案单独返回。缺释义项不出题。"""
    if direction not in {"en-zh","zh-en"}:
        raise ValueError("自测方向应为 en-zh 或 zh-en。")
    questions,answers=[],[]
    grouped={}
    for row in rows:
        if not row.get("chinese"):
            continue
        prompt,answer=(row["word"],row["chinese"]) if direction=="en-zh" else (row["chinese"],row["word"])
        pair=grouped.setdefault((prompt,row["pos"]),([],[]))
        if answer not in pair[0]:
            pair[0].append(answer)
        if row["sense"] not in pair[1]:
            pair[1].append(row["sense"])
    for (prompt,pos),(valid_answers,senses) in grouped.items():
        number=len(questions)+1
        questions.append({"number":number,"prompt":prompt,"pos":pos,"answer":""})
        answers.append({"number":number,"answer":" | ".join(valid_answers),"sense":" | ".join(senses)})
    return questions,answers
