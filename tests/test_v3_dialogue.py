import unittest

try:
    from benchmarks.dialogue_screen import cases, screen
    from benchmarks.dialogue_run import converse
    from benchmarks.dialogue_metrics import summarize
    from benchmarks.dialogue_ratings import reconcile, DIMENSIONS
except ModuleNotFoundError as exc:
    if exc.name != "torch":
        raise
    raise unittest.SkipTest("PyTorch required") from exc


class DialogueTest(unittest.TestCase):
    def test_freeze(self):
        self.assertEqual(len(cases()), 100)
        self.assertEqual(sum(len(r["users"]) for r in cases()), 140)

    def test_overlap(self):
        rows = [{"id": "T", "users": ["a b c d e f"]}]
        for text in ["A, B c D e F!", "x b c d e f y"]:
            with self.assertRaises(ValueError):
                screen(rows, [text])

    def test_actual_context(self):
        observed = []

        def respond(history):
            observed.append(history)
            return "reply", False

        converse(["one", "two"], respond)
        self.assertEqual(observed, [["one"], ["one", "reply", "two"]])
        self.assertEqual(len(converse(["one", "two"], lambda _: ("", False))), 1)

    def test_word_boundary_and_copy(self):
        rows = [
            dict(
                task="copy",
                target="i̱",
                users=["q"],
                pair="",
                replies=[dict(text="i", capped=False)],
            ),
            dict(
                task="recall",
                target="Bor",
                users=["q"],
                pair="",
                replies=[dict(text="born", capped=False)],
            ),
        ]
        result = summarize(rows, {"born"})
        self.assertEqual(result["tasks"]["copy"]["exact_copy"], 0)
        self.assertEqual(result["tasks"]["recall"]["target_word"], 0)
        self.assertEqual(result["all_turns"]["training_match"], 1)

    def test_pending_and_disagreement(self):
        a = {"T": dict(valid="yes", **dict.fromkeys(DIMENSIONS, "5"))}
        b = {"T": dict(a["T"], spelling="")}
        groups = {"T": "passage"}
        self.assertEqual(reconcile(a, b, groups)["pending"], ["T"])
        b["T"]["spelling"] = "3"
        self.assertEqual(reconcile(a, b, groups)["disputed"], ["T"])
        b["T"]["spelling"] = "4"
        self.assertEqual(reconcile(a, b, groups)["provisional_passes"], {"passage": 1})

    def test_ensure_conversation_identifiers_are_unique(self):
        ids = [r["id"] for r in cases()]
        self.assertEqual(len(ids), len(set(ids)))

    def test_rating_sheet_schema_and_alignment(self):
        import csv
        from pathlib import Path
        from tempfile import TemporaryDirectory
        from benchmarks.dialogue_ratings import load, FIELDS

        groups = {"T": "passage"}
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / "reader.csv"
            values = ["T", "passage", "User: ɛ\nAssistant: ŋ"] + [""] * (len(FIELDS) - 3)

            def read(header, row):
                with path.open("w", newline="", encoding="utf-8-sig") as stream:
                    csv.writer(stream).writerows([header, row])
                return load(path, groups)

            original = read(FIELDS, values)
            for header, row in [
                (FIELDS[:-1] + ["valid"], values),
                (FIELDS, values[:-1]),
                (FIELDS, values + ["extra"]),
                (FIELDS, [*values[:2], " ", *values[3:]]),
                (FIELDS, ["T", "spelling", *values[2:]]),
            ]:
                with self.assertRaises(ValueError):
                    read(header, row)
            changed = read(FIELDS, [*values[:2], "other", *values[3:]])
            with self.assertRaisesRegex(ValueError, "Different conversations"):
                reconcile(original, changed, groups)
            self.assertEqual(reconcile(original, original, groups)["pending"], ["T"])

    def test_missing_final_replies_are_failures_not_pending_scores(self):
        for marker in ("[empty]", "[blocked]"):
            for score in ("", "5"):
                row = dict(valid="yes", conversation="User: ŋ\nAssistant: " + marker,
                           **dict.fromkeys(DIMENSIONS, score))
                sheet = {"T": row}
                result = reconcile(sheet, sheet, {"T": "everyday"})
                self.assertEqual(result["unanswered"], ["T"])
                self.assertTrue(result["complete"])
                self.assertFalse(result["provisional_passes"])
                row["valid"] = ""
                result = reconcile(sheet, sheet, {"T": "everyday"})
                self.assertEqual(result["pending"], ["T"])
