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


# 明确的主语与助动词组合，以及常见提议形式。
SUBJECT_AUXILIARY = {
    "i'm": ("i am",),
    "you're": ("you are",),
    "we're": ("we are",),
    "they're": ("they are",),
    "who're": ("who are",),
    "what're": ("what are",),
    "i've": ("i have",),
    "you've": ("you have",),
    "we've": ("we have",),
    "they've": ("they have",),
    "i'll": ("i will",),
    "you'll": ("you will",),
    "he'll": ("he will",),
    "she'll": ("she will",),
    "it'll": ("it will",),
    "we'll": ("we will",),
    "they'll": ("they will",),
    "that'll": ("that will",),
    "let's": ("let us",),
}


def expansion_candidates(word: str) -> tuple[str, ...]:
    word = word.lower().replace("’", "'")
    return NEGATIVE.get(word, SUBJECT_AUXILIARY.get(word, ()))
