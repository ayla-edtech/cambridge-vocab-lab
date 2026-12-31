import unittest
import tempfile
from pathlib import Path
from student_progress import ProgressStore


class StudentProgressTests(unittest.TestCase):
    def test_anonymous_records_local_only(self):
        with tempfile.TemporaryDirectory() as root:
            p=Path(root)/"private"/"records.json"
            store=ProgressStore(p)
            store.add_student("S-001")
            with self.assertRaises(ValueError):
                store.add_student("A real name")
            self.assertFalse(p.exists())
            store.save()
            self.assertEqual(ProgressStore(p).data,{"S-001":{}})

    def test_word_status_is_per_student_and_persisted(self):
        with tempfile.TemporaryDirectory() as root:
            p=Path(root)/"records.json"
            store=ProgressStore(p)
            store.set_status("S-001","Book","mastered")
            store.set_status("S-002","book","review")
            store.set_status("S-001","park","unmastered")
            store.save()
            saved=ProgressStore(p)
            self.assertEqual(saved.status("S-001","book"),"mastered")
            self.assertEqual(saved.status("S-002","book"),"review")
            self.assertEqual(saved.status("S-001","park"),"unmastered")
            self.assertEqual(saved.status("S-001","unknown"),"untracked")
            with self.assertRaises(ValueError):
                saved.set_status("S-001","book","guess")

    def test_personalized_review_uses_only_selected_student(self):
        from student_progress import individualized_review
        with tempfile.TemporaryDirectory() as root:
            store=ProgressStore(Path(root)/"records.json")
            store.set_status("S-001","book","mastered")
            store.set_status("S-001","park","unmastered")
            store.set_status("S-001","school","review")
            store.set_status("S-002","book","unmastered")
            rows=[{"word":"book","frequency":5},{"word":"park","frequency":2},
                  {"word":"school","frequency":6},{"word":"newword","frequency":4}]
            self.assertEqual([r["word"] for r in individualized_review(rows,store,"S-001")],["park","school"])
            self.assertEqual([r["word"] for r in individualized_review(rows,store,"S-002")],["book"])
            self.assertIn("newword",[r["word"] for r in individualized_review(rows,store,"S-001",include_untracked=True)])

    def test_review_history_and_progress_summary(self):
        with tempfile.TemporaryDirectory() as root:
            store=ProgressStore(Path(root)/"records.json")
            store.set_status("S-001","book","unmastered",review_date="2026-11-01")
            store.set_status("S-001","book","mastered",review_date="2026-11-03")
            store.set_status("S-001","school","review",review_date="2026-11-03")
            summary=store.summary("S-001")
            self.assertEqual(summary["mastered_percent"],50)
            self.assertEqual(summary["review_events"],3)
            self.assertEqual(store.data["S-001"]["book"]["last_review"],"2026-11-03")
            self.assertEqual([r["status"] for r in store.data["S-001"]["book"]["history"]],["unmastered","mastered"])
            self.assertIsNone(store.summary("S-002")["mastered_percent"])
            with self.assertRaises(ValueError):
                store.set_status("S-001","book","review",review_date="2026-11-01")
