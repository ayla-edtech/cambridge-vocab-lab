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
