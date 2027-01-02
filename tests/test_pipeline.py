import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from core.ingestion_pipeline import apply_filter_terms, clean_text, make_record
from core.sentiment_analyzer import LexiconSentimentProvider, analyze_sentiment
from core.translation_engine import translate_text


def run_cli(source, output, *options):
    script = Path(__file__).resolve().parents[1] / "run_pipeline.py"
    return subprocess.run(
        [sys.executable, script, "--lang", "nus", "--input", source,
         "--output", output, *options],
        cwd=source.parent, capture_output=True, text=True, encoding="utf-8",
    )


class PipelineTests(unittest.TestCase):
    def test_preserves_nuer_orthography_and_cleans_social_noise(self):
        self.assertEqual(
            clean_text(" @user  ä ö ɛ ɔ https://example.org 🙂 #hello "),
            "ä ö ɛ ɔ hello",
        )

    def test_mask_matches_whole_terms_case_insensitively(self):
        result = apply_filter_terms("Badword badwordish", ["Badword"], "mask")
        self.assertEqual(result.text, "[FILTERED] badwordish")
        self.assertEqual(result.matches, ("Badword",))

    def test_exclude_and_keep_modes(self):
        excluded = apply_filter_terms("example term here", ["term"], "exclude")
        kept = apply_filter_terms("example term here", ["term"], "keep")
        self.assertEqual(excluded.text, "")
        self.assertEqual(kept.text, "example term here")
        self.assertEqual(excluded.matches, ("term",))

    def test_output_uses_common_schema(self):
        record = make_record({"text": "ä ɔ"}, language_code="nus")
        self.assertEqual(record["language_code"], "nus")
        self.assertEqual(record["cleaned_text"], "ä ɔ")
        self.assertIsNone(record["english_translation"])
        self.assertIn("toxicity_score", record["annotations"])

    def test_unconfigured_providers_do_not_fabricate_results(self):
        self.assertIsNone(translate_text("text", "nus", "eng"))
        self.assertIsNone(analyze_sentiment("text", "nus")["sentiment"])

    def test_preserve_nuer_letters_through_text_cleanup(self):
        self.assertEqual(clean_text("  Ɣän   i̱ ŋɛ ɔ  "), "Ɣän i̱ ŋɛ ɔ")

    def test_marked_words_have_distinct_boundaries(self):
        text = "i̱ ji̱n i Ɣa\u0308n"
        result = apply_filter_terms(text, ["i", "n", "ƔÄN", "Ɣän"])
        self.assertEqual(result.text, "i̱ ji̱n [FILTERED] [FILTERED]")
        self.assertEqual(result.matches, ("i", "ƔÄN"))
        self.assertEqual(apply_filter_terms(text, ["Ɣän"], "keep").text, text)
        self.assertEqual(apply_filter_terms("i̱", ["i"], "exclude").text, "i̱")

    def test_overlap_masks_all_covered_text_only_once(self):
        result = apply_filter_terms("x y z", ["x y", "y z", "FILTERED"])
        self.assertEqual(result.text, "[FILTERED]")
        self.assertEqual(result.matches, ("x y", "y z"))
        self.assertEqual(apply_filter_terms("ŋ ŋ ŋ", ["ŋ ŋ"]).text, "[FILTERED]")

    def test_sentiment_preserves_marked_words(self):
        provider = LexiconSentimentProvider(
            {"nus": {"positive": ["i̱", "Ɣa\u0308n"], "negative": ["i"]}}
        )
        for text, expected in [
            ("I̱!", "positive"), ("i", "negative"), ("ƔÄN", "positive"),
            ("ji̱n", None), ("i̱, i", "neutral"), ("i i̱ I̱", "positive"),
        ]:
            with self.subTest(text=text):
                self.assertEqual(provider.classify(text, "nus")["sentiment"], expected)

    def test_social_noise_cannot_leave_handle_fragments_or_fuse_words(self):
        text = "ŋ👩🏾‍💻ɛ @ji̱n #Ɣän"
        self.assertEqual(clean_text(text), "ŋ ɛ Ɣän")
        self.assertEqual(clean_text(text, remove_emoji=False), "ŋ👩🏾‍💻ɛ Ɣän")
        self.assertEqual(clean_text("i̱@example.org ❤️ ji̱n"), "i̱@example.org ji̱n")

    def test_explicit_config_must_be_readable_and_separate_from_output(self):
        with tempfile.TemporaryDirectory() as root:
            source, config, output = (Path(root) / name for name in ("in", "cfg", "out"))
            source.write_text('{"text":"ŋ"}', encoding="utf-8")
            output.write_text("original")
            for bad in (None, '{"filter_mode":[]}', '{"filter_terms":[],"filter_terms":[]}'):
                if bad:
                    config.write_text(bad)
                result = run_cli(source, output, "--config", config)
                self.assertEqual(result.returncode, 2)
                self.assertNotIn("Traceback", result.stderr)
                self.assertEqual(output.read_text(), "original")
            config.write_text("{}", encoding="utf-8-sig")
            self.assertEqual(run_cli(source, config, "--config", config).returncode, 2)
            self.assertEqual(config.read_text(encoding="utf-8-sig"), "{}")
            self.assertEqual(run_cli(source, output, "--config", config).returncode, 0)
            self.assertEqual(json.loads(output.read_text(encoding="utf-8"))["cleaned_text"], "ŋ")

    def test_bad_records_do_not_replace_output_or_echo_private_text(self):
        with tempfile.TemporaryDirectory() as root:
            source, output = Path(root) / "source", Path(root) / "existing"
            output.write_text("original")
            for row in [
                '{}', '{"text":null}', '{"text":[]}', '{"text":"secret","raw_text":1}',
                '{"text":"secret","text":"x"}', '{"text":"secret","id":NaN}',
                '{"text":"secret","n":1e999}', r'{"text":"secret\ud800"}', '[' * 1500,
            ]:
                source.write_text('{"text":"ŋ"}\n\n' + row, encoding="utf-8-sig")
                result = run_cli(source, output)
                self.assertEqual(result.returncode, 2)
                self.assertIn("source:3:", result.stderr)
                self.assertNotIn("secret", result.stderr)
                self.assertNotIn("Traceback", result.stderr)
                self.assertEqual(output.read_text(), "original")
                self.assertFalse(list(Path(root).glob("*.tmp")))

    def test_clean_only_omits_raw_values_metadata_and_excluded_rows(self):
        from core.corpus_source import read_source

        with tempfile.TemporaryDirectory() as root:
            source, config, output = (Path(root) / name for name in ("in", "cfg", "out.jsonl"))
            config.write_text('{"filter_terms":["secret"]}')
            source.write_text(
                '{"raw_text":"@user ŋ secret","metadata":{"name":"secret"}}\n'
                '{"text":"🙂"}\n{"text":"Ɣän","english_translation":"secret"}',
                encoding="utf-8",
            )
            for mode, expected in [("mask", ["ŋ [FILTERED]", "Ɣän"]), ("exclude", ["Ɣän"])]:
                result = run_cli(source, output, "--config", config, "--clean-only",
                                 "--filter-mode", mode)
                self.assertEqual(result.returncode, 0, result.stderr)
                rows = output.read_text(encoding="utf-8").splitlines()
                self.assertEqual(list(map(json.loads, rows)), [{"text": t} for t in expected])
                self.assertEqual(list(read_source(output, "text")), expected)
            result = run_cli(source, output, "--clean-only", "--analyze-sentiment")
            self.assertEqual(result.returncode, 2)


if __name__ == "__main__":
    unittest.main()
