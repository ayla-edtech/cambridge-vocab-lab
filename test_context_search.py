import unittest
from context_search import split_sentences


class ContextSearchTests(unittest.TestCase):
    def test_duplicate_filename_sources_stay_distinct(self):
        import tempfile
        from pathlib import Path
        from context_search import search_context
        with tempfile.TemporaryDirectory() as root:
            p=Path(root)/"a"/"same.txt"
            q=Path(root)/"b"/"same.txt"
            for f in (p,q):
                f.parent.mkdir()
                f.write_text("Walk.",encoding="utf-8")
            rows=search_context("walk",[p,q])
            self.assertEqual([r["source"] for r in rows],["same.txt [1]","same.txt [2]"])


    def test_ambiguous_direct_query_respects_confirmed_only(self):
        import tempfile
        from pathlib import Path
        from context_search import search_context
        with tempfile.TemporaryDirectory() as root:
            p=Path(root)/"test.txt"
            p.write_text("Saw it.",encoding="utf-8")
            self.assertEqual(search_context("saw",[p])[0]["match_status"],"ambiguous")
            self.assertEqual(search_context("saw",[p],include_ambiguous=False),[])


    def test_highlight_rejects_wrong_but_in_range_offset(self):
        from context_search import highlight_context
        with self.assertRaisesRegex(ValueError,"不匹配"):
            highlight_context({"sentence":"walk then run", "sentence_start":0, "start":10,"end":13,"word_form":"walk"})


    def test_file_context_keeps_crlf_offsets(self):
        import tempfile
        from pathlib import Path
        from context_search import search_context
        with tempfile.TemporaryDirectory() as root:
            path=Path(root)/"example.txt"
            text="First.\r\nWe walked."
            path.write_bytes(text.encode("utf-8"))
            row=search_context("walk",[path])[0]
            self.assertEqual(text[row["start"]:row["end"]],"walked")


    def test_mixed_line_endings_and_chinese_punctuation(self):
        text="Hello!\r\nNext.\rThird。 Fourth！"
        rows=split_sentences(text)
        self.assertEqual([r.text for r in rows],["Hello!","Next.","Third。","Fourth！"])
        self.assertEqual([r.line for r in rows],[1,2,3,3])
        self.assertEqual([text[r.start:r.end] for r in rows],[r.text for r in rows])


    def test_sentences_keep_offsets_and_line_numbers(self):
        text = "  Dr. Green paid 2.50.  Where?\nI know!\n\nNext line"
        rows = split_sentences(text)
        self.assertEqual([r.text for r in rows], ["Dr. Green paid 2.50.", "Where?", "I know!", "Next line"])
        self.assertEqual([r.line for r in rows], [1, 1, 2, 4])
        self.assertEqual([r.index for r in rows], [1, 2, 3, 4])
        for r in rows:
            self.assertEqual(text[r.start:r.end], r.text)

    def test_empty_and_quoted_sentence(self):
        self.assertEqual(split_sentences(" \n\n"), [])
        self.assertEqual([r.text for r in split_sentences('She said "Go!" He left.')], ['She said "Go!"', 'He left.'])

    def test_search_context_only_observed_forms(self):
        import tempfile
        from pathlib import Path
        from context_search import search_context
        with tempfile.TemporaryDirectory() as root:
            p = Path(root) / "reading.txt"
            text = "We walked home.\nThey WALK to school. Walkers arrived."
            p.write_text(text, encoding="utf-8")
            matches = search_context("walked", reading=[p])
            self.assertEqual([r["word_form"] for r in matches], ["walked", "walk"])
            self.assertEqual([r["sentence"] for r in matches], ["We walked home.", "They WALK to school."])
            self.assertEqual([r["line"] for r in matches], [1, 2])
            self.assertEqual([text[r["start"]:r["end"]] for r in matches], ["walked", "WALK"])
            self.assertEqual(matches[0]["skill"], "reading")

    def test_highlight_preserves_case_and_repeated_occurrences(self):
        import tempfile
        from pathlib import Path
        from context_search import search_context, highlight_context
        with tempfile.TemporaryDirectory() as root:
            p = Path(root) / "text.txt"
            p.write_text("Walk, then walk!", encoding="utf-8")
            rows = search_context("walk", [p])
            self.assertEqual(rows[0]["highlighted_sentence"], "【Walk】, then walk!")
            self.assertEqual(rows[1]["highlighted_sentence"], "Walk, then 【walk】!")
            self.assertEqual(highlight_context(rows[1], "[", "]"), "Walk, then [walk]!")
            self.assertEqual(rows[0]["sentence"], "Walk, then walk!")

    def test_filter_skill_and_ambiguous_candidates(self):
        import tempfile
        from pathlib import Path
        from context_search import search_context
        with tempfile.TemporaryDirectory() as root:
            r, l = Path(root) / "reading.txt", Path(root) / "listening.txt"
            r.write_text("I saw a bird. I see it.", encoding="utf-8")
            l.write_text("She sees a lake.", encoding="utf-8")
            rows = search_context("see", reading=[r], listening=[l], skills=["reading"], include_ambiguous=False)
            self.assertEqual([(x["word_form"], x["skill"]) for x in rows], [("see", "reading")])
            rows = search_context("see", reading=[r], listening=[l], skills=["listening"])
            self.assertEqual([x["word_form"] for x in rows], ["sees"])
            self.assertEqual({x["match_status"] for x in search_context("see", reading=[r])}, {"base", "ambiguous"})

    def test_context_csv_export_from_cli(self):
        import csv, subprocess, sys, tempfile
        from pathlib import Path
        with tempfile.TemporaryDirectory() as root:
            p, output = Path(root) / "reading.txt", Path(root) / "context.csv"
            p.write_text("We saw it. I see the bus.", encoding="utf-8")
            subprocess.run([sys.executable, "vocab_lab.py", "--reading", str(p), "--context", "see",
                            "--context-confirmed-only", "-o", str(output)], check=True, capture_output=True)
            with output.open(encoding="utf-8-sig", newline="") as f:
                rows = list(csv.DictReader(f))
            self.assertEqual(len(rows), 1)
            self.assertEqual(rows[0]["highlighted_sentence"], "I 【see】 the bus.")
            self.assertEqual(rows[0]["source"], "reading.txt")
            subprocess.run([sys.executable, "vocab_lab.py", str(p), "--context", "zzz",
                            "-o", str(output)], check=True, capture_output=True)
            with output.open(encoding="utf-8-sig", newline="") as f:
                reader = csv.DictReader(f)
                self.assertIn("sentence", reader.fieldnames)
                self.assertEqual(list(reader), [])
