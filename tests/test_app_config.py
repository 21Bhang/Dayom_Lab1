from nuer_app.config import *
import unittest


class Tests(unittest.TestCase):
    def test_keep_inference_on_loopback(self):
        self.assertEqual(HOST,"127.0.0.1")
