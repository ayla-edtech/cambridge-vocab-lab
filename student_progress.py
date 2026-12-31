"""本地匿名学情记录，不上传任何真实学生信息。"""
from __future__ import annotations

import json
import re
from pathlib import Path

STUDENT_ID=re.compile(r"S-[0-9]{3,8}")
WORD=re.compile(r"[a-z]+(?:['-][a-z]+)*")


def validate_student_id(student_id):
    if not STUDENT_ID.fullmatch(student_id):
        raise ValueError("只接受 S-001 形式的匿名编号，不保存姓名。")
    return student_id


class ProgressStore:
    """在教师本地维护匿名词汇学习记录。"""

    def __init__(self,path=Path("local_data/student_progress.json")):
        self.path=Path(path)
        if self.path.exists():
            self.data=json.loads(self.path.read_text(encoding="utf-8"))
            if not isinstance(self.data,dict):
                raise ValueError("本地记录格式无效。")
        else:
            self.data={}

    def save(self):
        self.path.parent.mkdir(parents=True,exist_ok=True)
        temporary=self.path.with_suffix(self.path.suffix+".tmp")
        temporary.write_text(json.dumps(self.data,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
        temporary.replace(self.path)

    def add_student(self,student_id):
        validate_student_id(student_id)
        self.data.setdefault(student_id,{})
