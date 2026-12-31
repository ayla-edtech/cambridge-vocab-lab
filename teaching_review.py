"""高频基础词筛选与针对性教学复习。"""
from __future__ import annotations

import re

WORD = re.compile(r"[a-z]+(?:['-][a-z]+)*")


def parse_hidden_words(spec: str) -> set[str]:
    """教师自定义隐藏词；忽略大小写及重复词。"""
    words = {word.lower().replace("’", "'") for word in re.split(r"[,;，；、\s]+", spec.strip()) if word}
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
    if following.isupper() and following in {"MRI","MP","MA"}:
        return "an", "常见逐字母读法；请核对语境"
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


OF_PATTERNS = {
    "proud of","afraid of","fond of","tired of","full of","aware of","sure of","scared of",
    "think of","dream of","hear of","take care of","get rid of","make use of",
    "thought of","dreamed of","dreamt of","heard of","consist of","consists of","consisted of",
    "made of","made up of","capable of",
    "instead of","because of","in front of","in spite of","out of","on top of",
    "a copy of","a pair of","a piece of","a cup of","a bottle of","a lot of","lots of",
    "plenty of","a number of","a kind of","part of","one of","of course","of all",
}


def of_review(paths=None, *, reading=None, listening=None, reader=None):
    """摘出实际出现的 of 搭配与待人工复核的相邻词。"""
    from vocab_lab import WORD as TOKEN, input_groups
    from context_search import split_sentences
    rows = []
    for skill, group in input_groups(paths, reading=reading, listening=listening).items():
        for path in sorted(group):
            content = reader(path) if reader else path.read_text(encoding="utf-8-sig")
            for sentence in split_sentences(content):
                tokens = list(TOKEN.finditer(sentence.text))
                words = [token.group().lower().replace("’","'") for token in tokens]
                for i, word in enumerate(words):
                    if word != "of":
                        continue
                    def contiguous(start,end):
                        return all(not sentence.text[tokens[j].end():tokens[j+1].start()].strip()
                                   for j in range(start,end-1))
                    candidates = []
                    for start in range(max(0,i-3), i+1):
                        for end in range(i+1,min(len(tokens),i+2)+1):
                            pattern = " ".join(words[start:end])
                            if pattern in OF_PATTERNS and contiguous(start,end):
                                candidates.append((end-start,start,end,pattern))
                    if candidates:
                        _, start, end, pattern = max(candidates)
                        status = "已收录常见搭配"
                    else:
                        start = i-1 if i and contiguous(i-1,i+1) else i
                        end = i+2 if i+1 < len(tokens) and contiguous(i,i+2) else i+1
                        pattern = " ".join(words[start:end])
                        status = "相邻词；需教师复核"
                    phrase = sentence.text[tokens[start].start():tokens[end-1].end()]
                    rows.append({"teaching_level":"PET（B1）","focus":"of 搭配",
                                 "pattern":pattern,"phrase":phrase,"status":status,
                                 "previous_word":tokens[i-1].group() if i and contiguous(i-1,i+1) else "",
                                 "following_word":tokens[i+1].group() if i+1<len(tokens) and contiguous(i,i+2) else "",
                                 "skill":skill,"source":path.name,"line":sentence.line,
                                 "sentence":sentence.text,"start":sentence.start+tokens[i].start()})
    return rows


GRAMMAR_FIELDS = ["teaching_level", "focus", "phrase", "article", "following_word", "suggested_article",
                  "note", "pattern", "status", "previous_word", "skill", "source", "line", "sentence", "start"]


def grammar_review(paths=None, *, reading=None, listening=None, reader=None):
    """独立的基础词语法、搭配复习摘录。"""
    articles = article_review(paths, reading=reading, listening=listening, reader=reader)
    of_rows = of_review(paths, reading=reading, listening=listening, reader=reader)
    return articles + of_rows
