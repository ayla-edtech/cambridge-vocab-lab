"""教师定义的掌握要求，不从出现次数自动推断考试要求。"""
from __future__ import annotations

from dataclasses import dataclass
import re

TARGETS={"recognition":"认读","listening":"听辨","spelling":"拼写","production":"主动表达"}
WORD=re.compile(r"[a-z]+(?:['-][a-z]+)*")


def parse_targets(value):
    targets=tuple(sorted({x.lower() for x in re.split(r"[,;，；、\s]+",value.strip()) if x}))
    if not targets or not set(targets)<=TARGETS.keys():
        raise ValueError("掌握要求需选自认读、听辨、拼写和主动表达对应标签。")
    return targets


TARGET_FIELDS=("word","targets","source")
DETAILED_TARGET_FIELDS=TARGET_FIELDS+("form","pos","sense")
STAGE_TARGET_FIELDS=DETAILED_TARGET_FIELDS+("stage",)
STAGES={"foundation":"基础","reinforcement":"强化","exam_prep":"考前复习"}


@dataclass(frozen=True)
class LearningTarget:
    word:str
    targets:tuple[str,...]
    source:str
    form:str=""
    pos:str=""
    sense:str=""
    stage:str=""

    @classmethod
    def from_row(cls,row):
        from hyphenated import normalize_compound
        word=normalize_compound(row["word"].strip())
        source=row["source"].strip()
        if not WORD.fullmatch(word) or not source:
            raise ValueError("掌握目标需要英文原词和教师标注来源。")
        form=normalize_compound(row.get("form","").strip())
        pos=row.get("pos","").strip().lower()
        sense=row.get("sense","").strip()
        from pos_annotations import POS_LABELS
        if (form and not WORD.fullmatch(form)) or (pos and pos not in POS_LABELS):
            raise ValueError("具体词形或词性字段无效。")
        stage=row.get("stage","").strip().lower()
        if stage and stage not in STAGES:
            raise ValueError("学习阶段应为 foundation、reinforcement 或 exam_prep。")
        return cls(word,parse_targets(row["targets"]),source,form,pos,sense,stage)


def load_targets(path):
    import csv
    from pathlib import Path
    rows=[]
    seen=set()
    with Path(path).open(encoding="utf-8-sig",newline="") as f:
        reader=csv.DictReader(f)
        fields=tuple(reader.fieldnames or ())
        if fields not in (TARGET_FIELDS,DETAILED_TARGET_FIELDS,STAGE_TARGET_FIELDS):
            raise ValueError("掌握要求表字段不正确。")
        for line,row in enumerate(reader,2):
            try:
                if None in row or any(row.get(field) is None for field in fields):
                    raise ValueError("字段数量无效。")
                item=LearningTarget.from_row(row)
                if item in seen:
                    raise ValueError("重复的掌握要求记录。")
                seen.add(item)
                rows.append(item)
            except ValueError as error:
                raise ValueError(f"第 {line} 行：{error}") from error
    return rows


def target_for_word(word, records, *, form="",pos="",sense="",stage=""):
    """查询原词的明确教师标签，不依据词频直接推断。"""
    stage=stage.strip().lower()
    if stage and stage not in STAGES:
        raise ValueError("学习阶段无效。")
    return tuple(sorted({target for item in records if item.word==word.lower() and
                         (not item.form or item.form==form.lower()) and
                         (not item.pos or item.pos==pos.lower()) and
                         (not item.sense or item.sense==sense) and
                         (not item.stage or item.stage==stage)
                         for target in item.targets}))


PRACTICE_PROMPTS={
    "recognition":"看到英文词，口头说出该词的含义。",
    "listening":"请教师朗读英文词，学生听辨后说出词义。",
    "spelling":"遮住词形，根据教师读音或已学词义独立拼写。",
    "production":"结合指定词义或词性，用该词造一个完整句子。",
}


def practice_list(raw_rows, grouped_rows, records, *, stage="", target=None):
    """只导出实际语料出现的、教师明确设置的目标；细分义项不自动判断。"""
    if stage and stage not in STAGES:
        raise ValueError("学习阶段无效。")
    if target and target not in TARGETS:
        raise ValueError("掌握目标无效。")
    raw={r["word"]:r for r in raw_rows}
    grouped={r["word"]:r for r in grouped_rows}
    result=[]
    seen=set()
    for item in records:
        if item.stage and item.stage!=stage:
            continue
        observed=(raw.get(item.form) if item.form else grouped.get(item.word))
        if not observed:
            continue
        for kind in item.targets:
            if target and kind!=target:
                continue
            key=(item.word,item.form,item.pos,item.sense,item.stage,item.source,kind)
            if key in seen:
                continue
            seen.add(key)
            result.append({"word":item.word,"form":item.form,"pos":item.pos,"sense":item.sense,
                           "stage":item.stage or "all","target":kind,"target_label":TARGETS[kind],
                           "frequency":observed["frequency"],"source":item.source,
                           "prompt":PRACTICE_PROMPTS[kind],
                           "note":"词性及义项为教师目标，非自动语境判断"})
    return result
