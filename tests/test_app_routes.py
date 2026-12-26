from nuer_app.routes import *
from unittest.mock import Mock
import unittest


class Tests(unittest.TestCase):
    def test_check_health_status(self):
        self.assertEqual(get(Mock(),HEALTH)[0],200)

    def test_show_unready_empty_service(self):
        self.assertFalse(health(Mock(models={}))["ready"])

    def test_show_installed_service_readiness(self):
        self.assertTrue(health(Mock(models={"v4":1}))["ready"])
