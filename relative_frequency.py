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
