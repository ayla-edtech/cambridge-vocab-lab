import csv
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


class PasteInputTests(unittest.TestCase):
    def test_paste_cli_uses_standard_frequency(self):
        with tempfile.TemporaryDirectory() as root:
            out=Path(root)/"out.csv"
            subprocess.run([sys.executable,"vocab_lab.py","--paste","-o",str(out)],
                           input="A book. A park.",text=True,check=True,capture_output=True)
            with out.open(encoding="utf-8-sig",newline="") as f:
                rows={r["word"]:r for r in csv.DictReader(f)}
            self.assertEqual(rows["a"]["frequency"],"2")
            self.assertEqual(rows["a"]["sources"],"pasted.txt")

    def test_reading_and_listening_paste_separate_blocks(self):
        with tempfile.TemporaryDirectory() as root:
            out=Path(root)/"out.csv"
            subprocess.run([sys.executable,"vocab_lab.py","--paste-reading","--paste-listening","-o",str(out)],
                           input="A book.\n::END::\nA school.\n::END::\n",text=True,check=True,capture_output=True)
            with out.open(encoding="utf-8-sig",newline="") as f:
                rows={r["word"]:r for r in csv.DictReader(f)}
            self.assertEqual((rows["a"]["reading_frequency"],rows["a"]["listening_frequency"]),("1","1"))
            self.assertEqual(rows["book"]["listening_frequency"],"0")

    def test_named_pastes_preserve_distinct_sources(self):
        with tempfile.TemporaryDirectory() as root:
            out=Path(root)/"out.csv"
            subprocess.run([sys.executable,"vocab_lab.py","--paste-named","reading:练习一","--paste-named","reading:练习二","-o",str(out)],
                           input="A book.\n::END::\nA park.\n::END::\n",text=True,check=True,capture_output=True)
            with out.open(encoding="utf-8-sig",newline="") as f:
                rows={r["word"]:r for r in csv.DictReader(f)}
            self.assertEqual(rows["a"]["source_count"],"2")
            self.assertEqual(set(rows["a"]["sources"].split(";")),{"练习一.txt","练习二.txt"})
