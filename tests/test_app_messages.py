from nuer_app.messages import *
import unittest


class Tests(unittest.TestCase):
    def test_compose_combining_vowel_marks(self):
        self.assertEqual(content("a\u0308"),"ä")
