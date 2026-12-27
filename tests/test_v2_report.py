import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

try:
    from benchmarks import report_v2
except ModuleNotFoundError as exc:
    if exc.name != "torch":
        raise
    raise unittest.SkipTest("PyTorch required for comparisons") from exc


class ReportTests(unittest.TestCase):
    def test_unmatched_population_cannot_publish_comparison(self):
        scores = dict(rows=3, targets=12, text_targets=9)
        pair = dict(v1=scores, v2={**scores, "targets": 13})
        with (
            TemporaryDirectory() as work,
            patch.object(report_v2, "audit", return_value={}),
            patch.object(report_v2, "export", return_value={}),
            patch.object(report_v2, "compare", return_value=pair),
        ):
            root = Path(work)
            args = (root / "old", root / "new", root / "data", [])
            with self.assertRaisesRegex(ValueError, "population"):
                report_v2.write_report(root / "mismatch", *args)
            self.assertFalse((root / "mismatch/comparison.json").exists())
            pair["v2"] = scores
            report_v2.write_report(root / "matched", *args)
            path = root / "matched/comparison.json"
            self.assertEqual(json.loads(path.read_bytes()), pair)
            with self.assertRaises(FileExistsError):
                report_v2.write_report(root / "matched", *args)
