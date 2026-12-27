from nuer_app.weights import *
from unittest.mock import patch, Mock
from tempfile import TemporaryDirectory
from pathlib import Path
import unittest


class Tests(unittest.TestCase):
    def test_require_both_configured_identities(self):
        self.assertEqual(set(VERSIONS), set(MODELS))

    def test_require_distinct_checkpoint_hashes(self):
        self.assertNotEqual(VERSIONS["v4"], VERSIONS["v5"])

    def test_resolve_v4_relative_path(self):
        self.assertEqual(location("v4", Path(".")), Path("runs/v4/best.pt"))

    def test_resolve_v5_checkpoint(self):
        self.assertEqual(location("v5").parent.name, "v5")

    def test_prevent_traversal(self):
        self.assertRaises(ValueError, location, "../../x")

    def test_reject_absent_weights(self):
        with TemporaryDirectory() as d:
            self.assertRaises(FileNotFoundError, verify, "v5", Path(d))

    def test_reject_substituted_weights(self):
        with TemporaryDirectory() as d:
            p = location("v4", Path(d))
            p.parent.mkdir(parents=True)
            p.write_bytes(b"bad")
            self.assertRaises(ValueError, verify, "v4", Path(d))

    def test_check_catalog_context(self):
        m = Mock()
        m.cfg.context = 256
        self.assertEqual(describe("v4", m)["context"], 256)

    def test_expose_experimental_flag(self):
        self.assertTrue(describe("v4", Mock())["experimental"])

    def test_load_both_selected_versions(self):
        with patch("nuer_app.weights.load") as fn:
            load_all()
            self.assertEqual(fn.call_count, 2)

    def test_stop_loading_when_verification_fails(self):
        with (
            patch("nuer_app.weights.verify", side_effect=ValueError("bad digest")),
            patch("nuer_app.weights.load_weights") as loader,
        ):
            self.assertRaises(ValueError, load_all)
            loader.assert_not_called()
