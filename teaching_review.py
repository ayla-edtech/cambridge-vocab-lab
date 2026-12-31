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
