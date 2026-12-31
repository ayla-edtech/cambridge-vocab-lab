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

    def test_skill_chart_uses_shared_scale(self):
        from visualization import skill_chart
        chart=skill_chart([{"word":"book","frequency":3,"reading_frequency":2,"listening_frequency":1}])
        self.assertIn('width="480.00"',chart)
        self.assertIn('width="240.00"',chart)
        self.assertIn("阅读",chart)
        self.assertIn("听力",chart)
        self.assertIn("没有已分类数据",skill_chart([{"word":"a","frequency":1}]))
