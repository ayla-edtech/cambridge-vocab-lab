import unittest
from learning_targets import TARGETS,parse_targets


class LearningTargetTests(unittest.TestCase):
    def test_supported_targets_are_independent(self):
        self.assertEqual(TARGETS["recognition"],"认读")
        self.assertEqual(TARGETS["listening"],"听辨")
        self.assertEqual(parse_targets("recognition, listening recognition"),("listening","recognition"))
        self.assertEqual(parse_targets("production"),("production",))
        with self.assertRaises(ValueError):
            parse_targets("unknown")

    def test_base_word_targets(self):
        from learning_targets import load_targets,target_for_word
        rows=load_targets("learning_targets_example.csv")
        self.assertEqual(target_for_word("MUSEUM",rows),("listening","recognition"))
        self.assertEqual(target_for_word("explore",rows),("recognition",))
        self.assertEqual(target_for_word("unknown",rows),())

    def test_specific_form_pos_and_sense(self):
        from learning_targets import load_targets,target_for_word
        rows=load_targets("learning_targets_detailed_example.csv")
        self.assertEqual(target_for_word("book",rows),("recognition",))
        self.assertEqual(target_for_word("book",rows,pos="verb",sense="预订"),("production","recognition"))
        self.assertEqual(target_for_word("book",rows,form="books",pos="noun",sense="书籍"),("recognition","spelling"))
        self.assertEqual(target_for_word("book",rows,pos="noun",sense="书籍"),("recognition",))

    def test_learning_stage_differentiation(self):
        from learning_targets import load_targets,target_for_word
        rows=load_targets("learning_targets_stage_example.csv")
        self.assertEqual(target_for_word("visit",rows,stage="foundation"),("listening","recognition"))
        self.assertEqual(target_for_word("visit",rows,stage="exam_prep"),("production","recognition","spelling"))
        self.assertEqual(target_for_word("visit",rows),("recognition",))
        with self.assertRaises(ValueError):
            target_for_word("visit",rows,stage="unknown")
