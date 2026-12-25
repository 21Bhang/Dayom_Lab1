import hashlib
import unittest
from collections import Counter
from pathlib import Path
from tempfile import TemporaryDirectory

from course_import import read_course, export_course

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
        self.assertEqual(Counter(c for c, _ in lessons), {
            "Learn to Build Sentences": 248, "Learn Everyday Phrases": 26,
            "Learn Essential Words": 25, "Learn Spoken Grammar": 51})

    def test_reject_invalid_inputs(self):
        header = "topic_id,category,lesson_title,item_number,english,nuer\n"
        item = "1,A,B,1,I,Ɣän\n"
        with TemporaryDirectory() as folder:
            path = Path(folder) / "test.csv"
            for content in ["wrong", header, header + item * 2,
                            header + "1,A,B,1,I,\n", header + "1,A,B\n"]:
                path.write_text(content, encoding="utf-8")
                with self.assertRaises(ValueError):
                    list(read_course(path))
