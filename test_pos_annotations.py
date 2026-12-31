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
