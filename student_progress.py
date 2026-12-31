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

    def set_status(self,student_id,word,status):
        validate_student_id(student_id)
        word=word.strip().lower()
        if not WORD.fullmatch(word) or status not in STATUSES:
            raise ValueError("词形或学习状态无效。")
        self.add_student(student_id)
        self.data[student_id][word]={"status":status}

    def status(self,student_id,word):
        validate_student_id(student_id)
        return self.data.get(student_id,{}).get(word.strip().lower(),{}).get("status","untracked")


STATUSES={"mastered":"已掌握","unmastered":"未掌握","review":"待复习"}


def individualized_review(rows,store,student_id,*,include_untracked=False):
    """从指定课程词频表筛出该匿名学生的待复习及未掌握词。"""
    validate_student_id(student_id)
    selected=[]
    for row in rows:
        status=store.status(student_id,str(row["word"]))
        if status in {"unmastered","review"} or (include_untracked and status=="untracked"):
            selected.append({**row,"student_id":student_id,"learning_status":status})
    priorities={"unmastered":0,"review":1,"untracked":2}
    return sorted(selected,key=lambda row:(priorities[row["learning_status"]],-int(row["frequency"]),str(row["word"])))
