"""本地无依赖 SVG 图表，转义所有文本标签。"""
from __future__ import annotations

from html import escape
from math import isfinite


def bar_chart(title, values, *, unit="次", color="#3478A5"):
    """生成可离线查看的横向柱状图。"""
    if not values:
        return f"<p>{escape(title)}：没有数据。</p>"
    if any(type(value) not in (int,float) or not isfinite(value) or value<0 for _,value in values):
        raise ValueError("柱状图需要非负数值。")
    height=64+36*len(values)
    maximum=max(value for _,value in values) or 1
    parts=[f'<svg viewBox="0 0 800 {height}" role="img" aria-label="{escape(title,quote=True)}" xmlns="http://www.w3.org/2000/svg">',
           f'<text x="20" y="24" font-size="17">{escape(title)}</text>']
    for index,(label,value) in enumerate(values):
        y=46+36*index
        width=480*value/maximum
        parts.append(f'<text x="12" y="{y+18}" font-size="13">{escape(str(label))}</text>')
        parts.append(f'<rect x="190" y="{y}" width="{width:.2f}" height="22" rx="3" fill="{escape(color,quote=True)}"><title>{escape(str(label))}：{value}{escape(unit)}</title></rect>')
        parts.append(f'<text x="{200+width:.2f}" y="{y+16}" font-size="13">{value}{escape(unit)}</text>')
    return "".join(parts)+"</svg>"


def frequency_chart(rows, *, top=15):
    if not isinstance(top,int) or top<1:
        raise ValueError("图表词数必须是正整数。")
    ranked=sorted(rows,key=lambda row:(-row["frequency"],row["word"]))[:top]
    return bar_chart("常见词出现次数",[(r["word"],r["frequency"]) for r in ranked])


def skill_chart(rows, *, top=12):
    """阅读与听力采用同一横轴，方便比较原始出现次数。"""
    if not isinstance(top,int) or top<1:
        raise ValueError("图表词数必须是正整数。")
    selected=sorted(rows,key=lambda r:(-r["frequency"],r["word"]))[:top]
    if not selected or all(not(r.get("reading_frequency") or r.get("listening_frequency")) for r in selected):
        return "<p>阅读与听力对比：没有已分类数据。</p>"
    counts=[r.get(key,0) for r in selected for key in ("reading_frequency","listening_frequency")]
    if any(type(value) is not int or value<0 for value in counts):
        raise ValueError("技能词频必须为非负整数。")
    maximum=max(counts) or 1
    height=80+50*len(selected)
    parts=[f'<svg viewBox="0 0 800 {height}" role="img" aria-label="阅读与听力原始词频对比" xmlns="http://www.w3.org/2000/svg">',
           '<text x="20" y="24" font-size="17">阅读与听力原始词频对比</text>',
           '<text x="190" y="45" fill="#3478A5">阅读</text><text x="260" y="45" fill="#CC7139">听力</text>']
    for index,row in enumerate(selected):
        y=60+50*index
        label=escape(str(row["word"]))
        parts.append(f'<text x="12" y="{y+23}" font-size="13">{label}</text>')
        for offset,key,color in ((0,"reading_frequency","#3478A5"),(19,"listening_frequency","#CC7139")):
            value=row.get(key,0)
            width=480*value/maximum
            parts.append(f'<rect x="190" y="{y+offset}" width="{width:.2f}" height="15" rx="2" fill="{color}"><title>{label}：{value}次</title></rect>')
            parts.append(f'<text x="{200+width:.2f}" y="{y+offset+12}" font-size="12">{value}</text>')
    return "".join(parts)+"</svg>"


def word_form_chart(row):
    """展示一个原词下已实际观察到的各种变形频次。"""
    values=[]
    seen=set()
    for entry in str(row.get("word_forms","")).split(";"):
        if not entry:
            continue
        form,separator,count=entry.rpartition(":")
        if not separator or not form or not count.isdecimal():
            raise ValueError("词形分布字段格式不正确。")
        if form in seen:
            raise ValueError("同一实际词形在分布字段中出现多次。")
        seen.add(form)
        values.append((form,int(count)))
    if sum(count for _,count in values)!=row["frequency"]:
        raise ValueError("词形分布频次总和与原词频次不一致。")
    return bar_chart(f"{row['word']} 的实际词形",sorted(values,key=lambda item:(-item[1],item[0])),color="#608B5A")


def coverage_chart(rows,annotations):
    """按教师标注绘制不同级别覆盖，而非官方考试等级认定。"""
    from level_annotations import level_coverage
    coverage=level_coverage(rows,annotations)
    if not rows or not coverage[0]["corpus_tokens"]:
        return "<p>级别覆盖：没有语料数据。</p>"
    labels={"A2":"A2","B1":"B1","B2":"B2","UNMARKED":"未标注"}
    values=[(labels[r["level"]],r["token_coverage_percent"]) for r in coverage]
    return bar_chart("教师级别标注覆盖率",values,unit="%",color="#8968AB") + "<p>同一词可属多个级别，覆盖率可能重叠，不能相加。</p>"


def combined_report(rows, *, annotations=None, top=15):
    """生成独立 HTML，无外部图片、字体、脚本或网络依赖。"""
    total=sum(row["frequency"] for row in rows)
    parts=['<!doctype html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">',
           '<title>英语词汇分析报告</title><meta http-equiv="Content-Security-Policy" content="default-src \'none\'; style-src \'unsafe-inline\'; base-uri \'none\'; form-action \'none\'"><style>body{font:16px system-ui,sans-serif;background:#f5f7fa;color:#213547;max-width:1000px;margin:auto;padding:20px}section{background:white;border-radius:12px;padding:18px;margin:15px 0}svg{width:100%;height:auto}h1,h2{line-height:1.3}p{line-height:1.6}</style>',
           '<main><h1>英语词汇分析报告</h1>',
           f'<p>实际出现次数：{total}；不同词汇：{len(rows)}。统计仅作教学参考。</p>',
           '<section><h2>高频词</h2>',frequency_chart(rows,top=top),'</section>',
           '<section><h2>阅读与听力</h2>',skill_chart(rows,top=top),'</section>',
           '<section><h2>词形分布</h2>']
    grouped=[r for r in sorted(rows,key=lambda r:(-r["frequency"],r["word"])) if ";" in str(r.get("word_forms",""))][:3]
    parts.extend(word_form_chart(r) for r in grouped)
    if not grouped:
        parts.append("<p>没有多词形的归并结果。</p>")
    parts.append("</section>")
    if annotations is not None:
        parts.extend(["<section><h2>词汇级别覆盖</h2>",coverage_chart(rows,annotations),"</section>"])
    parts.append("</main></html>")
    return "".join(parts)


def write_report(rows,path,*,annotations=None,top=15):
    from pathlib import Path
    Path(path).write_text(combined_report(rows,annotations=annotations,top=top),encoding="utf-8")
