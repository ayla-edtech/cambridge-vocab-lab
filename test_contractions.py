import unittest
from contractions import expansion_candidates


class ContractionTests(unittest.TestCase):
    def test_common_negatives(self):
        for word, expansion in {"isn’t": "is not", "DON'T": "do not", "won't": "will not",
                                "can't": "cannot", "haven't": "have not"}.items():
            self.assertEqual(expansion_candidates(word), (expansion,))
        self.assertEqual(expansion_candidates("cannot"), ())
        self.assertEqual(expansion_candidates("James'"), ())

    def test_subject_and_auxiliary(self):
        for word, expansion in {"I’m": "i am", "WE’RE": "we are", "they'll": "they will",
                                "you've": "you have", "let's": "let us"}.items():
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
