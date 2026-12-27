import math
import unittest
from benchmarks.v2_summary import validate


class SummaryTests(unittest.TestCase):
    def setUp(self):
        self.inventory = dict(combined_rows=6, chunks=dict(accepted=2))
        best = dict(step=2, validation=2, perplexity=math.exp(2), tokens=64)
        last = dict(step=4, validation=3, perplexity=math.exp(3), tokens=120)
        self.run_data = dict(
            train_rows=6,
            step=4,
            stale=1,
            tokens=120,
            history=[best, last],
            best=best,
            config=dict(batch=3, epochs=2, patience=2, extra_rows=2),
        )

    def test_complete_or_early_stop(self):
        validate(self.run_data, self.inventory)
        self.run_data["config"]["epochs"] = 4
        with self.assertRaisesRegex(ValueError, "in progress"):
            validate(self.run_data, self.inventory)
        self.run_data["stale"] = 2
        validate(self.run_data, self.inventory)

    def test_wrong_checkpoint_or_counts(self):
        for changes in (
            dict(best=self.run_data["history"][-1]),
            dict(tokens=121),
            dict(train_rows=9),
        ):
            with self.assertRaises(ValueError):
                validate({**self.run_data, **changes}, self.inventory)

    def test_reject_unrecorded_best_validation_scores(self):
        self.run_data["best"] = dict(self.run_data["best"], validation=0.001)
        self.assertRaises(ValueError, validate, self.run_data, self.inventory)
