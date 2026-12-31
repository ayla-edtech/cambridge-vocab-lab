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
        from hyphenated import normalize_compound
        word=normalize_compound(row["word"].strip())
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
        for row in reader:
            line=reader.line_num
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
    result=defaultdict(set)
    for item in records:
        result[item.word].add(item)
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


def context_pos_review(query, records, paths=None, *, reading=None,listening=None, reader=None,lexicon=None):
    """按实际原句列出候选词性，留出教师确认栏。"""
    from context_search import search_context
    index=pos_index(records)
    rows=search_context(query,paths,reading=reading,listening=listening,reader=reader,lexicon=lexicon)
    for row in rows:
        candidates=index.get(row["word_form"],())
        if not candidates and row["match_status"] != "ambiguous":
            candidates=index.get(row["lemma"],())
        row["pos_candidates"]=";".join(sorted({item.pos for item in candidates}))
        row["confirmed_pos"]=""
        row["confirmed_sense"]=""
    return rows


def apply_context_confirmations(rows, confirmations):
    """按原始语境及位置核对教师确认，不将单个词义强制套用到其他句子。"""
    keys=("source","skill","start","word_form","sentence")
    def key(row):
        return tuple(str(row[k]) for k in keys)
    index={}
    for row in rows:
        k=key(row)
        if k in index:
            raise ValueError("语境定位重复，无法安全匹配教师确认。")
        index[k]=dict(row)
    seen=set()
    for item in confirmations:
        k=key(item)
        if k not in index or k in seen:
            raise ValueError("教师确认记录重复或与实际语境不匹配。")
        seen.add(k)
        pos=item.get("confirmed_pos","").strip().lower()
        if pos and pos not in POS_LABELS:
            raise ValueError("教师确认词性无效。")
        index[k]["confirmed_pos"]=pos
        index[k]["confirmed_sense"]=item.get("confirmed_sense","").strip()
    return list(index.values())


def pos_category_summary(rows,records):
    """单候选词性分类；多候选与未标注分别汇总，不重复累计。"""
    from collections import Counter
    types,tokens=Counter(),Counter()
    for row in annotate_pos(rows,records):
        category=(row["pos_candidates"] if row["pos_status"]=="single_candidate"
                  else row["pos_status"])
        types[category]+=1
        tokens[category]+=row["frequency"]
    return [{"category":category,"label":POS_LABELS.get(category,{"multiple":"多候选","unmarked":"未标注"}.get(category,category)),
             "unique_words":types[category],"token_count":tokens[category]}
            for category in sorted(types)]


def load_context_confirmations(path):
    import csv
    from pathlib import Path
    with Path(path).open(encoding="utf-8-sig",newline="") as f:
        reader=csv.DictReader(f)
        needed={"source","skill","start","word_form","sentence","confirmed_pos","confirmed_sense"}
        if not needed.issubset(reader.fieldnames or ()):
            raise ValueError("教师确认表缺少必要字段。")
        rows=[]
        for row in reader:
            if None in row or any(row.get(field) is None for field in needed):
                raise ValueError(f"教师确认表第 {reader.line_num} 行列数错误。")
            rows.append(row)
        return rows
