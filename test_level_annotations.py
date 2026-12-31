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

    def test_import_teacher_list_and_line_validation(self):
        from level_annotations import load_level_annotations
        import tempfile
        with tempfile.TemporaryDirectory() as root:
            p=Path(root)/"level.csv"
            header="word,level,sense,source\n"
            row="visit,A2,参观,教师标注\n"
            p.write_text(header+row,encoding="utf-8-sig")
            self.assertEqual(load_level_annotations(p),[LevelAnnotation("visit","A2","参观","教师标注")])
            p.write_text(header+row+row,encoding="utf-8")
            with self.assertRaisesRegex(ValueError,"第 3 行"):
                load_level_annotations(p)
            p.write_text(header+"visit,A2,参观,\n",encoding="utf-8")
            with self.assertRaisesRegex(ValueError,"来源"):
                load_level_annotations(p)

    def test_multiple_levels_and_senses_preserved_not_double_counted(self):
        import json
        from level_annotations import annotate_frequency
        records=[LevelAnnotation("visit","A2","参观","教师甲"),
                 LevelAnnotation("visit","B1","访问","教师乙"),
                 LevelAnnotation("visit","B1","拜访","教师甲")]
        rows=annotate_frequency([{"word":"visit","frequency":5},{"word":"unknown","frequency":1}],records)
        self.assertEqual(rows[0]["levels"],"A2;B1")
        self.assertEqual(len(json.loads(rows[0]["level_annotations"])),3)
        self.assertEqual(rows[0]["frequency"],5)
        self.assertEqual(rows[1]["level_status"],"unmarked")
