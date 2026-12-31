import csv
import unittest
from pathlib import Path
from bilingual_review import Entry,FIELDS


class BilingualReviewTests(unittest.TestCase):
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
