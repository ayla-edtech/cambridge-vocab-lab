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
