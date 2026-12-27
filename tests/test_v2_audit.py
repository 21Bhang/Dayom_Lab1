import json
from pathlib import Path
import tempfile
import unittest

from benchmarks.audit_v2 import audit
from core.prepare_expansion import prepare


class AuditTests(unittest.TestCase):
    def setUp(self):
        work = tempfile.TemporaryDirectory()
        self.addCleanup(work.cleanup)
        self.root = Path(work.name)
        self.pairs = self.root / "source.json"
        item = dict(english="Test words only", nus="Ɣän ŋɛ fixture-001")
        self.pairs.write_text(json.dumps([item, item]), encoding="utf-8")
        self.out = self.root / "prepared"
        prepare([self.pairs], self.out)

    def test_separate_languages_and_ignored_rows(self):
        single = self.root / "lines.json"
        single.write_text('{"data":"ignored example"}\n', encoding="utf-8")
        stats = audit(self.out, [single, self.pairs])
        self.assertEqual(stats["nuer_words"], 6)
        self.assertEqual(stats["english_words"], 6)
        self.assertEqual(stats["unpaired_rows"], 1)
        self.assertEqual(stats["chunks"]["added_words"], 3)
        self.assertEqual(stats["chunks"]["duplicate"], 1)

    def test_incomplete_and_modified(self):
        with self.assertRaises(ValueError):
            audit(self.out, [])
        (self.out / "extra.jsonl").write_bytes(b"")
        with self.assertRaises(ValueError):
            audit(self.out, [self.pairs])

    def test_avoid_exposing_source_text_in_audit_statistics(self):
        out = json.dumps(audit(self.out, [self.pairs]), ensure_ascii=False)
        self.assertNotIn("fixture-001", out)
        self.assertNotIn("Test words only", out)
