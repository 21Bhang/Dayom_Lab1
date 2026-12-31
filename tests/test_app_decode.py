from nuer_app.decode import *


class Tok:
    vocab = {20: "ŋ".encode(), 21: b"\xc9"}


import unittest


class Tests(unittest.TestCase):
    def test_reject_missing_prompt(self):
        self.assertRaises(ValueError, tensor, [])

    def test_keep_batch_dimension(self):
        self.assertEqual(tuple(tensor([2, 3]).shape), (1, 2))

    def test_use_integer_token_type(self):
        self.assertEqual(tensor([1]).dtype, torch.long)

    def test_treat_tiny_temperatures_as_greedy(self):
        self.assertEqual(scale(1e-10), 0)

    def test_keep_normal_sampling_settings(self):
        self.assertEqual(scale(0.6), 0.6)

    def test_exclude_prompt_prefix(self):
        self.assertEqual(suffix(tensor([2, 3, 4]), 2), [4])

    def test_recognize_end_marker(self):
        self.assertEqual(finish([SPECIAL["end"]]), "stop")

    def test_recognize_exhausted_limit(self):
        self.assertEqual(finish([20]), "length")

    def test_decode_nuer_letter(self):
        self.assertEqual(text(Tok(), [20]), "ŋ")

    def test_discard_trailing_partial_character(self):
        self.assertEqual(result(Tok(), [20, 21]), ("ŋ", 2, "length"))

    def test_count_the_stop_token_without_rendering_it(self):
        self.assertEqual(result(Tok(), [20, SPECIAL["end"]]), ("ŋ", 2, "stop"))

    def test_cap_withholds_only_an_unfinished_utf8_sequence(self):
        from nuer_bpe import Tokenizer

        tok = Tokenizer([])
        prefix = list("Ɣän i̱�".encode())
        for char in ("ɛ", "̱", "…", "🦁"):
            raw = list(char.encode())
            for length in range(1, len(raw)):
                self.assertEqual(text(tok, prefix + raw[:length]), "Ɣän i̱�")
            self.assertEqual(text(tok, prefix + raw), "Ɣän i̱�" + char)
        self.assertEqual(text(tok, [97, 255]), "a�")
        self.assertEqual(text(tok, [97, 201, SPECIAL["end"]]), "a�")
