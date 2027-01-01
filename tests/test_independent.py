import unittest

try:
    from benchmarks.benchmark_metrics import flags, summarize
    from benchmarks.benchmark_screen import read_cases, CASES, digest
except ModuleNotFoundError as exc:
    if exc.name != "torch":
        raise
    raise unittest.SkipTest("Install PyTorch to run benchmark tests") from exc


def row(output, group="passage", target="Bor", pair=""):
    return dict(group=group, output=output, target=target, pair=pair, capped=False)


class BenchmarkTests(unittest.TestCase):
    def test_frozen_balance(self):
        self.assertEqual(len(read_cases()), 100)
        self.assertEqual(
            digest(CASES), CASES.with_suffix(".sha256").read_text().split()[0]
        )

    def test_whole_word(self):
        self.assertEqual(flags(row("BOR!"), set())["anchor"], 1)
        self.assertEqual(flags(row("born"), set())["anchor"], 0)
        self.assertNotIn("anchor", flags(row("Bor", target=""), set()))

    def test_spelling(self):
        self.assertEqual(flags(row("a\u0308", "spelling", "ä"), set())["copy_exact"], 1)
        self.assertEqual(flags(row("i", "spelling", "i̱"), set())["copy_exact"], 0)
        self.assertEqual(flags(row(".", "spelling", "i̱"), set())["punctuation_only"], 1)

    def test_repetition(self):
        self.assertTrue(flags(row("a b c a b c"), set())["repeated"])
        self.assertFalse(flags(row("a b c a b"), set())["repeated"])

    def test_blank_pair_is_not_evidence_of_robustness(self):
        data = summarize(
            [row("", "variation", "", "1"), row(" ", "variation", "", "1")], set()
        )
        self.assertEqual(data["both_empty"], 1)
        self.assertEqual(data["total"]["no_letters"], 2)

    def test_check_anchor_recognition_across_nuer_punctuation(self):
        self.assertTrue(flags(row("«Ɣän!»", target="Ɣän"), set())["anchor"])
        self.assertFalse(flags(row("Ɣäna", target="Ɣän"), set())["anchor"])

    def test_pair_identity_respects_nfc_and_distinguishes_missing_answers(self):
        pairs = [("Ɣa\u0308n", "Ɣän "), ("i", "i̱"), ("", " "), ("", "ŋ")]
        rows = [
            row(text, "variation", "", str(i))
            for i, pair in enumerate(pairs) for text in pair
        ]
        result = summarize(rows, set())
        self.assertEqual(result["identical_pairs"], 2)
        self.assertEqual(result["identical_nonempty_pairs"], 1)
        self.assertEqual(result["both_empty"], 1)
        self.assertEqual(result["one_empty"], 1)
        with self.assertRaisesRegex(ValueError, "two outputs"):
            summarize(rows[:-1], set())

    def test_scoring_checks_frozen_digest_and_generated_fields(self):
        import json
        from tempfile import TemporaryDirectory
        from pathlib import Path
        from unittest.mock import patch
        from benchmarks.benchmark_metrics import answers

        with TemporaryDirectory() as tmp:
            folder = Path(tmp)
            rows = [dict(r, output="ɛ", capped=False) for r in read_cases()]
            path = folder / "answers.json"
            payload = dict(rows=rows, cases=digest(CASES))
            path.write_text(json.dumps(payload))
            self.assertEqual(answers(folder), rows)
            for field, value in [("capped", "false"), ("output", None)]:
                broken = [dict(rows[0], **{field: value}), *rows[1:]]
                path.write_text(json.dumps(dict(payload, rows=broken)))
                with self.assertRaisesRegex(ValueError, "generated output"):
                    answers(folder)
            path.write_text(json.dumps(dict(payload, cases="changed")))
            with patch("benchmarks.benchmark_screen.digest", return_value="changed"):
                with self.assertRaisesRegex(ValueError, "Changed challenge"):
                    answers(folder)

    def test_screen_streams_expansion_through_last_row(self):
        import json
        from tempfile import TemporaryDirectory
        from pathlib import Path
        from unittest.mock import patch
        from benchmarks.benchmark_screen import ROOT, screen, expansion_text

        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            extra = root / "extra.jsonl"
            manifest = root / "expansion.json"
            metrics = root / "metrics.json"
            first = '{"text":"ŋ"}\n'
            extra.write_text(first + "{", encoding="utf8")
            from contextlib import closing
            with closing(expansion_text(extra)) as stream:
                self.assertEqual(next(stream), "ŋ")
                with self.assertRaises(json.JSONDecodeError):
                    next(stream)
            extra.write_text(first + '{"text":"Ɣän ɛ"}\n', encoding="utf8")
            manifest.write_text(json.dumps(dict(extra_sha256=digest(extra))))
            config = dict(expansion=digest(manifest),
                          manifest=digest(ROOT / "data/nus/splits/manifest.json"))
            metrics.write_text(json.dumps(dict(config=config)))
            with patch("benchmarks.benchmark_screen.frozen", return_value=[]):
                with self.assertRaisesRegex(ValueError, "probe"):
                    screen([dict(id="probe", prompt="Ɣän ɛ")], root, metrics)
                extra.write_bytes(b"")
                with self.assertRaisesRegex(ValueError, "Wrong training expansion"):
                    screen([], root, metrics)
