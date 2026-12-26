from nuer_app.routes import *
from unittest.mock import Mock
import unittest


class Tests(unittest.TestCase):
    def test_check_health_status(self):
        self.assertEqual(get(Mock(),HEALTH)[0],200)
