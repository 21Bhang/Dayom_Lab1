import unittest
from checks.package_app import CORE, BACK, WEB, SUPPORT, GUIDES, source
from nuer_app.main import FILES


class DistributionTests(unittest.TestCase):
    def test_unique(self):
        names=CORE+BACK+WEB+SUPPORT+GUIDES
        self.assertEqual(len(names),len(set(names)))
    def test_assets(self):
        self.assertEqual({p.split("/")[-1] for p in WEB},set(FILES))
