from nuer_app.weights import *
from unittest.mock import patch,Mock
from tempfile import TemporaryDirectory
from pathlib import Path
import unittest


class Tests(unittest.TestCase):
    def test_require_both_configured_identities(self):
        self.assertEqual(set(VERSIONS),set(MODELS))

    def test_require_distinct_checkpoint_hashes(self):
        self.assertNotEqual(VERSIONS["v4"],VERSIONS["v5"])
