from nuer_app.messages import *
import unittest


class Tests(unittest.TestCase):
    def test_compose_combining_vowel_marks(self):
        self.assertEqual(content("a\u0308"), "ä")

    def test_preserve_nuer_underline(self):
        self.assertEqual(content(" i̱ "), "i̱")

    def test_reject_system_messages(self):
        self.assertRaises(ValueError, at, dict(role="system", content="x"), 0)

    def test_reject_whitespace_turns(self):
        self.assertRaises(ValueError, content, " ")

    def test_block_embedded_null_characters(self):
        self.assertRaises(ValueError, content, "a\0b")

    def test_reject_extra_role_attributes(self):
        self.assertRaises(ValueError, message, dict(role="user", content="a", id=4))

    def test_reject_non_string_input(self):
        self.assertRaises(ValueError, clean, 3)

    def test_restrict_long_message_histories(self):
        self.assertRaisesRegex(ValueError, "31", parse, [{}] * 33)

    def test_require_user_last(self):
        self.assertRaises(ValueError, parse, [])

    def test_preserve_alternating_history(self):
        self.assertEqual(
            parse([dict(role=r, content=r) for r in ["user", "assistant", "user"]]),
            ["user", "assistant", "user"],
        )

    def test_apply_character_limits_after_nuer_normalization(self):
        self.assertEqual(content("a\u0308" * 1200), "ä" * 1200)
        self.assertRaises(ValueError, content, "a\u0308" * 1201)
