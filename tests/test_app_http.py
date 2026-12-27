from nuer_app.http import *

H = "127.0.0.1:8787"
import unittest


class Tests(unittest.TestCase):
    def test_require_the_configured_host(self):
        self.assertFalse(allowed(H, {}))

    def test_support_local_command_clients(self):
        self.assertTrue(allowed(H, {"Host": H}))

    def test_permit_exact_same_origin(self):
        self.assertTrue(allowed(H, {"Host": H, "Origin": "http://" + H}))

    def test_deny_unrelated_origin(self):
        self.assertFalse(allowed(H, {"Host": H, "Origin": "https://example.org"}))

    def test_reject_null_origins(self):
        self.assertFalse(allowed(H, {"Host": H, "Origin": "null"}))

    def test_require_content_length(self):
        self.assertRaises(ValueError, size, {})

    def test_allow_maximum_body(self):
        self.assertEqual(size({"Content-Length": str(MAX_BYTES)}), MAX_BYTES)

    def test_reject_overlong_body(self):
        self.assertRaises(ValueError, size, {"Content-Length": "65537"})

    def test_reject_ambiguous_transfer_coding(self):
        self.assertRaises(
            ValueError, size, {"Content-Length": "10", "Transfer-Encoding": "chunked"}
        )

    def test_disallow_browser_caching(self):
        self.assertEqual(HEADERS["Cache-Control"], "no-store")

    def test_check_both_sides_of_the_payload_ceiling(self):
        self.assertEqual(size({"Content-Length": str(MAX_BYTES)}), MAX_BYTES)
        self.assertRaises(ValueError, size, {"Content-Length": str(MAX_BYTES + 1)})
