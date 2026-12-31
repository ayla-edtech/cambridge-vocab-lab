import csv
import unittest
from pathlib import Path
from level_annotations import FIELDS,LevelAnnotation


class LevelAnnotationTests(unittest.TestCase):
    def test_schema_requires_provenance(self):
        with Path("level_annotations_example.csv").open(encoding="utf-8",newline="") as f:
            reader=csv.DictReader(f)
            self.assertEqual(tuple(reader.fieldnames),FIELDS)
            record=LevelAnnotation.from_row(next(reader))
        self.assertEqual(record.word,"museum")
        self.assertEqual(record.level,"A2")
        self.assertIn("非官方",record.source)
        for row in ({"word":"book","level":"A2","sense":"","source":""},
                    {"word":"book","level":"C9","sense":"","source":"教师"}):
            with self.assertRaises(ValueError):
                LevelAnnotation.from_row(row)
