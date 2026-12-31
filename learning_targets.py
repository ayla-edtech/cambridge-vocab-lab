"""教师定义的掌握要求，不从出现次数自动推断考试要求。"""
from __future__ import annotations

from dataclasses import dataclass
import re

TARGETS={"recognition":"认读","listening":"听辨","spelling":"拼写","production":"主动表达"}
WORD=re.compile(r"[a-z]+(?:['-][a-z]+)*")


def parse_targets(value):
    targets=tuple(sorted({x.lower() for x in re.split(r"[,;\s]+",value.strip()) if x}))
    if not targets or not set(targets)<=TARGETS.keys():
        raise ValueError("掌握要求需选自认读、听辨、拼写和主动表达对应标签。")
    return targets
