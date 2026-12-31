import unittest
import tempfile
from pathlib import Path
from relative_frequency import document_totals


class RelativeFrequencyTests(unittest.TestCase):
    def test_document_denominators_deduplicated(self):
        with tempfile.TemporaryDirectory() as root:
            a,b=Path(root)/"a.txt",Path(root)/"b.txt"
            a.write_text("A part-time job.",encoding="utf-8")
            b.write_text("A book.",encoding="utf-8")
            rows=document_totals(reading=[a,a],listening=[b],hyphen_mode="merge")
            self.assertEqual(rows,[{"source":"a.txt","skill":"reading","token_count":3},
                                   {"source":"b.txt","skill":"listening","token_count":2}])
            self.assertEqual(document_totals(reading=[a])[0]["token_count"],4)
