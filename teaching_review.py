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
