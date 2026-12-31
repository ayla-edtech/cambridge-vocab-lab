import unittest
from contractions import expansion_candidates


class ContractionTests(unittest.TestCase):
    def test_unclassified_frequency_is_visible(self):
        import tempfile
        from pathlib import Path
        from contractions import contraction_frequency
        with tempfile.TemporaryDirectory() as root:
            p=Path(root)/"sample.txt"
            p.write_text("I'm here. I'm ready.",encoding="utf-8")
            row=contraction_frequency([p])[0]
            self.assertEqual(row["unclassified_frequency"],2)
            self.assertEqual(row["frequency"],2)


    def test_crlf_original_offsets(self):
        import tempfile
        from pathlib import Path
        from contractions import contraction_occurrences
        with tempfile.TemporaryDirectory() as root:
            p=Path(root)/"sample.txt"
            text="First.\r\nShe’s here."
            p.write_bytes(text.encode("utf-8"))
            row=contraction_occurrences([p])[0]
            self.assertEqual(text[row["start"]:row["end"]],"She’s")


    def test_informal_aint_does_not_guess_expansion(self):
        from contractions import contraction_status
        self.assertEqual(contraction_status("ain’t"),"ambiguous")
        self.assertIn("am not",expansion_candidates("ain’t"))
        self.assertIn("have not",expansion_candidates("ain’t"))


    def test_common_negatives(self):
        for word, expansion in {"isn’t": "is not", "DON'T": "do not", "won't": "will not",
                                "can't": "cannot", "haven't": "have not", "oughtn't": "ought not", "daren't": "dare not"}.items():
            self.assertEqual(expansion_candidates(word), (expansion,))
        self.assertEqual(expansion_candidates("cannot"), ())
        self.assertEqual(expansion_candidates("James'"), ())

    def test_subject_and_auxiliary(self):
        for word, expansion in {"I’m": "i am", "WE’RE": "we are", "they'll": "they will",
                                "you've": "you have", "let's": "let us", "there'll":"there will", "who'll":"who will"}.items():
            self.assertEqual(expansion_candidates(word), (expansion,))
        self.assertEqual(expansion_candidates("cat's"), ())

    def test_ambiguous_forms_are_not_guessed(self):
        from contractions import contraction_status
        self.assertEqual(expansion_candidates("She’s"), ("she is", "she has"))
        self.assertEqual(expansion_candidates("I'd"), ("i would", "i had"))
        self.assertEqual(contraction_status("she's"), "ambiguous")
        self.assertEqual(contraction_status("don't"), "known")
        self.assertEqual(contraction_status("James's"), "unlisted")

    def test_preserve_original_spelling_and_context(self):
        import tempfile
        from pathlib import Path
        from contractions import contraction_occurrences
        with tempfile.TemporaryDirectory() as root:
            p = Path(root) / "listening.txt"
            original = "She’s here. I’m happy. Sam's bag is new."
            p.write_text(original, encoding="utf-8")
            rows = contraction_occurrences(listening=[p])
            self.assertEqual([r["original"] for r in rows], ["She’s", "I’m"])
            self.assertEqual(rows[0]["candidates"], "she is | she has")
            self.assertEqual(rows[0]["status"], "ambiguous")
            self.assertEqual(rows[1]["skill"], "listening")
            self.assertEqual(original[rows[0]["start"]:rows[0]["end"]], "She’s")

    def test_frequency_and_context_exports(self):
        import csv, subprocess, sys, tempfile
        from pathlib import Path
        from contractions import contraction_frequency
        with tempfile.TemporaryDirectory() as root:
            r, l, out = [Path(root) / name for name in ("read.txt", "listen.txt", "out.csv")]
            r.write_text("We can't stay. She’s here.", encoding="utf-8")
            l.write_text("I can’t go.", encoding="utf-8")
            counts = {x["word_form"]: x for x in contraction_frequency(reading=[r], listening=[l])}
            self.assertEqual(counts["can't"]["frequency"], 2)
            self.assertEqual(counts["can't"]["reading_frequency"], 1)
            self.assertEqual(counts["she's"]["frequency"], 1)
            for mode, expected in [("--contractions", "frequency"), ("--contraction-context", "sentence")]:
                subprocess.run([sys.executable, "vocab_lab.py", "--reading", str(r), "--listening",
                                str(l), mode, "-o", str(out)], check=True, capture_output=True)
                with out.open(encoding="utf-8-sig", newline="") as f:
                    reader = csv.DictReader(f)
                    self.assertIn(expected, reader.fieldnames)
                    self.assertTrue(list(reader))
