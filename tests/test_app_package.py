import unittest
from checks.package_app import CORE, BACK, WEB, SUPPORT, GUIDES, source
from nuer_app.main import FILES


class DistributionTests(unittest.TestCase):
    def test_unique(self):
        names=CORE+BACK+WEB+SUPPORT+GUIDES
        self.assertEqual(len(names),len(set(names)))
