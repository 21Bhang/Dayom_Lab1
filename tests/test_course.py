import hashlib
import unittest
from collections import Counter
from pathlib import Path
from tempfile import TemporaryDirectory

from core.course_import import read_course, export_course

ROOT = Path(__file__).resolve().parents[1] / "data/nus"
CSV = ROOT / "raw/english_to_nuer.csv"


class CourseTests(unittest.TestCase):
    def test_snapshot(self):
        digest = (ROOT / "course.sha256").read_text().split()[0]
        self.assertEqual(hashlib.sha256(CSV.read_bytes()).hexdigest(), digest)
        rows = list(read_course(CSV))
        self.assertEqual(len(rows), 4253)
        self.assertEqual(len({r["topic_id"] for r in rows}), 350)
        lessons = {(r["category"], r["topic_id"]) for r in rows}
        self.assertEqual(
            Counter(c for c, _ in lessons),
            {
                "Learn to Build Sentences": 248,
                "Learn Everyday Phrases": 26,
                "Learn Essential Words": 25,
                "Learn Spoken Grammar": 51,
            },
        )

    def test_reject_invalid_inputs(self):
        header = "topic_id,category,lesson_title,item_number,english,nuer\n"
        item = "1,A,B,1,I,Ɣän\n"
        with TemporaryDirectory() as folder:
            path = Path(folder) / "test.csv"
            for content in [
                "wrong",
                header,
                header + item * 2,
                header + "1,A,B,1,I,\n",
                header + "1,A,B\n",
            ]:
                path.write_text(content, encoding="utf-8")
                with self.assertRaises(ValueError):
                    list(read_course(path))

    def test_export(self):
        import json

        with TemporaryDirectory() as folder:
            dest = Path(folder) / "out"
            export_course(CSV, dest)
            with self.assertRaises(FileExistsError):
                export_course(CSV, dest)
            with (dest / "pairs.jsonl").open(encoding="utf-8") as f:
                pairs = list(map(json.loads, f))
            with (dest / "exercises.jsonl").open(encoding="utf-8") as f:
                blanks = list(map(json.loads, f))
            rows = list(read_course(CSV))
            self.assertEqual(len(pairs), 4206)
            self.assertEqual(len(blanks), 47)
            self.assertEqual(blanks, [r for r in rows if not r["nuer"].strip()])
            self.assertEqual(
                [(p["text"], p["english_translation"]) for p in pairs],
                [(r["nuer"], r["english"]) for r in rows if r["nuer"].strip()],
            )

    def test_check_the_number_of_untranslated_exercises(self):
        rows = [r for r in read_course(CSV) if not r["nuer"]]
        self.assertEqual(len(rows), 47)
        self.assertTrue(all("Exercise" in r["lesson_title"] for r in rows))

    def test_ambiguous_course_ids_stop_export_before_writing(self):
        header = "topic_id,category,lesson_title,item_number,english,nuer\n"
        with TemporaryDirectory() as folder:
            source = Path(folder) / "course.csv"
            dest = Path(folder) / "output"
            for other in ("01,A,B,1", "1,A,B,01", "1,A,B,١", "1,C,B,2", "1,A,C,2"):
                with self.subTest(other=other):
                    source.write_text(
                        header + "1,A,B,1,I,Ɣän\n" + other + ",I,Ɣän\n", encoding="utf-8"
                    )
                    with self.assertRaisesRegex(ValueError, "line 3"):
                        export_course(source, dest)
                    self.assertFalse(dest.exists())
