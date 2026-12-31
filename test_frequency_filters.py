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

    def test_independent_skill_thresholds(self):
        rows=[{"word":"book","frequency":4,"reading_frequency":3,"listening_frequency":1},
              {"word":"park","frequency":4,"reading_frequency":1,"listening_frequency":3},
              {"word":"school","frequency":4,"reading_frequency":2,"listening_frequency":2}]
        self.assertEqual([x["word"] for x in filter_rows(rows,min_reading=2,min_listening=2)],["school"])
        self.assertEqual([x["word"] for x in filter_rows(rows,min_listening=3)],["park"])

    def test_source_count_threshold_not_occurrence_count(self):
        rows=[{"word":"book","frequency":10,"source_count":1},{"word":"park","frequency":3,"source_count":3}]
        self.assertEqual([r["word"] for r in filter_rows(rows,min_sources=2)],["park"])
        self.assertEqual(filter_rows(rows,min_frequency=4,min_sources=2),[])

    def test_top_count_deterministic_after_threshold(self):
        rows=[{"word":"z","frequency":2},{"word":"a","frequency":2},
              {"word":"b","frequency":3},{"word":"c","frequency":1}]
        self.assertEqual([r["word"] for r in filter_rows(rows,min_frequency=2,top=2)],["b","a"])
        self.assertEqual(filter_rows(rows,top=0),[])
        self.assertEqual([r["word"] for r in rows],["z","a","b","c"])
