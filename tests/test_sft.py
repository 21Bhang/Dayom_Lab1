import unittest
from tempfile import TemporaryDirectory
from pathlib import Path

from nuer_bpe import Tokenizer, SPECIAL
from sft_format import encode
from core.sft_sources import phrasebook, quoted, read_pairs
from core.sft_tasks import spelling
from core.prepare_sft import partition


class SFTTests(unittest.TestCase):
    def setUp(self):
        self.tok = Tokenizer.load(
            Path(__file__).resolve().parents[1] / "data/nus/tokenizer.json"
        )

    def test_reply_mask(self):
        turns = ["a", "b", "c", "d"]
        x, y = encode(self.tok, turns, 256)
        self.assertEqual(x, [256, 97, 258, 257, 98, 258, 256, 99, 258, 257, 100])
        self.assertEqual(
            y, [-100, -100, -100, 98, 258, -100, -100, -100, -100, 100, 258]
        )
        self.assertEqual(encode(self.tok, turns[:-1], 256, True), x[:-1])

    def test_invalid(self):
        for turns in ([], ["?"], ["a", " "], ["a" * 300, "b"]):
            with self.assertRaises(ValueError):
                encode(self.tok, turns, 4)

    def test_quoted_only(self):
        valid = dict(
            english='"Question?" said "Answer."', nus="“Ji̱n?” Cuɛ wee, “Ɣän gɔaaä.”"
        )
        single = dict(english='"Question?"', nus='"Ji̱n?"')
        self.assertEqual(
            list(quoted([valid, single]))[0]["turns"], ["Ji̱n?", "Ɣän gɔaaä."]
        )
        self.assertEqual(list(quoted([single])), [])

    def test_spelling_ambiguity(self):
        words = [{"nus": "hëllo hello hëllo"}, {"nus": "wäär wäär"}]
        self.assertEqual([r["turns"][1] for r in spelling(words)], ["wäär"])

    def test_groups(self):
        self.assertEqual(partition("intent:how are the cattle doing"), "validation")
        self.assertEqual(partition("intent:is your family well"), "test")

    def test_padding_and_history(self):
        try:
            from chat_sft import prefix
        except ModuleNotFoundError as exc:
            if exc.name == "torch":
                self.skipTest("Install PyTorch")
            raise
        from sft_format import batches

        turns = ["a", "b", "c"]
        self.assertEqual(prefix(self.tok, turns, 6, 2), [SPECIAL["user"], 99, 258, 257])
        with self.assertRaises(ValueError):
            prefix(self.tok, turns, 5, 2)
        data = [encode(self.tok, ["a", "b"], 16), encode(self.tok, turns + ["d"], 16)]
        x, y = next(batches(data, 2))
        self.assertTrue((y[0, 5:] == -100).all())
        self.assertEqual(int((y != -100).sum()), 6)

    def test_test_the_exact_context_boundary_of_a_one_letter_prompt(self):
        expected = [SPECIAL["user"], 97, SPECIAL["end"], SPECIAL["assistant"]]
        self.assertEqual(encode(self.tok, ["a"], 4, True), expected)
        self.assertRaises(ValueError, encode, self.tok, ["a"], 3, True)

    def test_reject_ambiguous_or_malformed_pairs(self):
        with TemporaryDirectory() as folder:
            path = Path(folder) / "pairs.json"
            for data in ('[null]', '[{"english":"x","nus":"a","nus":"b"}]'):
                path.write_text(data)
                with self.assertRaises(ValueError):
                    read_pairs(path)

    def test_phrasebook_reports_malformed_turn_without_echoing_it(self):
        with self.assertRaisesRegex(ValueError, "edition"):
            list(phrasebook([]))
        rows = [dict(english="", nus="A: Ɣän") for _ in range(2542)]
        for i, anchor in [(16, "Hello! How are you?"), (1661, "Shopkeeper"),
                          (1966, "Could you repeat"), (1981, "I don't know"),
                          (2520, "What do you want?"), (2541, "He is our teacher")]:
            rows[i]["english"] = anchor
        for bad in ("private", "A:   ", ": private"):
            rows[1663]["nus"] = bad
            with self.assertRaisesRegex(ValueError, "book:1663$") as error:
                list(phrasebook(rows))
            self.assertNotIn("private", str(error.exception))
        rows[1663]["nus"] = "B: Ŋ: ɛ"
        shop = next(r for r in phrasebook(rows) if r["kind"] == "shop")
        self.assertEqual(shop["turns"][1], "Ŋ: ɛ")
