"""按实际语料总词数计算相对词频。"""
from __future__ import annotations


def document_totals(paths=None, *, reading=None, listening=None, reader=None, hyphen_mode="split"):
    """每份已去重输入文档的词数，使用与主统计相同的分词方式。"""
    from vocab_lab import input_groups, tokenize
    rows = []
    for skill, group in input_groups(paths, reading=reading, listening=listening).items():
        for path in sorted(group):
            text = reader(path) if reader else path.read_text(encoding="utf-8-sig")
            rows.append({"source":path.name,"skill":skill,
                         "token_count":len(tokenize(text,hyphen_mode=hyphen_mode))})
    return rows


def per_thousand(count: int, total: int) -> float | None:
    """每千词出现次数；空语料无有效比例。"""
    if total < 0 or count < 0 or count > total:
        raise ValueError("词频不能为负数或超过总词数。")
    return round(count * 1000 / total, 3) if total else None


def relative_rows(rows, documents):
    """为完整词频表增加总语料词数及每千词频次。"""
    total = sum(row["token_count"] for row in documents)
    return [{**row,"corpus_tokens":total,"per_1000":per_thousand(row["frequency"],total)}
            for row in rows]
