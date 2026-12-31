import unittest
import tempfile
from pathlib import Path
from relative_frequency import document_totals


class RelativeFrequencyTests(unittest.TestCase):
    def test_skill_difference_rounded_only_after_subtraction(self):
        from relative_frequency import corpus_comparison
        with tempfile.TemporaryDirectory() as root:
            a,b=Path(root)/"a.txt",Path(root)/"b.txt"
            a.write_text("book x x",encoding="utf-8")
            b.write_text("book y y y y y",encoding="utf-8")
            row=next(r for r in corpus_comparison(reading=[a],listening=[b]) if r["word"]=="book")
            self.assertEqual(row["reading_minus_listening"],166.667)


    def test_short_threshold_requires_positive_integer(self):
        from relative_frequency import sample_status
        for threshold in (0,True,1.5):
            with self.assertRaises(ValueError):
                sample_status(1,short_threshold=threshold)


    def test_combined_skill_counts_cannot_exceed_total(self):
        from relative_frequency import relative_rows
        with self.assertRaisesRegex(ValueError,"之和"):
            relative_rows([{"word":"book","frequency":2,"reading_frequency":2,"listening_frequency":2}],
                          [{"skill":"reading","token_count":5},{"skill":"listening","token_count":5}])


    def test_per_thousand_rejects_fractional_or_boolean_counts(self):
        from relative_frequency import per_thousand
        for count,total in [(1.5,3),(1,3.5),(True,3)]:
            with self.assertRaises(ValueError):
                per_thousand(count,total)


    def test_document_totals_disambiguate_duplicate_names(self):
        with tempfile.TemporaryDirectory() as root:
            a,b=Path(root)/"a"/"same.txt",Path(root)/"b"/"same.txt"
            for f in (a,b):
                f.parent.mkdir()
                f.write_text("A book.",encoding="utf-8")
            self.assertEqual([r["source"] for r in document_totals([a,b])],["same.txt [1]","same.txt [2]"])


    def test_document_denominators_deduplicated(self):
        with tempfile.TemporaryDirectory() as root:
            a,b=Path(root)/"a.txt",Path(root)/"b.txt"
            a.write_text("A part-time job.",encoding="utf-8")
            b.write_text("A book.",encoding="utf-8")
            rows=document_totals(reading=[a,a],listening=[b],hyphen_mode="merge")
            self.assertEqual(rows,[{"source":"a.txt","skill":"reading","token_count":3},
                                   {"source":"b.txt","skill":"listening","token_count":2}])
            self.assertEqual(document_totals(reading=[a])[0]["token_count"],4)

    def test_per_thousand_uses_full_corpus_denominator(self):
        from relative_frequency import relative_rows, per_thousand
        rows=relative_rows([{"word":"book","frequency":3}],[{"token_count":100},{"token_count":200}])
        self.assertEqual(rows[0]["corpus_tokens"],300)
        self.assertEqual(rows[0]["per_1000"],10.0)
        self.assertEqual(per_thousand(1,3),333.333)
        with self.assertRaises(ValueError):
            per_thousand(4,3)

    def test_skill_specific_denominators(self):
        from relative_frequency import relative_rows
        row={"word":"book","frequency":3,"reading_frequency":2,"listening_frequency":1}
        result=relative_rows([row],[{"skill":"reading","token_count":100},
                                    {"skill":"listening","token_count":20}])[0]
        self.assertEqual(result["reading_per_1000"],20.0)
        self.assertEqual(result["listening_per_1000"],50.0)
        self.assertEqual(result["per_1000"],25.0)

    def test_empty_and_short_texts_are_flagged(self):
        from relative_frequency import sample_status, relative_rows, per_thousand
        self.assertEqual(sample_status(0),"empty")
        self.assertIsNone(per_thousand(0,0))
        self.assertEqual(sample_status(99),"short")
        self.assertEqual(sample_status(100),"available")
        result=relative_rows([{"word":"book","frequency":1,"reading_frequency":1,"listening_frequency":0}],
                             [{"skill":"reading","token_count":5}])[0]
        self.assertEqual(result["reading_status"],"short")
        self.assertEqual(result["listening_status"],"empty")
        self.assertIsNone(result["listening_per_1000"])
        self.assertEqual(relative_rows([],[]),[])

    def test_comparison_export_uses_filtered_denominators(self):
        import csv, subprocess, sys
        with tempfile.TemporaryDirectory() as root:
            r,l,out=[Path(root)/f for f in ("read.txt","listen.txt","out.csv")]
            r.write_text("Reading Part 1\nbook book words words",encoding="utf-8")
            l.write_text("book word",encoding="utf-8")
            cmd=[sys.executable,"vocab_lab.py","--reading",str(r),"--listening",str(l),
                 "--clean-exam-text","-o",str(out)]
            subprocess.run(cmd+["--relative-frequency"],check=True,capture_output=True)
            with out.open(encoding="utf-8-sig",newline="") as f:
                rows={x["word"]:x for x in csv.DictReader(f)}
            self.assertEqual(rows["book"]["corpus_tokens"],"6")
            self.assertEqual(rows["book"]["reading_per_1000"],"500.0")
            self.assertEqual(rows["book"]["listening_per_1000"],"500.0")
            self.assertEqual(rows["book"]["reading_minus_listening"],"0.0")
            subprocess.run(cmd+["--document-totals"],check=True,capture_output=True)
            with out.open(encoding="utf-8-sig",newline="") as f:
                rows=list(csv.DictReader(f))
            self.assertEqual([r["token_count"] for r in rows],["4","2"])
