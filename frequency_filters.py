"""教师自定义词频阈值，仅筛选展示行。"""
from __future__ import annotations


def nonnegative(value, name):
    if not isinstance(value,int) or isinstance(value,bool) or value<0:
        raise ValueError(f"{name}必须是非负整数。")
    return value


def filter_rows(rows, *, min_frequency=0):
    """保留至少达到指定总频次的词，不修改原始数据。"""
    nonnegative(min_frequency,"最低词频")
    return [dict(row) for row in rows if row["frequency"]>=min_frequency]
