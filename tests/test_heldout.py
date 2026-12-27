from pathlib import Path
import tempfile
import unittest

from benchmarks.completion_checks import check
from benchmarks.review_nuer import unique, cell


class QualityTests(unittest.TestCase):
    def test_nfc_and_marks(self):
        result = check("A", " a\u0308", "ä", {"a ä"})
        self.assertTrue(result["non_nfc"] and result["exact"] and result["train_match"])
        self.assertFalse(check("A", " i", "i̱", set())["exact"])

    def test_empty_and_repeated(self):
        result = check("A", "", "b", {"a"})
        self.assertTrue(result["empty"])
        self.assertFalse(result["train_match"])
        self.assertEqual(result["word_f1"], 0)
        result = check("A", " b b b b", "b", set())
        self.assertTrue(result["repeated_trigram"])
        self.assertAlmostEqual(result["word_f1"], 0.4)

    def test_deduplicate(self):
        row = dict(prompt="A", generated=" b")
        self.assertEqual(unique([row, row]), [row])
        with self.assertRaises(ValueError):
            unique([row, dict(prompt="A", generated=" c")])
        self.assertEqual(cell("=1"), "'=1")

    def test_digest_guard(self):
        try:
            from benchmarks.heldout_data import checked
        except ModuleNotFoundError as e:
            if e.name == "torch":
                self.skipTest("Install requirements-gpt.txt")
            raise
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "invalid"
            path.write_bytes(b"wrong")
            with self.assertRaises(ValueError):
                checked(path, "invalid")

    def test_padding_and_end_scores(self):
        try:
            import torch
        except ModuleNotFoundError:
            self.skipTest("Install requirements-gpt.txt")
        from benchmarks.heldout_scores import score

        class EndOnly(torch.nn.Module):
            def forward(self, ids):
                logits = torch.zeros(*ids.shape, 259)
                logits[..., 258] = 1
                return logits, None

        s = score(EndOnly(), [[258, 1, 258], [258, 2, 3, 258]])
        self.assertEqual((s["targets"], s["text_targets"]), (5, 3))
        self.assertEqual((s["correct"], s["text_correct"]), (2, 0))

    def test_require_perfect_word_agreement_for_identical_nuer_text(self):
        result = check("Malɛ", " Ɣän ŋɛ", "Ɣän ŋɛ", set())
        self.assertTrue(result["exact"])
        self.assertEqual(result["word_f1"], 1)
