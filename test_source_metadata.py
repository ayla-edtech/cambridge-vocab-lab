import csv
import unittest
from pathlib import Path
from source_metadata import FIELDS, SourceMetadata


class SourceMetadataTests(unittest.TestCase):
    def test_example_and_level_alias(self):
        with Path("source_metadata_example.csv").open(encoding="utf-8",newline="") as f:
            reader=csv.DictReader(f)
            self.assertEqual(tuple(reader.fieldnames),FIELDS)
            item=SourceMetadata.from_row(next(reader),root=Path.cwd())
        self.assertEqual(item.source,Path("examples/reading.txt").resolve())
        self.assertEqual(item.level,"A2")
        self.assertEqual(item.paper,"原创课堂样例")
        sample={"source":"a.txt","level":"PET","paper":"样例","test":"1","part":"2","skill":"listening"}
        self.assertEqual(SourceMetadata.from_row(sample,root=Path.cwd()).level,"B1")
        with self.assertRaises(ValueError):
            SourceMetadata.from_row({**sample,"level":"Z9"},root=Path.cwd())
