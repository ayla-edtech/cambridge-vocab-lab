"""高频基础词筛选与针对性教学复习。"""
from __future__ import annotations

import re

WORD = re.compile(r"[a-z]+(?:['-][a-z]+)*")


def parse_hidden_words(spec: str) -> set[str]:
    """教师自定义隐藏词；忽略大小写及重复词。"""
    words = {word.lower().replace("’", "'") for word in re.split(r"[,;\s]+", spec.strip()) if word}
    if any(not WORD.fullmatch(word) for word in words):
        raise ValueError("隐藏词必须是英文词，多个词请用逗号或空格分隔。")
    return words


def filter_frequency(rows, hidden):
    """只筛选展示结果，不删除或改写原始词频记录。"""
    return [row.copy() for row in rows if str(row["word"]).lower() not in hidden]


# 教学建议并非官方考试频次统计；高频基础词不等于低教学价值。
PROTECTED = {
    "a": ("KET（A2）", "不定冠词；与 an 比较下一个词的起始发音"),
    "an": ("KET（A2）", "不定冠词；用于以元音音素开头的词前"),
    "of": ("PET（B1）", "留意 of 前后的固定搭配和名词结构"),
}


def protected_frequency(rows):
    """从完整统计单独摘出重点基础词，普通词频隐藏不影响此表。"""
    return [
        {**row, "teaching_level": PROTECTED[row["word"]][0],
         "teaching_focus": PROTECTED[row["word"]][1]}
        for row in rows if row["word"] in PROTECTED
    ]


# 明确例词可提示发音规律；其他词只按拼写提示人工检查。
VOWEL_SOUND_EXAMPLES = {"hour", "hours", "honest", "honour", "honor", "heir", "mba", "fbi"}
CONSONANT_SOUND_EXAMPLES = {"university", "uniform", "useful", "usual", "unique", "unit",
                            "european", "one", "once", "unicorn", "user"}


def article_hint(following: str) -> tuple[str, str]:
    word = following.lower()
    if word in VOWEL_SOUND_EXAMPLES:
        return "an", "例词以元音音素开头"
    if word in CONSONANT_SOUND_EXAMPLES:
        return "a", "例词以辅音音素开头"
    if following.isupper():
        return "", "缩写读音需人工复核"
    return ("an" if word[:1] in "aeiou" else "a"), "仅拼写提示；请核对实际发音"


def article_review(paths=None, *, reading=None, listening=None, reader=None):
    """从实际语料摘出 a/an 与紧随其后的词及例句。"""
    from vocab_lab import WORD as TOKEN, input_groups
    from context_search import split_sentences
    rows = []
    for skill, group in input_groups(paths, reading=reading, listening=listening).items():
        for path in sorted(group):
            content = reader(path) if reader else path.read_text(encoding="utf-8-sig")
            for sentence in split_sentences(content):
                tokens = list(TOKEN.finditer(sentence.text))
                for current, following in zip(tokens, tokens[1:]):
                    article = current.group().lower()
                    if article not in {"a","an"}:
                        continue
                    if sentence.text[current.end():following.start()].strip():
                        continue
                    expected, note = article_hint(following.group())
                    rows.append({"teaching_level":"KET（A2）","focus":"a/an 冠词辨析",
                                 "article":article,"following_word":following.group(),
                                 "phrase":sentence.text[current.start():following.end()],
                                 "suggested_article":expected,"note":note,"skill":skill,
                                 "source":path.name,"line":sentence.line,"sentence":sentence.text,
                                 "start":sentence.start+current.start()})
    return rows
