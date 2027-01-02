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

    def test_require_one_decimal_length(self):
        from http.client import HTTPMessage

        for length in ("+9", "1_0", "٣", "x" * 80):
            with self.assertRaisesRegex(ValueError, "^Invalid request size$"):
                size({"Content-Length": length})
        headers = HTTPMessage()
        headers["Content-Length"] = "3"
        headers["content-length"] = "3"
        self.assertRaises(ValueError, size, headers)
        self.assertRaises(ValueError, size, {"Content-Length": "3", "Transfer-Encoding": ""})
        self.assertEqual(size({"Content-Length": " 003\t"}), 3)

    def test_reject_ambiguous_json_before_generation(self):
        from io import BytesIO
        from unittest.mock import Mock

        for body in (b'{"model":"v4","model":"v5"}',
                     b'{"messages":[{"content":"a","content":"b"}]}',
                     b'{"temperature":NaN}', b'{"temperature":Infinity}'):
            handler = Mock(path=routes.CHAT, rfile=BytesIO(body))
            handler.headers = {"Content-Length": str(len(body))}
            Handler.complete(handler)
            handler.server.service.complete.assert_not_called()
            handler.respond.assert_called_once_with(400, routes.error("Invalid JSON text"))

    def test_valid_json_reaches_service_unchanged(self):
        from io import BytesIO
        from unittest.mock import Mock

        body = '{"messages":[{"role":"user","content":"ŋi̱"}]}'.encode()
        handler = Mock(path=routes.CHAT, rfile=BytesIO(body))
        handler.headers = {"Content-Length": str(len(body))}
        Handler.complete(handler)
        handler.server.service.complete.assert_called_once_with(json.loads(body))

    def test_client_cancellation_during_response_is_not_a_generation_failure(self):
        from io import BytesIO
        from unittest.mock import Mock

        for error in (BrokenPipeError, ConnectionResetError, OSError):
            handler = Mock(path=routes.CHAT, rfile=BytesIO(b"{}"))
            handler.headers = {"Content-Length": "2"}
            handler.respond.side_effect = error
            if error is OSError:
                self.assertRaises(OSError, Handler.complete, handler)
            else:
                Handler.complete(handler)
                self.assertIs(handler.close_connection, True)
            handler.respond.assert_called_once()

    def test_incomplete_upload_never_starts_generation(self):
        from io import BytesIO
        from unittest.mock import Mock

        body = '{"messages":[{"role":"user","content":"ŋ"}]}'.encode()
        for failure, code in [(None, 400), (TimeoutError, 408), (ConnectionResetError, None)]:
            handler = Mock(path=routes.CHAT, rfile=BytesIO(body))
            handler.headers = {"Content-Length": str(len(body) + 1)}
            if failure:
                handler.rfile = Mock()
                handler.rfile.read.side_effect = failure
            Handler.complete(handler)
            handler.server.service.complete.assert_not_called()
            self.assertIs(handler.close_connection, True)
            if code:
                handler.respond.assert_called_once()
                self.assertEqual(handler.respond.call_args.args[0], code)
            else:
                handler.respond.assert_not_called()

    def test_generation_timeout_is_not_an_upload_timeout(self):
        from io import BytesIO
        from unittest.mock import Mock

        handler = Mock(path=routes.CHAT, rfile=BytesIO(b"{}"))
        handler.headers = {"Content-Length": "2"}
        handler.server.service.complete.side_effect = TimeoutError
        Handler.complete(handler)
        handler.respond.assert_called_once_with(500, routes.error("Generation failed"))
