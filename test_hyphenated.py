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
