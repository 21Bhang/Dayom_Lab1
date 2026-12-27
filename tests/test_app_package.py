import unittest
from checks.package_app import CORE, BACK, WEB, SUPPORT, GUIDES, source
from nuer_app.main import FILES


class DistributionTests(unittest.TestCase):
    def test_unique(self):
        names = CORE + BACK + WEB + SUPPORT + GUIDES
        self.assertEqual(len(names), len(set(names)))

    def test_assets(self):
        self.assertEqual({p.split("/")[-1] for p in WEB}, set(FILES))

    def test_entry(self):
        self.assertIn("nuer_app/main.py", BACK)
        self.assertIn("nuer_app/web/app.js", WEB)

    def test_present(self):
        for name in CORE + WEB + BACK + SUPPORT:
            self.assertTrue(source(name).is_file())

    def test_databases(self):
        self.assertFalse(
            any("sqlite" in n for n in CORE + BACK + WEB + SUPPORT + GUIDES)
        )

    def test_no_transcripts(self):
        self.assertFalse(
            any(n.endswith(".jsonl") for n in CORE + BACK + WEB + SUPPORT + GUIDES)
        )

    def test_directory(self):
        self.assertRaises(ValueError, source, "nuer_app")

    def test_bpe(self):
        self.assertIn("data/nus/tokenizer.json", SUPPORT)

    def test_guides(self):
        self.assertIn("NUER_CHAT.md", GUIDES)

    def test_escape(self):
        self.assertRaises(ValueError, source, "nuer_app/../model.py")

    def test_exclude_pilot_records_and_training_exports_from_the_app_manifest(self):
        for name in CORE + BACK + SUPPORT + WEB + GUIDES:
            self.assertFalse(
                name.startswith(
                    ("pilot/", "runs/", "data/nus/raw/", "data/nus/splits/")
                ),
                name,
            )
