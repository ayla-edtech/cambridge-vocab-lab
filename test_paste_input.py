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
