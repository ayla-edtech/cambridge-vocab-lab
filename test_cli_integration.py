"""跨功能集成测试：同一语料贯穿多个 CLI 报告。"""
import csv
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

PROGRAM=Path(__file__).with_name("vocab_lab.py")


class CLIIntegrationTests(unittest.TestCase):
    def test_merge_mode_frequency_search_context_agree(self):
        with tempfile.TemporaryDirectory() as root:
            root=Path(root)
            sample=root/"text.txt"
            sample.write_bytes("A part‑time job. Another part-time role.".encode("utf-8"))
            output=root/"result.csv"
            cmd=[sys.executable,str(PROGRAM),str(sample),"--hyphen-mode","merge","-o",str(output)]
            def read_report(*options):
                subprocess.run(cmd+list(options),check=True,capture_output=True)
                with output.open(encoding="utf-8-sig",newline="") as f:
                    return list(csv.DictReader(f))
            freq={r["word"]:int(r["frequency"]) for r in read_report()}
            searched=read_report("--search","part-time")
            contexts=read_report("--context","part-time")
            self.assertEqual(freq["part-time"],int(searched[0]["frequency"]))
            self.assertEqual(freq["part-time"],len(contexts))


    def test_frequency_search_grammar_and_relative_reports_consistent(self):
        with tempfile.TemporaryDirectory() as root:
            root=Path(root)
            r,l=root/"r.txt",root/"l.txt"
            r.write_text("Reading Part 1\nI visited a museum. An hour later, I bought a copy of a book.",encoding="utf-8")
            l.write_text("I visit museums. I am proud of you.",encoding="utf-8")
            cmd=[sys.executable,str(PROGRAM),"--reading",str(r),"--listening",str(l),"--clean-exam-text"]

            def report(name,*options):
                target=root/name
                subprocess.run(cmd+list(options)+["-o",str(target)],check=True,capture_output=True)
                with target.open(encoding="utf-8-sig",newline="") as f:
                    return list(csv.DictReader(f))

            filtered=report("freq.csv","--lemmatize","--hide-words","a,an,the,of")
            self.assertTrue({"a","an","of"}.isdisjoint(row["word"] for row in filtered))
            with (root/"freq_raw.csv").open(encoding="utf-8-sig",newline="") as f:
                raw={row["word"]:row for row in csv.DictReader(f)}
            search=report("search.csv","--search","visit")
            self.assertEqual(sum(int(row["frequency"]) for row in search),int(raw["visit"]["frequency"]))
            contexts=report("context.csv","--context","visit")
            self.assertEqual({row["word_form"] for row in contexts},{"visit","visited"})
            grammar=report("grammar.csv","--grammar-review")
            self.assertIn("a copy of",[row["phrase"] for row in grammar])
            self.assertIn("proud of",[row["phrase"] for row in grammar])
            self.assertEqual((root/"grammar.csv").read_bytes(),(root/"freq_grammar.csv").read_bytes())
            relative=report("relative.csv","--relative-frequency","--lemmatize")
            self.assertEqual(sum(int(r["frequency"]) for r in relative),int(relative[0]["corpus_tokens"]))
            self.assertEqual(relative[0]["corpus_tokens"],str(sum(int(r["frequency"]) for r in raw.values())))

    def test_input_output_alias_is_refused(self):
        with tempfile.TemporaryDirectory() as root:
            p=Path(root)/"input.txt"
            original="A book."
            p.write_text(original,encoding="utf-8")
            for args in (["--hide-words","a"],["--context","book"],["--visual-report"]):
                result=subprocess.run([sys.executable,str(PROGRAM),str(p),*args,"-o",str(p)],capture_output=True)
                self.assertNotEqual(result.returncode,0)
                self.assertEqual(p.read_text(encoding="utf-8"),original)
