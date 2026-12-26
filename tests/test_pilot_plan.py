import unittest
from pilot_plan import plan, TASKS, CODES


class PlanTests(unittest.TestCase):
    def test_coverage(self):
        self.assertEqual(len(CODES), 5)
        self.assertEqual(len({t["id"] for t in TASKS}), 10)
        self.assertEqual(sum(bool(t["follow"]) for t in TASKS), 4)
        for code in CODES:
            self.assertCountEqual(plan(code), TASKS)
            self.assertEqual(plan(code), plan(code))

    def test_rejects_identity(self):
        with self.assertRaises(ValueError):
            plan("real name")
