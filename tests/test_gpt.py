from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

try:
    import torch
except ModuleNotFoundError as exc:
    if exc.name != "torch":
        raise
    raise unittest.SkipTest("Install requirements-gpt.txt to test the decoder") from exc

from model import GPTConfig
from nuer_bpe import SPECIAL
from gpt_io import (
    BPE,
    decode_generated,
    from_tokenizer,
    load_weights,
    save_weights,
    text_batch,
)


class GPTTests(unittest.TestCase):
    def setUp(self):
        torch.manual_seed(7)
        self.model, self.tok = from_tokenizer(width=32, layers=2, context=16)

    def test_default_shape_and_size(self):
        model, tok = from_tokenizer()
        self.assertEqual(model.parameter_count(), 2615424)
        self.assertEqual(tok.size, 4096)
        with torch.no_grad():
            logits, loss = model.eval()(torch.arange(256)[None])
        self.assertIsNone(loss)
        self.assertEqual(logits.shape, (1, 256, 4096))

    def test_invalid_inputs(self):
        with self.assertRaises(ValueError):
            GPTConfig(width=31)
        for length in [0, 17]:
            with self.assertRaises(ValueError):
                self.model(torch.arange(length)[None])
        with self.assertRaises(ValueError):
            self.model(torch.ones(1, 2, dtype=torch.long), torch.full((1, 2), -100))

    def test_future_cannot_change_prefix(self):
        self.model.eval()
        x = torch.arange(16)[None]
        original = self.model(x)[0]
        x[:, 6:] += 100
        changed = self.model(x)[0]
        torch.testing.assert_close(original[:, :6], changed[:, :6], atol=0, rtol=0)
        self.assertFalse(torch.equal(original[:, 6:], changed[:, 6:]))

    def test_shift_and_padding(self):
        x, y = text_batch(self.tok, ["Ɣän", "Ɣän ŋ ɛ ɔ"])
        ids = self.tok.encode("Ɣän")
        self.assertEqual(x[0, : len(ids)].tolist(), ids)
        self.assertEqual(y[0, : len(ids)].tolist(), ids[1:] + [SPECIAL["end"]])
        self.assertTrue((y[0, len(ids) :] == -100).all())
        logits, loss = self.model(x, y)
        use = y != -100
        torch.testing.assert_close(
            loss, torch.nn.functional.cross_entropy(logits[use], y[use])
        )
        loss.backward()
        for name, param in self.model.named_parameters():
            self.assertIsNotNone(param.grad, name)
            self.assertTrue(torch.isfinite(param.grad).all(), name)

    def test_checkpoint(self):
        with TemporaryDirectory() as folder:
            path = Path(folder) / "model.pt"
            save_weights(path, self.model)
            restored, tok = load_weights(path)
            x = torch.tensor([tok.encode("Ɣän")])
            torch.testing.assert_close(restored(x)[0], self.model.eval()(x)[0])
            other = Path(folder) / "other.json"
            other.write_bytes(BPE.read_bytes() + b" ")
            with self.assertRaisesRegex(ValueError, "checksum"):
                load_weights(path, other)

    def test_generation(self):
        prompt = torch.arange(18)[None]
        result = self.model.generate(prompt, 2)
        self.assertTrue(self.model.training)
        self.assertTrue(torch.equal(result[:, :18], prompt))
        self.assertIn(result.size(1), (19, 20))
        scores = torch.zeros(1, 16, self.tok.size)
        scores[..., SPECIAL["user"]] = 2000
        scores[..., SPECIAL["end"]] = 1000
        with patch.object(self.model, "forward", return_value=(scores, None)):
            out = self.model.generate(prompt, 5, temperature=1.0)
        self.assertEqual(out[0, 18:].tolist(), [SPECIAL["end"]])
        self.assertEqual(decode_generated(self.tok, [0xC3]), "�")

    def test_reject_a_nondivisible_attention_width(self):
        import dataclasses

        cfg = GPTConfig()
        self.assertRaises(ValueError, dataclasses.replace, cfg, width=127)

    def test_generation_stops_on_nonfinite_scores_before_sampling(self):
        prompt = torch.tensor([[97]])
        for temp in (0.0, 0.6):
            for invalid in (float("nan"), float("inf"), -float("inf")):
                scores = torch.zeros(1, 1, self.tok.size)
                scores[..., 97] = invalid
                with self.subTest(temp=temp, invalid=invalid), patch.object(
                    self.model, "forward", return_value=(scores, None)
                ):
                    with self.assertRaisesRegex(FloatingPointError, "next-token"):
                        self.model.generate(prompt, 1, temperature=temp)
                    self.assertTrue(self.model.training)
                    self.assertEqual(scores[0, 0, SPECIAL["user"]].item(), 0)
