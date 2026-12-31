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
            for student_id, records in self.data.items():
                validate_student_id(student_id)
                if not isinstance(records,dict):
                    raise ValueError("匿名学生的词汇记录格式无效。")
                from datetime import date
                for word, record in records.items():
                    if not WORD.fullmatch(word) or not isinstance(record,dict) or record.get("status") not in STATUSES:
                        raise ValueError("词汇学习状态格式无效。")
                    history=record.get("history")
                    if not isinstance(history,list) or not history:
                        raise ValueError("复习历史记录缺失。")
                    previous=""
                    for event in history:
                        if not isinstance(event,dict) or event.get("status") not in STATUSES:
                            raise ValueError("复习历史状态无效。")
                        current=event.get("date","")
                        if not isinstance(current,str) or date.fromisoformat(current).isoformat()!=current or current<previous:
                            raise ValueError("复习历史日期无效。")
                        previous=current
                    if record.get("last_review")!=previous or record["status"]!=history[-1]["status"]:
                        raise ValueError("当前学习状态与复习历史不一致。")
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

    def set_status(self,student_id,word,status,*,review_date=None):
        validate_student_id(student_id)
        word=word.strip().lower()
        if not WORD.fullmatch(word) or status not in STATUSES:
            raise ValueError("词形或学习状态无效。")
        from datetime import date
        review_date=review_date or date.today().isoformat()
        try:
            parsed=date.fromisoformat(review_date)
            if parsed.isoformat()!=review_date:
                raise ValueError("日期格式不正确。")
        except ValueError as error:
            raise ValueError("复习日期应为 YYYY-MM-DD。") from error
        previous=self.data.get(student_id,{}).get(word,{})
        history=[*previous.get("history",[])]
        if history and review_date<history[-1]["date"]:
            raise ValueError("复习日期不能早于上一条记录。")
        history.append({"date":review_date,"status":status})
        self.add_student(student_id)
        self.data[student_id][word]={"status":status,"last_review":review_date,"history":history}

    def status(self,student_id,word):
        validate_student_id(student_id)
        return self.data.get(student_id,{}).get(word.strip().lower(),{}).get("status","untracked")

    def summary(self,student_id):
        from collections import Counter
        validate_student_id(student_id)
        records=self.data.get(student_id,{})
        counts=Counter(row["status"] for row in records.values())
        tracked=len(records)
        return {"student_id":student_id,"tracked":tracked,"mastered":counts["mastered"],
                "unmastered":counts["unmastered"],"review":counts["review"],
                "mastered_percent":round(counts["mastered"]*100/tracked,2) if tracked else None,
                "review_events":sum(len(row.get("history",[])) for row in records.values())}


STATUSES={"mastered":"已掌握","unmastered":"未掌握","review":"待复习"}


def individualized_review(rows,store,student_id,*,include_untracked=False):
    """从指定课程词频表筛出该匿名学生的待复习及未掌握词。"""
    validate_student_id(student_id)
    selected=[]
    seen=set()
    for row in rows:
        word=str(row["word"]).strip().lower()
        if word in seen:
            raise ValueError("复习词频表含重复词形。")
        seen.add(word)
        try:
            frequency=int(row["frequency"])
        except (ValueError,TypeError) as error:
            raise ValueError("复习词频必须为非负整数。") from error
        if frequency < 0 or isinstance(row["frequency"],(float,bool)):
            raise ValueError("复习词频必须为非负整数。")
        status=store.status(student_id,str(row["word"]))
        if status in {"unmastered","review"} or (include_untracked and status=="untracked"):
            selected.append({**row,"student_id":student_id,"learning_status":status})
    priorities={"unmastered":0,"review":1,"untracked":2}
    return sorted(selected,key=lambda row:(priorities[row["learning_status"]],-int(row["frequency"]),str(row["word"])))


def export_private_review(rows, store, student_id, name="review.csv", *, include_untracked=False):
    """将匿名复习表写入学情文件所在私密目录，不能写出到其他目录。"""
    import csv
    if Path(name).name != name or not name.endswith(".csv") or name in {".",".."}:
        raise ValueError("请输入本地私密目录中的 CSV 文件名，不要填写路径。")
    path=store.path.parent/name
    if path.exists() and path.is_symlink():
        raise ValueError("不能写入符号链接。")
    selected=individualized_review(rows,store,student_id,include_untracked=include_untracked)
    path.parent.mkdir(parents=True,exist_ok=True)
    fields=["student_id","word","frequency","learning_status"]
    with path.open("w",encoding="utf-8-sig",newline="") as f:
        writer=csv.DictWriter(f,fieldnames=fields,extrasaction="ignore")
        writer.writeheader()
        writer.writerows(selected)
    return path


def main():
    import argparse
    import csv
    parser=argparse.ArgumentParser(description="本地匿名学情工具")
    modes=parser.add_subparsers(dest="mode",required=True)
    mark=modes.add_parser("mark",help="登记匿名学生词汇状态")
    mark.add_argument("student")
    mark.add_argument("word")
    mark.add_argument("status",choices=sorted(STATUSES))
    mark.add_argument("--date")
    summary=modes.add_parser("summary",help="显示匿名学生复习进度")
    summary.add_argument("student")
    review=modes.add_parser("review",help="导出本地私密个性化清单")
    review.add_argument("student")
    review.add_argument("frequency_csv",type=Path)
    review.add_argument("--name",default="review.csv")
    review.add_argument("--include-untracked",action="store_true")
    args=parser.parse_args()
    try:
        store=ProgressStore()
        if args.mode=="mark":
            store.set_status(args.student,args.word,args.status,review_date=args.date)
            store.save()
            print("已保存本地匿名状态。")
        elif args.mode=="summary":
            print(json.dumps(store.summary(args.student),ensure_ascii=False,indent=2))
        else:
            with args.frequency_csv.open(encoding="utf-8-sig",newline="") as f:
                reader=csv.DictReader(f)
                if not {"word","frequency"}.issubset(reader.fieldnames or ()):
                    raise ValueError("词频表缺少 word 或 frequency。")
                rows=list(reader)
            destination=store.path.parent/args.name
            if destination.resolve()==args.frequency_csv.resolve():
                raise ValueError("复习表不能覆盖词频输入。")
            output=export_private_review(rows,store,args.student,args.name,include_untracked=args.include_untracked)
            print(f"已保存本地私密复习表：{output}")
    except (OSError,ValueError) as error:
        parser.exit(1,f"{error}\n")


if __name__=="__main__":
    main()
