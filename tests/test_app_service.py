from nuer_app.service import *
from unittest.mock import Mock


def fake():
    model = Mock()
    model.cfg.context = 256
    tok = Mock()
    tok.encode.return_value = [12]
    return Service({"v4": (model, tok)}, lambda *args: ("Ɣän", 2, "stop"))


DATA = {"messages": [{"role": "user", "content": "Malɛ!"}]}
import unittest


class Tests(unittest.TestCase):
    def test_return_the_generated_reply(self):
        self.assertEqual(fake().complete(DATA)["message"]["content"], "Ɣän")

    def test_label_assistant_output(self):
        self.assertEqual(assistant("x")["role"], "assistant")

    def test_calculate_total_usage(self):
        self.assertEqual(usage(dict(prompt_tokens=5), 4)["total_tokens"], 9)

    def test_report_the_selected_checkpoint(self):
        self.assertEqual(fake().complete(DATA)["model"], "v4")

    def test_preserve_finish_reason(self):
        self.assertEqual(fake().complete(DATA)["finish_reason"], "stop")

    def test_prevent_unavailable_model_calls(self):
        self.assertRaisesRegex(
            ValueError, "Unavailable", fake().complete, dict(DATA, model="v5")
        )

    def test_reject_missing_messages(self):
        self.assertRaises(ValueError, fake().complete, {})

    def test_discover_only_installed_models(self):
        self.assertEqual(len(fake().catalog()), 1)

    def test_leave_requests_unchanged(self):
        d = dict(DATA)
        fake().complete(d)
        self.assertEqual(d, DATA)

    def test_pass_explicit_reply_length(self):
        self.assertEqual(fake().prepare(dict(DATA, max_tokens=12))[2][-2], 12)

    def test_reject_nonalternating_history_before_decoding(self):
        bad = {"messages": [{"role": "user", "content": "a"}] * 3}
        self.assertRaises(ValueError, fake().complete, bad)
