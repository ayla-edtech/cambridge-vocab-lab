import csv
import unittest
from pathlib import Path
from custom_lexicon import Family, FIELDS


class CustomLexiconTests(unittest.TestCase):
    def test_example_schema(self):
        with Path("custom_families_example.csv").open(encoding="utf-8", newline="") as source:
            reader = csv.DictReader(source)
            self.assertEqual(tuple(reader.fieldnames), FIELDS)
            self.assertEqual(next(map(Family.from_row, reader)), Family("camp", ("camps", "camped", "camping")))

    def test_row_normalization(self):
        self.assertEqual(Family.from_row({"lemma": " CAMP ", "forms": "CAMPS camped camps"}), Family("camp", ("camps", "camped")))

    def test_invalid_entries(self):
        for row in ({"lemma": "camp site", "forms": "camps"}, {"lemma": "camp", "forms": ""}, {"lemma": "camp", "forms": "camp"}, {"lemma":"camp", "forms":"camp3"}):
            with self.subTest(row=row), self.assertRaises(ValueError):
                Family.from_row(row)

    def test_import_and_line_diagnostics(self):
        import tempfile
        from custom_lexicon import load_families
        with tempfile.TemporaryDirectory() as root:
            p = Path(root) / "families.csv"
            p.write_text("lemma,forms\ncamp,camps camped\nknit,knitted\n", encoding="utf-8-sig")
            self.assertEqual(load_families(p)[1], Family("knit", ("knitted",)))
            p.write_text("lemma,forms\ncamp,camps\ncamp,camped\n", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "第 3 行"):
                load_families(p)
            p.write_text("word,forms\ncamp,camps\n", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "表头"):
                load_families(p)
