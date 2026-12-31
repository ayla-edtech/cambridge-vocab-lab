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
