import unittest
from hyphenated import find_compounds


class HyphenatedTests(unittest.TestCase):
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
