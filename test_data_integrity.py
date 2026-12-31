"""词库维护时防止静默覆盖、错误归并及频次丢失。"""
import ast
from collections import defaultdict
import tempfile
import unittest
from pathlib import Path
import lemma
from vocab_lab import analyze,tokenize


class DataIntegrityTests(unittest.TestCase):
    def test_lemma_normalization_is_idempotent(self):
        for word in set(lemma.FAMILY_MAP)|set(lemma.AMBIGUOUS)|set(lemma.REGULAR_FAMILIES)|set(lemma.IRREGULAR_FAMILIES):
            with self.subTest(word=word):
                base=lemma.normalize(word)
                self.assertEqual(lemma.normalize(base),base)
                self.assertIn(word,lemma.known_forms(base))


    def test_dictionary_literals_have_no_duplicate_keys(self):
        tree=ast.parse(Path(lemma.__file__).read_text(encoding="utf-8"))
        found=set()
        for node in tree.body:
            if isinstance(node,ast.Assign) and isinstance(node.value,ast.Dict):
                for target in node.targets:
                    if isinstance(target,ast.Name) and target.id in {"REGULAR_FAMILIES","IRREGULAR_FAMILIES"}:
                        found.add(target.id)
                        keys=[ast.literal_eval(key) for key in node.value.keys]
                        self.assertEqual(len(keys),len(set(keys)),target.id)
        self.assertEqual(found,{"REGULAR_FAMILIES","IRREGULAR_FAMILIES"})

    def test_family_conflicts_must_be_explicit(self):
        self.assertFalse(set(lemma.REGULAR_FAMILIES)&set(lemma.IRREGULAR_FAMILIES))
        bases=set(lemma.REGULAR_FAMILIES)|set(lemma.IRREGULAR_FAMILIES)
        owners=defaultdict(set)
        for families in (lemma.REGULAR_FAMILIES,lemma.IRREGULAR_FAMILIES):
            for base,forms in families.items():
                fields=forms.split()
                self.assertEqual(len(fields),len(set(fields)),base)
                for form in fields:
                    owners[form].add(base)
        for form,possible in owners.items():
            if len(possible)>1 or (form in bases and form not in possible):
                self.assertIn(form,lemma.AMBIGUOUS)
            if form in lemma.AMBIGUOUS:
                self.assertEqual(lemma.normalize(form),form)
            else:
                self.assertEqual(lemma.normalize(form),next(iter(possible)))
        self.assertEqual(set(lemma.FAMILY_MAP),set(owners)-lemma.AMBIGUOUS)

    def test_frequency_conservation_across_full_lexicon(self):
        forms=sorted(set(lemma.FAMILY_MAP)|set(lemma.AMBIGUOUS))
        text=" ".join(forms)
        with tempfile.TemporaryDirectory() as root:
            path=Path(root)/"original.txt"
            path.write_text(text,encoding="utf-8")
            raw=analyze([path])
            grouped=analyze([path],lemmatize=True)
            self.assertEqual(sum(row["frequency"] for row in raw),len(tokenize(text)))
            self.assertEqual(sum(row["frequency"] for row in grouped),len(tokenize(text)))
            for row in grouped:
                self.assertEqual(sum(int(item.rsplit(":",1)[1]) for item in row["word_forms"].split(";")),row["frequency"])
