import unittest
from context_search import split_sentences


class ContextSearchTests(unittest.TestCase):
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
