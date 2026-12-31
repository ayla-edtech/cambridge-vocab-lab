import unittest
from text_filter import filter_text


class TextFilterTests(unittest.TestCase):
    def test_filtered_corpus_preserves_crlf_context_offsets(self):
        from text_filter import FilteredCorpus
        from context_search import search_context
        import tempfile
        from pathlib import Path
        with tempfile.TemporaryDirectory() as root:
            p=Path(root)/"sample.txt"
            text="Reading Part 1\r\nWe walked."
            p.write_bytes(text.encode("utf-8"))
            corpus=FilteredCorpus(remove_layout=True)
            row=search_context("walk",[p],reader=corpus.read)[0]
            self.assertEqual(text[row["start"]:row["end"]],"walked")
            self.assertEqual(corpus.audit[0]["line"],1)


    def test_overlapping_ranges_are_merged(self):
        from text_filter import parse_line_ranges
        self.assertEqual(parse_line_ranges("5-7,2-5,2,8,12"),((2,8),(12,12)))


    def test_reverse_order_instruction_only_excluded_when_requested(self):
        text="For each question, choose the correct answer.\nWe choose the correct answer together."
        self.assertEqual(filter_text(text)[1],[])
        cleaned,rows=filter_text(text,include_instructions=False)
        self.assertEqual([r.line for r in rows],[1])
        self.assertIn("We choose the correct answer together.",cleaned)


    def test_heading_with_colon(self):
        clean,rows=filter_text("Reading Part 2:\nTest 1：\nRead Test 2: it is useful.",remove_layout=True)
        self.assertEqual([r.line for r in rows],[1,2])
        self.assertIn("Read Test 2: it is useful.",clean)


    def test_fullwidth_question_markers(self):
        text="（１２）\n３．\n4、\nI read 4 books."
        clean,rows=filter_text(text)
        self.assertEqual([r.line for r in rows],[1,2,3])
        self.assertIn("I read 4 books.",clean)


    def test_standalone_numbers_only_and_offsets(self):
        text = "1.\nI have 2 books.\n(12)\n3)\nNext question\n"
        clean, excluded = filter_text(text)
        self.assertEqual([r.line for r in excluded], [1,3,4])
        self.assertEqual([r.original for r in excluded], ["1.","(12)","3)"])
        self.assertEqual(len(clean),len(text))
        self.assertIn("I have 2 books.",clean)
        self.assertEqual(clean.index("Next question"),text.index("Next question"))

    def test_layout_optional_and_conservative(self):
        text = "Page 2 of 8\nReading Part 1\nTest 2\nTurn over\nWe will turn over the page.\nI read page 3.\n"
        clean, rows = filter_text(text, remove_layout=True)
        self.assertEqual([r.reason for r in rows], ["页码","题头或页脚","题头或页脚","题头或页脚"])
        self.assertIn("We will turn over the page.",clean)
        self.assertIn("I read page 3.",clean)
        self.assertEqual(filter_text(text)[1],[])

    def test_teacher_can_keep_or_remove_instructions(self):
        text = "Choose the correct answer.\nYou will hear the recording twice.\nI choose the correct answer when I know it.\n"
        self.assertEqual(filter_text(text)[1],[])
        clean, rows = filter_text(text, include_instructions=False)
        self.assertEqual([r.reason for r in rows], ["考试说明","考试说明"])
        self.assertIn("I choose the correct answer when I know it.",clean)

    def test_manual_range_and_validation(self):
        from text_filter import parse_line_ranges
        self.assertEqual(parse_line_ranges("2,4-5"),((2,2),(4,5)))
        clean, rows = filter_text("keep\nremove\nkeep\nremove\nremove\n", exclude_ranges=parse_line_ranges("2,4-5"))
        self.assertEqual([r.line for r in rows],[2,4,5])
        self.assertTrue(all(r.reason=="手动排除" for r in rows))
        self.assertEqual(clean.count("keep"),2)
        for s in ("0","5-2","abc","1,,2"):
            with self.assertRaises(ValueError):
                parse_line_ranges(s)

    def test_cleaned_analysis_and_audit_via_cli(self):
        import csv, subprocess, sys, tempfile
        from pathlib import Path
        with tempfile.TemporaryDirectory() as root:
            p, out, audit = [Path(root)/f for f in ("text.txt","out.csv","audit.csv")]
            text = "Reading Part 1\nChoose the correct answer.\nWe read a book.\n"
            p.write_text(text,encoding="utf-8")
            cmd=[sys.executable,"vocab_lab.py","--reading",str(p),"--clean-exam-text","--exclude-instructions","--filter-audit",str(audit),"-o",str(out)]
            subprocess.run(cmd,check=True,capture_output=True)
            with out.open(encoding="utf-8-sig",newline="") as f:
                words={r["word"] for r in csv.DictReader(f)}
            self.assertEqual(words,{"we","read","a","book"})
            with audit.open(encoding="utf-8-sig",newline="") as f:
                self.assertEqual([r["line"] for r in csv.DictReader(f)],["1","2"])
            subprocess.run(cmd+["--context","read"],check=True,capture_output=True)
            with out.open(encoding="utf-8-sig",newline="") as f:
                row=next(csv.DictReader(f))
            self.assertEqual(row["line"],"3")
            self.assertEqual(row["sentence"],"We read a book.")
            self.assertEqual(p.read_text(encoding="utf-8"),text)
            self.assertNotEqual(subprocess.run([sys.executable,"vocab_lab.py",str(p),"--filter-audit",str(p)],capture_output=True).returncode,0)
