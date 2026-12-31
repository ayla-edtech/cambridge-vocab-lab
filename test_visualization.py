import unittest
from visualization import frequency_chart,bar_chart


class VisualizationTests(unittest.TestCase):
    def test_offline_report_blocks_external_resources(self):
        from visualization import combined_report
        self.assertIn("default-src 'none'",combined_report([]))


    def test_zero_token_level_chart_is_empty_instead_of_error(self):
        from visualization import coverage_chart
        self.assertIn("没有语料数据",coverage_chart([{"word":"book","frequency":0}],[]))


    def test_word_form_chart_rejects_duplicate_spelling(self):
        from visualization import word_form_chart
        with self.assertRaisesRegex(ValueError,"多次"):
            word_form_chart({"word":"walk","frequency":3,"word_forms":"walk:1;walk:2"})


    def test_skill_chart_missing_column_defaults_to_zero(self):
        from visualization import skill_chart
        chart=skill_chart([{"word":"book","frequency":3,"reading_frequency":3}])
        self.assertIn('width="480.00"',chart)
        self.assertIn('width="0.00"',chart)
        with self.assertRaises(ValueError):
            skill_chart([{"word":"book","frequency":3,"reading_frequency":-1}])


    def test_chart_rejects_nonfinite_and_boolean_data(self):
        for value in (float("nan"),float("inf"),True):
            with self.assertRaises(ValueError):
                bar_chart("bad",[("word",value)])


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

    def test_word_form_chart_matches_total(self):
        from visualization import word_form_chart
        chart=word_form_chart({"word":"walk","frequency":4,"word_forms":"walk:1;walked:3"})
        self.assertIn("walk 的实际词形",chart)
        self.assertLess(chart.index("walked"),chart.rindex("walk"))
        self.assertIn('width="480.00"',chart)
        with self.assertRaises(ValueError):
            word_form_chart({"word":"walk","frequency":4,"word_forms":"walk:1"})

    def test_level_coverage_labels_and_overlap_note(self):
        from visualization import coverage_chart
        from level_annotations import LevelAnnotation
        chart=coverage_chart([{"word":"book","frequency":1}],
                             [LevelAnnotation("book","A2","书","教师"),LevelAnnotation("book","B1","预订","教师")])
        self.assertIn("100.0%",chart)
        self.assertIn("未标注",chart)
        self.assertIn("不能相加",chart)
        self.assertIn("没有语料数据",coverage_chart([],[]))

    def test_offline_html_cli_includes_all_sections(self):
        import tempfile,subprocess,sys
        from pathlib import Path
        with tempfile.TemporaryDirectory() as root:
            p,out=Path(root)/"text.txt",Path(root)/"report.html"
            p.write_text("visit visited museum",encoding="utf-8")
            subprocess.run([sys.executable,"vocab_lab.py","--reading",str(p),"--lemmatize","--visual-report",
                            "--visual-level-list","level_annotations_example.csv","-o",str(out)],check=True,capture_output=True)
            html=out.read_text(encoding="utf-8")
            for section in ("高频词","阅读与听力","词形分布","词汇级别覆盖","visited"):
                self.assertIn(section,html)
            self.assertNotIn("<script",html)
            self.assertNotIn("http://",html.replace("http://www.w3.org/2000/svg",""))
