import csv
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


class PasteInputTests(unittest.TestCase):
    def test_paste_does_not_follow_existing_symlink(self):
        from paste_input import materialize_text
        import tempfile
        from pathlib import Path
        with tempfile.TemporaryDirectory() as root:
            root=Path(root)
            target=root/"target"
            target.write_text("keep",encoding="utf-8")
            try:
                (root/"sample.txt").symlink_to(target)
            except OSError:
                self.skipTest("platform cannot create symlinks")
            with self.assertRaises(ValueError):
                materialize_text(root,"sample.txt","Hello")
            self.assertEqual(target.read_text(),"keep")


    def test_paste_rejects_c1_control_characters(self):
        from paste_input import materialize_text
        import tempfile
        with tempfile.TemporaryDirectory() as root:
            with self.assertRaisesRegex(ValueError,"控制字符"):
                materialize_text(root,"sample.txt","Hello\x7fworld")


    def test_named_material_rejects_windows_reserved_filename(self):
        from paste_input import parse_named_text
        for name in ("CON","nul","COM1","LPT9"):
            with self.assertRaises(ValueError):
                parse_named_text("reading:"+name)
        self.assertEqual(parse_named_text("reading:练习一"),("reading","练习一.txt"))


    def test_block_delimiter_allows_surrounding_spaces(self):
        from io import StringIO
        from paste_input import read_pasted_block
        stream=StringIO("First.\n  ::END::  \nSecond.\n")
        self.assertEqual(read_pasted_block(stream),"First.\n")
        self.assertEqual(read_pasted_block(stream),"Second.\n")


    def test_materialized_paste_preserves_crlf_bytes(self):
        from paste_input import materialize_text
        import tempfile
        with tempfile.TemporaryDirectory() as root:
            text="First.\r\nSecond."
            self.assertEqual(materialize_text(root,"sample.txt",text).read_bytes(),text.encode("utf-8"))


    def test_paste_cli_uses_standard_frequency(self):
        with tempfile.TemporaryDirectory() as root:
            out=Path(root)/"out.csv"
            subprocess.run([sys.executable,"vocab_lab.py","--paste","-o",str(out)],
                           input="A book. A park.",text=True,check=True,capture_output=True)
            with out.open(encoding="utf-8-sig",newline="") as f:
                rows={r["word"]:r for r in csv.DictReader(f)}
            self.assertEqual(rows["a"]["frequency"],"2")
            self.assertEqual(rows["a"]["sources"],"pasted.txt")

    def test_reading_and_listening_paste_separate_blocks(self):
        with tempfile.TemporaryDirectory() as root:
            out=Path(root)/"out.csv"
            subprocess.run([sys.executable,"vocab_lab.py","--paste-reading","--paste-listening","-o",str(out)],
                           input="A book.\n::END::\nA school.\n::END::\n",text=True,check=True,capture_output=True)
            with out.open(encoding="utf-8-sig",newline="") as f:
                rows={r["word"]:r for r in csv.DictReader(f)}
            self.assertEqual((rows["a"]["reading_frequency"],rows["a"]["listening_frequency"]),("1","1"))
            self.assertEqual(rows["book"]["listening_frequency"],"0")

    def test_named_pastes_preserve_distinct_sources(self):
        with tempfile.TemporaryDirectory() as root:
            out=Path(root)/"out.csv"
            subprocess.run([sys.executable,"vocab_lab.py","--paste-named","reading:练习一","--paste-named","reading:练习二","-o",str(out)],
                           input="A book.\n::END::\nA park.\n::END::\n",text=True,check=True,capture_output=True)
            with out.open(encoding="utf-8-sig",newline="") as f:
                rows={r["word"]:r for r in csv.DictReader(f)}
            self.assertEqual(rows["a"]["source_count"],"2")
            self.assertEqual(set(rows["a"]["sources"].split(";")),{"练习一.txt","练习二.txt"})

    def test_empty_and_duplicate_inputs_rejected(self):
        with tempfile.TemporaryDirectory() as root:
            out=Path(root)/"out.csv"
            base=[sys.executable,"vocab_lab.py","-o",str(out)]
            for text in ("  \n","纯中文","a\x00b"):
                failed=subprocess.run(base+["--paste"],input=text,text=True,capture_output=True)
                self.assertNotEqual(failed.returncode,0)
            duplicate=subprocess.run(base+["--paste-named","reading:A","--paste-named","reading:B"],
                                     input="A book.\n::END::\na  BOOK.\n::END::\n",text=True,capture_output=True)
            self.assertNotEqual(duplicate.returncode,0)
            self.assertIn("重复",duplicate.stderr)
            self.assertFalse(out.exists())

    def test_paste_uses_shared_context_and_grammar_pipeline_with_cleanup(self):
        import os
        with tempfile.TemporaryDirectory() as root:
            root=Path(root)
            out=root/"out.csv"
            env={**os.environ,"TMPDIR":str(root),"TEMP":str(root),"TMP":str(root)}
            cmd=[sys.executable,"vocab_lab.py","--paste","-o",str(out)]
            text="Reading Part 1\nAn hour later, I bought a copy of a book.\n"
            subprocess.run(cmd+["--clean-exam-text","--grammar-review"],input=text,text=True,
                           check=True,capture_output=True,env=env)
            with out.open(encoding="utf-8-sig",newline="") as f:
                rows=list(csv.DictReader(f))
            self.assertIn("An hour",[r["phrase"] for r in rows])
            self.assertIn("a copy of",[r["phrase"] for r in rows])
            self.assertFalse(list(root.glob("vocab_lab_*")))
            subprocess.run(cmd+["--context","book"],input=text,text=True,check=True,capture_output=True,env=env)
            with out.open(encoding="utf-8-sig",newline="") as f:
                self.assertEqual(next(csv.DictReader(f))["source"],"pasted.txt")
            self.assertFalse(list(root.glob("vocab_lab_*")))
            failed=subprocess.run(cmd+["--context","two words"],input=text,text=True,capture_output=True,env=env)
            self.assertNotEqual(failed.returncode,0)
            self.assertFalse(list(root.glob("vocab_lab_*")))
