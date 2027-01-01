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

    def test_reject_history_regression_even_with_matching_final_counts(self):
        for changes in (dict(step=2), dict(step=5), dict(tokens=64), dict(tokens=0)):
            last = dict(self.run_data["history"][-1], **changes)
            data = dict(self.run_data, history=[self.run_data["best"], last],
                        tokens=last["tokens"], step=last["step"], stale=2)
            with self.assertRaisesRegex(ValueError, "progression"):
                validate(data, self.inventory)

    def test_invalid_metrics_do_not_overflow_or_escape_as_infinity(self):
        for changes in (dict(validation=1e6), dict(validation=math.inf, perplexity=math.inf),
                        dict(train=math.nan), dict(lr=True), dict(perplexity=0)):
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                last = dict(self.run_data["history"][-1], **changes)
                data = dict(self.run_data, history=[self.run_data["best"], last])
                validate(data, self.inventory)
