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
