import csv
import unittest
from pathlib import Path
from bilingual_review import Entry,FIELDS


class BilingualReviewTests(unittest.TestCase):
    def test_same_prompt_with_multiple_valid_answers_is_one_question(self):
        from bilingual_review import self_test
        rows=[{"word":"book","chinese":"书","pos":"noun","sense":"书籍"},
              {"word":"book","chinese":"册","pos":"noun","sense":"出版物"}]
        q,a=self_test(rows,"en-zh")
        self.assertEqual(len(q),1)
        self.assertEqual(a[0]["answer"],"书 | 册")


    def test_duplicate_direct_bilingual_entries_are_not_repeated(self):
        from bilingual_review import Entry,bilingual_rows
        item=Entry("book","书","noun","书籍","教师")
        rows=bilingual_rows([{"word":"book","frequency":2}],[item,item])
        self.assertEqual(len(rows),1)
        self.assertEqual(rows[0]["frequency"],2)


    def test_sense_query_normalizes_and_checks_pos(self):
        from bilingual_review import Entry,choose_sense
        item=Entry("book","书","noun","书籍","教师")
        self.assertEqual(choose_sense(" BOOK ",[item],pos=" NOUN ",sense=" 书籍 "),(item,))
        with self.assertRaises(ValueError):
            choose_sense("book",[item],pos="unknown")


    def test_import_error_uses_physical_csv_line_number(self):
        import tempfile
        from pathlib import Path
        from bilingual_review import load_bilingual_entries
        with tempfile.TemporaryDirectory() as root:
            p=Path(root)/"entry.csv"
            p.write_text("word,chinese,pos,sense,source\n\nbook,,noun,书籍,教师\n",encoding="utf-8")
            with self.assertRaisesRegex(ValueError,"第 3 行"):
                load_bilingual_entries(p)


    def test_bilingual_entries_normalize_hyphen_variants(self):
        from bilingual_review import Entry
        item=Entry.from_row({"word":"part‑time","chinese":"兼职","pos":"adjective","sense":"兼职","source":"教师"})
        self.assertEqual(item.word,"part-time")


    def test_example_bilingual_entry(self):
        with Path("bilingual_review_example.csv").open(encoding="utf-8",newline="") as f:
            reader=csv.DictReader(f)
            self.assertEqual(tuple(reader.fieldnames),FIELDS)
            item=Entry.from_row(next(reader))
        self.assertEqual((item.word,item.chinese,item.pos),("book","书","noun"))
        with self.assertRaises(ValueError):
            Entry.from_row({"word":"book","chinese":"","pos":"noun","sense":"书籍","source":"教师"})

    def test_import_teacher_bilingual_words_with_validation(self):
        from bilingual_review import load_bilingual_entries
        import tempfile
        with tempfile.TemporaryDirectory() as root:
            p=Path(root)/"bilingual.csv"
            head="word,chinese,pos,sense,source\n"
            row="book,书,noun,书籍,教师\n"
            p.write_text(head+row,encoding="utf-8-sig")
            self.assertEqual(load_bilingual_entries(p),[Entry("book","书","noun","书籍","教师")])
            p.write_text(head+row+row,encoding="utf-8")
            with self.assertRaisesRegex(ValueError,"第 3 行"):
                load_bilingual_entries(p)

    def test_choose_sense_only_by_explicit_selection(self):
        from bilingual_review import choose_sense,load_bilingual_entries
        records=load_bilingual_entries("bilingual_review_example.csv")
        self.assertEqual(len(choose_sense("book",records)),2)
        self.assertEqual(choose_sense("book",records,pos="verb")[0].chinese,"预订")
        self.assertEqual(choose_sense("book",records,sense="书籍")[0].chinese,"书")
        self.assertEqual(choose_sense("book",records,sense="未知"),())

    def test_missing_gloss_and_multiple_senses_not_guessed(self):
        from bilingual_review import bilingual_rows,load_bilingual_entries
        rows=[{"word":"book","frequency":3},{"word":"unknown","frequency":1}]
        records=load_bilingual_entries("bilingual_review_example.csv")
        annotated=bilingual_rows(rows,records)
        self.assertEqual([r["chinese"] for r in annotated],["书","预订",""])
        self.assertEqual(annotated[2]["definition_status"],"需补充或核对释义")
        self.assertEqual(annotated[0]["frequency"],3)
        selected=bilingual_rows(rows,records,{"book":{"pos":"verb"}})
        self.assertEqual([r["chinese"] for r in selected],["预订",""])

    def test_self_test_hides_answer_and_exports_separately(self):
        import subprocess,sys,tempfile
        from bilingual_review import self_test,bilingual_rows,load_bilingual_entries
        rows=bilingual_rows([{"word":"book","frequency":1},{"word":"missing","frequency":1}],
                            load_bilingual_entries("bilingual_review_example.csv"),{"book":{"pos":"verb"}})
        questions,answers=self_test(rows,"zh-en")
        self.assertEqual(questions,[{"number":1,"prompt":"预订","pos":"verb","answer":""}])
        self.assertEqual(answers[0]["answer"],"book")
        with tempfile.TemporaryDirectory() as root:
            p,out,key=[Path(root)/f for f in ("text.txt","test.csv","key.csv")]
            p.write_text("book book unknown",encoding="utf-8")
            subprocess.run([sys.executable,"vocab_lab.py",str(p),"--bilingual-list","bilingual_review_example.csv",
                            "--bilingual-test","en-zh","--select-sense","book=预约","-o",str(out),
                            "--answer-output",str(key)],check=True,capture_output=True)
            self.assertNotIn("预订",out.read_text(encoding="utf-8-sig"))
            self.assertIn("预订",key.read_text(encoding="utf-8-sig"))
