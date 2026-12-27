import unittest
from pilot_report import report, summary, FIELDS


class ReportTests(unittest.TestCase):
    def test_empty(self):
        result = report([])
        self.assertEqual(result["overall"]["rated"], 0)
        self.assertIsNone(result["overall"]["reader_means"]["v4"]["meaning"])

    def test_mapping_and_weighting(self):
        a = dict(
            code="P01",
            status="rate",
            order=["v5", "v4"],
            choice="B",
            ratings=[dict.fromkeys(FIELDS, 5), dict.fromkeys(FIELDS, 1)],
            notes="private",
        )
        b = dict(a, code="P02", order=["v4", "v5"], choice="tie")
        out = summary([a, a, b, dict(status="skip")])
        self.assertEqual(out["reader_means"]["v4"]["grammar"], 3)
        self.assertEqual(out["preferences"]["v4"], 2)
        self.assertEqual(out["preferences"]["tie"], 1)
        self.assertEqual(out["skipped"], 1)
        self.assertNotIn("private", str(out))

    def test_exclude_skipped_private_text_from_summary_results(self):
        result = summary([dict(status="skip", notes="private text")])
        self.assertEqual(result["skipped"], 1)
        self.assertEqual(result["rated"], 0)
        self.assertNotIn("private text", str(result))
