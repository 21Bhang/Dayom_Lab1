from nuer_app.config import *
import unittest


class Tests(unittest.TestCase):
    def test_keep_inference_on_loopback(self):
        self.assertEqual(HOST, "127.0.0.1")

    def test_allow_temporary_test_ports(self):
        self.assertEqual(port(0), 0)

    def test_check_highest_valid_port(self):
        self.assertEqual(port(65535), 65535)

    def test_reject_negative_ports(self):
        self.assertRaises(ValueError, port, -1)

    def test_reject_overflowing_port_numbers(self):
        self.assertRaises(ValueError, port, 65536)

    def test_reject_boolean_ports(self):
        self.assertRaises(ValueError, port, True)

    def test_keep_application_separate_from_pilot(self):
        self.assertNotEqual(PORT, 8765)

    def test_require_odd_input_message_count(self):
        self.assertEqual(MAX_MESSAGES % 2, 1)

    def test_verify_both_model_names(self):
        self.assertEqual(MODELS, ("v4", "v5"))

    def test_keep_browser_assets_under_application_root(self):
        self.assertTrue(WEB.is_relative_to(ROOT))

    def test_reject_noninteger_port_values(self):
        for value in (1.0, "8787", None):
            self.assertRaises(ValueError, port, value)
