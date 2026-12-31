from hashlib import sha256
import json
import unittest
import unicodedata

from core.course_import import read_course
from core.prepare_nuer import OUT, SOURCE, family, key, build
from nuer_bpe import SPECIAL, Tokenizer, learn
from core.train_nuer_bpe import MODEL, read_split, evaluate


class NuerTests(unittest.TestCase):
    def test_partition(self):
        splits, metadata = build()
        manifest = json.loads((OUT / "manifest.json").read_bytes())
        files = manifest.pop("files")
        self.assertEqual(metadata, manifest)
        source = {
            f"elb-{r['topic_id']}-{r['item_number']}": r for r in read_course(SOURCE)
        }
        ids = set(metadata["excluded"])
        texts, english, families, topics = set(), set(), set(), set()
        for name, rows in splits.items():
            data, saved = read_split(name)
            self.assertEqual(rows, saved)
            self.assertEqual(sha256(data).hexdigest(), files[name]["sha256"])
            self.assertEqual(
                len(rows), {"train": 2768, "validation": 154, "test": 154}[name]
            )
            for seen, values in [
                (english, {key(r["english"]) for r in rows} - {""}),
                (families, {family(source[r["id"]]["lesson_title"]) for r in rows}),
                (topics, {r["topic"] for r in rows}),
            ]:
                self.assertFalse(seen & values)
                seen.update(values)
            for row in rows:
                self.assertNotIn(row["id"], ids)
                ids.add(row["id"])
                k = key(row["text"])
                self.assertTrue(k)
                self.assertNotIn(k, texts)
                texts.add(k)
                self.assertTrue(unicodedata.is_normalized("NFC", row["text"]))
        self.assertEqual(ids, set(source))

    def test_saved_model(self):
        model = Tokenizer.load(MODEL)
        artifact = json.loads(MODEL.read_bytes())
        self.assertEqual(model.size, 4096)
        for split in ("train", "validation"):
            data, rows = read_split(split)
            self.assertEqual(sha256(data).hexdigest(), artifact[split + "_sha256"])
            if split == "validation":
                self.assertEqual(evaluate(model, rows), artifact["validation"]["4096"])
            for row in rows:
                self.assertEqual(model.decode(model.encode(row["text"])), row["text"])

    def test_byte_fallback_and_control_ids(self):
        model = Tokenizer.load(MODEL)
        for text in ["", "  Ɣän\tŋ ɛ ɔ  i̱\n", "Nuer / English 🦁", "<user>", "a\u0308"]:
            ids = model.encode(text)
            self.assertFalse(set(ids).intersection(SPECIAL.values()))
            self.assertEqual(model.decode([256, *ids, 258]), text)

    def test_deterministic_merges(self):
        samples = ["aaaaa", "baba", "ŋɛ"]
        self.assertEqual(learn(samples, 270), learn(reversed(samples), 270))

    def test_round_trip_mixed_nuer_vowels_and_combining_marks(self):
        tok = Tokenizer.load(MODEL)
        text = "I̱i̱ ɛ Ɣän ŋ ɔ Ɛ"
        self.assertEqual(tok.decode(tok.encode(text)), text)

    def test_punctuation_and_spacing_survive_round_trip(self):
        tok = Tokenizer.load(MODEL)
        text = "  “ŋi̱?”  ‘Ɣän!’ …  "
        ids = tok.encode(text)
        self.assertFalse(set(ids).intersection(SPECIAL.values()))
        self.assertEqual(tok.decode(ids), text)

    def test_invalid_merges_cannot_replace_ranks_or_reference_controls(self):
        for pair in ([1, 2], [258, 3], [260, 4], [False, 1], [-1, 2], [1]):
            with self.subTest(pair=pair), self.assertRaisesRegex(ValueError, "260"):
                Tokenizer([[1, 2], pair])
        tok = Tokenizer([[1, 2], [259, 3]])
        self.assertEqual(tok.vocab[260], bytes([1, 2, 3]))
