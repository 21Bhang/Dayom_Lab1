from nuer_app.options import *
import unittest


class Tests(unittest.TestCase):
    def test_verify_deterministic_defaults(self):
        self.assertEqual(parse({}),("v4",48,0))

    def test_select_alternative_model(self):
        self.assertEqual(parse(dict(model="v5"))[0],"v5")

    def test_block_model_paths(self):
        self.assertRaises(ValueError,model,"../v4")
