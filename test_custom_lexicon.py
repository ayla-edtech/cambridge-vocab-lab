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
