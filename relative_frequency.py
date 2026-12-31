"""按实际语料总词数计算相对词频。"""
from __future__ import annotations


def document_totals(paths=None, *, reading=None, listening=None, reader=None, hyphen_mode="split"):
    """每份已去重输入文档的词数，使用与主统计相同的分词方式。"""
    from vocab_lab import input_groups, tokenize
    rows = []
    from context_search import source_labels
    groups=input_groups(paths, reading=reading, listening=listening)
    labels=source_labels(set().union(*groups.values()))
    for skill, group in groups.items():
        for path in sorted(group):
            text = reader(path) if reader else path.read_text(encoding="utf-8-sig")
            rows.append({"source":labels[path],"skill":skill,
                         "token_count":len(tokenize(text,hyphen_mode=hyphen_mode))})
    return rows


def per_thousand(count: int, total: int) -> float | None:
    """每千词出现次数；空语料无有效比例。"""
    if type(count) is not int or type(total) is not int:
        raise ValueError("词频和总词数必须是整数。")
    if total < 0 or count < 0 or count > total:
        raise ValueError("词频不能为负数或超过总词数。")
    return round(count * 1000 / total, 3) if total else None


def sample_status(tokens: int, *, short_threshold: int = 100) -> str:
    """不足一百词的语料标为短文提示；不是统计显著性检验。"""
    if type(tokens) is not int or type(short_threshold) is not int or tokens < 0 or short_threshold < 1:
        raise ValueError("词数或短文阈值无效。")
    return "empty" if tokens == 0 else "short" if tokens < short_threshold else "available"


def relative_rows(rows, documents):
    """为完整词频表增加总语料词数及每千词频次。"""
    total = sum(row["token_count"] for row in documents)
    reading = sum(row["token_count"] for row in documents if row.get("skill") == "reading")
    listening = sum(row["token_count"] for row in documents if row.get("skill") == "listening")
    result = []
    for row in rows:
        if row.get("reading_frequency",0)+row.get("listening_frequency",0)>row["frequency"]:
            raise ValueError("阅读与听力词频之和不能超过总频次。")
        enriched = {**row,"corpus_tokens":total,"per_1000":per_thousand(row["frequency"],total),
                    "corpus_status":sample_status(total),
                    "reading_tokens":reading,"listening_tokens":listening,
                    "reading_status":sample_status(reading),"listening_status":sample_status(listening),
                    "reading_per_1000":per_thousand(row.get("reading_frequency",0),reading),
                    "listening_per_1000":per_thousand(row.get("listening_frequency",0),listening)}
        result.append(enriched)
    return result


def corpus_comparison(paths=None, *, reading=None, listening=None, reader=None,
                      hyphen_mode="split", lemmatize=False, lexicon=None):
    """用相同清理与分词规则比较阅读、听力和整体词频。"""
    from vocab_lab import analyze
    docs = document_totals(paths, reading=reading, listening=listening,
                           reader=reader, hyphen_mode=hyphen_mode)
    rows = analyze(paths, reading=reading, listening=listening, reader=reader,
                   hyphen_mode=hyphen_mode, lemmatize=lemmatize, lexicon=lexicon)
    result = relative_rows(rows, docs)
    for row in result:
        r,l = row["reading_tokens"], row["listening_tokens"]
        row["reading_minus_listening"] = round(
            1000*(row["reading_frequency"]/r-row["listening_frequency"]/l),3
        ) if r and l else None
    return result
