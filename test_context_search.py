import unittest
from context_search import split_sentences


class ContextSearchTests(unittest.TestCase):
    def test_sentences_keep_offsets_and_line_numbers(self):
        text = "  Dr. Green paid 2.50.  Where?\nI know!\n\nNext line"
        rows = split_sentences(text)
        self.assertEqual([r.text for r in rows], ["Dr. Green paid 2.50.", "Where?", "I know!", "Next line"])
        self.assertEqual([r.line for r in rows], [1, 1, 2, 4])
        self.assertEqual([r.index for r in rows], [1, 2, 3, 4])
        for r in rows:
            self.assertEqual(text[r.start:r.end], r.text)

    def test_empty_and_quoted_sentence(self):
        self.assertEqual(split_sentences(" \n\n"), [])
        self.assertEqual([r.text for r in split_sentences('She said "Go!" He left.')], ['She said "Go!"', 'He left.'])

    def test_search_context_only_observed_forms(self):
        import tempfile
        from pathlib import Path
        from context_search import search_context
        with tempfile.TemporaryDirectory() as root:
            p = Path(root) / "reading.txt"
            text = "We walked home.\nThey WALK to school. Walkers arrived."
            p.write_text(text, encoding="utf-8")
            matches = search_context("walked", reading=[p])
            self.assertEqual([r["word_form"] for r in matches], ["walked", "walk"])
            self.assertEqual([r["sentence"] for r in matches], ["We walked home.", "They WALK to school."])
            self.assertEqual([r["line"] for r in matches], [1, 2])
            self.assertEqual([text[r["start"]:r["end"]] for r in matches], ["walked", "WALK"])
            self.assertEqual(matches[0]["skill"], "reading")

    def test_highlight_preserves_case_and_repeated_occurrences(self):
        import tempfile
        from pathlib import Path
        from context_search import search_context, highlight_context
        with tempfile.TemporaryDirectory() as root:
            p = Path(root) / "text.txt"
            p.write_text("Walk, then walk!", encoding="utf-8")
            rows = search_context("walk", [p])
            self.assertEqual(rows[0]["highlighted_sentence"], "【Walk】, then walk!")
            self.assertEqual(rows[1]["highlighted_sentence"], "Walk, then 【walk】!")
            self.assertEqual(highlight_context(rows[1], "[", "]"), "Walk, then [walk]!")
            self.assertEqual(rows[0]["sentence"], "Walk, then walk!")

    def test_filter_skill_and_ambiguous_candidates(self):
        import tempfile
        from pathlib import Path
        from context_search import search_context
        with tempfile.TemporaryDirectory() as root:
            r, l = Path(root) / "reading.txt", Path(root) / "listening.txt"
            r.write_text("I saw a bird. I see it.", encoding="utf-8")
            l.write_text("She sees a lake.", encoding="utf-8")
            rows = search_context("see", reading=[r], listening=[l], skills=["reading"], include_ambiguous=False)
            self.assertEqual([(x["word_form"], x["skill"]) for x in rows], [("see", "reading")])
            rows = search_context("see", reading=[r], listening=[l], skills=["listening"])
            self.assertEqual([x["word_form"] for x in rows], ["sees"])
            self.assertEqual({x["match_status"] for x in search_context("see", reading=[r])}, {"base", "ambiguous"})
