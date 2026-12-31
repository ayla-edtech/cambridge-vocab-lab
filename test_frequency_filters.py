import unittest
from frequency_filters import filter_rows


class FrequencyFilterTests(unittest.TestCase):
    def test_frequency_threshold_inclusive_and_raw_unchanged(self):
        rows=[{"word":"a","frequency":3},{"word":"book","frequency":2},{"word":"park","frequency":1}]
        self.assertEqual([r["word"] for r in filter_rows(rows,min_frequency=2)],["a","book"])
        self.assertEqual(len(rows),3)
        self.assertEqual(filter_rows(rows,min_frequency=4),[])
        for value in (-1,1.5,True):
            with self.assertRaises(ValueError):
                filter_rows(rows,min_frequency=value)
