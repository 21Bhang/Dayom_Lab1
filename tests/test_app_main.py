from nuer_app.main import *
from http.client import HTTPConnection
from unittest.mock import Mock


def fetch(path):
    from threading import Thread

    with server(Mock(), 0, {"/": (b"ok", "text/html")}) as app:
        Thread(target=app.handle_request, daemon=True).start()
        c = HTTPConnection(app.host, timeout=3)
        c.request("GET", path)
        r = c.getresponse()
        r.read()
        c.close()
        return r


import unittest


class Tests(unittest.TestCase):
    def test_select_default_port(self):
        self.assertEqual(arguments([]).port, 8787)

    def test_accept_custom_port(self):
        self.assertEqual(arguments(["--port", "9090"]).port, 9090)

    def test_serve_root_document(self):
        self.assertEqual(fetch("/").status, 200)

    def test_check_document_type(self):
        self.assertEqual(fetch("/").headers.get_content_type(), "text/html")

    def test_deny_model_files(self):
        self.assertEqual(fetch("/runs/v5/best.pt").status, 404)

    def test_deny_traversal(self):
        self.assertEqual(fetch("/../README.md").status, 404)

    def test_deny_hidden_files(self):
        self.assertEqual(fetch("/.git/config").status, 404)

    def test_keep_unknown_paths_json(self):
        self.assertEqual(
            fetch("/unknown").headers.get_content_type(), "application/json"
        )

    def test_block_framing(self):
        self.assertIn(
            "frame-ancestors", fetch("/").getheader("Content-Security-Policy")
        )

    def test_enable_mime_protection(self):
        self.assertEqual(fetch("/").getheader("X-Content-Type-Options"), "nosniff")

    def test_verify_all_browser_assets_resolve_with_declared_mime_types(self):
        bundle = assets()
        for name, mime in FILES.items():
            data, actual = bundle["/" if name == "index.html" else "/" + name]
            self.assertTrue(data)
            self.assertEqual(actual, mime)
