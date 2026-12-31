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
