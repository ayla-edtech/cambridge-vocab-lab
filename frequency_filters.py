"""教师自定义词频阈值，仅筛选展示行。"""
from __future__ import annotations


def nonnegative(value, name):
    if not isinstance(value,int) or isinstance(value,bool) or value<0:
        raise ValueError(f"{name}必须是非负整数。")
    return value


def filter_rows(rows, *, min_frequency=0, min_reading=0, min_listening=0, min_sources=0, top=None):
    """保留至少达到指定总频次的词，不修改原始数据。"""
    nonnegative(min_frequency,"最低词频")
    nonnegative(min_reading,"阅读最低词频")
    nonnegative(min_listening,"听力最低词频")
    nonnegative(min_sources,"最低来源文件数")
    filtered=[dict(row) for row in rows if row["frequency"]>=min_frequency and row.get("source_count",0)>=min_sources and
            row.get("reading_frequency",0)>=min_reading and row.get("listening_frequency",0)>=min_listening]
    if top is not None:
        nonnegative(top,"保留词数")
        filtered=sorted(filtered,key=lambda row:(-row["frequency"],str(row["word"])))[:top]
    return filtered
