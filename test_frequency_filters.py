import unittest
from frequency_filters import filter_rows


class FrequencyFilterTests(unittest.TestCase):
    def test_duplicate_json_filter_keys_are_not_silently_overwritten(self):
        from frequency_filters import load_filter_config
        import tempfile
        from pathlib import Path
        with tempfile.TemporaryDirectory() as root:
            path=Path(root)/"filter.json"
            path.write_text('{"top":10,"top":20}',encoding="utf-8")
            with self.assertRaisesRegex(ValueError,"重复"):
                load_filter_config(path)


    def test_invalid_top_rejected_before_iterating_rows(self):
        def unread():
            raise AssertionError("invalid request should not read input")
            yield
        with self.assertRaises(ValueError):
            filter_rows(unread(),top=-1)


    def test_source_filter_accepts_csv_count_field(self):
        rows=[{"word":"book","frequency":"8","source_count":"3"}]
        self.assertEqual(filter_rows(rows,min_sources=3),rows)
        self.assertEqual(filter_rows(rows,min_sources=4),[])


    def test_skill_threshold_accepts_csv_count_fields(self):
        rows=[{"word":"book","frequency":"4","reading_frequency":"3","listening_frequency":"1"}]
        self.assertEqual(filter_rows(rows,min_reading=2,min_listening=1),rows)
        self.assertEqual(filter_rows(rows,min_listening=2),[])


    def test_frequency_filter_accepts_exported_csv_counts(self):
        rows=[{"word":"book","frequency":"10"},{"word":"park","frequency":"2"}]
        self.assertEqual([r["word"] for r in filter_rows(rows,min_frequency=3,top=1)],["book"])
        self.assertEqual(rows[0]["frequency"],"10")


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

    def test_save_reload_configuration_and_raw_counts(self):
        import csv,subprocess,sys,tempfile
        from pathlib import Path
        from frequency_filters import load_filter_config
        with tempfile.TemporaryDirectory() as root:
            p,config,out,other=[Path(root)/f for f in ("text.txt","filter.json","out.csv","other.csv")]
            p.write_text("book book park park park a a",encoding="utf-8")
            cmd=[sys.executable,"vocab_lab.py",str(p)]
            subprocess.run(cmd+["--min-frequency","2","--top","1","--hide-words","a","--save-filter",str(config),"-o",str(out)],check=True,capture_output=True)
            self.assertEqual(load_filter_config(config)["top"],1)
            self.assertEqual(load_filter_config(config)["hidden_words"],"a")
            subprocess.run(cmd+["--filter-config",str(config),"-o",str(other)],check=True,capture_output=True)
            self.assertEqual(out.read_bytes(),other.read_bytes())
            with out.open(encoding="utf-8-sig",newline="") as f:
                self.assertEqual([r["word"] for r in csv.DictReader(f)],["park"])
            with out.with_name("out_raw.csv").open(encoding="utf-8-sig",newline="") as f:
                self.assertEqual(len(list(csv.DictReader(f))),3)
