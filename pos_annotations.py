"""词性标注的教师输入格式；词性需要结合语境判断。"""
from __future__ import annotations

from dataclasses import dataclass
import re

POS_FIELDS=("word","pos","sense","source")
POS_LABELS={"noun":"名词","verb":"动词","adjective":"形容词","adverb":"副词",
            "pronoun":"代词","determiner":"限定词","preposition":"介词",
            "conjunction":"连词","interjection":"感叹词","numeral":"数词",
            "auxiliary":"助动词","particle":"小品词"}
WORD = re.compile(r"[a-z]+(?:['-][a-z]+)*")


@dataclass(frozen=True)
class POSAnnotation:
    word: str
    pos: str
    sense: str
    source: str

    @classmethod
    def from_row(cls,row):
        word=row["word"].strip().lower()
        pos=row["pos"].strip().lower()
        sense=row["sense"].strip()
        source=row["source"].strip()
        if not WORD.fullmatch(word) or pos not in POS_LABELS or not source:
            raise ValueError("需要英文词形、合法词性和标注来源。")
        return cls(word,pos,sense,source)
