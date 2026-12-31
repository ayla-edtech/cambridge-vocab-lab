import csv
import tempfile
import unittest
from pathlib import Path
from pos_annotations import POSAnnotation,POS_FIELDS,POS_LABELS


class POSAnnotationTests(unittest.TestCase):
    def test_confirmation_table_rejects_incomplete_csv_row(self):
        from pos_annotations import load_context_confirmations
        with tempfile.TemporaryDirectory() as root:
            p=Path(root)/"confirm.csv"
            p.write_text("source,skill,start,word_form,sentence,confirmed_pos,confirmed_sense\ntext.txt,reading,0,book,Book a room.\n",encoding="utf-8")
            with self.assertRaisesRegex(ValueError,"第 2 行"):
                load_context_confirmations(p)


    def test_ambiguous_form_does_not_inherit_base_pos(self):
        from pos_annotations import POSAnnotation,context_pos_review
        with tempfile.TemporaryDirectory() as root:
            p=Path(root)/"text.txt"
            p.write_text("I saw a tree.",encoding="utf-8")
            row=context_pos_review("see",[POSAnnotation("see","verb","看","教师")],paths=[p])[0]
            self.assertEqual(row["match_status"],"ambiguous")
            self.assertEqual(row["pos_candidates"],"")


    def test_pos_index_deduplicates_direct_api_records(self):
        from pos_annotations import POSAnnotation,pos_index
        item=POSAnnotation("book","noun","书","教师")
        self.assertEqual(pos_index([item,item])["book"],(item,))


    def test_pos_import_error_points_to_actual_line(self):
        from pos_annotations import load_pos_annotations
        with tempfile.TemporaryDirectory() as root:
            p=Path(root)/"pos.csv"
            p.write_text("word,pos,sense,source\n\nbook,invalid,书,教师\n",encoding="utf-8")
            with self.assertRaisesRegex(ValueError,"第 3 行"):
                load_pos_annotations(p)


    def test_pos_normalizes_typographic_apostrophes(self):
        from pos_annotations import POSAnnotation
        item=POSAnnotation.from_row({"word":"doesn’t","pos":"auxiliary","sense":"否定","source":"教师"})
        self.assertEqual(item.word,"doesn't")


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

    def test_candidate_pos_kept_in_one_frequency_row(self):
        from pos_annotations import annotate_pos
        records=[POSAnnotation("book","noun","书","教师"),POSAnnotation("book","verb","预订","教师")]
        rows=annotate_pos([{"word":"book","frequency":5},{"word":"newword","frequency":1}],records)
        self.assertEqual(rows[0]["pos_candidates"],"noun;verb")
        self.assertEqual(rows[0]["frequency"],5)
        self.assertEqual(rows[0]["pos_status"],"multiple")
        self.assertEqual(rows[1]["pos_status"],"unmarked")

    def test_teacher_confirms_actual_context_independently(self):
        import tempfile
        from pos_annotations import context_pos_review,apply_context_confirmations
        with tempfile.TemporaryDirectory() as root:
            p=Path(root)/"reading.txt"
            p.write_text("Read a book. Book a room.",encoding="utf-8")
            records=[POSAnnotation("book","noun","书","教师"),POSAnnotation("book","verb","预订","教师")]
            rows=context_pos_review("book",records,reading=[p])
            self.assertEqual([r["pos_candidates"] for r in rows],["noun;verb"]*2)
            confirmed=apply_context_confirmations(rows,[{**rows[0],"confirmed_pos":"noun","confirmed_sense":"书"},
                                                       {**rows[1],"confirmed_pos":"verb","confirmed_sense":"预订"}])
            self.assertEqual([r["confirmed_pos"] for r in confirmed],["noun","verb"])
            self.assertEqual(rows[0]["confirmed_pos"],"")
            with self.assertRaises(ValueError):
                apply_context_confirmations(rows,[{**rows[0],"start":999,"confirmed_pos":"noun"}])

    def test_category_totals_and_cli_confirmation(self):
        from pos_annotations import pos_category_summary
        import subprocess,sys,tempfile
        records=[POSAnnotation("book","noun","书","教师"),POSAnnotation("book","verb","预订","教师")]
        summary=pos_category_summary([{"word":"book","frequency":2},{"word":"go","frequency":1}],records)
        self.assertEqual(sum(r["token_count"] for r in summary),3)
        with tempfile.TemporaryDirectory() as root:
            p,l,out,confirmed=[Path(root)/name for name in ("text.txt","pos.csv","out.csv","confirmed.csv")]
            p.write_text("Read a book. Book a room.",encoding="utf-8")
            l.write_text("word,pos,sense,source\nbook,noun,书,教师\nbook,verb,预订,教师\n",encoding="utf-8")
            cmd=[sys.executable,"vocab_lab.py",str(p),"--pos-list",str(l),"-o",str(out)]
            subprocess.run(cmd+["--pos-context","book"],check=True,capture_output=True)
            with out.open(encoding="utf-8-sig",newline="") as f:
                reader=csv.DictReader(f)
                fields=reader.fieldnames
                rows=list(reader)
            rows[0]["confirmed_pos"]="noun"
            with confirmed.open("w",encoding="utf-8-sig",newline="") as f:
                writer=csv.DictWriter(f,fieldnames=fields);writer.writeheader();writer.writerows(rows)
            subprocess.run(cmd+["--pos-context","book","--pos-confirmations",str(confirmed)],check=True,capture_output=True)
            with out.open(encoding="utf-8-sig",newline="") as f:
                self.assertEqual(next(csv.DictReader(f))["confirmed_pos"],"noun")
            subprocess.run(cmd+["--pos-summary"],check=True,capture_output=True)
            with out.open(encoding="utf-8-sig",newline="") as f:
                self.assertEqual(sum(int(r["token_count"]) for r in csv.DictReader(f)),6)
