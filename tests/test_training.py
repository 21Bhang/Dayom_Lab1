from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

try:
    import torch
except ModuleNotFoundError as exc:
    if exc.name != "torch":
        raise
    raise unittest.SkipTest("Install requirements-gpt.txt for training tests") from exc

from core.train_data import batches, corpus
from core.train_metrics import bigram_loss
from core.train_state import rate
from core import train_gpt


class TrainingTests(unittest.TestCase):
    def test_batch_coverage(self):
        rows = [[258, i, 258] for i in range(7)] + [[258, 7, 8, 258]]
        pairs = list(batches(rows, 3, seed=0))
        self.assertEqual(
            sorted(int(n) for _, y in pairs for n in y[:, 0]), list(range(8))
        )
        self.assertEqual(sum(int((y != -100).sum()) for _, y in pairs), 17)
        for x, y in pairs:
            self.assertTrue((x[:, 0] == 258).all())
            self.assertTrue((x >= 0).all())
            self.assertEqual(x.shape, y.shape)

    def test_holdout_guard(self):
        with self.assertRaises(ValueError):
            corpus(None, "test", 256)

    def test_schedule_and_baseline(self):
        self.assertLess(rate(1, 100, 1), rate(5, 100, 1))
        self.assertAlmostEqual(rate(100, 100, 1), 0.1)
        self.assertAlmostEqual(bigram_loss([[1, 0]], [[0, 1]], 2), 0.69314718)

    def test_resume_matches_uninterrupted(self):
        rows = [[258, i, 258] for i in range(6)]
        settings = dict(epochs=2, batch=2, interval=2, threads=1)
        with (
            tempfile.TemporaryDirectory() as folder,
            patch.object(train_gpt, "corpus", return_value=rows),
        ):
            full = Path(folder) / "full"
            trial = Path(folder) / "trial"
            reference = train_gpt.run(full, **settings)
            save = train_gpt.save_state

            def interrupt(*args):
                save(*args)
                raise InterruptedError

            with patch.object(train_gpt, "save_state", interrupt):
                with self.assertRaises(InterruptedError):
                    train_gpt.run(trial, **settings)
            with self.assertRaises(ValueError):
                train_gpt.run(trial, resume=True, seed=13, **settings)
            resumed = train_gpt.run(trial, resume=True, **settings)
            self.assertEqual(reference["history"], resumed["history"])
            expected, actual = [
                torch.load(p / "latest.pt", weights_only=True)["weights"]
                for p in (full, trial)
            ]
            for name in expected:
                self.assertTrue(torch.equal(expected[name], actual[name]), name)

    def test_verify_deterministic_minibatch_order_with_fixed_seed(self):
        rows = [[258, i, 258] for i in range(32)]

        def order():
            return [y.tolist() for _, y in batches(rows, 4, seed=42)]

        self.assertEqual(order(), order())

    def test_validation_restores_mode_even_on_error(self):
        from core.train_metrics import evaluate

        model = torch.nn.Dropout()
        x = torch.tensor([[1, 2]])
        masked = (x, torch.full_like(x, -100))
        with patch.object(model, "forward") as forward:
            def loss(inputs, targets):
                self.assertFalse(model.training)
                return None, torch.tensor(2.0)

            forward.side_effect = loss
            self.assertEqual(evaluate(model, [masked, (x, x)], "cpu"), 2)
            forward.assert_called_once()
            self.assertTrue(model.training)
            forward.side_effect = FloatingPointError
            with self.assertRaises(FloatingPointError):
                evaluate(model, [(x, x)], "cpu")
            self.assertTrue(model.training)
        model.eval()
        for data in ([], [masked]):
            with self.assertRaisesRegex(ValueError, "scored token"):
                evaluate(model, data, "cpu")
            self.assertFalse(model.training)

    def test_resume_repairs_metrics_after_final_checkpoint(self):
        import json
        from core.train_state import write_metrics

        with tempfile.TemporaryDirectory() as folder, patch.object(
            train_gpt, "corpus", return_value=[[258, 3, 258]]
        ):
            out = Path(folder) / "trial"
            with patch.object(train_gpt, "write_metrics", side_effect=InterruptedError):
                with self.assertRaises(InterruptedError):
                    train_gpt.run(out, epochs=1)
            metrics = out / "metrics.json"
            self.assertFalse(metrics.exists())
            resumed = train_gpt.run(out, epochs=1, resume=True)
            self.assertEqual(json.loads(metrics.read_bytes()), resumed)
            with self.assertRaises(ValueError):
                write_metrics(out, {"loss": float("nan")})
            self.assertEqual(json.loads(metrics.read_bytes()), resumed)
