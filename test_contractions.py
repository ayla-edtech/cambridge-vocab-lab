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
