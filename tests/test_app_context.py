from nuer_app.context import *


class Tok:
    def encode(self, text):
        return list(range(len(text)))


import unittest


class Tests(unittest.TestCase):
    def test_subtract_completion_reserve(self):
        self.assertEqual(budget(256, 48), 208)

    def test_reject_no_output_space(self):
        self.assertRaises(ValueError, budget, 256, 0)

    def test_reject_context_exhaustion(self):
        self.assertRaises(ValueError, budget, 48, 48)

    def test_reject_empty_history(self):
        self.assertRaises(ValueError, validate, [])

    def test_reject_assistant_final_role(self):
        self.assertRaises(ValueError, validate, ["a", "b"])

    def test_trim_whole_turns(self):
        self.assertEqual(list(candidates(["a", "b", "c"]))[-1], (2, ["c"]))

    def test_keep_short_prompts_intact(self):
        self.assertEqual(fit(Tok(), ["a"], 8)[1], 0)

    def test_report_omitted_message_count(self):
        self.assertEqual(pack(Tok(), ["aaa", "b", "x"], 6, 1)[1]["omitted_messages"], 2)

    def test_reject_oversized_latest_prompt(self):
        self.assertRaises(ValueError, fit, Tok(), ["xxxx"], 3)

    def test_detect_whitespace_before_trimming(self):
        self.assertRaises(ValueError, check_text, [" "])

    def test_propagate_unexpected_tokenizer_errors(self):
        from unittest.mock import patch

        with patch(
            "nuer_app.context.prompt", side_effect=ValueError("Invalid vocabulary")
        ):
            with self.assertRaisesRegex(ValueError, "Invalid vocabulary"):
                fit(Tok(), ["a", "b", "c"], 128)

    def test_preserve_longest_suffix_and_avoid_repeated_tokenization(self):
        from unittest.mock import Mock

        turns = ["x", "y"] * 13 + ["oversized", "reply", "Ɣän", "i̱", "ŋ"]
        tok = Mock(wraps=Tok())
        expected = prompt(Tok(), turns[-3:], 256)
        self.assertEqual(fit(tok, turns, len(expected)), (expected, 28))
        self.assertEqual(tok.encode.call_count, 5)
        for limit in range(4, 120):
            for offset, suffix in candidates(turns):
                reference = attempt(Tok(), suffix, limit)
                if reference is not None:
                    self.assertEqual(fit(Tok(), turns, limit), (reference, offset))
                    break
