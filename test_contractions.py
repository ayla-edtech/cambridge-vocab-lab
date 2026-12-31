import unittest
from contractions import expansion_candidates


class ContractionTests(unittest.TestCase):
    def test_common_negatives(self):
        for word, expansion in {"isn’t": "is not", "DON'T": "do not", "won't": "will not",
                                "can't": "cannot", "haven't": "have not"}.items():
            self.assertEqual(expansion_candidates(word), (expansion,))
        self.assertEqual(expansion_candidates("cannot"), ())
        self.assertEqual(expansion_candidates("James'"), ())
