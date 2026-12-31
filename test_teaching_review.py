import csv
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from teaching_review import filter_frequency, parse_hidden_words


class TeachingReviewTests(unittest.TestCase):
    def test_hide_words_preserves_complete_rows(self):
        raw = [{"word":"a","frequency":3},{"word":"of","frequency":2},{"word":"book","frequency":1}]
        selected = filter_frequency(raw, parse_hidden_words(" A, OF ; a"))
        self.assertEqual(selected,[{"word":"book","frequency":1}])
        self.assertEqual(raw[0]["frequency"],3)
        self.assertEqual(len(raw),3)
        selected[0]["frequency"]=10
        self.assertEqual(raw[2]["frequency"],1)

    def test_raw_output_and_filtered_frequency(self):
        with tempfile.TemporaryDirectory() as root:
            p,out=Path(root)/"sample.txt",Path(root)/"freq.csv"
            p.write_text("A book, an apple, a cup of tea.",encoding="utf-8")
            subprocess.run([sys.executable,"vocab_lab.py",str(p),"--hide-words","a,AN,of","-o",str(out)],check=True,capture_output=True)
            def rows(path):
                with path.open(encoding="utf-8-sig",newline="") as f:
                    return {r["word"]:r for r in csv.DictReader(f)}
            self.assertNotIn("a",rows(out))
            self.assertEqual(rows(out.with_name("freq_raw.csv"))["a"]["frequency"],"2")
            self.assertIn("of",rows(out.with_name("freq_raw.csv")))

    def test_protected_forms_never_lost_from_priority_table(self):
        from teaching_review import protected_frequency
        with tempfile.TemporaryDirectory() as root:
            p,out=Path(root)/"text.txt",Path(root)/"frequency.csv"
            p.write_text("A bag, an apple, the colour of a bag.",encoding="utf-8")
            subprocess.run([sys.executable,"vocab_lab.py",str(p),"--hide-words","a,an,of,the","-o",str(out)],check=True,capture_output=True)
            with out.with_name("frequency_priority.csv").open(encoding="utf-8-sig",newline="") as f:
                rows={r["word"]:r for r in csv.DictReader(f)}
            self.assertEqual(set(rows),{"a","an","of"})
            self.assertEqual(rows["a"]["frequency"],"2")
            self.assertIn("KET",rows["an"]["teaching_level"])
            self.assertIn("PET",rows["of"]["teaching_level"])
            self.assertEqual(protected_frequency([]),[])

    def test_article_review_preserves_real_context_and_sound_examples(self):
        from teaching_review import article_review
        with tempfile.TemporaryDirectory() as root:
            p=Path(root)/"reading.txt"
            p.write_text("An hour, a university, an apple and a useful tool. A: answer. An FBI agent.",encoding="utf-8")
            rows=article_review(reading=[p])
            self.assertEqual([r["phrase"] for r in rows],["An hour","a university","an apple","a useful","An FBI"])
            self.assertEqual([r["suggested_article"] for r in rows],["an","a","an","a","an"])
            self.assertIn("提示",rows[2]["note"])
            self.assertEqual(rows[0]["skill"],"reading")
            self.assertEqual(rows[0]["sentence"],"An hour, a university, an apple and a useful tool.")
