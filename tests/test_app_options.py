from nuer_app.options import *
import unittest


class Tests(unittest.TestCase):
    def test_verify_deterministic_defaults(self):
        self.assertEqual(parse({}),("v4",48,0))
