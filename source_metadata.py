"""教师为每份合法语料添加考试级别与来源的记录格式。"""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

FIELDS = ("source","level","paper","test","part","skill")
LEVELS = {"KET":"A2","PET":"B1","FCE":"B2","A2":"A2","B1":"B1","B2":"B2","A2 KEY":"A2","B1 PRELIMINARY":"B1","B2 FIRST":"B2"}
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
        for row in reader:
            line=reader.line_num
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


def part_frequency(records, *, reader=None, lemmatize=False, lexicon=None, hyphen_mode="split"):
    """按试卷、Test、Part 和技能独立统计，保留原始文件数。"""
    from collections import defaultdict, Counter
    from vocab_lab import tokenize
    from lemma import normalize
    totals = defaultdict(Counter)
    sources = defaultdict(set)
    for path, record in sorted(records.items(), key=lambda item:str(item[0])):
        group = (record.level,record.paper,record.test,record.part,record.skill)
        text = reader(path) if reader else path.read_text(encoding="utf-8-sig")
        for spelling in tokenize(text,hyphen_mode=hyphen_mode):
            word=(lexicon.normalize(spelling) if lexicon else normalize(spelling)) if lemmatize else spelling
            totals[group][word]+=1
            sources[group,word].add(path)
    rows=[]
    def natural(value):
        # 纯数字 Test / Part 以数值排序，其他名称按文字排序。
        return (0,int(value),value) if value.isdigit() else (1,value,value)
    for group, counts in sorted(totals.items(),key=lambda item:(
            item[0][0],item[0][1],natural(item[0][2]),natural(item[0][3]),item[0][4])):
        for word,count in sorted(counts.items(),key=lambda item:(-item[1],item[0])):
            rows.append({**dict(zip(FIELDS[1:],group)), "word":word,"frequency":count,
                         "source_count":len(sources[group,word])})
    return rows


def source_word_context(query, records, *, reader=None, lexicon=None, level=None, paper=None, test=None, part=None):
    """按原词搜索分级来源，并将实际词形与原句定位到试卷的 Part。"""
    from context_search import search_context,source_labels
    labels=source_labels(records)
    if level:
        level = LEVELS.get(level.upper())
        if not level:
            raise ValueError("考试级别无效。")
    rows=[]
    for path, record in sorted(records.items(),key=lambda item:str(item[0])):
        if any(value is not None and getattr(record,key)!=value
               for key,value in (("level",level),("paper",paper),("test",test),("part",part))):
            continue
        inputs = {"reading":[path]} if record.skill=="reading" else {"listening":[path]} if record.skill=="listening" else {"paths":[path]}
        for row in search_context(query,reader=reader,lexicon=lexicon,**inputs):
            rows.append({**row,"source":labels[path],"level":record.level,"paper":record.paper,
                         "test":record.test,"part":record.part})
    return rows


def source_report(records, *, reader=None, hyphen_mode="split"):
    """每份材料的来源清单和总词数，方便教师核查数据覆盖范围。"""
    from vocab_lab import tokenize
    from context_search import source_labels
    labels=source_labels(records)
    rows=[]
    for path, record in sorted(records.items(),key=lambda item:str(item[0])):
        text=reader(path) if reader else path.read_text(encoding="utf-8-sig")
        rows.append({"source":labels[path],"level":record.level,"paper":record.paper,
                     "test":record.test,"part":record.part,"skill":record.skill,
                     "token_count":len(tokenize(text,hyphen_mode=hyphen_mode))})
    return rows
