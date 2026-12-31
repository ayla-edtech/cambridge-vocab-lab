import unittest
from visualization import frequency_chart,bar_chart


class VisualizationTests(unittest.TestCase):
    def test_frequency_chart_sorted_and_escaped(self):
        rows=[{"word":"park","frequency":2},{"word":"book","frequency":3},{"word":"<script>","frequency":1}]
        chart=frequency_chart(rows)
        self.assertTrue(chart.startswith("<svg"))
        self.assertLess(chart.index("book"),chart.index("park"))
        self.assertIn("&lt;script&gt;",chart)
        self.assertNotIn("<script>",chart)
        self.assertEqual(frequency_chart([],top=3),"<p>常见词出现次数：没有数据。</p>")
        with self.assertRaises(ValueError):
            bar_chart("bad",[("x",-1)])
