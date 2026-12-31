import unittest
from hyphenated import find_compounds


class HyphenatedTests(unittest.TestCase):
    def test_compound_export_keeps_original_crlf_offsets(self):
        from hyphenated import compound_occurrences
        import tempfile
        from pathlib import Path
        with tempfile.TemporaryDirectory() as root:
            p=Path(root)/"sample.txt"
            text="Hello.\r\nA well-known place."
            p.write_bytes(text.encode("utf-8"))
            row=compound_occurrences([p])[0]
            self.assertEqual(text[row["start"]:row["end"]],"well-known")


    def test_merge_search_and_coverage_match_frequency(self):
        from vocab_lab import search_forms,coverage_report
        import tempfile
        from pathlib import Path
        with tempfile.TemporaryDirectory() as root:
            p=Path(root)/"sample.txt"
            p.write_text("part-time part‑time",encoding="utf-8")
            base,rows=search_forms("part‑time",[p],hyphen_mode="merge")
            self.assertEqual(base,"part-time")
            self.assertEqual(rows[0]["frequency"],2)
            self.assertEqual([r["word"] for r in coverage_report([p],hyphen_mode="merge")],["part-time"])


    def test_compound_possessive_is_not_split_in_merge_mode(self):
        from vocab_lab import tokenize
        item=find_compounds("mother-in-law’s")[0]
        self.assertEqual(item.normalized,"mother-in-law's")
        self.assertEqual(tokenize("mother-in-law’s bag",hyphen_mode="merge"),["mother-in-law's","bag"])


    def test_fullwidth_hyphen_preserves_source_spelling(self):
        item=find_compounds("well－known")[0]
        self.assertEqual((item.normalized,item.original),("well-known","well－known"))


    def test_no_partial_compounds_inside_product_codes(self):
        self.assertEqual(find_compounds("abc-part2 _part-time x-part-time_"),[])
        self.assertEqual([x.normalized for x in find_compounds("part-time job")],["part-time"])


    def test_simple_compounds(self):
        text = "A PART-time job. A well-known place. 1-2. Word - word. A--B."
        found = find_compounds(text)
        self.assertEqual([c.normalized for c in found], ["part-time", "well-known"])
        self.assertEqual(found[0].parts, ("part", "time"))
        self.assertEqual(text[found[0].start:found[0].end], "PART-time")

    def test_multi_hyphen_compounds_counted_once(self):
        found = find_compounds("state-of-the-art and mother‑in-law.")
        self.assertEqual([c.normalized for c in found], ["state-of-the-art", "mother-in-law"])
        self.assertEqual(found[0].parts, ("state", "of", "the", "art"))

    def test_hyphen_variants_preserve_original_and_offsets(self):
        text = "part-time PART‐TIME part‑time. Two—words. Two–words."
        result = find_compounds(text)
        self.assertEqual([c.normalized for c in result], ["part-time"] * 3)
        self.assertEqual([text[c.start:c.end] for c in result], ["part-time", "PART‐TIME", "part‑time"])

    def test_teachers_choose_merge_or_split(self):
        from vocab_lab import tokenize, analyze
        import tempfile
        from pathlib import Path
        text = "a part-time job and a part‑time course"
        self.assertEqual(tokenize(text), ["a", "part", "time", "job", "and", "a", "part", "time", "course"])
        self.assertEqual(tokenize(text, hyphen_mode="merge"), ["a", "part-time", "job", "and", "a", "part-time", "course"])
        with tempfile.TemporaryDirectory() as root:
            p = Path(root)/"reading.txt"
            p.write_text(text, encoding="utf-8")
            grouped = {row["word"]:row["frequency"] for row in analyze(reading=[p], hyphen_mode="merge")}
            self.assertEqual(grouped["part-time"], 2)
            self.assertNotIn("part", grouped)

    def test_compound_frequency_and_context_exports(self):
        from hyphenated import compound_frequency, compound_occurrences
        import csv, subprocess, sys, tempfile
        from pathlib import Path
        with tempfile.TemporaryDirectory() as root:
            r, l, out = [Path(root)/f for f in ("read.txt","listen.txt","out.csv")]
            r.write_text("A part-time job. A well-known shop.", encoding="utf-8")
            l.write_text("Another part‑time job.", encoding="utf-8")
            freq = {x["word"]: x for x in compound_frequency(reading=[r], listening=[l])}
            self.assertEqual(freq["part-time"]["frequency"], 2)
            self.assertEqual(freq["part-time"]["listening_frequency"], 1)
            self.assertEqual(compound_occurrences(listening=[l])[0]["original"], "part‑time")
            for mode, expected in [("--compounds","frequency"),("--compound-context","sentence")]:
                subprocess.run([sys.executable,"vocab_lab.py","--reading",str(r),"--listening",str(l),mode,"-o",str(out)], check=True,capture_output=True)
                with out.open(encoding="utf-8-sig",newline="") as f:
                    reader=csv.DictReader(f)
                    self.assertIn(expected,reader.fieldnames)
                    self.assertTrue(list(reader))
