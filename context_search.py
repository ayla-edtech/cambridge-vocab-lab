"""原文句子定位：保留原始内容与字符位置。"""
from __future__ import annotations

from dataclasses import dataclass
import re

BOUNDARY = re.compile(r'[.!?。！？]+(?:["”\'’)]*)?(?=\s|$)|\r\n|\r|\n')
ABBREVIATIONS = {"mr.", "mrs.", "ms.", "dr.", "prof.", "st.", "e.g.", "i.e.", "etc."}


@dataclass(frozen=True)
class Sentence:
    index: int
    start: int
    end: int
    line: int
    text: str


def split_sentences(text: str) -> list[Sentence]:
    """按常见句末标点与换行切分，位置使用原文零起点字符偏移。"""
    result = []
    previous = 0

    def add(end):
        nonlocal previous
        chunk = text[previous:end]
        start = previous + len(chunk) - len(chunk.lstrip())
        stop = previous + len(chunk.rstrip())
        if start < stop:
            result.append(Sentence(len(result) + 1, start, stop, len(re.findall(r"\r\n|\r|\n",text[:start])) + 1, text[start:stop]))
        previous = end

    for match in BOUNDARY.finditer(text):
        end = match.end()
        if not match.group().endswith(("\r","\n")):
            prefix = text[previous:end].rstrip()
            last = prefix.lower().split()[-1] if prefix else ""
            if last in ABBREVIATIONS or re.fullmatch(r"[A-Z]\.", prefix.split()[-1] if prefix else ""):
                continue
        add(end)
    add(len(text))
    return result


def read_original(path):
    """按 UTF-8 读取，不改变原文换行符。"""
    with path.open(encoding="utf-8-sig", newline="") as source:
        return source.read()


def source_labels(paths):
    """同名文件使用独立编号，不泄露绝对路径。"""
    from collections import Counter
    members = sorted(set(paths))
    names = Counter(path.name for path in members)
    labels = {}
    indexes = Counter()
    occupied = {path.name for path in members}
    for path in members:
        indexes[path.name] += 1
        label = path.name
        if names[path.name] > 1:
            label = f"{path.name} [{indexes[path.name]}]"
            while label in occupied:
                label += "*"
            occupied.add(label)
        labels[path] = label
    return labels


def search_context(query, paths=None, *, reading=None, listening=None, lexicon=None,
                   skills=None, include_ambiguous=True, reader=None, hyphen_mode="split"):
    """查询原词在原文中每个实际出现的位置及对应句子。"""
    from vocab_lab import WORD, input_groups
    from lemma import normalize, known_forms, coverage_status

    from hyphenated import find_compounds,normalize_compound
    if hyphen_mode not in {"split","merge"}:
        raise ValueError("连字符统计方式无效。")
    query = query.strip().lower().replace("’", "'")
    if not WORD.fullmatch(query):
        matches=find_compounds(query) if hyphen_mode=="merge" else []
        if len(matches)!=1 or matches[0].original!=query:
            raise ValueError("请输入一个英文原词。")
        query=matches[0].normalized
    norm = lexicon.normalize if lexicon else normalize
    forms_for = lexicon.known_forms if lexicon else known_forms
    base = norm(query)
    candidates = forms_for(base)
    coverage = lexicon.coverage_status if lexicon else coverage_status
    rows = []
    allowed = set(skills) if skills is not None else {"reading", "listening", "unclassified"}
    if not allowed <= {"reading", "listening", "unclassified"}:
        raise ValueError("语境筛选类别无效。")
    groups = input_groups(paths, reading=reading, listening=listening)
    labels = source_labels(set().union(*groups.values()))
    for skill, paths in groups.items():
        if skill not in allowed:
            continue
        for path in sorted(paths):
            content = reader(path) if reader else read_original(path)
            for sentence in split_sentences(content):
                compounds=find_compounds(sentence.text) if hyphen_mode=="merge" else []
                spans=[(item.normalized,item.start,item.end) for item in compounds]
                spans.extend((normalize_compound(match.group()),match.start(),match.end())
                             for match in WORD.finditer(sentence.text)
                             if not any(item.start<=match.start()<item.end for item in compounds))
                for form,start,end in sorted(spans,key=lambda item:item[1]):
                    if form in candidates:
                        status = "ambiguous" if coverage(form) == "ambiguous" else "base" if form == base else "known" if norm(form) == base else "ambiguous"
                        if status == "ambiguous" and not include_ambiguous:
                            continue
                        rows.append({
                            "lemma": base,
                            "word_form": form,
                            "match_status": status,
                            "skill": skill,
                            "source": labels[path],
                            "sentence_index": sentence.index,
                            "line": sentence.line,
                            "sentence": sentence.text,
                            "start": sentence.start + start,
                            "end": sentence.start + end,
                            "sentence_start": sentence.start,
                        })
    for row in rows:
        row["highlighted_sentence"] = highlight_context(row)
    return rows


def highlight_context(row: dict, opening: str = "【", closing: str = "】") -> str:
    """在当前命中词形两侧加标记，不修改原文。"""
    sentence = row["sentence"]
    start = row["start"] - row["sentence_start"]
    end = row["end"] - row["sentence_start"]
    if not 0 <= start < end <= len(sentence):
        raise ValueError("词形的原文位置无效。")
    from hyphenated import normalize_compound
    if "word_form" in row and normalize_compound(sentence[start:end]) != row["word_form"]:
        raise ValueError("高亮位置与词形不匹配。")
    return sentence[:start] + opening + sentence[start:end] + closing + sentence[end:]
