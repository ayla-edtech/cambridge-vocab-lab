"""连字符复合词识别，同时保留原文位置。"""
from __future__ import annotations

import re
from dataclasses import dataclass

HYPHENS = "-‐‑－"  # 普通连字符、Unicode 连字符、不换行连字符
TRANSLATE = str.maketrans({character: "-" for character in HYPHENS})
COMPOUND = re.compile(r"(?<![\w‐‑－-])[A-Za-z]+(?:['’][A-Za-z]+)*(?:[-‐‑－][A-Za-z]+(?:['’][A-Za-z]+)*)+(?![\w‐‑－-])")


def normalize_compound(word: str) -> str:
    return word.translate(TRANSLATE).lower().replace("’", "'")


@dataclass(frozen=True)
class Compound:
    original: str
    normalized: str
    parts: tuple[str, ...]
    start: int
    end: int


def find_compounds(text: str) -> list[Compound]:
    """查找由英文单词连接的复合形式，不把破折号或算式当成词。"""
    return [
        Compound(m.group(), normalize_compound(m.group()), tuple(normalize_compound(m.group()).split("-")), m.start(), m.end())
        for m in COMPOUND.finditer(text)
    ]


def compound_occurrences(paths=None, *, reading=None, listening=None, reader=None):
    """导出完整复合词、组成部分与实际语境。"""
    from vocab_lab import input_groups
    from context_search import split_sentences
    rows = []
    for skill, group in input_groups(paths, reading=reading, listening=listening).items():
        for path in sorted(group):
            for sentence in split_sentences(reader(path) if reader else path.read_text(encoding="utf-8-sig")):
                for match in find_compounds(sentence.text):
                    rows.append({"word": match.normalized, "original": match.original,
                                 "parts": " | ".join(match.parts), "skill": skill, "source": path.name,
                                 "line": sentence.line, "sentence": sentence.text,
                                 "start": sentence.start + match.start, "end": sentence.start + match.end})
    return rows


def compound_frequency(paths=None, *, reading=None, listening=None, reader=None):
    from collections import Counter
    rows = compound_occurrences(paths, reading=reading, listening=listening, reader=reader)
    totals = Counter(row["word"] for row in rows)
    skills = Counter((row["word"], row["skill"]) for row in rows)
    return [{"word": word, "frequency": count,
             "reading_frequency": skills[word, "reading"],
             "listening_frequency": skills[word, "listening"],
             "parts": " | ".join(word.split("-"))}
            for word, count in sorted(totals.items(), key=lambda pair: (-pair[1], pair[0]))]
