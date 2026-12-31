import csv
import unittest
from pathlib import Path
from pos_annotations import POSAnnotation,POS_FIELDS,POS_LABELS


class POSAnnotationTests(unittest.TestCase):
    def test_schema_and_pos_labels(self):
        with Path("pos_annotations_example.csv").open(encoding="utf-8",newline="") as f:
            reader=csv.DictReader(f)
            self.assertEqual(tuple(reader.fieldnames),POS_FIELDS)
            item=POSAnnotation.from_row(next(reader))
        self.assertEqual(item.pos,"noun")
        self.assertEqual(POS_LABELS[item.pos],"名词")
        with self.assertRaises(ValueError):
            POSAnnotation.from_row({"word":"book","pos":"unknown","sense":"","source":"教师"})

    def test_teacher_import_validates_rows(self):
        import tempfile
        from pos_annotations import load_pos_annotations
        with tempfile.TemporaryDirectory() as root:
            p=Path(root)/"pos.csv"
            header="word,pos,sense,source\n"
            row="book,noun,书,教师\n"
            p.write_text(header+row,encoding="utf-8-sig")
            self.assertEqual(load_pos_annotations(p),[POSAnnotation("book","noun","书","教师")])
            p.write_text(header+row+row,encoding="utf-8")
            with self.assertRaisesRegex(ValueError,"第 3 行"):
                load_pos_annotations(p)
