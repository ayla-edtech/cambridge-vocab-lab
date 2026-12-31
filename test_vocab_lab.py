import csv
import subprocess
import sys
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
            self.assertEqual(rows[0], {"word": "a", "frequency": 3, "reading_frequency": 0, "listening_frequency": 0, "source_count": 2, "sources": "listening.txt;reading.txt"})
            self.assertEqual([r["word"] for r in rows[:3]], ["a", "lake", "path"])

    def test_csv_header_and_unicode(self):
        with tempfile.TemporaryDirectory() as root:
            output = Path(root) / "result.csv"
            rows = [{"word": "school", "frequency": 3, "reading_frequency": 1, "listening_frequency": 2, "source_count": 1, "sources": "示例.txt"}]
            write_csv(rows, output)
            with output.open(encoding="utf-8-sig", newline="") as file:
                row = next(csv.DictReader(file))
                self.assertEqual(row["sources"], "示例.txt")
                self.assertEqual((row["reading_frequency"], row["listening_frequency"]), ("1", "2"))

    def test_classified_counts_and_multiple_files(self):
        with tempfile.TemporaryDirectory() as root:
            r1 = Path(root) / "reading1.txt"
            r2 = Path(root) / "reading2.txt"
            l1 = Path(root) / "listening.txt"
            r1.write_text("A museum and a park.", encoding="utf-8")
            r2.write_text("A museum.", encoding="utf-8")
            l1.write_text("A school and a park.", encoding="utf-8")
            rows = {row["word"]: row for row in analyze(reading=[r1, r2], listening=[l1])}
            self.assertEqual((rows["museum"]["reading_frequency"], rows["museum"]["listening_frequency"]), (2, 0))
            self.assertEqual((rows["school"]["reading_frequency"], rows["school"]["listening_frequency"]), (0, 1))
            self.assertEqual((rows["park"]["reading_frequency"], rows["park"]["listening_frequency"]), (1, 1))
            self.assertEqual(rows["a"]["source_count"], 3)
            for row in rows.values():
                self.assertEqual(row["frequency"], row["reading_frequency"] + row["listening_frequency"])

    def test_duplicate_input_and_conflicting_classification(self):
        with tempfile.TemporaryDirectory() as root:
            path = Path(root) / "text.txt"
            path.write_text("school", encoding="utf-8")
            self.assertEqual(analyze(reading=[path, path])[0]["frequency"], 1)
            with self.assertRaisesRegex(ValueError, "both reading and listening"):
                analyze(reading=[path], listening=[path])
            with self.assertRaisesRegex(ValueError, "not both"):
                analyze([path], reading=[path])

    def test_distinct_files_with_same_name(self):
        with tempfile.TemporaryDirectory() as root:
            a = Path(root) / "a" / "text.txt"
            b = Path(root) / "b" / "text.txt"
            a.parent.mkdir()
            b.parent.mkdir()
            for path in (a, b):
                path.write_text("school", encoding="utf-8")
            row = analyze(reading=[a], listening=[b])[0]
            self.assertEqual(row["source_count"], 2)

    def test_cli_classified_mode_and_legacy_mode(self):
        with tempfile.TemporaryDirectory() as root:
            output = Path(root) / "out.csv"
            program = Path(__file__).with_name("vocab_lab.py")
            examples = program.parent / "examples"
            reading = examples / "reading.txt"
            listening = examples / "listening.txt"
            subprocess.run([sys.executable, str(program), "--reading", str(reading), "--listening", str(listening),
                            "-o", str(output)], check=True, capture_output=True)
            with output.open(encoding="utf-8-sig", newline="") as file:
                rows = {row["word"]: row for row in csv.DictReader(file)}
            self.assertEqual((rows["museum"]["reading_frequency"], rows["museum"]["listening_frequency"]), ("2", "0"))
            self.assertEqual((rows["school"]["reading_frequency"], rows["school"]["listening_frequency"]), ("0", "2"))
            self.assertEqual((rows["saturday"]["reading_frequency"], rows["saturday"]["listening_frequency"]), ("1", "1"))
            subprocess.run([sys.executable, str(program), str(reading), str(listening), "-o", str(output)],
                           check=True, capture_output=True)
            with output.open(encoding="utf-8-sig", newline="") as file:
                rows = {row["word"]: row for row in csv.DictReader(file)}
            self.assertEqual((rows["museum"]["frequency"], rows["museum"]["reading_frequency"]), ("2", "0"))

    def test_empty_text(self):
        self.assertEqual(tokenize("123!?"), [])


if __name__ == "__main__":
    unittest.main()
