from nuer_app.options import *
import unittest


class Tests(unittest.TestCase):
    def test_verify_deterministic_defaults(self):
        self.assertEqual(parse({}), ("v4", 48, 0))

    def test_select_alternative_model(self):
        self.assertEqual(parse(dict(model="v5"))[0], "v5")

    def test_block_model_paths(self):
        self.assertRaises(ValueError, model, "../v4")

    def test_reject_unknown_settings(self):
        self.assertRaises(ValueError, parse, {"seed": 1})

    def test_require_object_payload(self):
        self.assertRaises(ValueError, parse, [])

    def test_reject_nonfinite_temperature(self):
        self.assertRaises(ValueError, temperature, float("nan"))

    def test_reject_negative_sampling(self):
        self.assertRaises(ValueError, temperature, -1)

    def test_reject_boolean_sampling(self):
        self.assertRaises(ValueError, temperature, True)

    def test_enforce_token_upper_bound(self):
        self.assertRaises(ValueError, limit, 97)

    def test_accept_single_token_budget(self):
        self.assertEqual(limit(1), 1)

    def test_accept_maximum_sampling_and_token_settings_together(self):
        self.assertEqual(
            parse(dict(temperature=1, max_tokens=96, model="v5")), ("v5", 96, 1.0)
        )
