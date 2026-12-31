import csv
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from teaching_review import filter_frequency, parse_hidden_words


class TeachingReviewTests(unittest.TestCase):
    def test_standalone_grammar_report_crlf_offsets(self):
        from teaching_review import grammar_review
        with tempfile.TemporaryDirectory() as root:
            p=Path(root)/"sample.txt"
            text="First.\r\nAn hour of work."
            p.write_bytes(text.encode("utf-8"))
            rows=grammar_review([p])
            self.assertEqual([text[r["start"]:r["start"]+2].lower() for r in rows],["an","of"])


    def test_more_pet_collocations_with_inflections(self):
        from teaching_review import of_review
        with tempfile.TemporaryDirectory() as root:
            p=Path(root)/"sample.txt"
            p.write_text("The team consists of five players. I thought of an idea. It is made up of parts.",encoding="utf-8")
            self.assertEqual([r["pattern"] for r in of_review([p])],["consists of","thought of","made up of"])


    def test_article_hint_initialism_and_ambiguous_acronym(self):
        from teaching_review import article_hint
        self.assertEqual(article_hint("MRI")[0],"an")
        self.assertEqual(article_hint("FAQ")[0],"")


    def test_priority_uses_actual_forms_despite_custom_mapping(self):
        with tempfile.TemporaryDirectory() as root:
            root=Path(root)
            p,lex,out=root/"text.txt",root/"words.csv",root/"frequency.csv"
            p.write_text("An apple. A book of stories.",encoding="utf-8")
            lex.write_text("lemma,forms\narticle,a an\n",encoding="utf-8")
            subprocess.run([sys.executable,"vocab_lab.py",str(p),"--custom-families",str(lex),"--lemmatize","--hide-words","a,an","-o",str(out)],check=True,capture_output=True)
            with out.with_name("frequency_priority.csv").open(encoding="utf-8-sig",newline="") as f:
                rows={row["word"]:row for row in csv.DictReader(f)}
            self.assertEqual(rows["a"]["frequency"],"1")
            self.assertEqual(rows["an"]["frequency"],"1")


    def test_chinese_separators_in_hidden_words(self):
        self.assertEqual(parse_hidden_words("A，an；the、of"),{"a","an","the","of"})


    def test_hide_words_preserves_complete_rows(self):
        raw = [{"word":"a","frequency":3},{"word":"of","frequency":2},{"word":"book","frequency":1}]
        selected = filter_frequency(raw, parse_hidden_words(" A, OF ; a"))
        self.assertEqual(selected,[{"word":"book","frequency":1}])
        self.assertEqual(raw[0]["frequency"],3)
        self.assertEqual(len(raw),3)
        selected[0]["frequency"]=10
        self.assertEqual(raw[2]["frequency"],1)

    def test_raw_output_and_filtered_frequency(self):
        with tempfile.TemporaryDirectory() as root:
            p,out=Path(root)/"sample.txt",Path(root)/"freq.csv"
            p.write_text("A book, an apple, a cup of tea.",encoding="utf-8")
            subprocess.run([sys.executable,"vocab_lab.py",str(p),"--hide-words","a,AN,of","-o",str(out)],check=True,capture_output=True)
            def rows(path):
                with path.open(encoding="utf-8-sig",newline="") as f:
                    return {r["word"]:r for r in csv.DictReader(f)}
            self.assertNotIn("a",rows(out))
            self.assertEqual(rows(out.with_name("freq_raw.csv"))["a"]["frequency"],"2")
            self.assertIn("of",rows(out.with_name("freq_raw.csv")))

    def test_protected_forms_never_lost_from_priority_table(self):
        from teaching_review import protected_frequency
        with tempfile.TemporaryDirectory() as root:
            p,out=Path(root)/"text.txt",Path(root)/"frequency.csv"
            p.write_text("A bag, an apple, the colour of a bag.",encoding="utf-8")
            subprocess.run([sys.executable,"vocab_lab.py",str(p),"--hide-words","a,an,of,the","-o",str(out)],check=True,capture_output=True)
            with out.with_name("frequency_priority.csv").open(encoding="utf-8-sig",newline="") as f:
                rows={r["word"]:r for r in csv.DictReader(f)}
            self.assertEqual(set(rows),{"a","an","of"})
            self.assertEqual(rows["a"]["frequency"],"2")
            self.assertIn("KET",rows["an"]["teaching_level"])
            self.assertIn("PET",rows["of"]["teaching_level"])
            self.assertEqual(protected_frequency([]),[])

    def test_article_review_preserves_real_context_and_sound_examples(self):
        from teaching_review import article_review
        with tempfile.TemporaryDirectory() as root:
            p=Path(root)/"reading.txt"
            p.write_text("An hour, a university, an apple and a useful tool. A: answer. An FBI agent.",encoding="utf-8")
            rows=article_review(reading=[p])
            self.assertEqual([r["phrase"] for r in rows],["An hour","a university","an apple","a useful","An FBI"])
            self.assertEqual([r["suggested_article"] for r in rows],["an","a","an","a","an"])
            self.assertIn("提示",rows[2]["note"])
            self.assertEqual(rows[0]["skill"],"reading")
            self.assertEqual(rows[0]["sentence"],"An hour, a university, an apple and a useful tool.")

    def test_of_collocations_longest_matches_and_unconfirmed_contexts(self):
        from teaching_review import of_review
        with tempfile.TemporaryDirectory() as root:
            p=Path(root)/"listening.txt"
            p.write_text("I am proud of you. Instead of tea, I bought a copy of a book. Of course. The colour of the wall.",encoding="utf-8")
            rows=of_review(listening=[p])
            self.assertEqual([r["pattern"] for r in rows],["proud of","instead of","a copy of","of course","colour of the"])
            self.assertTrue(all(r["status"]=="已收录常见搭配" for r in rows[:4]))
            self.assertIn("需教师复核",rows[4]["status"])
            self.assertEqual(rows[0]["following_word"],"you")
            self.assertTrue(all(r["skill"]=="listening" for r in rows))

    def test_independent_grammar_export_survives_hidden_words(self):
        with tempfile.TemporaryDirectory() as root:
            p,out=Path(root)/"reading.txt",Path(root)/"freq.csv"
            p.write_text("An hour later, I bought a copy of a book. I am proud of you.",encoding="utf-8")
            subprocess.run([sys.executable,"vocab_lab.py",str(p),"--hide-words","a,an,the,of","-o",str(out)],check=True,capture_output=True)
            with out.open(encoding="utf-8-sig",newline="") as f:
                self.assertTrue({"a","an","of","the"}.isdisjoint(r["word"] for r in csv.DictReader(f)))
            with out.with_name("freq_grammar.csv").open(encoding="utf-8-sig",newline="") as f:
                review=list(csv.DictReader(f))
            self.assertIn("An hour",[r["phrase"] for r in review])
            self.assertIn("a copy of",[r["phrase"] for r in review])
            self.assertIn("proud of",[r["phrase"] for r in review])
            self.assertTrue(all(r["sentence"] for r in review))
            standalone=Path(root)/"review.csv"
            subprocess.run([sys.executable,"vocab_lab.py",str(p),"--grammar-review","-o",str(standalone)],check=True,capture_output=True)
            self.assertEqual(standalone.read_text(encoding="utf-8-sig"),out.with_name("freq_grammar.csv").read_text(encoding="utf-8-sig"))
