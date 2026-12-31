"""将用户直接粘贴的文字交给原有文本分析流程。"""
from __future__ import annotations

from pathlib import Path


def materialize_text(directory, name, text):
    """仅写入临时工作目录，不保留用户粘贴的考试资料。"""
    if not name or Path(name).name!=name or name in {".",".."} or not name.endswith(".txt"):
        raise ValueError("粘贴文本名称应为简单的 .txt 文件名。")
    path=Path(directory)/name
    if path.exists():
        raise ValueError(f"文本名称重复：{name}")
    path.write_text(text,encoding="utf-8")
    return path


def read_pasted_text(stream):
    """读取标准输入直到结束，保留原始换行。"""
    return stream.read()


def read_pasted_block(stream):
    """读取到独占一行的 ::END:: 或 EOF，保留资料原文换行。"""
    lines=[]
    for line in stream:
        if line.rstrip("\r\n")=="::END::":
            break
        lines.append(line)
    return "".join(lines)
