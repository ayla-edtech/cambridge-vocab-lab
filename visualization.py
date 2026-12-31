"""本地无依赖 SVG 图表，转义所有文本标签。"""
from __future__ import annotations

from html import escape


def bar_chart(title, values, *, unit="次", color="#3478A5"):
    """生成可离线查看的横向柱状图。"""
    if not values:
        return f"<p>{escape(title)}：没有数据。</p>"
    if any(not isinstance(value,(int,float)) or value<0 for _,value in values):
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
