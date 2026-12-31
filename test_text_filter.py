import unittest
from text_filter import filter_text


class TextFilterTests(unittest.TestCase):
    def test_standalone_numbers_only_and_offsets(self):
        text = "1.\nI have 2 books.\n(12)\n3)\nNext question\n"
        clean, excluded = filter_text(text)
        self.assertEqual([r.line for r in excluded], [1,3,4])
        self.assertEqual([r.original for r in excluded], ["1.","(12)","3)"])
        self.assertEqual(len(clean),len(text))
        self.assertIn("I have 2 books.",clean)
        self.assertEqual(clean.index("Next question"),text.index("Next question"))
