import csv
import tempfile
import unittest
from pathlib import Path
from level_annotations import FIELDS,LevelAnnotation


class LevelAnnotationTests(unittest.TestCase):
    def test_coverage_rejects_duplicate_frequency_words(self):
        from level_annotations import level_coverage
        row={"word":"visit","frequency":2}
        with self.assertRaisesRegex(ValueError,"只有一条"):
            level_coverage([row,row],[])


    def test_level_filter_strips_input_whitespace(self):
        from level_annotations import filter_levels
        row={"word":"visit","levels":"A2;B1"}
        self.assertEqual(filter_levels([row],[" a2 "]),[row])


    def test_duplicate_records_from_direct_api_do_not_duplicate_annotations(self):
        from level_annotations import LevelAnnotation,annotation_index
        entry=LevelAnnotation("book","A2","书","教师")
        self.assertEqual(annotation_index([entry,entry])["book"],(entry,))


    def test_invalid_level_row_points_to_physical_line(self):
        from level_annotations import load_level_annotations
        with tempfile.TemporaryDirectory() as root:
            p=Path(root)/"levels.csv"
            p.write_text("word,level,sense,source\n\nbook,A9,书,教师\n",encoding="utf-8")
            with self.assertRaisesRegex(ValueError,"第 3 行"):
                load_level_annotations(p)


    def test_annotation_word_normalizes_typographic_hyphens(self):
        from level_annotations import LevelAnnotation
        self.assertEqual(LevelAnnotation.from_row({"word":"PART‑TIME","level":"B1","sense":"兼职","source":"教师"}).word,"part-time")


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

    def test_level_filter_and_unmarked(self):
        from level_annotations import annotate_frequency,filter_levels
        rows=annotate_frequency([{"word":"visit","frequency":4},{"word":"x","frequency":1}],
                                [LevelAnnotation("visit","A2","","教师"),LevelAnnotation("visit","B1","","教师")])
        self.assertEqual([r["word"] for r in filter_levels(rows,["a2","b1"])],["visit"])
        self.assertEqual([r["word"] for r in filter_levels(rows,["UNMARKED"])],["x"])
        self.assertEqual(filter_levels(rows,["B2"]),[])
        with self.assertRaises(ValueError):
            filter_levels(rows,["C2"])

    def test_coverage_overlap_and_cli(self):
        import subprocess,sys,tempfile
        from level_annotations import level_coverage
        records=[LevelAnnotation("visit","A2","","教师"),LevelAnnotation("visit","B1","","教师")]
        rows=level_coverage([{"word":"visit","frequency":2},{"word":"unknown","frequency":1}],records)
        self.assertEqual([row["token_count"] for row in rows],[2,2,0,1])
        self.assertEqual(level_coverage([],records)[0]["token_coverage_percent"],None)
        with tempfile.TemporaryDirectory() as root:
            p,levels,out=[Path(root)/f for f in ("text.txt","levels.csv","out.csv")]
            p.write_text("visit visit unknown",encoding="utf-8")
            levels.write_text("word,level,sense,source\nvisit,A2,参观,教师\nvisit,B1,访问,教师\n",encoding="utf-8")
            cmd=[sys.executable,"vocab_lab.py",str(p),"--level-list",str(levels),"-o",str(out)]
            subprocess.run(cmd+["--level-coverage"],check=True,capture_output=True)
            with out.open(encoding="utf-8-sig",newline="") as f:
                rows=list(csv.DictReader(f))
            self.assertEqual([r["token_count"] for r in rows],["2","2","0","1"])
            subprocess.run(cmd+["--level-report","--level-filter","UNMARKED"],check=True,capture_output=True)
            with out.open(encoding="utf-8-sig",newline="") as f:
                rows=list(csv.DictReader(f))
            self.assertEqual([r["word"] for r in rows],["unknown"])
