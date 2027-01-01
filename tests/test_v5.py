import json
from pathlib import Path
import tempfile
import unittest

from benchmarks.v5_exposure import exposure
from core.v5_scenes import extract, SCENES
from core.v5_guard import audit
from benchmarks.v5_review import transcript


class SourceTests(unittest.TestCase):
    def test_no_overlap(self):
        spans = [i for _, a, b in SCENES for i in range(a, b)]
        self.assertEqual(len(spans), len(set(spans)))

    def test_preserves_marks_and_time(self):
        rows = [{"nus": s} for s in ["Ja̱l: ŋu?", "Lät: 12:00"]]
        self.assertEqual(
            list(extract(rows, "hotel", 0, 2))[0]["turns"], ["ŋu?", "12:00"]
        )

    def test_odd_scene(self):
        with self.assertRaises(ValueError):
            list(extract([{"nus": "a"}], "x", 0, 1))

    def test_missing_reply(self):
        with self.assertRaises(ValueError):
            list(extract([{"nus": "x"}, {"nus": "Lät:"}], "hotel", 0, 2))

    def test_shared_prompt(self):
        row = dict(group="a", turns=["ɛŋu?", "x"])
        with self.assertRaisesRegex(ValueError, "Shared user"):
            audit(dict(train=[row], test=[dict(row, group="b")]), None)

    def test_exposure_boundaries(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "text"
            p.write_text("\n".join(json.dumps(dict(text=t)) for t in ["mal", "ŋu"]))
            result = exposure([dict(source="s", turns=["mal", "al", "mal ŋu"])], p)
            self.assertEqual(result["s"], [True, False, False])

    def test_no_reference_in_review(self):
        shown = transcript(
            dict(users=["q"], target="secret", outputs=[dict(text="reply")])
        )
        self.assertNotIn("secret", shown)

    def test_keep_multiple_hidden_references_out_of_speaker_transcripts(self):
        shown = transcript(
            dict(
                users=["A", "B"],
                target="private-reference",
                outputs=[dict(text="first"), dict(text="second")],
            )
        )
        self.assertNotIn("private-reference", shown)
        self.assertIn("second", shown)

    def test_blocked_followup_remains_visible_on_blind_sheet(self):
        row = dict(users=["Ɣän", "ŋu?"], outputs=[dict(text=" ")])
        self.assertEqual(
            transcript(row), "User > Ɣän\nReply > [empty]\nUser > ŋu?\nReply > [blocked]"
        )
        with self.assertRaisesRegex(ValueError, "Missing follow-up"):
            transcript(dict(row, outputs=[dict(text="ɛ")]))

    def test_mismatched_sources_do_not_leave_partial_sheets(self):
        from benchmarks.v5_review import prepare

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for name in ("v4", "v5"):
                row = dict(kind="scene", source=name, users=["x"], outputs=[dict(text="a")])
                (root / (name + ".json")).write_text(json.dumps({"records": [row]}))
            with self.assertRaisesRegex(ValueError, "Mismatched"):
                prepare(root, root / "sheets")
            self.assertFalse((root / "sheets").exists())
