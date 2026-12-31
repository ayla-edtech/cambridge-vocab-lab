"""常见英语缩略形式的教学参考，不自动修改原文。"""
from __future__ import annotations

NEGATIVE = {
    "aren't": ("are not",),
    "isn't": ("is not",),
    "wasn't": ("was not",),
    "weren't": ("were not",),
    "haven't": ("have not",),
    "hasn't": ("has not",),
    "hadn't": ("had not",),
    "don't": ("do not",),
    "doesn't": ("does not",),
    "didn't": ("did not",),
    "can't": ("cannot",),
    "couldn't": ("could not",),
    "won't": ("will not",),
    "wouldn't": ("would not",),
    "shouldn't": ("should not",),
    "mustn't": ("must not",),
    "needn't": ("need not",),
    "shan't": ("shall not",),
    "mightn't": ("might not",),
}


def expansion_candidates(word: str) -> tuple[str, ...]:
    return NEGATIVE.get(word.lower().replace("’", "'"), ())
