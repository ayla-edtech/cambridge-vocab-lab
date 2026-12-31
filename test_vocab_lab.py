import csv
import tempfile
import unittest
from pathlib import Path

from vocab_lab import analyze, tokenize, write_csv


class VocabularyTests(unittest.TestCase):
    def test_normalizes_case_and_curly_apostrophes(self):
        self.assertEqual(tokenize("We’re ready. WE'RE ready!"), ["we're", "ready", "we're", "ready"])

    def test_totals_and_source_counts(self):
        with tempfile.TemporaryDirectory() as root:
            a = Path(root) / "reading.txt"
            b = Path(root) / "listening.txt"
            a.write_text("A lake, a path.", encoding="utf-8")
            b.write_text("A path by the lake.", encoding="utf-8")
            rows = analyze([a, b])
            self.assertEqual(rows[0], {"word": "a", "frequency": 3, "source_count": 2, "sources": "listening.txt;reading.txt"})
            self.assertEqual([r["word"] for r in rows[:3]], ["a", "lake", "path"])

    def test_csv_header_and_unicode(self):
        with tempfile.TemporaryDirectory() as root:
            output = Path(root) / "result.csv"
            rows = [{"word": "school", "frequency": 3, "source_count": 1, "sources": "示例.txt"}]
            write_csv(rows, output)
            with output.open(encoding="utf-8-sig", newline="") as file:
                self.assertEqual(next(csv.DictReader(file))["sources"], "示例.txt")

    def test_empty_text(self):
        self.assertEqual(tokenize("123!?"), [])


if __name__ == "__main__":
    unittest.main()
