"""教师自定义词频阈值，仅筛选展示行。"""
from __future__ import annotations


def nonnegative(value, name):
    if not isinstance(value,int) or isinstance(value,bool) or value<0:
        raise ValueError(f"{name}必须是非负整数。")
    return value


def count_value(row, field, default=0):
    value=row.get(field,default)
    if isinstance(value,str) and value.strip().isdigit():
        value=int(value)
    return nonnegative(value,field)


def filter_rows(rows, *, min_frequency=0, min_reading=0, min_listening=0, min_sources=0, top=None):
    """保留至少达到指定总频次的词，不修改原始数据。"""
    nonnegative(min_frequency,"最低词频")
    nonnegative(min_reading,"阅读最低词频")
    nonnegative(min_listening,"听力最低词频")
    nonnegative(min_sources,"最低来源文件数")
    if top is not None:
        nonnegative(top,"保留词数")
    filtered=[dict(row) for row in rows if count_value(row,"frequency")>=min_frequency and count_value(row,"source_count")>=min_sources and
            count_value(row,"reading_frequency")>=min_reading and count_value(row,"listening_frequency")>=min_listening]
    if top is not None:
        filtered=sorted(filtered,key=lambda row:(-count_value(row,"frequency"),str(row["word"])))[:top]
    return filtered


DEFAULTS={"min_frequency":0,"min_reading":0,"min_listening":0,"min_sources":0,"top":None,"hidden_words":""}


def validate_filter_config(config):
    """配置仅允许已知筛选字段，拒绝任意或无效参数。"""
    if not isinstance(config,dict) or not set(config)<=DEFAULTS.keys():
        raise ValueError("筛选配置含未知字段。")
    result={**DEFAULTS,**config}
    for key in ("min_frequency","min_reading","min_listening","min_sources"):
        nonnegative(result[key],key)
    if result["top"] is not None:
        nonnegative(result["top"],"top")
    from teaching_review import parse_hidden_words
    if not isinstance(result["hidden_words"],str):
        raise ValueError("隐藏词必须是英文词字符串。")
    parse_hidden_words(result["hidden_words"])
    return result


def load_filter_config(path):
    import json
    from pathlib import Path
    def unique_pairs(pairs):
        result={}
        for key,value in pairs:
            if key in result:
                raise ValueError(f"筛选配置字段重复：{key}")
            result[key]=value
        return result
    return validate_filter_config(json.loads(Path(path).read_text(encoding="utf-8-sig"),object_pairs_hook=unique_pairs))


def save_filter_config(config,path):
    import json
    from pathlib import Path
    Path(path).write_text(json.dumps(validate_filter_config(config),ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
