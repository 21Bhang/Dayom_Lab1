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

    def test_coverage_counts_skips_only_as_attempts(self):
        from pilot_plan import CODES, TASKS, VERSION

        task = TASKS[0]["id"]
        rows = [
            dict(code=code, task=task, version=VERSION, order=["v4", "v5"],
                 status="rate", choice="tie", ratings=[dict.fromkeys(FIELDS, 4)] * 2)
            for code in CODES[:3]
        ]
        rows.append(dict(code=CODES[3], task=task, version=VERSION,
                         order=["v5", "v4"], status="skip"))
        result = report(rows[1:])
        self.assertEqual(result["overall"]["attempted"], 3)
        self.assertEqual(result["tasks"][task]["rated"], 2)
        self.assertIn(task, result["under_reviewed_tasks"])
        self.assertEqual(report(rows)["under_reviewed_tasks"], [t["id"] for t in TASKS[1:]])

    def test_reject_impossible_assignments(self):
        from pilot_plan import TASKS, VERSION

        row = dict(code="P01", task=TASKS[0]["id"], version=VERSION,
                   status="skip", order=["v4", "v5"])
        for invalid in (dict(code="unknown"), dict(task="unknown"), dict(status=""),
                        dict(order=[]), dict(order=["v5", "v5"]), dict(version="old")):
            with self.subTest(invalid=invalid), self.assertRaises(ValueError):
                report([dict(row, **invalid)])
        with self.assertRaises(ValueError):
            report([row, row])

    def test_corrupt_preferences_and_scores_cannot_enter_aggregates(self):
        base = dict(code="P01", status="rate", order=["v4", "v5"], choice="A",
                    ratings=[dict.fromkeys(FIELDS, 3)] * 2)
        for change in (dict(choice="private comment"), dict(choice="v5"),
                       dict(ratings=[]), dict(ratings=[{}] * 2),
                       dict(ratings=[dict.fromkeys(FIELDS, True)] * 2),
                       dict(ratings=[dict.fromkeys(FIELDS, 6)] * 2)):
            with self.subTest(change=change), self.assertRaises(ValueError) as err:
                summary([dict(base, **change)])
            self.assertNotIn("private comment", str(err.exception))
