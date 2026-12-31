import csv
import unittest
from pathlib import Path
from source_metadata import FIELDS, SourceMetadata


class SourceMetadataTests(unittest.TestCase):
    def test_source_report_matches_duplicate_search_names(self):
        from source_metadata import SourceMetadata,source_report
        import tempfile
        with tempfile.TemporaryDirectory() as root:
            a,b=Path(root)/"a"/"same.txt",Path(root)/"b"/"same.txt"
            for p in (a,b):
                p.parent.mkdir()
                p.write_text("book",encoding="utf-8")
            records={p:SourceMetadata(p,"A2","原创","1","1","reading") for p in (a,b)}
            self.assertEqual([r["source"] for r in source_report(records)],["same.txt [1]","same.txt [2]"])


    def test_source_search_duplicate_names_have_distinct_labels(self):
        from source_metadata import SourceMetadata,source_word_context
        import tempfile
        with tempfile.TemporaryDirectory() as root:
            a,b=Path(root)/"a"/"same.txt",Path(root)/"b"/"same.txt"
            for p in (a,b):
                p.parent.mkdir()
                p.write_text("book",encoding="utf-8")
            records={p:SourceMetadata(p,"A2","原创","1","1","reading") for p in (a,b)}
            self.assertEqual([r["source"] for r in source_word_context("book",records)],["same.txt [1]","same.txt [2]"])


    def test_numeric_part_order_is_natural(self):
        from source_metadata import SourceMetadata,part_frequency
        import tempfile
        with tempfile.TemporaryDirectory() as root:
            a,b=Path(root)/"a.txt",Path(root)/"b.txt"
            for p in (a,b):
                p.write_text("book",encoding="utf-8")
            records={a:SourceMetadata(a,"A2","原创","1","10","reading"),b:SourceMetadata(b,"A2","原创","1","2","reading")}
            self.assertEqual([r["part"] for r in part_frequency(records)],["2","10"])


    def test_metadata_error_uses_physical_csv_line(self):
        import tempfile
        from source_metadata import load_source_metadata
        with tempfile.TemporaryDirectory() as root:
            p=Path(root)/"source.csv"
            p.write_text("source,level,paper,test,part,skill\n\nmissing.txt,A2,原创,1,2,reading\n",encoding="utf-8")
            with self.assertRaisesRegex(ValueError,"第 3 行"):
                load_source_metadata(p)


    def test_full_exam_level_names_are_supported(self):
        from source_metadata import SourceMetadata
        row={"source":"sample.txt","level":"B1 Preliminary","paper":"原创","test":"1","part":"2","skill":"reading"}
        self.assertEqual(SourceMetadata.from_row(row,root=Path.cwd()).level,"B1")


    def test_example_and_level_alias(self):
        with Path("source_metadata_example.csv").open(encoding="utf-8",newline="") as f:
            reader=csv.DictReader(f)
            self.assertEqual(tuple(reader.fieldnames),FIELDS)
            item=SourceMetadata.from_row(next(reader),root=Path.cwd())
        self.assertEqual(item.source,Path("examples/reading.txt").resolve())
        self.assertEqual(item.level,"A2")
        self.assertEqual(item.paper,"原创课堂样例")
        sample={"source":"a.txt","level":"PET","paper":"样例","test":"1","part":"2","skill":"listening"}
        self.assertEqual(SourceMetadata.from_row(sample,root=Path.cwd()).level,"B1")
        with self.assertRaises(ValueError):
            SourceMetadata.from_row({**sample,"level":"Z9"},root=Path.cwd())

    def test_import_relative_paths_and_duplicate_validation(self):
        from source_metadata import load_source_metadata
        import tempfile
        with tempfile.TemporaryDirectory() as root:
            root=Path(root)
            p=root/"source.csv"
            (root/"a.txt").write_text("An example.",encoding="utf-8")
            header="source,level,paper,test,part,skill\n"
            row="a.txt,A2,原创,1,2,reading\n"
            p.write_text(header+row,encoding="utf-8-sig")
            records=load_source_metadata(p)
            self.assertEqual(records[root/"a.txt"].part,"2")
            p.write_text(header+row+row,encoding="utf-8")
            with self.assertRaisesRegex(ValueError,"第 3 行"):
                load_source_metadata(p)
            p.write_text(header+row.replace("a.txt","missing.txt"),encoding="utf-8")
            with self.assertRaisesRegex(ValueError,"不存在"):
                load_source_metadata(p)

    def test_part_counts_not_mixed_across_levels_or_parts(self):
        from source_metadata import part_frequency
        import tempfile
        with tempfile.TemporaryDirectory() as root:
            a,b,c=[Path(root)/f for f in ("a.txt","b.txt","c.txt")]
            a.write_text("book books",encoding="utf-8")
            b.write_text("book",encoding="utf-8")
            c.write_text("book",encoding="utf-8")
            records={a:SourceMetadata(a,"A2","原创","1","1","reading"),
                     b:SourceMetadata(b,"A2","原创","1","1","reading"),
                     c:SourceMetadata(c,"A2","原创","1","2","reading")}
            rows=part_frequency(records,lemmatize=True)
            self.assertEqual([(r["part"],r["word"],r["frequency"],r["source_count"]) for r in rows],
                             [("1","book",3,2),("2","book",1,1)])

    def test_source_search_precise_metadata_and_wordforms(self):
        from source_metadata import source_word_context
        import tempfile
        with tempfile.TemporaryDirectory() as root:
            a,b=[Path(root)/f for f in ("a.txt","b.txt")]
            a.write_text("We visited a park.",encoding="utf-8")
            b.write_text("They visit a park.",encoding="utf-8")
            records={a:SourceMetadata(a,"A2","Demo","1","2","reading"),
                     b:SourceMetadata(b,"B1","Demo","2","2","listening")}
            rows=source_word_context("visit",records,level="KET")
            self.assertEqual([(r["level"],r["test"],r["part"],r["word_form"]) for r in rows],
                             [("A2","1","2","visited")])
            self.assertEqual(rows[0]["sentence"],"We visited a park.")
            self.assertEqual(len(source_word_context("visit",records,part="2")),2)

    def test_source_reports_cli_and_overwrite_guard(self):
        import subprocess,sys,tempfile
        with tempfile.TemporaryDirectory() as root:
            root=Path(root)
            p,meta,out=root/"a.txt",root/"meta.csv",root/"out.csv"
            p.write_text("We visited a museum.",encoding="utf-8")
            meta.write_text("source,level,paper,test,part,skill\na.txt,A2,原创,1,2,reading\n",encoding="utf-8")
            cmd=[sys.executable,"vocab_lab.py","--source-metadata",str(meta),"-o",str(out)]
            for mode, field in [(["--source-report"],"token_count"),(["--part-frequency","--lemmatize"],"frequency"),
                                (["--source-search","visit","--source-part","2"],"word_form")]:
                subprocess.run(cmd+mode,check=True,capture_output=True)
                with out.open(encoding="utf-8-sig",newline="") as f:
                    rows=list(csv.DictReader(f))
                self.assertTrue(rows)
                self.assertEqual(rows[0]["part"],"2")
                self.assertIn(field,rows[0])
            self.assertEqual(rows[0]["word_form"],"visited")
            self.assertNotEqual(subprocess.run(cmd[:-1]+[str(p),"--source-report"],capture_output=True).returncode,0)
