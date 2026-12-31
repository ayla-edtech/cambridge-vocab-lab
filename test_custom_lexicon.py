import csv
import unittest
from pathlib import Path
from custom_lexicon import Family, FIELDS


class CustomLexiconTests(unittest.TestCase):
    def test_export_validates_before_overwriting(self):
        import tempfile
        from custom_lexicon import export_families
        with tempfile.TemporaryDirectory() as root:
            path=Path(root)/"families.csv"
            path.write_text("existing",encoding="utf-8")
            with self.assertRaises(ValueError):
                export_families([Family("camp",("camped",)),Family("camp",("camps",))],path)
            self.assertEqual(path.read_text(),"existing")


    def test_ambiguous_form_as_custom_base_requires_confirmation(self):
        from custom_lexicon import CustomLexicon
        with self.assertRaisesRegex(ValueError,"saw"):
            CustomLexicon([Family("saw", ("sawed",))])


    def test_overridden_base_not_returned_by_old_family(self):
        from custom_lexicon import CustomLexicon
        lexicon=CustomLexicon([Family("saw", ("saws", "sawed"))],allow_overrides=True)
        self.assertNotIn("saw", lexicon.known_forms("see"))
        self.assertIn("saw", lexicon.known_forms("saw"))


    def test_error_uses_physical_line_after_blank_and_multiline(self):
        import tempfile
        from custom_lexicon import load_families
        with tempfile.TemporaryDirectory() as root:
            path=Path(root)/"families.csv"
            path.write_text('lemma,forms\n\ncamp,"camps\ncamped"\ninvalid word,form\n',encoding="utf-8")
            with self.assertRaisesRegex(ValueError,"第 5 行"):
                load_families(path)


    def test_curly_apostrophe_is_normalized(self):
        self.assertEqual(Family.from_row({"lemma":"do", "forms":"DON’T"}), Family("do", ("don't",)))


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

    def test_custom_families_in_analysis_and_search(self):
        import tempfile
        from custom_lexicon import CustomLexicon
        from vocab_lab import analyze, search_forms, coverage_report
        lexicon = CustomLexicon([Family("knit", ("knits", "knitted", "knitting")), Family("mend", ("mended",))])
        with tempfile.TemporaryDirectory() as root:
            p = Path(root) / "text.txt"
            p.write_text("knit knitted knitting mended walked", encoding="utf-8")
            rows = {r["word"]: r for r in analyze([p], lemmatize=True, lexicon=lexicon)}
            self.assertEqual(rows["knit"]["frequency"], 3)
            self.assertEqual(rows["walk"]["frequency"], 1)
            self.assertEqual(search_forms("knitted", [p], lexicon=lexicon)[0], "knit")
            self.assertEqual(coverage_report([p], lexicon=lexicon), [])
            self.assertIn("knitted", {r["word"] for r in analyze([p], lemmatize=True)})

    def test_conflict_diagnostics_and_explicit_override(self):
        from custom_lexicon import CustomLexicon
        with self.assertRaisesRegex(ValueError, "自定义词族之间有冲突"):
            CustomLexicon([Family("mend", ("mended",)), Family("repair", ("mended",))])
        with self.assertRaisesRegex(ValueError, "复核"):
            CustomLexicon([Family("sight", ("saw",))])
        confirmed = CustomLexicon([Family("sight", ("saw",))], allow_overrides=True)
        self.assertEqual(confirmed.normalize("saw"), "sight")
        self.assertNotIn("saw", confirmed.known_forms("see"))
        self.assertTrue(confirmed.conflicts)

    def test_export_and_reimport_via_cli(self):
        import subprocess
        import sys
        import tempfile
        from custom_lexicon import load_families
        with tempfile.TemporaryDirectory() as root:
            source = Path(root) / "source.csv"
            target = Path(root) / "target.csv"
            source.write_text("lemma,forms\n KNIT ,KNITS knitted knitted\ncamp,camping\n", encoding="utf-8")
            cmd = [sys.executable, "vocab_lab.py", "--custom-families", str(source),
                   "--export-custom-families", "-o", str(target)]
            subprocess.run(cmd, check=True, capture_output=True)
            self.assertEqual(load_families(target), sorted(load_families(source), key=lambda f: f.lemma))
            failed = subprocess.run(cmd[:-1] + [str(source)], capture_output=True)
            self.assertNotEqual(failed.returncode, 0)
