import unittest
from learning_targets import TARGETS,parse_targets


class LearningTargetTests(unittest.TestCase):
    def test_overlapping_targets_do_not_repeat_activities(self):
        from learning_targets import LearningTarget,practice_list
        row={"word":"visit","frequency":2}
        entries=[LearningTarget("visit",("recognition",),"教师"),LearningTarget("visit",("recognition","listening"),"教师")]
        self.assertEqual([r["target"] for r in practice_list([row],[row],entries)],["recognition","listening"])


    def test_stage_query_normalizes_case_and_spaces(self):
        from learning_targets import load_targets,target_for_word
        rows=load_targets("learning_targets_stage_example.csv")
        self.assertEqual(target_for_word("visit",rows,stage=" FOUNDATION "),("listening","recognition"))


    def test_specific_form_normalizes_apostrophe(self):
        from learning_targets import LearningTarget
        item=LearningTarget.from_row({"word":"do","form":"DON’T","targets":"listening","source":"教师"})
        self.assertEqual(item.form,"don't")


    def test_base_learning_target_normalizes_hyphen(self):
        from learning_targets import LearningTarget
        item=LearningTarget.from_row({"word":"PART‑TIME","targets":"recognition","source":"教师"})
        self.assertEqual(item.word,"part-time")


    def test_chinese_separators_in_learning_targets(self):
        self.assertEqual(parse_targets("recognition，listening；spelling、production"),tuple(sorted(TARGETS)))


    def test_supported_targets_are_independent(self):
        self.assertEqual(TARGETS["recognition"],"认读")
        self.assertEqual(TARGETS["listening"],"听辨")
        self.assertEqual(parse_targets("recognition, listening recognition"),("listening","recognition"))
        self.assertEqual(parse_targets("production"),("production",))
        with self.assertRaises(ValueError):
            parse_targets("unknown")

    def test_base_word_targets(self):
        from learning_targets import load_targets,target_for_word
        rows=load_targets("learning_targets_example.csv")
        self.assertEqual(target_for_word("MUSEUM",rows),("listening","recognition"))
        self.assertEqual(target_for_word("explore",rows),("recognition",))
        self.assertEqual(target_for_word("unknown",rows),())

    def test_specific_form_pos_and_sense(self):
        from learning_targets import load_targets,target_for_word
        rows=load_targets("learning_targets_detailed_example.csv")
        self.assertEqual(target_for_word("book",rows),("recognition",))
        self.assertEqual(target_for_word("book",rows,pos="verb",sense="预订"),("production","recognition"))
        self.assertEqual(target_for_word("book",rows,form="books",pos="noun",sense="书籍"),("recognition","spelling"))
        self.assertEqual(target_for_word("book",rows,pos="noun",sense="书籍"),("recognition",))

    def test_learning_stage_differentiation(self):
        from learning_targets import load_targets,target_for_word
        rows=load_targets("learning_targets_stage_example.csv")
        self.assertEqual(target_for_word("visit",rows,stage="foundation"),("listening","recognition"))
        self.assertEqual(target_for_word("visit",rows,stage="exam_prep"),("production","recognition","spelling"))
        self.assertEqual(target_for_word("visit",rows),("recognition",))
        with self.assertRaises(ValueError):
            target_for_word("visit",rows,stage="unknown")

    def test_practice_exports_observed_targets(self):
        import csv,subprocess,sys,tempfile
        from pathlib import Path
        with tempfile.TemporaryDirectory() as root:
            p,targets,out=[Path(root)/f for f in ("reading.txt","targets.csv","out.csv")]
            p.write_text("We visited a park.",encoding="utf-8")
            targets.write_text("word,targets,source,form,pos,sense,stage\nvisit,production,教师,,,,exam_prep\nvisit,listening,教师,,,,foundation\nmissing,spelling,教师,,,,exam_prep\n",encoding="utf-8")
            subprocess.run([sys.executable,"vocab_lab.py",str(p),"--target-list",str(targets),
                            "--target-practice","--learning-stage","exam_prep","-o",str(out)],check=True,capture_output=True)
            with out.open(encoding="utf-8-sig",newline="") as f:
                rows=list(csv.DictReader(f))
            self.assertEqual([(r["word"],r["target"],r["frequency"]) for r in rows],[("visit","production","1")])
            self.assertIn("造一个",rows[0]["prompt"])
