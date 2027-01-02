import unittest

from core.ingestion_pipeline import apply_filter_terms, clean_text, make_record
from core.sentiment_analyzer import LexiconSentimentProvider, analyze_sentiment
from core.translation_engine import translate_text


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


if __name__ == "__main__":
    unittest.main()
