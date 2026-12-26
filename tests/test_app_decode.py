from nuer_app.decode import *
class Tok:
    vocab={20:"ŋ".encode(),21:b"\xc9"}
import unittest


class Tests(unittest.TestCase):
    def test_reject_missing_prompt(self):
        self.assertRaises(ValueError,tensor,[])
